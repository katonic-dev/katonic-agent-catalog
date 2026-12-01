"""Refund Eligibility Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The support system's read gives every row of the refund check: the check, the rule, the
standing in the words of the marks and the system's sentence, the refund the rules give with the restocking charge, who
decides by the amount, and the proposal its rules give. The chat form's instructions tell the model to judge no row
again, to quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge. The
code here does the rest:

find_refund_id(message)        the one refund request id in the message
checked_rows(read, asked_for)  holds the system's rows to the request and to the rules' order, or stops
save_body(read, asked_for)     the body of save_refund_eligibility
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_refund_eligibility returns and saved what save_refund_eligibility returns. A function that cannot go
on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REFUND_ID = r"\bRFD-\d{4}\b"
AUTHOR = "Refund Eligibility Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("met", "not met", "within", "above the limit", "does not apply", "control point", "disagree", "rules silent")
CHECKS = (("Order and payment",), ("Window", "Warranty", "Window or warranty"), ("Made to order",), ("Quantity",),
          ("Amount",), ("Account",), ("Who decides",))   # the rows, in the order of RF-9; Account only where paid
MAY_BE_LEFT_OUT = ("Account",)
ORDER = ((("rules silent",), "for the refunds officer, the rules do not cover it"),
         (("disagree",), "for the refunds officer, the records disagree"),
         (("control point",), "for the refunds officer, a control point first"),
         (("not met",), "not eligible as asked: back to the adviser"),
         (("above the limit",), "for the customer service lead: above the officer's limit"))
OTHERWISE = "for the refunds officer: eligible as asked"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft refund check. For the refunds and credits officer. Not refunded."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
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


def money(currency, amount):
    return "%s {:,.2f}".format(amount) % currency


def find_refund_id(message):
    """The one refund request id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REFUND_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one refund request by its id, for example RFD-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def in_the_rules_order(names):
    """Whether the rows are the checks of CHECKS in that order, each once. Only an order the system does not hold gives the
    one row Order and payment; only an unpaid invoice leaves out the account."""
    if names == ["Order and payment"]:
        return True
    at = 0
    for slot in CHECKS:
        if at < len(names) and names[at] in slot:
            at += 1
        elif slot[0] not in MAY_BE_LEFT_OUT:
            return False
    return at == len(names)


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the refund request that was read. Returns the rows in the system's order. Any fault
    stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The refund request was not read. %s" % NOTHING)
    rid, added = read["id"], read["added_by_the_company"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the refund request that was read is %s. %s" % (asked_for, rid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for refund request %s. %s" % (rid, NOTHING))
    faults = []
    names = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if not in_the_rules_order(names):
        faults.append("the rows are not the order and payment, the window or warranty, made to order, the quantity, the "
                      "amount, the account and who decides, each once and in that order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    if faults:
        raise SystemExit("The system's refund check of %s does not hang together: %s. %s" % (rid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Refund request %s on %s; customer %s; %s; asked %s to the account ending %s."
           % (read["id"], read.get("order_id"), read.get("customer_id"), _plain(read.get("reason")),
              money(read.get("currency_asked") or "USD", read.get("amount_asked") or 0), read.get("refund_to_account_ending")),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The person the row Who decides names approves or refuses the refund in the finance system%s."
               % ((", after settling first: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_refund_eligibility: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal")] != [body[k] for k in ("rows", "proposal")]:
            raise SystemExit("The saved draft for refund request %s, version %s, does not hold the rows and the proposal that "
                             "were checked. No reply was written. Read the refund checks saved on the request before "
                             "relying on any of them." % (rid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The support system did not say that the refund check of %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the request."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the refund check is saved as a draft. Nothing was refunded "
                                        "or credited." % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names RFD-4601"   prints the refund request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_refund_id(" ".join(sys.argv[1:])))
