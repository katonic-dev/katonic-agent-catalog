"""Privilege Review Check, the code steps of the workflow form. Plain Python, standard library only.

This form has no model step. The legal system's read gives every row of the check: one row for each document of the
batch with its author, recipients and date, the reasons it is flagged or not, the rule and the standing in the words of
the marks, a control point row after a flagged document already produced, and the proposal its rules give. The chat
form's instructions tell the model to judge no row again, to quote each sentence in full and to give the system's
proposal. So nothing is left for a model to judge. The code here does the rest:

find_batch_id(message)         the one review batch id in the message
checked_rows(read, asked_for)  holds the system's rows to the batch and to the order of its documents, or stops
save_body(read, asked_for)     the body of save_privilege_review_check
render_reply(read, saved)      the reply, in the shape the chat form's instructions set

read is what get_privilege_review_check returns and saved what save_privilege_review_check returns. A function that
cannot go on stops with plain sentences (SystemExit), and the step after it does not run. No step reads or writes a
document's contents: the read holds none.
"""
import json
import re
import sys

BATCH_ID = r"\bPRV-\d{4}\b(?!-)"
AUTHOR = "Privilege Review Check (workflow form)"
NOTHING = "Nothing was prepared or saved."
MARKS = ("flagged", "shared outside", "not flagged", "control point", "disagree", "rules silent")
DOCUMENT_MARKS = ("flagged", "shared outside", "not flagged", "disagree", "rules silent")
PRODUCED = "Produced before, "
ORDER = ((("rules silent",), "for disputes counsel, the rules do not cover it"),
         (("disagree",), "for disputes counsel, the records disagree"),
         (("control point",), "for disputes counsel, a control point first"),
         (("flagged", "shared outside"), "for disputes counsel, documents to review for privilege"))
OTHERWISE = "for disputes counsel, no document flagged"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
HEADING = "Draft privilege review check. For disputes counsel. Not issued."
COLUMNS = "| # | Document | Author, recipients and date | Reasons | Mark |"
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


def _day(iso):
    """A date the system stores as 2026-11-27 (or with a time after it), written 27 Nov 2026."""
    y, m, d = str(iso)[:10].split("-")
    return "%d %s %s" % (int(d), MONTHS[int(m) - 1], y)


def find_batch_id(message):
    """The one review batch id the message names (a document's id, PRV-4502-01, is not a batch). No id, or two different
    ids, stops the run."""
    found = sorted(set(re.findall(BATCH_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one review batch by its id, for example PRV-4501. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the batch that was read. Returns the rows in the system's order: one for each document of
    the batch in its order, and a control point row right after a flagged document already produced. Any fault stops the
    run before anything is saved. No flag is worked out here and no row is judged again: the code only checks that the read
    hangs together, row by row and against the batch's own documents."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The review batch was not read. %s" % NOTHING)
    bid, added = read["id"], read["added_by_the_company"]
    if asked_for and bid != asked_for:
        raise SystemExit("The message names %s and the batch that was read is %s. %s" % (asked_for, bid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for review batch %s. %s" % (bid, NOTHING))
    faults = []
    docs = [d for d in read.get("documents") or [] if isinstance(d, dict)]
    want = []
    for d in docs:
        want.append("%s, %s" % (d.get("id"), _plain(d.get("title"))))
        if d.get("produced"):
            want.append(PRODUCED + str(d.get("id")))
    items = [_plain(r.get("item")) if isinstance(r, dict) else None for r in rows]
    produced_rows = [x for x in items if x and x.startswith(PRODUCED)]
    if [x for x in items if not (x and x.startswith(PRODUCED))] != [x for x in want if not x.startswith(PRODUCED)]:
        faults.append("the rows are not the documents of the batch, one each, in the batch's order")
    by_doc = {"%s, %s" % (d.get("id"), _plain(d.get("title"))): d for d in docs}
    before = None
    for row, item in zip(rows, items):
        if not isinstance(row, dict):
            continue
        name = item or "(no name)"
        mark = row.get("standing")
        if mark not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, mark))
        elif name.startswith(PRODUCED):
            if mark != "control point" or before is None or before[0] != name[len(PRODUCED):] or before[1] == "not flagged":
                faults.append("the row %s is not a control point right after a flagged document of its own" % name)
            elif "names the record" not in str(row.get("sentence")):
                faults.append("the control point row %s does not say that it names the records only" % name)
        elif mark not in DOCUMENT_MARKS:
            faults.append('the row %s has the standing "%s", which a document cannot have' % (name, mark))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")) or not _plain(row.get("source")):
            faults.append("the row %s has no reasons, no rule or no author" % name)
        d = by_doc.get(name)
        if d is not None:
            if not _plain(row.get("source")).startswith(str(d.get("author"))):
                faults.append("the row %s does not give the author the batch holds" % name)
            before = (d.get("id"), mark)
    marks_of = {d.get("id"): rows[items.index(k)].get("standing") for k, d in by_doc.items() if k in items}
    for d in docs:
        mark, has = marks_of.get(d.get("id")), PRODUCED + str(d.get("id")) in produced_rows
        if d.get("produced") and mark in ("flagged", "shared outside", "disagree") and not has:
            faults.append("%s is flagged and was produced before, and no control point row follows it" % d.get("id"))
        if has and (not d.get("produced") or mark == "not flagged"):
            faults.append("a control point row follows %s, which is not a flagged document produced before" % d.get("id"))
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    proposal = added.get("proposal_the_rules_give")
    if proposal != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (proposal, proposal_of(marks)))
    if faults:
        raise SystemExit("The system's privilege check of review batch %s does not hang together: %s. %s"
                         % (bid, "; ".join(faults), NOTHING))
    return rows


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the batch, the rows by mark, the control points, what to settle and
    who decides. Names, dates and reasons only, never a document's contents."""
    added = read["added_by_the_company"]
    lawyers = read.get("lawyer_list") or {}
    out = ["Review batch %s on %s, %s; collected by %s on %s; checked against the lawyer list: the in-house lawyers %s and "
           "the firms' domains %s."
           % (read["id"], read.get("matter_id"), _plain(read.get("matter_title")), read.get("collected_by"),
              _day(read.get("collected_at")), ", ".join(lawyers.get("in_house_lawyers") or []) or "none",
              ", ".join(lawyers.get("firm_domains") or []) or "none"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append(("To settle first: %s. " % "; ".join(settle) if settle else "") +
               "Disputes counsel decides each document's privilege and whether it is released.")
    return out


def save_body(read, asked_for=""):
    """The body of save_privilege_review_check: one row for each row the system gives, with its document, author and
    recipients, reasons and mark as given, the system's proposal, and the summary."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    return {"rows": [{"document": _plain(r["item"]), "author_recipients_and_date": _plain(r["source"]),
                      "reasons": _plain(r["sentence"]), "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "drafted_by": AUTHOR}


def saved_draft(read, saved, body):
    """The draft the system says it saved, held to the body that was sent; None where the save waits for an approval."""
    bid = read["id"]
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if [draft.get(k) for k in ("rows", "proposal")] != [body[k] for k in ("rows", "proposal")]:
            raise SystemExit("The saved draft for review batch %s, version %s, does not hold the rows and the proposal that were "
                             "checked. No reply was written. Read the privilege review checks saved on the batch before "
                             "relying on any of them." % (bid, draft["version"]))
        return draft
    if "approval" in json.dumps(saved).lower():
        return None
    raise SystemExit("The legal system did not say that the check of review batch %s was saved. No reply was written." % bid)


def render_reply(read, saved):
    """The reply in the chat form's shape. Every author, recipient, date and reason is the system's, from the read."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read)
    rows = checked_rows(read)
    draft = saved_draft(read, saved, body)
    line = WAITS if draft is None else ("Saved: version %s of the privilege review check is saved as a draft. No privilege was "
                                        "decided and no document was released." % draft["version"])
    out = ["Summary"] + summary_lines(read, rows) + [line, "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["source"]), _plain(r["sentence"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                         prints the body of the save
    # python step.py "a message that names PRV-4501"   prints the batch id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(save_body(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_batch_id(" ".join(sys.argv[1:])))
