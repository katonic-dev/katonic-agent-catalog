"""Portfolio: the check of a reading of a proposed product change, before it is saved.

A reader reads the proposal in the proposer's words and the clauses of the items the system's trace reaches, and writes the
conflicts and the open questions itself, each tied to an item and one of its clauses, with the proposal's words and the
clause's words quoted. Before such a reading is saved, every quote is held to its source letter for letter, every item to the
system's trace of that change, every clause to the clauses the item holds, and every id, date and figure of the reader's own
sentences to the records. A refusal names each fault in one sentence.
"""

from __future__ import annotations

import json
import re

from fastapi import HTTPException

from .seed_policy import long_date
from .seed_portfolio import catalogue_clause, change_trace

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
        faults += [f"The figure {x:,.2f} is in no record read." for x in sorted(numbers - numbers_known)]
        faults += [f"{x} is not an id the system holds." for x in sorted(set(IDS.findall(t or "")) - held)]
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")
    return trace
