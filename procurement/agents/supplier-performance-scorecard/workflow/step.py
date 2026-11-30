"""Supplier Performance Scorecard, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the scorecard: the measure or check, the
rule, the standing in the words of the marks and the system's sentence with every count, rate, score and band, and then
the proposal its rules give. The chat form's instructions tell the model to judge no row again, to quote each sentence
in full and to give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_vendor_id(message)        the one vendor id in the message
find_quarter(message)          the quarter the message names after the vendor, or empty for the last complete quarter
checked_rows(read, asked_for)  holds the system's rows to the vendor that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_supplier_scorecard
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_supplier_scorecard returns and saved what save_supplier_scorecard returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

VENDOR_ID = r"\bVEN-\d{3}\b"
AFTER_THE_VENDOR = r"\bVEN-\d{3}\b\s+for\s*(.*?)\s*\.?\s*$"
PERIOD_WORDS = r"^[A-Za-z0-9 -]*$"
AUTHOR = "Supplier Performance Scorecard (workflow form)"
NOTHING = "Nothing was scored or saved."
MARKS = ("on target", "below target", "keep as approved", "review", "improvement plan", "nothing found", "control point",
         "disagree", "rules silent")
ORDER = ((("rules silent",), "for the category manager, the rules do not cover it"),
         (("disagree",), "for the category manager, the records disagree"),
         (("control point",), "for the category manager, a control point first"))
BANDS = {"keep as approved": "for the category manager, keep as approved",
         "review": "for the category manager, review with the supplier",
         "improvement plan": "for the category manager, an improvement plan"}
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the record",)
HEADING = "Draft supplier scorecard. For the category manager. Not issued."
COLUMNS = "| # | Measure or check | What the records show | Rule | Mark |"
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


def find_vendor_id(message):
    """The one vendor id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(VENDOR_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one vendor by its id, for example VEN-504. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def find_quarter(message):
    """The quarter the message names after "for", as written, for the system to read. Nothing there gives an empty
    value, which the system reads as the last complete quarter. A message without "for" after the vendor, or with other
    signs than letters, digits, spaces and hyphens there, stops the run."""
    found = re.search(AFTER_THE_VENDOR, message or "")
    if not found or not re.match(PERIOD_WORDS, found.group(1)):
        raise SystemExit("The message must name one vendor and then a quarter, for example \"Score supplier VEN-504 for "
                         "2026-Q3.\", or end in \"for .\" for the last complete quarter. %s" % NOTHING)
    return found.group(1)


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them, otherwise the band of
    the weighted score row."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return next((BANDS[m] for m in marks if m in BANDS), "")


def expected_items(read, got):
    """The rows the scorecard must have, in the rules' order, from the facts the system gives beside the rows: on-time
    delivery, quality, invoice accuracy and the weighted score; the receipt check (one row, or one for each receipt
    recorded by the order's requester or approver); a row for each receipt the delivery note disagrees with; a row for
    each promised date the company moved."""
    added = read["added_by_the_company"]
    want = ["On-time delivery", "Quality", "Invoice accuracy", "Weighted score"]
    want += ["Receipt check, %s" % x.get("gr_id")
             for x in added.get("receipts_recorded_by_the_requester_or_approver") or []] or ["Receipt check"]
    want += ["Receipt date, %s" % x.get("gr_id") for x in added.get("receipt_records_that_disagree") or []]
    want += ["Promised date moved, %s line %s" % (x.get("po_id"), x.get("po_line"))
             for x in added.get("promised_dates_moved_by_the_company") or []]
    return want


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the vendor that was read. Returns the rows, in the order expected_items gives. Any fault
    stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("vendor"), dict) or not read["vendor"].get("id") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The vendor's scorecard was not read. %s" % NOTHING)
    vid, added = read["vendor"]["id"], read["added_by_the_company"]
    if asked_for and vid != asked_for:
        raise SystemExit("The message names %s and the vendor that was read is %s. %s" % (asked_for, vid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (vid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != expected_items(read, got):
        faults.append("the rows are not one for each measure and check in the rules' order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if name.startswith("-"):
            faults.append("a row has no name")
        if row.get("standing") == "control point" and not any(w in str(row.get("sentence")) for w in CONTROL_WORDS):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's scorecard of %s does not hang together: %s. %s" % (vid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added, vendor = read["added_by_the_company"], read["vendor"]
    receipts = "; ".join("%s on %s" % (g.get("id"), g.get("po_id")) for g in read.get("receipts") or []) or "none"
    invoices = "; ".join(i.get("id") for i in read.get("invoices") or []) or "none"
    out = ["Supplier scorecard %s of %s (%s). %s Goods receipts in the quarter: %s. Invoices in the quarter: %s."
           % (read.get("id"), vendor.get("name"), vendor.get("id"), _plain(read.get("quarter_sentence")), receipts, invoices),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The category manager decides the scorecard's action%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_supplier_scorecard: the quarter the system read, one row for each row the system gives, with its
    measure or check, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"quarter": read.get("quarter") or "",
            "rows": [{"measure_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r["rule"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    sid = read.get("id")
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("scorecard_id") != sid:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the scorecards saved for the vendor before relying on any of them."
                             % (sid, draft["version"]))
        return ("Saved: version %s of the supplier scorecard %s is saved as a draft. Nothing was changed and nothing was sent."
                % (draft["version"], sid))
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The procurement system did not say that the scorecard %s was saved. No reply was written." % sid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the scorecard."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                     prints the body of the save
    # python step.py "Score supplier VEN-504 for 2026-Q3."         prints the vendor id and the quarter
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        message = " ".join(sys.argv[1:])
        print(find_vendor_id(message), repr(find_quarter(message)))
