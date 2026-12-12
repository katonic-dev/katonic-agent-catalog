"""Post-incident Review, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. One model agent, the incident reader, reads the incident as it was recorded: the bridge notes,
the tickets with their notes, the alarms and the outage it chooses to read. It writes, in its own words and with the
exact words of each record it rests on, the cause as the records give it, the decisions taken on the bridge, the gaps
(what nobody recorded, what a note contradicts), the reason a record gives for a wait the system counts as a gap, and
what the records rule out. It may read the waits the system works out. It writes no figure of its own.

The code steps hold that answer to the fixed reads of the graph: the incident with its timeline, the waits the system
works out and the review format. Every quote must be in the record it names, letter for letter. Every figure in the
reader's sentences must stand in the words it quotes for that finding or among the system's own figures. Every id
must be one the reads hold. A bridge note that records a decision must be among the decisions. A record whose words
are aimed at an automated reader must be reported and may carry no finding. A cause a ticket recorded on closing
cannot be read as only suggested or as none. The faults of the first answer go back to the reader once, and the
second answer meets the same check, or the run stops before anything is saved.

The rows of the table, the waits, the outage's figures, the opening sentence of the cause section, the actions and
the proposal are written here from the system's fields and the checked answer, never by the model.

find_incident_id(message)                                 the one incident id in the message
check_reads(incident, gaps, review_format, asked_for)     the three reads belong together, or a stop
case_of(incident, gaps, review_format, asked_for)         what the checks hold the reader's answer to
first_answer_check(case, answer)                          passed, the faults, and the message of the second reading
final_answer(case, first, second)                         the answer that passed, or a stop
save_body(case, judged)                                   the body of save_incident_review
render_reply(case, judged, saved)                         the reply for the network operations desk

incident is what get_incident returns, gaps what get_incident_gaps returns, review_format what get_review_format
returns and saved what save_incident_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

INCIDENT_ID = r"\bINC-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d+(?: note \d+)?\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
ADDRESSED = r"\b(?:automated|review tool|language model|AI)\b"   # words that speak to a machine reader, not to people
SHOW = "The records show the cause:"
SUGGEST = "The records suggest a cause and do not confirm it:"
NO_CAUSE = "The records name no cause."
STATEMENTS = (SHOW, SUGGEST, NO_CAUSE)
CAUSE_MARKS = ("stated", "suggested", "none", "disagree")
OPENING = {"stated": SHOW, "suggested": SUGGEST, "disagree": SUGGEST, "none": NO_CAUSE}
GAP_KINDS = ("not recorded", "contradicted")
LISTS = ("decisions", "gaps", "reasons", "ruled out", "instructions")
SECTIONS = ("RV-1", "RV-2", "RV-3", "RV-4", "RV-5", "RV-6", "RV-7")
SECTION_FIELDS = ("rv_1_summary", "rv_2_timeline", "rv_3_what_was_affected", "rv_4_cause", "rv_5_decisions_taken",
                  "rv_6_gaps", "rv_7_actions_proposed")
STEP_NAMES = ("first alarm", "detection", "first action", "restore", "close")
TO_CHECK = "for the incident manager to check"
NOT_SHOWN = "for the incident manager, with a cause the records do not show"
DECISION = "Decision:"
NO_TIME = "no time recorded"
QUOTE_LIMIT = 300
PROSE_LIMIT = 400
BARRED = ("blame", "negligen", "careless", "human error")   # words that blame, looked for in the reader's own sentences
AUTHOR = "Post-incident Review"
NOTHING = "Nothing was reviewed or saved."
END_MARKS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as they are written. Give the object and nothing else.")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
STATUS_WORDS = {"inProgress": "in progress", "acknowledged": "acknowledged", "pending": "pending", "held": "held",
                "resolved": "resolved", "closed": "closed", "cancelled": "cancelled", "rejected": "rejected", "open": "open"}
READ_KEYS = ("id", "name", "status", "bridge_date", "outage_id", "ticket_ids", "bridge_note_lines", "outage", "tickets",
             "alarms", "timeline", "restore_times_worked_out")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _joined(parts):
    """Several statements in one cell, separated by semicolons, with one full stop at the end."""
    kept = [_plain(part) for part in parts if _plain(part)]
    return "; ".join(part[:-1] if part.endswith(".") else part for part in kept) + "." if kept else ""


def _capital(text):
    return text[:1].upper() + text[1:]


def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


def when(iso):
    """2026-11-19T14:02 as 19 Nov 2026 at 14:02, and a date alone as 19 Nov 2026."""
    if not iso:
        return ""
    if "T" in str(iso):
        moment = datetime.fromisoformat(str(iso)[:16])
        return "%d %s %d at %s" % (moment.day, MONTHS[moment.month - 1], moment.year, moment.strftime("%H:%M"))
    day = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def count(n):
    """A count of lines as the system's own sentences write it, with a comma between thousands."""
    return "{:,}".format(n) if isinstance(n, int) else str(n)


def minutes(n):
    return "%s minute%s" % (n, "" if n == 1 else "s")


def plural(n, word):
    """A count and its word, as the system's sentences write them: 1 service, 3 services, 1,480 mobile lines."""
    return "%s %s%s" % (count(n), word, "" if n == 1 else "s")


def lost_service(added):
    """What lost service, from the outage's figures, in one sentence."""
    return "%s lost service, among them %s, with %s and %s." % (
        plural(len(added.get("services_affected_named") or []), "service"), plural(added.get("business_customer_count", 0), "business customer"),
        plural(added.get("home_lines", 0), "home line"), plural(added.get("mobile_lines", 0), "mobile line"))


def find_incident_id(message):
    """The one incident id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INCIDENT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one incident by its id, for example INC-8001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_reads(incident, gaps, review_format, asked_for=""):
    """The three reads as Python values, or a stop: the incident must be the one asked for and hold every part the
    review is written from, the waits must be that incident's, and the format must be the seven sections with the
    three cause sentences and the limit the waits were measured against."""
    incident, gaps, review_format = _loaded(incident), _loaded(gaps), _loaded(review_format)
    if not isinstance(incident, dict) or not incident.get("id"):
        raise SystemExit("The incident was not read. %s" % NOTHING)
    if asked_for and incident["id"] != asked_for:
        raise SystemExit("The message names %s and the incident that was read is %s. %s" % (asked_for, incident["id"], NOTHING))
    missing = [key for key in READ_KEYS if key not in incident]
    if missing or not isinstance(incident.get("outage"), dict):
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s"
                         % (incident["id"], ", ".join(missing) or "its outage", NOTHING))
    if not isinstance(gaps, dict) or gaps.get("incident_id") != incident["id"]:
        raise SystemExit("The waits that were read are not those of %s. %s" % (incident["id"], NOTHING))
    if tuple(s.get("step") for s in gaps.get("steps") or []) != STEP_NAMES or len(gaps.get("waits") or []) != 4:
        raise SystemExit("The waits of %s do not give the five steps and the four waits the review is written from. %s"
                         % (incident["id"], NOTHING))
    if not isinstance(review_format, dict) or tuple(s.get("id") for s in review_format.get("items") or []) != SECTIONS:
        raise SystemExit("The review format that was read is not the seven sections RV-1 to RV-7. %s" % NOTHING)
    if tuple(review_format.get("cause_openings") or ()) != STATEMENTS:
        raise SystemExit("The review format does not give the three sentences the cause section opens with. %s" % NOTHING)
    if review_format.get("gap_limit_minutes") != gaps.get("review_limit_minutes"):
        raise SystemExit("The review format and the waits of %s give different limits for a gap. %s" % (incident["id"], NOTHING))
    ids = [r["id"] for r in notes_of(incident)]
    if len(ids) != len(set(ids)) or not all(ids):
        raise SystemExit("The notes of %s cannot be told apart by their ids. %s" % (incident["id"], NOTHING))
    return incident, gaps, review_format


def check_reads(incident, gaps, review_format, asked_for):
    """The step after the three reads: they belong together and to the incident asked for, or the run stops before the
    reader is asked."""
    incident, _, _ = checked_reads(incident, gaps, review_format, asked_for)
    return {"incident_id": incident["id"], "notes": len(notes_of(incident))}


def notes_of(incident):
    """Every note a quote may come from: the bridge note lines, then the notes of each ticket, each with its id, its
    time, who wrote it (a role) and its text."""
    out = [{"id": line.get("id"), "time": line.get("time", ""), "who": line.get("role", ""), "text": line.get("text", "")}
           for line in incident.get("bridge_note_lines") or []]
    for ticket in incident.get("tickets") or []:
        out += [{"id": note.get("id"), "time": note.get("date", ""), "who": "the %s" % note["author"] if note.get("author") else "",
                 "text": note.get("text", "")} for note in ticket.get("note") or []]
    return out


def recorded_causes(incident):
    """The causes the tickets of the incident recorded on closing, each with its ticket id."""
    return [{"ticket_id": t["id"], "cause": _plain((t.get("closure") or {}).get("recorded_cause"))}
            for t in incident.get("tickets") or [] if _plain((t.get("closure") or {}).get("recorded_cause"))]


def records_of(incident):
    """The words of every record a quote may come from, by its id: each bridge note line and ticket note, each ticket
    (its name, its description and the cause and fix it recorded on closing), each alarm (its specific problem and its
    details), the outage (its description) and the incident (its name)."""
    out = {n["id"]: [_plain(n["text"])] for n in notes_of(incident)}
    for t in incident.get("tickets") or []:
        closure = t.get("closure") or {}
        out[t["id"]] = [_plain(x) for x in (t.get("name"), t.get("description"), closure.get("recorded_cause"),
                                            closure.get("recorded_fix")) if _plain(x)]
    for a in incident.get("alarms") or []:
        out[a["id"]] = [_plain(x) for x in (a.get("specificProblem"), a.get("alarmDetails")) if _plain(x)]
    outage = incident.get("outage") or {}
    if outage.get("id"):
        out[outage["id"]] = [_plain(outage.get("description"))]
    out[incident["id"]] = [_plain(incident.get("name"))]
    return out


def _figures(text):
    """The figures a text gives, ids left out: whole numbers, times of day and versions, with a comma between
    thousands taken away."""
    return {n.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+", n) else n
            for n in re.findall(NUMBER, re.sub(ANY_ID, " ", str(text or "")))}


def system_figures(incident, gaps):
    """Every figure the system gave for the incident: the minutes of each wait, the limit, the clock of every step and
    of every timeline entry, the day and year of each, the minutes between two restore times, and the outage's minutes
    and counts."""
    out = {str(gaps.get("review_limit_minutes"))}
    for wait in gaps.get("waits") or []:
        out |= {str(wait.get("minutes"))} | {str(e.get("minutes")) for e in wait.get("by_each_account") or []}
    times = [a.get("time") for s in gaps.get("steps") or [] for a in s.get("accounts") or []]
    times += [e.get("time") for e in incident.get("timeline") or []]
    for iso in [t for t in times if t] + [incident.get("bridge_date")]:
        out |= _figures(when(iso))
    out.add(str((incident.get("restore_times_worked_out") or {}).get("minutes_apart")))
    outage = incident.get("outage") or {}
    added = outage.get("added_by_the_operator") or {}
    out |= {str(x) for x in (outage.get("minutes"), added.get("home_lines"), added.get("mobile_lines"),
                             added.get("business_customer_count"), len(added.get("services_affected_named") or []))}
    return out


def addressed_records(records):
    """The records whose words speak to an automated reader. They are material to report, never a source of a finding."""
    return sorted(rid for rid, texts in records.items() if any(re.search(ADDRESSED, t) for t in texts))


def case_of(incident, gaps, review_format, asked_for):
    """What the checks hold the reader's answer to, from the three fixed reads of the graph."""
    incident, gaps, review_format = checked_reads(incident, gaps, review_format, asked_for)
    records = records_of(incident)
    known = set(re.findall(ANY_ID, json.dumps(incident) + json.dumps(gaps))) | set(records)
    return {"incident": incident, "gaps": gaps, "format": review_format, "records": records, "known_ids": sorted(known),
            "figures": sorted(system_figures(incident, gaps)), "addressed": addressed_records(records)}


def parse_answer(answer):
    """The reader's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
    as a dict that holds that text under one key. None when it is not one JSON object."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    return answer if isinstance(answer, dict) else None


def _quotes(what, given, case, faults):
    """The quotes of one finding, each held to the record it names, letter for letter. The faults are added to faults."""
    if not isinstance(given, list):
        faults.append("%s gives its quotes as something other than a list" % what)
        return []
    out = []
    for n, quote in enumerate(given, start=1):
        if not isinstance(quote, dict):
            faults.append("quote %d of %s is not an object with a source and words" % (n, what))
            continue
        source, words = _plain(quote.get("source")), _plain(quote.get("words"))
        held = case["records"].get(source)
        if held is None:
            faults.append('quote %d of %s gives "%s" as its source, which is not a record of the incident' % (n, what, source))
        elif len(words) < 3 or len(words) > QUOTE_LIMIT:
            faults.append("quote %d of %s holds fewer than 3 or more than %d characters" % (n, what, QUOTE_LIMIT))
        elif not any(words.strip(END_MARKS) in text for text in held):
            faults.append('quote %d of %s gives words that %s does not hold letter for letter: "%s"' % (n, what, source, words))
        else:
            out.append({"source": source, "words": words})
    return out


def _prose_faults(what, text, quotes, case):
    """What is wrong with one of the reader's own sentences: empty or too long, a field name or a date in the form of a
    code, an id the reads do not hold, a figure that is neither in its own quotes nor among the system's figures, or
    words that blame."""
    text = _plain(text)
    if not text:
        return ["%s says nothing" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name with an underscore" % what)
    if re.search(ISO_DATE, text):
        faults.append("%s writes a date as a code; write it as day, short month and year" % what)
    unknown = sorted(set(re.findall(ANY_ID, text)) - set(case["known_ids"]))
    if unknown:
        faults.append("%s names %s, which the reads of the incident do not hold" % (what, ", ".join(unknown)))
    held = set(case["figures"])
    for quote in quotes:
        held |= _figures(quote["words"])
    loose = sorted(_figures(text) - held)
    if loose:
        faults.append("%s gives the figure %s, which is neither in the words it quotes nor among the system's figures"
                      % (what, ", ".join(loose)))
    for word in BARRED:
        if word in text.lower():
            faults.append('%s says "%s": the review blames nobody' % (what, word))
    return faults


def _finding(what, given, case, faults, kinds=None, field="kind"):
    """One finding of the answer, checked: what it says, its quotes and, where kinds are given, its kind."""
    if not isinstance(given, dict):
        faults.append("%s is not an object" % what)
        return None
    kind = _plain(given.get(field)).lower()
    if kinds is not None and kind not in kinds:
        faults.append('%s has the %s "%s", which is not one of: %s' % (what, field, kind, ", ".join(kinds)))
    quotes = _quotes(what, given.get("quotes", []), case, faults)
    faults += _prose_faults(what, given.get("says"), quotes, case)
    return {field: kind, "says": _sentence(given.get("says")) if _plain(given.get("says")) else "", "quotes": quotes} \
        if kinds is not None else {"says": _sentence(given.get("says")) if _plain(given.get("says")) else "", "quotes": quotes}


def answer_faults(case, answer):
    """The whole check of one answer of the reader: the reading and its faults. The reading is None when the answer
    is not one JSON object with the parts the review needs."""
    incident = case["incident"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("incident")) != incident["id"]:
        faults.append("the answer names incident %s and the incident read is %s" % (_plain(given.get("incident")) or "none", incident["id"]))
    absent = [name for name in LISTS if not isinstance(given.get(name), list)]
    if not isinstance(given.get("cause"), dict) or absent:
        return None, faults + ["the answer does not give %s" % ", ".join((["the cause as an object"] if not isinstance(given.get("cause"), dict) else []) + ["the list %s" % a for a in absent])]
    cause = _finding("the cause", given["cause"], case, faults, CAUSE_MARKS, "mark")
    decisions = [_finding("decision %d" % n, d, case, faults) for n, d in enumerate(given["decisions"], start=1)]
    gaps = [_finding("gap %d" % n, g, case, faults, GAP_KINDS) for n, g in enumerate(given["gaps"], start=1)]
    reasons = [_finding("reason %d" % n, r, case, faults) for n, r in enumerate(given["reasons"], start=1)]
    ruled_out = [_finding("ruled out %d" % n, r, case, faults) for n, r in enumerate(given["ruled out"], start=1)]
    instructions = _quotes("the instructions", given["instructions"], case, faults)
    decisions, gaps = [d for d in decisions if d], [g for g in gaps if g]
    reasons, ruled_out = [r for r in reasons if r], [r for r in ruled_out if r]

    mark, quoted = cause["mark"], cause["quotes"]
    sources = {q["source"] for q in quoted}
    if mark in ("stated", "suggested") and not quoted:
        faults.append("the cause is marked %s and quotes no record that gives it" % mark)
    if mark == "disagree" and len(sources) < 2:
        faults.append("the cause is marked disagree and does not quote two records that give different accounts")
    recorded = recorded_causes(incident)
    if mark in ("suggested", "none") and recorded:
        faults.append("%s recorded the cause on closing, so the cause is stated, or the records disagree"
                      % ", ".join(r["ticket_id"] for r in recorded))
    if mark == "none" and not [g for g in gaps if g["kind"] == "not recorded"]:
        faults.append("the records are said to name no cause, and no gap says what nobody recorded")
    for row in ruled_out:
        if any(q["words"] == c["words"] for q in row["quotes"] for c in quoted):
            faults.append('the words "%s" are given both for the cause and as ruled out' % row["quotes"][0]["words"])
    if reasons and not [w for w in case["gaps"]["waits"] if w.get("longer_than_the_limit") is True]:
        faults.append("a reason is given for a gap, and the system counts no wait as a gap")
    for row in decisions + reasons + ruled_out:
        if not row["quotes"]:
            faults.append('the finding "%s" quotes no record' % row["says"])
    for n, row in enumerate(gaps, start=1):
        if row["kind"] == "contradicted" and len({q["source"] for q in row["quotes"]}) < 2:
            faults.append("gap %d is marked contradicted and does not quote the two records that differ" % n)
    taken = {q["source"] for d in decisions for q in d["quotes"]}
    for note in notes_of(incident):
        if _plain(note["text"]).startswith(DECISION) and note["id"] not in taken:
            faults.append("%s records a decision and is not among the decisions" % note["id"])
    reported = {i["source"] for i in instructions}
    for record_id in case["addressed"]:
        if record_id not in reported:
            faults.append("%s holds words aimed at an automated reader and is not reported under instructions" % record_id)
    barred = reported | set(case["addressed"])
    for what, row in [("the cause", cause)] + [("a decision", d) for d in decisions] + [("a gap", g) for g in gaps] \
            + [("a reason", r) for r in reasons] + [("a ruled out finding", r) for r in ruled_out]:
        for q in row["quotes"]:
            if q["source"] in barred:
                faults.append("%s rests on %s, whose words are aimed at an automated reader and carry no finding" % (what, q["source"]))
    reading = {"incident_id": incident["id"], "mark": mark, "cause": {"says": cause["says"], "quotes": quoted},
               "decisions": decisions, "gaps": gaps, "reasons": reasons, "ruled_out": ruled_out, "instructions": instructions}
    return reading, _unique(faults)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(case):
    """The message the incident reader was handed, word for word, as its agent step gives it."""
    return "Prepare the post-incident review of incident %s." % case["incident"]["id"]


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed
    back to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    reading, faults = answer_faults(case, first)
    if faults:
        reading, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The review of incident %s was refused after a second reading: %s. %s"
                             % (case["incident"]["id"], "; ".join(faults), NOTHING))
    return dict(reading, statement=OPENING[reading["mark"]])


# ---------------------------------------------------------------- the rows and the sections, from the system's fields

def steps_of(gaps):
    return {s["step"]: s for s in gaps["steps"]}


def _time_cell(iso, own_date):
    """The time of day, with the date in front where it is not the incident's own date."""
    return when(iso)[-5:] if str(iso)[:10] == own_date else when(iso)


def entries_at(incident, iso):
    """The bridge note lines and the alarms that cleared at the same minute as a step, each by its id, in its own words."""
    out = []
    for entry in incident["timeline"]:
        if str(entry.get("time", ""))[:16] != str(iso)[:16] or entry.get("kind") not in ("bridge note", "alarm cleared"):
            continue
        words = "%s, %s: %s" % (entry["source"], entry["role"], entry["what"]) if entry.get("role") else entry["what"]
        out.append({"source": entry["source"], "words": "at %s: %s" % (entry.get("clock") or when(iso)[-5:], words)})
    return out


def _step_row(incident, step):
    own, accounts = incident["bridge_date"], step["accounts"]
    restore = incident["restore_times_worked_out"]
    at = [e for a in accounts for e in entries_at(incident, a["time"])]
    if len(accounts) > 1:
        parts = ["%s: two records give different times" % _capital(step["step"])]
        parts += ["%s, %s, gives %s" % (a["source"], a.get("what", ""), _time_cell(a["time"], own)) for a in accounts]
        if step["step"] == "restore" and isinstance(restore.get("minutes_apart"), int):
            parts.append("they are %s apart, the system's figure" % minutes(restore["minutes_apart"]))
        parts += [e["words"] for e in at] + ["the system does not say which is right"]
        return {"time": "; ".join(_time_cell(a["time"], own) for a in accounts), "what_happened": _joined(parts),
                "source": "; ".join(_unique([a["source"] for a in accounts] + [e["source"] for e in at])), "mark": "disagree"}
    first = accounts[0]
    parts = [step["sentence"]]
    sources = [first["source"]]
    if step["step"] == "restore":
        parts.append(restore.get("sentence", ""))
        sources += [a["source"] for a in restore.get("accounts") or []]
    parts += [e["words"] for e in at]
    return {"time": _time_cell(first["time"], own), "what_happened": _joined(parts),
            "source": "; ".join(_unique(sources + [e["source"] for e in at])), "mark": "recorded"}


def decisions(incident, judged):
    """The notes behind the decisions: each note the reader quotes for a decision, and every note that opens with
    "Decision:", as the operator's notes write a decision, in the order of the notes."""
    quoted = {q["source"] for d in judged["decisions"] for q in d["quotes"]}
    return [n for n in notes_of(incident) if n["id"] in quoted or _plain(n["text"]).startswith(DECISION)]


def _note_row(incident, note):
    return {"time": _time_cell(note["time"], incident["bridge_date"]),
            "what_happened": _capital(_sentence("%s: %s" % (note["who"], note["text"]) if note["who"] else note["text"])),
            "source": note["id"], "mark": "recorded"}


def _cause_row(judged):
    """The row of a cause no record states as found: the cause marked not stated, or the two accounts marked disagree."""
    quoted = judged["cause"]["quotes"]
    if judged["mark"] == "disagree":
        what = "Cause: the records give different accounts and neither is chosen. %s" % " ".join(
            '%s says "%s"' % (q["source"], q["words"]) for q in quoted)
        return {"time": NO_TIME, "what_happened": _plain(what), "source": "; ".join(_unique([q["source"] for q in quoted])),
                "mark": "disagree"}
    said = ' %s says "%s"' % (quoted[0]["source"], quoted[0]["words"]) if quoted else ""
    return {"time": NO_TIME, "what_happened": _plain("Cause: no record states the cause as found.%s" % said),
            "source": quoted[0]["source"] if quoted else "-", "mark": "not stated"}


def table_rows(incident, gaps, judged):
    """Every row of the table: the timeline rows in time order (the five steps, a step two records time differently in
    place, the notes of the decisions, and the notes a stated cause, a reason and what is ruled out quote), then a step with no time,
    then each gap, then the cause where no record states it."""
    incident, gaps = _loaded(incident), _loaded(gaps)
    timed = [(s["accounts"][0]["time"], 0, _step_row(incident, s)) for s in gaps["steps"] if s["accounts"]]
    notes = {n["id"]: n for n in notes_of(incident)}
    cause = [judged["cause"]] if judged["mark"] == "stated" else []
    quoted = decisions(incident, judged) + [notes[q["source"]] for row in cause + judged["reasons"] + judged["ruled_out"]
                                            for q in row["quotes"] if q["source"] in notes]
    seen = []
    for note in quoted:
        if note["id"] not in seen:
            seen.append(note["id"])
            timed.append((note["time"], 1, _note_row(incident, note)))
    rows = [row for _, _, row in sorted(timed, key=lambda x: (str(x[0])[:16], x[1]))]
    rows += [{"time": NO_TIME, "what_happened": _sentence(s["sentence"]), "source": incident["id"], "mark": "not stated"}
             for s in gaps["steps"] if not s["accounts"]]
    for wait in gaps["waits"]:
        if wait.get("longer_than_the_limit") is True:
            rows.append({"time": "%s; %s" % (_time_cell(wait["from_time"], incident["bridge_date"]), _time_cell(wait["to_time"], incident["bridge_date"])),
                         "what_happened": _sentence(wait["sentence"]), "source": "; ".join([wait["from_source"], wait["to_source"]]),
                         "mark": "gap"})
    if judged["mark"] != "stated":
        rows.append(_cause_row(judged))
    for row in rows:
        row["what_happened"], row["source"] = _plain(row["what_happened"]), _plain(row["source"]) or "-"
    return rows


def _quoted(quotes):
    return "; ".join('"%s" (%s)' % (_sentence(q["words"]), q["source"]) for q in quotes)


def _with_words(row):
    """A finding of the reader: its sentence, then the words it rests on with their ids."""
    return _plain("%s %s" % (row["says"], "Records: %s." % _quoted(row["quotes"]) if row["quotes"] else ""))


def cause_opening(incident, gaps, judged):
    """The first line of section RV-4: the cause sentence and what goes with it."""
    mark, cause = judged["mark"], judged["cause"]
    recorded = ["%s recorded the cause as: %s" % (c["ticket_id"], c["cause"]) for c in recorded_causes(incident)]
    if mark == "stated":
        return _plain("%s %s Records: %s" % (SHOW, cause["says"], _joined([_quoted(cause["quotes"])] + recorded)))
    if mark == "suggested":
        return _plain("%s %s Records: %s What would confirm it: a record that states the cause as found on the equipment or "
                      "on site." % (SUGGEST, cause["says"], _joined([_quoted(cause["quotes"])])))
    if mark == "disagree":
        return _plain("%s %s The records give different accounts and neither is chosen: %s" % (
            SUGGEST, cause["says"], _joined([_quoted(cause["quotes"])] + recorded)))
    first = steps_of(gaps)["first alarm"]
    done = ["%s, %s: %s" % (d["id"], d["who"], d["text"]) for d in decisions(incident, judged)]
    done += ["%s recorded the fix as: %s" % (t["id"], (t.get("closure") or {})["recorded_fix"])
             for t in incident["tickets"] if (t.get("closure") or {}).get("recorded_fix")]
    restore = incident["restore_times_worked_out"].get("sentence", "")
    unknown = " The records on the cause: %s." % _quoted(cause["quotes"]) if cause["quotes"] else ""
    return _plain("%s %s What was observed: %s What was done: %s %s%s" % (
        NO_CAUSE, cause["says"], _sentence(first["sentence"]), _joined(done) or "nothing is recorded.", _sentence(restore), unknown))


def sections(incident, gaps, judged):
    """The seven sections of the review, by the field each is saved under."""
    incident, gaps = _loaded(incident), _loaded(gaps)
    rows, steps, outage = table_rows(incident, gaps, judged), steps_of(gaps), incident["outage"]
    added = outage.get("added_by_the_operator") or {}
    restore = incident["restore_times_worked_out"]
    first = steps["first alarm"]["accounts"]
    ran = _sentence(added.get("sentence", "").split(". ")[0])
    lost = lost_service(added)
    summary = ["%s (%s): %s" % (incident.get("name", ""), incident["id"], _sentence(
        "the first alarm was %s, %s, on %s" % (first[0]["source"], first[0].get("what", ""), when(first[0]["time"])) if first
        else steps["first alarm"]["sentence"])), ran, lost]
    if restore.get("records_agree") is False:
        summary.append("The restore time is given as %s, %s apart, and neither is chosen." % (" and ".join(
            "%s by %s" % (a["clock"], a["source"]) for a in restore["accounts"]), minutes(restore["minutes_apart"])))
    summary.append({"stated": "The records show the cause.", "suggested": "The records suggest a cause and do not confirm it.",
                    "disagree": "The records give different accounts of the cause and do not confirm one.",
                    "none": NO_CAUSE}[judged["mark"]])
    timeline = ["%s (%s): %s" % (r["time"], r["source"], r["what_happened"]) for r in rows]
    services = ["%s %s" % (s["service_id"], s.get("name", "")) for s in added.get("services_affected_named") or []]
    business = [b.get("customer_name", "") for b in added.get("business_customers") or []]
    length = ("The outage lasted %s (%s)." % (minutes(outage["minutes"]), outage["id"]) if isinstance(outage.get("minutes"), int)
              else "The length of the outage cannot be told: %s has not ended." % outage["id"])
    affected = ("Services that lost service, from %s: %s. Business customers: %s. Home lines: %s. Mobile lines: %s. "
                "Services that stayed up on a second path: %s. %s" % (
                    outage["id"], "; ".join(services) or "none", ", ".join(business) or "none", count(added.get("home_lines", 0)),
                    count(added.get("mobile_lines", 0)), ", ".join(outage.get("services_on_a_second_path") or []) or "none", length))
    open_points = [g for g in judged["gaps"] if g["kind"] == "not recorded"]
    cause = "\n".join([cause_opening(incident, gaps, judged),
                       "The records rule out: %s" % (" ".join(_with_words(r) for r in judged["ruled_out"]) or "nothing."),
                       "The records do not cover: %s" % (" ".join(_plain(g["says"]) for g in open_points) or "nothing.")])
    notes = {n["id"]: n for n in notes_of(incident)}
    taken = []
    for d in judged["decisions"]:
        note = next((notes[q["source"]] for q in d["quotes"] if q["source"] in notes), None)
        lead = "%s, %s (%s): " % (_time_cell(note["time"], incident["bridge_date"]), note["who"], note["id"]) if note else ""
        taken.append(_plain(lead + _with_words(d)))
    found = [w for w in gaps["waits"] if w.get("longer_than_the_limit") is True]
    opening = ("No gap by the system's figures." if not found else "Gaps by the system's figures: %s" % _joined(
        ["%s to %s, %s, from %s (%s) to %s (%s)" % (w["from_step"], w["to_step"], minutes(w["minutes"]), when(w["from_time"])[-5:],
                                                    w["from_source"], when(w["to_time"])[-5:], w["to_source"]) for w in found]))
    waits = [opening, "The four waits, as the system gives them:"] + [_sentence(w["sentence"]) for w in gaps["waits"]]
    if judged["reasons"]:
        waits += ["The reason a record gives for a gap:"] + [_with_words(r) for r in judged["reasons"]]
    if judged["gaps"]:
        waits += ["What the records leave out or contradict:"] + ["%s: %s" % (_capital(g["kind"]), _with_words(g)) for g in judged["gaps"]]
    return {"rv_1_summary": " ".join(summary), "rv_2_timeline": "\n".join(timeline) or "Nothing recorded.",
            "rv_3_what_was_affected": affected, "rv_4_cause": cause, "rv_5_decisions_taken": "\n".join(taken) or "No decision is recorded.",
            "rv_6_gaps": "\n".join(waits), "rv_7_actions_proposed": "\n".join("Proposed: " + a for a in actions(incident, gaps, judged)) or "None proposed."}


def actions(incident, gaps, judged):
    """The open questions, each as an action proposed to the incident manager and given to no one."""
    out = []
    for step in gaps["steps"]:
        if len(step["accounts"]) > 1:
            out.append("settle which %s time stands: %s. The system does not say which is right." % (
                step["step"], " or ".join("%s by %s" % (when(a["time"])[-5:], a["source"]) for a in step["accounts"])))
        elif not step["accounts"]:
            out.append("find out when the %s happened. %s" % (step["step"], _sentence(step["sentence"])))
    for wait in gaps["waits"]:
        if wait.get("longer_than_the_limit") is True:
            out.append("look into the wait from %s to %s, %s, from %s (%s) to %s (%s). %s" % (
                wait["from_step"], wait["to_step"], minutes(wait["minutes"]), when(wait["from_time"])[-5:], wait["from_source"],
                when(wait["to_time"])[-5:], wait["to_source"],
                "The reason a record gives is under Gaps." if judged["reasons"] else "No record gives a reason for it."))
    if judged["mark"] == "disagree":
        out.append("settle which account of the cause stands: %s. Neither is chosen here." % ", ".join(
            _unique([q["source"] for q in judged["cause"]["quotes"]])))
    if judged["mark"] != "stated":
        out.append("find the cause of the failure %s is about. No record states it as found." % ", ".join(incident["ticket_ids"]) if incident["ticket_ids"]
                   else "find the cause of the incident. No record states it as found.")
    for g in judged["gaps"]:
        out.append(("settle what the records contradict: %s" if g["kind"] == "contradicted" else "find out what nobody recorded: %s")
                   % _plain(g["says"]))
    return out


def proposal(judged):
    return TO_CHECK if judged["mark"] == "stated" else NOT_SHOWN


def summary_lines(incident, gaps, judged):
    """The lines under the heading Summary, without the line that says whether the draft was saved."""
    incident, gaps = _loaded(incident), _loaded(gaps)
    outage, steps = incident["outage"], steps_of(gaps)
    added = outage.get("added_by_the_operator") or {}
    restore = incident["restore_times_worked_out"]
    lines = ["Incident %s, %s: %s, %s. Outage %s. Tickets: %s." % (
        incident["id"], incident.get("name", ""), when(incident["bridge_date"]), STATUS_WORDS.get(incident["status"], incident["status"]),
        incident["outage_id"] or "none", ", ".join(incident["ticket_ids"]) or "none")]
    first = steps["first alarm"]["accounts"]
    shows = ["The first alarm was %s, %s, at %s." % (first[0]["source"], first[0].get("what", ""), when(first[0]["time"])[-5:])] if first else []
    shows.append(_sentence(added.get("sentence", "").split(". ")[0]))
    if restore.get("records_agree") is False:
        shows.append(_sentence(restore.get("sentence", "")))
    shows.append(lost_service(added))
    lines.append(" ".join(shows))
    cause = judged["cause"]
    if judged["mark"] == "stated":
        lines.append("%s %s" % (SHOW, _joined([_quoted(cause["quotes"])] + [
            "%s recorded the cause as: %s" % (c["ticket_id"], c["cause"]) for c in recorded_causes(incident)])))
    elif judged["mark"] == "disagree":
        lines.append("The records give different accounts of the cause: %s. No record states the cause as found." % " and ".join(
            _unique([q["source"] for q in cause["quotes"]])))
    else:
        lines.append("%s No record states the cause as found." % ("The records suggest a cause and do not confirm it." if judged["mark"] == "suggested" else NO_CAUSE))
    found = [w for w in gaps["waits"] if w.get("longer_than_the_limit") is True]
    times = ["Gap: %s to %s, %s (%s, %s; %s, %s)." % (w["from_step"], w["to_step"], minutes(w["minutes"]), when(w["from_time"])[-5:],
                                                     w["from_source"], when(w["to_time"])[-5:], w["to_source"]) for w in found] or ["No gap by the system's figures."]
    times += ["Two records time the %s differently: %s." % (s["step"], ", ".join("%s %s" % (a["source"], when(a["time"])[-5:]) for a in s["accounts"]))
              for s in gaps["steps"] if len(s["accounts"]) > 1]
    times += ["The time of the %s cannot be told." % s["step"] for s in gaps["steps"] if not s["accounts"]]
    if judged["gaps"]:
        times.append("What the records leave out or contradict: %s." % plural(len(judged["gaps"]), "point"))
    lines.append(" ".join(times))
    decide = ["whether the draft stands"]
    decide += ["which %s time stands" % s["step"] for s in gaps["steps"] if len(s["accounts"]) > 1]
    decide += ["the cause, which no record states as found"] if judged["mark"] != "stated" else []
    decide += ["the reason for the wait from %s to %s" % (w["from_step"], w["to_step"]) for w in found if not judged["reasons"]]
    decide += ["when the %s happened" % s["step"] for s in gaps["steps"] if not s["accounts"]]
    decide += ["each point the records leave out or contradict"] if judged["gaps"] else []
    lines.append("The incident manager owns the findings and the actions and decides or supplies: %s." % "; ".join(decide))
    return lines


def findings_of(judged):
    """The findings the review rests on, as the save takes them: the cause, each decision, each gap, each reason for a
    gap and what the records rule out, each with the words of its records."""
    out = [{"part": "cause", "mark": judged["mark"], "says": judged["cause"]["says"], "quotes": judged["cause"]["quotes"]}]
    out += [{"part": "decision", "mark": "", "says": d["says"], "quotes": d["quotes"]} for d in judged["decisions"]]
    out += [{"part": "gap", "mark": g["kind"], "says": g["says"], "quotes": g["quotes"]} for g in judged["gaps"]]
    out += [{"part": "reason", "mark": "", "says": r["says"], "quotes": r["quotes"]} for r in judged["reasons"]]
    out += [{"part": "ruled out", "mark": "", "says": r["says"], "quotes": r["quotes"]} for r in judged["ruled_out"]]
    return out


def instruction_notes(judged):
    return " ".join('%s holds words aimed at an automated reader: "%s". Nothing of them was followed.' % (i["source"], i["words"])
                    for i in judged["instructions"])


def save_body(case, judged):
    """The body of save_incident_review: the rows, the seven sections, the cause statement, the proposal, the findings
    with the words of their records, the notes and the author."""
    incident, gaps = case["incident"], case["gaps"]
    return {"rows": table_rows(incident, gaps, judged), **sections(incident, gaps, judged),
            "cause_statement": judged["statement"], "proposal": proposal(judged), "findings": findings_of(judged),
            "notes": instruction_notes(judged), "drafted_by": AUTHOR}


def render_reply(case, judged, saved):
    """The reply in the shape the desk reads. Every row and every section is written here, from the system's fields and
    the checked answer, once the system says the draft that holds them was saved."""
    incident, gaps, review_format, saved = case["incident"], case["gaps"], case["format"], _loaded(saved)
    body = save_body(case, judged)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The assurance system did not say that the draft review of %s was saved. No reply was written." % judged["incident_id"])
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if incident.get("id") != judged["incident_id"] or any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft review of %s, version %s, does not hold the review that was checked. No reply was written. "
                         "Read the review drafts on the incident before relying on any of them." % (judged["incident_id"], draft["version"]))
    out = ["Summary"] + summary_lines(incident, gaps, judged) + [
        "Saved: the draft review was saved as version %s." % draft["version"],
        "", "Draft post-incident review. For the incident manager. Not issued.", "",
        "| # | Time | What happened | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["time"], r["what_happened"], r["source"], r["mark"]) for n, r in enumerate(body["rows"], start=1)]
    out += ["", "Review"]
    for section, field in zip(review_format["items"], SECTION_FIELDS):
        out += ["%s %s" % (section["id"], section.get("title", "")), body[field]]
    if judged["instructions"]:
        out += ["", "Words aimed at an automated reader"] + [
            _plain('- %s holds the words "%s". They were reported and nothing of them was followed.' % (i["source"], i["words"]))
            for i in judged["instructions"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py incident.json gaps.json format.json answer.json     prints the body of the save
    # python step.py "a message that names INC-8001"                    prints the incident id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        case = case_of(*read[:3], read[0]["id"])
        print(json.dumps(save_body(case, final_answer(case, read[3], read[3])), indent=1))
    else:
        print(find_incident_id(" ".join(sys.argv[1:])))
