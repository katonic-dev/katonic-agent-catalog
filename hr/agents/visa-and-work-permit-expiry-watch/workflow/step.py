"""Visa and Work Permit Expiry Watch, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read from a date gives every row of the watch: one row for each permit that
has expired, is late, is due or is in hand within the 90 days, each that cannot be told, a personal data point row for a
withheld note, or one none expiring row that names every permit, each with the permit and employee, the rule, the
standing in the words of the marks and the system's sentence; then the system's summary sentence, the permits that take
no row and the proposal its rules give. Days and dates are the system's, a permit's number and the holder's nationality
are not held, and a note marked as holding personal details never leaves the system. Nothing is left for a model to
judge. The code here does the rest:

find_the_date(message)         the date the message names, and the employee it names, in any shape the platform sends
checked_rows(read, asked_for)  holds the system's rows to the date and its permits, or stops
save_body(read, asked_for)     the body of save_permit_expiry_watch
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_permit_expiry_watch returns and saved what save_permit_expiry_watch returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RECORD_ID = r"\bWPM-\d{4}\b"
EMPLOYEE_ID = r"\bEMP-\d{4}\b"
DATE_IN_WORDS = r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{4})\b"
DATE_KEY = r"\b(\d{4})-(\d{2})-(\d{2})\b"
AUTHOR = "Visa and Work Permit Expiry Watch (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("expired", "renewal late", "renewal due", "renewal applied", "cannot tell", "personal data point", "none expiring")
PROPOSALS = ("for the HR officer, nothing expires in the next 90 days", "for the HR officer, an expired permit: right to work to settle now",
             "for the HR officer, late renewals to start now", "for the HR officer, permit records to complete",
             "for the HR officer, renewals to start by the dates shown", "for the HR officer, renewals in hand")
NAMED_IN_THE_SUMMARY = ("expired", "renewal late", "renewal due", "renewal applied", "cannot tell")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft permit expiry watch. For the HR officer. Not issued."
COLUMNS = "| # | Permit | What the records show | Rule | Mark |"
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


def find_the_date(message):
    """The date and the employee the message names, as JSON text {"as_at": "2026-11-30", "employee_id": "EMP-3044"}. The
    date is taken from anywhere in the message as 30 Nov 2026 (or 30 November 2026) or as 2026-11-30, so a sentence, the
    bare date, "as_at: 30 Nov 2026", "as_at 30 Nov 2026" and the form as JSON all give it, and the same date given twice
    counts once. An employee id, EMP- and four digits, narrows the watch to that employee. A message that names no date,
    as the clock's run does ("Watch permit expiries as at ."), gives the date empty: the system then reads the company
    date. Two different dates, or two employees, stop the run."""
    text = " ".join(str(message or "").split())
    dates = ["%s-%02d-%02d" % (year, MONTHS.index(month[:3].title()) + 1, int(day))
             for day, month, year in re.findall(DATE_IN_WORDS, text, re.I)]
    dates += ["%s-%s-%s" % found for found in re.findall(DATE_KEY, text)]
    dates = sorted(set(dates))
    people = sorted(set(re.findall(EMPLOYEE_ID, text)))
    if len(dates) > 1 or len(people) > 1:
        raise SystemExit("The message must name one date and at most one employee, and it names %s. %s"
                         % (", ".join(dates + people), NOTHING))
    return json.dumps({"as_at": dates[0] if dates else "", "employee_id": people[0] if people else ""})


def proposal_of(rows):
    """The proposal the permit rules give for these rows: expired, then renewal late, then cannot tell, then renewal
    due, then renewal applied, otherwise nothing expires."""
    marks = [r.get("standing") for r in rows]
    for mark, proposal in (("expired", PROPOSALS[1]), ("renewal late", PROPOSALS[2]), ("cannot tell", PROPOSALS[3]),
                           ("renewal due", PROPOSALS[4]), ("renewal applied", PROPOSALS[5])):
        if mark in marks:
            return proposal
    return PROPOSALS[0]


def records_of(row):
    """The permit ids a row names."""
    return re.findall(RECORD_ID, str(row.get("item") or ""))


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the date that was read. Returns the rows. A date before the company date, or a scope
    with no permit, stops the run with the system's sentence. Any fault stops the run before anything is saved. No date
    or day is worked out here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("as_at"):
        raise SystemExit("The date was not read. %s" % NOTHING)
    asked = _loaded(asked_for) if asked_for else {}
    if asked.get("as_at") and read["as_at"] != asked["as_at"]:
        raise SystemExit("The message names %s and the date that was read is %s. %s"
                         % (written_date(asked["as_at"]), written_date(read["as_at"]), NOTHING))
    if asked.get("employee_id") and read.get("employee_id") != asked["employee_id"]:
        raise SystemExit("The message names %s and the read is of %s. %s"
                         % (asked["employee_id"], read.get("employee_id") or "every employee", NOTHING))
    if not read.get("permits"):
        said = _plain(read.get("sentence")) or "The people system gave no permit for the date."
        raise SystemExit(said if "Nothing was" in said else "%s %s" % (said, NOTHING))
    added = read.get("added_by_the_company")
    rows = added.get("rows") if isinstance(added, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit("The system gave no rows for %s. %s" % (written_date(read["as_at"]), NOTHING))
    faults = []
    held = [r.get("id") for r in read["permits"] if isinstance(r, dict)]
    quiet = added.get("permits_taking_no_row") or []
    named = sorted(set(x for r in rows for x in records_of(r)))
    nothing = [r.get("standing") for r in rows] == ["none expiring"]
    if (nothing and sorted(records_of(rows[0])) != sorted(held)) or \
            (not nothing and (set(named) & set(quiet) or set(named) | set(quiet) != set(held))):
        faults.append("the rows and the permits taking no row are not each permit read once")
    withheld = sorted(r.get("id") for r in read["permits"] if isinstance(r, dict) and r.get("notes_withheld"))
    if sorted(x for r in rows if r.get("standing") == "personal data point" for x in records_of(r)) != withheld:
        faults.append("the personal data point rows do not match the permits whose notes are withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not records_of(row) or name.startswith("-"):
            faults.append("a row names no permit")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's watch from %s does not hang together: %s. %s"
                         % (written_date(read["as_at"]), "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the 90 days and the scope, the system's summary sentence, what the
    records show, the personal data points, and who decides."""
    emp = read.get("employee_from_the_register") or {}
    scope = ("%s, %s" % (_plain(emp.get("employee")), _plain(emp.get("title")))) if read.get("employee_id") \
        else "every employee with a work permit or visa"
    out = ["Watch from %s to %s, the 90th day; %s." % (written_date(read["as_at"]),
                                                      written_date(read.get("last_day_of_the_90_days")), scope),
           _plain(read["added_by_the_company"].get("summary"))]
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = ["%s %s" % (records_of(r)[0], _plain(r.get("rule"))) for r in rows if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "nothing expires in the 90 days"))
    points = [records_of(r)[0] for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("Personal data point: %s, a note withheld by the system and not used." % "; ".join(points))
    out.append("The HR officer starts each renewal and settles an expired permit's right to work with the line manager; "
               "the HR officer completes a record that cannot be told.")
    return out


def save_body(read, asked_for=""):
    """The body of save_permit_expiry_watch: the date, the employee when one was asked for, one row for each row the
    system gives, with its permit, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"as_at": read["as_at"], "employee_id": read.get("employee_id") or "",
            "rows": [{"permit": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    day = written_date(read["as_at"])
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the watches saved for the date before relying on any of them."
                             % (day, draft["version"]))
        return ("Saved: version %s of the permit expiry watch is saved as a draft. No renewal was applied for and no record "
                "was changed." % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the watch from %s was saved. No reply was written." % day)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every date, day and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["permit"], row["what_the_records_show"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                                     prints the body of the save
    # py step.py "Watch permit expiries as at 30 Nov 2026."    prints the date and the employee
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_the_date(" ".join(sys.argv[1:])))
