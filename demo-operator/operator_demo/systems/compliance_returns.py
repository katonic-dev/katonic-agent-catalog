"""Compliance, the returns part: the returns owed to the Meridia Communications Authority, the format of each, every figure a
format asks for worked out from the records, and the drafts of a return."""

from __future__ import annotations

import copy
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..seed_common import long_date, long_time, minutes_between, working_days_after, days_between
from ..seed_compliance import MAJOR_LINES, MAJOR_MINUTES, REPORT_HOURS
from .compliance_common import DRAFT_NOTE, clean_proposal, days_from, days_words, n_of, one_decimal, percent

RETURN_MARK = Literal["filled", "cannot be told", "not stated", "disagree", "for the officer", "format unclear", "not major"]
RETURN_PROPOSAL = Literal["for the compliance officer to check and submit", "for the compliance officer, with items to settle first",
                          "for the compliance officer, no report is due"]
NO_REPORT = "for the compliance officer, no report is due"
IN_TIME_WORKING_DAYS = 2   # RF-3
FINAL_RESPONSE_DAYS = 30   # RF-6


class ReturnRow(ForgivingModel):
    item: str = Field(..., min_length=1, description="The format item the row is for, for example RF-3. For a record a person must look "
                                                     "at, the record's id, for example OUT-7704.")
    figure_or_text: str = Field("-", description="The figure or the text the item is filled with, as the system gave it. A hyphen "
                                                 "when the item is not filled.")
    working_and_records: str = Field("-", description="The system's working in full and the records it rests on. Where the records do "
                                                      "not hold the item, the system's reason.")
    mark: RETURN_MARK = Field(..., description="filled: the item is filled with the system's figure. cannot be told: the records do not "
                              "hold it. not stated: the record does not state it (no cause recorded). disagree: two records give two "
                              "accounts. for the officer: a record the compliance officer must look at before the figure stands. format "
                              "unclear: the format does not define its own term. not major: the outage is under the size of RF-11.")


class ReturnDraft(ForgivingModel):
    rows: list[ReturnRow] = Field(..., min_length=1, description="One row for each item of the format, in its order, and one for each "
                                  "record a person must look at. For an outage that is not major, the one row for RF-11.")
    not_held: list[str] = Field(default_factory=list, description="What the records do not hold, one item to a line. Empty when they "
                                                                  "hold every item.")
    proposal: RETURN_PROPOSAL = Field(..., description="for the compliance officer to check and submit: every item is filled and nothing "
                                      "is open. for the compliance officer, with items to settle first: a row is not filled or a record "
                                      "must be looked at. for the compliance officer, no report is due: the outage is not major. Send "
                                      "the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, RETURN_PROPOSAL.__args__)


class Submission(ForgivingModel):
    submitted_by: Name = Field(..., min_length=1, description="The name of the compliance officer who checked and submitted the return. "
                                                             "Required. Never an agent.")
    draft_version: int = Field(..., ge=1, description="The version of the saved draft that is submitted, as the save returned it.")


def _avg_hours(total_minutes: int, count: int) -> str:
    return one_decimal(Decimal(total_minutes) / Decimal(60 * count)) if count else ""


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    ret_p = Path(..., description="The return's id, for example RET-5501.")

    def return_or_404(rid: str) -> dict:
        r = d()["cp_returns"].get(rid.strip().upper())
        if r is None:
            raise not_found("return", rid, "The compliance system holds no return with that id. Nothing else was looked up and "
                                           "nothing was saved.")
        return r

    def header(r: dict) -> dict:
        n = days_from(today(), r["due"])
        due_words = long_time(r["due"]) if "T" in r["due"] else long_date(r["due"])
        out = {k: copy.deepcopy(v) for k, v in r.items() if k != "drafts"}
        out.update({"drafts_on_file": len(r.get("drafts", [])), "due_written_out": due_words,
                    "days_from_the_operator_date_to_the_due_date": n,
                    "due_sentence": f"{r['id']} is due {'by' if 'T' in r['due'] else 'on'} {due_words}, {days_words(n)}, by the "
                                    f"system's count ({r['obligation']})."})
        return out

    def fmt(r: dict) -> dict:
        return d()["cp_formats"][r["format_id"]]

    # ------------------------------------------------------------ what the system works out
    def outage_with_notes(oid: str, tickets_in_quarter: int | None = None) -> dict:
        o = d()["as_outages"][oid]
        whole = [t for t in d()["as_tickets"].values() if t.get("outage_id") == oid]
        notes = [{"ticket_id": t["id"], "note_id": n["id"], "author": n["author"], "date": n["date"],
                  "date_written_out": long_time(n["date"]), "text": n["text"]} for t in whole for n in t.get("note", [])]
        recorded = "planned" if o["planned"] else "unplanned"
        parts = [f"{oid} is recorded by {o.get('recorded_by', 'the assurance system')} as {recorded}: from {long_time(o['start'])} to "
                 f"{long_time(o['end'])}, {n_of(o['minutes'], 'minute')}."]
        if tickets_in_quarter is not None:
            parts.append(f"{n_of(tickets_in_quarter, 'fault ticket')} of the quarter {'is' if tickets_in_quarter == 1 else 'are'} linked to it.")
        parts.append(f"The notes of {', '.join(t['id'] for t in whole)}, the ticket{'s' if len(whole) != 1 else ''} the assurance system "
                     "serves whole, are given as text. The system does not read them." if whole
                     else "No ticket the assurance system serves whole is linked to it, so no note is given.")
        return {"id": oid, "record": copy.deepcopy(o), "recorded_as": recorded, "tickets_linked_in_the_quarter": tickets_in_quarter,
                "tickets_served_whole": [t["id"] for t in whole], "ticket_notes": notes, "note_count": len(notes), "sentence": " ".join(parts)}

    def item(fid: str, asks: str, standing: str, figure=None, written: str = "", sentence: str = "", **extra) -> dict:
        return {"item": fid, "asks": asks, "standing": standing, "figure": figure, "figure_written": written, "sentence": sentence, **extra}

    def qos_items(r: dict) -> tuple[list, list]:
        q = d()["cp_quarter_records"]
        asks = {i["id"]: i["asks"] for i in fmt(r)["items"]}
        first, last = q["first"], q["last"]
        tickets = q["tickets"]
        linked = sorted({t[2] for t in tickets if t[2]})

        def figures(rows):
            ok = sum(1 for t in rows if working_days_after(t[0], t[1]) <= IN_TIME_WORKING_DAYS)
            return len(rows), ok, sum(minutes_between(t[0], t[1]) for t in rows)

        n, ok, mins = figures(tickets)
        without = {oid: figures([t for t in tickets if t[2] != oid]) for oid in linked}
        left = {oid: sum(1 for t in tickets if t[2] == oid) for oid in linked}
        source = "the quarter's extract of the assurance system's fault tickets"
        rf2_without = [{"outage_id": oid, "tickets_left_out": left[oid], "figure": w[0], "figure_written": f"{w[0]:,}",
                        "sentence": f"Without the {left[oid]:,} tickets linked to {oid}: {w[0]:,}."} for oid, w in without.items()]
        rf3_without = [{"outage_id": oid, "tickets_left_out": left[oid], "figure": {"count": w[1], "of": w[0], "percent": percent(w[1], w[0])},
                        "figure_written": f"{w[1]:,} of {w[0]:,}, {percent(w[1], w[0])} percent",
                        "sentence": f"Without the {left[oid]:,} tickets linked to {oid}: {w[1]:,} of {w[0]:,}, {percent(w[1], w[0])} percent."}
                       for oid, w in without.items()]
        rf4_without = [{"outage_id": oid, "tickets_left_out": left[oid], "figure": _avg_hours(w[2], w[0]),
                        "figure_written": f"{_avg_hours(w[2], w[0])} hours",
                        "sentence": f"Without the {left[oid]:,} tickets linked to {oid}: {_avg_hours(w[2], w[0])} hours."} for oid, w in without.items()]
        linked_words = (" " + " ".join(f"{left[o]:,} of them are linked to outage {o}." for o in linked)) if linked else ""
        complaints, contacts = q["complaints"], q["complaint_contacts"]
        answered = sum(1 for c in complaints if c[1] and days_between(c[0], c[1]) <= FINAL_RESPONSE_DAYS)
        gaps = []
        for region, rows in q["readings"].items():
            absent = [row[0] for row in rows if row[1] is None]
            if absent:
                gaps.append({"region": region, "first": absent[0], "last": absent[-1], "days": len(absent)})
        gap_words = "; ".join(f"the readings of the {g['region']} region are absent from {long_date(g['first'])} to {long_date(g['last'])}, "
                              f"{n_of(g['days'], 'day')}" for g in gaps)
        items = [
            item("RF-1", asks["RF-1"], "worked out", {"first": first, "last": last}, f"{long_date(first)} to {long_date(last)}",
                 f"The quarter runs from {long_date(first)} to {long_date(last)}, both days included.", records=["the return"]),
            item("RF-2", asks["RF-2"], "worked out", n, f"{n:,}",
                 f"{n:,} fault tickets were reported in the quarter, in {source}.{linked_words}", records=[source] + linked,
                 without=rf2_without),
            item("RF-3", asks["RF-3"], "worked out", {"count": ok, "of": n, "percent": percent(ok, n)},
                 f"{ok:,} of {n:,}, {percent(ok, n)} percent",
                 f"A fault is repaired within 2 working days when the day of the repair is no more than 2 working days after the day "
                 f"it was reported. Saturdays, Sundays and the public holidays of Meridia are not working days, and exactly 2 working "
                 f"days is within. {ok:,} of the {n:,} faults were repaired within 2 working days: {percent(ok, n)} percent.",
                 records=[source] + linked, without=rf3_without),
            item("RF-4", asks["RF-4"], "worked out", _avg_hours(mins, n), f"{_avg_hours(mins, n)} hours",
                 f"The average of the hours from the report to the repair of the {n:,} faults, to one decimal: {_avg_hours(mins, n)} hours.",
                 records=[source] + linked, without=rf4_without),
            item("RF-5", asks["RF-5"], "two records disagree", None, "",
                 f"Two records disagree. The care system holds {len(complaints):,} complaints received in the quarter. The contact "
                 f"history of the customer system holds {len(contacts):,} contacts marked as a complaint in the quarter. The system "
                 "chooses neither.",
                 sources=[{"system": "care", "what": "complaints received in the quarter", "figure": len(complaints), "figure_written": f"{len(complaints):,}"},
                          {"system": "customer", "what": "contacts in the contact history marked as a complaint", "figure": len(contacts),
                           "figure_written": f"{len(contacts):,}"}],
                 records=["the quarter's extract of the care system's complaints", "the quarter's extract of the customer system's contact history"]),
            item("RF-6", asks["RF-6"], "worked out", {"count": answered, "of": len(complaints), "percent": percent(answered, len(complaints))},
                 f"{answered:,} of {len(complaints):,}, {percent(answered, len(complaints))} percent",
                 f"{answered:,} of the {len(complaints):,} complaints the care system holds for the quarter were given a final response "
                 f"within 30 days of the day received: {percent(answered, len(complaints))} percent. A final response on day 30 is within. "
                 "The figure rests on the care system's count of complaints, which RF-5 leaves open.",
                 records=["the quarter's extract of the care system's complaints"], rests_on_an_open_item="RF-5"),
            item("RF-7", asks["RF-7"], "cannot be told", None, "",
                 f"Cannot be told: {gap_words}. The system gives no figure for the quarter and no estimate.",
                 cannot_be_told_because="the records do not hold it", gaps=gaps,
                 records=["the quarter's extract of the performance system's readings"]),
            item("RF-8", asks["RF-8"], "cannot be told", None, "",
                 "Cannot be told: the format does not say what makes a degradation significant, so no event can be counted. The "
                 "compliance officer settles the term.", cannot_be_told_because="the format does not define the term", records=["the format"]),
            item("RF-9", asks["RF-9"], "a rule", None, "",
                 "RF-9 leaves planned work and planned tests out of RF-2 to RF-4. The figures above leave out no ticket: none is "
                 "linked to an outage the assurance system records as planned. The system does not read the notes of the tickets. "
                 + (f"{', '.join(linked)} {'is' if len(linked) == 1 else 'are'} recorded as unplanned; the record and the notes of the "
                    "tickets are under outages, with the figures without each such outage's tickets beside RF-2, RF-3 and RF-4."
                    if linked else "No ticket of the quarter is linked to an outage."),
                 records=linked),
        ]
        return items, [outage_with_notes(oid, left[oid]) for oid in linked]

    def measure(o: dict) -> dict:
        lines, minutes = o["lines_out_at_peak"], o["minutes"]
        lines_ok, minutes_ok = lines >= MAJOR_LINES, minutes >= MAJOR_MINUTES
        major = lines_ok and minutes_ok
        on_limit = (lines == MAJOR_LINES or minutes == MAJOR_MINUTES)
        if major:
            tail = (f"Exactly {MAJOR_LINES:,} lines and exactly {MAJOR_MINUTES} minutes meet it: {o['id']} is major." if on_limit
                    else f"Both meet it: {o['id']} is major.")
        else:
            under = ([f"{lines:,} lines is under {MAJOR_LINES:,}"] if not lines_ok else []) + (
                [f"{minutes} minutes is under {MAJOR_MINUTES}"] if not minutes_ok else [])
            tail = f"{' and '.join(under).capitalize()}: {o['id']} is not major. No report is due."
        return {"lines": lines, "lines_limit": MAJOR_LINES, "lines_meet_it": lines_ok, "minutes": minutes, "minutes_limit": MAJOR_MINUTES,
                "minutes_meet_it": minutes_ok, "major": major,
                "sentence": f"{o['id']}: {lines:,} lines out at the peak for {minutes} minutes. RF-11 asks for {MAJOR_LINES:,} lines or more "
                            f"for {MAJOR_MINUTES} minutes or more, and exactly on either figure meets it. {tail}"}

    def mor_items(r: dict) -> tuple[list, list, dict]:
        o = d()["as_outages"][r["outage_id"]]
        asks = {i["id"]: i["asks"] for i in fmt(r)["items"]}
        m = measure(o)
        n = days_from(today(), r["due"])
        cause = o.get("cause_recorded")
        regions = " and ".join(o["regions"])
        items = [
            item("RF-11", asks["RF-11"], "worked out", "major" if m["major"] else "not major", "major" if m["major"] else "not major",
                 m["sentence"], records=[o["id"]]),
            (item("RF-12", asks["RF-12"], "worked out", r["due"], long_time(r["due"]),
                  f"The report is due within {REPORT_HOURS} hours of the outage's start, {long_time(o['start'])}: by {long_time(r['due'])}, "
                  f"{days_words(n)}.", records=[o["id"]]) if m["major"] else
             item("RF-12", asks["RF-12"], "a rule", None, "", f"No report is due: {o['id']} is not major by RF-11.", records=[o["id"]])),
            item("RF-13", asks["RF-13"], "worked out", {"start": o["start"], "end": o["end"], "minutes": o["minutes"]},
                 f"{long_time(o['start'])} to {long_time(o['end'])}, {o['minutes']} minutes",
                 f"From {long_time(o['start'])} to {long_time(o['end'])}: {o['minutes']} minutes, as the system counts them.", records=[o["id"]]),
            item("RF-14", asks["RF-14"], "worked out", {"lines": o["lines_out_at_peak"], "regions": o["regions"]},
                 f"{o['lines_out_at_peak']:,} lines, {regions}", f"{o['lines_out_at_peak']:,} lines out at the peak, in {regions}, as the "
                 "outage records them.", records=[o["id"]]),
            (item("RF-15", asks["RF-15"], "worked out", cause, cause, f"The cause as {o['id']} records it: {cause}", records=[o["id"]])
             if cause else item("RF-15", asks["RF-15"], "not recorded", None, "", f"No cause is recorded on {o['id']} yet.", records=[o["id"]])),
            item("RF-16", asks["RF-16"], "worked out", o["emergency_calls_affected"],
                 "affected" if o["emergency_calls_affected"] else "not affected",
                 f"{o['id']} records calls to the emergency number as {'affected' if o['emergency_calls_affected'] else 'not affected'}.",
                 records=[o["id"]]),
            item("RF-17", asks["RF-17"], "a rule", None, "",
                 f"{o['id']} is recorded as {'planned' if o['planned'] else 'unplanned'} by {o.get('recorded_by', 'the assurance system')}. "
                 "RF-17 leaves planned work and planned tests out of the report. The system does not read the notes of the outage's "
                 "tickets: they are under outages.", records=[o["id"]]),
        ]
        return items, [outage_with_notes(o["id"])], m

    def outage_ids(r: dict) -> list[str]:
        """The outages a return rests on: for the quarter's return, those its tickets are linked to; else the one outage."""
        if r["kind"] == "quality of service return":
            return sorted({t[2] for t in d()["cp_quarter_records"]["tickets"] if t[2]})
        return [r["outage_id"]]

    def changes_near(o: dict) -> list[dict]:
        """The change records of the change system that name equipment of the outage and whose planned or actual time
        falls between 24 hours before the outage's start and its end, each as the change system holds it."""
        first = (datetime.fromisoformat(o["start"]) - timedelta(hours=24)).isoformat(timespec="minutes")
        out = []
        for c in d().get("ch_requests", {}).values():
            if not set(c.get("resources") or []) & set(o["resources"]):
                continue
            spans = [(c["plannedStartTime"], c["plannedEndTime"])]
            if c.get("actualStartTime"):
                spans.append((c["actualStartTime"], c.get("actualEndTime") or c["actualStartTime"]))
            if not any(start <= o["end"] and end >= first for start, end in spans):
                continue
            times = {k: c.get(f) for k, f in (("planned_start", "plannedStartTime"), ("planned_end", "plannedEndTime"),
                                              ("actual_start", "actualStartTime"), ("actual_end", "actualEndTime"))}
            decision = c.get("decision") or {}
            out.append({"change_id": c["id"], "summary": c["summary"], "description": c.get("description", ""),
                        "category": c.get("category"), "status": c["status"], "resources": list(c["resources"]),
                        "impact": c.get("impact", ""), "customer_notice": c.get("customer_notice", ""),
                        "decision": ({"decision": decision.get("decision"), "by_role": decision.get("role"),
                                      "decided_on": decision.get("decided_on"),
                                      "decided_on_written_out": long_time(decision["decided_on"]) if decision.get("decided_on") else None}
                                     if decision else None),
                        **times, **{f"{k}_written_out": (long_time(t) if t else None) for k, t in times.items()}})
        return sorted(out, key=lambda x: (x["actual_start"] or x["planned_start"], x["change_id"]))

    def outage_as_recorded(oid: str) -> dict:
        o = d()["as_outages"][oid]
        tickets = [t for t in d()["as_tickets"].values() if t.get("outage_id") == oid]
        return {"outage_id": oid, "description": o["description"], "resources": list(o["resources"]), "regions": list(o["regions"]),
                "start": o["start"], "end": o["end"], "start_written_out": long_time(o["start"]), "end_written_out": long_time(o["end"]),
                "recorded_as": "planned" if o["planned"] else "unplanned",
                "recorded_by": o.get("recorded_by", "the assurance system"), "change_named_on_the_outage": o.get("change_id"),
                "tickets": [{"ticket_id": t["id"], "name": t["name"],
                             "notes": [{"note_id": n["id"], "author": n["author"], "date": n["date"],
                                        "date_written_out": long_time(n["date"]), "text": n["text"]} for n in t.get("note", [])]}
                            for t in tickets],
                "changes_on_its_equipment": changes_near(o)}

    def data_of(r: dict) -> dict:
        if r["kind"] == "quality of service return":
            items, outages = qos_items(r)
            m = None
            open_items = [i["item"] for i in items if i["standing"] not in ("worked out", "a rule")]
            sentence = (f"Every figure of {r['id']} is worked out from the records. Not worked out: "
                        + "; ".join(f"{i['item']}, {i['standing']}" for i in items if i["item"] in open_items) + "."
                        + (f" Outages linked to tickets of the quarter: {', '.join(o['id'] for o in outages)}." if outages else ""))
        else:
            items, outages, m = mor_items(r)
            sentence = f"{r['id']} is the report of {r['outage_id']}. {m['sentence']}"
        return {**header(r), "format": {"id": fmt(r)["id"], "title": fmt(r)["title"], "sentence": fmt(r)["sentence"]},
                "items": items, "outages": outages, "measure": m, "operator_date": today().isoformat(), "sentence": sentence}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/returns", "list_returns_owed", "List the returns owed to the regulator",
         "List every return the operator owes the Meridia Communications Authority, by the date it is due: the quality of service "
         "return of a quarter, and the report of each outage the system holds a return for. Each gives its id, kind, title, the "
         "format it follows, the quarter or the outage, the date (and for an outage report the time) it is due with the days from "
         "the operator date, the obligation that asks for it, its status (not submitted or submitted) and drafts_on_file, a count "
         "only. " + DRAFT_NOTE)
    def list_returns_owed():
        items = sorted((header(r) for r in d()["cp_returns"].values()), key=lambda r: (r["due"], r["id"]))
        return listing(items, sentence=f"{len(items)} returns, by the date due. Not submitted: "
                                       f"{sum(1 for r in items if r['status'] == 'not submitted')}.")

    @reg(app, "get", "/returns/{return_id}/format", "get_return_format", "Get the reporting rules and format of a return",
         "Read the format a return follows, as numbered items: for the quality of service return RF-1 to RF-9, for the major "
         "outage report RF-11 to RF-17. Each item gives its id, what it asks for in one sentence, and its kind (a figure, a text "
         "or a rule). The answer also gives the return itself (id, kind, title, the quarter or the outage, the due date with the "
         "days from the operator date, status) and a sentence on what the format leaves undefined. The format is the regulator's: "
         "the system does not settle a term it leaves open. An id the system does not hold answers 404 with the id written out.")
    def get_return_format(return_id: str = ret_p):
        r = return_or_404(return_id)
        f = fmt(r)
        return {**header(r), "format": copy.deepcopy(f), "item_count": len(f["items"])}

    @reg(app, "get", "/returns/{return_id}/data", "get_return_data", "Get every figure a return asks for, worked out",
         "Read every item a return's format asks for, worked out from the records, in the format's order. Each item gives its "
         "id, what it asks, standing (worked out; cannot be told; two records disagree; not recorded; a rule), the figure, "
         "figure_written as it goes into the return, a sentence with the working in full, and the records it rests on. For a "
         "count that tickets linked to an outage enter into (RF-2, RF-3, RF-4) it also gives, under without, the figure without "
         "each such outage's tickets. cannot be told comes with cannot_be_told_because: the records do not hold it, or the format "
         "does not define the term; no estimate is given. two records disagree gives each record's figure under sources and "
         "chooses neither. A repair exactly 2 working days after the report is within 2 working days; a final response on day 30 "
         "is within 30 days. For an outage report, measure gives the system's measure of RF-11: the lines out at the peak, the "
         "minutes, each limit, whether each meets it (exactly 10,000 lines and exactly 60 minutes meet it), and a sentence; RF-12 "
         "gives the due time. outages gives, for each outage the return rests on, the outage's record as the assurance system holds "
         "it, whether it is recorded as planned, and the notes of its tickets as text, word for word. The system does not read "
         "the notes and leaves no record out of a figure on its own: whether a note changes what a figure should hold is a "
         "reading. " + DRAFT_NOTE + " An id the system does not hold answers 404 with the id written out.")
    def get_return_data(return_id: str = ret_p):
        return data_of(return_or_404(return_id))

    @reg(app, "get", "/returns/{return_id}/outages", "list_return_outages_as_recorded",
         "List the outages a return rests on, as they were recorded",
         "Read the outages a return rests on as they were recorded: for the quality of service return the outages its tickets "
         "of the quarter are linked to, for the report of an outage that one outage. Each gives its description, equipment, "
         "regions, start and end, whether the network operations centre recorded it as planned or unplanned, and the change it "
         "names, if any; each trouble ticket linked to it with its notes word for word, each with its id, author and time; and "
         "the change records of the change system that name its equipment and whose planned or carried out time falls between "
         "24 hours before the outage's start and its end, each with its summary, description, status, impact, customer notice, "
         "decision and times as the change system holds them. It works out no figure, gives no measure of a major outage and "
         "says nothing about whether an outage belongs in the return: that is a reading of the notes and the change records. "
         "An id the system does not hold answers 404 with the id written out.")
    def list_return_outages_as_recorded(return_id: str = ret_p):
        r = return_or_404(return_id)
        items = [outage_as_recorded(oid) for oid in outage_ids(r)]
        return listing(items, return_id=r["id"], kind=r["kind"], title=r["title"],
                       sentence=f"{len(items)} outage{'s' if len(items) != 1 else ''} behind {r['id']}, as recorded.")

    @reg(app, "get", "/returns/{return_id}/drafts", "list_regulatory_returns", "List the drafts saved on a return",
         "Read every draft saved on one return, oldest first, each with its version number, who wrote it and when, its rows "
         "(format item, figure or text, working and records, mark), what the records do not hold, the proposal and the summary. A "
         "saved draft is somebody's proposal for the compliance officer, not a fact and not a submission. With none saved the list "
         "is empty and a sentence says so.")
    def list_regulatory_returns(return_id: str = ret_p):
        r = return_or_404(return_id)
        items = r.get("drafts", [])
        return listing(items, return_id=r["id"], sentence=(f"{len(items)} saved draft(s) on {r['id']}." if items else f"No draft is saved on {r['id']}."))

    @reg(app, "post", "/returns/{return_id}/drafts", "save_regulatory_return", "Save a draft of a return (draft)",
         "Save a draft of one return for the compliance officer: one row for each item of the format (item, figure or text, "
         "working and records, mark: filled, cannot be told, not stated, disagree, for the officer, format unclear, not major), a "
         "row for each record a person must look at (its id in item), the list of what the records do not hold, the proposal (for "
         "the compliance officer to check and submit; for the compliance officer, with items to settle first; for the compliance "
         "officer, no report is due) and an optional summary. This is a draft: stored with who wrote it, a time and a version "
         "number, with earlier versions kept. It submits nothing and changes the return's status in no way. Refused with 422, and "
         "nothing saved, when an item of the format is left out or given twice (for an outage that is not major, the one row is "
         "RF-11), or a row names an item that is neither in the format nor a record the return rests on. Refused with 409, and "
         "nothing saved, when a row marked filled is for an item the system says cannot be told, or when the rows or the "
         "proposal say not major, or no report is due, where the system's measure says the outage is major, or the other way round.")
    def save_regulatory_return(body: ReturnDraft, return_id: str = ret_p):
        r = return_or_404(return_id)
        data = data_of(r)
        order = [i["item"] for i in data["items"]]
        standing = {i["item"]: i for i in data["items"]}
        records = {o["id"] for o in data["outages"]} | {t for o in data["outages"] for t in o["tickets_served_whole"]}
        rows = [{**row.model_dump(), "item": row.item.strip().upper()} for row in body.rows]
        sent = [row["item"] for row in rows]
        unknown = [x for x in sent if x not in order and x not in records]
        if unknown:
            raise HTTPException(422, f"Not an item of the format of {r['id']} and not a record it rests on: {', '.join(unknown)}. Nothing was saved.")
        major = data["measure"]["major"] if data["measure"] else None
        if body.proposal == NO_REPORT:
            if major is not False:
                raise conflict(f"The proposal says no report is due, and {r['id']} is "
                               + ("not an outage report." if major is None else f"the report of a major outage by the system's measure: {data['measure']['sentence']}")
                               + " Nothing was saved.")
            if sent != ["RF-11"]:
                raise HTTPException(422, f"For an outage that is not major the draft holds one row, for RF-11. It holds: {', '.join(sent)}. Nothing was saved.")
        else:
            left_out = [x for x in order if x not in sent]
            twice = sorted({x for x in sent if sent.count(x) > 1})
            if left_out or twice:
                raise HTTPException(422, f"A draft of {r['id']} holds one row for each item of its format, each once. Left out: "
                                         f"{', '.join(left_out) or 'none'}. Given more than once: {', '.join(twice) or 'none'}. Nothing was saved.")
        problems = []
        for row in rows:
            held = standing.get(row["item"])
            if held and row["mark"] == "filled" and held["standing"] == "cannot be told":
                problems.append(f"{row['item']} is marked filled and the system says it cannot be told")
            if row["item"] == "RF-11" and major is not None and (row["mark"] == "not major") == major:
                problems.append(f"RF-11 is marked {row['mark']} and the system's measure says {'major' if major else 'not major'}")
        if problems:
            raise conflict("The draft is refused: " + "; ".join(problems) + ". Nothing was saved.")
        rows.sort(key=lambda row: (order.index(row["item"]) if row["item"] in order else len(order), sent.index(row["item"])))
        v = st.add_draft(r, "drafts", {"return_id": r["id"], "rows": rows, "not_held": list(body.not_held), "proposal": body.proposal,
                                       "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "return_id": r["id"], "draft": v,
                "message": f"Draft version {v['version']} of {r['id']} is saved. Nothing was submitted and the return is unchanged."}

    @reg(app, "post", "/returns/{return_id}/submission", "submit_regulatory_return", "Submit a return to the regulator (change)",
         "Record that the compliance officer submitted one return, from a saved draft, with the officer's name. This is a change for "
         "a named person: it sets the return's status to submitted and keeps who submitted which version and when. It is held for "
         "the compliance officer, behind an approval, and is not for an agent. Nothing real is sent to any regulator. Refused with "
         "409, and nothing changed, when the return is already submitted, when no draft has the version given, or when that draft "
         "says no report is due. Refused with 422 when no name is given.")
    def submit_regulatory_return(body: Submission, return_id: str = ret_p):
        r = return_or_404(return_id)
        if r["status"] == "submitted":
            raise conflict(f"{r['id']} is already submitted, by {r['submission']['submitted_by']}. Nothing was changed.")
        draft = next((v for v in r.get("drafts", []) if v["version"] == body.draft_version), None)
        if draft is None:
            raise conflict(f"No draft of {r['id']} has version {body.draft_version}. Nothing was changed.")
        if draft["proposal"] == NO_REPORT:
            raise conflict(f"Draft version {body.draft_version} of {r['id']} says no report is due. Nothing was submitted.")
        with st.lock:
            r["status"] = "submitted"
            r["submission"] = {"submitted_by": body.submitted_by, "role": "the compliance officer", "on": today().isoformat(),
                               "draft_version": body.draft_version}
            st.save()
        return {"applied": True, "kind": "change", "return_id": r["id"], "status": r["status"], "submission": r["submission"],
                "message": f"{r['id']} is recorded as submitted by {body.submitted_by}, from draft version {body.draft_version}. "
                           "Nothing real was sent."}
