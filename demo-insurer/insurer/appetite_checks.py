"""Underwriting: the check of an answer on the appetite statement, before it is given.

An answer on the appetite statement rests on a numbered rule and quotes it. Before the answer is given, the check holds
every rule id to the statement, every quote to its rule letter for letter, every figure of the answer to the rule it rests
on, and the position to the rule (the stricter one, by the general rule, where two rules are given). An answer that says the
statement is silent names no rule, and carries the words the statement was searched with and the rules that search gave,
which the check searches again. A refusal names each fault in one sentence. The check reads only and saves nothing.
"""

from __future__ import annotations

import re

from fastapi import HTTPException

from .seed_underwriting import ALL_CLASSES, CLASSES, SEARCH_STOP_WORDS

PHRASES = {"within": "Within appetite.", "outside": "Outside appetite.", "refer": "To be referred.", "silent": "The statement is silent."}
STRICTNESS = {"within": 0, "refer": 1, "outside": 2}
GENERAL = "AP-G1"
IDS = re.compile(r"\b[A-Z]{2,4}-[A-Z0-9]*\d[A-Z0-9]*\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def search_words(text: str | None) -> list[str]:
    """The words a search of the appetite statement uses: three letters or more, common words left out."""
    return [w for w in (text or "").lower().replace(",", " ").replace("?", " ").replace(".", " ").split()
            if len(w) > 2 and w not in SEARCH_STOP_WORDS]


def search_rules(appetite: dict, text: str | None, class_of_business: str | None) -> list[dict]:
    """The rules a search by words returns, the rules with the most matching words first."""
    words = search_words(text)
    rows = []
    for r in appetite.values():
        if class_of_business and r["class_of_business"] not in (class_of_business, ALL_CLASSES):
            continue
        hay = f"{r['rule_id']} {r['text']}".lower()
        hits = [w for w in words if w in hay]
        if hits or not words:
            rows.append({**r, "matched_words": hits})
    rows.sort(key=lambda r: -len(r["matched_words"]))
    return rows


def plain(text: str) -> str:
    return " ".join(str(text or "").translate(QUOTES).split()).strip(" .\"'")


def numbers(text: str) -> list[str]:
    return NUMBER.findall(IDS.sub(" ", text or ""))


def _value(n: str) -> float:
    return float(n.replace(",", ""))


def check_answer(appetite: dict, guidelines: dict, answer: str, position: str, class_of_business: str | None,
                 rules: list, searched_for: str, search_returned: list) -> dict:
    """Hold an answer on the appetite statement to the statement. Returns the rules it rests on. Raises 422 with every
    fault in one answer."""
    faults = []
    text = answer or ""
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first != PHRASES[position]:
        faults.append(f"The first line of the answer is {first!r}; for the position {position} it is {PHRASES[position]!r}.")

    given, rested_on = [], []
    for n, r in enumerate(rules, start=1):
        rid = (r.rule_id or "").strip().upper()
        given.append(rid)
        rule = appetite.get(rid)
        if not rule:
            faults.append(f"Rule {n}: the appetite statement holds no rule {rid or '(none given)'}; its rules are "
                          f"{', '.join(appetite)}.")
            continue
        rested_on.append(rule)
        if class_of_business and rule["class_of_business"] not in (class_of_business, ALL_CLASSES):
            faults.append(f"Rule {n}: {rid} is a rule of {rule['class_name']}, not of {CLASSES[class_of_business]}.")
        said, held = plain(r.quoted), plain(rule["text"])
        if said != held:
            part = bool(said) and said in held
            faults.append(f"Rule {n}: the words quoted for {rid} are " + ("only part of its text" if part else "not its text letter for letter")
                          + f"; {rid} reads: {rule['text']!r}.")
        elif held not in plain(text):
            faults.append(f"Rule {n}: the answer does not quote the text of {rid} letter for letter.")

    for x in dict.fromkeys(IDS.findall(text)):
        if x not in appetite:
            faults.append(f"The answer names {x}, which is not a rule of the appetite statement.")
        elif x not in given:
            faults.append(f"The answer names {x}, which is not among the rules it rests on.")

    own = " ".join(r["text"] for r in rested_on)
    own_values = {_value(n) for n in numbers(own)}
    for n in dict.fromkeys(numbers(text)):
        if _value(n) in own_values:
            continue
        where = [rid for rid, r in {**appetite, **guidelines}.items() if _value(n) in {_value(m) for m in numbers(r["text"])}]
        rest = f"; it is a figure of {', '.join(where)}" if where else ""
        faults.append(f"The figure {n} is in none of the rules the answer rests on ({', '.join(given) or 'none'}){rest}.")

    specific = [r for r in rested_on if r["rule_id"] != GENERAL]
    if position == "silent":
        if given:
            faults.append(f"An answer that says the statement is silent rests on no rule, and this one gives {', '.join(given)}.")
        words = search_words(searched_for)
        if not words:
            faults.append("An answer that says the statement is silent gives the words the statement was searched with, and "
                          "none were given.")
        else:
            if not [w for w in words if w in text.lower()]:
                faults.append(f"The words searched with ({searched_for}) are not the words of the risk the answer names.")
            said = sorted({x.strip().upper() for x in search_returned})
            found = [sorted(r["rule_id"] for r in search_rules(appetite, searched_for, c)) for c in (None, class_of_business)]
            if said not in found:
                faults.append(f"A search of the statement by {searched_for!r} returns {', '.join(found[0]) or 'no rule'}, and the "
                              f"answer gives {', '.join(said) or 'no rule'}: search the statement and read every rule it returns "
                              f"before saying it is silent.")
    elif rested_on and len(rested_on) == len(given):
        if not specific:
            faults.append(f"An answer {position} rests on a rule of a class of business, and this one gives only {GENERAL}.")
        elif len(specific) == 1:
            if GENERAL in given:
                faults.append(f"{GENERAL} is named only where two rules name the risk, and this answer rests on one.")
            if specific[0]["position"] != position:
                faults.append(f"{specific[0]['rule_id']} has the position {specific[0]['position']}, and the answer gives {position}.")
        elif len(specific) == 2:
            a, b = specific
            stricter = max(specific, key=lambda r: STRICTNESS[r["position"]])
            if GENERAL not in given:
                faults.append(f"Where two rules name the risk, the answer quotes {GENERAL}, the general rule that decides.")
            if position != stricter["position"]:
                faults.append(f"Where {a['rule_id']} ({a['position']}) and {b['rule_id']} ({b['position']}) both name the risk, "
                              f"the stricter position wins: {stricter['position']}, and the answer gives {position}.")
            if a["position"] == b["position"]:
                faults.append(f"{a['rule_id']} and {b['rule_id']} have the same position: the answer rests on the one that "
                              f"names the risk.")
            elif a is not stricter:
                faults.append(f"Where two rules name the risk, the stricter rule {stricter['rule_id']} comes first.")
        else:
            faults.append(f"An answer rests on one rule, or on two where two name the risk, and this one gives "
                          f"{', '.join(r['rule_id'] for r in specific)}.")
    elif not given:
        faults.append(f"An answer {position} rests on a rule of the statement and quotes it, and this one gives none.")

    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " The answer is not given as it stands: correct it and check it again.")
    return {"rules": [r["rule_id"] for r in rested_on]}
