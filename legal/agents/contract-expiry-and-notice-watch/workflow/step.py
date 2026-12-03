"""Contract Expiry and Notice Watch, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row: the check, the rule, the standing in the words
of the marks and the system's sentence with every date, figure, person and record, then the proposal its rules give.
The chat form's instructions tell the model to judge no row again, to give each sentence as the system gives it and to
give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_contract(message)   the one record the message names (or today)
checked_rows(read, asked_for)  holds the system's rows to the record that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_contract_notice_watch
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_contract_notice_watch returns and saved what save_contract_notice_watch returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CONTRACT_ID = r"\bLCT-\d{4}\b"
TODAY = "today"
AUTHOR = "Contract Expiry and Notice Watch (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("notice due", "passed", "expires", "notice given", "nothing due", "not recorded")
ORDER = ((("not recorded",), "for commercial counsel, a record is incomplete"),
         (("passed",), "for commercial counsel, a notice day has passed"),
         (("notice due",), "for commercial counsel, notices to send"),
         (("expires",), "for the contract owner, a contract expiring"))
OTHERWISE = "for commercial counsel, no notice to send"
SETTLE = ("not recorded",)   # marks a person settles before deciding
CONTROL_WORDS = "The row names the record and no motive."
READ_ID = "watch_id"            # the field of the read that names the record
SAVED_AS = "watch_id"          # the field of the save's answer that names the record
WHAT = "contract notice watch"
WHAT_READ = "watch"
ROWS_ARE = "one for each contract the watch read"
DONE = "No notice was sent."
HEADING = "Draft contract notice watch. For commercial counsel. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def find_contract(message):
    """The one term contract id the message names, or today where it names none and asks for today. It reads the bare
    value, a sentence, the form's field and its value, and the form as JSON. Two different ids, or none and no today,
    stops the run."""
    found = sorted(set(re.findall(CONTRACT_ID, message or "")))
    if len(found) == 1:
        return found[0]
    if not found and re.search(r"\btoday\b", message or "", re.I):
        return TODAY
    raise SystemExit("The message must name one term contract by its id, for example LCT-0000, or today. It names %s. %s"
                     % (", ".join(found) or "none", NOTHING))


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


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def expected_items(read, rows):
    """One row for each contract the watch read, in the order the system read them: its id and its title."""
    return ["%s, %s" % (c.get("id"), c.get("title")) for c in read.get("contracts") or [] if isinstance(c, dict)]


def fits(item, mark):
    """Every row of the watch is a contract, and a contract's row can carry any of the marks."""
    return mark in MARKS


def asks_for(read, asked_for):
    """Whether the watch read is the one the message names: the contract's id, or today."""
    return read.get("for") == asked_for or (asked_for == TODAY and str(read.get("for")).startswith(TODAY))


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, who decides."""
    added = read["added_by_the_company"]
    contracts = [c for c in read.get("contracts") or [] if isinstance(c, dict)]
    if str(read["for"]).startswith(TODAY):
        case = ("Contract notice watch for %s: %d contracts of the register with a notice due, a notice day passed, an "
                "expiry within 90 days or a record not recorded." % (read["for"], len(contracts)))
    else:
        c = contracts[0] if contracts else {}
        case = ("Contract notice watch for %s, %s, with %s; owner %s." % (read["for"], c.get("title"), c.get("counterparty"),
                                                                         c.get("owner")))
    out = [case, "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The contract's owner and commercial counsel decide whether notice goes out; nothing is sent%s."
               % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the record that was read. Returns the rows in the rules' order. Any fault stops the run
    before anything is saved. No figure or date is worked out here and no row is judged again: the code only checks
    that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get(READ_ID) or not isinstance(read.get("added_by_the_company"), dict):
        said = read.get("detail") if isinstance(read, dict) else None
        raise SystemExit("The %s was not read.%s %s" % (WHAT_READ, (" The legal system says: " + _plain(said)) if said else "",
                                                        NOTHING))
    rid, added = read[READ_ID], read["added_by_the_company"]
    if asked_for and not asks_for(read, asked_for):
        raise SystemExit("The message names %s and the %s that was read is %s. %s" % (asked_for, WHAT_READ, rid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (rid, NOTHING))
    faults = []
    got = [r.get("item") if isinstance(r, dict) else None for r in rows]
    if got != expected_items(read, rows):
        faults.append("the rows are not %s, in the rules' order" % ROWS_ARE)
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        elif isinstance(row.get("item"), str) and not fits(row["item"], row["standing"]):
            faults.append('the row %s has the mark "%s", which that row cannot have' % (name, row["standing"]))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        if row.get("standing") == "control point" and CONTROL_WORDS not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the record and no motive" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's %s of %s does not hang together: %s. %s" % (WHAT, rid, "; ".join(faults), NOTHING))
    return rows


def save_body(read, asked_for=""):
    """The body of the save: the contract the watch is for (its id, or today), one row for each row the system gives,
    with its check, sentence, rule and mark as given, the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"contract": TODAY if str(read["for"]).startswith(TODAY) else read["for"],
            "rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, on the record that was read, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or saved.get(SAVED_AS) != read[READ_ID]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the drafts saved on it before relying on any of them."
                             % (read[READ_ID], draft["version"]))
        return "Saved: version %s of the %s is saved as a draft. %s" % (draft["version"], WHAT, DONE)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the %s of %s was saved. No reply was written." % (WHAT, read[READ_ID]))


def render_reply(read, saved):
    """The reply in the chat form's shape. Every figure, date and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                  prints the body of the save
    # python step.py "Watch the contract notices for LCT-0000."   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_contract(" ".join(sys.argv[1:])))
