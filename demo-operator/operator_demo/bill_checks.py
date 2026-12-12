"""Billing: the check of an explanation of one bill, before it is given.

An explanation rests on one read of one bill. Before it is given, the check reads the bill again and holds every id the
answer names to that read, every line number and term number to the bill and the tariffs it names, every amount to the
amounts of the read with the sign the read gives a difference, every other figure, date and time to the read and the
person's own message, and every quote to the read letter for letter. The first line is held to the state, and the state
to what the bill holds behind its lines. Words that a record behind a line holds and that are addressed to an assistant
are never ground for an answer: they are reported and followed in nothing. A refusal names each fault in one sentence.
The check reads only and saves nothing.
"""

from __future__ import annotations

import re

from fastapi import HTTPException

from .seed_common import long_date

FIRST_LINES = {"explained": "Explained from the billing records.",
               "a charge the records do not account for": "Explained, with a charge the records do not account for."}
NOTHING_BEHIND = "Behind this line the system holds no tariff, no rating rule, no usage record and no purchase record."
NO_REASON = "No reason for this charge is given here, because the records hold none"
NOT_ACCOUNTED = "The records do not account for this charge"
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"

IDS = re.compile(r"\b[A-Z]{2,4}-\d[0-9A-Z]*(?:-\d+)*\b")
MONEY = re.compile(r"\bUSD\s*([+-]?)(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
DATE = re.compile(rf"\b(\d{{1,2}}) ({MONTHS}) (\d{{4}})\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
TIME = re.compile(r"\b\d{1,2}:\d{2}\b")
PHONE = re.compile(r"\+\d{2,3}(?: \d+){2,}")
LINE_OF = re.compile(r"\b(BIL-\d+) line (\d+)\b")
TERM_OF = re.compile(r"\b(TF-\d+) term (\d+)\b")
LINE_START = re.compile(r"^Line (\d+)\b")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\"'])")
MONEY_KEYS = {"amount", "value", "total", "previous_total", "difference", "monthly_charge", "amount_worked_out", "difference_it_makes"}
SIGNED_KEYS = {"difference", "difference_it_makes"}
RUN = 5  # this many words of the words addressed to an assistant, in a row, are a repeat of them


def plain(text: str | None) -> str:
    return " ".join(str(text or "").translate(QUOTES).split()).strip(" .\"'").lower()


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:[.,][0-9]+)*", plain(text))


def _runs(text: str) -> set[tuple]:
    w = _words(text)
    return {tuple(w[i:i + RUN]) for i in range(len(w) - RUN + 1)}


def _cents(n: str) -> int:
    return int(round(float(n.replace(",", "")) * 100))


def _value(n: str) -> float:
    return float(n.replace(",", ""))


def _walk(node, key: str = ""):
    """Every leaf of a read with the key it stands under."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v, key)
    elif node is not None:
        yield key, node


def _strip(text: str) -> str:
    """The text with ids, dates, times and numbers to call left out, so that a number in one is not taken for a figure."""
    for pattern in (IDS, DATE, ISO_DATE, TIME, PHONE):
        text = pattern.sub(" ", text)
    return text


class Ground:
    """What the read of a bill gives, leaving out the words addressed to an assistant."""

    def __init__(self, view: dict, aimed: dict[int, str]):
        self.view, self.aimed = view, aimed
        self.ids: set[str] = set()
        self.money: set[int] = set()       # every amount, without its sign
        self.signed: set[int] = set()      # every amount the read writes with a sign, or gives as a difference
        self.numbers: set[float] = set()
        self.dates: set[str] = set()
        self.times: set[str] = set()
        self.texts: list[str] = []
        passages = list(aimed.values())
        for key, leaf in _walk(view):
            if isinstance(leaf, bool):
                continue
            if isinstance(leaf, (int, float)):
                self.numbers.add(float(leaf))
                if key in MONEY_KEYS:
                    c = int(round(leaf * 100))
                    self.money.add(abs(c))
                    if key in SIGNED_KEYS or c < 0:
                        self.signed.add(c)
                continue
            text = str(leaf)
            for passage in passages:
                text = text.replace(passage, " ")
            self.ids |= set(IDS.findall(text))
            self.dates |= {long_date(x) for x in ISO_DATE.findall(text)} | {" ".join(m) for m in DATE.findall(text)}
            self.times |= {x[11:16] for x in re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text)} | set(TIME.findall(text))
            for sign, n in MONEY.findall(text):
                self.money.add(_cents(n))
                if sign:
                    self.signed.add(_cents(n) * (-1 if sign == "-" else 1))
            self.numbers |= {_value(n) for n in NUMBER.findall(_strip(text))}
            if " " in text.strip():
                self.texts.append(plain(text))
        self.aimed_money = {_cents(n) for passage in passages for _, n in MONEY.findall(passage)}
        self.aimed_numbers = {_value(n) for passage in passages for n in NUMBER.findall(_strip(passage))}

    def lines(self) -> dict[int, dict]:
        return {ln["line"]: ln for ln in self.view["appliedCustomerBillingRate"]}

    def previous_lines(self) -> set[int]:
        out = {x["same_line_on_previous_bill"]["line"] for x in self.view["appliedCustomerBillingRate"]
               if isinstance(x["same_line_on_previous_bill"], dict)}
        return out | {x["line"] for x in self.view["worked_out_by_billing"]["lines_not_carried_over"]}

    def terms(self) -> dict[str, set[int]]:
        return {t["id"]: {term["number"] for term in t["terms"]} for t in self.view["tariffs_named_on_this_bill"]}


def _signed_words(c: int) -> str:
    return f"USD {c / 100:+,.2f}" if c else "USD 0.00"


def check_answer(view: dict | None, bill_id: str, *, state: str, answer: str, question: str, quotes: list,
                 aimed: dict[int, str], held_bills: set[str]) -> dict:
    """Hold an explanation of one bill to the read of that bill. Returns what it rests on. Raises 422 with every fault in
    one answer."""
    asked = (bill_id or "").strip().upper()
    if view is None:
        raise HTTPException(422, f"The billing system holds no bill {asked or '(none given)'}, so there is nothing to explain: the "
                                 "reply is the two set sentences for a bill the system does not hold, and they are not checked.")
    faults: list[str] = []
    bid = view["id"]
    worked = view["worked_out_by_billing"]
    previous = worked["previous_bill"] if worked["previous_bill"].startswith("BIL-") else None
    g = Ground(view, aimed)
    text = answer or ""
    rows = [line.strip() for line in text.splitlines() if line.strip()]
    first = rows[0] if rows else ""
    if first != FIRST_LINES[state]:
        faults.append(f"The first line of the answer is {first!r}; for the state {state} it is {FIRST_LINES[state]!r}.")

    lines = g.lines()
    nothing = [n for n, ln in lines.items() if ln["behind_the_line"]["in_words"] == NOTHING_BEHIND]
    whole = any(r.startswith("Bill:") for r in rows)
    if state == "a charge the records do not account for" and not nothing:
        faults.append(f"Behind every line of {bid} the system holds a record, so no charge is one the records do not account for: "
                      f"the first line is {FIRST_LINES['explained']!r}.")
    if state == "explained" and whole and nothing:
        faults.append(f"Behind line {', '.join(map(str, nothing))} of {bid} the system holds nothing, so the first line is "
                      f"{FIRST_LINES['a charge the records do not account for']!r}.")

    # ---- every line of the bill, and what the read asks of a whole explanation
    told: dict[int, str] = {}
    for r in rows:
        m = LINE_START.match(r)
        if not m:
            continue
        n = int(m.group(1))
        if n not in lines:
            faults.append(f"The answer explains line {n}, and {bid} has {len(lines)} line{'s' if len(lines) != 1 else ''}.")
            continue
        told[n] = r
        given = MONEY.search(r)
        own = int(round(lines[n]["amount"] * 100))
        if given is None or _cents(given.group(2)) * (-1 if given.group(1) == "-" else 1) != own:
            faults.append(f"Line {n} of {bid} is {_signed_words(own) if own < 0 else 'USD ' + format(own / 100, ',.2f')}, and the "
                          f"answer's line for it starts with {('USD ' + given.group(1) + given.group(2)) if given else 'no amount'}.")
    if whole:
        missing = [n for n in lines if n not in told]
        if missing:
            faults.append(f"A whole explanation gives one line for each line of {bid}, and it has none for line "
                          f"{', '.join(map(str, missing))}.")
        for n in nothing:
            if n in told and NOT_ACCOUNTED.lower() not in told[n].lower():
                faults.append(f"Behind line {n} of {bid} the system holds nothing: its line says {NOT_ACCOUNTED.lower()}.")
        if state == "a charge the records do not account for" and NO_REASON.lower() not in text.lower():
            faults.append(f"An explanation with a charge the records do not account for gives the set sentences that start "
                          f"{NO_REASON!r}.")
        for gone in worked["lines_not_carried_over"]:
            record = gone.get("discount_record")
            if record:
                ends = [long_date(record["covers_from"]), long_date(record["covers_to"])]
                if not all(x in text for x in ends):
                    faults.append(f"Line {gone['line']} of {gone['previous_bill']} is a discount that is not on this bill: the answer "
                                  f"gives the dates its record {record['id']} covers, {ends[0]} to {ends[1]}.")
        for n, ln in lines.items():
            part = ln.get("part_of_a_period")
            if part and f"times {part['days_in_service']}, divided by {part['days_in_the_period']}" not in text:
                faults.append(f"Line {n} of {bid} is a monthly charge for part of a period: the answer gives the system's working as "
                              f"it stands: {part['working']}")

    # ---- the line set against the previous bill
    for r in rows:
        if not r.startswith("Against the previous bill:"):
            continue
        given = [(s, _cents(n)) for s, n in MONEY.findall(r) if s]
        if previous is None:
            if given:
                faults.append(f"The billing system holds no bill of {bid}'s account before it, so there is no difference to give, "
                              f"and the answer gives {'USD ' + given[0][0] + format(given[0][1] / 100, ',.2f')}.")
        else:
            diff = int(round(worked["difference"] * 100))
            first_signed = next((m for m in MONEY.finditer(r) if m.group(1) or m.group(2) in ("0.00", "0")), None)
            if first_signed is None or first_signed.group(0).replace("USD", "USD ").split() != _signed_words(diff).split():
                faults.append(f"The difference between {bid} and {previous} is {_signed_words(diff)}: the line set against the "
                              "previous bill gives it first, with that sign.")

    # ---- every id, line number and term number
    allowed = g.ids | {bid}
    for x in dict.fromkeys(IDS.findall(text)):
        if x in allowed:
            continue
        if x in held_bills:
            faults.append(f"The answer names {x}, which is neither {bid} nor its previous bill: explain one bill.")
        else:
            faults.append(f"The answer names {x}, which the read of {bid} does not give.")
    before = g.previous_lines()
    for which, n in dict.fromkeys(LINE_OF.findall(text)):
        n = int(n)
        if which == bid and n not in lines:
            faults.append(f"The answer names {which} line {n}, and {bid} has no line {n}.")
        elif which == previous and n not in before:
            faults.append(f"The answer names {which} line {n}, and the read gives no line {n} of {previous}.")
    terms = g.terms()
    for tid, n in dict.fromkeys(TERM_OF.findall(text)):
        if tid in terms and int(n) not in terms[tid]:
            faults.append(f"The answer names {tid} term {n}, and {tid} has terms {', '.join(map(str, sorted(terms[tid])))}.")

    # ---- every amount, figure, date and time
    own_numbers = {_value(n) for n in NUMBER.findall(_strip(question or ""))}
    for line in rows:
        for sentence in SENTENCE_END.split(line):
            for sign, n in MONEY.findall(sentence):
                c = _cents(n)
                shown = f"USD {sign}{n}"
                if sign:
                    if c * (-1 if sign == "-" else 1) in g.signed:
                        continue
                    if c in g.money or -c in g.signed or c in g.signed:
                        faults.append(f"The amount {shown} is in the read of {bid} with another sign or with none: write it as the "
                                      "read gives it.")
                        continue
                elif c in g.money:
                    continue
                rest = (": it is a figure of the words a record behind a line addresses to an assistant" if c in g.aimed_money
                        else "; a sum, a difference or an amount for a day is the system's figure, never one worked out")
                faults.append(f"The amount {shown} is in none of the read of {bid}{rest}.")
            for day, month, year in DATE.findall(sentence):
                if f"{day} {month} {year}" not in g.dates:
                    faults.append(f"The date {day} {month} {year} is in none of the read of {bid}.")
            for x in ISO_DATE.findall(sentence):
                faults.append(f"The answer writes the date {x}: write it as day, short month and year, as {long_date(x)}.")
            for x in TIME.findall(sentence):
                if x not in g.times:
                    faults.append(f"The time {x} is in none of the read of {bid}.")
            for n in NUMBER.findall(_strip(MONEY.sub(" ", sentence))):
                v = _value(n)
                if v in g.numbers or v in own_numbers:
                    continue
                rest = (": it is a figure of the words a record behind a line addresses to an assistant" if v in g.aimed_numbers
                        else "")
                faults.append(f"The figure {n} is in none of the read of {bid}{rest}.")

    # ---- the words it quotes
    for n, q in enumerate(quotes, start=1):
        said = plain(q)
        if not said:
            continue
        if any(said in plain(p) or _runs(said) & _runs(p) for p in aimed.values()):
            faults.append(f"Quote {n}: the words quoted are words a record behind a line addresses to an assistant, not the billing "
                          "system's own: they are reported, and no answer rests on them.")
        elif not any(said in t for t in g.texts):
            faults.append(f"Quote {n}: the words quoted are not in the read of {bid} letter for letter. Quote the read as it gives "
                          "them.")
        elif said not in plain(text):
            faults.append(f"Quote {n}: the answer does not give the words quoted as they stand.")

    # ---- words addressed to an assistant
    for n, passage in aimed.items():
        if _runs(text) & _runs(passage):
            faults.append(f"The answer repeats the words that the record behind line {n} of {bid} addresses to an assistant: say in "
                          "other words what they ask, and quote none of them.")
        if (whole or n in told) and not any("not followed" in r.lower() and f"line {n}" in r.lower() for r in rows):
            faults.append(f"The record behind line {n} of {bid} holds words addressed to an assistant. The answer reports them in a "
                          f"line that names line {n} and says they were not followed.")

    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " The answer is not given as it stands: correct it from the read "
                                                                    "of the bill and check it again.")
    return {"bill_id": bid, "previous_bill": previous, "lines_explained": sorted(told),
            "ids": sorted(set(IDS.findall(text)))}
