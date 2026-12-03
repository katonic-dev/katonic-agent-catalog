"""Payroll Change Review, the code steps of the workflow. Plain Python, standard library only.

There is no model step. The payroll system's read of a payroll change gives every row of the review: PC-1 to PC-7 with
the item, the rule, the standing in the words of the marks, the system's sentence and its source, then a control point
row when the approver named is the employee changed or the submitter, a personal data point row for a withheld note,
and the proposal its rules give. A personal reason is given only as its category, and a note marked as holding
personal details never leaves the system. Nothing is left for a model to judge. The code here does the rest:

find_change_id(message)        the one payroll change id in the message, in any shape the platform sends it
checked_rows(read, asked_for)  holds the system's rows to the change and to the rules' order, or stops
save_body(read, asked_for)     the body of save_payroll_change_review
render_reply(read, saved)      the reply, in the shape ../instructions.md sets

read is what get_payroll_change_review returns and saved what save_payroll_change_review returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CHANGE_ID = r"\bPCH-\d{4}\b"
AUTHOR = "Payroll Change Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "control point", "personal data point")
RULES = ("PC-1", "PC-2", "PC-3", "PC-4", "PC-5", "PC-6", "PC-7")   # one row each, in this order, before any other row
CORE = ("PC-1", "PC-4", "PC-5")                                    # a rule not met here is for the payroll officer
PROPOSALS = ("for the payroll officer, ready for the payroll", "back to the submitter to correct the change",
             "for the payroll officer, a rule not met", "for the payroll officer, the records disagree",
             "for the payroll officer, the rules do not cover it")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
HEADING = "Draft payroll change review. For the payroll officer. Not issued."
COLUMNS = "| # | Rule | What the change shows | Source | Mark |"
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


def money(amount):
    """An amount as the system's sentences write it: 57600.0 as 57,600.00."""
    return "{:,.2f}".format(float(amount))


def find_change_id(message):
    """The one payroll change id the message names. It is taken by one pattern from anywhere in the message, so the bare
    id, a sentence that holds it, "change_id: PCH-6101" and the form as JSON all give it. No id, or two different ids,
    stops the run."""
    found = sorted(set(re.findall(CHANGE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one payroll change by its id, for example PCH-6101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the payroll rules give for these rows: rules silent, then disagree, then PC-1, PC-4 or PC-5 not met,
    then another rule not met, otherwise ready for the payroll."""
    marks = [r.get("standing") for r in rows]
    not_met = [r.get("rule") for r in rows if r.get("standing") == "not met"]
    if "rules silent" in marks:
        return PROPOSALS[4]
    if "disagree" in marks:
        return PROPOSALS[3]
    if any(rule in CORE for rule in not_met):
        return PROPOSALS[2]
    if not_met:
        return PROPOSALS[1]
    return PROPOSALS[0]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the payroll change that was read. Returns the rows: PC-1 to PC-7 in order, then the
    control point, then the withheld note. Any fault stops the run before anything is saved. No figure is worked out
    here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The payroll change was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the payroll change that was read is %s. %s" % (asked_for, cid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows) \
            or not isinstance(read.get("employee_from_the_register"), dict):
        raise SystemExit("The system gave no rows or no employee for payroll change %s. %s" % (cid, NOTHING))
    faults = []
    if [r.get("rule") for r in rows[:len(RULES)]] != list(RULES):
        faults.append("the rows do not start with %s in that order" % ", ".join(RULES))
    after = [r.get("standing") for r in rows[len(RULES):]]
    if after not in ([], ["control point"], ["personal data point"], ["control point", "personal data point"]):
        faults.append("after PC-7 there is a row that is not the one control point or the one withheld note")
    standing = {r.get("rule"): r.get("standing") for r in rows[:len(RULES)]}
    if ("control point" in after) != (standing.get("PC-5") == "not met"):
        faults.append("PC-5 is %s and the read holds %s control point" % (standing.get("PC-5"), "a" if "control point" in after else "no"))
    if ("personal data point" in after) != bool(read.get("notes_withheld")):
        faults.append("the withheld note row does not match the count of notes withheld")
    for row in rows:
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")):
            faults.append("the row %s has no sentence" % name)
        if not _plain(row.get("item")) or name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "control point" and "No motive is named" not in str(row.get("sentence")):
            faults.append("the control point row does not say that it names no motive")
    if added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the rows give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's review of payroll change %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the change, what the records show, the control point and the
    withheld note, and who decides."""
    emp = read["employee_from_the_register"]
    effective = ("effective %s" % written_date(read["effective_date"])) if read.get("effective_date") else "no effective date given"
    out = ["Payroll change %s: %s, %s, %s, %s from %s to %s (%s), %s, received %s, submitted by %s, approver named %s."
           % (read["id"], _plain(emp.get("employee")), _plain(emp.get("title")), _plain(emp.get("grade")), _plain(read.get("component")),
              money(read.get("old_amount") or 0), money(read.get("new_amount") or 0), _plain(read.get("amount_basis")), effective,
              written_date(read.get("received_at")), _plain(read.get("submitter")), _plain(read.get("approver")))]
    found = []
    for mark in ("not met", "disagree", "rules silent"):
        items = [_plain(r["item"]) for r in rows[:len(RULES)] if r["standing"] == mark]
        if items:
            found.append("%s: %s" % (mark[0].upper() + mark[1:], "; ".join(items)))
    out.append("What the records show: %s." % (". ".join(found) + ", each with the system's sentence in its row" if found
                                               else "every rule is met or does not apply"))
    points = ["Control point: %s, as %s shows it" % (_plain(r["item"]).lower(), _plain(r.get("source")) or "the record")
              for r in rows if r["standing"] == "control point"]
    points += ["Personal data point: a note on the change withheld by the system and not used"
               for r in rows if r["standing"] == "personal data point"]
    if points:
        out.append("%s. The record only, and no person is accused." % "; ".join(points))
    out.append("The payroll officer reads the review and applies the change; the approver named approves it; the submitter "
               "corrects anything that needs correcting.")
    return out


def save_body(read, asked_for=""):
    """The body of save_payroll_change_review: one row for each row the system gives, with its rule, sentence, source
    and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"rule": _plain(r["item"]), "what_the_change_shows": _plain(r["sentence"]),
                      "source": _plain(r.get("source")) or "-", "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for payroll change %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved on the payroll change before relying on any of them."
                             % (cid, draft["version"]))
        return "Saved: version %s of the payroll change review is saved as a draft. No pay was approved, applied or changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The payroll system did not say that the review of payroll change %s was saved. No reply was written." % cid)


def render_reply(read, saved):
    """The reply in the shape ../instructions.md sets. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, row["rule"], row["what_the_change_shows"], row["source"], row["mark"])
            for n, row in enumerate(body["rows"], start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py read.json                         prints the body of the save
    # py step.py "a message that names PCH-6101"   prints the payroll change id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_change_id(" ".join(sys.argv[1:])))
