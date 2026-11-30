"""Contract Renewal Watch, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The procurement system's read gives every row of the watch: the contract cell, the notice
date and renewal, the spend and price review, the rule, the standing in the words of the marks and the system's
sentence, then the contracts each category manager decides and the proposal its rules give. The chat form's
instructions tell the model to judge no row again, to give each cell as the system gives it and to give the system's
proposal. So nothing is left for a model to judge. The code here does the rest:

find_watch_for(message)      the one contract id in the message, or the word today
checked_rows(read, asked_for) holds the system's rows to the contracts that were read and to the rules' order, or stops
save_body(read, asked_for)   the body of save_renewal_watch
render_reply(read, saved)    the reply, in the shape the chat form's instructions set

read is what get_renewal_watch returns and saved what save_renewal_watch returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CONTRACT_ID = r"\bCTR-\d{4}\b"
TODAY = r"\btoday\b"
AUTHOR = "Contract Renewal Watch (workflow form)"
NOTHING = "Nothing was watched or saved."
MARKS = ("renew", "give notice", "review terms", "nothing due", "control point", "disagree", "rules silent")
CONTROL_ROW = "Spend above the yearly value, "   # the name of a control point row, then its contract's id
CELLS = ("contract_cell", "notice_date_and_renewal", "spend_and_price_review")
ORDER = ((("rules silent",), "for the category manager, the rules do not cover it"),
         (("disagree",), "for the category manager, the records disagree"),
         (("give notice",), "for the category manager, give notice"),
         (("control point", "review terms"), "for the category manager, review terms"),
         (("renew",), "for the category manager, a renewal to decide"))
OTHERWISE = "for the category manager, nothing due"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft renewal watch. For the category manager. Not issued."
COLUMNS = "| # | Contract | Notice date and renewal | Spend and price review | Mark |"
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


def find_watch_for(message):
    """The one contract id the message names, or the word today. Neither, both, or two different ids stops the run."""
    found = sorted(set(re.findall(CONTRACT_ID, message or "")))
    today = bool(re.search(TODAY, message or "", re.I))
    if len(found) == 1 and not today:
        return found[0]
    if not found and today:
        return "today"
    raise SystemExit("The message must name one contract by its id, for example CTR-8601, or today. It names %s. %s"
                     % (", ".join(found + (["today"] if today else [])) or "neither", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the watch that was read. Returns the rows: one for each contract read, in the order the
    system read them, and a control point row right after its contract. Any fault stops the run before anything is
    saved. No date, count or figure is worked out here and no row is judged again: the code only checks that the read
    hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The renewal watch was not read. %s" % NOTHING)
    added, run_for = read["added_by_the_company"], read.get("run_for")
    if asked_for and run_for != asked_for:
        raise SystemExit("The message asks for the watch for %s and the watch that was read is for %s. %s" % (asked_for, run_for, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("%s %s" % (_plain(added.get("standings_sentence")) or "The system gave no rows.", NOTHING))
    faults = []
    contracts = [c.get("id") for c in read.get("contracts") or []]
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    plain_rows = [g for g in got if not (isinstance(g, str) and g.startswith(CONTROL_ROW))]
    if plain_rows != contracts:
        faults.append("the rows are not one for each contract read, in the order read")
    for n, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        facts = row.get("facts") if isinstance(row.get("facts"), dict) else {}
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or not all(_plain(facts.get(c)) for c in CELLS):
            faults.append("the row %s has no sentence, no rule or an empty cell" % name)
        if _plain(facts.get("contract_cell")).startswith("-"):
            faults.append("a row has no contract")
        control = name.startswith(CONTROL_ROW)
        if control != (row.get("standing") == "control point"):
            faults.append("the row %s is named as a control point and marked otherwise, or the other way round" % name)
        if control and (n == 0 or got[n - 1] != name[len(CONTROL_ROW):]):
            faults.append("the control point row %s does not follow its contract" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    settle = [r.get("item") for r in rows if isinstance(r, dict) and r.get("standing") in SETTLE]
    if (added.get("summary_names") or []) != settle:
        faults.append("the rows the summary must name are not the rows marked disagree or rules silent")
    if faults:
        raise SystemExit("The system's renewal watch %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the watch, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    if read.get("run_for") == "today":
        first = "Renewal watch for today: every active contract whose notice date falls in the window. %s" % _plain(added.get("window_sentence"))
    else:
        first = "Renewal watch for %s. %s" % (read.get("run_for"), _plain(added.get("window_sentence")))
    out = [first, "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    who = "; ".join("%s for %s" % (w.get("name"), ", ".join(w.get("contracts") or [])) for w in added.get("waits_for") or [])
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The category manager of each contract decides: %s%s." % (who, (", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_renewal_watch: one row for each row the system gives, with its three cells and mark as given,
    the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"contract": read["run_for"],
            "rows": [{"contract": _plain(r["facts"]["contract_cell"]), "notice_date_and_renewal": _plain(r["facts"]["notice_date_and_renewal"]),
                      "spend_and_price_review": _plain(r["facts"]["spend_and_price_review"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    wid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the renewal watches saved before relying on any of them." % (wid, draft["version"]))
        return "Saved: version %s of the renewal watch is saved as a draft. Nothing was renewed and no notice was given." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The procurement system did not say that the renewal watch %s was saved. No reply was written." % wid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, figure and sentence is the system's, from the read of the watch."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % ((n,) + tuple(_plain(r["facts"][c]) for c in CELLS) + (r["standing"],))
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names CTR-8601"   prints the contract id, or today
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_watch_for(" ".join(sys.argv[1:])))
