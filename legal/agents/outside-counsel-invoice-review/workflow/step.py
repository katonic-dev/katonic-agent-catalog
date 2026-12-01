"""Outside Counsel Invoice Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the review: the check, the rule, the standing in
the words of the marks and the system's sentence with every rate, hour and amount, then the amount the rules give (each
way where the stated total and the entries differ) and the proposal its rules give. The chat form's instructions tell the
model to judge no row again, to quote each sentence in full and to give the system's proposal. So nothing is left for a
model to judge. The code here does the rest:

find_invoice_id(message)       the one law firm invoice id in the message
checked_rows(read, asked_for)  holds the system's rows to the invoice and to the order of the billing guidelines, or stops
save_body(read, asked_for)     the body of save_counsel_invoice_review
render_reply(read, saved)      the reply, in the shape the chat form's instructions set
approval_body(read, saved)     the body of record_invoice_approval for the step after the responsible lawyer's approval,
                               or a stop

read is what get_counsel_invoice_review returns and saved what save_counsel_invoice_review returns. A function that
cannot go on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

INVOICE_ID = r"\bOCI-\d{4}\b"
AUTHOR = "Outside Counsel Invoice Review (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("within", "over the rate", "over the daily limit", "not chargeable", "needs approval", "over the cap", "as invoiced",
         "reduced", "nothing found", "control point", "disagree", "rules silent")
# The rows in the order of the table: (the check, or the start of the check, then the marks that row may carry).
CHECKS = (("Rates", ("within", "over the rate")),
          ("Daily hours", ("within", "over the daily limit")),
          ("Not chargeable", ("nothing found", "not chargeable")),
          ("Expenses", ("within", "nothing found", "needs approval")),
          ("Fees against the cap", ("within", "over the cap")),
          ("Invoice total", ("within", "disagree")))
DUPLICATES = ("Possible duplicates", ("nothing found",))
DUPLICATE = ("Possible duplicate, ", ("control point",))
OUTSIDE = ("Outside the guidelines", ("nothing found",))
OUTSIDE_ONE = ("Outside the guidelines, ", ("rules silent",))
AMOUNT = ("Amount the rules give", ("as invoiced", "reduced", "disagree"))
REDUCING = ("over the rate", "over the daily limit", "not chargeable", "needs approval")
ORDER = ((("rules silent",), "for the responsible lawyer, the rules do not cover it"),
         (("disagree",), "for the responsible lawyer, the records disagree"),
         (("control point",), "for the responsible lawyer, a control point first"),
         (("over the cap",), "for the responsible lawyer, above the agreed cap"),
         (REDUCING, "for the responsible lawyer, approve with reductions"))
OTHERWISE = "for the responsible lawyer, approve as invoiced"
APPROVING = ("for the responsible lawyer, approve as invoiced", "for the responsible lawyer, approve with reductions")
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft invoice review. For the responsible lawyer. Not approved."
COLUMNS = "| # | Check | What the invoice shows | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
LAWYER = re.compile(r"^EMP-\d{4}$")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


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


def _day(iso):
    """A date the system stores as 2026-11-25, written 25 Nov 2026."""
    y, m, d = str(iso)[:10].split("-")
    return "%d %s %s" % (int(d), MONTHS[int(m) - 1], y)


def usd(amount):
    return "USD {:,.2f}".format(amount)


def find_invoice_id(message):
    """The one invoice id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INVOICE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one law firm invoice by its id, for example OCI-4601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def _shape(item):
    """Which row of the table a check is, with the marks it may carry."""
    for name, marks in CHECKS + (DUPLICATES, OUTSIDE, AMOUNT):
        if item == name:
            return name, marks
    for start, marks in (DUPLICATE, OUTSIDE_ONE):
        if item.startswith(start) and len(item) > len(start):
            return start, marks
    return None, ()


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the invoice that was read. Returns the rows in the system's order. Any fault stops the run
    before anything is saved. No rate, hour or amount is worked out here and no row is judged again: the code only checks
    that the read hangs together, row by row, with the amount the rules give and with the proposal."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The law firm invoice was not read. %s" % NOTHING)
    oid, added = read["id"], read["added_by_the_company"]
    if asked_for and oid != asked_for:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked_for, oid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for invoice %s. %s" % (oid, NOTHING))
    faults = []
    kinds = [_shape(_plain(r.get("item")))[0] if isinstance(r, dict) else None for r in rows]
    shape = [name for name, _ in CHECKS] + ([DUPLICATE[0]] * kinds.count(DUPLICATE[0]) or [DUPLICATES[0]]) + \
        ([OUTSIDE_ONE[0]] * kinds.count(OUTSIDE_ONE[0]) or [OUTSIDE[0]]) + [AMOUNT[0]]
    if kinds != shape:
        faults.append("the rows are not the rates, the daily hours, the charges not chargeable, the expenses, the fees "
                      "against the cap, the invoice total, the possible duplicates, the charges outside the guidelines and "
                      "the amount the rules give, in that order")
    for row, kind in zip(rows, kinds):
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        elif kind and row.get("standing") not in _shape(name)[1]:
            faults.append('the row %s has the standing "%s", which that row cannot have' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    charges = [OUTSIDE_ONE[0] + _plain(x.get("kind")) for x in read.get("charges") or [] if isinstance(x, dict)]
    if charges != [_plain(r.get("item")) for r, k in zip(rows, kinds) if k == OUTSIDE_ONE[0] and isinstance(r, dict)]:
        faults.append("the charges the invoice holds outside its entries and expenses are not the ones the rows name")
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    by_kind = dict(zip(kinds, marks))
    amount = added.get("amount_the_rules_give")
    if (by_kind.get("Invoice total") == "disagree") != (by_kind.get(AMOUNT[0]) == "disagree") or \
            (by_kind.get(AMOUNT[0]) == "disagree") != (amount is None):
        faults.append("the invoice total, the amount the rules give and its figure do not agree on whether the records differ")
    elif amount is not None and by_kind.get(AMOUNT[0]) in AMOUNT[1]:
        if (by_kind.get(AMOUNT[0]) == "reduced") != any(m in REDUCING for m in marks):
            faults.append("the amount the rules give is marked %s and the rows %s a reduction"
                          % (by_kind.get(AMOUNT[0]), "hold no" if by_kind.get(AMOUNT[0]) == "reduced" else "hold"))
        if not _plain(rows[-1].get("sentence")).startswith(usd(amount)):
            faults.append("the amount the rules give, %s, is not the figure its row gives" % usd(amount))
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    if faults:
        raise SystemExit("The system's review of invoice %s does not hang together: %s. %s" % (oid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the invoice, the rows by mark, the control points, and the approval or
    what to settle first."""
    added = read["added_by_the_company"]
    out = ["Invoice %s, %s of %s, from %s on %s, %s, under %s; the stated total %s; responsible lawyer %s."
           % (read["id"], _plain(read.get("invoice_number")), _day(read.get("date")), _plain(read.get("firm")),
              read.get("matter_id"), _plain(read.get("matter_title")), read.get("engagement_id"), usd(read.get("stated_total") or 0),
              _plain(read.get("responsible_lawyer"))),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    if added.get("proposal_the_rules_give") in APPROVING:
        out.append("The amount the rules give, %s, waits for the responsible lawyer to approve at the approval step; only then "
                   "is it recorded as approved for payment, and finance pays it." % usd(added["amount_the_rules_give"]))
    else:
        settle = [r["item"] for r in rows if r["standing"] in SETTLE]
        out.append("Nothing goes to the approval step%s. The responsible lawyer decides."
                   % ((", to settle first: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_counsel_invoice_review: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_invoice_shows": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    oid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal")] != [body[k] for k in ("rows", "proposal")]:
            raise SystemExit("The saved draft for invoice %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the invoice reviews saved on the invoice before relying on any of "
                             "them." % (oid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The legal system did not say that the review of invoice %s was saved. No reply was written." % oid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every rate, hour and amount is the system's, from the read of the invoice."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the invoice review is saved as a draft. Nothing was approved, "
                                        "recorded or paid." % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


def approval_body(read, saved):
    """The body of record_invoice_approval, for the step after the responsible lawyer's approval. Only a saved draft whose
    proposal is to approve (as invoiced, or with reductions) goes on to the Approve step. Any other run stops here, and its
    stop text is the reply itself, so the caller reads the same reply either way. The id given is the matter's responsible
    lawyer as the read names it, the one person the system records the approval for."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    draft = saved_draft(read, saved, body)
    lawyer = _plain(read.get("responsible_lawyer_id"))
    if draft is None or body["proposal"] not in APPROVING or read["added_by_the_company"].get("amount_the_rules_give") is None \
            or not LAWYER.match(lawyer) or not _plain(read.get("responsible_lawyer")).startswith(lawyer):
        raise SystemExit(render_reply(read, saved))
    return {"approved_by": lawyer}


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names OCI-4601"   prints the invoice id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_invoice_id(" ".join(sys.argv[1:])))
