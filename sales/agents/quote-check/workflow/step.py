"""Quote Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The sales system's read gives every row of the check: the line or check, the rule, the
standing in the words of the marks and the system's sentence, and then the proposal its rules give. The chat form's
instructions tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. So
nothing is left for a model to judge. The code here does the rest:

find_quote_id(message)         the one quote id in the message
checked_rows(read, asked_for)  holds the system's rows to the quote, its lines and the rules' order, or stops
save_body(read, asked_for)     the body of save_quote_check
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_quote_check returns and saved what save_quote_check returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date

QUOTE_ID = r"\bQUO-\d{4}\b"
AUTHOR = "Quote Check (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("met", "not met", "within", "approval needed", "does not apply", "control point", "disagree", "rules silent")
CHECKS = ("Discount", "Margin", "Validity", "Payment terms", "Approver")   # the rows after the lines, in order
ORDER = ((("rules silent",), "for the deal desk manager, the rules do not cover it"),
         (("disagree",), "for the deal desk manager, the records disagree"),
         (("control point",), "for the deal desk manager, a control point first"),
         (("not met",), "back to the account executive for corrections"),
         (("approval needed",), "for the deal desk manager, discount approval needed"))
OTHERWISE = "for the deal desk manager, the quote follows the rules"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft quote check. For the deal desk manager. Not issued."
COLUMNS = "| # | Line or check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."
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


def long_date(iso):
    """A date as the system's sentences write it: 30 Nov 2026."""
    d = date.fromisoformat(str(iso)[:10])
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


def find_quote_id(message):
    """The one quote id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(QUOTE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one quote by its id, for example QUO-1801. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the quote that was read. Returns the rows, one for each line of the quote in its order and
    then one for each check in CHECKS. Any fault stops the run before anything is saved. No figure is worked out here and
    no row is judged again: the code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The quote was not read. %s" % NOTHING)
    qid, added = read["id"], read["added_by_the_company"]
    if asked_for and qid != asked_for:
        raise SystemExit("The message names %s and the quote that was read is %s. %s" % (asked_for, qid, NOTHING))
    lines = read.get("lines") or []
    rows = added.get("rule_measures")
    if not lines or not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows or no line for quote %s. %s" % (qid, NOTHING))
    faults = []
    want = ["Line %d, " % n for n in range(1, len(lines) + 1)] + list(CHECKS)
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if len(got) != len(want) or not all(isinstance(g, str) and ((g.startswith(w) and len(g) > len(w)) if w.endswith(", ") else g == w)
                                        for g, w in zip(got, want)):
        faults.append("the rows are not one for each line in its order and then %s" % ", ".join(CHECKS))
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
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's check of quote %s does not hang together: %s. %s" % (qid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the quote, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Quote %s for %s%s; prepared by %s; dated %s, valid until %s; %s; approver named %s; %s line%s."
           % (read["id"], read.get("account_id"), (" on " + read["opportunity_id"]) if read.get("opportunity_id") else "",
              read.get("prepared_by"), long_date(read["dated"]), long_date(read["valid_until"]), _plain(read.get("payment_terms")),
              read.get("approver_id") or "none", len(read["lines"]), "" if len(read["lines"]) == 1 else "s"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The deal desk manager decides%s; the approver the matrix names approves a discount that needs approval."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_quote_check: one row for each row the system gives, with its line or check, sentence, rule and mark
    as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"line_or_check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    qid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft for quote %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the quote checks saved on the quote before relying on any of them."
                             % (qid, draft["version"]))
        return "Saved: version %s of the quote check is saved as a draft. Nothing was approved or sent." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The sales system did not say that the check of quote %s was saved. No reply was written." % qid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure and sentence is the system's, from the read of the quote."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names QUO-1801"   prints the quote id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_quote_id(" ".join(sys.argv[1:])))
