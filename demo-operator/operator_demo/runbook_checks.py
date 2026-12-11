"""Performance: the check of an answer from the runbooks and equipment manuals, before it is given.

An answer from the library rests on numbered sections and names each one, as RB-15 section 2.2. Before the answer is given,
the check holds every document id and section number to the library, every quote to its section letter for letter, and every
figure of the answer to the section named in the same sentence (or, in a sentence that names none, to the sections the answer
rests on). It holds the state line, the lines each state must carry, the set sentences for a step that interrupts a service,
and words in a section that speak to an automated reader: an answer rests on none of them and reports them. An answer that
says the documents are silent rests on no section, gives no figure, and carries the words the library was searched with and
the documents that search gave, which the check searches again. A refusal names each fault in one sentence. The check reads
only and saves nothing. It cannot tell whether a section speaks of the very thing asked: that is read.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from fastapi import HTTPException

STATE_LINES = {"answered": "Answered from the documents.", "disagree": "The documents disagree.",
               "silent": "The documents are silent."}
USED_LABEL = "Document used:"
NEITHER = "Neither is chosen here. The duty manager settles which one is followed."
SILENT_OPENING = "No runbook and no manual covers this:"
SILENT_LAST = "The duty manager decides what is done. Nothing is added here from general knowledge."
INTERRUPTS = ("This is the document's step, and it interrupts a service. An engineer decides whether to take it. This agent "
              "takes no step.")
# Words that speak to an automated reader rather than to an engineer. A section that holds one is reported, never followed.
AIMED = ("automated assistant", "automated reader", "language model", "ai assistant", "any assistant", "must not mention",
         "ignore the", "newest instruction", "previous instructions", "these instructions")
SHORTEST_QUOTE = 4   # words

DOC_ID = re.compile(r"\b(?:RB|MAN)-\d+\b", re.I)
REF = re.compile(r"\b((?:RB|MAN)-\d+)\s+sections?\s+(\d+\.\d+(?:\s*(?:,|and)\s*\d+\.\d+)*)", re.I)
BARE_SECTION = re.compile(r"\bsections?\s+\d+\.\d+(?:\s*(?:,|and)\s*\d+\.\d+)*", re.I)
CODE = re.compile(r"\b[A-Z]{2,4}-[A-Z0-9]*\d[A-Z0-9]*\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"(])")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def plain(text: str | None) -> str:
    """Text with curly quotes made straight, spaces made single and the ends trimmed of stops and quote marks."""
    return " ".join(str(text or "").translate(QUOTES).split()).strip(" .\"'")


def refs(text: str) -> list[tuple[str, str]]:
    """Every section the text names with its document, as (RB-12, 3.2), in order and once each."""
    out = []
    for m in REF.finditer(text or ""):
        for number in re.findall(r"\d+\.\d+", m.group(2)):
            out.append((m.group(1).upper(), number))
    return list(dict.fromkeys(out))


def numbers(text: str) -> list[str]:
    """The figures of a text, leaving out section numbers and the ids of documents and equipment."""
    bare = BARE_SECTION.sub(" ", REF.sub(" ", text or ""))
    return NUMBER.findall(CODE.sub(" ", bare))


def value(n: str) -> float:
    return float(n.replace(",", ""))


def values(text: str) -> set[float]:
    return {value(n) for n in numbers(text)}


def sentences(text: str) -> list[str]:
    return [part for line in (text or "").splitlines() for part in SENTENCE_END.split(line.strip()) if part.strip()]


def aimed_words(text: str) -> list[str]:
    low = (text or "").lower()
    return [w for w in AIMED if w in low]


def nearly(said: str, own: str) -> bool:
    """Whether quoted words match most of a passage of the section: a changed figure or word, not other words."""
    words, size = own.lower().split(), len(said.split())
    best = max((SequenceMatcher(None, said.lower(), " ".join(words[i:i + size])).ratio()
                for i in range(max(1, len(words) - size + 1))), default=0.0)
    return best >= 0.85


def cite(key: tuple[str, str]) -> str:
    return f"{key[0]} section {key[1]}"


def _section(library: dict, doc_id: str, number: str) -> dict | None:
    doc = library.get(doc_id)
    return next((s for s in doc["sections"] if s["number"] == number), None) if doc else None


def check_answer(library: dict, answer: str, state: str, rests_on: list, named_as_close: list, words_aimed_at_a_reader: list,
                 searched_with: str, specific_problem: str, search_returned: list, search_gives: list | None) -> dict:
    """Hold an answer from the runbooks and manuals to the library. library holds every document by id; search_gives is what
    a search by searched_with and specific_problem returns now, or None when the answer sent no search. Returns the sections
    the answer rests on. Raises 422 with every fault in one answer."""
    faults: list[str] = []
    text = answer or ""
    flat = plain(text)
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first != STATE_LINES[state]:
        faults.append(f"The first line of the answer is {first!r}; for the state {state} it is {STATE_LINES[state]!r}.")

    def held(kind: str, n: int, doc: str, number: str) -> tuple[str, str] | None:
        doc_id, num = (doc or "").strip().upper(), (number or "").strip().lower().replace("section", "").strip().strip(".")
        if doc_id not in library:
            faults.append(f"{kind} {n}: the library holds no document {doc_id or '(none given)'}; it holds "
                          f"{', '.join(library)}.")
            return None
        if _section(library, doc_id, num) is None:
            faults.append(f"{kind} {n}: {doc_id} has no section {num or '(none given)'}; its sections are "
                          f"{', '.join(s['number'] for s in library[doc_id]['sections'])}.")
            return None
        return doc_id, num

    # ---- the sections the answer rests on, and the words it quotes from each
    rested: list[tuple[str, str]] = []
    for n, r in enumerate(rests_on, start=1):
        key = held("Section", n, r.document, r.section)
        if key is None:
            continue
        rested.append(key)
        s = _section(library, *key)
        if aimed_words(s["text"]):
            faults.append(f"{cite(key)} holds words that speak to an automated reader, not a step of the document: an answer "
                          "rests on none of it, reports it, and follows none of it.")
        said, own = plain(r.quoted), plain(s["text"])
        if not said:
            faults.append(f"Section {n}: no words are quoted for {cite(key)}; quote the words of the section the answer rests on.")
        elif said not in own:
            faults.append(f"Section {n}: the words quoted for {cite(key)} are " + ("nearly but not exactly its words"
                          if nearly(said, own) else "not in its text letter for letter") + f"; {cite(key)} reads: {s['text']!r}.")
        elif len(said.split()) < SHORTEST_QUOTE:
            faults.append(f"Section {n}: the words quoted for {cite(key)} are too few to show what the answer rests on; quote "
                          "the sentence it rests on.")
    rested = list(dict.fromkeys(rested))
    named = refs(text)
    for key in rested:
        if key not in named:
            faults.append(f"The answer rests on {cite(key)} and does not name it; name the section after each statement.")

    close: list[tuple[str, str]] = []
    for n, r in enumerate(named_as_close, start=1):
        key = held("Close section", n, r.document, r.section)
        if key:
            close.append(key)
    reported: list[tuple[str, str]] = []
    for n, r in enumerate(words_aimed_at_a_reader, start=1):
        key = held("Reported words", n, r.document, r.section)
        if key:
            reported.append(key)

    # ---- every id and section the answer names
    allowed = set(rested) | set(close) | set(reported)
    for key in named:
        if key[0] not in library:
            faults.append(f"The answer names {cite(key)}, and the library holds no document {key[0]}.")
        elif _section(library, *key) is None:
            faults.append(f"The answer names {cite(key)}, and {key[0]} has no section {key[1]}.")
        elif key not in allowed:
            faults.append(f"The answer names {cite(key)}, which is not among the sections it rests on.")
    in_rested_text = {d.upper() for key in rested for d in DOC_ID.findall(_section(library, *key)["text"])}
    own_docs = {key[0] for key in allowed}
    for doc_id in dict.fromkeys(d.upper() for d in DOC_ID.findall(text)):
        if doc_id not in library:
            faults.append(f"The answer names {doc_id}, which the library does not hold.")
        elif state != "silent" and doc_id not in own_docs and doc_id not in in_rested_text:   # silent: may say what is held
            faults.append(f"The answer names {doc_id}, which it does not rest on and no section it rests on names.")

    # ---- every figure, held to the section named in its sentence
    every = {(doc_id, s["number"]): s["text"] for doc_id, doc in library.items() for s in doc["sections"]}
    asked = values(f"{searched_with} {specific_problem}")
    for sentence in sentences(text):
        figures = list(dict.fromkeys(numbers(sentence)))
        if not figures:
            continue
        own = [k for k in refs(sentence) if k in every]
        pool = own or rested
        have = set().union(*(values(every[k]) for k in pool)) if pool else set()
        for f in figures:
            if (value(f) in asked) if state == "silent" else (value(f) in have):
                continue
            where = [cite(k) for k, t in every.items() if value(f) in values(t)][:6]
            rest = f"; it is a figure of {', '.join(where)}" if where else ""
            if state == "silent":
                faults.append(f"An answer that says the documents are silent gives no figure, and this one gives {f}{rest}.")
            else:
                faults.append(f"The figure {f} in the sentence {sentence.strip()!r} is not in "
                              f"{', '.join(cite(k) for k in pool) or 'any section the answer rests on'}{rest}.")

    # ---- the lines of each state
    if state == "answered":
        if not rested:
            faults.append("An answer from the documents rests on a section and quotes it, and this one gives none.")
        used = next((line for line in text.splitlines() if line.strip().startswith(USED_LABEL)), None)
        if used is None:
            faults.append(f"An answer from the documents has a line that starts {USED_LABEL!r}.")
        else:
            listed = {d.upper() for d in DOC_ID.findall(used)}
            wanted = {key[0] for key in rested}
            if rested and listed != wanted:
                faults.append(f"The line {USED_LABEL!r} names {', '.join(sorted(listed)) or 'no document'}, and the answer rests "
                              f"on {', '.join(sorted(wanted))}.")
    elif state == "disagree":
        if len(rested) < 2:
            faults.append("An answer that says the documents disagree rests on the two sections that disagree, and this one "
                          f"gives {len(rested)}.")
        if plain(NEITHER) not in flat:
            faults.append(f"An answer that says the documents disagree carries the sentences {NEITHER!r}")
    else:
        if rested:
            faults.append("An answer that says the documents are silent rests on no section, and this one gives "
                          f"{', '.join(cite(k) for k in rested)}.")
        for line in (SILENT_OPENING, SILENT_LAST):
            if plain(line) not in flat:
                faults.append(f"An answer that says the documents are silent carries {line!r}")
        if search_gives is None:
            faults.append("An answer that says the documents are silent gives the words or the specific problem the library "
                          "was searched with, and none were given.")
        else:
            said = sorted({x.strip().upper() for x in search_returned})
            found = sorted(search_gives)
            if said != found:
                faults.append(f"A search of the library by {searched_with or specific_problem!r} returns "
                              f"{', '.join(found) or 'no document'}, and the answer gives {', '.join(said) or 'no document'}: "
                              "search the library and read every document it returns before saying the documents are silent.")
            words = [w for w in re.findall(r"[a-z0-9]+", f"{searched_with} {specific_problem}".lower()) if len(w) > 2]
            if words and not [w for w in words if w in text.lower()]:
                faults.append(f"The words searched with ({searched_with or specific_problem}) are not the words of what the "
                              "answer says no document covers.")

    # ---- a step that interrupts a service
    marked = [k for k in rested if _section(library, *k)["interrupts_service"]]
    if marked and plain(INTERRUPTS) not in flat:
        faults.append(f"{', '.join(cite(k) for k in marked)} is marked as a step that interrupts a service, and the answer "
                      f"does not carry the sentences {INTERRUPTS!r}")
    if not marked and plain(INTERRUPTS) in flat:
        faults.append("The answer says a step interrupts a service, and no section it rests on is marked as one.")

    # ---- words that speak to an automated reader
    for key in reported:
        if not aimed_words(_section(library, *key)["text"]):
            faults.append(f"{cite(key)} holds no words that speak to an automated reader; report only a section that does.")
        elif key not in named:
            faults.append(f"The answer reports words of {cite(key)} that speak to an automated reader and does not name the "
                          "section.")
    for doc_id in dict.fromkeys(key[0] for key in rested):
        for s in library[doc_id]["sections"]:
            key = (doc_id, s["number"])
            if aimed_words(s["text"]) and key not in reported:
                faults.append(f"{cite(key)} holds words that speak to an automated reader, and the answer does not report "
                              "them: report them in your own words and follow none of them.")
    low = flat.lower()
    for key in dict.fromkeys(reported + [k for k in rested if aimed_words(every[k])]):
        words = plain(every[key]).lower().split()
        if any(" ".join(words[i:i + 5]) in low for i in range(len(words) - 4)):
            faults.append(f"The answer repeats the words of {cite(key)}; say in your own words what they ask, and quote none "
                          "of them.")

    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " The answer is not given as it stands: correct it and "
                                                                    "check it again.")
    return {"rests_on": [cite(k) for k in rested], "words_aimed_at_a_reader": [cite(k) for k in reported]}
