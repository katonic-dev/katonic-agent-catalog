"""Invoice Three-Way Match, the code steps of the workflow. Plain Python, standard library only.

The company's payables system already does the whole of this job but the writing. One read of a vendor invoice gives
the invoice with its lines, and under added_by_the_company the vendor, the purchase order, the goods receipts and
delivery notes, the tax worked out, the invoices with the same number or the same gross and date, the approver's check,
and one measure for each line and each check, each with its rule, its standing and a sentence, then the proposal the
rules give. So code writes every row of the match and every line of the summary from those fields and sentences, and
the workflow has no model step.

find_invoice_id(message)       the one invoice id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the invoice asked for and to the parts the match is written from
match_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_invoice_match: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_invoice_match returns and saved what save_invoice_match returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

INVOICE_ID = r"\bINV-\d{4}\b"
AUTHOR = "Invoice Three-Way Match (workflow form)"
NOTHING = "Nothing was matched or saved."
MARKS = ("matched", "within tolerance", "not matched", "met", "nothing found", "control point", "disagree", "rules silent",
         "does not apply")
NO_PO_RULE = "AP-8"
PROPOSALS = (("rules silent", "for the accounts payable officer, the rules do not cover it"),
             ("disagree", "for the accounts payable officer, the records disagree"),
             ("control point", "for the accounts payable officer, a control point first"),
             ("no purchase order", "back to the requester for a purchase order"),
             ("not matched", "back to the vendor for a corrected invoice"),
             (None, "for the accounts payable officer, matched and ready to approve"))
SHOWN = ("not matched", "disagree", "rules silent")
READ_KEYS = ("id", "vendor_id", "vendor_invoice_number", "entity_id", "po_id", "gross", "lines", "added_by_the_company")
WORKED_KEYS = ("vendor", "invoice_date_written_out", "rule_measures", "proposal_the_rules_give")
DECIDES = "The accounts payable officer decides whether the invoice is approved for payment."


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


def money(amount):
    """1250.5 as USD 1,250.50, the way the system's sentences write money."""
    return "USD " + format(float(amount), ",.2f")


def find_invoice_id(message):
    """The one vendor invoice id the message names. The id is taken by one pattern from anywhere in the message, so the
    bare id, a sentence that holds it, "invoice_id: INV-7301", "invoice_id INV-7301" and the form as JSON text all give
    it. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INVOICE_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one vendor invoice by its id, for example INV-7301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _standings(case):
    """The standings of the rows, with a row on the rule for an invoice with no purchase order read as its own."""
    out = []
    for m in case["added_by_the_company"]["rule_measures"]:
        no_po = m["standing"] == "not matched" and NO_PO_RULE in str(m.get("rule"))
        out.append("no purchase order" if no_po else m["standing"])
    return out


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = _standings(case)
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the vendor invoice, held to the invoice asked for and to the parts the match is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the vendor invoice did not come back as one invoice. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the match is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if "Tax" not in [m.get("item") for m in measures]:
        raise SystemExit("The read of %s gives the rows %s, with no row on the tax. %s"
                         % (case["id"], ", ".join(str(m.get("item")) for m in measures) or "none", NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def match_rows(case):
    """One row for each measure, in the system's order: the line or check, the system's sentence whole, the rule and the standing."""
    return [{"line_or_check": _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most five lines; the Saved line is the sixth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    vendor = worked["vendor"]
    lines = ["%s from %s (%s), vendor invoice %s dated %s, addressed to %s, %s, gross %s." % (
        case["id"], vendor.get("name", ""), case["vendor_id"], case["vendor_invoice_number"], worked["invoice_date_written_out"],
        case["entity_id"], ("against " + case["po_id"]) if case["po_id"] else "naming no purchase order", money(case["gross"]))]
    shown = [m for m in measures if m["standing"] in SHOWN]
    points = [m for m in measures if m["standing"] == "control point"]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append("Every %sline is matched or within tolerance and every check met or nothing found." % ("other " if points else ""))
    if points:
        lines.append("Control point: " + " ".join("%s: %s" % (m["item"], m["sentence"]) for m in points))
    settle = ["%s, %s" % (m["item"], "where the records disagree and neither is chosen" if m["standing"] == "disagree"
                          else "which the rules do not cover") for m in measures if m["standing"] in ("disagree", "rules silent")]
    lines.append(DECIDES + (" To settle first, for the accounts payable officer: " + "; ".join(settle) + "." if settle else ""))
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_invoice_match, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"invoice_id": case["id"], "rows": match_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the match that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payables system did not say that the match of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("invoice_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved match of %s, version %s, does not hold the match that was built. No reply was written. "
                         "Read the matches saved on the invoice before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the three-way match is saved as a draft. Nothing was approved, posted or paid." % draft["version"],
        "", "Draft three-way match. For the accounts payable officer. Not issued.", "",
        "| # | Line or check | What the records show | Rule | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["line_or_check"], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names INV-7301"    prints the invoice id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_invoice_id(" ".join(sys.argv[1:])))
