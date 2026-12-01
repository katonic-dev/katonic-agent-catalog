"""Dispute File Summary, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the summary: the item, the rule, the standing in
the words of the marks, the system's sentence and the document the row rests on, then the proposal its rules give. The
chat form's instructions tell the model to judge no row again, to quote each sentence in full and to give the system's
proposal. So nothing is left for a model to judge. The code here does the rest:

find_matter_id(message)        the one matter id in the message
checked_rows(read, asked_for)  holds the system's rows to the matter and to the order of the table, or stops
save_body(read, asked_for)     the body of save_dispute_file_summary
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_dispute_file_summary returns and saved what save_dispute_file_summary returns. A function that cannot
go on stops with plain sentences (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

MATTER_ID = r"\bMAT-\d{4}\b"
AUTHOR = "Dispute File Summary (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("listed", "on track", "due soon", "missed", "done", "other side", "awaiting reply", "nothing found", "control point",
         "disagree", "rules silent")
# The rows in the order of the table: (the item, or the start of the item, then the marks that row may carry).
FIRST_ROWS = (("Claim", ("listed",)), ("Issues", ("listed",)))
DEADLINE = ("Deadline, ", ("done", "missed", "due soon", "on track", "other side", "rules silent"))
HEARING = ("Next hearing", ("listed", "nothing found", "disagree"))
OPEN_NONE = ("Open points", ("nothing found",))
OPEN_ONE = ("Open point, ", ("awaiting reply",))
SENT_NONE = ("Privileged documents sent outside", ("nothing found",))
SENT_ONE = ("Privileged document sent outside, ", ("control point",))
ORDER = ((("rules silent",), "for disputes counsel, the rules do not cover it"),
         (("disagree",), "for disputes counsel, the records disagree"),
         (("control point",), "for disputes counsel, a control point first"),
         (("missed",), "for disputes counsel, a deadline missed"),
         (("due soon",), "for disputes counsel, deadlines due soon"),
         (("awaiting reply",), "for disputes counsel, open points to answer"))
OTHERWISE = "for disputes counsel, the file is in order"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft dispute file summary. For disputes counsel. Not issued."
COLUMNS = "| # | Item | What the file shows | Document | Mark |"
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


def find_matter_id(message):
    """The one matter id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(MATTER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one matter by its id, for example MAT-4401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def _kind_of(item):
    """Which row of the table an item is: the row's pattern from the constants above, or None."""
    for name, marks in FIRST_ROWS + (HEARING, OPEN_NONE, SENT_NONE):
        if item == name:
            return name, marks
    for start, marks in (DEADLINE, OPEN_ONE, SENT_ONE):
        if item.startswith(start) and len(item) > len(start):
            return start, marks
    return None, ()


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the matter that was read. Returns the rows in the system's order. Any fault stops the run
    before anything is saved. No date or count of days is worked out here and no row is judged again: the code only checks
    that the read hangs together, row by row and against the matter's own file."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The matter was not read. %s" % NOTHING)
    mid, added = read["id"], read["added_by_the_company"]
    if asked_for and mid != asked_for:
        raise SystemExit("The message names %s and the matter that was read is %s. %s" % (asked_for, mid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for matter %s. %s" % (mid, NOTHING))
    faults = []
    kinds = [_kind_of(_plain(r.get("item")))[0] if isinstance(r, dict) else None for r in rows]
    shape = ["Claim", "Issues"] + [DEADLINE[0]] * kinds.count(DEADLINE[0]) + [HEARING[0]] * max(1, kinds.count(HEARING[0])) + \
        ([OPEN_ONE[0]] * kinds.count(OPEN_ONE[0]) or [OPEN_NONE[0]]) + ([SENT_ONE[0]] * kinds.count(SENT_ONE[0]) or [SENT_NONE[0]])
    if kinds != shape:
        faults.append("the rows are not the claim, the issues, the deadlines, the next hearing, the open points and the "
                      "privileged documents sent outside, in that order")
    for row, kind in zip(rows, kinds):
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        elif kind and row.get("standing") not in _kind_of(name)[1]:
            faults.append('the row %s has the standing "%s", which that row cannot have' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or not _plain(row.get("source")):
            faults.append("the row %s has no sentence, no rule or no document" % name)
        if row.get("standing") == "control point" and "names the record" not in str(row.get("sentence")):
            faults.append("the control point row %s does not say that it names the records only" % name)
    by_id = {d.get("id"): d for d in read.get("file") or [] if isinstance(d, dict)}
    named = {k: {_plain(r.get("item"))[len(k):] for r, kk in zip(rows, kinds) if kk == k and isinstance(r, dict)}
             for k in (OPEN_ONE[0], SENT_ONE[0])}
    opens = {i for i, d in by_id.items() if d.get("from_other_side") and d.get("asks_reply") and not d.get("replied_by")}
    sent = {e.get("document_id") for e in read.get("correspondence_log") or [] if isinstance(e, dict) and e.get("outside")
            and (by_id.get(e.get("document_id")) or {}).get("privileged")}
    if opens != named[OPEN_ONE[0]]:
        faults.append("the letters of the other side the file holds unanswered are not the open points the rows name")
    if sent != named[SENT_ONE[0]]:
        faults.append("the privileged documents the correspondence log shows as sent outside are not the ones the rows name")
    dated = [r.get("standing") != "rules silent" for r, k in zip(rows, kinds) if k == DEADLINE[0] and isinstance(r, dict)]
    if dated != sorted(dated, reverse=True):
        faults.append("a deadline with no date stands before a deadline with a date")
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    if faults:
        raise SystemExit("The system's summary of matter %s does not hang together: %s. %s" % (mid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the matter, the rows by mark, the control points, what to settle and
    who decides."""
    added = read["added_by_the_company"]
    out = ["Matter %s, %s; %s, the %s; the other side %s; forum %s; responsible lawyer %s; firm %s."
           % (read["id"], _plain(read.get("title")), _plain(read.get("entity")), _plain(read.get("company_side")),
              _plain(read.get("other_side")), _plain(read.get("forum")), _plain(read.get("responsible_lawyer")),
              _plain(read.get("firm"))),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append(("To settle first: %s. " % "; ".join(settle) if settle else "") +
               "Disputes counsel decides the next steps; no view is given on the merits.")
    return out


def save_body(read, asked_for=""):
    """The body of save_dispute_file_summary: one row for each row the system gives, with its item, sentence, document and
    mark as given, the system's proposal, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"item": _plain(r["item"]), "what_the_file_shows": _plain(r["sentence"]), "document": _plain(r["source"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    mid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal")] != [body[k] for k in ("rows", "proposal")]:
            raise SystemExit("The saved draft for matter %s, version %s, does not hold the rows and the proposal that were checked. "
                             "No reply was written. Read the dispute file summaries saved on the matter before relying on any "
                             "of them." % (mid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The legal system did not say that the summary of matter %s was saved. No reply was written." % mid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every date, count of days and sentence is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the dispute file summary is saved as a draft. Nothing was filed or "
                                        "sent." % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["source"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names MAT-4401"   prints the matter id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_matter_id(" ".join(sys.argv[1:])))
