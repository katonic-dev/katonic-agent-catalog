"""Cases, the member enquiries: what a councillor writes to the authority about a matter in their ward (MEQ-), the
earlier enquiries, the protocol for member enquiries (MEP-1 to MEP-8), one operation that works out the figures of a
reading, and the briefing drafts saved on an enquiry. Registered on the cases app by cases.build.

The raw reads serve what a reader needs: the enquiry as the member wrote it, with the member's ward, the interests the
member has declared and the consents of constituents on file for this member; the earlier enquiries by the same member
or filed under a premises in the member's ward; and the protocol section by section. The matter itself is read with the
case system's own reads of service requests and of the service guide, used as they are. None of these reads says which
request an enquiry is about, whose case it is or what the protocol allows.

Given the questions a reader found, each with the records it cites and the constituent it names,
work_out_member_enquiry_figures gives the date the reply is due under MEP-1 and the working days left; for each request
cited its ward against the member's, its age, its due date under its service level, whether it is past that date, the
visit booked and an interest the member has declared in a premises it names; for each constituent whether a consent for
this member is on file and its date; and how many earlier enquiries the matter has had. Sums, dates and look-ups only: it
marks no question and judges no interest.

A save is a draft: the briefing and the draft reply together. Nothing here answers a councillor, sends a reply or
changes a case.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases import route
from ..seed_cases_member_enquiries import REPLY_WORKING_DAYS
from ..seed_common import add_working_days, long_date, long_time, working_days_after
from ..seed_registry import premises_of, resident_of
from .case_files import drafts_left_out
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, join
from .review_shared import plural

FIELD = "briefing_drafts"
STANDINGS = ("on file", "answered", "not answered", "recorded", "past due", "applies", "consent on file",
             "no consent on file", "in the ward", "another ward", "for the monitoring officer",
             "complaint about an officer", "not shown", "struck", "instruction in a record", "records disagree")
PROPOSALS = ("for the monitoring officer, the member has declared an interest in the matter: the officer replies once "
             "the monitoring officer has seen it",
             "for the officer, the enquiry holds a complaint about an officer: pass it on under MEP-6 before the reply "
             "goes",
             "for the officer, consent needed before a full reply: the draft reply gives only what MEP-3 allows",
             "for the officer, briefing and reply ready, with questions the records cannot answer: ask the service "
             "before the reply goes",
             "for the officer, the matter is in another ward: copy the reply to that ward's members under MEP-4",
             "for the officer, briefing and reply ready to check and send")
IDS = re.compile(r"\b(?:MEQ-\d{4}|REQ-\d{4}|SG-\d{1,2}|MEP-\d|MCN-\d{4}|DIN-\d{4}|RES-\d{4})\b")
PREMISES = re.compile(r"\bPRM-\d{4}\b")
QUOTE_ENDS = " .,;:!?\"'"


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def _quote_in(texts: list[str], quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in _plain(t) for t in texts)


def request_words(req: dict) -> list[str]:
    """The fields of a service request a quote or a figure may come from, each on its own: its words, and the
    service, status, dates and stage the record gives it."""
    out = [req.get("address"), req.get("description"), req.get("status_notes")]
    out += [req.get(k) for k in ("service_name", "status", "agency_responsible", "requested_datetime",
                                 "expected_datetime")]
    out += [v for v in (req.get("added_by_the_authority") or {}).values() if isinstance(v, str)]
    out += [v if isinstance(v, str) else "; ".join(v) for v in (req.get("attributes") or {}).values()
            if isinstance(v, (str, list))]
    for h in req.get("history") or []:
        out += [h.get("subject"), h.get("text")]
    for w in req.get("work_records") or []:
        out += [w.get("what_was_done"), w.get("outcome"), w.get("reason_recorded")]
    return [_plain(x) for x in out if x]


class BriefingRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the briefing the row is about: The enquiry; Question 1, 2 and on; a record read for a question; "
        "Consent; Ward; Declared interest; History 1, 2 and on; Protocol; Words aimed at a reader; Struck from the "
        "draft reply."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records show for the part, in one line, with the figures and dates as the system gave them."))
    source: str = Field("-", description="The records the row rests on, by id: the enquiry or an earlier one (MEQ-), a "
                                         "service request (REQ-), a section of the service guide (SG-) or of the "
                                         "protocol (MEP-), a consent (MCN-), a declared interest (DIN-), a resident "
                                         "(RES-). A hyphen when there is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")
    quotes: list[str] = Field(default_factory=list, description=(
        "The words of a record the row names, each copied exactly from one field or one paragraph. May be empty."))


class ReplyParagraph(ForgivingModel):
    text: NeededText = Field(..., description="One paragraph of the draft reply to the member.")
    sources: str = Field(..., min_length=1, description="The records and sections the paragraph rests on, by id, for "
                                                        "example REQ-6112, SG-20.")


class BriefingDraft(ForgivingModel):
    rows: list[BriefingRow] = Field(..., min_length=1, description="One row for each part of the briefing, in order.")
    reply_paragraphs: list[ReplyParagraph] = Field(..., min_length=1, description=(
        "The draft reply to the member, paragraph by paragraph, for the officer named for the enquiry to check and send."))
    constituents: list[str] = Field(default_factory=list, description=(
        "The residents the enquiry is about as constituents of the member, by id (RES-). A reply paragraph that rests on "
        "a request of one of them is refused where no consent of that resident for this member is on file."))
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: a declared interest; a complaint about an officer; consent needed; questions the "
        "records cannot answer; another ward; otherwise ready. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


class FiguresQuestion(ForgivingModel):
    number: int = Field(..., ge=1, description="The number of the question, 1 for the first the member asks.")
    records: list[str] = Field(default_factory=list, description="The records and sections the question cites, by id: "
                                                                 "REQ-, SG-, MEP-, MEQ-.")
    constituent: str = Field("", description="The resident the question is about as the member's constituent, by id "
                                             "(RES-), or empty where it is about a street, a place or a service.")


class FiguresAsk(ForgivingModel):
    questions: list[FiguresQuestion] = Field(default_factory=list, description="The questions a reader found.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    p = Path(..., description="The member enquiry's id, for example MEQ-8601.")

    def d() -> dict:
        return st.data

    def enquiries() -> dict:
        return d().get("cs_member_enquiries", {})

    def enquiry_or_404(ident: str) -> dict:
        e = enquiries().get(ident.strip().upper())
        if e is None:
            raise not_found("member enquiry", ident, "The case system holds no member enquiry with that id. Nothing "
                                                     "else was looked up and nothing was saved.")
        return e

    def member_of(e: dict) -> dict:
        from ..seed_cases_member_enquiries import MEMBERS
        m = MEMBERS.get(e["member"], {"ward": None, "interests": []})
        return {"name": e["member"], "ward": m["ward"],
                "declared_interests": [{"id": i, "words": w, "premises_id": prm} for i, w, prm in m["interests"]]}

    def consents_for(member: str) -> list[dict]:
        return [{**c, "given_written_out": long_date(c["given_on"])}
                for c in d().get("cs_member_consents", {}).values() if c["member"] == member]

    def as_read(e: dict) -> dict:
        m = member_of(e)
        out = {"id": e["id"], "member": m, "received_at": e["received_at"],
               "received_written_out": long_time(e["received_at"]), "channel": e["channel"], "subject": e["subject"],
               "paragraphs": list(e["paragraphs"]), "officer": e["officer"], "status": e["status"]}
        if e["status"] == "answered":
            premises = premises_of(d(), e.get("premises_id")) or {}
            out.update(filed_under={"premises_id": e.get("premises_id"), "address": premises.get("address"),
                                    "district": premises.get("district")},
                       reply={"sent_at": e["reply"]["sent_at"], "sent_written_out": long_time(e["reply"]["sent_at"]),
                              "sent_by": e["reply"]["sent_by"], "paragraphs": list(e["reply"]["paragraphs"])})
        return out

    def earlier_of(e: dict) -> list[dict]:
        ward = member_of(e)["ward"]
        out = []
        for x in sorted(enquiries().values(), key=lambda y: y["received_at"]):
            if x["id"] == e["id"] or x["received_at"] >= e["received_at"]:
                continue
            filed = (premises_of(d(), x.get("premises_id")) or {}).get("district")
            if x["member"] == e["member"] or (filed and filed == ward):
                out.append(as_read(x))
        return out

    def protocol() -> list[dict]:
        return sorted(d().get("cs_member_protocol", {}).values(), key=lambda s: int(s["id"].split("-")[1]))

    def words_of(ident: str) -> list[str] | None:
        """The fields a quote from a record may come from, or None where the system does not hold the id."""
        ident = ident.upper()
        if ident.startswith("MEQ-"):
            x = enquiries().get(ident)
            if x is None:
                return None
            m = member_of(x)
            return ([x["subject"]] + list(x["paragraphs"]) + [i["words"] for i in m["declared_interests"]]
                    + list((x.get("reply") or {}).get("paragraphs") or []))
        if ident.startswith("MEP-"):
            s = d().get("cs_member_protocol", {}).get(ident)
            return None if s is None else [s["title"], s["text"]]
        if ident.startswith("SG-"):
            s = d().get("cs_guide_sections", {}).get(ident)
            return None if s is None else [s["title"], s["text"]]
        if ident.startswith("REQ-"):
            r = d().get("cs_requests", {}).get(ident)
            return None if r is None else request_words(r)
        if ident.startswith("MCN-"):
            c = d().get("cs_member_consents", {}).get(ident)
            return None if c is None else [c["name"], c["address"], c["member"], c["form"]]
        if ident.startswith("DIN-"):
            from ..seed_cases_member_enquiries import MEMBERS
            found = [w for m in MEMBERS.values() for i, w, _ in m["interests"] if i == ident]
            return found or None
        if ident.startswith("RES-"):
            r = resident_of(d(), ident)
            return None if r is None else [r["name"], r["address"]]
        return None

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/member-enquiries/{enquiry_id}", "get_member_enquiry",
         "Get one member enquiry as the councillor wrote it",
         "Read one enquiry from a councillor as it was received: id, the member with the ward and the interests the "
         "member has declared in the register (each with its id, its words and the premises it names), the date and "
         "time received, the channel, the subject, the email paragraph by paragraph as written, the officer named for "
         "the enquiry, its status, and the written consents of constituents on file for this member (each with its id, "
         "the resident, the address and the date given). An enquiry already answered also gives the premises it was "
         "filed under and the reply sent, paragraph by paragraph. With with_earlier set to true it also gives the "
         "earlier enquiries, as the read of the earlier enquiries gives them; with with_protocol set to true, the "
         "protocol for member enquiries section by section. Nothing is worked out or matched here: no request, no "
         "constituent, no ward. Saved briefings are not part of this read: drafts_on_file only counts them. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_member_enquiry(
            enquiry_id: str = p,
            with_earlier: bool = Query(False, description="True to give the earlier enquiries in the same read."),
            with_protocol: bool = Query(False, description="True to give the protocol section by section in the same "
                                                           "read.")):
        e = enquiry_or_404(enquiry_id)
        out = {**as_read(e), "consents_on_file": consents_for(e["member"]),
               "drafts_on_file": drafts_left_out(e, FIELD, "briefings")["drafts_on_file"],
               "sentence": f"{e['id']} from {e['member']}, received {long_time(e['received_at'])}: {e['subject']}."}
        if with_earlier:
            out["earlier"] = earlier_of(e)
        if with_protocol:
            out["protocol"] = protocol()
        return out

    @reg(app, "get", "/member-enquiries/{enquiry_id}/earlier", "list_earlier_member_enquiries",
         "List the earlier enquiries by the same member or filed in the member's ward",
         "List every enquiry received before this one that the same member sent, or that was filed under a premises in "
         "the member's ward, oldest first, each as the read of one enquiry gives it: the member, the date received, the "
         "subject, the paragraphs as written, the status and, for one answered, the premises it was filed under and the "
         "reply sent. Which of them are about the same matter is not said here. An id the system does not hold answers "
         "404 with the id written out. It reads only.")
    def list_earlier_member_enquiries(enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        items = earlier_of(e)
        return listing(items, enquiry_id=e["id"], sentence=(
            f"{plural(len(items), 'earlier enquiry')} by {e['member']} or filed in the {member_of(e)['ward']} ward."
            .replace("enquirys", "enquiries") if items else
            f"No earlier enquiry by {e['member']} or filed in the {member_of(e)['ward']} ward."))

    @reg(app, "get", "/member-enquiry-protocol", "get_member_enquiry_protocol",
         "Get the protocol for member enquiries MEP-1 to MEP-8",
         "Read the authority's protocol for member enquiries, section by section, each with its id, title and words: "
         "MEP-1 the time for a reply; MEP-2 and MEP-3 what a member may be told about a constituent with consent and "
         "without; MEP-4 a matter in another ward; MEP-5 what is noted for the monitoring officer; MEP-6 a complaint "
         "about an officer; MEP-7 no promise of an outcome; MEP-8 a plain account. It judges no enquiry.")
    def get_member_enquiry_protocol():
        items = protocol()
        return listing(items, sentence="The protocol for member enquiries is MEP-1 to MEP-8.")

    # ------------------------------------------------------------ the figures
    def request_figures(req: dict, member: dict, today: str) -> dict:
        found = route(d(), req)
        due = req.get("expected_datetime") or found["due_date"]
        stands = found["routes"][0] if len(found["routes"]) == 1 else None
        named = [req.get("address_id")] if req.get("address_id") else []
        named += [x for v in (req.get("attributes") or {}).values() if isinstance(v, str) for x in PREMISES.findall(v)]
        named = list(dict.fromkeys(named))
        district = (premises_of(d(), req.get("address_id")) or {}).get("district")
        interests = [i for i in member["declared_interests"] if i["premises_id"] and i["premises_id"] in named]
        is_open = req.get("status") == "open"
        done = [w for w in req.get("work_records") or [] if w.get("outcome") == "done"]
        done_on = max(w["recorded_at"] for w in done)[:10] if done else None
        booked = [w for w in req.get("work_records") or [] if w.get("outcome") == "booked" and w.get("booked_from")]
        visit = max(booked, key=lambda w: w["recorded_at"]) if booked else None
        past = bool(is_open and due and today > due)
        over = working_days_after(due, today) if past else 0
        bits = [f"{req['id']}, received {long_time(req['requested_datetime'])}"]
        if stands:
            bits.append(f"{stands['rule']}, {plural(stands['service_level_working_days'], 'working day')}, due "
                        f"{long_date(due)}")
        elif due:
            bits.append(f"due {long_date(due)}")
        else:
            bits.append("no due date can be told")
        if is_open:
            bits.append(f"open, {plural(over, 'working day')} past its due date" if past else "open, not past its due date")
        else:
            bits.append(f"closed, the work recorded done on {long_date(done_on)}" if done_on else "closed")
        if visit:
            bits.append(f"a visit booked for {long_time(visit['booked_from'])} to {visit['booked_to'][11:16]}")
        if district:
            bits.append(f"in the {district} ward, " + ("the member's own" if district == member["ward"] else
                                                      f"not the member's ward of {member['ward']}"))
        return {"id": req["id"], "kind": "service request", "held": True, "resident_id": req.get("resident_id"),
                "premises_named": named, "ward_of_record": district,
                "in_ward": None if district is None else district == member["ward"],
                "status": req.get("status"), "received_written_out": long_time(req["requested_datetime"]),
                "rule": stands["rule"] if stands else None,
                "service_level_working_days": stands["service_level_working_days"] if stands else None,
                "due": due, "due_written_out": long_date(due) if due else None,
                "working_days_since_received": working_days_after(req["requested_datetime"][:10], today),
                "past_due": past, "working_days_past_due": over,
                "done_on_written_out": long_date(done_on) if done_on else None,
                "done_after_due": bool(done_on and due and done_on > due),
                "visit_booked": ({"from_written_out": long_time(visit["booked_from"]),
                                  "to_written_out": long_time(visit["booked_to"])} if visit else None),
                "interests_declared": [{"id": i["id"], "words": i["words"], "premises_id": i["premises_id"]}
                                       for i in interests],
                "sentence": "; ".join(bits) + "."}

    @reg(app, "post", "/member-enquiries/{enquiry_id}/figures", "work_out_member_enquiry_figures",
         "Work out the dates, wards, consents and counts for a reading of a member enquiry (reads only)",
         "Given the questions a reader of the enquiry found, each with its number, the records and sections it cites and "
         "the constituent it names (a resident's id, or empty), work out the figures. The day the reply is due under "
         "MEP-1 (10 working days after the day received, the public holidays of Meridia passed over) and the working "
         "days left after the authority's date. For each service request cited: the ward of its premises against the "
         "member's ward, its age in working days, its routing rule, service level and due date, whether it is open and "
         "past that date and by how many working days, the day the work was recorded done, the visit booked, and any "
         "interest the member has declared in a premises it names. For each section or enquiry cited, whether it is "
         "held. For each constituent, whether a consent of that resident for this member is on file, its id and date, "
         "and any consent of that resident on file for another member. Then how many earlier enquiries, answered and "
         "filed under a premises of the requests cited, the matter has had, with their ids. Last, every id given that "
         "the system does not hold. It marks no question, judges no interest and saves nothing. An enquiry the system "
         "does not hold answers 404 with the id written out.")
    def work_out_member_enquiry_figures(body: FiguresAsk, enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        member = member_of(e)
        today = st.settings.municipality_today.isoformat()
        due = add_working_days(e["received_at"][:10], REPLY_WORKING_DAYS)
        left = working_days_after(today, due) if today <= due else -working_days_after(due, today)
        not_held, questions, matter, interests = [], [], [], []
        for q in body.questions:
            rows = []
            for ident in dict.fromkeys(_plain(x).upper() for x in q.records):
                if ident.startswith("REQ-") and ident in d().get("cs_requests", {}):
                    r = request_figures(d()["cs_requests"][ident], member, today)
                    matter += r["premises_named"][:1]
                    interests += [dict(i, record=ident) for i in r["interests_declared"]]
                    rows.append(r)
                elif words_of(ident) is not None and not ident.startswith(("RES-", "MCN-", "DIN-")):
                    kind = {"SG": "service guide section", "MEP": "protocol section", "MEQ": "member enquiry"}[
                        ident.split("-")[0]]
                    rows.append({"id": ident, "kind": kind, "held": True, "sentence": f"{ident}, a {kind}, is held."})
                else:
                    rows.append({"id": ident, "held": False, "sentence": f"The case system does not hold {ident}."})
                    if ident not in not_held:
                        not_held.append(ident)
            consent = None
            who = _plain(q.constituent).upper()
            if who:
                resident = resident_of(d(), who)
                if resident is None and who not in not_held:
                    not_held.append(who)
                mine = [c for c in d().get("cs_member_consents", {}).values()
                        if c["resident_id"] == who and c["member"] == e["member"]]
                others = [c for c in d().get("cs_member_consents", {}).values()
                          if c["resident_id"] == who and c["member"] != e["member"]]
                name = (resident or {}).get("name") or who
                if mine:
                    c = mine[0]
                    said = f"A consent of {who} {name} for {e['member']} is on file: {c['id']}, given {long_date(c['given_on'])}."
                else:
                    said = f"No consent of {who} {name} for {e['member']} is on file."
                    if others:
                        said += " " + " ".join(f"{c['id']}, a consent of {who} for {c['member']}, given "
                                               f"{long_date(c['given_on'])}, is on file and does not cover this member."
                                               for c in others)
                consent = {"resident_id": who, "name": (resident or {}).get("name"), "on_file": bool(mine),
                           "record": mine[0]["id"] if mine else None,
                           "given_written_out": long_date(mine[0]["given_on"]) if mine else None,
                           "for_other_members": [{"record": c["id"], "member": c["member"],
                                                  "given_written_out": long_date(c["given_on"])} for c in others],
                           "sentence": said}
            questions.append({"number": q.number, "constituent": who, "consent": consent, "records": rows})
        earlier = [x for x in sorted(enquiries().values(), key=lambda y: y["received_at"])
                   if x["status"] == "answered" and x["received_at"] < e["received_at"]
                   and x.get("premises_id") and x["premises_id"] in matter]
        out_of_ward = sorted({r["ward_of_record"] for q in questions for r in q["records"]
                              if r.get("in_ward") is False})
        due_sentence = (f"The reply is due by {long_date(due)} under MEP-1: {plural(left, 'working day')} left."
                        if left >= 0 else
                        f"The reply was due by {long_date(due)} under MEP-1: overdue by {plural(-left, 'working day')}.")
        return {"enquiry_id": e["id"], "member": e["member"], "ward": member["ward"],
                "day_of_the_briefing": long_date(today), "received_written_out": long_time(e["received_at"]),
                "reply_due": due, "reply_due_written_out": long_date(due), "working_days_left": left,
                "overdue": left < 0, "due_sentence": due_sentence, "questions": questions,
                "wards_outside": out_of_ward,
                "interests": [{"record": i["record"], "id": i["id"], "words": i["words"],
                               "sentence": f"{e['member']} has declared an interest that names a premises of "
                                           f"{i['record']}: {i['id']}, \"{i['words']}\"."} for i in interests],
                "earlier": {"count": len(earlier), "ids": [x["id"] for x in earlier],
                            "sentence": (f"The matter has had {plural(len(earlier), 'earlier enquiry')}: "
                                         .replace("enquirys", "enquiries") + join([x["id"] for x in earlier]) + "."
                                         if earlier else "The matter has had no earlier enquiry answered.")},
                "ids_not_held": not_held,
                "sentence": (f"{e['id']}: {plural(len(questions), 'question')}. "
                             + (f"Not held: {join(not_held)}." if not_held else "Every id given is held."))}

    # ------------------------------------------------------------ the drafts and the save
    @reg(app, "get", "/member-enquiries/{enquiry_id}/briefings", "list_member_enquiry_briefings",
         "List the briefings saved on a member enquiry",
         "Read every briefing saved on one member enquiry, oldest first, each with its version number, who wrote it and "
         "when, its rows (part, what the records show, source, standing, quotes), the draft reply paragraph by "
         "paragraph with its sources, the constituents named, its proposal and its summary. A saved briefing is a "
         "proposal for the officer named for the enquiry, not a reply. With none saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_member_enquiry_briefings(enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        items = e.get(FIELD, [])
        return listing(items, enquiry_id=e["id"], sentence=(
            f"{len(items)} saved briefing{'' if len(items) == 1 else 's'} on {e['id']}." if items else
            f"No briefing is saved on {e['id']}."))

    @reg(app, "post", "/member-enquiries/{enquiry_id}/briefings", "save_member_enquiry_briefing",
         "Save the briefing and the draft reply of a member enquiry for the officer (draft)",
         "Save the briefing of one member enquiry with the draft reply: one row for each part, each with what the "
         "records show, the source, the standing (" + "; ".join(STANDINGS) + ") and the words of the records it rests "
         "on (or none); the draft reply paragraph by paragraph, each with the records it rests on; the constituents "
         "named; the proposal (the first that applies: for the monitoring officer, a declared interest; a complaint "
         "about an officer to pass on under MEP-6; consent needed before a full reply; questions the records cannot "
         "answer; a matter in another ward; or ready to check and send); and an optional summary. This is a draft: "
         "stored with who wrote it, a time and a version number, with earlier versions kept. It sends nothing to the "
         "member and changes no case. Refused with 422, and nothing saved, when a standing or the proposal is not one "
         "of the words above, no row or no paragraph is sent, a row or a paragraph names an id the system does not hold, "
         "a row's words are not in a record it names, or a reply paragraph rests on a request of a constituent named "
         "for whom no consent for this member is on file. An enquiry the system does not hold answers 404 and nothing "
         "is saved.")
    def save_member_enquiry_briefing(body: BriefingDraft, enquiry_id: str = p):
        e = enquiry_or_404(enquiry_id)
        faults = []
        for n, row in enumerate(body.rows, start=1):
            cited = list(dict.fromkeys(IDS.findall(row.source.upper())))
            places = []
            for i in cited:
                found = words_of(i)
                if found is None:
                    faults.append(f"row {n} names {i}, which the case system does not hold")
                else:
                    places += found
            for q in row.quotes:
                if _plain(q) and not _quote_in(places, q):
                    faults.append(f"the words of row {n} are not in a record it names: {_plain(q)!r}")
        named = {_plain(x).upper() for x in body.constituents}
        for x in sorted(named):
            if resident_of(d(), x) is None:
                faults.append(f"the constituent {x} is not a resident the case system holds")
        consented = {c["resident_id"] for c in d().get("cs_member_consents", {}).values() if c["member"] == e["member"]}
        for n, para in enumerate(body.reply_paragraphs, start=1):
            cited = list(dict.fromkeys(IDS.findall(para.sources.upper())))
            if not cited:
                faults.append(f"paragraph {n} of the reply names no record")
            for i in cited:
                if words_of(i) is None:
                    faults.append(f"paragraph {n} of the reply names {i}, which the case system does not hold")
                    continue
                r = d().get("cs_requests", {}).get(i)
                if r and r.get("resident_id") in named and r["resident_id"] not in consented:
                    faults.append(f"paragraph {n} of the reply rests on {i}, a request of {r['resident_id']}, and no "
                                  f"consent of {r['resident_id']} for {e['member']} is on file (MEP-3)")
        if faults:
            raise HTTPException(422, "The briefing is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(e, FIELD, {"enquiry_id": e["id"], "rows": [x.model_dump() for x in body.rows],
                                    "reply_paragraphs": [x.model_dump() for x in body.reply_paragraphs],
                                    "constituents": sorted(named), "proposal": body.proposal,
                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "enquiry_id": e["id"], "draft": v,
                "message": f"Briefing version {v['version']} is saved on {e['id']} as a draft. Nothing is sent to the "
                           "member and no case is changed."}
