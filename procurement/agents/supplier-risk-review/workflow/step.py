"""Supplier Risk Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the review: the risk or check, the rule,
the level or standing in the words of the marks and the system's sentence with every date, count of days, amount and
share, then the band and the proposal its rules give. The chat form's instructions tell the model to judge no row
again, to quote each sentence in full and to give the system's proposal. So nothing is left for a model to judge. The
code here does the rest:

find_vendor_id(message)        the one vendor id in the message
checked_rows(read, asked_for)  holds the system's rows to the vendor that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_supplier_risk_review
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_supplier_risk_review returns and saved what save_supplier_risk_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

VENDOR_ID = r"\bVEN-\d{3}\b"
AUTHOR = "Supplier Risk Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("act", "watch", "clear", "nothing found", "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for the procurement lead, the rules do not cover it"),
         (("disagree",), "for the procurement lead, the records disagree"),
         (("control point",), "for the procurement lead, a control point first"))
BANDS = {"clear": "for the procurement lead, no action", "watch": "for the procurement lead, watch",
         "act": "for the procurement lead, act now"}
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the record",)
HEADING = "Draft supplier risk review. For the procurement lead. Not issued."
COLUMNS = "| # | Risk or check | What the records show | Rule | Mark |"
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


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them, otherwise the band of
    the last row, which is the band."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return BANDS.get(marks[-1], "") if marks else ""


def expected_items(read, got):
    """The rows the review must have, in the rules' order, from the facts the system gives beside the rows: each
    certificate or insurance entry (or one row when none is held), the spend share, each change (or one row), each open
    quality incident (or one row), the rating, each entry of another kind, each open bank change request (or one row),
    and the band last."""
    added = read["added_by_the_company"]
    want = ["Certificate or insurance, %s" % x.get("entry_id")
            for x in added.get("certificates") or []] or ["Certificates and insurance"]
    want += ["Spend share"]
    want += ["Change, %s" % x.get("record") for x in added.get("changes_in_90_days") or []] or ["Changes"]
    want += ["Quality incident, %s" % x.get("entry_id")
             for x in added.get("open_quality_incidents") or []] or ["Quality incidents"]
    want += ["Rating"]
    want += ["Other entry, %s" % x for x in added.get("entries_of_another_kind") or []]
    want += ["Bank change request, %s" % x.get("request_id")
             for x in added.get("bank_change_requests_open") or []] or ["Bank change request"]
    return want + ["Band"]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the vendor that was read. Returns the rows, in the order expected_items gives. Any fault
    stops the run before anything is saved. No figure is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("vendor"), dict) or not read["vendor"].get("id") \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The vendor's risk record was not read. %s" % NOTHING)
    vid, added = read["vendor"]["id"], read["added_by_the_company"]
    if asked_for and vid != asked_for:
        raise SystemExit("The message names %s and the vendor that was read is %s. %s" % (asked_for, vid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (vid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != expected_items(read, got):
        faults.append("the rows are not one for each risk and check in the rules' order")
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
        raise SystemExit("The system's risk review of %s does not hang together: %s. %s" % (vid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added, vendor = read["added_by_the_company"], read["vendor"]
    entries = "; ".join(x.get("id") for x in read.get("risk_entries") or []) or "none"
    out = ["Supplier risk review of %s (%s), supplying %s, on terms %s, in the category %s. Risk entries held: %s."
           % (vendor.get("name"), vendor.get("id"), vendor.get("supplies"), vendor.get("terms"),
              read.get("category") or "none held", entries),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The procurement lead decides the supplier risk action%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, asked_for=""):
    """The body of save_supplier_risk_review: one row for each row the system gives, with its risk or check, sentence,
    rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"risk_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]),
                      "rule": _plain(r["rule"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    vid = read["vendor"]["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the risk reviews saved on the vendor before relying on any of them."
                             % (vid, draft["version"]))
        return "Saved: version %s of the supplier risk review is saved as a draft. Nothing was changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The procurement system did not say that the risk review of %s was saved. No reply was written." % vid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the risk record."""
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
    # python step.py "Review supplier risk for VEN-504."   prints the vendor id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_vendor_id(" ".join(sys.argv[1:])))
