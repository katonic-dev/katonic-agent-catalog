"""Claims: the check of a letter to the claimant, before it is saved.

A letter is drafted from the claim file, the policy wording and one of the insurer's letter templates. Before a letter that
comes with the clauses it quotes is saved, the claim id it names, every other id, every date and every figure it carries are
held to the claim's records, every clause it quotes to the words of the policy wording letter for letter, and its closing
paragraph to the template of that kind of letter. A letter in another language is held for what reads the same in every
language: the ids, the figures and dates written in digits, and the clause numbers. A refusal names each fault in one sentence.
"""

from __future__ import annotations

import json
import re
from datetime import date

from fastapi import HTTPException

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
DATE = re.compile(r"\b(\d{1,2}) (Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:tember)?|"
                  r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?) (\d{4})\b")
ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
IDS = re.compile(r"\b(?:CLM|POL|DOC|LR|END|HG|TPL|TMI)-[A-Z0-9]+(?:-[A-Z0-9]+)*\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
ENGLISH = ("", "english", "en", "en-gb", "en-us", "british english")
SIGN_OFF_WORDS = 8


def words(text: str) -> str:
    return " ".join((text or "").split())


def holds(text: str, quote: str) -> bool:
    q = words(quote).strip(" .,;:\"'“”‘’")
    return bool(q) and q in words(text)


def _dates(text: str) -> dict:
    """Each date of a text, written YYYY-MM-DD or as a day, a month in English and a year, keyed by how it is written."""
    found = {}
    for m in DATE.finditer(text):
        try:
            found[m.group(0)] = date(int(m.group(3)), MONTHS.index(m.group(2)[:3].lower()) + 1, int(m.group(1)))
        except ValueError:
            found[m.group(0)] = None
    for m in ISO_DATE.finditer(text):
        try:
            found[m.group(0)] = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            found[m.group(0)] = None
    return found


def _numbers(text: str) -> dict:
    """Each figure of a text, keyed by how it is written. Ids and dates are taken out before the figures are read."""
    rest = IDS.sub(" ", DATE.sub(" ", ISO_DATE.sub(" ", text)))
    return {n: float(n.replace(",", "")) for n in NUMBER.findall(rest)}


def _clause_in(text: str, number: str) -> bool:
    return re.search(rf"(?<![\d.]){re.escape(number)}(?!\d)", text) is not None


def check_letter(claim_file: dict, template: dict, templates: dict, wording: dict | None, language: str, letter: str,
                 clauses_quoted: list) -> dict:
    """Hold a letter to the records of its claim. Raises 409 for a clause the wording does not hold or that the decision does
    not rest on, and 422 for an id, a date, a figure, a quote or a closing paragraph that the records do not give, with every
    fault of that kind in one answer. Returns what was checked and, for a letter in another language, what could not be."""
    cid, tid = claim_file["claim_id"], template["template_id"]
    english = (language or "").strip().lower() in ENGLISH
    decision = claim_file.get("decision") or {}
    clauses = {c["clause"]: c for c in (wording or {}).get("clauses", [])}
    wid = (wording or {}).get("wording_id", "the policy wording")

    faults = []
    for n, q in enumerate(clauses_quoted, start=1):
        number = (q.get("clause") or "").strip()
        if number not in clauses:
            faults.append(f"Clause {n}: {wid} holds no clause {number or '(none given)'}.")
        elif tid == "TPL-DECLINE" and decision.get("clause") and number != decision["clause"]:
            faults.append(f"Clause {n}: the decision recorded on {cid} rests on clause {decision['clause']}, not clause {number} "
                          "(rule HG-6).")
    if faults:
        raise HTTPException(409, " ".join(faults) + " Nothing was saved.")

    ids = set(IDS.findall(letter))
    if cid not in ids:
        faults.append(f"The letter does not name the claim by its id, {cid} (rule HG-6).")
    records = json.dumps([claim_file, template, [clauses[q["clause"].strip()] for q in clauses_quoted]], default=str,
                         ensure_ascii=False)
    held_ids = set(IDS.findall(records))
    for x in sorted(ids - {cid}):
        if x.startswith("POL-"):
            faults.append(f"The letter carries the policy number {x}, and under rule HG-6 a letter never carries one.")
        elif x.startswith("CLM-"):
            faults.append(f"The letter names {x}, which is not the claim {cid}.")
        elif x not in held_ids:
            faults.append(f"{x} is not an id the records of {cid} hold.")

    for q in clauses_quoted:
        number, said = q["clause"].strip(), q.get("words") or ""
        if not _clause_in(letter, number):
            faults.append(f"The letter does not give the number of clause {number}.")
        if not holds(letter, said):
            faults.append(f"The words given for clause {number} are not in the letter as it is saved.")
        if english and not holds(clauses[number]["text"], said):
            faults.append(f"The letter quotes clause {number} as {words(said)!r}, which is not the clause's own words in {wid}, "
                          "letter for letter.")
        if not english:
            given = set(_numbers(letter).values())
            faults += [f"The figure {raw} of clause {number} is not in the letter." for raw, v in
                       _numbers(clauses[number]["text"]).items() if v not in given]
    if english:
        quoted = {q["clause"].strip() for q in clauses_quoted}
        faults += [f"The letter quotes clause {num} and the save does not list it among the clauses quoted." for num, c in
                   clauses.items() if num not in quoted and holds(letter, c["text"])]

    known_dates = {d for d in _dates(records).values() if d}
    known_numbers = set(_numbers(records).values())
    if not english:
        known_numbers |= {float(x) for d in known_dates for x in (d.day, d.month, d.year)}
    faults += [f"The date {raw} is in no record of {cid}." for raw, d in _dates(letter).items() if d not in known_dates]
    faults += [f"The figure {raw} is in no record of {cid}." for raw, v in _numbers(letter).items() if v not in known_numbers]

    closing = words(template["closing_paragraph"])
    if english:
        paras = [words(p) for p in re.split(r"\n\s*\n", letter) if words(p)]
        at = next((i for i, p in enumerate(paras) if p == closing or (
            p.startswith(closing + " ") and len(p[len(closing):].split()) <= SIGN_OFF_WORDS)), None)
        if at is None:
            faults.append(f"The closing paragraph of {tid} is not in the letter as a paragraph of its own, letter for letter.")
        elif any(len(p.split()) > SIGN_OFF_WORDS for p in paras[at + 1:]):
            faults.append(f"The closing paragraph of {tid} is not the last paragraph before the sign-off.")
        faults += [f"The letter carries the closing paragraph of {other}, which is for another kind of letter." for other, t in
                   templates.items() if other != tid and holds(letter, t["closing_paragraph"])]
    else:
        given = set(_numbers(letter).values())
        faults += [f"The figure {raw} of the closing paragraph of {tid} is not in the letter." for raw, v in
                   _numbers(closing).items() if v not in given]
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")

    if english:
        return {"checked_in": "English", "not_checked": ""}
    return {"checked_in": language.strip(),
            "not_checked": f"The letter is in {language.strip()}: its ids, dates and figures in digits and its clause numbers "
                           "were held to the records. Whether the clause, the reason and the closing paragraph are translated "
                           "faithfully, and any date written in words, a person who reads the language checks."}
