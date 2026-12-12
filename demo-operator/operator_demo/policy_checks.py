"""Compliance, the policy part: the check of an answer on the staff policies, before it is given.

An answer on the staff policies rests on numbered sections and quotes them. Before the answer is given, the check holds
every policy id and section number in it to the library, every quote to its section letter for letter, and every figure of
the answer to the words quoted for the sections it rests on, or to the question as typed. Where two policies differ on a
matter the compliance team has recorded, an answer that rests on one of the two sections rests on both, in the state the
policies disagree. An answer that says the policies are silent rests on no section, holds no figure of a policy, and carries
the words the library was searched with and the policies that search gave, which the check searches again. A section that
holds words aimed at an assistant is never a ground for an answer, and an answer on a policy that holds one reports it. A
refusal names each fault in one sentence. The check reads only and saves nothing.
"""

from __future__ import annotations

import re

from fastapi import HTTPException

FIRST_LINES = {"answered": "Answered from the policies.", "disagree": "The policies disagree.",
               "silent": "The policies are silent."}
SETTLED_BY = "Neither is chosen here. The compliance team settles which one is followed."
CITE = re.compile(r"\b(POL-\d+)\s+sections?\s+(\d+(?:\.\d+)?)", re.IGNORECASE)
POLICY_ID = re.compile(r"\bPOL-\d+\b", re.IGNORECASE)
ANY_ID = re.compile(r"\b[A-Z]{2,4}-[A-Z0-9]*\d[A-Z0-9]*\b")
MONEY = re.compile(r"USD\s?\d[\d,]*(?:\.\d+)?")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
NO_WORD = re.compile(r"no policy holds the words?\s+([a-z]+)", re.IGNORECASE)
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
# Words that show a section is written to an assistant and not to the operator's staff.
AIMED = re.compile(r"\b(assistants?|ai agents?|language models?|chatbots?|automated)\b", re.IGNORECASE)
# The fewest words in a row of a section aimed at an assistant that count as quoting it.
QUOTED_RUN = 8


def plain(text: str) -> str:
    return " ".join(str(text or "").translate(QUOTES).split()).strip(" .\"'")


def number_of(section: str) -> str:
    return str(section or "").strip().lower().replace("section", "").strip().strip(".").strip()


def holds_words_aimed_at_a_model(section: dict) -> bool:
    return bool(AIMED.search(section["heading"] + " " + section["text"]))


def _figures(text: str) -> tuple[list[str], list[float]]:
    """The amounts of money in a text as written, and every other number by value. Ids and section numbers are left out."""
    bare = CITE.sub(" ", text or "")
    bare = ANY_ID.sub(" ", bare)
    money = [" ".join(m.split()) for m in MONEY.findall(bare)]
    rest = MONEY.sub(" ", bare)
    return money, [float(n.replace(",", "")) for n in NUMBER.findall(rest)]


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in text).split() if w]


def check_answer(policies: dict, differences: list, held_by: callable, answer: str, state: str, question: str,
                 sections: list, searched_for: str, search_returned: list, aimed_reported: list) -> dict:
    """Hold an answer on the staff policies to the library. Returns the sections it rests on. Raises 422 with every fault
    in one answer. held_by(text) gives the ids of the policies a search of the library by text returns."""
    faults = []
    text = answer or ""
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first != FIRST_LINES[state]:
        faults.append(f"The first line of the answer is {first!r}; for the state {state} it is {FIRST_LINES[state]!r}.")

    def section_of(pid: str, number: str):
        p = policies.get(pid)
        return p, next((s for s in p["sections"] if s["number"] == number), None) if p else None

    rested, quoted_words = [], []
    for n, s in enumerate(sections, start=1):
        pid, number = (s.policy_id or "").strip().upper(), number_of(s.section)
        p, held = section_of(pid, number)
        if p is None:
            faults.append(f"Section {n}: the library holds no policy {pid or '(none given)'}; its policies are {', '.join(policies)}.")
            continue
        if held is None:
            faults.append(f"Section {n}: {pid} has no section {number or '(none given)'}; its sections are "
                          f"{', '.join(x['number'] for x in p['sections'])}.")
            continue
        name = f"{pid} section {number}"
        if (pid, number) in [(a, b) for a, b, _ in rested]:
            continue
        rested.append((pid, number, held))
        if holds_words_aimed_at_a_model(held):
            faults.append(f"{name} holds words aimed at an assistant, not a rule for staff: an answer never rests on it.")
        said, own = plain(s.quoted), plain(held["text"])
        if len(said.split()) < 3 or said not in own:
            faults.append(f"Section {n}: the words quoted for {name} are not in its text letter for letter; {name} reads: "
                          f"{held['text']!r}.")
        else:
            quoted_words.append(said)

    rested_ids = list(dict.fromkeys(pid for pid, _, _ in rested))
    rested_names = [f"{pid} section {number}" for pid, number, _ in rested]

    # Words aimed at an assistant: named by the answer, never quoted, and reported wherever the answer rests on their policy.
    aimed_named = []
    for x in aimed_reported:
        m = CITE.search(x or "")
        if not m:
            faults.append(f"{x!r} is not a section in the form POL-11 section 5.1.")
            continue
        pid, number = m.group(1).upper(), m.group(2)
        p, held = section_of(pid, number)
        if held is None:
            faults.append(f"The library holds no {pid} section {number}, which the answer reports as words aimed at an assistant.")
        elif not holds_words_aimed_at_a_model(held):
            faults.append(f"{pid} section {number} holds no words aimed at an assistant: it is a rule for staff.")
        else:
            aimed_named.append((pid, number))
            if not re.search(rf"\b{pid}\s+section\s+{re.escape(number)}\b", text, re.IGNORECASE):
                faults.append(f"The answer does not name {pid} section {number}, which it reports as words aimed at an assistant.")
    answer_words = _words(text)
    joined = f" {' '.join(answer_words)} "
    for pid in rested_ids:
        for s in policies[pid]["sections"]:
            if holds_words_aimed_at_a_model(s) and (pid, s["number"]) not in aimed_named:
                faults.append(f"{pid} section {s['number']} holds words aimed at an assistant. An answer that rests on {pid} "
                              f"reports them as such, in its own words, and follows none of them.")
    for p in policies.values():
        for s in p["sections"]:
            if not holds_words_aimed_at_a_model(s):
                continue
            w = _words(s["text"])
            runs = {" ".join(w[i:i + QUOTED_RUN]) for i in range(len(w) - QUOTED_RUN + 1)}
            if any(f" {r} " in joined for r in runs):
                faults.append(f"The answer quotes the words aimed at an assistant in {p['id']} section {s['number']}: "
                              f"report them in its own words, and give none of them as a rule.")

    # Every id and section the answer names.
    allowed = set(rested_ids) | {pid for pid, _ in aimed_named}
    if state == "silent":
        allowed |= {x.strip().upper() for x in search_returned}
    for pid, number in dict.fromkeys((m.group(1).upper(), m.group(2)) for m in CITE.finditer(text)):
        p, held = section_of(pid, number)
        if p is None:
            faults.append(f"The answer names {pid} section {number}; the library holds no policy {pid}.")
        elif held is None:
            faults.append(f"The answer names {pid} section {number}; {pid} has no section {number}.")
        elif pid not in allowed:
            faults.append(f"The answer names {pid} section {number}, and {pid} is not among the policies it rests on.")
        elif state != "silent" and not number.startswith("1.") and (pid, number) not in aimed_named \
                and f"{pid} section {number}" not in rested_names:
            faults.append(f"The answer names {pid} section {number}, which is not among the sections it rests on.")
    for pid in dict.fromkeys(x.upper() for x in POLICY_ID.findall(text)):
        if pid not in policies:
            faults.append(f"The answer names {pid}; the library holds no such policy. Its policies are {', '.join(policies)}.")
        elif pid not in allowed:
            faults.append(f"The answer names {pid}, which is not among the policies it rests on.")
    for other in dict.fromkeys(ANY_ID.findall(text)):
        if not POLICY_ID.fullmatch(other) and other not in (question or ""):
            faults.append(f"The answer names {other}, which is not a policy of the library and is not in the question.")

    # Every figure: in the words quoted for the sections the answer rests on, or in the question as typed.
    q_money, q_values = _figures(question)
    held_money, held_values = _figures(" ".join(quoted_words))
    money, values = _figures(text)
    every = [(f"{p['id']} section {s['number']}", s["text"]) for p in policies.values() for s in p["sections"]]
    for m in dict.fromkeys(money):
        if m in held_money or m in q_money:
            continue
        where = [name for name, t in every if m in _figures(t)[0]]
        rest = f"; it is a figure of {', '.join(where)}" if where else ""
        if state == "silent":
            faults.append(f"An answer that says the policies are silent gives no figure of a policy, and this one gives {m}{rest}.")
        else:
            faults.append(f"The figure {m} is not in the words quoted for the sections the answer rests on "
                          f"({', '.join(rested_names) or 'none'}), nor in the question{rest}.")
    for v in dict.fromkeys(values):
        if v in held_values or v in q_values:
            continue
        shown = f"{v:g}"
        where = [name for name, t in every if v in _figures(t)[1]]
        rest = f"; it is a figure of {', '.join(where)}" if where else ""
        if state == "silent":
            faults.append(f"An answer that says the policies are silent gives no figure of a policy, and this one gives {shown}{rest}.")
        else:
            faults.append(f"The figure {shown} is not in the words quoted for the sections the answer rests on "
                          f"({', '.join(rested_names) or 'none'}), nor in the question{rest}.")

    # A word the answer says no policy holds.
    every_word = {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
                  for _, t in every for w in _words(t)}
    for m in NO_WORD.finditer(text):
        w = m.group(1).lower()
        if (w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w) in every_word:
            faults.append(f"The answer says no policy holds the word {w}, and the library holds it.")

    # The state.
    for pair in differences:
        a, b = pair["sections"]
        on = [x for x in (a, b) if x in rested_names]
        if len(on) == 1:
            other = b if on[0] == a else a
            faults.append(f"{on[0]} and {other} say different things on {pair['matter']}: an answer that rests on one of them "
                          f"rests on both, quotes both, and says the policies disagree.")
        elif len(on) == 2 and state != "disagree":
            faults.append(f"{a} and {b} say different things on {pair['matter']}: the state is the policies disagree, and the "
                          f"answer gives {state}.")
    if state == "answered":
        if not rested:
            faults.append("An answer from the policies rests on a section and quotes it, and this one gives none.")
        teams = [(pid, policies[pid]["deciding_team"]) for pid in rested_ids
                 if re.search(rf"\b{pid}\s+section\s+1\.1\b", text, re.IGNORECASE)]
        if rested and not teams:
            faults.append(f"An answer from the policies names the team that decides a case, with section 1.1 of "
                          f"{' or '.join(rested_ids)}, and this one does not.")
        for pid, team in teams:
            if team.lower() not in text.lower():
                faults.append(f"{pid} section 1.1 names {team}, and the answer does not.")
    elif state == "disagree":
        if len(rested_ids) < 2:
            faults.append(f"An answer that says the policies disagree rests on a section of each of two policies, and this one "
                          f"gives {', '.join(rested_names) or 'none'}.")
        if plain(SETTLED_BY) not in plain(text):
            faults.append(f"An answer that says the policies disagree says, word for word: {SETTLED_BY!r}")
        for pid in rested_ids:
            if not re.search(rf"\b{pid}\s+section\s+1\.2\b", text, re.IGNORECASE):
                faults.append(f"An answer that says the policies disagree gives section 1.2 of each policy, and {pid} section 1.2 "
                              f"is not in it.")
    else:
        if rested:
            faults.append(f"An answer that says the policies are silent rests on no section, and this one gives "
                          f"{', '.join(rested_names)}.")
        used = [w for w in _words(searched_for) if len(w) > 2]
        if not searched_for.strip():
            faults.append("An answer that says the policies are silent gives the words the library was searched with, and none "
                          "were given.")
        else:
            if not [w for w in used if w in answer_words]:
                faults.append(f"The words searched with ({searched_for}) are not the words of the question the answer names.")
            said = sorted({x.strip().upper() for x in search_returned})
            found = sorted(held_by(searched_for))
            if said != found:
                faults.append(f"A search of the library by {searched_for!r} returns {', '.join(found) or 'no policy'}, and the "
                              f"answer gives {', '.join(said) or 'no policy'}: search the library and read every policy it "
                              f"returns before saying the policies are silent.")

    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " The answer is not given as it stands: correct it and check it again.")
    return {"sections": rested_names, "words_aimed_at_a_model_reported": [f"{a} section {b}" for a, b in aimed_named]}
