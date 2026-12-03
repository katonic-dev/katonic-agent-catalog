"""Goods Receipt Discrepancy Review, the code steps of the workflow. Plain Python, standard library only.

The company's procurement system already does the whole of this job but the writing. One read of a goods receipt note
gives the receipt with its lines, the purchase order it names, and under added_by_the_company one measure for each order
line (and for a delivered line booked against no order line), each with its rule, its standing and a sentence, then the
proposal the rules give. So code writes every row of the review and every line of the summary from those fields and
sentences, and the workflow has no model step.

find_receipt_id(message)       the one goods receipt note id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the receipt asked for, to its order's lines and to the rules' order
review_rows(case)              the rows of the table, in the system's order
save_body(case)                the fields of save_receipt_discrepancy_review: rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_receipt_discrepancy_review returns and saved what save_receipt_discrepancy_review returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

RECEIPT_ID = r"\bGRN-\d{4}\b"
AUTHOR = "Goods Receipt Discrepancy Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("matched", "within", "short", "over", "wrong item", "cannot tell")
PROPOSALS = (("cannot tell", "for the buyer, the receipt cannot tell"),
             ("wrong item", "for the buyer, a wrong item to settle with the supplier"),
             ("short", "for the buyer, quantities to settle with the supplier"),
             ("over", "for the buyer, quantities to settle with the supplier"),
             (None, "for the buyer, the receipt matches the order"))
SETTLE = ("short", "over", "wrong item", "cannot tell")
READ_KEYS = ("id", "po_id", "received_on_written_out", "site", "received_by", "received_by_name", "buyer_name",
             "delivery_note_number", "purchase_order", "supplier_name", "added_by_the_company")
WORKED_KEYS = ("rule_measures", "standings_sentence", "proposal_the_rules_give")
HEADING = "Draft goods receipt discrepancy review. For the buyer. Not issued."
COLUMNS = "| # | Order line | Ordered and counted | Rule | Mark |"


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


def find_receipt_id(message):
    """The one goods receipt note id the message names. The id is taken by one pattern from anywhere in the message, so
    the bare id, a sentence that holds it, "receipt_id: GRN-8901", "receipt_id GRN-8901" and the form as JSON text all
    give it. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(RECEIPT_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one goods receipt note by its id, for example GRN-8901. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the goods receipt note, held to the receipt asked for, to the lines of the order it names and to the
    parts the review is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the goods receipt note did not come back as one receipt. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the receipt that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    lines = (case["purchase_order"] or {}).get("lines") or []
    wanted = ["%s line %s, " % (case["po_id"], ln.get("line")) for ln in lines]
    got = [str(m.get("item")) for m in measures]
    if not lines or len(got) < len(wanted) or any(not g.startswith(w) for g, w in zip(got, wanted)) \
            or any(" not on the order" not in g for g in got[len(wanted):]):
        raise SystemExit("The read of %s gives the rows %s, which are not one for each line of %s in its order. %s"
                         % (case["id"], "; ".join(got) or "none", case["po_id"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("rule")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words, a rule and a "
                             "sentence. %s" % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def review_rows(case):
    """One row for each measure, in the system's order: the order line, the system's sentence whole, the rule and the standing."""
    return [{"order_line": _cell(m["item"]), "ordered_and_counted": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """At most four lines; the Saved line is the fifth and is written once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    order = case["purchase_order"] or {}
    lines = ["%s, received %s at %s by %s, against %s to %s (%s); the supplier's delivery note %s." % (
        case["id"], case["received_on_written_out"], case["site"], case["received_by_name"], case["po_id"],
        case["supplier_name"], order.get("vendor_id"), case["delivery_note_number"]),
        "The rows by mark: %s" % worked["standings_sentence"]]
    settle = [m for m in worked["rule_measures"] if m["standing"] in SETTLE]
    if settle:
        lines.append("To settle: " + "; ".join("%s, %s" % (m["item"], m["standing"]) for m in settle) + ".")
    else:
        lines.append("Every order line matches or is within.")
    lines.append("The buyer, %s, decides what is settled with the supplier." % case["buyer_name"])
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_receipt_discrepancy_review, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"receipt_id": case["id"], "rows": review_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The procurement system did not say that the review of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("receipt_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews saved on the receipt before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [
        "Saved: version %s of the discrepancy review is saved as a draft. Nothing was returned and no supplier was written "
        "to." % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r["order_line"], r["ordered_and_counted"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints the body of the save
    # python step.py "a message that names GRN-8901"    prints the receipt id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_receipt_id(" ".join(sys.argv[1:])))
