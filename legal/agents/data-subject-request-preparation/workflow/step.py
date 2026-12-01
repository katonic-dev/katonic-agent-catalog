"""Data Subject Request Preparation, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the preparation: the request type, the identity
check, the due date by each record of the day received, the records in scope by system, each possible withholding, each
record kept by retention and each record under a legal hold, each with the rule, the standing in the words of the marks
and the system's sentence; then the proposal its rules give. The chat form's instructions tell the model to judge no row
again, to give each sentence as the system gives it and to give the system's proposal. So nothing is left for a model
to judge. The code here does the rest:

find_request_id(message)      the one request id in the message
checked_rows(read, asked_for) holds the system's rows to the request that was read and to the table's order, or stops
save_body(read, asked_for)    the body of save_data_subject_request_check
render_reply(read, saved)     the reply, in the shape the chat form's instructions set

read is what get_data_subject_request_check returns and saved what save_data_subject_request_check returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run. No record's contents
are read here: the rows name systems, kinds of record and counts only, as the system gives them.
"""
import json
import re
import sys

REQUEST_ID = r"\bDSR-\d{4}\b"
AUTHOR = "Data Subject Request Preparation (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("listed", "verified", "not verified", "within time", "due soon", "overdue", "in scope", "possible withholding",
         "kept by retention", "nothing found", "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for privacy counsel, the rules do not cover it"),
         (("disagree",), "for privacy counsel, the records disagree"),
         (("control point",), "for privacy counsel, a control point first"),
         (("not verified",), "back to the privacy team, identity first"),
         (("possible withholding", "kept by retention"), "for privacy counsel, withholdings to decide"))
OTHERWISE = "for privacy counsel, ready to reply"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
SHAPE = r"AIDSW*K*H*"                   # Request type; Identity; Due date; Records in scope; withholdings; retention; legal holds
SILENT_WORDS = ("hold nothing", "The rules give no")
HEADING = "Draft request preparation. For privacy counsel. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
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
    raise SystemExit("The message must name one request for personal data by its id, for example DSR-0000. It names %s. %s"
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
    for start, letter in (("Possible withholding, ", "W"), ("Kept by retention, ", "K"), ("Legal hold, ", "H")):
        if name.startswith(start):
            return letter
    return {"Request type": "A", "Identity": "I", "Due date": "D", "Records in scope": "S"}.get(name, "?")


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the request that was read. Returns the rows, in the order of the table. Any fault stops
    the run before anything is saved. No day, date or count is worked out here and no row is judged again: the code only
    checks that the read hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The request for personal data was not read. %s" % NOTHING)
    added = read["added_by_the_company"]
    if asked_for and read.get("id") != asked_for:
        raise SystemExit("The message asks for the preparation of %s and the request that was read is %s. %s"
                         % (asked_for, read.get("id"), NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("%s %s" % (_plain(added.get("standings_sentence")) or "The system gave no rows.", NOTHING))
    faults = []
    shape = "".join(_shape(r.get("item")) if isinstance(r, dict) else "?" for r in rows)
    if not re.fullmatch(SHAPE, shape):
        faults.append("the rows are not in the order of the table (Request type; Identity; Due date; Records in scope; each "
                      "possible withholding; each record kept by retention; each record under a legal hold)")
    by_name = {_plain(r.get("item")): r.get("standing") for r in rows if isinstance(r, dict)}
    if by_name.get("Identity") == "not verified" and (by_name.get("Records in scope") != "nothing found" or set(shape) & set("WKH")):
        faults.append("records are given before identity is verified")
    if "K" in shape and read.get("type") != "erasure":
        faults.append("a record is kept by retention on a request that is not for erasure")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        standing = row.get("standing")
        if standing not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, standing))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or name.startswith("-"):
            faults.append("the row %s has no sentence, no rule or no name" % name)
        if standing == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if standing == "disagree" and "Neither is chosen" not in str(row.get("sentence")):
            faults.append("the row %s is marked disagree and does not say that neither is chosen" % name)
        if standing == "rules silent" and not any(w in str(row.get("sentence")) for w in SILENT_WORDS):
            faults.append("the row %s is marked rules silent and does not say that the rules hold nothing on it" % name)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's preparation of %s does not hang together: %s. %s" % (read["id"], "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the request, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Preparation of request %s for personal data: a request for %s by %s; for privacy counsel, %s."
           % (read["id"], _plain(read.get("type")), _plain(read.get("person")), _plain(read.get("handled_by_name"))),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [_plain(r["item"]) for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [_plain(r["item"]) for r in rows if r["standing"] in SETTLE]
    out.append("Privacy counsel decides the reply and each withholding%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return out


def save_body(read, asked_for=""):
    """The body of save_data_subject_request_check: one row for each row the system gives, with its check, sentence, rule
    and mark as given, the system's proposal and the summary. The request is the path's, not the body's."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"request_id": read["id"],
            "rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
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
                             "No reply was written. Read the request preparations saved before relying on any of them."
                             % (rid, draft["version"]))
        return ("Saved: version %s of the request preparation of %s is saved as a draft. No reply was sent and no record was "
                "withheld or erased." % (draft["version"], rid))
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The legal system did not say that the request preparation of %s was saved. No reply was written." % rid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, count and sentence is the system's, from the read of the request."""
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
    # python step.py "a message that names DSR-0000"    prints the request id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
