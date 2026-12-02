"""Credit Limit Review, the code steps of the workflow. Plain Python, standard library only.

The company's receivables system already does the whole of this job but the writing. One read of a customer's open
credit limit request gives the request, the customer, the credit record, the invoices, the orders and the payment
history, and under added_by_the_company one measure for each of the nine checks, in a fixed order, each with its rule,
its standing and a sentence, then the proposal the rules give. So code writes every row of the review and every line
of the summary from those fields and sentences, and the workflow has no model step.

find_customer_id(message)      the one customer id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the customer asked for and to the parts the review is written from
review_rows(case)              the nine rows of the table, in the system's order
save_body(case)                the fields of save_credit_limit_review: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_credit_limit_review returns and saved what save_credit_limit_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CUSTOMER_ID = r"\bCUS-\d{3,4}\b"
AUTHOR = "Credit Limit Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
ITEMS = ("Request", "Exposure", "Days sales outstanding", "Payment history", "Overdue", "Approver", "New customer",
         "Credit insurance", "Balance")
MARKS = ("met", "not met", "control point", "does not apply", "disagree", "rules silent")
PROPOSALS = (("rules silent", "for the credit controller, the rules do not cover it"),
             ("disagree", "for the credit controller, the records disagree"),
             ("control point", "for the credit controller, a control point first"),
             ("not met", "for the credit controller, rules not met to weigh"),
             (None, "for the credit controller, every rule met"))
READ_KEYS = ("id", "customer_id", "request_open", "customer", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "proposal_the_rules_give")
DECIDES = "The approver named on the request decides the limit after the credit controller has read the review."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text. An MCP tool's output can come as
    {"content": [{"type": "text", "text": "<the JSON answer>"}]}: the text is the value."""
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


def _cell(value):
    """A table cell: one plain line, "-" where it is empty, and never starting with a dash otherwise."""
    text = _plain(value)
    return text if text and not text.startswith("-") else (text.lstrip("- ") or "-")


def find_customer_id(message):
    """The one customer id the message names. The id is taken by one pattern from anywhere in the message, so the bare
    id, a sentence that holds it, "customer_id: CUS-601", "customer_id CUS-601" and the form as JSON text all give it.
    No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CUSTOMER_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one customer by its id, for example CUS-601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the customer's open request, held to the customer asked for and to the parts the review is written
    from. A customer with no open request stops the run with the system's own sentence."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("customer_id"):
        raise SystemExit("The read of the credit limit request did not come back as one customer's request. %s" % NOTHING)
    if asked_for and case["customer_id"] != asked_for:
        raise SystemExit("The message names %s and the customer that was read is %s. %s" % (asked_for, case["customer_id"], NOTHING))
    if case.get("request_open") is False:
        raise SystemExit("%s %s" % (_plain(case.get("sentence") or "No credit limit request is open for %s." % case["customer_id"]), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["customer_id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    if [m.get("item") for m in measures] != list(ITEMS):
        raise SystemExit("The read of %s gives the checks %s, not the nine checks in the system's order. %s"
                         % (case["customer_id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the check %s without a standing in the system's words, a rule and a "
                             "sentence. %s" % (case["customer_id"], m["item"], NOTHING))
    if worked["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["customer_id"], worked["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def review_rows(case):
    """One row for each check, in the system's order: the check, the system's sentence whole, the rule and the standing."""
    return [{"check": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m["rule"]),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    measures = case["added_by_the_company"]["rule_measures"]
    customer = case["customer"]
    request = measures[0]
    lines = ["%s, %s %s, %s, %s: %s" % (case["id"], case["customer_id"], customer.get("name", ""), customer.get("buys_from", ""),
                                         customer.get("terms", ""), request["sentence"])]
    shown = [m for m in measures if m["standing"] in ("not met", "disagree", "rules silent")]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        # The request's sentence is the first line already: its row is named, and its sentence is not given twice.
        lines.append(" ".join("%s %s (%s)%s" % (m["item"], m["standing"], m["rule"], "." if m is request else ": " + m["sentence"])
                              for m in shown))
    else:
        lines.append("Every %scheck is met or does not apply." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s (%s) on %s: %s" % (m["item"], m["rule"], case["id"], m["sentence"]) for m in points))
    settle = ["%s (%s), %s" % (m["item"], m["rule"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                                else "which the rules do not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the credit controller: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_credit_limit_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"customer_id": case["customer_id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The receivables system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("customer_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the request before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the credit limit review is saved as a draft. No limit was set or changed." % draft["version"],
        "", "Draft credit limit review. For the credit controller. Not issued.", "",
        "| # | Check | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["check"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names CUS-601"     prints the customer id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_customer_id(" ".join(sys.argv[1:])))
