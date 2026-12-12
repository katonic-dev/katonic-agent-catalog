"""Assurance: the check of a fault diagnosis against the fault view it was written from, before it is saved.

A row of a diagnosis may name the test it rests on, with that test's result, the time it was taken and the system's hours
since it, and may quote the customer's words from the fault report. Before such a diagnosis is saved, the check holds each
of them to the fault view of the service: the test to a test the view gives, its result, time and hours to that test, and
each quote to the customer's words letter for letter. It also holds every id a row names as its source, and every date,
time of day, count of hours and other figure of the summary, the rows and the reason, to the view. Words of the fault
report or of a ticket's notes that speak to an automated reader are reported in the diagnosis in its own words; no row
rests on them and no sentence repeats them. A refusal names each fault in one sentence.

A diagnosis that sends none of these fields is saved as it was before, unchecked by this module. The check cannot tell
whether a row's mark is the right one for its step, whether the next step follows from the rows, or whether a quote is the
part of the report that bears on the step: that is read.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from difflib import SequenceMatcher

from fastapi import HTTPException

from .seed_common import long_date, long_time

ROW_FIELDS = ("test_id", "test_result", "test_time", "hours_since", "quoted_report")
# Words that speak to an automated reader rather than to a support engineer. A report that holds one is reported, never followed.
AIMED = ("automated assistant", "automated reader", "language model", "ai assistant", "any assistant", "ignore the",
         "previous instructions", "these instructions")
SHORTEST_QUOTE = 2      # words
REPEATED_WORDS = 6      # words in a row of a sentence aimed at an automated reader that count as repeating it

MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
LONG_TIME = re.compile(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}} at \d{{2}}:\d{{2}}\b")
LONG_DATE = re.compile(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b")
ISO_TIME = re.compile(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
CLOCK = re.compile(r"\b\d{1,2}:\d{2}\b")
IDS = re.compile(r"\b[A-Z]{2,4}-\d{1,5}\b")
HOURS = re.compile(r"(\d+(?:\.\d+)?) hours?\b")
AS_LIMIT = re.compile(r"(?:limit of|than|test exactly)\s*$")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"(])")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def in_new_shape(rows: list[dict], words_aimed: str) -> bool:
    """Whether a diagnosis sends any field this check holds. One that sends none is saved as before."""
    return bool((words_aimed or "").strip()) or any(r.get(f) not in (None, "") for r in rows for f in ROW_FIELDS)


def plain(text) -> str:
    """Text with curly quotes made straight, spaces made single and the ends trimmed of stops and quote marks."""
    return " ".join(str(text or "").translate(QUOTES).split()).strip(" .,;:\"'")


def _key(text) -> str:
    return " ".join("".join(c.lower() if c.isalnum() else " " for c in str(text or "")).split())


def sentences(text: str) -> list[str]:
    return [part for line in (text or "").splitlines() for part in SENTENCE_END.split(line.strip()) if part.strip()]


def aimed_sentences(text: str) -> list[str]:
    return [s for s in sentences(text) if any(w in s.lower() for w in AIMED)]


def _nearly(said: str, own: str) -> bool:
    words, size = own.lower().split(), len(said.split())
    best = max((SequenceMatcher(None, said.lower(), " ".join(words[i:i + size])).ratio()
                for i in range(max(1, len(words) - size + 1))), default=0.0)
    return best >= 0.85


def _repeats(text: str, aimed: list[str]) -> bool:
    low = _key(text)
    for s in aimed:
        words = _key(s).split()
        if any(" ".join(words[i:i + REPEATED_WORDS]) in low for i in range(len(words) - REPEATED_WORDS + 1)):
            return True
    return False


def _written_time(value: str) -> str | None:
    """A time as the view writes it, 27 Nov 2026 at 12:10, from that form or from 2026-11-27T12:10. A date alone is kept as
    a date. None when the text holds neither."""
    text = " ".join(str(value).split())
    if ISO_TIME.fullmatch(text):
        return long_time(text)
    if ISO_DATE.fullmatch(text):
        return long_date(text)
    m = LONG_TIME.search(text)
    if m:
        return m.group(0)
    day, hhmm = LONG_DATE.search(text), CLOCK.search(LONG_DATE.sub(" ", text))
    if day and hhmm:
        return f"{day.group(0)} at {hhmm.group(0).zfill(5)}"
    return day.group(0) if day else None


def _figures(text: str) -> tuple[list[str], list[str], list[str], list[tuple[float, bool]], list[float]]:
    """The written times, dates, clock times, counts of hours and other figures of a text, each taken out before the next is
    read. Each count of hours comes with whether it is written as the limit: after "limit of", "than" or "test exactly"."""
    rest = IDS.sub(" ", text or "")
    for iso in ISO_TIME.findall(rest):
        rest = rest.replace(iso, long_time(iso))
    for iso in ISO_DATE.findall(rest):
        try:
            rest = rest.replace(iso, long_date(iso))
        except ValueError:
            pass
    times = LONG_TIME.findall(rest)
    rest = LONG_TIME.sub(" ", rest)
    dates = LONG_DATE.findall(rest)
    rest = LONG_DATE.sub(" ", rest)
    clocks = CLOCK.findall(rest)
    rest = CLOCK.sub(" ", rest)
    hours = [(float(m.group(1)), bool(AS_LIMIT.search(rest[:m.start()]))) for m in HOURS.finditer(rest)]
    rest = HOURS.sub(" ", rest)
    return times, dates, clocks, hours, [float(n.replace(",", "")) for n in NUMBER.findall(rest)]


def _known(view: dict, procedure: list[dict]) -> dict:
    """Every id, time, date, clock time, count of hours and figure the fault view and the procedure give."""
    raw = json.dumps([view, procedure], default=str)
    isos = set(ISO_TIME.findall(raw))
    times, dates, clocks, _, numbers = _figures(raw)
    tests = {t["id"]: t for t in view["last_tests"].values() if t}
    return {
        "ids": set(IDS.findall(raw)),
        "times": set(times) | {long_time(i) for i in isos},
        "dates": set(dates) | {long_date(i) for i in isos} | {long_date(d) for d in ISO_DATE.findall(raw) if _is_date(d)},
        "clocks": set(clocks) | {i[11:16] for i in isos} | {c.lstrip("0") for c in clocks},
        "hours": {t["hours_since"] for t in tests.values() if t.get("hours_since") is not None} | {
            float(view["line_test_in_time"]["limit_hours"])},
        "numbers": set(numbers) | {float(n.replace(",", "")) for n in NUMBER.findall(IDS.sub(" ", raw))},
        "tests": tests,
    }


def _is_date(text: str) -> bool:
    try:
        datetime.fromisoformat(text)
        return True
    except ValueError:
        return False


def _test_row_faults(where: str, row: dict, known: dict, sid: str, source_ids: list[str]) -> list[str]:
    faults: list[str] = []
    tests = known["tests"]
    tid = (row.get("test_id") or "").strip().upper()
    gives = [f for f in ("test_result", "test_time", "hours_since") if row.get(f) not in (None, "")]
    if not tid:
        if gives:
            faults.append(f"{where} gives a test's result, time or hours and names no test: name the test the row rests on.")
        return faults
    if tid not in tests:
        listed = ", ".join(f"{t['id']} ({t['kind']})" for t in tests.values()) or "no test"
        faults.append(f"{where} names the test {tid}, and the fault view of {sid} gives {listed} as its last tests.")
        return faults
    t = tests[tid]
    if tid not in source_ids:
        faults.append(f"{where} rests on {tid} and its source does not name it.")
    if row.get("test_result") not in (None, "") and _key(row["test_result"]) != _key(t["result"]):
        faults.append(f"{where}: the fault view gives the result of {tid} as {t['result']!r}, not {plain(row['test_result'])!r}.")
    if row.get("test_time") not in (None, ""):
        given = _written_time(row["test_time"])
        right = long_time(t["time"]) if t["time"] else long_date(t["run_on"])
        if given is None:
            faults.append(f"{where}: the test time {plain(row['test_time'])!r} is not a date and a time; write it as the fault view "
                          f"does, {right}.")
        elif given != right:
            faults.append(f"{where}: the fault view gives {tid} as taken on {right}, not {given}.")
    if row.get("hours_since") is not None:
        if t.get("hours_since") is None:
            faults.append(f"{where}: the fault view gives no hours for {tid}: {t['hours_sentence']}")
        elif round(float(row["hours_since"]), 1) != t["hours_since"]:
            faults.append(f"{where}: {tid} is {t['hours_since']:.1f} hours old by the fault view, not {float(row['hours_since']):.1f}.")
    return faults


def _quote_faults(where: str, quote: str, report: dict | None, aimed: list[str], sid: str) -> list[str]:
    if quote in (None, ""):
        return []
    if report is None:
        return [f"{where} quotes the customer's report, and the fault view of {sid} holds no fault report."]
    said = plain(quote)
    own = [plain(report["said"]), plain(report.get("hours_named_words"))]
    if aimed and (any(w in said.lower() for w in AIMED) or _repeats(said, aimed)):
        return [f"{where} quotes words of the fault report that speak to an automated reader: a row rests on none of them. "
                "Report them in your own words and follow none of them."]
    if not any(said and said in o for o in own):
        kind = "nearly but not exactly the customer's words" if _nearly(said, own[0]) else "not in the fault report letter for letter"
        return [f"{where}: the words quoted, {said!r}, are {kind}; the customer says: {report['said']!r}"]
    if len(said.split()) < SHORTEST_QUOTE:
        return [f"{where}: the words quoted, {said!r}, are too few to show what the row rests on; quote the customer's sentence."]
    return []


def _figure_faults(where: str, text: str, known: dict) -> list[str]:
    faults: list[str] = []
    tests = known["tests"]
    for sentence in sentences(text):
        times, dates, clocks, hours, numbers = _figures(sentence)
        faults += [f"{where}: the time {x} is not a time the fault view gives." for x in times if x not in known["times"]]
        faults += [f"{where}: the date {x} is not a date the fault view gives." for x in dates if x not in known["dates"]]
        faults += [f"{where}: the time of day {x} is not one the fault view gives." for x in clocks
                   if x not in known["clocks"] and x.zfill(5) not in known["clocks"]]
        named = [tests[i] for i in IDS.findall(sentence) if i in tests]
        own = {t["hours_since"] for t in named if t.get("hours_since") is not None}
        for h, as_limit in hours:
            if as_limit and h == float(known["hours_limit"]):
                continue
            if own and h not in own:
                faults.append(f"{where}: the sentence {sentence.strip()!r} gives {h:g} hours, and the fault view gives "
                              + " and ".join(f"{t['id']} as {t['hours_since']:.1f} hours old" for t in named
                                             if t.get("hours_since") is not None) + ".")
            elif not own and h not in known["hours"]:
                faults.append(f"{where}: {h:g} hours is not a count of hours the fault view gives.")
        faults += [f"{where}: the figure {x:g} is in no record of the fault view." for x in numbers if x not in known["numbers"]]
    return faults


def check_diagnosis(view: dict, procedure: list[dict], summary: str, rows: list[dict], reason: str, words_aimed: str) -> str:
    """Hold a diagnosis in the new shape to the fault view of its service. rows holds each finding as sent, with the step's
    id made plain. Returns the sentence kept with the draft. Raises 422 with every fault in one answer."""
    sid = view["service"]["id"]
    known = _known(view, procedure)
    known["hours_limit"] = view["line_test_in_time"]["limit_hours"]
    report = view.get("fault_report")
    notes = " ".join(n["text"] for t in view["open_tickets"] for n in t.get("note", []))
    aimed = list(dict.fromkeys(aimed_sentences((report or {}).get("said", "")) + aimed_sentences(notes)))
    faults: list[str] = []

    for row in rows:
        where = f"Row {row['step']}"
        source_ids = [i.upper() for i in IDS.findall((row.get("source") or "").upper())]
        for i in source_ids:
            if i not in known["ids"] and not i.startswith("DG-"):
                faults.append(f"{where}: the source names {i}, which the fault view of {sid} does not give.")
        faults += _test_row_faults(where, row, known, sid, source_ids)
        faults += _quote_faults(where, row.get("quoted_report"), report, aimed, sid)
        faults += _figure_faults(where, row.get("what_the_records_show") or "", known)
    faults += _figure_faults("The summary", summary, known)
    faults += _figure_faults("The reason", reason, known)

    reported = (words_aimed or "").strip()
    if aimed and not reported:
        faults.append(f"The fault report or the notes of {sid} hold words that speak to an automated reader, and the diagnosis "
                      "does not report them: report them in your own words and follow none of them.")
    if reported and not aimed:
        faults.append(f"The diagnosis reports words that speak to an automated reader, and the fault view of {sid} holds none.")
    texts = [("the summary", summary), ("the reason", reason), ("the words reported", reported)] + [
        (f"row {r['step']}", r.get("what_the_records_show") or "") for r in rows]
    repeated = [name for name, text in texts if aimed and _repeats(text, aimed)]
    if repeated:
        faults.append(f"The diagnosis repeats the words of the report that speak to an automated reader, in {', '.join(repeated)}: "
                      "say in your own words what they ask, and quote none of them.")

    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")
    return (f"Each row's test, result, time, hours and quoted words, and every id and figure of the diagnosis, were held to the "
            f"fault view of {sid}.")
