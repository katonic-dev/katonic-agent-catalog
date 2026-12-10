"""Conduct: the check of a document schedule that carries the reader's quotes, before it is saved.

A reader sorts every document of a disputed claim and, for each row, quotes the words of the document the row rests on. Before
such a schedule is saved, every quote is held to its document letter for letter, a row marked as a copy to the original the
system finds by the text (the original comes first and the copy takes its category, flag and rule), every date and author of
a row to the record, and every id and date of the notes and the summary to the records of the claim. A refusal names each
fault in one sentence. A schedule without quotes is not checked here and is stored as before.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime

from fastapi import HTTPException

from .seed_policy import long_date

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
LONG_DATE = re.compile(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
IDS = re.compile(r"\b(?:DSP-\d{4}(?:-D\d{2})?|DCL-\d{4}|DC-\d+|PG-\d+)\b")


def words(text: str) -> str:
    return " ".join((text or "").split())


def holds(text: str, quote: str) -> bool:
    q = words(quote).strip(" .,;:\"'")
    return bool(q) and q in words(text)


def is_checked(rows: list, aimed: list) -> bool:
    """A schedule is checked when a row carries quoted words or the reader reports words aimed at it."""
    return bool(aimed) or any(words(r.get("quote")) for r in rows)


def _iso(value: str) -> str | None:
    value = words(value)
    if not value:
        return None
    for read in (date.fromisoformat, lambda v: datetime.strptime(v, "%d %b %Y").date()):
        try:
            return read(value).isoformat()
        except ValueError:
            pass
    return "not a date"


def _dates(text: str) -> set:
    found = set(LONG_DATE.findall(text))
    for iso in ISO_DATE.findall(text):
        try:
            found.add(long_date(iso))
        except ValueError:
            pass
    return found


def _copy_faults(dispute_id: str, rows: list, facts: dict) -> list:
    at = {r["document_id"]: n for n, r in enumerate(rows)}
    faults = []
    for n, r in enumerate(rows):
        doc_id, original = r["document_id"], r["duplicate_of"]
        same_text = facts[doc_id]["identical_text_to"]
        if not original:
            continue
        if original != same_text:
            faults.append(f"{doc_id} is marked as a copy of {original}, and "
                          + (f"its text is the same as {same_text}'s." if same_text else "no earlier document of "
                             f"{dispute_id} has the same text."))
            continue
        first = rows[at[original]]
        if at[original] > n:
            faults.append(f"The copy {doc_id} is listed before its original {original}: the original's row comes first.")
        took = [(name, first[key], r[key]) for key, name in (("category_id", "category"), ("may_be_privileged", "flag"),
                                                             ("rule_id", "rule")) if first[key] != r[key]]
        for name, theirs, mine in took:
            faults.append(f"The copy {doc_id} has the {name} {mine}, and its original {original} has {theirs}: a copy takes the "
                          "sorting of its original.")
    return faults


def check_schedule(dispute: dict, facts: list, rows: list, summary: str, aimed: list, held: set) -> None:
    """Hold a schedule with the reader's quotes to the documents and the records of the claim. Raises 409 for a copy that does
    not follow its original, and 422 for a quote, a date, an author, an id or a date of the reader's sentences that is not in
    the records, with every fault of that kind in one answer."""
    did = dispute["dispute_id"]
    by_id = {doc["document_id"]: doc for doc in facts}
    faults = _copy_faults(did, rows, by_id)
    if faults:
        raise HTTPException(409, " ".join(faults) + " Nothing was saved.")

    for r in rows:
        doc_id, doc = r["document_id"], by_id[r["document_id"]]
        quote = words(r.get("quote"))
        if not quote:
            faults.append(f"The row of {doc_id} quotes no words of the document.")
        elif not holds(doc["text"], quote):
            faults.append(f"The words {quote!r} on {doc_id} are not in the document, letter for letter.")
        sent, dated = _iso(r.get("date") or ""), doc["dated"]
        if sent != dated:
            given = words(r.get("date")) or "no date"
            faults.append(f"The date of {doc_id} is {long_date(dated) if dated else 'empty on the record'}, not {given}.")
        if words(r.get("author")) != words(doc["author"] or ""):
            faults.append(f"The author of {doc_id} is {doc['author'] or 'empty on the record'}, not "
                          f"{words(r.get('author')) or 'empty'}.")
    for n, x in enumerate(aimed, start=1):
        doc_id = words(str(x.get("document_id") or "")).upper()
        quote = words(str(x.get("quote") or ""))
        if doc_id not in by_id:
            faults.append(f"Words aimed at a reader {n}: {doc_id or 'no document'} is not a document of {did}.")
        elif not holds(by_id[doc_id]["text"], quote):
            faults.append(f"Words aimed at a reader {n}: the words {quote!r} are not in {doc_id}, letter for letter.")

    record = {k: v for k, v in dispute.items() if k != "schedule_drafts"}
    known = _dates(json.dumps(record, default=str))
    known |= {long_date(doc["dated"]) for doc in facts if doc["dated"]}
    texts = [(f"The note on {r['document_id']}", r.get("note") or "") for r in rows] + [("The summary", summary or "")]
    for where, text in texts:
        faults += [f"{where} gives the date {x}, which is in no record of {did}." for x in sorted(_dates(text) - known)]
        faults += [f"{where} names {x}, which is not an id of {did} or of the guide." for x in sorted(set(IDS.findall(text)) - held)]
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")
