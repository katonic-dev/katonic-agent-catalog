"""Driver Hours and Vehicle Check, the code steps of the workflow. Plain Python, standard library only.

The operator's freight system already does the whole of this job but the writing. One read of a day of the fleet plan
gives each duty record of the day with its driver, vehicle, planned start and load, and what the system worked out as
the records stood at 05:00: one measure for each row of the check, each with a rule, a standing in the words of the
marks, a sentence and what it counts as, a sentence that gives the findings across the drivers and vehicles, and the
proposal the rules give. The workflow reads the day with parts=measures, which leaves out the working of each duty
record, so that the read of a busy day stays short; the measures carry every figure the check is written from. So code
writes every row of the check and every line of the summary from those fields and sentences, and the workflow has no
model step.

find_check_day(message)         the one day or duty record in the message, in any shape the platform sends it, or today
checked_read(day, asked_for)    holds the read to the day asked for and to the parts the check is written from
check_rows(day)                 the rows of the table, one for each measure, in the system's order
save_body(day)                  the fields of save_driver_and_vehicle_check: the date, rows, proposal, summary, author
render_reply(day, saved)        the reply, in the shape the agent's instructions set

day is what get_driver_and_vehicle_check returns and saved what save_driver_and_vehicle_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

AUTHOR = "Driver Hours and Vehicle Check (workflow form)"
NOTHING = "Nothing was checked or saved."
TODAY = "today"
DUTY_ID = r"\bDTY-\d{4}\b"
HEADING = "Draft driver hours and vehicle check. For the fleet manager. Not issued."
MARKS = ("met", "safety point", "question", "recorded", "disagree", "rules silent")
NOTHING_TO_ACT = "for the fleet manager, nothing to act on"
SAFETY = "for the fleet manager, a safety point first"
QUERY = "for the fleet manager, a driver's log to query"
SETTLE = "for the fleet manager, a record to settle first"
NOT_MET = "safety point not met"
TOLD = ("safety point not met", "record to settle", "rule silent", "question")
FIRST = ("safety point not met", "record to settle", "rule silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
ISO_DATE = r"\b(\d{4})-(\d{2})-(\d{2})\b"
WORDS_DATE = r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b"
NOT_A_DATE = r"\b(?:tomorrow|yesterday|next|last|week|month)\b"
READ_KEYS = ("id", "date", "duty_records", "added_by_the_operator")
WORKED_KEYS = ("day_read_sentence", "counts_sentence", "rule_measures", "proposal_the_rules_give")
MEASURE_KEYS = ("item", "rule", "standing", "sentence")
ALL_MET = "Every rule is met."
DECIDES = "The fleet manager decides who drives and which vehicle runs."
TEXT_KEYS = ("text", "result", "output", "content", "response")


def _loaded(value, key):
    """A step's output as a Python value. Some steps hand it on as JSON text, and some wrap it in an envelope whose text
    holds the JSON: that is unwrapped until a dict that has key is found."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return value
    if isinstance(value, dict) and key not in value:
        for name in TEXT_KEYS:
            if isinstance(value.get(name), str):
                inner = _loaded(value[name], key)
                if isinstance(inner, dict) and key in inner:
                    return inner
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _cell(value):
    """A table cell: one line, never empty and never starting with a dash unless it is the dash of an empty cell."""
    text = _plain(value).lstrip("-").strip()
    return text or "-"


def _a_day(year, month, day):
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def find_check_day(message):
    """The one day the message names, as 2026-11-30, or the one duty record it names, as DTY-7403, or today where it names
    neither. A date is read from anywhere in the message, written as 30 Nov 2026, 30 November 2026 or 2026-11-30, and a
    duty record by its id, so a bare value, a sentence, "check_day: 30 Nov 2026", "check_day DTY-7403" and the form as
    JSON all give it, and the same value given twice is one. A message with neither, an empty field, "vehicles for ." or
    the word today asks for the check of the operator's day. Two different values, a date that is no day of the
    calendar, or words such as tomorrow stop the run."""
    text = " ".join(str(message or "").replace('\\"', '"').split())
    found, rest = [], text
    for match in re.finditer(DUTY_ID, text, re.I):
        found.append(match.group(0).upper())
        rest = rest.replace(match.group(0), " ")
    for match in re.finditer(ISO_DATE, rest):
        found.append(_a_day(*match.groups()))
        rest = rest.replace(match.group(0), " ")
    for match in re.finditer(WORDS_DATE, rest):
        name = match.group(2)[:3].title()
        if name in MONTHS:
            found.append(_a_day(match.group(3), MONTHS.index(name) + 1, match.group(1)))
            rest = rest.replace(match.group(0), " ")
    values = []
    for value in found:
        if value not in values:
            values.append(value)
    if None in values:
        raise SystemExit("The message names a date that is no day of the calendar. Name the day as day, short month and year, "
                         "for example 30 Nov 2026, or a duty record by its id, or leave it empty for today. %s" % NOTHING)
    if len(values) > 1:
        raise SystemExit("The message must name one day or one duty record, and it names %s. %s" % (" and ".join(values), NOTHING))
    if values:
        return values[0]
    if re.search(r"\d", rest) or re.search(NOT_A_DATE, rest, re.I):
        raise SystemExit("The day in the message cannot be read. Name the day as day, short month and year, for example 30 Nov "
                         "2026, or a duty record by its id, or leave it empty for today. %s" % NOTHING)
    return TODAY


def _measures(day):
    return day["added_by_the_operator"]["rule_measures"]


def proposal_of(day):
    """The first that holds: a safety point not met; a row marked disagree or rules silent; a gap; otherwise nothing to
    act on. A dangerous goods load whose rule is met changes nothing here."""
    counted = [m.get("counts_as") for m in _measures(day)]
    marks = [m["standing"] for m in _measures(day)]
    if NOT_MET in counted:
        return SAFETY
    if "disagree" in marks or "rules silent" in marks:
        return SETTLE
    if "question" in marks:
        return QUERY
    return NOTHING_TO_ACT


def checked_read(day, asked_for=""):
    """The read of the day, held to the day or the duty record asked for (any day, for today) and to the parts the check
    is written from."""
    day = _loaded(day, "id")
    if isinstance(day, dict) and not day.get("id") and day.get("detail"):
        raise SystemExit(_plain(day["detail"]))
    if not isinstance(day, dict) or not day.get("id"):
        raise SystemExit("The read of the day did not come back as one day of the fleet plan. %s" % NOTHING)
    duties = [d.get("id") for d in day.get("duty_records") or []]
    if asked_for and asked_for != TODAY and asked_for not in duties + [day.get("date")]:
        raise SystemExit("The message names %s and the day that was read is %s. %s" % (asked_for, day.get("date"), NOTHING))
    worked = day.get("added_by_the_operator") or {}
    missing = [k for k in READ_KEYS if k not in day] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (day["id"], ", ".join(missing), NOTHING))
    measures = worked["rule_measures"]
    if not measures or not duties:
        raise SystemExit("The read of %s gives no duty record measured. %s" % (day["id"], NOTHING))
    for m in measures:
        if [k for k in MEASURE_KEYS if not m.get(k)] or m["standing"] not in MARKS:
            raise SystemExit("The read of %s gives a measure the check cannot be written from: %s. %s"
                             % (day["id"], _plain(json.dumps(m)), NOTHING))
    given = worked["proposal_the_rules_give"]
    if proposal_of(day) != given:
        raise SystemExit("The read of %s gives the proposal %s, and its marks give %s. %s"
                         % (day["id"], given, proposal_of(day), NOTHING))
    return day


def check_rows(day):
    """One row for each measure the system gives, in its order: the driver or vehicle, the system's sentence, the rule,
    the mark."""
    return [{"driver_or_vehicle": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in _measures(day)]


def summary_lines(day):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = day["added_by_the_operator"]
    lines = [worked["day_read_sentence"], worked["counts_sentence"]]
    shown = [m for m in _measures(day) if m.get("counts_as") in TOLD]
    lines.append(" ".join("%s (%s), %s: %s" % (m["item"], m["rule"], m["standing"], m["sentence"]) for m in shown)
                 if shown else ALL_MET)
    loads = [m for m in _measures(day) if m["item"].startswith("load ")]
    if loads:
        lines.append("Dangerous goods: %s" % " ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in loads))
    first = [m for m in _measures(day) if m.get("counts_as") in FIRST]
    lines.append(DECIDES + (" To act on first: %s." % "; ".join("%s, %s" % (m["item"], m["counts_as"]) for m in first)
                            if first else ""))
    return [_plain(line) for line in lines]


def save_body(day):
    """The fields of save_driver_and_vehicle_check, each given to the Tool step as its own argument. The date is the date
    of the day that was read, so a run for today or for a duty record saves on the day it read."""
    day = _loaded(day, "id")
    return {"check_date": day["date"], "rows": check_rows(day), "proposal": proposal_of(day),
            "summary": "\n".join(summary_lines(day)), "drafted_by": AUTHOR}


def render_reply(day, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    day, saved = _loaded(day, "id"), _loaded(saved, "applied")
    body = save_body(day)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The freight system did not say that the check of %s was saved: %s. No reply was written."
                         % (day["date"], _plain(said)))
    kept = {k: v for k, v in body.items() if k not in ("check_date", "drafted_by")}
    if (any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR
            or draft.get("date") != day["date"]):
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the checks saved on the day before relying on any of them." % (day["date"], draft["version"]))
    out = ["Summary"] + summary_lines(day) + [
        "Saved: version %s of the check is saved as a draft. No driver was taken off duty and nothing was changed."
        % draft["version"], "", HEADING, "", "| # | Driver or vehicle | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["driver_or_vehicle"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py day.json                                           prints the body of the save
    # python step.py "Check driver hours and vehicles for 30 Nov 2026."  prints the day or duty record
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_check_day(" ".join(sys.argv[1:])))
