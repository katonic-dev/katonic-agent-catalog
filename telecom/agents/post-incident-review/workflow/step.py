"""Post-incident Review, the code steps of the workflow. Plain Python, standard library only.

The operator's assurance system already gives most of a review. The read of the incident gives the bridge notes line
by line, the outage with its figures, the tickets whole, the alarms, the timeline in order and the comparison of the
two restore times. The read of the waits gives the five steps with their times and sources, and the four waits with
the system's sentences, saying which is a gap. The review format gives the seven sections and the three sentences the
cause section may open with. So code writes every row of the table, every wait, the outage figures, the decisions and
the actions, and no model writes any of it.

What only a reader can give is the cause: which of the three sentences the records support, the words of the bridge
note or ticket note that state or suggest the cause, the words of a note that says the cause is not known, the words
of each note that rules something out, and which alarms of the incident no record explains. The model step answers
that by choosing from closed lists and quoting the notes word for word. Code holds every quote to the note it is said
to come from, and holds the cause sentence to the cause a ticket recorded.

find_incident_id(message)                              the one incident id in the message
prepare(incident, gaps, review_format, asked_for)      checks the three reads and builds the question the model answers
check_answer(incident, gaps, review_format, answer)    holds the model's answer to what was read, or stops
save_body(incident, gaps, review_format, judged)       the body of save_incident_review
render_reply(incident, gaps, review_format, judged, saved)   the reply, in the shape the agent's instructions set

incident is what get_incident returns, gaps what get_incident_gaps returns, review_format what get_review_format
returns and saved what save_incident_review returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date, datetime

INCIDENT_ID = r"\bINC-\d{4}\b"
SHOW = "The records show the cause:"
SUGGEST = "The records suggest a cause and do not confirm it:"
NO_CAUSE = "The records name no cause."
STATEMENTS = (SHOW, SUGGEST, NO_CAUSE)
SECTIONS = ("RV-1", "RV-2", "RV-3", "RV-4", "RV-5", "RV-6", "RV-7")
SECTION_FIELDS = ("rv_1_summary", "rv_2_timeline", "rv_3_what_was_affected", "rv_4_cause", "rv_5_decisions_taken",
                  "rv_6_gaps", "rv_7_actions_proposed")
STEP_NAMES = ("first alarm", "detection", "first action", "restore", "close")
TO_CHECK = "for the incident manager to check"
NOT_SHOWN = "for the incident manager, with a cause the records do not show"
DECISION = "Decision:"
NO_TIME = "no time recorded"
QUOTE_LIMIT = 200
AUTHOR = "Post-incident Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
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


def prepare(incident, gaps, review_format, asked_for=""):
    """Check the reads, then build what the model is given: the incident's tickets with the failure each is about and
    the cause each recorded, every note with its id, and the incident's alarms. It is given no wait, no figure of the
    outage and no section to write: code writes those from the system's fields."""
    incident, gaps, review_format = checked_reads(incident, gaps, review_format, asked_for)
    return {
        "incident_id": incident["id"], "incident_name": incident.get("name", ""),
        "cause_statements": list(STATEMENTS),
        "tickets": [{"ticket_id": t["id"], "name": t.get("name", ""), "description": t.get("description", ""),
                     "recorded_cause": _plain((t.get("closure") or {}).get("recorded_cause")) or "none recorded"}
                    for t in incident["tickets"]],
        "notes": [{"source": n["id"], "time": when(n["time"]), "who": n["who"], "text": n["text"]} for n in notes_of(incident)],
        "alarms": [{"alarm_id": a["id"], "what": "%s on %s" % (a.get("specificProblem", ""), a["alarmedObject"]["id"]),
                    "raised": when(a.get("alarmRaisedTime")), "cleared": when(a.get("alarmClearedTime")) or "not cleared"}
                   for a in incident["alarms"]],
    }


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "cause_statement" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    lists = ("cause_records", "cause_not_known", "ruled_out", "not_covered")
    if not isinstance(answer, dict) or not all(isinstance(answer.get(k), list) for k in lists):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the lists %s. %s"
                         % (", ".join(lists), NOTHING))
    return answer


def quote_fault(what, source, quote, texts):
    """None when the words are in the note they are said to come from, letter for letter. Otherwise the fault."""
    if source not in texts:
        return '%s gives "%s" as its source, which is not a note of the incident' % (what, source)
    if len(quote) < 3 or len(quote) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (what, QUOTE_LIMIT)
    if quote not in texts[source]:
        return "%s quotes words that %s does not hold word for word" % (what, source)
    return None


def check_answer(incident, gaps, review_format, answer):
    """Hold the model's answer to what was read: the cause sentence is one of the three and agrees with the cause a
    ticket recorded, every quote is in the note it names, letter for letter, each list holds what its sentence allows,
    and every alarm named is one of the incident's, once. Any fault stops the run before the save."""
    incident, gaps, review_format = checked_reads(incident, gaps, review_format)
    answer = parse_answer(answer)
    texts = {n["id"]: _plain(n["text"]) for n in notes_of(incident)}
    recorded_words = {t["id"]: _plain((t.get("closure") or {}).get("recorded_cause")) for t in incident["tickets"]}
    faults = []
    if answer.get("incident_id") != incident["id"]:
        faults.append("it names incident %s and the incident read is %s" % (answer.get("incident_id"), incident["id"]))
    statement = answer.get("cause_statement")
    if statement not in STATEMENTS:
        faults.append('the cause statement "%s" is not one of: %s' % (statement, " / ".join(STATEMENTS)))

    def quotes(name):
        rows = answer[name]
        if not all(isinstance(row, dict) for row in rows):
            faults.append("an entry of %s is not an object" % name)
        out = []
        for n, row in enumerate((r for r in rows if isinstance(r, dict)), start=1):
            source, says = _plain(row.get("source")), _plain(row.get("says"))
            if name == "cause_records" and len(says) >= 3 and says in recorded_words.get(source, ""):
                # The words are the cause the ticket recorded on closing. Code writes that from the ticket's own
                # field, so the entry is left out and is no fault.
                continue
            fault = quote_fault("%s %d" % (name.replace("_", " "), n), source, says, texts)
            if fault:
                faults.append(fault)
            out.append({"source": source, "says": says})
        return out

    cause, unknown, ruled_out = quotes("cause_records"), quotes("cause_not_known"), quotes("ruled_out")
    recorded = recorded_causes(incident)
    if statement == SHOW and not cause and not recorded:
        faults.append("the records are said to show the cause, and no note is quoted that states it")
    if statement == SUGGEST and not cause:
        faults.append("the records are said to suggest a cause, and no note is quoted that points to it")
    if statement == NO_CAUSE and cause:
        faults.append("the records are said to name no cause, and a note is still quoted as stating one")
    if statement in (SUGGEST, NO_CAUSE) and recorded:
        faults.append("%s recorded the cause on closing, so the records show it" % ", ".join(r["ticket_id"] for r in recorded))
    if statement == SHOW and unknown:
        faults.append("the records are said to show the cause, and a note is still quoted as saying it is not known")
    if len(unknown) > 1:
        faults.append("more than one note is quoted as saying the cause is not known")
    for row in ruled_out:
        if any(row["says"] == c["says"] for c in cause):
            faults.append('the words "%s" are given both as the cause and as ruled out' % row["says"])
    alarms = [a["id"] for a in incident["alarms"]]
    given = answer["not_covered"]
    for alarm_id in sorted({str(x) for x in given}):
        if alarm_id not in alarms:
            faults.append("%s is not an alarm of the incident" % alarm_id)
        elif given.count(alarm_id) > 1:
            faults.append("alarm %s is given %d times" % (alarm_id, given.count(alarm_id)))
    if statement == NO_CAUSE and not given:
        faults.append("the records are said to name no cause, and no alarm is given as one no record explains")
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"incident_id": incident["id"], "statement": statement, "cause_records": cause, "cause_not_known": unknown,
            "ruled_out": ruled_out, "not_covered": [a for a in alarms if a in given]}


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


def decisions(incident):
    """The notes that record a decision: a bridge note line or a ticket note that opens with "Decision:", as the
    operator's notes write a decision."""
    return [n for n in notes_of(incident) if _plain(n["text"]).startswith(DECISION)]


def _note_row(incident, note):
    return {"time": _time_cell(note["time"], incident["bridge_date"]),
            "what_happened": _capital(_sentence("%s: %s" % (note["who"], note["text"]) if note["who"] else note["text"])),
            "source": note["id"], "mark": "recorded"}


def table_rows(incident, gaps, judged):
    """Every row of the table, in the order of the instructions' steps: the timeline rows in time order (the five steps,
    a step two records time differently in place, the decisions and the notes the cause section quotes), then a step
    with no time, then each gap, then the cause where no record states it."""
    incident, gaps = _loaded(incident), _loaded(gaps)
    timed = [(s["accounts"][0]["time"], 0, _step_row(incident, s)) for s in gaps["steps"] if s["accounts"]]
    notes = {n["id"]: n for n in notes_of(incident)}
    quoted = [n for n in decisions(incident)] + [notes[q["source"]] for q in judged["cause_records"] + judged["ruled_out"]]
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
    if judged["statement"] != SHOW:
        unknown = judged["cause_not_known"]
        said = ' %s says "%s"' % (unknown[0]["source"], unknown[0]["says"]) if unknown else ""
        rows.append({"time": NO_TIME,
                     "what_happened": _plain("Cause: no record states the cause as found.%s" % said),
                     "source": unknown[0]["source"] if unknown else "-", "mark": "not stated"})
    for row in rows:
        row["what_happened"], row["source"] = _plain(row["what_happened"]), _plain(row["source"]) or "-"
    return rows


def _quoted(rows):
    return "; ".join('"%s" (%s)' % (_sentence(r["says"]), r["source"]) for r in rows)


def not_covered(incident, judged):
    alarms = {a["id"]: a for a in incident["alarms"]}
    return ["why %s, %s on %s, was raised: no record says" % (a, alarms[a].get("specificProblem", ""), alarms[a]["alarmedObject"]["id"])
            for a in judged["not_covered"]]


def cause_opening(incident, gaps, judged):
    """The first line of section RV-4: the cause sentence and what goes with it."""
    statement, causes = judged["statement"], recorded_causes(incident)
    recorded = ["%s recorded the cause as: %s" % (c["ticket_id"], c["cause"]) for c in causes]
    unknown = ["The cause is not known: %s." % _quoted(judged["cause_not_known"])] if judged["cause_not_known"] else []
    if statement == SHOW:
        return "%s %s" % (SHOW, _joined([_quoted(judged["cause_records"])] + recorded))
    if statement == SUGGEST:
        return "%s %s What would confirm it: a record that states the cause as found on the equipment or on site.%s" % (
            SUGGEST, _joined([_quoted(judged["cause_records"])]), " " + unknown[0] if unknown else "")
    first = steps_of(gaps)["first alarm"]
    done = ["%s, %s: %s" % (d["id"], d["who"], d["text"]) for d in decisions(incident)]
    done += ["%s recorded the fix as: %s" % (t["id"], (t.get("closure") or {})["recorded_fix"])
             for t in incident["tickets"] if (t.get("closure") or {}).get("recorded_fix")]
    restore = incident["restore_times_worked_out"].get("sentence", "")
    return _plain("%s What was observed: %s What was done: %s %s%s" % (
        NO_CAUSE, _sentence(first["sentence"]), _joined(done) or "nothing is recorded.", _sentence(restore),
        " " + unknown[0] if unknown else ""))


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
    summary.append({SHOW: "The records show the cause.", SUGGEST: "The records suggest a cause and do not confirm it.",
                    NO_CAUSE: NO_CAUSE}[judged["statement"]])
    timeline = ["%s (%s): %s" % (r["time"], r["source"], r["what_happened"]) for r in rows]
    services = ["%s %s" % (s["service_id"], s.get("name", "")) for s in added.get("services_affected_named") or []]
    business = [b.get("customer_name", "") for b in added.get("business_customers") or []]
    length = ("The outage lasted %s (%s)." % (minutes(outage["minutes"]), outage["id"]) if isinstance(outage.get("minutes"), int)
              else "The length of the outage cannot be told: %s has not ended." % outage["id"])
    affected = ("Services that lost service, from %s: %s. Business customers: %s. Home lines: %s. Mobile lines: %s. "
                "Services that stayed up on a second path: %s. %s" % (
                    outage["id"], "; ".join(services) or "none", ", ".join(business) or "none", count(added.get("home_lines", 0)),
                    count(added.get("mobile_lines", 0)), ", ".join(outage.get("services_on_a_second_path") or []) or "none", length))
    cause = "\n".join([cause_opening(incident, gaps, judged),
                       "The records rule out: %s" % (_joined([_quoted(judged["ruled_out"])]) or "nothing."),
                       "The records do not cover: %s" % (_joined(not_covered(incident, judged)) or "nothing.")])
    taken = ["%s, %s (%s): %s" % (_time_cell(d["time"], incident["bridge_date"]), d["who"], d["id"], _plain(d["text"])) for d in decisions(incident)]
    found = [w for w in gaps["waits"] if w.get("longer_than_the_limit") is True]
    opening = ("No gap by the system's figures." if not found else "Gaps by the system's figures: %s" % _joined(
        ["%s to %s, %s, from %s (%s) to %s (%s)" % (w["from_step"], w["to_step"], minutes(w["minutes"]), when(w["from_time"])[-5:],
                                                    w["from_source"], when(w["to_time"])[-5:], w["to_source"]) for w in found]))
    waits = [opening, "The four waits, as the system gives them:"] + [_sentence(w["sentence"]) for w in gaps["waits"]]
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
            out.append("look into the wait from %s to %s, %s, from %s (%s) to %s (%s). No reason is written here: the records give none "
                       "unless a note says one." % (wait["from_step"], wait["to_step"], minutes(wait["minutes"]), when(wait["from_time"])[-5:],
                                                    wait["from_source"], when(wait["to_time"])[-5:], wait["to_source"]))
    if judged["statement"] != SHOW:
        out.append("find the cause of the failure %s is about. No record states it as found." % ", ".join(incident["ticket_ids"]) if incident["ticket_ids"]
                   else "find the cause of the incident. No record states it as found.")
    out += ["find out %s." % item for item in not_covered(incident, judged)]
    return out


def proposal(judged):
    return TO_CHECK if judged["statement"] == SHOW else NOT_SHOWN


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
    if judged["statement"] == SHOW:
        lines.append("%s %s" % (SHOW, _joined([_quoted(judged["cause_records"])] + [
            "%s recorded the cause as: %s" % (c["ticket_id"], c["cause"]) for c in recorded_causes(incident)])))
    else:
        lines.append("%s No record states the cause as found." % ("The records suggest a cause and do not confirm it." if judged["statement"] == SUGGEST else NO_CAUSE))
    found = [w for w in gaps["waits"] if w.get("longer_than_the_limit") is True]
    times = ["Gap: %s to %s, %s (%s, %s; %s, %s)." % (w["from_step"], w["to_step"], minutes(w["minutes"]), when(w["from_time"])[-5:],
                                                     w["from_source"], when(w["to_time"])[-5:], w["to_source"]) for w in found] or ["No gap by the system's figures."]
    times += ["Two records time the %s differently: %s." % (s["step"], ", ".join("%s %s" % (a["source"], when(a["time"])[-5:]) for a in s["accounts"]))
              for s in gaps["steps"] if len(s["accounts"]) > 1]
    times += ["The time of the %s cannot be told." % s["step"] for s in gaps["steps"] if not s["accounts"]]
    lines.append(" ".join(times))
    decide = ["whether the draft stands"]
    decide += ["which %s time stands" % s["step"] for s in gaps["steps"] if len(s["accounts"]) > 1]
    decide += ["the cause, which no record states as found"] if judged["statement"] != SHOW else []
    decide += ["the reason for the wait from %s to %s" % (w["from_step"], w["to_step"]) for w in found]
    decide += ["when the %s happened" % s["step"] for s in gaps["steps"] if not s["accounts"]]
    decide += ["why %s was raised" % a for a in judged["not_covered"]]
    lines.append("The incident manager owns the findings and the actions and decides or supplies: %s." % "; ".join(decide))
    return lines


def save_body(incident, gaps, review_format, judged):
    """The body of save_incident_review: the rows, the seven sections, the cause statement and the proposal."""
    incident, gaps = _loaded(incident), _loaded(gaps)
    return {"rows": table_rows(incident, gaps, judged), **sections(incident, gaps, judged),
            "cause_statement": judged["statement"], "proposal": proposal(judged), "drafted_by": AUTHOR}


def render_reply(incident, gaps, review_format, judged, saved):
    """The reply in the shape the instructions set. Every row and every section is written here, from the system's
    fields and the checked answer, once the system says the draft that holds them was saved."""
    incident, gaps, review_format, saved = _loaded(incident), _loaded(gaps), _loaded(review_format), _loaded(saved)
    body = save_body(incident, gaps, review_format, judged)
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
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py incident.json gaps.json format.json answer.json     prints the body of the save
    # python step.py "a message that names INC-8001"                    prints the incident id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        print(json.dumps(save_body(*read[:3], check_answer(*read)), indent=1))
    else:
        print(find_incident_id(" ".join(sys.argv[1:])))
