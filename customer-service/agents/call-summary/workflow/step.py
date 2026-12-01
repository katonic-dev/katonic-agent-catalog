"""Call Summary, the code steps of the workflow form. Plain Python, standard library only.

This form has one model step. The support system's read gives every row of the check: the call, the identity check,
each record the transcript names, the order on the ticket, each commitment with the follow-up recorded for it, a promise
of money or goods, a recording gap and a third party, each with the rule, the standing in the words of the marks and the
system's sentence, and then the proposal its rules give. What the read does not give is the note: the reason for the
call, what was agreed and what is open. A model writes those three parts, each statement with the transcript lines it
rests on, and code holds every statement to those lines. The code here does the rest:

find_call_id(message)             the one call id in the message
checked_rows(read, asked_for)     holds the system's rows to the call that was read and to the rules' order, or stops
question(read, asked_for)         the call as the model reads it: the transcript line by line and each commitment
checked_note(read, answer)        holds the model's note to the transcript and to the commitments, or stops
save_body(read, answer, asked)    the body of save_call_summary, with the note
render_reply(read, answer, saved) the reply, in the shape the chat form's instructions set

read is what get_call_summary returns, answer what the model step returns and saved what save_call_summary returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CALL_ID = r"\bCALL-\d{4}\b"
RECORD_ID = r"\b[A-Z]{2,4}-\d{3,4}\b"
FIGURE = r"\d+(?:[.:,]\d+)*"
AUTHOR = "Call Summary (workflow form)"
NOTHING = "Nothing was written or saved."
KINDS = ((r"Call", "A", ("CN-1",)), (r"Identity", "I", ("CN-2",)), (r"(?:ORD|TKT)-\d{4}", "R", ("CN-3",)),
         (r"Order on the ticket", "D", ("CN-7",)), (r"Commitment, line \d+", "K", ("CN-4",)), (r"Commitments", "Z", ("CN-4",)),
         (r"Money or goods", "G", ("CN-5",)), (r"Recording gap", "P", ("CN-6",)), (r"Third party", "X", ("CN-8",)))
SHAPE = r"AIR*D?(K+|Z)GP*X?"   # the rules' order (CN-9)
MARKS = ("listed", "met", "not met", "found", "nothing found", "does not apply", "control point", "disagree", "rules silent")
ORDER = ((("rules silent",), "for the adviser, the rules do not cover it"),
         (("disagree",), "for the adviser, the records disagree"),
         (("control point",), "for the adviser, a control point first"),
         (("not met",), "for the adviser: a follow-up to record first"))
OTHERWISE = "for the adviser: note ready to check"
SETTLE = ("disagree", "rules silent")   # marks a person settles before deciding
CONTROL_WORDS = ("names the records only",)
DISAGREE_WORDS = ("Neither is chosen",)
PARTS = ("reason", "agreed", "open")
LONGEST = 300          # letters in one statement of the note
MOST = 5               # statements under agreed, and under open
NOT_SAID = ("the note is recorded", "note was recorded", "has been refunded", "was refunded", "has been credited",
            "was credited", "has been replaced", "should have", "failed to", "mistake", "careless", "blame", "at fault",
            "lied", "dishonest")
HEADING = "Draft after-call note. For the adviser. Not recorded."
NOTE_HEADING = "After-call note"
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


def _offset(seconds):
    """A time from the start of the call, as the system writes it: 2:30."""
    minutes, rest = divmod(int(seconds), 60)
    return "%d:%02d" % (minutes, rest)


def find_call_id(message):
    """The one call id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CALL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one call by its id, for example CALL-0000. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def proposal_of(marks):
    """The proposal the rules give for these marks: the first group in ORDER that is among them."""
    for group, proposal in ORDER:
        if any(m in marks for m in group):
            return proposal
    return OTHERWISE


def kind_of(item):
    """The letter of a row's kind, by what it names, and the rules a row of that kind is measured by."""
    for pattern, letter, rules in KINDS:
        if re.fullmatch(pattern, str(item or "")):
            return letter, rules
    return "?", ()


def checked_rows(read, asked_for=""):
    """Hold the system's rows to the call that was read. Returns the rows in the rules' order. Any fault stops the run
    before anything is saved. No figure is worked out here and no row is judged again: the code only checks that the read
    hangs together."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id") or not isinstance(read.get("lines"), list) \
            or not isinstance(read.get("added_by_the_company"), dict):
        raise SystemExit("The call was not read. %s" % NOTHING)
    cid, added = read["id"], read["added_by_the_company"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the call that was read is %s. %s" % (asked_for, cid, NOTHING))
    rows = added.get("rule_measures")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("The system gave no rows for %s. %s" % (cid, NOTHING))
    faults = []
    items = [r.get("item") if isinstance(r, dict) else None for r in rows]
    letters = "".join(kind_of(i)[0] for i in items)
    named = [i for i in items if kind_of(i)[0] == "R"]
    promised = ["Commitment, line %s" % c.get("line") for c in added.get("commitments") or [] if isinstance(c, dict)]
    if not re.fullmatch(SHAPE, letters) or named != list(added.get("records_named") or []) \
            or [i for i in items if kind_of(i)[0] == "K"] != promised:
        faults.append("the rows are not one for each check in the rules' order")
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = _plain(row.get("item")) or "(no name)"
        rules = kind_of(row.get("item"))[1]
        if row.get("standing") not in MARKS:
            faults.append('the row %s has the standing "%s", which is not a mark' % (name, row.get("standing")))
        if not _plain(row.get("sentence")) or not _plain(row.get("rule")):
            faults.append("the row %s has no sentence or no rule" % name)
        elif rules and row.get("rule") not in rules:
            faults.append("the row %s is measured by %s, which is not its rule" % (name, row.get("rule")))
        if row.get("standing") == "control point" and not any(w in str(row.get("sentence")) for w in CONTROL_WORDS):
            faults.append("the control point row %s does not say that it names the records only" % name)
        if row.get("standing") == "disagree" and not any(w in str(row.get("sentence")) for w in DISAGREE_WORDS):
            faults.append("the row %s marked disagree does not say that neither record is chosen" % name)
    for c in added.get("commitments") or []:
        n = c.get("line") if isinstance(c, dict) else None
        if not isinstance(n, int) or not 0 < n <= len(read["lines"]) or read["lines"][n - 1].get("text") != c.get("text"):
            faults.append("the commitment of line %s is not that line of the transcript" % n)
    marks = [r.get("standing") for r in rows if isinstance(r, dict)]
    if added.get("proposal_the_rules_give") != proposal_of(marks):
        faults.append('the proposal "%s" is not the one the marks give, "%s"' % (added.get("proposal_the_rules_give"), proposal_of(marks)))
    if faults:
        raise SystemExit("The system's check of call %s does not hang together: %s. %s" % (cid, "; ".join(faults), NOTHING))
    return rows


def question(read, asked_for=""):
    """The call as the model step reads it, as JSON text: the call's own row, the transcript line by line with its
    number, time and speaker, each commitment with whether a follow-up is recorded for it, and any part not recorded."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    follow = {r["item"]: r["standing"] for r in rows if kind_of(r["item"])[0] == "K"}
    return json.dumps({
        "call_id": read["id"], "call": rows[0]["sentence"],
        "lines": [{"line": n, "at": _offset(x.get("at_second", 0)), "speaker": x.get("speaker"), "text": x.get("text")}
                  for n, x in enumerate(read["lines"], start=1)],
        "commitments": [{"line": c["line"], "follow_up_recorded": "yes" if follow.get("Commitment, line %s" % c["line"]) == "met" else "no"}
                        for c in read["added_by_the_company"].get("commitments") or []],
        "not_recorded": [r["sentence"] for r in rows if r["item"] == "Recording gap"]}, ensure_ascii=False)


def _answer(answer):
    """The model's answer as a Python value: JSON text, with a code fence around it taken off. A model step may hand its
    reply on as a value with the text under "text"; the text is the answer."""
    if isinstance(answer, dict) and isinstance(answer.get("text"), str) and "call_id" not in answer:
        answer = answer["text"]
    if isinstance(answer, str):
        text = answer.strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
        try:
            answer = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    if not isinstance(answer, dict):
        raise SystemExit("The model's answer is not one JSON object. Nothing was saved.")
    return answer


def _statement_faults(read, part, statement):
    """What is wrong with one statement of the note: its words, the lines it cites, and every id and figure in it, which
    must be in the lines it cites (an id may also be the call's own customer, contact or ticket)."""
    lines = read["lines"]
    if not isinstance(statement, dict):
        return ["%s holds something that is not a statement" % part]
    says, cited = statement.get("says"), statement.get("lines")
    faults = []
    if not isinstance(says, str) or not says.strip() or len(says) > LONGEST or "\n" in says or "|" in says:
        return ["a statement under %s is empty, longer than %d letters, or holds a line break or a vertical bar" % (part, LONGEST)]
    if not isinstance(cited, list) or not cited or any(not isinstance(n, int) or isinstance(n, bool) or not 0 < n <= len(lines) for n in cited) \
            or len(set(cited)) != len(cited):
        return ['the statement "%s" cites no line, or a line the transcript does not hold' % says]
    source = " ".join(str(lines[n - 1].get("text")) for n in cited)
    known = set(re.findall(RECORD_ID, source)) | {read.get("customer_id"), read.get("contact_id"), read.get("ticket_id"), read["id"]}
    for ident in re.findall(RECORD_ID, says):
        if ident not in known:
            faults.append('the statement "%s" names %s, which the lines it cites and the call do not hold' % (says, ident))
    have = re.findall(FIGURE, re.sub(RECORD_ID, " ", source))
    for figure in re.findall(FIGURE, re.sub(RECORD_ID, " ", says)):
        if figure not in have:
            faults.append('the statement "%s" gives %s, which the lines it cites do not hold' % (says, figure))
    for words in NOT_SAID:
        if words in says.lower():
            faults.append('the statement "%s" says "%s"' % (says, words))
    return faults


def checked_note(read, answer):
    """Hold the model's note to the call. Returns {"reason": statement, "agreed": [...], "open": [...]}. Any fault stops
    the run before anything is saved."""
    read, answer = _loaded(read), _answer(answer)
    checked_rows(read)
    faults = []
    if answer.get("call_id") != read["id"]:
        faults.append("the answer is for %s, not %s" % (answer.get("call_id"), read["id"]))
    if set(answer) - {"call_id"} != set(PARTS):
        faults.append("the answer does not hold the reason, what was agreed and what is open, and nothing else")
    reason, agreed, still_open = answer.get("reason"), answer.get("agreed"), answer.get("open")
    if not isinstance(agreed, list) or not isinstance(still_open, list) or len(agreed) > MOST or len(still_open) > MOST:
        faults.append("what was agreed and what is open are not each a list of at most %d statements" % MOST)
        agreed, still_open = [], []
    for part, statements in (("reason", [reason]), ("agreed", agreed), ("open", still_open)):
        for statement in statements:
            faults += _statement_faults(read, part, statement)
    if not faults:
        speakers = {read["lines"][n - 1].get("speaker") for n in reason["lines"]}
        if not speakers & {"caller", "third party"}:
            faults.append("the reason cites no line the caller said")
        rows = {r["item"]: r["standing"] for r in read["added_by_the_company"]["rule_measures"]}
        for c in read["added_by_the_company"].get("commitments") or []:
            where = "agreed" if rows.get("Commitment, line %s" % c["line"]) == "met" else "open"
            if not any(c["line"] in s["lines"] for s in (agreed if where == "agreed" else still_open)):
                faults.append("the commitment of line %s is not under %s" % (c["line"], "what was agreed" if where == "agreed"
                                                                            else "what is open, as a follow-up to record"))
    if faults:
        raise SystemExit("The note for %s does not hold to the call: %s. Nothing was saved." % (read["id"], "; ".join(faults)))
    return {"reason": reason, "agreed": agreed, "open": still_open}


def note_lines(read, note):
    """The note as the adviser reads it: the reason, each thing agreed and each thing open, each with the lines it rests
    on, and any part of the call not recorded."""
    def cites(statement):
        return "; ".join("line %d at %s" % (n, _offset(read["lines"][n - 1].get("at_second", 0))) for n in statement["lines"])

    out = ["Reason: %s (%s)" % (_plain(note["reason"]["says"]), cites(note["reason"]))]
    out += ["Agreed: %s (%s)" % (_plain(s["says"]), cites(s)) for s in note["agreed"]] or ["Agreed: nothing noted."]
    out += ["Open: %s (%s)" % (_plain(s["says"]), cites(s)) for s in note["open"]] or ["Open: nothing noted."]
    out += ["Recording gap: %s" % _plain(r["sentence"]) for r in read["added_by_the_company"]["rule_measures"]
            if r.get("item") == "Recording gap"]
    return out


def summary_lines(read, rows):
    """The lines of the summary above the Saved line: the case, the rows by mark, the control points, who decides."""
    added = read["added_by_the_company"]
    out = ["After-call note of %s, %s; ticket %s; wrap-up code %s."
           % (read["id"], _plain(rows[0]["sentence"]).rstrip("."), read.get("ticket_id") or "none linked",
              read.get("wrap_up") or "none"),
           "The rows by mark: %s" % _plain(added.get("standings_sentence"))]
    control = [r["item"] for r in rows if r["standing"] == "control point"]
    if control:
        out.append("Control point: %s. Each row names the records that hold it, and no person is accused." % "; ".join(control))
    settle = [r["item"] for r in rows if r["standing"] in SETTLE]
    out.append("The adviser checks the note and records it on the ticket%s." % ((", after settling: " + "; ".join(settle)) if settle else ""))
    return [_plain(x) for x in out]


def save_body(read, answer, asked_for=""):
    """The body of save_call_summary: one row for each row the system gives, with its check, sentence, rule and mark as
    given, the system's proposal, the summary and the note the model wrote and code held to the call."""
    read = _loaded(read)
    rows = checked_rows(read, asked_for)
    note = checked_note(read, answer)
    return {"rows": [{"check": _plain(r["item"]), "what_the_records_show": _plain(r["sentence"]), "rule": _plain(r["rule"]),
                      "mark": r["standing"]} for r in rows],
            "proposal": read["added_by_the_company"]["proposal_the_rules_give"],
            "summary": " ".join(summary_lines(read, rows)), "note": "\n".join(note_lines(read, note)), "drafted_by": AUTHOR}


def saved_line(read, saved, body):
    """The Saved line. A save the platform holds for an administrator's approval is said to wait. A save that was applied
    must hold the rows, the proposal and the note that were sent, or no reply is written."""
    if isinstance(saved, dict) and saved.get("applied") is True and isinstance(saved.get("draft"), dict) and saved["draft"].get("version"):
        draft = saved["draft"]
        if draft.get("rows") != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("note") != body["note"] \
                or saved.get("call_id") != read["id"]:
            raise SystemExit("The saved draft for %s, version %s, does not hold the rows, the proposal and the note that were "
                             "checked. No reply was written. Read the notes saved on the call before relying on any of them."
                             % (read["id"], draft["version"]))
        return "Saved: version %s of the after-call note is saved as a draft. Nothing was recorded on the ticket." % draft["version"]
    if "approval" in json.dumps(saved).lower():
        return WAITS
    raise SystemExit("The support system did not say that the note of call %s was saved. No reply was written." % read["id"])


def render_reply(read, answer, saved):
    """The reply in the chat form's shape: the summary, the table, the note under its heading, the proposal."""
    read, saved = _loaded(read), _loaded(saved)
    body = save_body(read, answer)
    rows = checked_rows(read)
    out = ["Summary"] + summary_lines(read, rows) + [saved_line(read, saved, body), "", HEADING, "", COLUMNS, RULE_LINE]
    out += ["| %d | %s | %s | %s | %s |" % (n, _plain(r["item"]), _plain(r["sentence"]), _plain(r["rule"]), r["standing"])
            for n, r in enumerate(rows, start=1)]
    out += ["", NOTE_HEADING] + body["note"].split("\n") + ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py read.json                       prints the question for the model
    # python step.py read.json answer.json           prints the body of the save
    # python step.py "Summarise call CALL-0000."     prints the call id
    if len(sys.argv) in (2, 3) and sys.argv[1].endswith(".json"):
        read = json.load(open(sys.argv[1], encoding="utf-8"))
        if len(sys.argv) == 2:
            print(question(read))
        else:
            print(json.dumps(save_body(read, json.load(open(sys.argv[2], encoding="utf-8"))), indent=1))
    else:
        print(find_call_id(" ".join(sys.argv[1:])))
