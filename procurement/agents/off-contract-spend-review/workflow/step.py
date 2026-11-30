"""Off-Contract Spend Review, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the review: the spend line, the supplier,
category and contract, the rule, the standing in the words of the marks and the system's sentence with the amount and
any contract price, then the cost centre's month and the proposal its rules give. The chat form's instructions tell
the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left
for a model to judge. The code here does the rest:

find_cost_centre(message)    the one cost centre id in the message
find_month(message)          the one month in the message, as its name and year
checked_rows(read, cost_centre, month)  holds the system's rows to the lines that were read and to the rules' order, or stops
save_body(read, cost_centre, month)     the body of save_off_contract_review
render_reply(read, saved)    the reply, in the shape the chat form's instructions set

read is what get_off_contract_review returns and saved what save_off_contract_review returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

COST_CENTRE_ID = r"\bCC-\d{3}\b"
MONTH = r"\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b"
AUTHOR = "Off-Contract Spend Review (workflow form)"
NOTHING = "Nothing was reviewed or saved."
MARKS = ("on contract", "off contract", "no contract", "control point", "within", "follow up", "disagree", "rules silent")
MONTH_ROW = "Cost centre's month"
ORDER = ((("rules silent",), "for the procurement lead, the rules do not cover it"),
         (("disagree",), "for the procurement lead, the records disagree"),
         (("control point",), "for the procurement lead, a control point first"),
         (("follow up",), "for the procurement lead, off-contract spend to follow up"))
OTHERWISE = "for the procurement lead, nothing to follow up"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft off-contract spend review. For the procurement lead. Not issued."
COLUMNS = "| # | Spend line | Supplier, category and contract | Amount and contract price | Mark |"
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


def find_cost_centre(message):
    """The one cost centre id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(COST_CENTRE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one cost centre by its id and one month, for example CC-115 for October 2026. "
                         "It names %s. %s" % (", ".join(found) if found else "no cost centre", NOTHING))
    return found[0]


def find_month(message):
    """The one month the message names, as its name and year. No month, or two different months, stops the run."""
    found = sorted(set("%s %s" % m for m in re.findall(MONTH, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one cost centre by its id and one month, for example CC-115 for October 2026. "
                         "It names %s. %s" % (", ".join(found) if found else "no month", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, cost_centre="", month=""):
    """Hold the system's rows to the month that was read. Returns the rows: one for each spend line in the order read
    (date order), a control point row after the last line it names, and the cost centre's month last. Any fault stops
    the run before anything is saved. No amount, share or count is worked out here and no row is judged again: the code
    only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The cost centre's spend lines were not read. %s" % NOTHING)
    added, cc = read["added_by_the_company"], (read.get("cost_centre") or {}).get("id")
    if (cost_centre and cc != cost_centre) or (month and read.get("month") != month):
        raise SystemExit("The message names %s for %s and the review that was read is %s for %s. %s"
                         % (cost_centre, month, cc, read.get("month"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("%s %s" % (_plain(added.get("sentence")) or "The system gave no rows.", NOTHING))
    faults = []
    lines = [ln.get("id") for ln in read.get("spend_lines") or []]
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if [g for g in got if g in lines] != lines or got[-1] != MONTH_ROW or got.count(MONTH_ROW) != 1:
        faults.append("the rows are not one for each spend line in the order read and then %s" % MONTH_ROW)
    for n, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        facts = row.get("facts") if isinstance(row.get("facts"), dict) else {}
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or not _plain(facts.get("supplier_category_and_contract")):
            faults.append("the row %s has no sentence, no rule or no supplier cell" % name)
        if name.startswith("-"):
            faults.append("a row has no name")
        if name not in lines and name != MONTH_ROW:
            if row.get("standing") != "control point":
                faults.append("the row %s is neither a spend line read nor a control point" % name)
            named = [x.get("spend_line_id") for x in ((facts.get("split") or {}).get("lines") or [])]
            if not named or not all(x in got[:n] for x in named):
                faults.append("the control point row %s does not follow the lines it names" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's review %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the month, the rows by mark, the control points, who decides."""
    added, cc = read["added_by_the_company"], read.get("cost_centre") or {}
    out = ["Off-contract spend of %s, %s, %s (%s), for %s; spend lines read: %s."
           % (cc.get("id"), cc.get("name"), cc.get("entity_name"), cc.get("entity_id"), read.get("month"),
              ", ".join(ln.get("id") for ln in read.get("spend_lines") or [])),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The procurement lead decides any follow-up%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, cost_centre="", month=""):
    """The body of save_off_contract_review: one row for each row the system gives, with the spend line, the system's
    supplier cell, the system's sentence and the mark as given, the month, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, cost_centre, month)
    return {"month": read["month"],
            "rows": [{"spend_line": _plain(r["item"]), "supplier_category_and_contract": _plain(r["facts"]["supplier_category_and_contract"]),
                      "amount_and_contract_price": _plain(r["sentence"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the reviews saved for the cost centre before relying on any of them."
                             % (rid, draft["version"]))
        return "Saved: version %s of the off-contract spend review is saved as a draft. No card, order or supplier was changed." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The procurement system did not say that the review %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every amount, share and sentence is the system's, from the read of the month."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["facts"]["supplier_category_and_contract"]),
                                            _plain(r["sentence"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                                     prints the body of the save
    # python step.py "a message that names CC-115 for October 2026"  prints the cost centre and the month
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        message = " ".join(sys.argv[1:])
        print(find_cost_centre(message), find_month(message))
