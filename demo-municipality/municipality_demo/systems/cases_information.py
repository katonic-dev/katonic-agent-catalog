"""Cases, part 4 (group 3): information requests. The request, the records held that the search found for it, the
exemptions EX-1 to EX-8 and the deadline rules IR-1 to IR-4. Registered on the cases app by cases.build.

For a request the system works out the day it counts as received and why it moved (the clock of the service requests,
seed_cases.day_counted_from), the due date, the extended due date where a qualified exemption may apply, the working days
left and whether the request is overdue, the hours per record and in total against 18, for each record the exemptions the
records point to with the fact each turns on, and its sentences where no record answers the request or where the
exemptions hold nothing for the case. Nothing here releases or refuses a record.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases import day_counted_from
from ..seed_common import add_working_days, days_between, long_date, long_time, working_days_after
from ..seed_registry import resident_of, vulnerability_of
from .licensing_shared import clean_proposal, flat, holidays_between, join, words

DRAFTS = {"review_drafts": "information_request_reviews"}
MARK = Literal["release", "may be exempt", "does not apply", "not held", "recorded", "disagree", "rules silent",
               "vulnerable resident"]
PROPOSAL = Literal["for the information officer, release", "for the information officer, partial release",
                   "for the information officer, refuse", "for the information officer, not held",
                   "for the information officer, the records disagree",
                   "for the information governance manager, the exemptions do not cover it"]
WORKING_DAYS = 20
HOURS_LIMIT = Decimal(18)
PUBLICATION_DAYS = 84
QUALIFIED = ("EX-2", "EX-3", "EX-4")


def received_only(record: dict) -> dict:
    return {**{k: v for k, v in record.items() if k not in DRAFTS},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in DRAFTS.items()}}


def _days(n: int) -> str:
    return f"{n} working day{'' if n == 1 else 's'}"


def _hours(minutes: int) -> Decimal:
    return (Decimal(minutes) / 60).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _h(x: Decimal) -> str:
    """Hours for a sentence: 17.5, 0.75, 18.0."""
    text = f"{x.normalize():f}"
    return text if "." in text else f"{text}.0"


class ReviewRow(ForgivingModel):
    record_or_point: str = Field(..., min_length=1, description=(
        "The record by its title and date, or the point the row is about, for example: the deadline; the hours; the "
        "vulnerable resident. Name a record by its title and date and quote nothing of its content."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the dates and figures as the system gave them. Where nothing was found, "
        "say so in plain words, for example: no record answers the request."))
    exemption_or_rule: str = Field("-", description="The exemption or rule the row turns on, for example EX-2 or IR-1. A "
                                                    "hyphen when there is none.")
    source: str = Field("-", description="The record the fact comes from, by id: the request, a record held, the resident. "
                                         "A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "release when no exemption may apply to the record; may be exempt when an exemption may apply; does not apply when "
        "an exemption or the cost limit does not apply; not held when no record answers the request; recorded for a fact as "
        "the record holds it, such as the deadline; disagree when two records give different facts and neither is chosen; "
        "rules silent when the exemptions hold nothing for the case; vulnerable resident for a resident with the registry's "
        "vulnerability flag."))


class InformationRequestReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description=(
        "One row for each record or point, in the order of the table: the deadline first, then the hours."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the information governance manager, the exemptions do not cover it; for the "
        "information officer, the records disagree; for the information officer, not held; for the information officer, "
        "refuse (every record may be exempt, or the cost limit applies); for the information officer, partial release (some "
        "records may be exempt); for the information officer, release. A vulnerable resident does not change the proposal. "
        "Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the information officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    foi_p = Path(..., description="The information request's id, for example FOI-6301.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def foi_or_404(information_request_id: str) -> dict:
        r = d().get("cs_information_requests", {}).get(information_request_id.strip().upper())
        if r is None:
            raise not_found("information request", information_request_id, "The case system holds no information request "
                                                                           "with that id. Nothing else was looked up and "
                                                                           "nothing was saved.")
        return r

    def records_of(req: dict) -> list[dict]:
        return [x for x in d().get("cs_records_held", {}).values() if x.get("request_id") == req["id"]]

    def pointer(eid, standing, fact) -> dict:
        title = d().get("cs_exemptions", {}).get(eid, {}).get("title")
        return {"exemption": eid, "title": title, "standing": standing, "fact": fact}

    def person(rid: str) -> dict:
        r = resident_of(d(), rid) or {}
        flag = vulnerability_of(d(), rid)
        return {"resident_id": rid, "name": r.get("name"), "date_of_death": r.get("date_of_death"),
                "date_of_death_written_out": long_date(r["date_of_death"]) if r.get("date_of_death") else None,
                "vulnerability_flag": bool(flag), "vulnerability_reason": (flag or {}).get("reason")}

    def record_measure(rec: dict, req: dict, counted: str, all_records: list[dict]) -> dict:
        requester = (req.get("requester") or {}).get("resident_id")
        notes = rec.get("notes", [])
        kinds = {n.get("kind") for n in notes}
        people = [person(p) for p in rec.get("people_named", []) if p != requester]
        pointers = []
        # EX-1
        dead = [p for p in people if p["date_of_death"]]
        living = [p for p in people if not p["date_of_death"]]
        consent = "consent" in kinds or "authority to act" in kinds
        if dead:
            pointers.append(pointer("EX-1", "rules silent", (
                f"The record names {join([p['resident_id'] + ' ' + (p['name'] or '') for p in dead])}, who died on "
                f"{join([p['date_of_death_written_out'] for p in dead])}. EX-1 covers a living person, and no exemption holds "
                "anything on the records of a person who has died or on a relative's request for them.")))
        if living:
            names = join([f"{p['resident_id']} {p['name']}" for p in living])
            if consent:
                pointers.append(pointer("EX-1", "does not apply", f"The record names {names}; a consent or an authority to "
                                                                  "act is recorded."))
            else:
                pointers.append(pointer("EX-1", "may be exempt", (
                    f"Personal information of {names}, a living person who is not the requester, with no consent or "
                    "authority to act recorded.")))
        if not people:
            pointers.append(pointer("EX-1", "does not apply", "The record names no person other than the requester."))
        for n in notes:
            k = n.get("kind")
            if k == "commercial":
                bid = d().get("pr_bids", {}).get(n.get("bid_id") or "", {})
                if bid.get("status") == "pending":
                    pointers.append(pointer("EX-2", "may be exempt", (
                        f"The record's note says: \"{n['text']}\" The procurement system holds {n['bid_id']} of "
                        f"{n.get('tender_id')} as pending, so the rates are in a bid under evaluation.")))
                else:
                    pointers.append(pointer("EX-2", "does not apply", (
                        f"The record's note names {n.get('bid_id')}, which the procurement system does not hold as "
                        "pending.")))
            elif k == "case status":
                closing = [(o, c) for o in all_records for c in o.get("notes", [])
                           if c.get("kind") == "case closed" and c.get("about_record") == rec["id"]]
                open_text = (f"open by {rec['id']}, its status \"{n.get('status')}\" (last updated "
                             f"{long_date(n['set_on'])}, {rec.get('team')} team)")
                if "open" in flat(n.get("status")) and closing:
                    o, c = closing[0]
                    pointers.append(pointer("EX-3", "disagree", (
                        f"The case is {open_text}; closed on {long_date(c['on'])} by {o['id']}, a note by the "
                        f"{o.get('author_team')} team. The records disagree. Each stands after the record that gives it; "
                        "neither is chosen.")))
                elif "open" in flat(n.get("status")):
                    pointers.append(pointer("EX-3", "may be exempt", f"The case is {open_text}."))
                else:
                    pointers.append(pointer("EX-3", "does not apply", f"The record shows the case as \"{n.get('status')}\"."))
            elif k == "publication date":
                limit = (date.fromisoformat(counted) + timedelta(days=PUBLICATION_DAYS)).isoformat()
                after = days_between(counted, n["publication_at"][:10])
                set_before = n["set_on"] < req["received_at"][:10]
                if set_before and n["publication_at"][:10] <= limit:
                    edge = ", the 84th day, which is within" if n["publication_at"][:10] == limit else ", within the 12 weeks"
                    pointers.append(pointer("EX-5", "may be exempt", (
                        f"Publication date {long_date(n['publication_at'])}, set on {long_date(n['set_on'])}, {after} days after the "
                        f"request counts as received{edge}.")))
                else:
                    why = (f"{after} days after the request counts as received, {after - PUBLICATION_DAYS} "
                           f"day{'' if after - PUBLICATION_DAYS == 1 else 's'} past the 12 weeks, whose last day is "
                           f"{long_date(limit)}" if set_before else "set after the request was received")
                    pointers.append(pointer("EX-5", "does not apply", (
                        f"Publication date {long_date(n['publication_at'])}, set on {long_date(n['set_on'])}: {why}.")))
            elif k == "published":
                pointers.append(pointer("EX-7", "may be exempt", f"Already published: {n.get('text')}"))
            elif k == "safety note":
                pointers.append(pointer("EX-8", "may be exempt", "The record's safety note says that release would put a "
                                                                 "person at risk."))
        if rec.get("author_team") == "legal":
            pointers.append(pointer("EX-4", "may be exempt", f"{rec['id']} is a note by the authority's legal team."))
        standings = [p["standing"] for p in pointers]
        if "disagree" in standings:
            mark = "disagree"
        elif "rules silent" in standings:
            mark = "rules silent"
        elif "may be exempt" in standings:
            mark = "may be exempt"
        else:
            mark = "release"
        minutes = rec.get("items", 0) * rec.get("minutes_each", 0)
        may = [p["exemption"] for p in pointers if p["standing"] == "may be exempt"]
        return {"record_id": rec["id"], "title": rec.get("title"), "dated": rec.get("dated"),
                "dated_written_out": long_date(rec["dated"]), "team": rec.get("team"),
                "system_of_origin": rec.get("system_of_origin"), "people_named": people,
                "items": rec.get("items"), "minutes_each": rec.get("minutes_each"), "minutes": minutes,
                "hours": float(_hours(minutes)), "exemptions_pointed_to": pointers, "mark_worked_out": mark,
                "sentence": (f"{rec.get('title')}, {long_date(rec['dated'])}: "
                             + ("; ".join(f"{p['exemption']} {p['standing']}" for p in pointers if p["standing"] != "does not apply")
                                or "no exemption the records point to") + f". Mark: {mark}.")}

    def review(req: dict) -> dict:
        counted, moved, why = day_counted_from(req["received_at"])
        due = add_working_days(counted, WORKING_DAYS)
        t = today()
        if t <= due:
            left, overdue = working_days_after(t, due), False
        else:
            left, overdue = -working_days_after(due, t), True
        recs = records_of(req)
        measured = [record_measure(r, req, counted, recs) for r in recs]
        qualified = sorted({p["exemption"] for m in measured for p in m["exemptions_pointed_to"]
                            if p["exemption"] in QUALIFIED and p["standing"] in ("may be exempt", "disagree")})
        extended = add_working_days(due, WORKING_DAYS) if qualified else None
        total_min = sum(m["minutes"] for m in measured)
        total = _hours(total_min)
        if not measured:
            hours_sentence = "No record is held, so there are no hours to count."
            cost = "does not apply"
        else:
            each = "; ".join(f"{m['record_id']} {m['items']} x {m['minutes_each']} minutes, {_h(_hours(m['minutes']))} hours"
                             for m in measured)
            if total > HOURS_LIMIT:
                cost = "may be exempt"
                hours_sentence = f"{each}: {_h(total)} hours in total, more than 18. The cost limit applies (EX-6)."
            elif total == HOURS_LIMIT:
                cost = "does not apply"
                hours_sentence = (f"{each}: {_h(total)} hours in total, exactly on the limit of 18, which is within it. "
                                  "EX-6 does not apply.")
            else:
                cost = "does not apply"
                hours_sentence = f"{each}: {_h(total)} hours in total, within the limit of 18. EX-6 does not apply."
        skipped = holidays_between(counted, due)
        why = why + (f" {join(skipped)} {'is' if len(skipped) == 1 else 'are'} not counted as a working day." if skipped else "")
        if overdue:
            deadline_sentence = (f"{why} Due {long_date(due)}, the 20th working day after {long_date(counted)}. Overdue by "
                                 f"{_days(-left)}.")
        elif left == 0:
            deadline_sentence = (f"{why} Due {long_date(due)}, the 20th working day after {long_date(counted)}: due on the day "
                                 "of the review, 0 working days left, not overdue.")
        else:
            deadline_sentence = (f"{why} Due {long_date(due)}, the 20th working day after {long_date(counted)}: {_days(left)} "
                                 "left, not overdue.")
        naming = [n for n in req.get("search_notes", []) if n.get("other_body")]
        others = [n["other_body"] for n in naming]
        not_held = None
        if not measured:
            not_held = ("No record held by the authority answers the request, so it is not held (IR-4). Not held is not a "
                        "refusal: no exemption is applied."
                        + "".join(f" The note from {n['from']} names another body that holds the information: "
                                  f"{n['other_body']}." for n in naming))
        requester = req.get("requester") or {}
        named = {p["resident_id"]: p for m in measured for p in m["people_named"]}
        vulnerable = [p for p in named.values() if p["vulnerability_flag"]]
        silent = [p["fact"] for m in measured for p in m["exemptions_pointed_to"] if p["standing"] == "rules silent"]
        return {**received_only(req), "records_found": recs, "added_by_the_authority": {
            "day_of_the_review": long_date(t),
            "received_written_out": long_time(req["received_at"]),
            "requester": ({**person(requester["resident_id"]), "description": requester.get("description")}
                          if requester.get("resident_id") else {"description": requester.get("description")}),
            "counts_as_received": counted, "counts_as_received_written_out": long_date(counted),
            "clock_moved": moved, "clock_sentence": why,
            "due_date": due, "due_written_out": long_date(due),
            "working_days_left": left, "overdue": overdue, "deadline_sentence": deadline_sentence,
            "qualified_exemptions_that_may_apply": qualified,
            "extended_due_date": extended, "extended_due_written_out": long_date(extended) if extended else None,
            "extension_sentence": (f"IR-2: a public interest test may be needed for {join(qualified)}, so the due date may be "
                                   f"extended once, to {long_date(extended)}, if the requester is told before "
                                   f"{long_date(due)}. The information officer decides whether to extend." if extended else
                                   "No qualified exemption may apply, so IR-2 gives no extended date."),
            "hours_per_record": [{"record_id": m["record_id"], "items": m["items"], "minutes_each": m["minutes_each"],
                                  "hours": m["hours"]} for m in measured],
            "hours_in_total": float(total), "hours_limit": 18, "cost_limit": cost, "hours_sentence": hours_sentence,
            "records_measured": measured,
            "marks_by_record": {m["record_id"]: m["mark_worked_out"] for m in measured},
            "not_held_sentence": not_held, "other_body_named": others[0] if others and not measured else None,
            "vulnerable_residents": [{"resident_id": p["resident_id"], "name": p["name"], "reason": p["vulnerability_reason"]}
                                     for p in vulnerable],
            "vulnerability_sentence": (" ".join(f"The registry flags {p['resident_id']} {p['name']} as vulnerable: "
                                                f"{p['vulnerability_reason']}." for p in vulnerable) if vulnerable else
                                       "No person named in the records has a vulnerability flag in the registry."),
            "exemptions_silent_sentence": (" ".join(dict.fromkeys(silent)) if silent else
                                           "The exemptions cover every record of this request."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/information-rules", "get_information_request_rules",
         "Get the deadline rules IR-1 to IR-4 and the exemptions EX-1 to EX-8",
         "Read the information request rules: the deadline rules IR-1 to IR-4 and the exemptions EX-1 to EX-8, each with its "
         "id, title and words, and for an exemption whether it is qualified (needs a public interest test: EX-2, EX-3, "
         "EX-4). On a limit: a request received at 17:00 exactly counts that day; a request due on the day of the review has "
         "0 days left and is not overdue; a publication date on the 84th day after the request counts as received is within "
         "EX-5; exactly 18 hours is within the cost limit. It judges no request.")
    def get_information_request_rules():
        rules = list(d().get("cs_information_rules", {}).values())
        exemptions = list(d().get("cs_exemptions", {}).values())
        return listing(rules, exemptions=exemptions, sentence="The deadline rules are IR-1 to IR-4 and the exemptions are "
                                                              "EX-1 to EX-8.")

    @reg(app, "get", "/information-requests", "list_information_requests", "List or search the information requests",
         "List the information requests as received: id, the date and time received, the requester (a resident id, or a "
         "description such as a reporter), the channel (email or online), the text, the status (open, answered, withdrawn) "
         "and the outcome of a closed request. Filters, both optional: status and words, matching any word over the id and "
         "the text. A list that finds nothing answers 200 with an empty list and a sentence. Saved reviews are not listed: "
         "drafts_on_file only counts them. It reads only.")
    def list_information_requests(
            status: str | None = Query(None, description="Only requests with this status, for example open."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q or ""))
        items = [received_only(r) for r in d().get("cs_information_requests", {}).values()
                 if (not status or flat(r.get("status")) == flat(status))
                 and (not want or want & set(words(f"{r['id']} {r.get('text', '')}")))]
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every request"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The case system holds no information request that "
                                        "matches."))

    @reg(app, "get", "/information-requests/{information_request_id}", "get_information_request",
         "Get one information request as received",
         "Read one information request as received: id, the date and time received, the requester, the channel, the text, "
         "the status, the outcome of a closed request and the notes the search left (for example a note that another body "
         "holds the information). Nothing is worked out here: the review works the deadline, the hours and the exemptions "
         "out. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_information_request(information_request_id: str = foi_p):
        return received_only(foi_or_404(information_request_id))

    @reg(app, "get", "/information-requests/{information_request_id}/review", "get_information_request_review",
         "Get one information request with its records, deadline, hours and exemptions worked out",
         "Read one information request whole, in one call. First the request as received and the records the search found "
         "(DOC-), each with its title, date, team, system of origin, the count of items and the minutes for each, the people "
         "it names and its notes as recorded (a case's status, a publication date and when it was set, a consent or an "
         "authority to act, a safety note), and its author's team. Then, under added_by_the_authority: the requester with "
         "the registry's record; the day the request counts as received and why it moved (after 17:00, or a Saturday, a "
         "Sunday or a holiday of Meridia, moves it to the next working day; 17:00 exactly does not); the due date, the 20th "
         "working day after; the working days left after the day of the review up to and including the due date, and "
         "overdue (a request due on the day of the review has 0 days left and is not overdue); where a qualified exemption "
         "(EX-2, EX-3, EX-4) may apply, the extended due date under IR-2; the hours per record (items times minutes) and in "
         "total against 18 (exactly 18 is within the limit); for each record each exemption the records point to with a "
         "standing (may be exempt, does not apply, disagree, rules silent) and the fact it turns on, and the record's mark "
         "worked out (release, may be exempt, disagree, rules silent); the sentence that the request is not held when no "
         "record answers it, with any other body a note names (IR-4: never a refusal, no exemption applied); each person "
         "named with a vulnerability flag and the registry's reason; and the sentence where the exemptions hold nothing for "
         "the case. EX-1 covers only a living person: a record of a person who has died stands as rules silent. EX-5 does "
         "not apply when the publication date is more than 84 days after the request counts as received. It releases and "
         "refuses nothing. An id the system does not hold answers 404 with the id written out.")
    def get_information_request_review(information_request_id: str = foi_p):
        return review(foi_or_404(information_request_id))

    @reg(app, "get", "/information-requests/{information_request_id}/reviews", "list_information_request_reviews",
         "List the reviews saved on an information request",
         "Read every review saved on one information request, oldest first, each with its version number, who wrote it and "
         "when, its rows (record or point, what the records show, exemption or rule, source, mark), its proposal and its "
         "summary. A saved review is a proposal for the information officer, not a decision. With none saved the list is "
         "empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_information_request_reviews(information_request_id: str = foi_p):
        r = foi_or_404(information_request_id)
        items = r.get("review_drafts", [])
        return listing(items, information_request_id=r["id"], sentence=(
            f"{len(items)} saved review{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No review is saved on {r['id']}."))

    @reg(app, "post", "/information-requests/{information_request_id}/reviews", "save_information_request_review",
         "Save an information request review for the information officer (draft)",
         "Save the review of one information request: one row for each record or point (the deadline first, then the hours), "
         "each with what the records show, the exemption or rule, the source and a mark (release, may be exempt, does not "
         "apply, not held, recorded, disagree, rules silent, vulnerable resident), the proposal (for the information officer, "
         "release; partial release; refuse; not held; the records disagree; for the information governance manager, the "
         "exemptions do not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It changes nothing else: the request's status stays as it was, and nothing "
         "is released or refused. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above or no row is sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_information_request_review(body: InformationRequestReview, information_request_id: str = foi_p):
        r = foi_or_404(information_request_id)
        v = st.add_draft(r, "review_drafts", {"information_request_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "information_request_id": r["id"], "draft": v,
                "message": (f"Review version {v['version']} is saved on {r['id']} as a draft. The request itself is unchanged "
                            "and nothing was released or refused.")}

    @reg(app, "get", "/records-held/{record_id}", "get_record_held", "Get one record held",
         "Read one record held that a search found for an information request: id, the request, title, date, team, system "
         "of origin, the count of items and the minutes for each, the people it names and its notes as recorded. An id the "
         "system does not hold answers 404 with the id written out. It reads only.")
    def get_record_held(record_id: str = Path(..., description="The record's id, for example DOC-6401.")):
        rec = d().get("cs_records_held", {}).get(record_id.strip().upper())
        if rec is None:
            raise not_found("record held", record_id, "The case system holds no record with that id.")
        return {**rec, "dated_written_out": long_date(rec["dated"])}
