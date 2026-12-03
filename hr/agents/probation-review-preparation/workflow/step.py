"""Probation Review Preparation, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a probation review gives every row of the preparation: PB-1 to
PB-7 with the item, the rule, the standing in the words of the marks and the system's sentence, then a fairness point
row for each check-in that cites a day of approved leave and a personal data point row for a withheld note, and the
proposal its rules give. The objectives and the check-ins carry the line manager's ratings in the line manager's words,
and the system gives them as recorded: no row is weighed and no overall rating is made. Nothing is left for a model to
judge. The code here does the rest:

find_review_id(message)                 the one review id in the message, or an empty text where it names none
choose_review(named, due)               the review to prepare: the one named, or the first the list of reviews due gives
checked_rows(read, asked_for)           holds the system's rows to the review and to the rules' order, or stops
save_body(read, asked_for, due, named)  the body of save_probation_review_prep
render_reply(read, saved, due, named)   the reply, in the shape ../instructions.md sets

due is what list_probation_reviews_due returns, read is what get_probation_review_prep returns and saved what
save_probation_review_prep returns. named is what find_review_id gave. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REVIEW_ID = r"\bPRB-\d{4}\b"
AUTHOR = "Probation Review Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("worked out", "met", "not met", "booked", "not booked", "overdue", "approved leave", "not approved",
         "no absence", "extension used", "no extension", "disagree", "rules silent", "fairness point",
         "personal data point")
RULES = ("PB-1", "PB-2", "PB-3", "PB-4", "PB-5", "PB-6", "PB-7")   # one row each, in this order, before any other row
TO_COMPLETE = ("PB-3", "PB-4", "PB-5")                             # a rule not met here is a point to complete
PROPOSALS = ("for the line manager, ready for the review", "for the line manager, points to complete before the review",
             "for the line manager, the review is overdue", "for the line manager, the records disagree",
             "for the line manager, the rules do not cover it")
NAMED_IN_THE_SUMMARY = ("not met", "not booked", "overdue", "disagree", "rules silent")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft probation review preparation. For the line manager. Not issued."
COLUMNS = "| # | Point | What the records show | Rule | Mark |"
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


def find_review_id(message):
    """The one probation review id the message names, or an empty text where it names none, as the clock's run does
    ("Prepare probation review ."). It is taken by one pattern from anywhere in the message, so the bare id, a sentence
    that holds it, "review_id: PRB-5701" and the form as JSON all give it. Two different ids stop the run."""
    found = sorted(set(re.findall(REVIEW_ID, message or "")))
    if len(found) > 1:
        raise SystemExit("The message must name one probation review at most, and it names %s. %s" % (", ".join(found), NOTHING))
    return found[0] if found else ""


def choose_review(named, due):
    """The review to prepare: the one the message names, or else the first the list of reviews due gives. An empty list
    stops the run with the system's sentence."""
    if named:
        return named
    due = _loaded(due)
    items = due.get("items") if isinstance(due, dict) else None
    if not isinstance(items, list):
        raise SystemExit("The list of probation reviews due was not read. %s" % NOTHING)
    if not items:
        raise SystemExit("%s %s" % (_plain(due.get("sentence")), NOTHING))
    return items[0]["id"]


def proposal_of(rows):
    """The proposal the probation rules give for these rows: rules silent, then disagree, then overdue, then a meeting
    not booked or PB-3, PB-4 or PB-5 not met, otherwise ready for the review. A fairness point changes nothing."""
    marks = [r.get("standing") for r in rows]
    if "rules silent" in marks:
        return PROPOSALS[4]
    if "disagree" in marks:
        return PROPOSALS[3]
    if "overdue" in marks:
        return PROPOSALS[2]
    if "not booked" in marks or any(r.get("rule") in TO_COMPLETE and r.get("standing") == "not met" for r in rows[:len(RULES)]):
        return PROPOSALS[1]
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the review that was read. Returns the rows: PB-1 to PB-7 in order, then the fairness
    points, then the withheld note. Any fault stops the run before anything is saved. No date is worked out here, no
    rating is weighed and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The probation review was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    if asked_for and rid != asked_for:
        raise SystemExit("The review to prepare is %s and the review that was read is %s. %s" % (asked_for, rid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) or not isinstance(read.get("employee"), dict):
        raise SystemExit("The system gave no rows or no employee for review %s. %s" % (rid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES) or not all(str(r.get("item")).startswith("PB-") for r in rows[:len(RULES)]):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    kinds = [r.get("standing") for r in rows[len(RULES):]]
    if kinds != sorted(kinds, key=lambda k: k != "fairness point") or not set(kinds) <= {"fairness point", "personal data point"} \
            or kinds.count("personal data point") > 1:
        faults.append("after PB-7 there is a row that is not a fairness point or the one withheld note")
    if ("personal data point" in kinds) != bool(read.get("notes_withheld")):
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "fairness point" and "rating stands as recorded" not in str(row.get("sentence")):
            faults.append("the fairness point row %s does not say that the rating stands as recorded" % name)
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's preparation of review %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows, due=None, named=""):
    """The lines of the summary above the Saved line: the list the review was taken from where no review was named, the
    review, what the records show, the fairness points and the withheld note, and who decides."""
    out = []
    due = _loaded(due) if due else None
    if not named and isinstance(due, dict) and due.get("items"):
        others = [x["id"] for x in due["items"] if x["id"] != read["id"]]
        out.append("%s The first review it lists, %s, is prepared%s." % (_plain(due.get("sentence")), read["id"],
                                                                        ("; not prepared in this run: " + ", ".join(others)) if others else ""))
    emp, added = read["employee"], read["added_by_the_company"]
    dates = [d for d in added.get("dates_by_each_record") or [] if isinstance(d, dict)]
    if len(dates) > 1:
        review_by = "; ".join("%s by %s" % (written_date(d.get("review_by")), _plain(d.get("record"))) for d in dates)
    else:
        review_by = written_date(dates[0].get("review_by")) if dates else "not given"
    out.append("Probation review %s: %s, %s, %s, start %s, line manager %s, review by %s."
               % (read["id"], _plain(emp.get("employee")), _plain(emp.get("title")), _plain(emp.get("grade")),
                  written_date(emp.get("start_date")), _plain(emp.get("line_manager")), review_by))
    found = []
    for mark in NAMED_IN_THE_SUMMARY:
        items = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every rule is met or booked"))
    points = ["Fairness point: %s" % _plain(r["item"]) for r in rows if r["standing"] == "fairness point"]
    points += ["Personal data point: a note on the review withheld by the system and not used"
               for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("%s. The record only; every rating stands as recorded." % "; ".join(points))
    out.append("The line manager decides the outcome of the probation, and the HR business partner agrees any extension.")
    return out


def save_body(read, asked_for="", due=None, named=""):
    """The body of save_probation_review_prep: one row for each row the system gives, with its point, sentence, rule and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"point": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r.get("rule")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows, due, named)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for review %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the preparations saved on the review before relying on any of them."
                             % (rid, draft["version"]))
        return ("Saved: version %s of the probation review preparation is saved as a draft. No outcome and no extension was recorded."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the preparation of review %s was saved. No reply was written." % rid)


def render_reply(read, saved, due=None, named=""):
    """The reply in the shape ../instructions.md sets. Every date and sentence is the system's, from the reads."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read, "", due, named)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows, due, named) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["point"], row["what_the_records_show"], row["rule"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                          prints the body of the save
    # py step.py "a message that names PRB-5701"    prints the review id, or nothing where the message names none
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_review_id(" ".join(sys.argv[1:])))
