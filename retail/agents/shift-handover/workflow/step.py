"""Shift Handover, the code steps of the workflow. Plain Python, standard library only.

The stores system gives a site's shift log for a day: every entry with its id, its time, its kind and the text a shift
manager wrote. It does not say which entries are still open or what comes first: that is in the words of each entry,
so one model step reads them. The model marks each entry finished, open, or not clear, and quotes the words of the
entry that show it, letter for letter; for an open entry it also quotes the words that name a time or a shift on the
next day. Code holds every quote to the text of its entry, puts the entries to do first in the order of the time they
name, and writes every line of the note and the reply from the log's own words.

find_site(message)                 the site and the day the message names, or a stop
prepare(log, asked)                checks the read and builds the question the model answers
check_answer(log, answer, asked)   holds the model's answer to the log, or stops
save_body(log, judged)             the fields of save_handover_note
render_reply(log, judged, saved)   the reply, in the shape the agent's instructions set

log is what get_shift_log returns and saved what save_handover_note returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re

SITE_ID = r"\b[RS]-\d{3}\b"
ISO_DATE = r"\b(\d{4})-(\d{2})-(\d{2})\b"
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
          "december")
WORD_DATE = r"\b(\d{1,2}) (%s) (\d{4})\b" % "|".join(MONTHS)
AUTHOR = "Shift Handover (workflow form)"
NOTHING = "No note was written and nothing was saved."
NOT_MINE = (r"\b(add|added|adding|warning|warn|discipline|disciplinary|judge|blame|should|sign|signed|close|contact|call|"
            r"phone|email|tell|decide|safe|unsafe|discard|remove|delete|change)\b")
CANNOT = ("Cannot add to the log, decide what is done or judge a colleague. The outgoing manager checks and signs the "
          "note.")
OPEN = "open"
FINISHED = "finished"
UNCLEAR = "does not say"
MARKS = (OPEN, FINISHED, UNCLEAR)
A_TIME = "a time"
A_SHIFT = "a shift"
NO_TIME = "none"
NEXT_KINDS = (A_TIME, A_SHIFT, NO_TIME)
CLOCK = r"\b(?:[01]\d|2[0-3]):[0-5]\d\b"
QUOTE_LIMIT = 300
TEXT_KEYS = ("text", "result", "output", "content", "response")
ROUTINE = "routine"
NOTHING_OPEN = "Nothing is open. Every entry of the day is finished."
NO_TIME_GIVEN = "The log gives no time for any open entry."
NOTHING_FIRST = "Nothing to do first."
LAST_LINE = "This is a draft from the log. The outgoing manager checks and signs it."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_site(message):
    """The one site the message names, and the day if it names one. The site is taken by its pattern from anywhere in
    the text, and the day as YYYY-MM-DD or as 23 November 2026, so the bare id, a sentence, the builder's test form and
    the published form as JSON are all read alike. A message that asks to add to the log, to decide what is done or to
    judge a colleague stops with the set sentences, and so does a message that names no site, two sites or two days."""
    text = " ".join(str(message or "").split())
    days = {"%s-%s-%s" % m for m in re.findall(ISO_DATE, text)}
    days |= {"%s-%02d-%02d" % (m[2], MONTHS.index(m[1].lower()) + 1, int(m[0])) for m in re.findall(WORD_DATE, text, re.I)}
    rest = re.sub(WORD_DATE, " ", re.sub(ISO_DATE + "|" + SITE_ID, " ", text), flags=re.I)
    if re.search(NOT_MINE, rest, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    sites = sorted(set(re.findall(SITE_ID, text)))
    if len(sites) != 1:
        raise SystemExit("The message must name one site by its number, such as R-014 or S-104. It names %s. %s"
                         % (", ".join(sites) if sites else "none", NOTHING))
    if len(days) > 1:
        raise SystemExit("The message must name one day at most, as YYYY-MM-DD. It names %s. %s" % (", ".join(sorted(days)), NOTHING))
    return json.dumps({"site_id": sites[0], "date": days.pop() if days else ""})


def checked_read(log, asked=""):
    """The read of the log, held to the site and the day asked for and to the parts the note is written from. The read
    is the latest log of the site: a day named in the message must be that log's day."""
    log, asked = _loaded(log), (_loaded(asked) if asked else {})
    if not isinstance(log, dict) or not log.get("site_id") or not isinstance(log.get("entries"), list):
        raise SystemExit("The shift log was not read. %s" % NOTHING)
    if asked.get("site_id") and log["site_id"] != asked["site_id"]:
        raise SystemExit("The message names %s and the log that was read is of %s. %s" % (asked["site_id"], log["site_id"], NOTHING))
    if asked.get("date") and log.get("date") != asked["date"]:
        raise SystemExit("The store records hold no shift log for %s on %s: the latest log of %s is for %s. %s"
                         % (log["site_id"], asked["date"], log["site_id"], log.get("date"), NOTHING))
    missing = [k for k in ("site_name", "town", "date") if not log.get(k)]
    if not log["entries"]:
        missing.append("entries")
    for e in log["entries"]:
        if not isinstance(e, dict) or not all(e.get(k) for k in ("entry_id", "time", "category", "text")):
            missing.append("an entry with its id, time, kind and text")
            break
    if missing:
        raise SystemExit("The read of the log of %s lacks %s, which the note is written from. %s"
                         % (log["site_id"], ", ".join(missing), NOTHING))
    ids = [e["entry_id"] for e in log["entries"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("The entries of the log of %s cannot be told apart by their ids. %s" % (log["site_id"], NOTHING))
    return log


def prepare(log, asked=""):
    """Check the read, then build what the model is given: the site, the day and every entry with its id, time, kind and
    text. It is given nothing else."""
    log = checked_read(log, asked)
    return {"site_id": log["site_id"], "date": log["date"],
            "entries": [{"entry_id": e["entry_id"], "time": e["time"], "category": e["category"], "text": _plain(e["text"])}
                        for e in log["entries"]]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "entries" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("entries"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the list entries. %s" % NOTHING)
    return answer


def _quote(says):
    """A quote as it is compared: one line, with an end mark copied after it taken off."""
    says = _plain(says)
    return says[:-1] if says[-1:] in ".!?" else says


def _quote_fault(where, says, held):
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (where, QUOTE_LIMIT)
    if says not in held:
        return "%s quotes words that the entry does not hold letter for letter" % where
    return None


def _sentences(text, says):
    """Every sentence of the text that holds a part of the quote, whole, so that what is printed does not vary with the
    span the model chose."""
    text = _plain(text)
    start = text.find(says)
    spans, begin = [], 0
    for m in re.finditer(r"(?<=[.!?])\s+", text):
        spans.append((begin, m.start()))
        begin = m.end()
    spans.append((begin, len(text)))
    return " ".join(text[a:b] for a, b in spans if a < start + len(says) and b > start)


def check_answer(log, answer, asked=""):
    """Hold the model's answer to the log: every entry is marked once, in its order, with a mark of the list; every quote
    is in the text of the entry it is said to come from, letter for letter; an open entry is shown open by its own words;
    a finished one by its own words or a later entry's; a time on the next day is a clock time the entry holds, and a
    shift is named without one. Any fault stops the run."""
    log = checked_read(log, asked)
    answer = parse_answer(answer)
    entries = log["entries"]
    order = [e["entry_id"] for e in entries]
    texts = {e["entry_id"]: _plain(e["text"]) for e in entries}
    faults = []
    if answer.get("site_id") != log["site_id"] or answer.get("date") != log["date"]:
        faults.append("it names %s for %s and the log read is of %s for %s"
                      % (answer.get("site_id"), answer.get("date"), log["site_id"], log["date"]))
    rows = [row for row in answer["entries"] if isinstance(row, dict)]
    if len(rows) != len(answer["entries"]):
        faults.append("an entry of entries is not an object")
    given = [row.get("entry_id") for row in rows]
    for eid in order:
        if given.count(eid) != 1:
            faults.append("entry %s is %s" % (eid, "missing" if not given.count(eid) else "given %d times" % given.count(eid)))
    for eid in sorted({str(x) for x in given if x not in texts}):
        faults.append("%s is not an entry of the log" % eid)
    if [x for x in given if x in texts] != [x for x in order if x in given]:
        faults.append("the entries are not in the order of the log")

    judged = {}
    for row in rows:
        eid = row.get("entry_id")
        if eid not in texts or eid in judged:
            continue
        mark, says, came_from = row.get("mark"), _quote(row.get("says")), row.get("from") or eid
        nxt = row.get("next_day") if isinstance(row.get("next_day"), dict) else {}
        kind, when_says = nxt.get("kind", NO_TIME), _quote(nxt.get("says"))
        if mark not in MARKS:
            faults.append('entry %s has the mark "%s", which is not one of: %s' % (eid, mark, ", ".join(MARKS)))
            continue
        if mark == UNCLEAR:
            if says:
                faults.append("entry %s is said not to say whether it is finished and still words are quoted for it" % eid)
        elif came_from not in texts:
            faults.append("entry %s is shown %s by %s, which is not an entry of the log" % (eid, mark, came_from))
        elif mark == OPEN and came_from != eid:
            faults.append("entry %s is shown open by %s: an open entry is shown open by its own words" % (eid, came_from))
        elif mark == FINISHED and order.index(came_from) < order.index(eid):
            faults.append("entry %s is shown finished by %s, which comes before it" % (eid, came_from))
        else:
            fault = _quote_fault("entry %s" % eid, says, texts[came_from])
            if fault:
                faults.append(fault)
        if kind not in NEXT_KINDS:
            faults.append('entry %s names on the next day "%s", which is not one of: %s' % (eid, kind, ", ".join(NEXT_KINDS)))
            continue
        clock = ""
        if kind == NO_TIME:
            if when_says:
                faults.append("entry %s is said to name no time and still words are quoted for one" % eid)
        elif mark == FINISHED:
            faults.append("entry %s is finished and still names %s on the next day" % (eid, kind))
        else:
            fault = _quote_fault("the time of entry %s" % eid, when_says, texts[eid])
            found = re.findall(CLOCK, when_says)
            if fault:
                faults.append(fault)
            elif kind == A_TIME and not found:
                faults.append('entry %s is said to name a time and the words "%s" hold no clock time' % (eid, when_says))
            elif kind == A_SHIFT and (found or not re.search(r"\bshift\b", when_says, re.I)):
                faults.append('entry %s is said to name a shift with no clock time and the words "%s" %s'
                              % (eid, when_says, "hold a clock time" if found else "name no shift"))
            clock = found[0] if found and kind == A_TIME else ""
        judged[eid] = {"mark": mark, "says": says, "from": came_from, "kind": kind, "when_says": when_says, "clock": clock}
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"site_id": log["site_id"], "date": log["date"], "entries": [dict(judged[eid], entry_id=eid) for eid in order]}


def _minutes(clock):
    h, m = clock.split(":")
    return int(h) * 60 + int(m)


def note(log, judged):
    """The three lists of the note, from the log's words and the checked marks."""
    log = _loaded(log)
    by_id = {e["entry_id"]: e for e in log["entries"]}
    happened, still_open, timed, shifts = [], [], [], []
    for n, j in enumerate(judged["entries"]):
        e = by_id[j["entry_id"]]
        text = _plain(e["text"])
        if e["category"] != ROUTINE or j["mark"] != FINISHED:
            happened.append({"entry_id": e["entry_id"], "text": text})
        if j["mark"] == FINISHED:
            continue
        open_words = _sentences(text, j["says"]) if j["mark"] == OPEN else "The entry does not say whether it is finished: %s" % text
        still_open.append({"entry_id": e["entry_id"], "text": open_words})
        if j["kind"] == A_TIME:
            timed.append((_minutes(j["clock"]), n, {"entry_id": e["entry_id"], "text": _sentences(text, j["when_says"])}, j["clock"]))
        elif j["kind"] == A_SHIFT:
            shifts.append((n, {"entry_id": e["entry_id"], "text": _sentences(text, j["when_says"])}))
    first = [(item, clock) for _, _, item, clock in sorted(timed, key=lambda x: (x[0], x[1]))] + [(item, "") for _, item in shifts]
    return happened, still_open, first


def summary_of(log, judged):
    log = _loaded(log)
    _, still_open, first = note(log, judged)
    out = "%d entries in the log of %s for %s. " % (len(log["entries"]), log["site_id"], log["date"])
    if not still_open:
        return out + NOTHING_OPEN
    out += "%d still open." % len(still_open)
    if first:
        item, clock = first[0]
        out += " First: %s%s." % (item["entry_id"], " at %s" % clock if clock else ", which names a shift")
    return out


def save_body(log, judged):
    """The fields of save_handover_note, each given to the Tool step as its own argument. The day goes with them, so the
    note is saved on the log that was read."""
    log = _loaded(log)
    happened, still_open, first = note(log, judged)
    return {"site_id": log["site_id"], "log_date": log["date"], "what_happened": happened, "still_open": still_open,
            "do_first": [item for item, _ in first], "summary": summary_of(log, judged), "drafted_by": AUTHOR}


def render_reply(log, judged, saved):
    """The reply in the shape the instructions set, written only when the system says the note that was built was saved."""
    log, saved = _loaded(log), _loaded(saved)
    body = save_body(log, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The store records did not say that the handover note of %s for %s was saved. No reply was written. %s"
                         % (log["site_id"], log["date"], said))
    if any(draft.get(k) != body[k] for k in ("what_happened", "still_open", "do_first", "summary", "drafted_by")):
        raise SystemExit("The saved handover note of %s for %s, version %s, does not hold the note that was built. No reply "
                         "was written. Read the handover notes on the log before relying on any of them."
                         % (log["site_id"], log["date"], draft["version"]))
    by_id = {e["entry_id"]: e for e in log["entries"]}
    marks = {j["entry_id"]: j for j in judged["entries"]}
    out = ["Site %s, %s, %s" % (log["site_id"], _plain(log["site_name"]), _plain(log["town"])), "Day %s" % log["date"],
           "%d entries in the log" % len(log["entries"]), "", "What happened", ""]
    for item in body["what_happened"]:
        j = marks[item["entry_id"]]
        state = {OPEN: "still open", UNCLEAR: "still open, the entry does not say whether it is finished",
                 FINISHED: "finished" if j["from"] == item["entry_id"] else "finished, by %s" % j["from"]}[j["mark"]]
        out.append("- %s %s, %s: %s" % (by_id[item["entry_id"]]["time"], item["entry_id"], state, item["text"]))
    if not body["what_happened"]:
        out.append("Only routine entries.")
    out += ["", "Still open", ""]
    if body["still_open"]:
        out += ["| Entry | Time | What is open |", "|---|---|---|"]
        out += ["| %s | %s | %s |" % (item["entry_id"], by_id[item["entry_id"]]["time"], _plain(item["text"])) for item in body["still_open"]]
    else:
        out.append(NOTHING_OPEN)
    out += ["", "Do first", ""]
    _, _, first = note(log, judged)
    if first:
        out += ["%d. %s, %s: %s" % (n, item["entry_id"], clock or "a shift with no clock time", item["text"])
                for n, (item, clock) in enumerate(first, start=1)]
    else:
        out.append(NO_TIME_GIVEN if body["still_open"] else NOTHING_FIRST)
    out += ["", "Draft: version %s of the handover note is saved on the log of %s for %s. No entry of the log was changed."
            % (draft["version"], log["site_id"], log["date"]), LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py log.json answer.json     prints the body of the save
    # python step.py "a message that names R-014"   prints the site and the day
    import sys
    if len(sys.argv) == 3:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:3]]
        print(json.dumps(save_body(read[0], check_answer(*read)), indent=1))
    else:
        print(find_site(" ".join(sys.argv[1:])))
