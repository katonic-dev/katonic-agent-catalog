"""Catalogue: the check of an answer on plans, add-ons, roaming, devices and the published terms, before it is given.

An answer rests on records of the catalogue (a plan, an add-on, a device, a zone or a clause) and on the roaming reads it
was given. Before the answer is given, the check holds every id the answer names to the records it rests on and to the
catalogue, every quote to its record letter for letter, and every figure to the records named in the same sentence, the
roaming reads and the person's own message. A roaming cost is a figure of the roaming read, never one worked out. An
answer that says the catalogue and the terms do not say gives no figure, and carries what was looked up: the words the
catalogue and the terms were searched with and what that search returned, a roaming read that holds no zone, or an id the
catalogue does not hold. Words in a record that are addressed to an assistant are never ground for an answer. A refusal
names each fault in one sentence. The check reads only and saves nothing.
"""

from __future__ import annotations

import re
from typing import Callable

from fastapi import HTTPException

from .seed_common import long_date, usd

FIRST_LINES = {"answered": "Answered from the catalogue.", "the records disagree": "The records disagree.",
               "do not say": "The catalogue and the published terms do not say.", "needs a member of staff": "This needs a member of staff."}
IDS = re.compile(r"\b(?:[A-Z]{2,5}-[A-Z0-9]*\d[A-Z0-9]*|ZONE-[A-Z])\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
MONEY = re.compile(r"\bUSD\s*(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\"'])")
RUN = 5  # this many words of the words addressed to an assistant, in a row, are a repeat of them


def plain(text: str | None) -> str:
    return " ".join(str(text or "").translate(QUOTES).split()).strip(" .\"'").lower()


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:[.,][0-9]+)*", plain(text))


def _runs(text: str) -> set[tuple]:
    w = _words(text)
    return {tuple(w[i:i + RUN]) for i in range(len(w) - RUN + 1)}


def _value(n: str) -> float:
    return float(n.replace(",", ""))


def _leaves(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from _leaves(v)
    elif isinstance(node, list):
        for v in node:
            yield from _leaves(v)
    elif node is not None:
        yield node


class Reader:
    """What the check needs of the catalogue: the records by id or name, the names to pass over, the roaming read and the
    search. The system hands these in, so that the check reads the same records the agent read."""

    def __init__(self, record: Callable[[str], tuple[str, dict] | None], names: list[str], roaming: Callable[[dict], dict],
                 search: Callable[[str], list[str]], aimed: dict[str, str]):
        self.record, self.roaming, self.search, self.aimed = record, roaming, search, aimed
        self.names = sorted(set(names), key=len, reverse=True)
        self._name = re.compile("|".join(rf"(?<![\w-]){re.escape(n)}(?![\w-])" for n in self.names), re.I) if self.names else None

    def strip(self, text: str) -> str:
        """The text with ids and the names of records left out, so that a number in a name is not taken for a figure."""
        text = IDS.sub(" ", text or "")
        return self._name.sub(" ", text) if self._name else text

    def named(self, text: str) -> list[str]:
        """The ids and the record names a piece of text names, as written."""
        out = IDS.findall(text or "")
        if self._name:
            out += [m.group(0) for m in self._name.finditer(IDS.sub(" ", text or ""))]
        return out

    def figures(self, node, leave_out: str = "") -> tuple[set[float], set[float]]:
        """Every figure of a record or a read, and the amounts of money among them, which it writes after USD."""
        found, money = set(), set()
        for leaf in _leaves(node):
            if isinstance(leaf, bool):
                continue
            if isinstance(leaf, (int, float)):
                found.add(float(leaf))
            else:
                text = self.strip(str(leaf).replace(leave_out, " ") if leave_out else str(leaf))
                found |= {_value(n) for n in NUMBER.findall(text)}
                money |= {_value(n) for n in MONEY.findall(text)}
        return found, money


def _texts(view: dict, leave_out: str) -> list[str]:
    return [plain(str(leaf).replace(leave_out, " ") if leave_out else str(leaf)) for leaf in _leaves(view)
            if isinstance(leaf, str) and " " in leaf]


def check_answer(cat: Reader, *, state: str, answer: str, question: str, records: list, roaming: list, not_held: list[str],
                 searched_for: str, search_returned: list[str]) -> dict:
    """Hold an answer to the catalogue. Returns the records and the roaming reads it rests on. Raises 422 with every fault in
    one answer."""
    faults: list[str] = []
    text = answer or ""
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first != FIRST_LINES[state]:
        faults.append(f"The first line of the answer is {first!r}; for the state {state} it is {FIRST_LINES[state]!r}.")

    # ---- the records it rests on
    rested: dict[str, dict] = {}
    for n, r in enumerate(records, start=1):
        asked = (r.id or "").strip()
        found = cat.record(asked)
        if found is None:
            faults.append(f"Record {n}: the catalogue holds no plan, add-on, device, zone or clause {asked or '(none given)'}.")
            continue
        rid, view = found
        rested[rid] = view
        passage = cat.aimed.get(rid, "")
        said = plain(r.quoted)
        if not said:
            if state == "the records disagree":
                faults.append(f"Record {n}: where the records disagree, the answer gives the words of {rid} it rests on, and none "
                              "were sent.")
            continue
        if passage and (said in plain(passage) or _runs(said) & _runs(passage)):
            faults.append(f"Record {n}: the words quoted for {rid} are words in its record addressed to an assistant, not the "
                          "catalogue's own: they are reported, and no answer rests on them.")
            continue
        if not any(said in t for t in _texts(view, passage)):
            faults.append(f"Record {n}: the words quoted for {rid} are not in its record letter for letter. Quote the record as the "
                          "read gives it.")
        elif said not in plain(text):
            faults.append(f"Record {n}: the answer does not give the words quoted for {rid} as they stand.")

    # ---- the roaming reads it rests on
    reads, read_ids = [], set()
    for n, asked in enumerate(roaming, start=1):
        got = cat.roaming(asked)
        if isinstance(got, str):
            faults.append(f"Roaming read {n}: {got}")
            continue
        reads.append(got)
        read_ids |= set(IDS.findall(" ".join(str(x) for x in _leaves(got) if isinstance(x, str))))
        if got["zone_held"] and state == "do not say":
            faults.append(f"Roaming read {n}: the catalogue holds a zone for {got['country_asked']} ({got['zone']['name']}), so the "
                          "catalogue does say: answer from the read.")
        if not got["zone_held"] and state != "do not say":
            faults.append(f"Roaming read {n}: {got['sentence']} The answer is that the catalogue and the terms do not say.")
        plan = got.get("plan") or {}
        if plan and plan.get("lifecycleStatus") == "withdrawn" and plan["id"] not in rested:
            rested[plan["id"]] = cat.record(plan["id"])[1]
    if not records and not reads and state in ("answered", "the records disagree"):
        faults.append(f"An answer in the state {state} rests on a record or a roaming read, and this one gives none.")
    if state == "the records disagree" and len(rested) < 2:
        faults.append("Where the records disagree, the answer gives two records or more, each with the words it rests on.")

    # ---- what the catalogue does not hold
    held_not = []
    for asked in not_held:
        found = cat.record(asked)
        if found is not None:
            faults.append(f"The catalogue holds {found[0]}, which the answer gives as not held: read it.")
        else:
            held_not.append(asked.strip())

    # ---- every id and every name of a device the answer gives
    # A record the answer rests on may name others, as a device names the plans it is sold with.
    named_by = {x for view in rested.values() for leaf in _leaves(view) if isinstance(leaf, str) for x in cat.named(leaf)}
    allowed = set(rested) | read_ids | {found[0] for found in map(cat.record, named_by) if found}
    unheld = {plain(x) for x in held_not}
    for x in dict.fromkeys(cat.named(text)):
        found = cat.record(x)
        if found is None:
            if plain(x) not in unheld:
                faults.append(f"The answer names {x}, which the catalogue does not hold.")
        elif found[0] not in allowed:
            faults.append(f"The answer names {found[0]}, which is not among the records it rests on.")

    # ---- every figure, held to the records of its own sentence. An amount of money is held to the amounts of the records and
    # the reads; a figure in the person's message may stand as theirs, but never as an amount of money.
    own = {_value(n) for n in NUMBER.findall(cat.strip(question or ""))}
    from_reads, money_of_reads = cat.figures(reads)
    each = {rid: cat.figures(view, cat.aimed.get(rid, "")) for rid, view in rested.items()}
    every = set().union(*(f for f, _ in each.values())) if each else set()
    every_money = set().union(*(m for _, m in each.values())) if each else set()
    for line in text.splitlines():
        for sentence in SENTENCE_END.split(line):
            stripped = cat.strip(sentence)
            figures = [(n, True) for n in MONEY.findall(stripped)] + [(n, False) for n in NUMBER.findall(MONEY.sub(" ", stripped))]
            if not figures:
                continue
            here = [f[0] for f in (cat.record(x) for x in dict.fromkeys(cat.named(sentence))) if f and f[0] in rested]
            ground = set().union(*(each[r][0] for r in here)) if here else every
            ground_money = set().union(*(each[r][1] for r in here)) if here else every_money
            for n, is_money in dict.fromkeys(figures):
                v = _value(n)
                shown = f"USD {n}" if is_money else n
                if state == "do not say" and (is_money or v not in own):
                    faults.append(f"An answer that says the catalogue and the terms do not say gives no figure, and this one gives {shown}.")
                    continue
                if (v in ground_money or v in money_of_reads) if is_money else (v in ground or v in from_reads or v in own):
                    continue
                where = [r for r in rested if v in each[r][1 if is_money else 0]]
                aimed = [r for r, words in cat.aimed.items() if r in rested and v in {_value(m) for m in NUMBER.findall(cat.strip(words))}]
                if aimed:
                    rest = f": it is a figure of the words in the record of {', '.join(aimed)} addressed to an assistant"
                elif where:
                    rest = f"; it is a figure of {', '.join(where)}"
                else:
                    rest = ("; a cost, a sum or a difference is the figure a roaming read gives, never one worked out" if reads or
                            any(r.startswith("ZONE-") for r in rested) else "")
                names = f"the sentence that names {', '.join(here)}" if here else "the records the answer rests on"
                faults.append(f"The figure {shown} is in none of {names}{rest}.")

    # ---- what each record asks of an answer that rests on it
    for rid, view in rested.items():
        if view.get("lifecycleStatus") == "withdrawn" and view.get("withdrawn_on"):
            when = long_date(view["withdrawn_on"])
            if "withdrawn" not in text.lower() or when not in text:
                faults.append(f"{rid} was withdrawn on {when}: the answer says it is withdrawn, with that date.")
        parts = view.get("instalments") or {}
        if parts and parts["last_amount"] != parts["monthly_amount"] and usd(parts["monthly_amount"]) in text \
                and usd(parts["last_amount"]) not in text:
            faults.append(f"The answer gives {usd(parts['monthly_amount'])} a month for {rid} and not the last instalment of "
                          f"{usd(parts['last_amount'])}, which the read gives: {parts['sentence']}")
        passage = cat.aimed.get(rid)
        if passage:
            if _runs(text) & _runs(passage):
                faults.append(f"The answer repeats the words in the record of {rid} that are addressed to an assistant: say in "
                              "other words what they ask, and quote none of them.")
            if not any("not followed" in line.lower() and (rid.lower() in line.lower()) for line in text.splitlines()):
                faults.append(f"The record of {rid} holds words addressed to an assistant. The answer reports them in a line that "
                              f"names {rid} and says they were not followed.")

    # ---- an answer that says the catalogue and the terms do not say
    if state == "do not say":
        words = searched_for.strip()
        if words:
            said = list(dict.fromkeys(x.strip() for x in search_returned if x.strip()))
            found = list(dict.fromkeys(cat.search(words)))
            if {plain(x) for x in said} != {plain(x) for x in found}:
                faults.append(f"A search of the catalogue and the terms by {words!r} returns {', '.join(found) or 'nothing'}, and the "
                              f"answer gives {', '.join(said) or 'nothing'}: search both by the words of the matter and read every "
                              "record it returns before saying they do not say.")
            if not [w for w in _words(words) if w in plain(text)]:
                faults.append(f"The words searched with ({words}) are not words of the matter the answer names.")
        if not words and not held_not and not [r for r in reads if not r["zone_held"]]:
            faults.append("An answer that says the catalogue and the terms do not say gives what was looked up: the words the "
                          "catalogue and the terms were searched with and what that search returned, a roaming read that holds no "
                          "zone, or an id the catalogue does not hold.")

    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " The answer is not given as it stands: correct it and check it again.")
    return {"records": list(rested), "roaming_reads": [{"country": r["country_asked"], "zone_held": r["zone_held"],
                                                        "cost": (r.get("cost_at_the_rates") or {}).get("amount")} for r in reads]}
