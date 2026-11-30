"""Credit Limit Review, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The receivables system's read of a customer's open credit limit request gives every
row of the review: the check, the rule, the standing in the words of the marks and the system's sentence, and then the
proposal its rules give. The agent's instructions tell the model to judge no row again, to quote each sentence in full
and to give the system's proposal. So nothing is left for a model to judge, and code does the whole job:

find_customer_id(message)      the one customer id in the message or the form's field
checked_rows(read, asked_for)  holds the system's nine rows to the rules' order, or stops
save_body(read, asked_for)     the body of save_credit_limit_review
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_credit_limit_review returns and saved what save_credit_limit_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CUSTOMER_ID = r"\bCUS-\d{3}\b"
AUTHOR = "Credit Limit Review (workflow)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("met", "not met", "control point", "does not apply", "disagree", "rules silent")
ITEMS = ("Request", "Exposure", "Days sales outstanding", "Payment history", "Overdue", "Approver", "New customer",
         "Credit insurance", "Balance")
ORDER = ((("rules silent",), "for the credit controller, the rules do not cover it"),
         (("disagree",), "for the credit controller, the records disagree"),
         (("control point",), "for the credit controller, a control point first"),
         (("not met",), "for the credit controller, rules not met to weigh"))
OTHERWISE = "for the credit controller, every rule met"
TO_WEIGH = ("not met", "disagree", "rules silent")   # rows the summary gives with their fact
SETTLE = ("disagree", "rules silent")                # marks a person settles before deciding
HEADING = "Draft credit limit review. For the credit controller. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_customer_id(message):
    """The one customer id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CUSTOMER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one customer by its id, for example CUS-601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(rows):
    """The proposal the rules give for these rows: the first group in ORDER that is among the marks, otherwise every rule met."""
    marks = [r["standing"] for r in rows]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the request that was read. Returns the nine rows in the rules' order. A customer with no
    open request stops with the system's sentence. Any fault stops the run before anything is saved. No figure is worked
    out here and no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if isinstance(read, dict) and read.get("request_open") is False:
        raise SystemExit("%s %s" % (_plain(read.get("sentence")) or "No credit limit request is open.", NOTHING))
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The credit limit request was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    customer = read.get("customer") if isinstance(read.get("customer"), dict) else {}
    if asked_for and read.get("customer_id") != asked_for:
        raise SystemExit("The message names %s and the request that was read is for %s. %s" % (asked_for, read.get("customer_id"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or customer.get("id") != read.get("customer_id"):
        raise SystemExit("The system gave no rows or no customer for request %s. %s" % (rid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if tuple(got) != ITEMS:
        faults.append("the rows are not %s, in that order" % "; ".join(ITEMS))
    for row in rows:
        if not isinstance(row, dict):
            faults.append("a row is not a record")
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
    if not faults and added.get("proposal_the_rules_give") != proposal_of(rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(rows)))
    if faults:
        raise SystemExit("The system's review of request %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def _control_name(read, row):
    """How the summary names a control point: by the record that holds it."""
    if row["item"] == "Approver":
        return "the approver named on %s (%s)" % (read["id"], read.get("approver_id"))
    return row["item"]


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, what the records show, the control points, who decides."""
    customer = read["customer"]
    out = ["Credit limit request %s, %s %s, %s, %s. %s"
           % (read["id"], customer["id"], customer.get("name"), customer.get("buys_from"), customer.get("terms"), _plain(rows[0]["sentence"]))]
    weigh = ["%s, %s: %s" % (r["item"], r["standing"], _plain(r["sentence"])) for r in rows if r["standing"] in TO_WEIGH]
    if weigh:
        out.append("What the records show: " + " ".join(weigh))
    elif any(r["standing"] == "control point" for r in rows):
        out.append("What the records show: every other check is met or does not apply.")
    else:
        out.append("What the records show: every rule is met or does not apply.")
    control = [_control_name(read, r) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The approver named on the request decides the limit after the credit controller has read the review%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_credit_limit_review: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for request %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved on the customer's open request before relying on any of them."
                             % (rid, draft["version"]))
        return "Saved: version %s of the credit limit review is saved as a draft. No limit was set or changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The receivables system did not say that the review of request %s was saved. No reply was written." % rid)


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
    # python step.py "a message that names CUS-601"    prints the customer id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_customer_id(" ".join(sys.argv[1:])))
