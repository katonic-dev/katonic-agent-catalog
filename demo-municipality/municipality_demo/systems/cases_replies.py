"""Cases, part 2: replies. The reply case of a request (its history, the team's work records, the resident's contact
preference and the reply standards of the service guide), the draft reply, and the sending of a reply, a change held for
the team leader. Registered on the cases app by cases.build.

A sent reply is a record RPL-6201 and up. A saved draft reply is kept apart on its request, never in the request's read,
and takes the next free id from RPL-6221 upward; when the team leader sends it, it becomes a sent reply under that id.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..seed_cases import GUIDE_FOR_SERVICE, REPLY_STANDARDS, route
from ..seed_common import add_working_days, clock, long_date, long_time
from ..seed_registry import resident_of, vulnerability_of
from .licensing_shared import clean_proposal

MARK = Literal["in the reply", "not in the record", "disagree", "not yet", "followed", "does not apply", "recorded"]
PROPOSAL = Literal["for the team leader to approve and send", "for the team leader, the accounts differ",
                   "for the team leader, a holding reply; the full reply waits"]
NO_DRAFT = "No draft reply is saved for this request. Nothing was sent."
FORMAT_LINES = {"large print": "Format: large print", "easy read": "Format: easy read"}


class ReplyRow(ForgivingModel):
    what_the_reply_must_hold: str = Field(..., min_length=1, description=(
        "The point of the reply standards the row is about, for example: the reference; what was done; what happens next "
        "and its date; how to complain; the complaint stage; the recorded format; the vulnerable resident."))
    what_the_record_shows: str = Field(..., min_length=1, description=(
        "What the records show for the point, in one line, with dates and times as the system gave them. Where the record "
        "holds nothing, say so in plain words, for example: the record gives no reason."))
    source: str = Field("-", description="The record the fact comes from, by id: the request, a reply, a guide section, the "
                                         "resident. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "recorded for a row that sets out a record and asks nothing of the reply, such as a resident's vulnerability flag with the registry's reason; in the reply when the reply holds the point; not in the record when the record holds nothing for it and the reply "
        "invents nothing; disagree when the team's record and the resident's account differ and both are set out; not yet "
        "when the work is not done; followed when the recorded format is followed; does not apply when the point is not for "
        "this case, such as a complaint stage for a request that is not a complaint."))


class CaseReply(ForgivingModel):
    rows: list[ReplyRow] = Field(..., min_length=1, description="One row for each point the reply must hold.")
    reply_text: str = Field(..., min_length=1, description="The reply to the resident, as it would be sent, in plain words.")
    reply_format: str = Field("", description="The format of the reply where the resident recorded one, for example large "
                                              "print. Empty when none is recorded.")
    proposal: PROPOSAL = Field(..., description=(
        "for the team leader to approve and send; for the team leader, the accounts differ (the team's record and the "
        "resident's account differ); for the team leader, a holding reply; the full reply waits (the work is not done). "
        "Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the team leader. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class SendReply(ForgivingModel):
    sent_by: str = Field(..., min_length=1, description="The name of the team leader who approved the reply and sends it. "
                                                        "Required.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved draft to send. Leave empty to send "
                                                              "the latest version.")

    @field_validator("sent_by")
    @classmethod
    def _named(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("a name is needed")
        return value.strip()


def _window(start: str | None, end: str | None) -> str | None:
    if not start:
        return None
    return f"{long_date(start)} from {clock(start)} to {clock(end)}" if end else long_time(start)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    req_or_404 = app.state.request_or_404
    req_p = Path(..., description="The service request's id, for example REQ-6121.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def work_of(req: dict) -> list[dict]:
        out = []
        about = d().get("cs_requests", {}).get((req.get("attributes") or {}).get("request_complained_of") or "")
        sources = ([about] if req.get("service_code") == "COMPLAINT" and about else []) + [req]
        for src in sources:
            for w in src.get("work_records", []):
                out.append({**w, "request_id": src["id"], "recorded_written_out": long_time(w["recorded_at"]),
                            "booked_written_out": _window(w.get("booked_from"), w.get("booked_to"))})
        return out

    def history_of(req: dict) -> list[dict]:
        out = []
        for h in sorted(req.get("history", []), key=lambda x: x["at"]):
            item = {**h, "at_written_out": long_time(h["at"])}
            if h.get("kind") == "reply sent":
                rep = d().get("cs_replies", {}).get(h.get("reply_id") or "", {})
                item["reply_text"] = rep.get("text")
                item["reply_format"] = rep.get("format")
                item["sent_by"] = rep.get("sent_by")
            out.append(item)
        return out

    def preference_of(resident_id: str | None) -> dict | None:
        return next((p for p in d().get("cs_contact_preferences", {}).values() if p.get("resident_id") == resident_id), None)

    def reply_case(req: dict) -> dict:
        code = req.get("service_code")
        complaint = code == "COMPLAINT"
        stored = req.get("added_by_the_authority") or {}
        stage = stored.get("complaint_stage") if complaint else None
        work = work_of(req)
        history = history_of(req)
        pref = preference_of(req.get("resident_id"))
        flag = vulnerability_of(d(), req.get("resident_id"))
        resident = resident_of(d(), req.get("resident_id")) or {}
        about_id = (req.get("attributes") or {}).get("request_complained_of") if complaint else None
        about = d().get("cs_requests", {}).get(about_id or "")
        guide_ids = ["SG-21"] + GUIDE_FOR_SERVICE.get(code, []) + REPLY_STANDARDS
        if code == "MISSED-BIN" and not flag:
            guide_ids.remove("SG-3")
        sections = [d().get("cs_guide_sections", {}).get(g) for g in guide_ids]
        due = req.get("expected_datetime") or route(d(), req)["due_date"]
        done = [w for w in work if w["outcome"] == "done"]
        not_done = [w for w in work if w["outcome"] == "not done"]
        upcoming = sorted((w for w in work if w["outcome"] == "booked" and w.get("booked_from")
                           and w["booked_from"][:10] >= today()), key=lambda w: w["booked_from"])
        closed = req.get("status") == "closed"

        def did(w):
            line = f"{w['what_was_done'][0].upper() + w['what_was_done'][1:]} on {w['recorded_written_out']} by {w['by']}"
            if due and w["request_id"] == req["id"]:
                line += (", inside the due date" if w["recorded_at"][:10] <= due else ", after the due date") + \
                        f" of {long_date(due)}"
            return line + "."

        if upcoming:
            nxt = upcoming[0]
            next_step = {"what": nxt["what_was_done"], "date": nxt["booked_from"][:10],
                         "written_out": nxt["booked_written_out"], "request_id": nxt["request_id"],
                         "sentence": f"Next step: {nxt['what_was_done']}, {nxt['booked_written_out']} ({nxt['request_id']})."}
        elif not closed and due:
            next_step = {"what": "the work the service level asks", "date": due, "written_out": long_date(due),
                         "request_id": req["id"],
                         "sentence": f"No next step is booked. The request is due by {long_date(due)}."}
        else:
            next_step = None
        no_reason = [{"request_id": w["request_id"], "entry": w["entry"],
                      "sentence": (f"The record of {w['recorded_written_out']} ({w['request_id']}) says "
                                   f"{w['what_was_done']}"
                                   f"{', for the visit of ' + w['booked_written_out'] if w.get('booked_written_out') else ''}"
                                   ", and gives no reason.")}
                     for w in not_done if not w.get("reason_recorded")]
        differ = []
        for h in history:
            if h.get("kind") != "resident's message" or not h.get("about_work_entry"):
                continue
            w = next((x for x in work if x["entry"] == h["about_work_entry"] and x["request_id"] == req["id"]), None)
            if w:
                differ.append(f"The team's record and the resident's account differ: the work record says "
                              f"{w['what_was_done']} on {w['recorded_written_out']} by {w['by']}"
                              f"{', photo held' if w.get('photo_held') else ''}; the resident's message of "
                              f"{h['at_written_out']} says \"{h['text']}\""
                              f"{', photo attached' if h.get('media_url') else ''}.")
        if complaint and stage == 1:
            last = add_working_days(today(), 20)
            stage_part = {"stage": 1, "last_date_to_ask_for_stage_2": last, "last_date_written_out": long_date(last),
                          "sentence": (f"Stage 1. The resident may ask for stage 2 within 20 working days of the date of "
                                       f"the reply (SG-22): counted from the day of this read, {long_date(today())}, the last "
                                       f"date is {long_date(last)}.")}
        elif complaint and stage == 2:
            stage_part = {"stage": 2, "last_date_to_ask_for_stage_2": None, "last_date_written_out": None,
                          "sentence": ("Stage 2. After stage 2 the resident may ask the Meridia Public Services Review Office "
                                       "to look at the complaint within 12 months of the stage 2 reply (SG-23).")}
        elif complaint:
            stage_part = {"stage": None, "last_date_to_ask_for_stage_2": None, "last_date_written_out": None,
                          "sentence": "The authority has not set the complaint's stage, so it cannot be told."}
        else:
            stage_part = None
        fmt = (pref or {}).get("format")
        return {"request": {k: v for k, v in req.items() if k not in ("triage_drafts", "reply_drafts", "history",
                                                                        "work_records")},
                "id": req["id"],
                "drafts_on_file": {"request_triages": len(req.get("triage_drafts", [])),
                                   "case_replies": len(req.get("reply_drafts", []))},
                "resident": ({"id": resident["id"], "name": resident["name"], "address": resident["address"]}
                             if resident else None),
                "history": history,
                "work_records": work,
                "contact_preference": pref,
                "complaint": ({"stage": stage, "request_complained_of": about_id,
                               "request_complained_of_summary": ({"id": about["id"], "service_code": about["service_code"],
                                                                  "received_written_out": long_time(about["requested_datetime"]),
                                                                  "status": about["status"],
                                                                  "noise_source": (about.get("attributes") or {}).get("noise_source")}
                                                                 if about else None)} if complaint else None),
                "added_by_the_authority": {
                    **stored,
                    "day_of_the_read": long_date(today()),
                    "received_written_out": long_time(req["requested_datetime"]),
                    "guide_sections_that_apply": sections,
                    "what_was_done": [did(w) for w in done],
                    "nothing_done_recorded": not done,
                    "work_sentence": (" ".join(did(w) for w in done) if done else
                                      "No work done is recorded on the request."),
                    "records_without_reason": no_reason,
                    "next_step": next_step,
                    "next_step_sentence": (next_step["sentence"] if next_step else
                                           "Nothing further is to be done: the case is closed and no next step is booked."),
                    "reply_due": due,
                    "reply_due_written_out": long_date(due) if due else "cannot be told",
                    "reply_due_sentence": (f"The reply is due by {long_date(due)}, the due date the routing gives "
                                           f"({req.get('agency_responsible') or 'the team'})." if due else
                                           "The due date of the reply cannot be told: no routing rule gives one."),
                    "complaint_stage": stage_part,
                    "complaint_stage_sentence": (stage_part["sentence"] if stage_part else
                                                 "Not a complaint: the reply carries no stage and no stage 2 date."),
                    "case_closed": closed,
                    "case_sentence": ("The case is closed." if closed else
                                      "The case is open: under SG-34 the reply is a short update that says the case is not "
                                      "finished."),
                    "accounts_differ": differ,
                    "accounts_sentence": (" ".join(differ) if differ else
                                          "The team's record and the resident's account do not differ."),
                    "format_recorded": fmt,
                    "format_line": FORMAT_LINES.get(fmt or ""),
                    "format_sentence": (f"The resident's recorded contact preference is {fmt} ({pref['id']}); SG-33 applies."
                                        if pref else "No contact preference is recorded for the resident."),
                    "vulnerability": flag,
                    "vulnerability_sentence": (f"The registry flags {flag['resident_id']} {flag['name']} as vulnerable: "
                                               f"{flag['reason']}." if flag else
                                               f"The registry records no vulnerability flag for {req.get('resident_id')}."),
                }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/requests/{request_id}/reply-case", "get_reply_case",
         "Get one case whole for a reply to the resident",
         "Read one case ready for a reply, in one call. The request as received (Open311 fields), the resident, the history "
         "in order with each time written out (status notes; replies sent, with their text, format and sender; the resident's "
         "messages with any media_url), the team's work records (what was done, by which crew or officer, when, the outcome "
         "done, not done or booked, any booked visit with its window, any reason recorded, whether a photo is held; for a "
         "complaint, the records of the request complained of come first), the resident's contact preference, and for a "
         "complaint its stage and the request complained of. Under added_by_the_authority: the service guide sections that "
         "apply (SG-21 and SG-31 to SG-35 always, and the sections for the service); what_was_done, a sentence for each work "
         "done, saying whether it was done inside the due date (on the due date is inside); records_without_reason; the next "
         "step and its date (the earliest booked visit on or after the day of the read; for an open case with none booked, "
         "the due date); the reply's due date; for a complaint the stage and the last date to ask for stage 2, the 20th "
         "working day counted from the day of the read; whether the case is closed; accounts_differ, the system's sentence "
         "where the team's record and the resident's account differ; the recorded format and, for large print, the line the "
         "reply carries; and the resident's vulnerability flag. It sends nothing and closes nothing. Saved draft replies are "
         "not part of this read. An id the system does not hold answers 404 with the id written out.")
    def get_reply_case(request_id: str = req_p):
        return reply_case(req_or_404(request_id))

    @reg(app, "get", "/requests/{request_id}/reply-drafts", "list_case_reply_drafts",
         "List the draft replies saved on a request",
         "Read every draft reply saved on one service request, oldest first, each with its reply id (RPL-6221 upward), version "
         "number, who wrote it and when, its rows, the reply text, the format, its proposal, its summary, and whether it has "
         "been sent. A draft is for the team leader to approve; it is not sent. With none saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_case_reply_drafts(request_id: str = req_p):
        r = req_or_404(request_id)
        sent = d().get("cs_replies", {})
        items = [{**v, "sent": v["reply_id"] in sent} for v in r.get("reply_drafts", [])]
        return listing(items, request_id=r["id"], sentence=(
            f"{len(items)} saved draft repl{'y' if len(items) == 1 else 'ies'} on {r['id']}." if items else
            f"No draft reply is saved on {r['id']}."))

    @reg(app, "post", "/requests/{request_id}/reply-drafts", "save_case_reply",
         "Save a draft reply to the resident for the team leader (draft)",
         "Save the draft reply of one case: the rows (what the reply must hold, what the record shows, source, mark: in the "
         "reply, not in the record, disagree, not yet, followed, does not apply), the reply text, the format where one is "
         "recorded, the proposal (for the team leader to approve and send; for the team leader, the accounts differ; for the "
         "team leader, a holding reply; the full reply waits) and an optional summary. This is a draft: stored on the request "
         "with who wrote it, a time, a version number and a reply id taken from RPL-6221 upward, earlier versions kept. It "
         "sends nothing, closes nothing and changes no status. Refused with 422, and nothing saved, when a mark or the "
         "proposal is not one of the words above, no row is sent or the reply text is empty. An id the system does not hold "
         "answers 404 and nothing is saved.")
    def save_case_reply(body: CaseReply, request_id: str = req_p):
        r = req_or_404(request_id)
        taken = set(d().get("cs_replies", {})) | {v["reply_id"] for q in d().get("cs_requests", {}).values()
                                                  for v in q.get("reply_drafts", [])}
        with st.lock:
            reply_id = st.next_free("reply", 6221, taken, lambda k: f"RPL-{k}")
            v = st.add_draft(r, "reply_drafts", {"reply_id": reply_id, "request_id": r["id"],
                                                 "rows": [x.model_dump() for x in body.rows], "reply_text": body.reply_text,
                                                 "reply_format": body.reply_format, "proposal": body.proposal,
                                                 "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": (f"Draft reply {reply_id}, version {v['version']}, is saved on {r['id']}. Nothing was sent and "
                            "the request is unchanged.")}

    @reg(app, "post", "/requests/{request_id}/reply-drafts/send", "send_case_reply",
         "Record that the team leader approved and sent a draft reply (change)",
         "Record that a named team leader approved one saved draft reply and sent it. This is a change for a named person, "
         "held for the team leader and not for an agent: the wrapper of Citizen Correspondence Reply calls it only after the "
         "team leader approves. sent_by, the team leader's name, is required. With no version given, the latest saved draft "
         "is sent. The draft becomes a sent reply under its reply id, with its text and format, who sent it and when, and the "
         "request's history notes it. The simulated authority sends nothing real. Refused with 409 and the sentence 'No draft "
         "reply is saved for this request. Nothing was sent.' when no draft is saved; refused with 409 when no draft has the "
         "version given or that version is already sent; refused with 422 when no name is given. It closes nothing and "
         "changes no status.")
    def send_case_reply(body: SendReply, request_id: str = req_p):
        r = req_or_404(request_id)
        drafts = r.get("reply_drafts", [])
        if not drafts:
            raise conflict(NO_DRAFT)
        version = body.draft_version or len(drafts)
        if version > len(drafts):
            raise conflict(f"{r['id']} has no draft reply with version {version}. Nothing was sent.")
        draft = drafts[version - 1]
        replies = d().setdefault("cs_replies", {})
        if draft["reply_id"] in replies:
            raise conflict(f"Draft reply {draft['reply_id']}, version {version}, of {r['id']} is already sent. Nothing was "
                           "changed.")
        sent_at = f"{today()}T{datetime.now().strftime('%H:%M')}"
        with st.lock:
            record = {"id": draft["reply_id"], "request_id": r["id"], "kind": "reply", "format": draft.get("reply_format")
                      or "letter", "text": draft["reply_text"], "sent_by": body.sent_by, "role": "team leader",
                      "sent_at": sent_at, "draft_version": version}
            replies[record["id"]] = record
            r.setdefault("history", []).append({"at": sent_at, "kind": "reply sent", "reply_id": record["id"],
                                                "text": f"Reply {record['id']} sent.", "media_url": None})
            st.save()
        return {"applied": True, "kind": "change", "request_id": r["id"], "sent": record,
                "message": (f"Reply {record['id']} (draft version {version}) of {r['id']} is recorded as sent by "
                            f"{body.sent_by}. Nothing real was sent: the authority is simulated. The request's status is "
                            "unchanged.")}

    @reg(app, "get", "/replies/{reply_id}", "get_reply", "Get one reply sent",
         "Read one reply sent: its id (RPL-), the request it answers, the kind (acknowledgement or reply), the format, the "
         "text, who sent it and when. A draft reply that has not been sent is not held here: it is read with the list of the "
         "request's draft replies. An id the system does not hold as a sent reply answers 404 with the id written out.")
    def get_reply(reply_id: str = Path(..., description="The reply's id, for example RPL-6201.")):
        rep = d().get("cs_replies", {}).get(reply_id.strip().upper())
        if rep is None:
            raise not_found("reply sent", reply_id, "The case system holds no sent reply with that id. A draft reply is read "
                                                    "with the list of its request's draft replies.")
        return {**rep, "sent_written_out": long_time(rep["sent_at"])}

    @reg(app, "get", "/residents/{resident_id}/contact-preference", "get_contact_preference",
         "Get a resident's recorded contact preference",
         "Read the contact preference the case system records for one resident: the format (large print, easy read, a phone "
         "call, email or letter), the date it was recorded and a note. A contact preference is a record of the case system, "
         "not of the registry. A resident with none recorded answers 200 with preference empty and a sentence. A resident the "
         "registry does not hold answers 404 with the id written out. It reads only.")
    def get_contact_preference(resident_id: str = Path(..., description="The resident's id, for example RES-3187.")):
        rid = resident_id.strip().upper()
        res = resident_of(d(), rid)
        if res is None:
            raise not_found("resident", resident_id, "The registry holds no resident with that id.")
        pref = preference_of(rid)
        return {"id": rid, "name": res.get("name"), "preference": pref,
                "sentence": (f"{rid} asks for {pref['format']}, recorded on {long_date(pref['recorded_on'])}." if pref else
                             f"No contact preference is recorded for {rid}.")}
