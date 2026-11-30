"""Invoice Three-Way Match, the code steps of the workflow. Plain Python, standard library only.

This workflow has no model step. The payables system's read of a vendor invoice gives every row of the match: the
item, the rule, the standing in the words of the marks and the system's sentence, and then the proposal its rules
give. The agent's instructions tell the model to judge no row again, to quote each sentence in full and to give the
system's proposal. So nothing is left for a model to judge, and code does the whole job:

find_invoice_id(message)       the one vendor invoice id in the message or the form's field
checked_rows(read, asked_for)  holds the system's rows to the invoice and to the rules' order, or stops
save_body(read, asked_for)     the body of save_invoice_match
render_reply(read, saved)      the reply, in the shape the agent's instructions set

read is what get_invoice_match returns and saved what save_invoice_match returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

INVOICE_ID = r"\bINV-\d{4}\b"
AUTHOR = "Invoice Three-Way Match (workflow)"
NOTHING = "Nothing was matched or saved."
MARKS = ("matched", "within tolerance", "not matched", "met", "nothing found", "control point", "disagree", "rules silent",
         "does not apply")
ORDER = ((("rules silent",), "for the accounts payable officer, the rules do not cover it"),
         (("disagree",), "for the accounts payable officer, the records disagree"),
         (("control point",), "for the accounts payable officer, a control point first"))
NON_PO = "back to the requester for a purchase order"
NOT_MATCHED = "back to the vendor for a corrected invoice"
OTHERWISE = "for the accounts payable officer, matched and ready to approve"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft three-way match. For the accounts payable officer. Not issued."
COLUMNS = "| # | Line or check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def usd(amount):
    return "USD {:,.2f}".format(amount)


def find_invoice_id(message):
    """The one vendor invoice id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INVOICE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one vendor invoice by its id, for example INV-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def expected_items(read):
    """The rows the rules give for this invoice, in their order: each line, then the tax, then the duplicate checks,
    then the PO's approver and the entity; an invoice with no PO takes one AP-8 row in place of the line, approver and
    entity rows. A duplicate row is one per invoice found, or one row when nothing is found."""
    added = read["added_by_the_company"]
    same_number = [x.get("id") for x in added.get("invoices_with_the_same_number") or [] if isinstance(x, dict)]
    same_gross = [x.get("id") for x in added.get("invoices_with_the_same_gross_and_date") or [] if isinstance(x, dict)]
    duplicates = ["Duplicate %s" % i for i in same_number] + ["Possible duplicate %s" % i for i in same_gross] or ["Duplicates"]
    if not read.get("po_id"):
        return ["AP-8, no purchase order", "Tax"] + duplicates
    return ["Line %s, " % ln.get("line") for ln in read.get("lines") or []] + ["Tax"] + duplicates + ["The PO's approver", "Entity"]


def proposal_of(read, rows):
    """The proposal the rules give for these rows: the first group in ORDER that is among the marks, then a non-PO row
    not matched, then any other row not matched, otherwise matched and ready to approve."""
    marks = [r["standing"] for r in rows]
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    if any(r["standing"] == "not matched" and r["item"].startswith("AP-8") for r in rows):
        return NON_PO
    if "not matched" in marks:
        return NOT_MATCHED
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the invoice that was read. Returns the rows, one for each measure in the rules' order.
    Any fault stops the run before anything is saved. No figure is worked out here and no row is judged again: the code
    only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The vendor invoice was not read. %s" % NOTHING)
    iid, added = read["id"], read["added_by_the_company"]
    if asked_for and iid != asked_for:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked_for, iid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows or not isinstance(added.get("vendor"), dict):
        raise SystemExit("The system gave no rows for vendor invoice %s. %s" % (iid, NOTHING))
    faults = []
    want = expected_items(read)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if len(got) != len(want) or not all(isinstance(g, str) and (g == w or (w.endswith(", ") and g.startswith(w)))
                                        for g, w in zip(got, want)):
        faults.append("the rows are not %s, in that order" % "; ".join(w.rstrip(", ") for w in want))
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
    if not faults and added.get("proposal_the_rules_give") != proposal_of(read, rows):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(read, rows)))
    if faults:
        raise SystemExit("The system's match of vendor invoice %s does not hang together: %s. %s" % (iid, "; ".join(faults), NOTHING))
    return rows


def _control_name(read, row):
    """How the summary names a control point: by the record that holds it."""
    if row["item"] == "The PO's approver":
        return "the approval of %s" % read["po_id"]
    return row["item"]


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the invoice, the rows by mark, the control points, who decides."""
    added, vendor = read["added_by_the_company"], read["added_by_the_company"]["vendor"]
    po = ("on %s" % read["po_id"]) if read.get("po_id") else "naming no purchase order"
    out = ["Vendor invoice %s from %s %s, invoice %s dated %s, addressed to %s, %s, gross %s."
           % (read["id"], vendor.get("id"), vendor.get("name"), read.get("vendor_invoice_number"), added.get("invoice_date_written_out"),
              read.get("entity_id"), po, usd(read["gross"])),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_control_name(read, r) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The accounts payable officer decides whether the invoice is approved for payment%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_invoice_match: one row for each row the system gives, with its item, sentence, rule and mark as
    given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"line_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": "\n".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    iid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for vendor invoice %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the matches saved on the invoice before relying on any of them."
                             % (iid, draft["version"]))
        return "Saved: version %s of the three-way match is saved as a draft. Nothing was approved, posted or paid." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The payables system did not say that the match of vendor invoice %s was saved. No reply was written." % iid)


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
    # python step.py "a message that names INV-7301"    prints the invoice id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_invoice_id(" ".join(sys.argv[1:])))
