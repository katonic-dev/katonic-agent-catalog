"""Board Resolution Preparation, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row: the check, the rule, the standing in the words
of the marks and the system's sentence with every date, figure, person and record, then the proposal its rules give.
The chat form's instructions tell the model to judge no row again, to give each sentence as the system gives it and to
give the system's proposal. So nothing is left for a model to judge. The code here does the rest:

find_request_id(message)   the one record the message names
checked_rows(read, asked_for)  holds the system's rows to the record that was read and to the rules' order, or stops
save_body(read, asked_for)     the body of save_board_resolution_draft
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_board_resolution_preparation returns and saved what save_board_resolution_draft returns. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REQUEST_ID = r"\bBDR-\d{4}\b"
AUTHOR = "Board Resolution Preparation (workflow form)"
NOTHING = "Nothing was checked or saved."
MARKS = ("listed", "board", "delegated", "drafted", "not needed", "named", "nothing found", "control point", "not recorded", "rules silent")
ORDER = ((("rules silent",), "for the general counsel, the delegation does not cover it"),
         (("not recorded",), "back to the requester, information missing"),
         (("control point",), "for the general counsel, a control point first"),
         (("board",), "for the general counsel, a resolution to put to the board"))
OTHERWISE = "for the general counsel, no resolution needed, the decision is delegated"
SETTLE = ("not recorded", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = "The row names the record and no motive."
READ_ID = "id"            # the field of the read that names the record
SAVED_AS = "request_id"          # the field of the save's answer that names the record
WHAT = "board resolution preparation"
WHAT_READ = "decision request"
ROWS_ARE = "the decision, the authority, the draft resolution, the signers and the interested directors"
DONE = "Nothing was passed, signed or filed."
HEADING = "Draft board resolution. For the general counsel. Not issued."
COLUMNS = "| # | Check | What the records show | Rule | Mark |"
RULE_LINE = "|---|---|---|---|---|"
WAITS = "Saved: not yet. The draft waits for an administrator's approval."


def find_request_id(message):
    """The one decision request id the message names, taken by one pattern from anywhere in it: the bare id, a sentence, the
    form's field and its value, or the form as JSON. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REQUEST_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one decision request by its id, for example BDR-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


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


FIXED = ("Decision", "Authority", "Draft resolution", "Signers")
INTERESTED = "Interested director"
ROW_MARKS = {"Decision": ("listed", "rules silent"),
             "Authority": ("board", "delegated", "not recorded", "rules silent"),
             "Draft resolution": ("drafted", "not needed", "not recorded", "rules silent"),
             "Signers": ("named", "not needed", "not recorded", "rules silent"),
             "Interested director": ("nothing found", "control point")}
RESOLVED = "RESOLVED that the company "


def expected_items(read, rows):
    """The four rows of the delegation in their order, then one row for each interest in the party that the board's
    record declares (one row, nothing found, where there is none)."""
    board = read.get("board") if isinstance(read.get("board"), dict) else {}
    return list(FIXED) + [INTERESTED] * max(1, len(board.get("interests") or []))


def fits(item, mark):
    """Whether a row of this kind can carry this mark. A drafted resolution must hold the form's words."""
    return mark in ROW_MARKS.get(item, ())


def asks_for(read, asked_for):
    """Whether the record read is the one the message names."""
    return read.get("id") == asked_for


def resolution_faults(rows):
    """A row marked drafted that does not hold the words of the company's form, and two rows that disagree on whether a
    resolution is needed."""
    marks = {r.get("item"): r.get("standing") for r in rows if isinstance(r, dict)}
    faults = []
    for r in rows:
        if isinstance(r, dict) and r.get("standing") == "drafted" and RESOLVED not in str(r.get("sentence")):
            faults.append("the draft resolution does not hold the words of the company's form")
    if (marks.get("Authority") == "board") != (marks.get("Draft resolution") == "drafted"):
        faults.append("the authority and the draft resolution do not agree on whether a resolution is needed")
    return faults


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["Board resolution preparation of %s, for %s; requested by %s, on %s; the kind %s; the party %s."
           % (read["id"], read.get("entity"), read.get("requested_by_name"), added.get("received_written_out"),
              read.get("kind"), read.get("party") or "none named"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the record that holds it and no motive." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The general counsel decides whether a resolution goes to the board, and only the board passes it; nothing "
               "is signed or filed%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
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
    faults += resolution_faults(rows)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's %s of %s does not hang together: %s. %s" % (WHAT, rid, "; ".join(faults), NOTHING))
    return rows


def save_body(read, asked_for=""):
    """The body of the save: one row for each row the system gives, with its check, sentence, rule and mark as given,
    the system's proposal and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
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
    # python step.py "Prepare the board resolution for BDR-0000."   prints what the first step finds
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
