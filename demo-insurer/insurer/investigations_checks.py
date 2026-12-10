"""Investigations: the check of a case file before it is saved.

An agent reads a referred claim, its documents, the earlier claims and links the system gives, and the public notices
that name a person on the claim, and says itself whether each notice is about the party, with the notice's words. Before
such a case file is saved, every row is held to the records of that claim (an earlier claim of a party, a link the
system finds, a notice that names a person on the claim, a document of the claim), every quote to its source letter for
letter, and every date, figure and id of the file's own sentences to the records read. A refusal names each fault in one
sentence.
"""

from __future__ import annotations

import json
import re

from fastapi import HTTPException

from .seed_investigations import claim_links, earlier_claims, is_person, notices_for_party, run_indicators
from .seed_policy import long_date

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
LONG_DATE = re.compile(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
IDS = re.compile(r"\b(?:CLM-\d{4}|PTY-\d{4}|PN-\d{3}|DOC-\d{4}-\d+|FI-\d+|POL-\d{4}|DEMO-ACCT-\d+)\b")
ANY_CODE = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")


def words(text: str) -> str:
    return " ".join((text or "").split())


def holds(text: str, quote: str) -> bool:
    q = words(quote).strip(" .,;:\"'")
    return bool(q) and q in words(text)


def _figures(text: str) -> tuple[set, dict]:
    """The dates of a text in long form, and its numbers (each with the words it was written in). Ids, codes and dates
    are taken out before the numbers are read."""
    dates = set(LONG_DATE.findall(text))
    for iso in ISO_DATE.findall(text):
        try:
            dates.add(long_date(iso))
        except ValueError:
            pass
    rest = ANY_CODE.sub(" ", LONG_DATE.sub(" ", ISO_DATE.sub(" ", text)))
    return dates, {float(n.replace(",", "")): n for n in NUMBER.findall(rest)}


def records_read(claim: dict, policy: dict | None, claims: dict, parties: dict, notices: dict) -> dict:
    """Everything an agent reads for the case file of one claim, as the system gives it."""
    people = [parties[p["party_id"]] for p in claim["parties"]]
    return {"claim": {k: v for k, v in claim.items() if k not in ("fraud_referral_drafts", "case_file_drafts")},
            "parties": people, "policy": policy,
            "indicators": run_indicators(claim, policy, claims, parties) if policy else None,
            "earlier_claims": earlier_claims(claim, claims, parties), "links": claim_links(claim, claims, parties),
            "notices": [n for p in people if is_person(p) for n in notices_for_party(p, notices)]}


def check_case_file(claim: dict, policy: dict | None, claims: dict, parties: dict, notices: dict, body: dict) -> None:
    """Hold a case file to the records of its claim. Raises 409 for a row about a record that is not one of this claim's,
    and 422 for a quote that is not in its source letter for letter, or a date, figure or id of the file's own sentences
    that is in no record read, with every fault of that kind in one answer."""
    cid = claim["claim_id"]
    read = records_read(claim, policy, claims, parties, notices)
    earlier = {r["claim_id"] for p in read["earlier_claims"]["parties"] for r in p["earlier_claims"]}
    earlier |= {r["claim_id"] for r in read["links"]["other_claims_by_the_same_claimant"]}
    linked = {x["claim_id"]: {r["through_party_id"] for r in x["links"]} for x in read["links"]["linked_claims"]}
    shared = {r["other_party_id"] for r in read["links"]["shared_attributes"]}
    naming = {n["notice_id"]: {**n, "text": f"{n['headline']}\n{n['text']}"} for n in read["notices"]}
    documents = {d["document_id"]: d for d in claim["documents"]}

    faults = []
    for n, row in enumerate(body["earlier_claims"], start=1):
        if row["claim_id"] not in earlier:
            faults.append(f"Earlier claim row {n}: {row['claim_id']} is not an earlier claim of a party on {cid}; the system gives "
                          f"{', '.join(sorted(earlier)) or 'none'}.")
    for n, row in enumerate(body["links"], start=1):
        other, through = row["linked_claim_id"], row["through_party_id"]
        if other and other not in linked:
            faults.append(f"Link row {n}: the system finds no link from {cid} to {other}; it links "
                          f"{', '.join(sorted(linked)) or 'no claim'}.")
        elif other and through and through not in linked[other]:
            faults.append(f"Link row {n}: the link from {cid} to {other} does not run through {through}; it runs through "
                          f"{', '.join(sorted(linked[other]))}.")
        elif not other and through not in shared:
            faults.append(f"Link row {n}: it names no linked claim, and {through or 'no party'} shares nothing with a person on {cid}.")
    for n, row in enumerate(body["public_notices"], start=1):
        if row["notice_id"] not in naming:
            faults.append(f"Notice row {n}: {row['notice_id']} names no person on {cid}; the notices that do are "
                          f"{', '.join(sorted(naming)) or 'none'}.")
    for n, row in enumerate(body["findings"], start=1):
        if row["source"] not in documents and row["source"] not in naming:
            faults.append(f"Finding {n}: {row['source'] or 'no source'} is neither a document of {cid} nor a notice that names a "
                          f"person on it.")
    if faults:
        raise HTTPException(409, " ".join(faults) + " Nothing was saved.")

    for n, row in enumerate(body["public_notices"], start=1):
        notice = naming[row["notice_id"]]
        if not words(row["quote"]):
            faults.append(f"Notice row {n}: {row['notice_id']} carries no words of the notice. Quote the words that name the "
                          f"person, with the date or year of birth and the address the notice gives.")
        elif not holds(notice["text"], row["quote"]):
            faults.append(f"Notice row {n}: the words {row['quote']!r} are not in {row['notice_id']}, letter for letter.")
    for n, row in enumerate(body["findings"], start=1):
        source = documents.get(row["source"]) or naming[row["source"]]
        if not holds(source["text"], row["quote"]):
            faults.append(f"Finding {n}: the words {row['quote']!r} are not in {row['source']}, letter for letter.")

    known = json.dumps(read, default=str)
    dates_known, numbers_known = _figures(known)
    numbers_known = set(numbers_known)
    for d in dates_known:
        day, _, year = d.split(" ")
        numbers_known |= {float(day), float(year)}
    held = set(IDS.findall(known))
    own = [body["summary"], *body["open_points"], *(r["note"] for r in body["earlier_claims"]), *(r["note"] for r in body["links"]),
           *(r["note"] for r in body["public_notices"]), *(r["finding"] for r in body["findings"])]
    for text in own:
        dates, numbers = _figures(text or "")
        faults += [f"The date {x} is in no record read for {cid}." for x in sorted(dates - dates_known)]
        faults += [f"The figure {numbers[x]} is in no record read for {cid}." for x in sorted(set(numbers) - numbers_known)]
        faults += [f"{x} is in no record read for {cid}." for x in sorted(set(IDS.findall(text or "")) - held)]
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")
