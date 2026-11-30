"""Catalogue Price Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the check: the line, the rule, the
standing in the words of the marks and the system's sentence with every price, percentage and amount, then the month's
overcharge and the proposal its rules give. The chat form's instructions tell the model to judge no row again, to quote
each sentence in full and to give the system's proposal. So nothing is left for a model to judge. The code here does the
rest:

find_vendor_id(message)        the one vendor id in the message
find_month(message)            the month the message names after the vendor (last month for the month before), or
                               empty for the current month
checked_rows(read, asked_for)  holds the system's rows to the lines that were read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_catalogue_price_check
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_catalogue_price_check returns and saved what save_catalogue_price_check returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

VENDOR_ID = r"\bVEN-\d{3}\b"
AFTER_THE_VENDOR = r"\bVEN-\d{3}\b\s+for\s*(.*?)\s*\.?\s*$"
PERIOD_WORDS = r"^[A-Za-z0-9 -]*$"
AUTHOR = "Catalogue Price Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("within tolerance", "over tolerance", "expired", "not in catalogue", "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for the buyer, the rules do not cover it"), (("disagree",), "for the buyer, the records disagree"),
         (("control point",), "for the buyer, a control point first"),
         (("over tolerance",), "for the buyer, a price query for the supplier"),
         (("expired", "not in catalogue"), "for the buyer, price lines to renew or add"))
OTHERWISE = "for the buyer, prices as contracted"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the record",)
HEADING = "Draft catalogue price check. For the buyer. Not issued."
COLUMNS = "| # | Line | What the records show | Rule | Mark |"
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
        raise SystemExit("The message must name one vendor by its id, for example VEN-525. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def find_month(message):
    """The month the message names after "for", as written, for the system to read. Nothing there gives an empty value,
    which the system reads as the current month; "last month", as a schedule sends it, the system reads as the month
    before. A message without "for" after the vendor, or with other signs than letters, digits, spaces and hyphens
    there, stops the run."""
    found = re.search(AFTER_THE_VENDOR, message or "")
    if not found or not re.match(PERIOD_WORDS, found.group(1)):
        raise SystemExit("The message must name one vendor and then a month, for example \"Check catalogue prices for "
                         "VEN-525 for November 2026.\", or end in \"for last month.\" for the month before or \"for .\" for the "
                         "current month. %s" % NOTHING)
    return found.group(1)


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def expected_items(read, got):
    """The rows the check must have, in the rules' order, from the facts the system gives beside the rows: one row for
    each line checked, in the system's order, each followed by a row for each price line created after that line's
    date; then the month's overcharge last."""
    added = read["added_by_the_company"]
    controls = added.get("control_points") or []
    want = []
    for x in added.get("lines_checked") or []:
        want.append(x.get("label"))
        want += ["Control point, %s" % c.get("price_line_id") for c in controls if c.get("line") == x.get("label")]
    return want + ["Overcharge in the month"]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the lines that were read. Returns the rows, in the order expected_items gives. Any fault
    stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("vendor"), dict) or not read["vendor"].get("id") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The vendor's lines were not read. %s" % NOTHING)
    vid, added = read["vendor"]["id"], read["added_by_the_company"]
    if asked_for and vid != asked_for:
        raise SystemExit("The message names %s and the vendor that was read is %s. %s" % (asked_for, vid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (vid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != expected_items(read, got):
        faults.append("the rows are not one for each line checked and each control point in the rules' order, then the "
                      "month's overcharge")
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
        raise SystemExit("The system's price check of %s does not hang together: %s. %s" % (vid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added, vendor = read["added_by_the_company"], read["vendor"]
    invoices = "; ".join("%s on %s" % (i.get("id"), i.get("po_id") or "no purchase order") for i in read.get("invoices") or []) or "none"
    orders = "; ".join(p.get("id") for p in read.get("purchase_orders") or []) or "none"
    covered = " ".join(_plain(x.get("sentence")) for x in added.get("orders_covered_by_invoices") or [])
    out = ["Catalogue price check of %s (%s) for %s. Invoices dated in the month: %s. Purchase orders approved in the month: "
           "%s.%s" % (vendor.get("name"), vendor.get("id"), read.get("month"), invoices, orders, (" " + covered) if covered else ""),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The buyer decides on any price query to the supplier and any price line to renew or add%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_catalogue_price_check: the month the system read, one row for each row the system gives, with
    its line, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"month": read.get("month") or "",
            "rows": [{"line": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    cid = read.get("id")
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get("check_id") != cid:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the price checks saved for the vendor before relying on any of them."
                             % (read["vendor"]["id"], draft["version"]))
        return ("Saved: version %s of the catalogue price check is saved as a draft. No price was changed and nothing was sent."
                % draft["version"])
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The procurement system did not say that the price check of %s was saved. No reply was written."
                     % read["vendor"]["id"])


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the lines."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                                 prints the body of the save
    # python step.py "Check catalogue prices for VEN-525 for November 2026."   prints the vendor id and the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        message = " ".join(sys.argv[1:])
        print(find_vendor_id(message), repr(find_month(message)))
