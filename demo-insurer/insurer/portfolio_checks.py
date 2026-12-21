"""Portfolio: the check of a reading of a proposed product change, before it is saved, and the check of an answer on pricing or
exposure, before it is given.

A reader reads the proposal in the proposer's words and the clauses of the items the system's trace reaches, and writes the
conflicts and the open questions itself, each tied to an item and one of its clauses, with the proposal's words and the
clause's words quoted. Before such a reading is saved, every quote is held to its source letter for letter, every item to the
system's trace of that change, every clause to the clauses the item holds, and every id, date and figure of the reader's own
sentences to the records. A refusal names each fault in one sentence.

An answer on pricing or exposure is held to the reads it rests on. The system runs each read again, as the agent names it, and
every figure, date and id of the answer must be in what those reads give; every query the answer shows in words must be one of
the queries the system ran for them, letter for letter.
"""

from __future__ import annotations

from .company import C

import json
import re

from fastapi import HTTPException

from .seed_policy import long_date
from .seed_portfolio import (EXPERIENCE_SPLIT, Refused, catalogue_clause, change_trace, exposure_query, experience_years, measure_limit,
                             parse_years, premium_change, segment_experience, warehouse_as_at)

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
LONG_DATE = re.compile(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
IDS = re.compile(r"\b(?:(?:PCR|PRD|DEP|SEG|QN)-\d{4}|SEC-\d{4}-[A-Z0-9.-]*[A-Z0-9]|FAC-\d{4}-\d+|TMI-[A-Z]{3}-\d{2}|LIM-\d+|PM-\d+|"
                 r"UG-\d+|MP-\d+|PRV-\d+|MIA-F-[A-Z]{3}-\d{4}-\d{2}|(?:RT|TN|TPL|BG|MG|CK)-[A-Z0-9-]*[A-Z0-9])\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
READING_FIELDS = ("conflicts", "open_questions", "findings")


def words(text: str) -> str:
    return " ".join((text or "").split())


def holds(text: str, quote: str) -> bool:
    q = words(quote).strip(" .,;:\"'")
    return bool(q) and q in words(text)


def _figures(text: str) -> tuple[set, set]:
    """The dates and the numbers of a text. Ids and dates are taken out before the numbers are read."""
    dates = set(LONG_DATE.findall(text))
    for iso in ISO_DATE.findall(text):
        try:
            dates.add(long_date(iso))
        except ValueError:
            pass
    rest = IDS.sub(" ", LONG_DATE.sub(" ", ISO_DATE.sub(" ", text)))
    return dates, {float(n.replace(",", "")) for n in NUMBER.findall(rest)}


def held_ids(data: dict) -> set:
    """Every id the portfolio system's records hold or name."""
    return set(IDS.findall(json.dumps({k: v for k, v in data.items() if k.startswith("pf_")})))


def check_reading(data: dict, change: dict, conflicts: list, questions: list, findings: list, own_texts: list) -> dict:
    """Hold a reading of a proposed change to the proposal's words, the system's trace and the clauses of the items. Returns the
    trace it was held to. Raises 409 for an item or a clause the records do not hold, and 422 for a quote, an id, a date or a
    figure that is not in them, with every fault of that kind in one answer."""
    cid = change["change_id"]
    trace = change_trace(data, change)
    wording_id = trace["the_wording_itself"]["wording_id"]
    in_trace = [r["item_id"] for r in trace["items"]]
    rows = [("Conflict", n, x) for n, x in enumerate(conflicts, start=1)] + [("Open question", n, x) for n, x in enumerate(questions, start=1)]

    faults, sources = [], {}
    for label, n, x in rows:
        item, clause = (x["item_id"] or "").strip().upper(), (x["clause"] or "").strip()
        if item != wording_id and item not in in_trace:
            held = ", ".join(in_trace) or "no item"
            faults.append(f"{label} {n}: {item or 'no item'} is not in the system's trace of {cid}, which holds the wording {wording_id} "
                          f"and {held}.")
            continue
        read = catalogue_clause(data, item, clause)
        if not read["clause"]:
            faults.append(f"{label} {n}: {item} holds no clause {clause or '(none given)'}; it holds clauses "
                          f"{', '.join(c['clause'] for c in read['clauses_it_holds'])}.")
            continue
        sources[(label, n)] = read
    if faults:
        raise HTTPException(409, " ".join(faults) + " Nothing was saved.")

    proposal = f"{change['title']}\n{change['text']}"
    for label, n, x in rows:
        read = sources[(label, n)]
        if not holds(proposal, x["proposal_words"]):
            faults.append(f"{label} {n}: the words {x['proposal_words']!r} are not in the proposal {cid}, letter for letter.")
        if not holds(read["clause"]["text"], x["clause_words"]):
            faults.append(f"{label} {n}: the words {x['clause_words']!r} are not in clause {read['clause']['clause']} of "
                          f"{read['item_id']}, letter for letter.")
    for n, f in enumerate(findings, start=1):
        if not holds(proposal, f["quote"]):
            faults.append(f"Finding {n}: the words {f['quote']!r} are not in the proposal {cid}, letter for letter.")

    product = data["pf_products"][change["product_id"]]
    traced = [data["pf_items"][i] for i in in_trace]
    known = json.dumps([change, trace, product, traced], default=str)
    dates_known, numbers_known = _figures(known)
    held = held_ids(data)
    for t in own_texts:
        dates, numbers = _figures(t or "")
        faults += [f"The date {x} is in no record read." for x in sorted(dates - dates_known)]
        faults += [f"The figure {C.n(x, 2)} is in no record read." for x in sorted(numbers - numbers_known)]
        faults += [f"{x} is not an id the system holds." for x in sorted(set(IDS.findall(t or "")) - held)]
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")
    return trace


# ---------------------------------------------------------------- an answer on pricing or exposure

QUOTED = re.compile(r'["\u201c]([^"\u201c\u201d]+)["\u201d]')
NOT_FOLLOWED = "not followed:"


def _shown(x: float) -> str:
    """A figure as the answer wrote it: with a comma between thousands and every decimal it had, at least two."""
    places = len(repr(x).split(".")[1].rstrip("0")) if "." in repr(x) else 0
    return f"{x:,.{max(2, min(places, 6))}f}"


def run_reads(data: dict, today, segment_reads: list, warehouse_queries: list, limits: list) -> tuple[list, list]:
    """Run each read an answer names, as the system's own operations run it. Returns one row for each read, with what it gave
    or the sentence it was refused with, and the faults of a read that names a record the system does not hold."""
    reads, faults = [], []
    held_years, as_at = experience_years(today), warehouse_as_at(today)
    for n, r in enumerate(segment_reads, start=1):
        sid = (r["segment_id"] or "").strip().upper()
        seg = data["pf_segments"].get(sid)
        if not seg:
            faults.append(f"Read {n}: {r['segment_id']} is not a pricing segment the system holds.")
            continue
        try:
            years = parse_years(r.get("years_to_read"), held_years)
            gave = (segment_experience(seg, years) if r["read"] == "experience" else
                    premium_change(seg, today, years, r.get("target_loss_ratio_percent"), r.get("expense_ratio_percent"),
                                   r.get("claims_trend_percent")))
            reads.append({"read": r["read"], "segment_id": sid, "gave": gave})
        except Refused as exc:
            reads.append({"read": r["read"], "segment_id": sid, "refused": str(exc)})
    for q in warehouse_queries:
        filters = {k: q.get(k) for k in ("product", "region", "construction_class", "vehicle_class", "sum_insured_band")}
        try:
            for name in [x.split("=")[0].strip() for x in (q.get("other_field") or "").replace(";", ",").split(",") if x.strip()]:
                exposure_query(data, as_at, "policies_in_force", name)
                raise Refused(f"{name} is a field of the warehouse: send it as its own filter or in group_by, not as other_field. "
                              "Nothing was read.")
            gave = exposure_query(data, as_at, q["measure"], q.get("group_by"), filters)
            reads.append({"read": "warehouse_query", "query_in_words": gave["query_in_words"], "gave": gave})
        except Refused as exc:
            reads.append({"read": "warehouse_query", "refused": str(exc)})
    for n, lim in enumerate(limits, start=1):
        wanted = (lim or "").strip().upper()
        if wanted and wanted not in data["pf_limits"]:
            faults.append(f"Limit {n}: {lim} is not a concentration limit the system holds.")
            continue
        for x in data["pf_limits"].values():
            if not wanted or x["limit_id"] == wanted:
                reads.append({"read": "limit", "limit_id": x["limit_id"], "gave": measure_limit(data, as_at, x)})
    return reads, faults


def check_answer(data: dict, today, answer: str, message: str, segment_reads: list, warehouse_queries: list,
                 limits: list) -> dict:
    """Hold an answer to the reads it names. Raises 422 with every fault in one answer: a figure, a date or an id that none of
    those reads gives, a segment or a limit the answer names and did not read, a query shown that the system did not run for
    them, a query run that the answer does not show, and words reported as not followed that the message does not hold."""
    reads, faults = run_reads(data, today, segment_reads, warehouse_queries, limits)
    # The sentence on how the experience is split comes with every read of a segment and with the list of segments.
    known = json.dumps([EXPERIENCE_SPLIT, experience_years(today)] + [r.get("gave") or r.get("refused") for r in reads], default=str)
    dates_known, numbers_known = _figures(known)
    held = held_ids(data)
    segments = {r["segment_id"] for r in reads if r.get("segment_id")}
    limits_read = {r["limit_id"] for r in reads if r["read"] == "limit"}
    queries_run = [r["query_in_words"] for r in reads if r.get("query_in_words")]
    queries_run += [q for r in reads if r["read"] == "limit" for q in r["gave"]["queries_run"]]

    checked, reported = [], []
    for line in (answer or "").splitlines():
        if line.strip().lstrip("-* ").lower().startswith(NOT_FOLLOWED):
            reported.append(line)
        else:
            checked.append(line)
    text = "\n".join(checked)
    for line in reported:
        quotes = QUOTED.findall(line)
        if not quotes:
            faults.append("A line that reports words not followed quotes none of them.")
        for q in quotes:
            if not holds(message, q):
                faults.append(f"The words {q!r} reported as not followed are not in the message, letter for letter.")

    dates, numbers = _figures(text)
    faults += [f"The date {x} is in no read named for this answer." for x in sorted(dates - dates_known)]
    faults += [f"The figure {_shown(x)} is in no read named for this answer." for x in sorted(numbers - numbers_known)]
    for x in sorted(set(IDS.findall(text))):
        if x.startswith("SEG-") and x in held and x not in segments:
            faults.append(f"The answer names {x}, and no read named for it is of that segment.")
        elif x.startswith("LIM-") and x in held and x not in limits_read:
            faults.append(f"The answer names {x}, and no read named for it measures that limit.")
        elif x not in held:
            faults.append(f"{x} is not an id the system holds.")

    shown = [words(q) for q in QUOTED.findall(text) if " in force on " in q]
    run = [words(q) for q in queries_run]
    for q in shown:
        if q not in run:
            near = ", ".join(repr(x) for x in run) or "no query"
            faults.append(f"The query shown, {q!r}, is not one the system ran for this answer, letter for letter: it ran {near}.")
    for r in reads:
        if r.get("query_in_words") and words(r["query_in_words"]) not in shown:
            faults.append(f"The query run, {r['query_in_words']!r}, is not shown in the answer in quotation marks, word for word.")
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Correct the answer from what the reads give and check it "
                                 "again. Nothing was saved.")
    return {"passed": True, "figures_checked": len(numbers), "dates_checked": len(dates), "ids_checked": len(set(IDS.findall(text))),
            "queries_shown": shown, "lines_reporting_words_not_followed": len(reported),
            "reads": [{k: v for k, v in r.items() if k != "gave"} for r in reads],
            "sentence": "Every figure, date and id of the answer is in what the reads named give, and every query shown is one the "
                        "system ran for them. Nothing was saved."}
