"""Duplicate Payment Check, the code steps of the workflow. Plain Python, standard library only.

The company's payables system already does the whole of this job but the writing. One read of an invoice in the payment
record gives the invoice with its vendor, number, date, amount and state, and under added_by_the_company a head sentence,
the other paid and proposed invoices of the vendor, and one measure for each invoice found by vendor, number, amount and
date (or one that none is found, and one where the number cannot be checked), each with its rule, its standing and a
sentence, then the proposal the rules give. So code writes every row of the check and every line of the summary from
those fields and sentences, and the workflow has no model step.

find_item_id(message)          the one payment record id in the message, in any shape the platform sends it
checked_read(case, asked_for)  holds the read to the invoice asked for and to the parts the check is written from
table_rows(case)               the rows of the table, in the system's order
save_body(case)                the fields of save_duplicate_payment_check: item id, rows, proposal, summary, author
render_reply(case, saved)      the reply, in the shape the agent's instructions set

case is what get_duplicate_payment_check returns and saved what save_duplicate_payment_check returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ITEM_ID = r"\bPYI-\d{4}\b"
AUTHOR = "Duplicate Payment Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("nothing found", "duplicate", "likely duplicate", "cannot tell")
PROPOSALS = (("cannot tell", "for the accounts payable officer, the invoice number is missing"),
             ("duplicate", "for the accounts payable officer, a duplicate first"),
             ("likely duplicate", "for the accounts payable officer, likely duplicates first"),
             (None, "for the accounts payable officer, no duplicate found"))
SHOWN = ("duplicate", "likely duplicate", "cannot tell")
ALWAYS = ()
ALL_CLEAR = "No other paid or proposed invoice of the vendor is a duplicate or a likely duplicate by the rules."
ASKED_KEY = "id"
READ_KEYS = ("id", "vendor_id", "vendor_invoice_number", "amount", "state", "added_by_the_company")
WORKED_KEYS = ("head_sentence", "rule_measures", "proposal_the_rules_give")
ROW_KEY = "check"
DECIDES = "The accounts payable officer decides whether the invoice is held from the payment."
HEADING = "Draft duplicate payment check. For the accounts payable officer. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
SAVED = "Saved: version %s of the duplicate payment check is saved as a draft. Nothing was held or paid."


def find_item_id(message):
    """The one invoice in the payment record id the message names. The id is taken by one pattern from anywhere in the message, so the
    bare id, a sentence that holds it, "item_id: PYI-6311", "item_id PYI-6311" and the form as JSON text all give
    it. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(ITEM_ID, str(message or ""))))
    if len(found) != 1:
        raise SystemExit("The message must name one invoice in the payment record by its id, for example PYI-6311. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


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


def proposal(case):
    """The first proposal whose standing a row holds, in the order the instructions set."""
    standings = [m["standing"] for m in case["added_by_the_company"]["rule_measures"]]
    return next(words for standing, words in PROPOSALS if standing is None or standing in standings)


def checked_read(case, asked_for=""):
    """The read of the invoice in the payment record, held to the one asked for and to the parts the check is written from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the invoice in the payment record did not come back as one record. %s" % NOTHING)
    if asked_for and case.get(ASKED_KEY) != asked_for:
        raise SystemExit("The message names %s and the record that was read is %s. %s" % (asked_for, case.get(ASKED_KEY), NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_company") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s" % (case["id"], ", ".join(missing), NOTHING))
    measures = case["added_by_the_company"]["rule_measures"]
    if not measures:
        raise SystemExit("The read of %s gives no row. %s" % (case["id"], NOTHING))
    for m in measures:
        if m.get("standing") not in MARKS or not _plain(m.get("sentence")) or not _plain(m.get("item")):
            raise SystemExit("The read of %s gives the row %s without a standing in the system's words and a sentence. %s"
                             % (case["id"], m.get("item"), NOTHING))
    if case["added_by_the_company"]["proposal_the_rules_give"] != proposal(case):
        raise SystemExit("The read of %s gives the proposal %r, and its rows give %r. %s"
                         % (case["id"], case["added_by_the_company"]["proposal_the_rules_give"], proposal(case), NOTHING))
    return case


def table_rows(case):
    """One row for each measure, in the system's order: the item, the system's sentence whole, the rule and the standing."""
    return [{ROW_KEY: _cell(m["item"]), "what_the_records_show": _cell(m["sentence"]), "rule": _cell(m.get("rule")),
             "mark": m["standing"]} for m in case["added_by_the_company"]["rule_measures"]]


def summary_lines(case):
    """The head sentence, the rows to look at (or the sentence that there is none), any row given always, and who decides.
    The Saved line follows once the system has said the draft was saved."""
    worked = case["added_by_the_company"]
    measures = worked["rule_measures"]
    lines = [worked["head_sentence"]]
    shown = [m for m in measures if m["standing"] in SHOWN]
    if shown:
        lines.append(" ".join("%s, %s: %s" % (m["item"], m["standing"], m["sentence"]) for m in shown))
    else:
        lines.append(ALL_CLEAR)
    lines += [m["sentence"] for m in measures if m["standing"] in ALWAYS]
    lines.append(DECIDES)
    return [_plain(line) for line in lines]


def save_body(case):
    """The fields of save_duplicate_payment_check, each given to the Tool step as its own argument."""
    case = _loaded(case)
    return {"item_id": case[ASKED_KEY], "rows": table_rows(case), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case)), "drafted_by": AUTHOR}


def render_reply(case, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was saved."""
    case, saved = _loaded(case), _loaded(saved)
    body = save_body(case)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payables system did not say that the check of %s was saved. No reply was written. %s"
                         % (case["id"], _plain((saved or {}).get("message", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k in ("rows", "proposal", "summary")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the drafts saved on it before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case) + [SAVED % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (n, r[ROW_KEY], r["what_the_records_show"], r["rule"], r["mark"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                     prints the body of the save
    # python step.py "a message that names PYI-6311"   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(checked_read(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_item_id(" ".join(sys.argv[1:])))
