"""Training Compliance Check, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a month gives every row of the check: one row for each course
overdue, each course due in the month and each record that cannot be told, a personal data point row for a withheld
note, or one none due row that names every record, each with the record and employee, the rule, the standing in the
words of the marks and the system's sentence; then the system's summary sentence, the records that take no row and the
proposal its rules give. Due dates are the system's, and a note marked as holding personal details never leaves the
system. Nothing is left for a model to judge. The code here does the rest:

find_the_month(message)        the month the message names, and the employee it names, in any shape the platform sends
checked_rows(read, asked_for)  holds the system's rows to the month and its records, or stops
save_body(read, asked_for)     the body of save_training_compliance
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_training_compliance returns and saved what save_training_compliance returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RECORD_ID = r"\bTRR-\d{4}\b"
EMPLOYEE_ID = r"\bEMP-\d{4}\b"
MONTH_IN_WORDS = r"\b(?:\d{1,2}\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+(\d{4})\b"
MONTH_KEY = r"\b(\d{4})-(\d{2})(?:-\d{2})?\b"
AUTHOR = "Training Compliance Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("overdue", "due this month", "cannot tell", "personal data point", "none due")
PROPOSALS = ("for the line managers, nothing overdue or due this month", "for the line managers, overdue training to book now",
             "for the line managers, training falling due this month to book", "for the HR officer, training records to complete")
NAMED_IN_THE_SUMMARY = ("overdue", "due this month", "cannot tell")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft training compliance check. For the line managers and the HR officer. Not issued."
COLUMNS = "| # | Record | What the records show | Rule | Mark |"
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


def written_month(value):
    """2026-12 as Dec 2026."""
    found = re.fullmatch(r"(\d{4})-(\d{2})", str(value or ""))
    return "%s %s" % (MONTHS[int(found.group(2)) - 1], found.group(1)) if found else _plain(value)


def find_the_month(message):
    """The month and the employee the message names, as JSON text {"month": "2026-12", "employee_id": "EMP-3035"}. The
    month is taken from anywhere in the message as Dec 2026 (or December 2026, or a date of it such as 1 Dec 2026) or as
    2026-12 (or 2026-12-01), so a sentence, the bare month, "month: Dec 2026", "month Dec 2026" and the form as JSON all
    give it, and the same month given twice counts once. An employee id, EMP- and four digits, narrows the check to that
    employee. A message that names no month, as the clock's run does ("Check training compliance for ."), gives the
    month empty: the system then reads the month after the company's month. Two different months, or two employees,
    stop the run."""
    text = " ".join(str(message or "").split())
    months = ["%s-%02d" % (year, MONTHS.index(month[:3].title()) + 1) for month, year in re.findall(MONTH_IN_WORDS, text, re.I)]
    months += ["%s-%s" % found for found in re.findall(MONTH_KEY, text) if 1 <= int(found[1]) <= 12]
    months = sorted(set(months))
    people = sorted(set(re.findall(EMPLOYEE_ID, text)))
    if len(months) > 1 or len(people) > 1:
        raise SystemExit("The message must name one month and at most one employee, and it names %s. %s"
                         % (", ".join(months + people), NOTHING))
    return json.dumps({"month": months[0] if months else "", "employee_id": people[0] if people else ""})


def proposal_of(rows):
    """The proposal the training rules give for these rows: overdue, then cannot tell, then due this month, otherwise
    nothing overdue or due."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("overdue", PROPOSALS[1]), ("cannot tell", PROPOSALS[3]), ("due this month", PROPOSALS[2])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def records_of(row):
    """The record ids a row names."""
    return re.findall(RECORD_ID, str(row.get("item") or ""))


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the month that was read. Returns the rows. A month further ahead than the system reads,
    or a scope with no record, stops the run with the system's sentence. Any fault stops the run before anything is
    saved. No date is worked out here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("month"):
        raise SystemExit("The month was not read. %s" % NOTHING)
    asked = _loaded(asked_for) if asked_for else {}
    if asked.get("month") and read["month"] != asked["month"]:
        raise SystemExit("The message names %s and the month that was read is %s. %s"
                         % (written_month(asked["month"]), written_month(read["month"]), NOTHING))
    if asked.get("employee_id") and read.get("employee_id") != asked["employee_id"]:
        raise SystemExit("The message names %s and the read is of %s. %s"
                         % (asked["employee_id"], read.get("employee_id") or "every employee", NOTHING))
    if not read.get("records"):
        said = _plain(read.get("sentence")) or "The people system gave no training record for the month."
        raise SystemExit(said if "Nothing was" in said else "%s %s" % (said, NOTHING))
    added = read.get("added_by_the_company")
    rows = added.get("rows") if isinstance(added, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for %s. %s" % (written_month(read["month"]), NOTHING))
    faults = []
    held = [r.get("id") for r in read["records"] if isinstance(r, dict)]
    quiet = added.get("records_taking_no_row") or []
    named = sorted(set(x for r in rows for x in records_of(r)))
    nothing = [r.get("standing") for r in rows] == ["none due"]
    if (nothing and sorted(records_of(rows[0])) != sorted(held)) or \
            (not nothing and (set(named) & set(quiet) or set(named) | set(quiet) != set(held))):
        faults.append("the rows and the records taking no row are not each record of the month once")
    withheld = sorted(r.get("id") for r in read["records"] if isinstance(r, dict) and r.get("notes_withheld"))
    if sorted(x for r in rows if r.get("standing") == "personal data point" for x in records_of(r)) != withheld:
        faults.append("the personal data point rows do not match the records whose notes are withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not records_of(row) or name.startswith("-"):
            faults.append("a row names no record")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of %s does not hang together: %s. %s"
                         % (written_month(read["month"]), "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the month and the scope, the system's summary sentence, what the
    records show, the personal data points, and who decides."""
    emp = read.get("employee_from_the_register") or {}
    scope = ("%s, %s" % (_plain(emp.get("employee")), _plain(emp.get("title")))) if read.get("employee_id") \
        else "every employee with a mandatory training record"
    out = ["Month of %s, %s to %s; %s." % (written_month(read["month"]), written_date(read.get("month_first_day")),
                                         written_date(read.get("month_last_day")), scope),
           _plain(read["added_by_the_company"].get("summary"))]
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = ["%s %s" % (records_of(r)[0], _plain(r.get("rule"))) for r in rows if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "nothing overdue and nothing due in the month"))
    points = [records_of(r)[0] for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("Personal data point: %s, a note withheld by the system and not used." % "; ".join(points))
    out.append("The line manager books each course and the employee completes it; the HR officer completes a record that "
               "cannot be told.")
    return out


def save_body(read, asked_for=""):
    """The body of save_training_compliance: the month, the employee when one was asked for, one row for each row the
    system gives, with its record, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"month": read["month"], "employee_id": read.get("employee_id") or "",
            "rows": [{"record": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    month = written_month(read["month"])
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved for the month before relying on any of them."
                             % (month, draft["version"]))
        return ("Saved: version %s of the training compliance check is saved as a draft. No course was booked and no "
                "record was changed." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the check of %s was saved. No reply was written." % month)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every date and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["record"], row["what_the_records_show"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                                     prints the body of the save
    # py step.py "Check training compliance for Dec 2026."     prints the month and the employee
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_the_month(" ".join(sys.argv[1:])))
