"""Licensing, the papers of a premises before a visit: the raw reads a reader of the history needs, and the figures the
system works out from what the reader found. Registered on the licensing app by licensing_visits.register.

The raw reads: an inspection booking with the list of the papers of its premises (id, kind, date, author, no text); the
text of one paper; the texts of a run of papers, or of every paper; a licence with its conditions as text; and the
follow-ups the licensing team recorded as open at a premises. None of them says what matters for the visit, whether a
finding repeats an earlier one, whether a follow-up is still open or whether a paper is about these premises.

Given what a reader found (each earlier finding with its paper, the date as the paper writes it and its heading in the
inspection standard; each follow-up the reader says is still open, with the date the paper gives for it), one operation
works out the figures: the days from each visit to the day the inspection is booked for, which follow-ups are past
their date on that day, how often each heading falls in the period the policy counts (FU-6: on or after the same date
24 months before), and when each condition of the licences at the premises falls due. It also gives the booking, the
business the registry holds at the premises against the one the booking names, the licences and the violation reports
open there, as the records hold them. Sums and dates only: it reads no paper and marks nothing.
"""

from __future__ import annotations

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_registry import business_of, business_of_premises, premises_of, staff_of
from .cases_review import read_page_date
from .licensing_shared import join, same_date_months_before

PERIOD_MONTHS = 24



def conditions_of(data: dict, licence_id: str) -> list:
    """The conditions of one licence as text, in the order of their ids."""
    return sorted((c for c in data.get("lc_licence_condition_texts", {}).values() if c["licence_id"] == licence_id),
                  key=lambda c: c["id"])

def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def papers_of(data: dict, premises_id: str) -> list[dict]:
    """The papers of a premises in date order, then by id."""
    return sorted([p for p in data.get("lc_premises_papers", {}).values() if p["premises_id"] == premises_id],
                  key=lambda p: (p["dated"], p["id"]))


def paper_listed(p: dict, number: int) -> dict:
    """A paper as the list gives it: id, number, kind, date and author, and no text."""
    return {"id": p["id"], "number": number, "kind": p["kind"], "dated": p["dated"],
            "dated_written_out": long_date(p["dated"]), "author": p["author"]}


def paper_text(p: dict, number: int) -> dict:
    return {**paper_listed(p, number), "text": p["text"]}


def booking_as_made(data: dict, b: dict) -> dict:
    """The booking as made, with the premises and the businesses the registry holds there, and no worked-out part."""
    prem = premises_of(data, b["premises_id"]) or {}
    named = business_of(data, b.get("business_id")) or {}
    inspector = staff_of(data, b.get("inspector_id")) or {}
    return {"id": b["id"], "premises_id": b["premises_id"], "address": prem.get("address"), "district": prem.get("district"),
            "business_id": b.get("business_id"), "business_named": named.get("trading_name"), "kind": b["kind"],
            "purpose": b["purpose"], "booked_for": b["booked_for"], "booked_for_written_out": long_date(b["booked_for"]),
            "booked_on": b["booked_on"], "inspector_id": b.get("inspector_id"), "inspector": inspector.get("name"),
            "booked_by": b.get("booked_by"), "status": b.get("status"),
            "businesses_the_registry_holds_there": [{"id": x["id"], "trading_name": x["trading_name"]}
                                                    for x in business_of_premises(data, b["premises_id"])],
            "licences_at_the_premises": sorted(x["id"] for x in data.get("lc_licences", {}).values()
                                               if x.get("premises_id") == b["premises_id"] and x.get("status") == "issued")}


class FindingFound(ForgivingModel):
    paper_id: str = Field(..., description="The paper the finding is on, by its id, for example PBP-6104.")
    date_as_written: str = Field(..., description=(
        "The date of the visit exactly as the paper writes it, for example 26 November 2026 or 26 November. A date with "
        "no year is read as the latest such day not after the paper's own date."))
    heading: str = Field("", description=(
        "The item of the inspection standard the finding falls under, for example IS-3. Empty or none when no item "
        "covers it."))
    what: str = Field("", description="A few words on the finding, for the answer's sentence. May be empty.")


class FollowUpFound(ForgivingModel):
    paper_id: str = Field(..., description="The paper that asks for the follow-up or promises it, by id.")
    date_as_written: str = Field("", description=(
        "The date the paper gives for it, exactly as written, for example 1 December 2026. Empty when the paper gives no "
        "date."))
    what: str = Field("", description="A few words on what is to be done. May be empty.")
    record_id: str = Field("", description="The follow-up as the licensing team recorded it, for example PFU-6231, where a "
                                           "paper names one. Empty when none.")


class BriefFiguresQuestion(ForgivingModel):
    findings: list[FindingFound] = Field(default_factory=list, description=(
        "Each earlier finding a reader found in the papers, with its paper, the date of the visit as written and its "
        "heading. May be empty."))
    follow_ups: list[FollowUpFound] = Field(default_factory=list, description=(
        "Each follow-up a reader says the papers leave open, with its paper and the date the paper gives. May be empty."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    booking_p = Path(..., description="The inspection booking's id, for example INB-5701.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def booking_or_404(booking_id: str) -> dict:
        b = d().get("lc_inspection_bookings", {}).get(booking_id.strip().upper())
        if b is None:
            raise not_found("inspection booking", booking_id, "The licensing system holds no inspection booking with "
                                                              "that id. Nothing else was looked up and nothing was saved.")
        return b

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/inspection-bookings/{booking_id}/papers", "get_inspection_booking_papers",
         "Get an inspection booking with the list of its premises' papers",
         "Read one inspection booked at premises as it was made: the premises and its address, the business the booking "
         "names, the kind (food or building), the purpose, the day booked for, the inspector and who booked it, the "
         "businesses the registry holds at the premises and the licences issued there by id. Then the list of the "
         "papers of the premises in date order, each with its id, number, kind (inspection report, letter, reply, "
         "complaint, file note), date and author, and no text. Read a paper's text to know what it says. Nothing is "
         "worked out or marked here. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_inspection_booking_papers(booking_id: str = booking_p):
        b = booking_or_404(booking_id)
        papers = papers_of(d(), b["premises_id"])
        return {**booking_as_made(d(), b), "papers": [paper_listed(p, n) for n, p in enumerate(papers, start=1)],
                "paper_count": len(papers),
                "sentence": (f"{b['id']}: a {b['kind']} inspection of {b['premises_id']}, booked for "
                             f"{long_date(b['booked_for'])}, {len(papers)} paper{'' if len(papers) == 1 else 's'} on file.")}

    @reg(app, "get", "/premises-papers/{paper_id}", "get_premises_paper", "Get the text of one paper of a premises",
         "Read one paper of a premises as it was written: its id, kind, date, author, the premises it is filed on, and "
         "its text in the words of whoever wrote it. A quote is taken from the text. Nothing is worked out or marked "
         "here, and nothing says whether the paper is about the premises it is filed on. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_premises_paper(paper_id: str = Path(..., description="The paper's id, for example PBP-6104.")):
        p = d().get("lc_premises_papers", {}).get(paper_id.strip().upper())
        if p is None:
            raise not_found("paper of a premises", paper_id, "The licensing system holds no paper with that id. Nothing "
                                                             "else was looked up.")
        number = [x["id"] for x in papers_of(d(), p["premises_id"])].index(p["id"]) + 1
        return {**paper_text(p, number), "premises_id": p["premises_id"]}

    @reg(app, "get", "/inspection-bookings/{booking_id}/paper-texts", "read_premises_papers",
         "Read the texts of a run of the papers of a booking's premises, or of every paper",
         "Read one inspection booking as it was made and the text of each paper of its premises from the first number to "
         "the last, in date order, each as the read of one paper gives it: id, number, kind, date, author and text. With "
         "no numbers given, every paper. A number past the last paper reads up to the last paper. Nothing is worked "
         "out, ordered or marked here. An id the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def read_premises_papers(booking_id: str = booking_p,
                             first: int | None = Query(None, ge=1, description="The number of the first paper to read, "
                                                                               "from 1. Leave empty to start at 1."),
                             last: int | None = Query(None, ge=1, description="The number of the last paper to read. "
                                                                              "Leave empty to read to the last paper.")):
        b = booking_or_404(booking_id)
        papers = papers_of(d(), b["premises_id"])
        low, high = first or 1, last or len(papers)
        out = [paper_text(p, n) for n, p in enumerate(papers, start=1) if low <= n <= high]
        return {**booking_as_made(d(), b), "paper_count": len(papers), "papers": out,
                "sentence": (f"{b['id']}: papers {low} to {min(high, len(papers))} of {len(papers)}, {len(out)} read."
                             if out else f"{b['id']}: no paper in that run.")}

    @reg(app, "get", "/licence-conditions/{licence_id}", "get_licence_conditions",
         "Get a licence with its conditions as text",
         "Read one licence as issued: the business and the holder it names, the kind, the premises, the day it was "
         "issued and the day it expires, and each of its conditions by id in the words of the licence. A licence with "
         "no condition gives an empty list. Nothing is worked out here: when a condition falls due is given by the "
         "figures of a booking. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_licence_conditions(licence_id: str = Path(..., description="The licence's id, for example LIC-5201.")):
        x = d().get("lc_licences", {}).get(licence_id.strip().upper())
        if x is None:
            raise not_found("licence", licence_id, "The licensing system holds no licence with that id. Nothing else was "
                                                   "looked up.")
        conditions = conditions_of(d(), x["id"])
        return {"id": x["id"], "business_id": x["business_id"], "holder_resident_id": x["holder_resident_id"],
                "holder_name": x["holder_name"], "kind": x["kind"], "premises_id": x["premises_id"],
                "status": x["status"], "issued_on": x["issued_on"], "expires_on": x["expires_on"],
                "conditions": [{"id": c["id"], "words": c["words"]} for c in conditions],
                "sentence": (f"{x['id']}, a {x['kind']} held by {x['business_id']}, "
                             f"{len(conditions)} condition{'' if len(conditions) == 1 else 's'}.")}

    @reg(app, "get", "/premises-follow-ups", "list_premises_follow_ups",
         "List the follow-ups recorded as open at a premises",
         "List the follow-ups the licensing team recorded as open at one premises, each with its id, what is to be "
         "done, the report it follows, the day it was recorded and its due date as recorded. A follow-up recorded as "
         "closed is not listed. What the record says is not checked against any paper. A premises with none gives an "
         "empty list and a sentence. It reads only.")
    def list_premises_follow_ups(premises_id: str = Query(..., description="The premises id, for example PRM-1118.")):
        pid = premises_id.strip().upper()
        items = sorted([x for x in d().get("lc_premises_follow_ups", {}).values()
                        if x["premises_id"] == pid and x["status"] == "open"], key=lambda x: x["id"])
        return listing([{k: v for k, v in x.items() if k not in ("closed_on", "closing_note")} for x in items],
                       premises_id=pid, sentence=(f"{len(items)} follow-up{'' if len(items) == 1 else 's'} recorded as "
                                                  f"open at {pid}." if items else
                                                  f"No follow-up is recorded as open at {pid}."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/inspection-bookings/{booking_id}/figures", "work_out_brief_figures",
         "Work out the dates and counts of a pre-inspection brief (reads only)",
         "Given what a reader found in the papers of one booking's premises, work out the figures. For each earlier "
         "finding (its paper, the date of the visit as the paper writes it, its heading in the inspection standard): "
         "the date read and written out, whether the date as given is on that paper, the days from the visit to the day "
         "the inspection is booked for, and whether the visit falls in the period FU-6 counts, on or after the same date "
         f"{PERIOD_MONTHS} months before the day booked for. For each heading: the findings given in the period and "
         "whether it recurs (two or more). For each follow-up the reader says is open (its paper, the date the paper "
         "gives): the date read, whether it is past on the day booked for and by how many days, and the follow-up as "
         "recorded where one is named. Then, as the records hold them: the booking, the business the registry holds at "
         "the premises against the one the booking names, the licences issued there with their expiry and when each "
         "condition falls due, the violation reports open there and the follow-ups recorded as open. Last, every id "
         "given that the system does not hold or that is not a paper of these premises. It reads no paper, marks "
         "nothing and saves nothing. An id the system does not hold answers 404 with the id written out.")
    def work_out_brief_figures(body: BriefFiguresQuestion, booking_id: str = booking_p):
        data = d()
        b = booking_or_404(booking_id)
        pid, visit = b["premises_id"], b["booked_for"]
        papers = {p["id"]: p for p in papers_of(data, pid)}
        standard = data.get("lc_inspection_standard", {})
        records = data.get("lc_premises_follow_ups", {})
        not_held: list[str] = []
        start = same_date_months_before(visit, PERIOD_MONTHS)

        def paper(ident: str):
            p = papers.get(_plain(ident).upper())
            if p is None:
                not_held.append(_plain(ident).upper())
            return p

        findings = []
        for n, f in enumerate(body.findings, start=1):
            p = paper(f.paper_id)
            heading = _plain(f.heading).upper()
            if heading in ("", "NONE"):
                heading = ""
            elif heading not in standard:
                not_held.append(heading)
            read = read_page_date(f.date_as_written, p["dated"] if p else visit)
            on = bool(p) and _plain(f.date_as_written) in _plain(p["text"])
            row = {"number": n, "paper_id": _plain(f.paper_id).upper(), "date_as_written": f.date_as_written,
                   "heading": heading or None, "what": f.what, "date": read,
                   "date_written_out": long_date(read) if read else None, "on_the_paper": on,
                   "days_before_the_visit": days_between(read, visit) if read else None,
                   "in_the_period": bool(read) and start <= read <= visit}
            if read:
                row["sentence"] = (f"The visit of {long_date(read)} ({row['paper_id']}) is {row['days_before_the_visit']} "
                                   f"days before the day booked for, {long_date(visit)}, "
                                   + ("inside" if row["in_the_period"] else "outside")
                                   + f" the period that starts on {long_date(start)}.")
            else:
                row["sentence"] = f"{_plain(f.date_as_written)} on {row['paper_id']} is not a date the system can read."
            if p and not on:
                row["sentence"] += f" The words {_plain(f.date_as_written)} are not on {row['paper_id']}."
            findings.append(row)

        headings = []
        for h in dict.fromkeys(x["heading"] for x in findings if x["heading"]):
            inside = [x["number"] for x in findings if x["heading"] == h and x["in_the_period"]]
            item = standard.get(h, {})
            headings.append({"heading": h, "item": item.get("item"), "severity": item.get("severity"),
                             "count_in_the_period": len(inside), "numbers_in_the_period": inside,
                             "recurs": len(inside) >= 2,
                             "sentence": (f"{h} ({item.get('severity')}): {len(inside)} finding"
                                          f"{'' if len(inside) == 1 else 's'} in the period from {long_date(start)} to "
                                          f"{long_date(visit)}" + (", so it recurs." if len(inside) >= 2 else "."))})

        follow_ups = []
        for n, f in enumerate(body.follow_ups, start=1):
            p = paper(f.paper_id)
            rid = _plain(f.record_id).upper()
            rec = records.get(rid) if rid else None
            if rid and rec is None:
                not_held.append(rid)
            written = _plain(f.date_as_written)
            read = read_page_date(written, p["dated"] if p else visit) if written else None
            on = bool(p) and bool(written) and written in _plain(p["text"])
            past = bool(read) and read < visit
            row = {"number": n, "paper_id": _plain(f.paper_id).upper(), "date_as_written": f.date_as_written,
                   "what": f.what, "date": read, "date_written_out": long_date(read) if read else None,
                   "on_the_paper": on, "past_on_the_day_booked_for": past,
                   "days_past": days_between(read, visit) if past else 0,
                   "record_id": rid or None, "record_status": rec["status"] if rec else None,
                   "record_closed_on": long_date(rec["closed_on"]) if rec and rec.get("closed_on") else None,
                   "record_closing_note": rec.get("closing_note") if rec else None}
            if not written:
                said = f"{row['paper_id']} gives no date for it."
            elif not read:
                said = f"{written} on {row['paper_id']} is not a date the system can read."
            elif past:
                said = (f"Due {long_date(read)} ({row['paper_id']}): past on the day booked for, {long_date(visit)}, by "
                        f"{row['days_past']} day{'' if row['days_past'] == 1 else 's'}.")
            else:
                said = f"Due {long_date(read)} ({row['paper_id']}): not past on the day booked for, {long_date(visit)}."
            if written and p and not on:
                said += f" The words {written} are not on {row['paper_id']}."
            if rec:
                record = f"{rid} is recorded as {rec['status']}" + (
                    f" on {long_date(rec['closed_on'])}: {rec['closing_note']}" if rec.get("closed_on") else "")
                said += " " + (record if record.endswith(".") else record + ".")
            row["sentence"] = said
            follow_ups.append(row)

        named = business_of(data, b.get("business_id")) or {}
        held = business_of_premises(data, pid)
        prem = premises_of(data, pid) or {}
        agree = b.get("business_id") in [x["id"] for x in held]
        if agree:
            business_sentence = (f"{pid}, {prem.get('address')}, {prem.get('district')}; the registry holds "
                                 f"{named.get('id')} {named.get('trading_name')} there, the business the booking names.")
        else:
            there = join([f"{x['id']} {x['trading_name']}" for x in held]) if held else "no business"
            business_sentence = (f"The booking names {b.get('business_id')} {named.get('trading_name')} at {pid}, "
                                 f"{prem.get('address')}; the registry holds {there} there. The two records disagree; "
                                 "neither is chosen.")

        licences = []
        for x in sorted([x for x in data.get("lc_licences", {}).values()
                         if x.get("premises_id") == pid and x.get("status") == "issued"], key=lambda x: x["id"]):
            conditions = []
            for c in conditions_of(data, x["id"]):
                if c["falls_due"] == "each inspection":
                    when, said = visit, f"{c['id']} falls due at each inspection: on {long_date(visit)}, the day booked for."
                else:
                    when, said = None, f"{c['id']} has no date: it holds at all times."
                conditions.append({"condition_id": c["id"], "falls_due": when,
                                   "falls_due_written_out": long_date(when) if when else None, "sentence": said})
            expired = x["expires_on"] < visit
            licences.append({"licence_id": x["id"], "kind": x["kind"], "business_id": x["business_id"],
                             "expires_on": x["expires_on"], "expires_written_out": long_date(x["expires_on"]),
                             "expires_before_the_visit": expired, "conditions": conditions,
                             "sentence": (f"{x['id']}, a {x['kind']} held by {x['business_id']}, "
                                          + (f"expired on {long_date(x['expires_on'])}, before the day booked for"
                                             if expired else f"expires on {long_date(x['expires_on'])}")
                                          + (": " + " ".join(c["sentence"] for c in conditions) if conditions
                                             else ", with no condition."))})
        licences_sentence = (" ".join(x["sentence"] for x in licences) if licences
                             else f"No licence issued at {pid} is held.")

        open_reports = sorted([x for x in data.get("lc_violation_reports", {}).values()
                               if x.get("premises_id") == pid and x.get("status") == "open"], key=lambda x: x["id"])
        reports_sentence = ("Open at " + pid + ": " + "; ".join(
            f"{x['id']}, {x['kind']}, reported on {long_date(x['reported_on'])} against {x['business_id']}"
            for x in open_reports) + ".") if open_reports else f"No violation report is open at {pid}."

        recorded = []
        for x in sorted([x for x in records.values() if x["premises_id"] == pid and x["status"] == "open"],
                        key=lambda x: x["id"]):
            past = x["due_on"] < visit
            recorded.append({"id": x["id"], "what": x["what"], "due_on": x["due_on"],
                             "due_written_out": long_date(x["due_on"]), "past_on_the_day_booked_for": past,
                             "sentence": (f"{x['id']}, {x['what']}, recorded as open, due {long_date(x['due_on'])}"
                                          + (", past on the day booked for." if past else "."))})

        inspector = staff_of(data, b.get("inspector_id")) or {}
        booker = staff_of(data, b.get("booked_by")) or {}
        not_held = list(dict.fromkeys(not_held))
        return {
            "booking_id": b["id"], "premises_id": pid, "day_of_the_figures": long_date(today()),
            "day_booked_for": visit, "booked_for_written_out": long_date(visit),
            "booking_sentence": (f"{b['id']}, a {b['kind']} inspection ({b['purpose']}) of {pid}, {prem.get('address')}, "
                                 f"booked for {long_date(visit)} with {inspector.get('id')} {inspector.get('name')}, "
                                 f"{inspector.get('role')}; booked on {long_date(b['booked_on'])} by {booker.get('id')} "
                                 f"{booker.get('name')}."),
            "business": {"named": b.get("business_id"), "held": [x["id"] for x in held], "agree": agree,
                         "sentence": business_sentence},
            "licences": licences, "licences_sentence": licences_sentence,
            "violation_reports_open": [x["id"] for x in open_reports], "violation_reports_sentence": reports_sentence,
            "recorded_follow_ups_open": recorded,
            "period_starts": start, "period_starts_written_out": long_date(start),
            "period_sentence": (f"A finding counts again when its visit is on or after {long_date(start)}, "
                                f"{PERIOD_MONTHS} months before the day booked for (FU-6)."),
            "findings": findings, "headings": headings, "follow_ups": follow_ups, "ids_not_held": not_held,
            "sentence": (f"{b['id']}: {len(findings)} finding{'' if len(findings) == 1 else 's'}, "
                         f"{sum(1 for h in headings if h['recurs'])} heading{'' if sum(1 for h in headings if h['recurs']) == 1 else 's'} "
                         f"recurring, {sum(1 for f in follow_ups if f['past_on_the_day_booked_for'])} follow-up"
                         f"{'' if sum(1 for f in follow_ups if f['past_on_the_day_booked_for']) == 1 else 's'} past "
                         "their date." + (f" Not held: {join(not_held)}." if not_held else " Every id given is held."))}
