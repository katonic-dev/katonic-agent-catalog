"""Expense Claim Review, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The payables system's read of an expense claim gives every row of the review: each line,
each day with meals, the approver and the split check, each with its rule, its standing in the words of the marks and
the system's sentence, and then the proposal its rules give. The agent's instructions tell the model to judge no row
again, to quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and
code does the whole job:

find_claim_id(message)         the one expense claim id in the message or the form's field
checked_rows(read, asked_for)  holds the system's rows to the claim and to the rules' order, or stops
save_body(read, asked_for)     the body of save_expense_claim_review
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_expense_claim_review returns and saved what save_expense_claim_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CLAIM_ID = r"\bEXP-\d{4}\b"
AUTHOR = "Expense Claim Review (workflow)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("within policy", "over the limit", "receipt missing", "late", "met", "not met", "nothing found", "control point",
         "disagree", "rules silent")
ORDER = ((("rules silent",), "for the expenses team lead, the policy does not cover it"),
         (("disagree",), "for the expenses team lead, the records disagree"),
         (("control point",), "for the expenses team lead, a control point first"),
         (("over the limit", "receipt missing", "late", "not met"), "back to the claimant for receipts or corrections"))
OTHERWISE = "for the expenses team lead, within policy"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft expense claim review. For the expenses team lead. Not issued."
COLUMNS = "| # | Line or check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_claim_id(message):
    """The one expense claim id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one expense claim by its id, for example EXP-7501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def expected_items(read):
    """The rows the rules give for this claim, in their order: each line by its number and category, then the meals of
    each day the system adds up, then the approver, then the split check."""
    added = read["added_by_the_company"]
    lines = ["Line %s, %s" % (ln.get("line"), ln.get("category")) for ln in read.get("lines") or [] if isinstance(ln, dict)]
    meals = ["Meals of %s" % m.get("day_written_out") for m in added.get("meals_by_day") or [] if isinstance(m, dict)]
    return lines + meals + ["Approver", "Split check"]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group in ORDER that is among the marks, otherwise within
    policy."""
    marks = [r["standing"] for r in rows]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the claim that was read. Returns the rows, one for each measure in the rules' order. Any
    fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The expense claim was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the claim that was read is %s. %s" % (asked_for, cid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not isinstance(added.get("claimant"), dict):
        raise SystemExit("The system gave no rows for expense claim %s. %s" % (cid, NOTHING))
    faults = []
    want = expected_items(read)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != want:
        faults.append("the rows are not %s, in that order" % "; ".join(want))
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if name.startswith("-"):
            faults.append("a row has no name")
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's review of expense claim %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def _control_name(read, row):
    """How the summary names a control point: by the records that hold it."""
    added = read["added_by_the_company"]
    if row["item"] == "Approver":
        return "the approver named on %s, %s, and the manager in the register, %s" % (
            read["id"], added.get("approver"), added["claimant"].get("manager"))
    if row["item"] == "Split check":
        others = [o.get("id") for o in added.get("other_claims_submitted_the_same_day") or [] if isinstance(o, dict)]
        return "the claims %s, submitted the same day" % ", ".join(sorted([read["id"]] + others))
    return row["item"]


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the claim, the rows by mark, the control points, who decides."""
    added, who = read["added_by_the_company"], read["added_by_the_company"]["claimant"]
    out = ["Expense claim %s from %s %s, %s, grade %s, submitted %s, approver named %s, claim total %s."
           % (read["id"], who.get("id"), who.get("name"), who.get("title"), who.get("grade"), added.get("submitted_at_written_out"),
              added.get("approver"), added.get("claim_total_written_out")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_control_name(read, r) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The claimant's manager approves a claim and the expenses team lead decides on the review%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_expense_claim_review: one row for each row the system gives, with its item, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"line_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for expense claim %s, version %s, does not hold the rows and the proposal that were "
                             "checked. No reply was written. Read the reviews saved on the claim before relying on any of them."
                             % (cid, draft["version"]))
        return "Saved: version %s of the expense claim review is saved as a draft. Nothing was approved or paid." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The payables system did not say that the review of expense claim %s was saved. No reply was written." % cid)


def render_reply(read, saved):
    """The reply in the shape the agent's instructions set. Every figure and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                          prints the body of the save
    # python step.py "a message that names EXP-7501"    prints the claim id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_claim_id(" ".join(sys.argv[1:])))
