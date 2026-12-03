"""Timesheet and Overtime Exceptions, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a week gives every row of the review: one row for each exception,
one overtime to pay row for each time sheet with overtime, the rows for a disagreement, a silence and a withheld note,
or one no exception row that names every time sheet, each with the item, the rule, the standing in the words of the
marks and the system's sentence, then the system's summary sentence and the proposal its rules give. Hours and pay are
the system's, and a note marked as holding personal details never leaves the system. Nothing is left for a model to
judge. The code here does the rest:

find_the_week(message)         the week the message names, or the time sheet it names, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the week and its time sheets, or stops
save_body(read, asked_for)     the body of save_time_sheet_exceptions
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_time_sheet_exceptions returns and saved what save_time_sheet_exceptions returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

TIME_SHEET_ID = r"\bTS-\d{4}\b"
DATE_IN_WORDS = r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{4})\b"
DATE_KEY = r"\b(\d{4})-(\d{2})-(\d{2})\b"
AUTHOR = "Timesheet and Overtime Exceptions (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("exception", "overtime to pay", "disagree", "rules silent", "personal data point", "no exception")
PROPOSALS = ("for the line manager and payroll, no exceptions", "for the line manager, exceptions to clear before payroll",
             "for payroll, overtime to pay as approved", "for the line manager and payroll, the records disagree",
             "for the line manager and payroll, the rules do not cover it")
NAMED_IN_THE_SUMMARY = ("exception", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft time sheet exceptions. For the line manager and payroll. Not issued."
COLUMNS = "| # | Employee | What the time sheet shows | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. On a cluster an MCP tool's output
    comes as {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
    if isinstance(value, str):
        value = json.loads(value)
    content = value.get("content") if isinstance(value, dict) and set(value) <= {"content", "isError", "structuredContent"} else None
    if isinstance(content, list) and content and all(isinstance(c, dict) and c.get("type") == "text" for c in content):
        text = "".join(c.get("text", "") for c in content)
        try:
            return json.loads(text)
        except ValueError:
            return {"error": text}
    return value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def written_date(value):
    """2026-10-16 as 16 Oct 2026, and 2026-10-16T10:00 as 16 Oct 2026 at 10:00. Any other text is given as it is."""
    found = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}:\d{2}).*)?", str(value or ""))
    if not found:
        return _plain(value)
    day = "%d %s %s" % (int(found.group(3)), MONTHS[int(found.group(2)) - 1], found.group(1))
    return day + (" at " + found.group(4) if found.group(4) else "")


def find_the_week(message):
    """The week the message names, as JSON text {"week": "2026-11-23", "time_sheet_id": ""}. The week is the date given,
    taken from anywhere in the message as 23 Nov 2026 (or 23 November 2026) or as 2026-11-23, so a sentence, the bare
    date, "week: 23 Nov 2026", "week 23 Nov 2026" and the form as JSON all give it, and the same date given twice counts
    once. A message that names a time sheet by its id instead asks for that time sheet's week. A message that names
    neither, as the clock's run does ("Review time sheets for the week of ."), gives both empty: the system then reads
    the latest week ended. Two different dates, two time sheets, or a date and a time sheet stop the run."""
    text = " ".join(str(message or "").split())
    dates = ["%s-%02d-%02d" % (year, MONTHS.index(month[:3].title()) + 1, int(day))
             for day, month, year in re.findall(DATE_IN_WORDS, text, re.I)]
    dates += ["%s-%s-%s" % found for found in re.findall(DATE_KEY, text)]
    dates = sorted(set(dates))
    sheets = sorted(set(re.findall(TIME_SHEET_ID, text)))
    if len(dates) > 1 or len(sheets) > 1 or (dates and sheets):
        raise SystemExit("The message must name one week or one time sheet, and it names %s. %s" % (", ".join(dates + sheets), NOTHING))
    return json.dumps({"week": dates[0] if dates else "", "time_sheet_id": sheets[0] if sheets else ""})


def proposal_of(rows):
    """The proposal the time rules give for these rows: an exception, then disagree, then rules silent, then overtime to
    pay, otherwise no exceptions."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("exception", PROPOSALS[1]), ("disagree", PROPOSALS[3]), ("rules silent", PROPOSALS[4]),
                           ("overtime to pay", PROPOSALS[2])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def sheets_of(row):
    """The time sheet ids a row names."""
    return re.findall(TIME_SHEET_ID, str(row.get("item") or ""))


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the week that was read. Returns the rows. A week that has not ended, or that holds no
    closed time sheet, stops the run with the system's sentence. Any fault stops the run before anything is saved. No
    hour and no figure is worked out here and no row is judged again: the code only checks that the read hangs
    together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("week_start"):
        raise SystemExit("The week was not read. %s" % NOTHING)
    asked = _loaded(asked_for) if asked_for else {}
    if asked.get("week") and read["week_start"] != asked["week"]:
        raise SystemExit("The message names the week of %s and the week that was read is the week of %s. %s"
                         % (written_date(asked["week"]), written_date(read["week_start"]), NOTHING))
    if not read.get("time_sheets"):
        said = _plain(read.get("sentence")) or "The people system gave no closed time sheet for the week."
        raise SystemExit(said if "Nothing was saved" in said else "%s %s" % (said, NOTHING))
    added = read.get("added_by_the_company")
    rows = added.get("exception_rows") if isinstance(added, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for the week of %s. %s" % (written_date(read["week_start"]), NOTHING))
    faults = []
    held = [t.get("id") for t in read["time_sheets"] if isinstance(t, dict)]
    if asked.get("time_sheet_id") and asked["time_sheet_id"] not in held:
        faults.append("the time sheet %s is not among the time sheets of the week read" % asked["time_sheet_id"])
    quiet = added.get("time_sheets_taking_no_row") or []
    named = sorted(set(s for r in rows for s in sheets_of(r)))
    nothing = [r.get("standing") for r in rows] == ["no exception"]
    if (nothing and sorted(sheets_of(rows[0])) != sorted(held)) or \
            (not nothing and (set(named) & set(quiet) or set(named) | set(quiet) != set(held))):
        faults.append("the rows and the time sheets taking no row are not each time sheet of the week once")
    withheld = sorted(t.get("id") for t in read["time_sheets"] if isinstance(t, dict) and t.get("notes_withheld"))
    if sorted(s for r in rows if r.get("standing") == "personal data point" for s in sheets_of(r)) != withheld:
        faults.append("the personal data point rows do not match the time sheets whose notes are withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not sheets_of(row) or name.startswith("-"):
            faults.append("a row names no time sheet")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's review of the week of %s does not hang together: %s. %s"
                         % (written_date(read["week_start"]), "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the week, the system's summary sentence, what the records show,
    the personal data points, and who decides."""
    holidays = [_plain(h) for h in read.get("public_holidays_of_the_week") or []]
    out = ["Week of %s; %s." % (written_date(read["week_start"]), ("public holidays: " + "; ".join(holidays)) if holidays
                                else "no public holiday falls in it"),
           _plain(read["added_by_the_company"].get("summary"))]
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = ["%s %s" % (sheets_of(r)[0], _plain(r.get("rule"))) for r in rows if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "nothing to report beyond overtime to pay as approved"
                                               if any(r["standing"] == "overtime to pay" for r in rows) else "nothing to report"))
    points = [sheets_of(r)[0] for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("Personal data point: %s, a note withheld by the system and not used." % "; ".join(points))
    out.append("The line manager approves overtime and clears the exceptions before payroll; payroll pays the overtime; the "
               "employee corrects a time sheet.")
    return out


def save_body(read, asked_for=""):
    """The body of save_time_sheet_exceptions: the week, one row for each row the system gives, with its employee,
    sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    asked = _loaded(asked_for) if asked_for else {}
    return {"week": read["week_start"], "time_sheet_id": asked.get("time_sheet_id") or "",
            "rows": [{"employee": _plain(r["item"]), "what_the_time_sheet_shows": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    week = written_date(read["week_start"])
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for the week of %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved for the week before relying on any of them."
                             % (week, draft["version"]))
        return ("Saved: version %s of the time sheet exceptions review is saved as a draft. No overtime was approved and no time "
                "sheet was changed." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the review of the week of %s was saved. No reply was written." % week)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every hour, figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["employee"], row["what_the_time_sheet_shows"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                                              prints the body of the save
    # py step.py "Review time sheets for the week of 23 Nov 2026."      prints the week and the time sheet
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_the_week(" ".join(sys.argv[1:])))
