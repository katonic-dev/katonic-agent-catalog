"""Outage, part 3: the quarterly reliability return, added to the outage system's app.

For a return the system finds the interruptions of the quarter, tests each one (counted, planned, momentary, or cannot be
counted), sums the customers and the customer minutes, works out SAIDI, SAIFI and CAIDI to two decimals, and fills each line
of the regulator's format with its figure and source. Nothing here files a return.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_network import total_electricity_customers
from ..seed_outage_reliability import MOMENTARY_UNDER_MINUTES, quarter

DRAFT_SETS = ("return_drafts",)
LINE_COUNT = 12
RETURN_MARK = Literal["from the records", "excluded", "missing", "not stated"]
RETURN_PROPOSAL = Literal["for the regulatory manager to check and file", "for the regulatory manager, records are missing"]


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def two_places(numerator: int, denominator: int) -> Decimal | None:
    """A ratio to two decimals, a half rounded away from zero. None when the denominator is 0."""
    if not denominator:
        return None
    return (Decimal(numerator) / Decimal(denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


LINE_TITLES = {1: "reporting period", 2: "customers served", 3: "unplanned interruptions counted", 4: "customer interruptions",
               5: "customer minutes interrupted", 6: "saidi", 7: "saifi", 8: "caidi", 9: "planned interruptions",
               10: "momentary interruptions", 11: "interruptions that cannot be counted", 12: "signed for the utility by"}


def _line_number(value):
    """A line may be sent as its number (6), as text (line 6, 6) or by its title (SAIDI)."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if not isinstance(value, str):
        return value
    text = _flat(value)
    if text.startswith("line"):
        text = text[4:].strip(" :.")
    head = text.split(" ")[0].rstrip(":.") if text else ""
    if head.isdigit():
        return int(head)
    for n, title in LINE_TITLES.items():
        if text == title or text.startswith(title):
            return n
    raise ValueError(f"'{value}' is not a line of the return format: send its number, 1 to {LINE_COUNT}, or its title")


class ReturnRow(ForgivingModel):
    line: int = Field(..., description=(
        "The line of the return format the row is for: its number, 1 to 12, or its title as the format gives it (for example "
        "SAIDI or Customers served)."))
    what_the_return_asks: str = Field("", description="What the line asks, in a few words. May be left empty.")
    figure: str = Field(..., min_length=1, description=(
        "The figure for the line exactly as the system gave it, for example 36.39 or 1,177. A hyphen when the records give none."))
    source: str = Field("-", description="Where the figure comes from: the interruption ids, the network model, or the lines it "
                                         "is worked out from. A hyphen when there is no source to name.")
    mark: RETURN_MARK = Field(..., description=(
        "from the records when the figure comes from the records. excluded for a line of interruptions left out of the "
        "indices (planned, momentary). missing when the records do not let an interruption be counted. not stated when the "
        "records hold nothing for the line, for example the person who signs."))

    @field_validator("line", mode="before")
    @classmethod
    def _line_as_written(cls, value):
        return _line_number(value)


class ReliabilityReturn(ForgivingModel):
    rows: list[ReturnRow] = Field(..., min_length=1, description=(
        "One row for each of the 12 lines of the return format, each line once. They are stored in the order of the lines."))
    proposal: RETURN_PROPOSAL = Field(..., description=(
        "for the regulatory manager to check and file: every interruption could be counted. for the regulatory manager, "
        "records are missing: an interruption cannot be counted. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary of the return. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, RETURN_PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.utility_today

    ret_p = Path(..., description="The reliability return's id, for example REL-301.")

    def return_or_404(return_id: str) -> dict:
        r = d().get("ou_returns", {}).get(return_id.strip().upper())
        if r is None:
            raise not_found("reliability return", return_id, "The outage system holds no reliability return with that id. "
                                                             "Nothing else was looked up and nothing was saved.")
        return r

    def received(r: dict) -> dict:
        return {**{k: v for k, v in r.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"reliability_returns": len(r.get("return_drafts", []))}}

    # ------------------------------------------------------------ one interruption
    def test_one(o: dict, held_in: str) -> dict:
        start, end, customers = o.get("start"), o.get("end"), o.get("customers_affected")
        minutes = minutes_between(start, end) if start and end else None
        steps = o.get("restoration_steps") or []
        counted_steps = [s for s in steps if isinstance(s.get("customers_restored"), int) and s.get("customers_restored")]
        cm, how = None, None
        if minutes is not None and customers is not None:
            if counted_steps:
                cm = sum(s["customers_restored"] * minutes_between(start, s["at"]) for s in counted_steps)
                how = "the sum over the restoration steps: " + "; ".join(
                    f"{s['customers_restored']:,} customers back after {minutes_between(start, s['at'])} minutes"
                    for s in counted_steps)
            else:
                cm = customers * minutes
                how = f"{customers:,} customers off for {minutes} minutes"
        back = sum(s["customers_restored"] for s in counted_steps)
        oid = o["id"]
        if end is None:
            standing, reason = "cannot be counted", f"{oid} cannot be counted: the record holds no end time."
        elif customers is None:
            standing, reason = "cannot be counted", (
                f"{oid} cannot be counted: the record holds no customer count" + (
                    " and names no device from which the network model could count one." if not o.get("device_id") else "."))
        elif o.get("kind") == "planned":
            standing, reason = "planned", (f"{oid} is a planned interruption: reported on its own line and left out of the "
                                           "indices.")
        elif minutes < MOMENTARY_UNDER_MINUTES:
            standing, reason = "momentary", (f"{oid} lasted {minutes} minutes, under {MOMENTARY_UNDER_MINUTES}: momentary, left "
                                             "out of the indices.")
        else:
            exact = (f" Exactly {MOMENTARY_UNDER_MINUTES} minutes is not momentary." if minutes == MOMENTARY_UNDER_MINUTES else "")
            standing, reason = "counted", f"{oid} counts: {customers:,} customers, {minutes} minutes, {cm:,} customer minutes.{exact}"
        return {"id": oid, "held_in": held_in, "kind": o.get("kind"), "title": o.get("title"), "region": o.get("region"),
                "device_id": o.get("device_id"), "start": start, "end": end,
                "start_written_out": long_time(start) if start else None,
                "end_written_out": long_time(end) if end else None,
                "minutes": minutes, "customers": customers, "customer_minutes": cm, "customer_minutes_worked_out_as": how,
                "customers_back_in_the_steps": back if counted_steps else None,
                "steps_agree_with_the_customers": (back == customers) if counted_steps and customers is not None else None,
                "cause_recorded_by_the_crew": o.get("cause_recorded_by_crew"),
                "standing": standing, "sentence": reason}

    def in_period(o: dict, r: dict) -> bool:
        start = o.get("start") or ""
        return r["period_start"] <= start[:10] <= r["period_end"]

    def whole(r: dict) -> dict:
        found, others = [], []
        for o in d().get("ou_outages", {}).values():
            if not in_period(o, r):
                continue
            if o.get("service") == "electricity":
                found.append(test_one(o, "the outages of the outage system"))
            else:
                others.append({"id": o["id"], "service": o.get("service"), "title": o.get("title"),
                               "start_written_out": long_time(o["start"])})
        for o in d().get("ou_interruptions", {}).values():
            if in_period(o, r) and o.get("service") == "electricity":
                found.append(test_one(o, "the interruption records of the reliability return"))
        found.sort(key=lambda x: (x["start"] or "", x["id"]))
        counted = [x for x in found if x["standing"] == "counted"]
        planned = [x for x in found if x["standing"] == "planned"]
        momentary = [x for x in found if x["standing"] == "momentary"]
        missing = [x for x in found if x["standing"] == "cannot be counted"]
        served = total_electricity_customers(d())
        ci = sum(x["customers"] for x in counted)
        cmi = sum(x["customer_minutes"] for x in counted)
        saidi, saifi, caidi = two_places(cmi, served), two_places(ci, served), two_places(cmi, ci)

        def ids(rows):
            return "; ".join(x["id"] for x in rows) or "-"

        def fig(value):
            return f"{value}" if value is not None else "cannot be told"

        p_cm = sum(x["customer_minutes"] for x in planned)
        p_cu = sum(x["customers"] for x in planned)
        lines_fmt = {ln["line"]: ln for ln in d().get("ou_return_format", {}).get(r.get("format_id", "RRF-1"), {}).get("lines", [])}
        made = [
            (1, f"{long_date(r['period_start'])} to {long_date(r['period_end'])}", r["id"], "from the records",
             f"The quarter runs from {long_date(r['period_start'])} to {long_date(r['period_end'])}."),
            (2, f"{served:,}", "the network model", "from the records",
             f"Customers served: {served:,}, the customers behind every distribution transformer of the network model."),
            (3, f"{len(counted)}", ids(counted), "from the records",
             f"{len(counted)} unplanned interruption{'' if len(counted) == 1 else 's'} counted: {_join([x['id'] for x in counted])}."),
            (4, f"{ci:,}", ids(counted), "from the records", f"Customer interruptions: {ci:,}, the sum of the customers off in "
                                                             "each counted interruption."),
            (5, f"{cmi:,}", ids(counted), "from the records", f"Customer minutes interrupted: {cmi:,}, the sum over the counted "
                                                              "interruptions."),
            (6, fig(saidi), "lines 2 and 5", "from the records", f"SAIDI: {cmi:,} customer minutes over {served:,} customers "
                                                                 f"served is {fig(saidi)} minutes."),
            (7, fig(saifi), "lines 2 and 4", "from the records", f"SAIFI: {ci:,} customer interruptions over {served:,} customers "
                                                                 f"served is {fig(saifi)}."),
            (8, fig(caidi), "lines 4 and 5", "from the records",
             f"CAIDI: SAIDI over SAIFI before rounding, the same as {cmi:,} customer minutes over {ci:,} customer interruptions, "
             f"is {fig(caidi)} minutes." if ci else "CAIDI cannot be told: no interruption is counted."),
            (9, (f"{len(planned)} ({_join([x['id'] for x in planned])}); {p_cu:,} customers; {p_cm:,} customer minutes"
                 if planned else "0"), ids(planned), "excluded" if planned else "from the records",
             (" ".join(x["sentence"] for x in planned) if planned else "No planned interruption started in the quarter.")),
            (10, f"{len(momentary)} ({_join([x['id'] for x in momentary])})" if momentary else "0", ids(momentary),
             "excluded" if momentary else "from the records",
             (" ".join(x["sentence"] for x in momentary) if momentary else "No momentary interruption is recorded in the quarter.")),
            (11, f"{len(missing)} ({_join([x['id'] for x in missing])})" if missing else "0", ids(missing),
             "missing" if missing else "from the records",
             (" ".join(x["sentence"] for x in missing) if missing else "Every interruption of the quarter can be counted.")),
            (12, "-", "-", "not stated", "The records hold no signatory: the person who files the return signs it."),
        ]
        lines = [{"line": n, "title": lines_fmt.get(n, {}).get("title"),
                  "what_the_return_asks": lines_fmt.get(n, {}).get("what_the_return_asks"), "figure": figure, "source": source,
                  "standing": mark, "sentence": sentence} for n, figure, source, mark, sentence in made]
        due = r.get("due_on")
        past = (today() - date.fromisoformat(due)).days if due else None
        return {**received(r), "added_by_the_utility": {
            "utility_date": today().isoformat(),
            "period_written_out": f"{long_date(r['period_start'])} to {long_date(r['period_end'])}",
            "due_written_out": long_date(due) if due else None,
            "days_past_the_due_date": past if past and past > 0 else 0,
            "due_sentence": (f"The return was due on {long_date(due)}, {past} days before the utility date." if past and past > 0 else
                             f"The return is due on {long_date(due)}." if due else "No due date is held."),
            "customers_served": served,
            "interruptions": found,
            "interruptions_sentence": (f"{len(found)} interruptions started in the quarter: counted {_join([x['id'] for x in counted])}; "
                                       f"planned {_join([x['id'] for x in planned])}; momentary {_join([x['id'] for x in momentary])}; "
                                       f"cannot be counted {_join([x['id'] for x in missing])}."),
            "counted": [x["id"] for x in counted], "planned": [x["id"] for x in planned],
            "momentary": [x["id"] for x in momentary], "cannot_be_counted": [x["id"] for x in missing],
            "outages_of_other_services": others,
            "other_services_sentence": (f"Not part of this return, which covers the electricity network: "
                                        + "; ".join(f"{o['id']}, a {o['service']} outage" for o in others) + "."
                                        if others else "No water or gas outage started in the quarter."),
            "customer_interruptions": ci, "customer_minutes_interrupted": cmi,
            "saidi": float(saidi) if saidi is not None else None, "saifi": float(saifi) if saifi is not None else None,
            "caidi": float(caidi) if caidi is not None else None,
            "indices_sentence": (f"SAIDI {fig(saidi)} minutes, SAIFI {fig(saifi)}, CAIDI {fig(caidi)} minutes, from {cmi:,} "
                                 f"customer minutes and {ci:,} customer interruptions over {served:,} customers served."),
            "lines": lines,
            "records_missing": [x["id"] for x in missing],
            "records_missing_sentence": (" ".join(x["sentence"] for x in missing) +
                                         " The indices are worked out without " + _join([x["id"] for x in missing]) + "."
                                         if missing else "No record is missing: every interruption of the quarter can be counted."),
        }, "return_format": d().get("ou_return_format", {}).get(r.get("format_id", "RRF-1"))}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/reliability-returns/{return_id}", "get_reliability_return",
         "Get one reliability return with every line worked out",
         "Read one quarterly reliability return, whole, in one call. First the return as held: id, title, the regulator, "
         "period_start and period_end (the three whole months that end on the last day of the last full month before the "
         "utility date, or the quarter before), due_on, status and a note. "
         "Then, under added_by_the_utility, what the system worked out: the period and the due date written out, the days past "
         "the due date (0 when not past); customers_served, the electricity customers of the network model; interruptions, every "
         "electricity outage whose start falls in the quarter (the first and last days included), from the outages of the "
         "outage system and the interruption records of the return, each with its kind, device, start and end, minutes from "
         "start to end, customers, customer minutes (the sum over the restoration steps of the customers back at the step times "
         "the minutes from the start; with no step holding a count, customers times minutes), how they were worked out, and a "
         "standing: counted; planned (left out of the indices, reported on its own line); momentary (shorter than 3 minutes; "
         "exactly 3 minutes is not momentary and counts); or cannot be counted (no end time or no customer count, tested "
         "first); the water and gas outages of the quarter, which are not part of the return; customer_interruptions and "
         "customer_minutes_interrupted over the counted interruptions; saidi (customer minutes over customers served), saifi "
         "(customer interruptions over customers served) and caidi (SAIDI over SAIFI before either is rounded, the same as "
         "customer minutes over customer interruptions), each to two decimals with a half rounded away from zero; and lines, "
         "one for each of the 12 lines of the regulator's format, each with its title, what it asks, the figure, the source and a "
         "standing in the words of the return's marks (from the records, excluded, missing, not stated) with a sentence; and the "
         "records missing with the system's sentence. The format itself comes last. The read files nothing and changes no "
         "outage. Saved drafts are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_reliability_return(return_id: str = ret_p):
        return whole(return_or_404(return_id))

    @reg(app, "get", "/reliability-returns", "list_reliability_returns", "List the reliability returns",
         "List every quarterly reliability return the outage system holds, latest quarter first: id, title, regulator, "
         "period_start and period_end with the period written out, due_on with the due date written out, status (to prepare "
         "for a return awaiting preparation), and draft_on_file (true when a draft of the return is saved) with the number of "
         "drafts. One filter, optional: awaiting_preparation, true to list only the returns with the status to prepare. The "
         "sentence names the return of the latest quarter, the three whole months that end on the last day of the last full "
         "month before the utility date. A list that finds nothing answers 200 with an empty list and a sentence. The list "
         "works out no figure: the read of a return does that. It files nothing.")
    def list_reliability_returns(
            awaiting_preparation: bool = Query(False, description="True to list only the returns with the status to prepare.")):
        latest_start = quarter(today(), 0)[0]
        items = []
        for r in sorted(d().get("ou_returns", {}).values(), key=lambda x: x.get("period_start", ""), reverse=True):
            if awaiting_preparation and r.get("status") != "to prepare":
                continue
            n = len(r.get("return_drafts", []))
            items.append({"id": r["id"], "title": r.get("title"), "regulator": r.get("regulator"),
                          "period_start": r.get("period_start"), "period_end": r.get("period_end"),
                          "period_written_out": f"{long_date(r['period_start'])} to {long_date(r['period_end'])}",
                          "due_on": r.get("due_on"), "due_written_out": long_date(r["due_on"]) if r.get("due_on") else None,
                          "status": r.get("status"), "draft_on_file": n > 0, "drafts_on_file": {"reliability_returns": n},
                          "latest_quarter": r.get("period_start") == latest_start})
        latest = next((x for x in items if x["latest_quarter"]), None)
        looked = "the returns awaiting preparation" if awaiting_preparation else "every reliability return"
        if not items:
            sentence = f"Looked for: {looked}. The outage system holds no reliability return that matches."
        elif latest:
            sentence = (f"Looked for: {looked}. Found {len(items)}. The return of the latest quarter, "
                        f"{latest['period_written_out']}, is {latest['id']}, status {latest['status']}.")
        else:
            sentence = (f"Looked for: {looked}. Found {len(items)}. None of them is the return of the latest quarter, "
                        f"{long_date(latest_start)} to {long_date(quarter(today(), 0)[1])}.")
        return listing(items, sentence=sentence)

    @reg(app, "get", "/reliability-returns/{return_id}/drafts", "list_reliability_return_drafts",
         "List the drafts of a reliability return",
         "Read every draft saved for one reliability return, oldest first, each with its version number, who wrote it and when, "
         "its 12 rows (line, what the return asks, figure, source, mark), its proposal and its summary. A saved draft is a "
         "proposal for the regulatory manager, not a filed return. With no draft saved the list is empty and a sentence says so. "
         "An id the system does not hold answers 404 with the id written out.")
    def list_reliability_return_drafts(return_id: str = ret_p):
        r = return_or_404(return_id)
        items = r.get("return_drafts", [])
        return listing(items, return_id=r["id"], sentence=(f"{len(items)} saved draft{'' if len(items) == 1 else 's'} of {r['id']}." if items
                                                           else f"No draft of {r['id']} is saved."))

    @reg(app, "post", "/reliability-returns/{return_id}/drafts", "save_reliability_return",
         "Save a draft of a reliability return for the regulatory manager (draft)",
         "Save a draft of one reliability return: one row for each of the 12 lines of the format, each with the line (its number "
         "or its title), what it asks, the figure as the system gave it, the source and a mark (from the records, excluded, "
         "missing, not stated), then the proposal (for the regulatory manager to check and file; for the regulatory manager, "
         "records are missing) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
         "with earlier versions kept. It changes nothing else: the return is not filed, its status stays as it is and no outage "
         "changes. Refused with 422, and nothing saved, when a line is left out or given twice (the refusal names the lines), "
         "when a line is not one of the format's, or when a mark or the proposal is not one of the words above. Rows are stored "
         "in the order of the lines. An id the system does not hold answers 404 and nothing is saved.")
    def save_reliability_return(body: ReliabilityReturn, return_id: str = ret_p):
        r = return_or_404(return_id)
        sent = [row.line for row in body.rows]
        every = list(range(1, LINE_COUNT + 1))
        left_out = [n for n in every if n not in sent]
        twice = [n for n in every if sent.count(n) > 1]
        strange = sorted({n for n in sent if n not in every})
        if left_out or twice or strange:
            raise HTTPException(422, f"A reliability return holds one row for each of the {LINE_COUNT} lines of the format, "
                                     f"each once. Left out: {', '.join(map(str, left_out)) or 'none'}. Given more than once: "
                                     f"{', '.join(map(str, twice)) or 'none'}. Not a line of the format: "
                                     f"{', '.join(map(str, strange)) or 'none'}. Nothing was saved.")
        titles = {ln["line"]: ln["title"] for ln in d().get("ou_return_format", {}).get(r.get("format_id", "RRF-1"), {}).get("lines", [])}
        rows = sorted(({**row.model_dump(), "title": titles.get(row.line)} for row in body.rows), key=lambda x: x["line"])
        v = st.add_draft(r, "return_drafts", {"return_id": r["id"], "rows": rows, "proposal": body.proposal,
                                              "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "return_id": r["id"], "draft": v,
                "message": f"Draft version {v['version']} of {r['id']} is saved. The return is not filed and its status is "
                           "unchanged."}

