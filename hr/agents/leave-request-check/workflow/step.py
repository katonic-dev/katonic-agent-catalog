"""Leave Request Check, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The people system's read of a leave request gives every row of the check: LR-1 to LR-8 with
the item, the rule, the standing in the words of the marks, the system's sentence and its source, then a personal data
point row for a withheld note, and the proposal its rules give. Evidence is given only as its category, and a note
marked as holding personal details never leaves the system. Nothing is left for a model to judge. The code here does
the rest:

find_leave_id(message)         the one leave request id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the request and to the rules' order, or stops
save_body(read, asked_for)     the body of save_leave_request_check
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_leave_request_check returns and saved what save_leave_request_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

LEAVE_ID = r"\bLV-\d{4}\b"
AUTHOR = "Leave Request Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "personal data point")
RULES = ("LR-1", "LR-2", "LR-3", "LR-4", "LR-5", "LR-6", "LR-7", "LR-8")   # one row each, in this order, before any other row
EVIDENCE = "LR-5"                                                          # the one rule whose miss goes back to the employee
PROPOSALS = ("for the line manager, every rule met", "back to the employee for the evidence the leave type asks",
             "for the line manager, a rule not met", "for the line manager, the records disagree",
             "for the line manager, the rules do not cover it")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft leave request check. For the line manager. Not issued."
COLUMNS = "| # | Rule | What the request shows | Source | Mark |"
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


def find_leave_id(message):
    """The one leave request id the message names. It is taken by one pattern from anywhere in the message, so the bare
    id, a sentence that holds it, "leave_id: LV-5501" and the form as JSON all give it. No id, or two different ids,
    stops the run."""
    found = sorted(set(re.findall(LEAVE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one leave request by its id, for example LV-5501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the leave rules give for these rows: rules silent, then disagree, then a rule other than the evidence
    rule not met, then the evidence rule not met, otherwise every rule met."""
    marks = [r.get("standing") for r in rows]
    not_met = [r.get("rule") for r in rows if r.get("standing") == "not met"]
    if "rules silent" in marks:
        return PROPOSALS[4]
    if "disagree" in marks:
        return PROPOSALS[3]
    if any(rule != EVIDENCE for rule in not_met):
        return PROPOSALS[2]
    if not_met:
        return PROPOSALS[1]
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the leave request that was read. Returns the rows: LR-1 to LR-8 in order, then the
    withheld note. Any fault stops the run before anything is saved. No figure is worked out here and no row is judged
    again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The leave request was not read. %s" % NOTHING)
    lid, added = read["id"], read["added_by_the_company"]
    if asked_for and lid != asked_for:
        raise SystemExit("The message names %s and the leave request that was read is %s. %s" % (asked_for, lid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) \
            or not isinstance(read.get("employee_from_the_register"), dict):
        raise SystemExit("The system gave no rows or no employee for leave request %s. %s" % (lid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    after = rows[len(RULES):]
    if [r.get("standing") for r in after] not in ([], ["personal data point"]):
        faults.append("after LR-8 there is a row that is not the one withheld note")
    if bool(after) != bool(read.get("notes_withheld")):
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's check of leave request %s does not hang together: %s. %s" % (lid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, what the records show, the withheld note, and who
    decides."""
    emp = read["employee_from_the_register"]
    out = ["Leave request %s: %s, %s, %s, %s, %s to %s, submitted %s, approver named %s."
           % (read["id"], _plain(emp.get("employee")), _plain(emp.get("title")), _plain(emp.get("grade")), _plain(read.get("leave_type")),
              written_date(read.get("first_day")), written_date(read.get("last_day")), written_date(read.get("submitted_at")),
              _plain(read.get("approver_named_id")))]
    found = []
    for mark in ("not met", "disagree", "rules silent"):
        items = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every rule is met or does not apply"))
    if any(r["standing"] == "personal data point" for r in rows):
        out.append("Personal data point: a note on the request withheld by the system and not used.")
    out.append("The line manager, or the approver a block list names, decides on the leave; the employee changes the request "
               "or supplies what it lacks.")
    return out


def save_body(read, asked_for=""):
    """The body of save_leave_request_check: one row for each row the system gives, with its rule, sentence, source and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"rule": _plain(r["item"]), "what_the_request_shows": _plain(r["sentence"]),
                      "source": _plain(r.get("source")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    lid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for leave request %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the checks saved on the leave request before relying on any of them."
                             % (lid, draft["version"]))
        return "Saved: version %s of the leave request check is saved as a draft. No leave was approved or changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The people system did not say that the check of leave request %s was saved. No reply was written." % lid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["rule"], row["what_the_request_shows"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                        prints the body of the save
    # py step.py "a message that names LV-5501"   prints the leave request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_leave_id(" ".join(sys.argv[1:])))
