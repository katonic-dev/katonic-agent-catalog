"""Legal Request Triage, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the triage: the kind, the information the kind
needs (complete, or one row for each item missing), the owner the allocation rule proposes, the response target against
any deadline asked and the open matters check, each with the rule, the standing in the words of the marks and the
system's sentence; then the proposal its rules give. The chat form's instructions tell the model to judge no row again,
to give each sentence as the system gives it and to give the system's proposal. So nothing is left for a model to judge.
The code here does the rest:

find_request_id(message)      the one request id in the message
checked_rows(read, asked_for) holds the system's rows to the request that was read and to the table's order, or stops
save_body(read, asked_for)    the body of save_legal_request_triage
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_legal_request_triage returns and saved what save_legal_request_triage returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bLRQ-\d{4}\b"
AUTHOR = "Legal Request Triage (workflow form)"
NOTHING = "Nothing was triaged or saved."
MARKS = ("listed", "complete", "missing", "proposed", "within target", "sooner than the target", "nothing found",
         "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for the legal operations manager, the rules do not cover it"),
         (("disagree",), "for the legal operations manager, the records disagree"),
         (("control point",), "for the legal operations manager, a control point first"),
         (("missing",), "back to the requester, information missing"))
OTHERWISE = "for the legal operations manager, assign as proposed"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
SHAPE = r"K(R|M+)OTC+"                  # Kind; Required information or each item missing; Owner; Response target; Open matters check
SILENT_WORDS = ("hold nothing", "The rules give no")
HEADING = "Draft triage. For the legal operations manager. Not issued."
COLUMNS = "| # | Check | What the request shows | Rule | Mark |"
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


def find_request_id(message):
    """The one request id the message names. None, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) == 1:
        return found[0]
    raise SystemExit("The message must name one request to legal by its id, for example LRQ-0000. It names %s. %s"
                     % (", ".join(found) or "none", NOTHING))


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def _shape(item):
    """The letter of a row in the table's order."""
    name = _plain(item)
    if name.startswith("Missing, "):
        return "M"
    return {"Kind": "K", "Required information": "R", "Owner": "O", "Response target": "T", "Open matters check": "C"}.get(name, "?")


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the request that was read. Returns the rows, in the order of the table. Any fault stops
    the run before anything is saved. No day, date, owner or limit is worked out here and no row is judged again: the
    code only checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The request to legal was not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    if asked_for and read.get("id") != asked_for:
        raise SystemExit("The message asks for the triage of %s and the request that was read is %s. %s"
                         % (asked_for, read.get("id"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("%s %s" % (_plain(added.get("standings_sentence")) or "The system gave no rows.", NOTHING))
    faults = []
    shape = "".join(_shape(r.get("item")) if isinstance(r, dict) else "?" for r in rows)
    if not re.fullmatch(SHAPE, shape):
        faults.append("the rows are not in the order of the table (Kind; Required information, or one row for each item "
                      "missing; Owner; Response target; Open matters check)")
    matters = [r for r in rows if isinstance(r, dict) and _shape(r.get("item")) == "C"]
    if len(matters) > 1 and (any(r.get("standing") != "control point" for r in matters)
                             or len({_plain(r.get("source")) for r in matters}) < len(matters)):
        faults.append("the rows are not one open matters check, or one row for each open matter that names the party")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        if standing not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or name.startswith("-"):
            faults.append("the row %s has no sentence, no rule or no name" % name)
        if (standing == "missing") != name.startswith("Missing, "):
            faults.append("the row %s is marked %s, and only a row of an item missing is marked missing" % (name, standing))
        if name == "Open matters check" and standing not in ("nothing found", "control point"):
            faults.append("the open matters check is marked %s, which is neither nothing found nor control point" % standing)
        if standing == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if standing == "disagree" and "; " not in str(row.get("sentence")):
            faults.append("the row %s is marked disagree and does not give each way" % name)
        if standing == "rules silent" and not any(w in str(row.get("sentence")) for w in SILENT_WORDS):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's triage of %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def _row_name(row):
    """A row by its name, and by the matter where the row is an open matters check at a control point."""
    name = _plain(row["item"])
    if row["standing"] == "control point" and _plain(row.get("source")):
        return "%s, %s" % (name, _plain(row["source"]))
    return name


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Triage of request %s from %s, received %s: the form gives the kind %s; the counterparty or other side %s; the entity %s."
           % (read["id"], _plain(read.get("from_name")), _plain(added.get("received_written_out")), _plain(read.get("form_kind")),
              _plain(read.get("party")) or "none named", _plain(read.get("entity")) or "none named"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_row_name(r) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [_row_name(r) for r in rows if r["standing"] in SETTLE]
    out.append("The legal operations manager assigns the request%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_legal_request_triage: one row for each row the system gives, with its check, sentence, rule and
    mark as given, the system's proposal and the summary. The request is the path's, not the body's."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"request_id": read["id"],
            "rows": [{"check": _plain(r["item"]), "what_the_request_shows": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows and the proposal that were sent, or no reply is written."""
    rid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"]:
            raise SystemExit("The saved draft of %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the triages saved before relying on any of them." % (rid, draft["version"]))
        return "Saved: version %s of the triage of %s is saved as a draft. Nothing was assigned or sent." % (draft["version"], rid)
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the triage of %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, figure and sentence is the system's, from the read of the request."""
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
    # python step.py "a message that names LRQ-0000"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
