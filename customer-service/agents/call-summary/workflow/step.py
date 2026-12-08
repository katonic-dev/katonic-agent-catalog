"""Call Summary, the code steps of the workflow. Plain Python, standard library only.

A call ends and its transcript is recorded. No system reads the words: the call reader, a published model agent with
read tools of the support system, reads the transcript, goes back for the orders and tickets the call names, finds the
reason for the call, each commitment the adviser made with the follow-up recorded for it, each promise of money or goods,
what was left open and the outcome, proposes the reason and outcome codes and writes the after-call note. Its answer is
one JSON object. These functions are the controls around it: they hold every quote to the transcript lines it cites and
every code to the list before anything is saved, put the check question to the support system, which works out the
identity check, the follow-ups recorded and the records behind each promise, hold every figure to the transcript and the
records, choose the proposal and write the reply. The adviser checks the note and records it.

find_call_id(message)                              the one call id in the message
read_answer(text)                                  the agent's reply as one JSON object, or stop
check_answer(answer, call_read, codes, asked)      holds every part of the answer to the transcript and the codes
check_question(checked)                            the arguments of the check operation, from the checked answer
draft_body(checked, call_read, checks)             the arguments of the save: rows, proposal, codes, note, summary, author
render_reply(call_read, body, saved)               the reply, once the system says the draft was saved

call_read is what get_call_transcript returns, codes what list_call_codes returns, checks what work_out_call_checks
returns and saved what save_call_note returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.
"""
import json
import re
import sys

CALL_ID = r"\bCALL-\d{4}\b"
ID = r"\b(?:CALL|ORD|TKT|CUS|CNT|RFD)-\d{3,4}\b|\b(?:RSN|OUT)-\d\b"
PERSON = r"\bEMP-\d{4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Call Summary (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft after-call note. For the adviser who took the call. Nothing is recorded on the ticket."
FINDING_MARKS = ("reason", "record named", "commitment, follow-up recorded", "commitment, no follow-up recorded",
                 "money or goods promised", "open question", "outcome")
QUOTED_MARKS = ("reason", "commitment, follow-up recorded", "commitment, no follow-up recorded",
                "money or goods promised", "open question")
COMMITMENT_MARKS = ("commitment, follow-up recorded", "commitment, no follow-up recorded")
MOOD_WORDS = ("angry", "annoyed", "upset", "frustrated", "irate", "happy", "pleased", "satisfied", "unhappy",
              "mood", "sentiment", "tone of voice", "emotional", "calm", "rude", "polite")
NOT_COVERED = "for the adviser, the rules do not cover it"
DISAGREE = "for the adviser, the records disagree"
CONTROL = "for the adviser, a control point first"
FOLLOW_UP = "for the adviser: a follow-up to record first"
READY = "for the adviser: note ready to check"
QUOTE_ENDS = " .,;:!?\"'"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _ids(text):
    return [x.upper() for x in re.findall(ID, str(text or ""), re.I)]


def _lines_of(value):
    """The line numbers a finding cites, from a list of numbers or a text such as "5, 6"."""
    if isinstance(value, list):
        value = " ".join(str(x) for x in value)
    return [int(x) for x in re.findall(r"\d+", str(value or ""))]


def find_call_id(message):
    """The one call the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the builder's
    test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(CALL_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one call by its id, for example CALL-4301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The call reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The call reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The call reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def quote_in_lines(call_read, lines, quote):
    """A quote is in the lines it cites when one of them holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    texts = [_plain(x["text"]) for x in call_read["lines"] if x["line"] in lines]
    return bool(bare) and any(bare in t for t in texts)


def check_answer(answer, call_read, codes, asked_for=""):
    """The agent's answer held to the transcript as read and to the codes. Every fault is named in one sentence and the
    run stops: a mark off the list, an id that is not well formed, a line that is not in the transcript, a quote that is
    not in the lines it cites, a commitment on a line the adviser did not speak, a code off the list, an adviser named, a
    word about the caller's mood, a missing part."""
    answer = read_answer(answer) if isinstance(answer, str) else answer
    call_read, codes = _loaded(call_read), _loaded(codes)
    if not isinstance(call_read, dict) or not call_read.get("id") or not isinstance(call_read.get("lines"), list):
        raise SystemExit("The read of the call did not come back as one transcript. %s" % NOTHING)
    cid = call_read["id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the call that was read is %s. %s" % (asked_for, cid, NOTHING))
    reasons = {c["id"] for c in (codes or {}).get("reason_codes", [])}
    outcomes = {c["id"] for c in (codes or {}).get("outcome_codes", [])}
    speakers = {x["line"]: x["speaker"] for x in call_read["lines"]}
    faults = []
    if str(answer.get("call", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("call"), cid))
    reason, outcome = _plain(answer.get("reason")).upper(), _plain(answer.get("outcome")).upper()
    if reason not in reasons:
        faults.append("the reason code %r is not one of the reason codes" % answer.get("reason"))
    if outcome not in outcomes:
        faults.append("the outcome code %r is not one of the outcome codes" % answer.get("outcome"))
    note = str(answer.get("note") or "").strip()
    if not note:
        faults.append("the answer has no note")
    findings = answer.get("findings")
    if not isinstance(findings, list) or not findings:
        faults.append("the answer has no finding")
        findings = []
    rows = []
    for k, f in enumerate(findings, start=1):
        f = f if isinstance(f, dict) else {}
        mark, finding, quote = _plain(f.get("mark")).lower(), _plain(f.get("finding")), _plain(f.get("quote"))
        source = _plain(f.get("source")) or "-"
        lines = _lines_of(f.get("lines"))
        if mark not in FINDING_MARKS:
            faults.append("finding %d has the mark %r, which is not on the list" % (k, f.get("mark")))
        if not finding:
            faults.append("finding %d says nothing" % k)
        tokens = [t for t in re.split(r"[,;\s]+", source) if t and t != "-"]
        for token in tokens:
            if not re.fullmatch(ID, token.upper()):
                faults.append("finding %d cites %s, which is not a well formed id" % (k, token))
        for n in lines:
            if n not in speakers:
                faults.append("finding %d cites line %d, which is not in the transcript" % (k, n))
        if quote and not quote_in_lines(call_read, lines, quote):
            faults.append("the quote of finding %d is not in the lines it cites: %r" % (k, quote))
        if mark in QUOTED_MARKS and not quote:
            faults.append("finding %d is marked %s and quotes no words" % (k, mark))
        if mark in COMMITMENT_MARKS + ("money or goods promised",):
            if len(lines) != 1:
                faults.append("finding %d is marked %s and must cite one line" % (k, mark))
            elif speakers.get(lines[0]) != "adviser":
                faults.append("finding %d is marked %s on line %d, which the adviser did not speak" % (k, mark, lines[0]))
        rows.append({"mark": mark, "finding": finding, "lines": lines, "quote": quote,
                     "source": ", ".join(t.upper() for t in tokens) or "-"})
    for mark in ("reason", "outcome"):
        count = sum(1 for r in rows if r["mark"] == mark)
        if count != 1:
            faults.append("the answer must have one finding marked %s, and it has %d" % (mark, count))
    said = " ".join([note] + [r["finding"] for r in rows])
    if re.search(PERSON, said, re.I):
        faults.append("the answer names an employee, and a note names no adviser")
    moods = [w for w in MOOD_WORDS if re.search(r"\b%s\b" % re.escape(w), said, re.I)]
    if moods:
        faults.append("the answer reads the caller's mood (%s), and a note does not" % ", ".join(moods))
    if faults:
        raise SystemExit("The call reader's answer is refused: %s. %s" % ("; ".join(faults), NOTHING))
    return {"call": cid, "reason_code": reason, "outcome_code": outcome, "note": note, "findings": rows}


def check_question(checked):
    """The arguments of work_out_call_checks, from the checked answer: the records named, the commitment lines, the lines
    promising money or goods, and every other id or code the answer cites."""
    checked = _loaded(checked)
    rows = checked["findings"]
    records = []
    for r in rows:
        if r["mark"] == "record named":
            for i in _ids(r["source"]):
                if i[:4] in ("ORD-", "TKT-") and i not in records:
                    records.append(i)
    cited = []
    for r in rows:
        for i in _ids(r["source"]):
            if i != checked["call"] and i not in records and i not in cited:
                cited.append(i)
    for code in (checked["reason_code"], checked["outcome_code"]):
        if code not in cited:
            cited.append(code)
    return {"call_id": checked["call"], "records": records,
            "commitment_lines": [r["lines"][0] for r in rows if r["mark"] in COMMITMENT_MARKS],
            "money_lines": [r["lines"][0] for r in rows if r["mark"] == "money or goods promised"],
            "cited_ids": cited}


def _numbers(text):
    """Every figure in a text as a number, commas taken out, so 976.00 and 976.0 are the same figure."""
    out = set()
    for figure in re.findall(FIGURE, str(text or "")):
        try:
            out.add(float(figure.replace(",", "")))
        except ValueError:
            pass
    return out


def figure_faults(where, text, what):
    """Each figure in a text of the model's own (its ids taken out) that is found nowhere in the transcript, the records
    or the quote, by its letters or by its value."""
    said = re.sub(ID, " ", str(text or ""), flags=re.I)
    values = _numbers(where)
    faults = []
    for figure in re.findall(FIGURE, said):
        if re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(figure), where):
            continue
        try:
            if float(figure.replace(",", "")) in values:
                continue
        except ValueError:
            pass
        faults.append("%s gives the figure %s, which is found nowhere in the call or the records" % (what, figure))
    return faults


def proposal(rows, checks):
    """The first proposal that holds."""
    marks = {r["mark"] for r in rows}
    if "third party on the call" in marks:
        return NOT_COVERED
    if marks & {"order on the ticket differs", "record of another customer"}:
        return DISAGREE
    if marks & {"identity checked after an account detail", "no refund or credit record", "recording gap"}:
        return CONTROL
    if "commitment, no follow-up recorded" in marks:
        return FOLLOW_UP
    return READY


def draft_body(checked, call_read, checks):
    """The arguments of save_call_note. The checked answer is held to what the support system worked out first: an id it
    does not hold, a line not in the transcript, a commitment whose follow-up is not as the system finds it, or a figure
    found in neither the transcript nor the records cited stops the run. Then the agent's findings in its own words, the
    system's rows (the identity check, a part not recorded, a third party, an order on the ticket that differs, a record
    of another customer, the record behind each promise of money or goods), the proposal chosen by code and a summary in
    the system's sentences."""
    checked, call_read, checks = _loaded(checked), _loaded(call_read), _loaded(checks)
    if checks.get("call_id") != checked["call"]:
        raise SystemExit("The checks worked out are for %s, not %s. %s" % (checks.get("call_id"), checked["call"], NOTHING))
    faults = []
    rows = checked["findings"]
    if checks.get("ids_not_held"):
        faults.append("the support system does not hold %s" % ", ".join(checks["ids_not_held"]))
    if checks.get("lines_not_held"):
        faults.append("the transcript holds no line %s" % ", ".join(str(x) for x in checks["lines_not_held"]))
    follow = {c["line"]: c for c in checks.get("commitments") or []}
    for r in rows:
        if r["mark"] not in COMMITMENT_MARKS:
            continue
        c = follow.get(r["lines"][0])
        if c is None:
            continue
        wanted = "commitment, follow-up recorded" if c.get("follow_up") else "commitment, no follow-up recorded"
        if r["mark"] != wanted:
            faults.append("line %d: %s The answer marks %s" % (r["lines"][0], c["sentence"], r["mark"]))
    held = [rec["record"] for rec in checks.get("records") or [] if rec.get("record")]
    where = " ".join([x["text"] for x in call_read["lines"]] + [json.dumps(held)])
    for k, r in enumerate(rows, start=1):
        faults += figure_faults(where + " " + r["quote"], r["finding"], "finding %d" % k)
    faults += figure_faults(where, checked["note"], "the note")
    if faults:
        raise SystemExit("The note on %s is not saved: %s. %s" % (checked["call"], "; ".join(faults), NOTHING))
    saved = []
    for r in rows:
        finding, source = r["finding"], r["source"]
        c = follow.get(r["lines"][0]) if r["mark"] in COMMITMENT_MARKS else None
        if c:
            # the system's sentence on the follow-up stands beside the model's own words
            finding = _plain("%s %s" % (finding, c["sentence"]))
            if c.get("follow_up") and c["follow_up"]["ticket_id"] not in source:
                source = c["follow_up"]["ticket_id"] if source == "-" else "%s, %s" % (source, c["follow_up"]["ticket_id"])
        saved.append({"mark": r["mark"], "finding": finding, "lines": ", ".join(str(n) for n in r["lines"]) or "-",
                      "quote": r["quote"], "source": source})
    system = [{"mark": checks["identity"]["standing"], "finding": _plain(checks["identity"]["sentence"]), "lines": "-",
               "quote": "", "source": "-"}]
    for gap in checks.get("recording_gaps") or []:
        system.append({"mark": "recording gap", "finding": _plain(gap), "lines": "-", "quote": "", "source": "-"})
    third = checks.get("third_party") or {}
    if third.get("present"):
        system.append({"mark": "third party on the call", "finding": _plain(third["sentence"]),
                       "lines": str(third["first_line"]), "quote": "", "source": "-"})
    ticket = checks.get("order_on_ticket") or {}
    if ticket.get("differs"):
        system.append({"mark": "order on the ticket differs", "finding": _plain(ticket["sentence"]), "lines": "-",
                       "quote": "", "source": ", ".join(x for x in (ticket.get("ticket_id"), ticket.get("order_id")) if x)})
    for rec in checks.get("records") or []:
        if rec.get("held") and not rec.get("of_the_customer"):
            system.append({"mark": "record of another customer", "finding": _plain(rec["sentence"]), "lines": "-",
                           "quote": "", "source": rec["id"]})
    for m in checks.get("money") or []:
        held_ids = m.get("refund_requests_held") or []
        system.append({"mark": "refund or credit record held" if held_ids else "no refund or credit record",
                       "finding": _plain(m["sentence"]), "lines": str(m["line"]), "quote": "",
                       "source": ", ".join(held_ids + list(m.get("orders") or [])) or "-"})
    all_rows = saved + system
    chosen = proposal(all_rows, checks)
    summary = [_plain("%s, %s, %s: %s %s." % (checked["call"], checks["started_written_out"], checks["duration_written_out"],
                                              checks["customer_id"], checks["customer_name"])),
               _plain(checks["sentence"]),
               "Codes proposed: reason %s, outcome %s." % (checked["reason_code"], checked["outcome_code"])]
    return {"call_id": checked["call"], "rows": all_rows, "proposal": chosen, "reason_code": checked["reason_code"],
            "outcome_code": checked["outcome_code"], "note": checked["note"], "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


def render_reply(call_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    call_read, body, saved = _loaded(call_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The support system did not say that the note on %s was saved. No reply was written."
                         % call_read.get("id"))
    keys = ("rows", "proposal", "reason_code", "outcome_code", "note", "summary")
    if any(draft.get(k) != body[k] for k in keys) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved note on %s, version %s, does not hold the note that was built. No reply was written. "
                         "Read the notes on the call before relying on any of them." % (call_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the note is saved as a draft on %s. Nothing is recorded on the ticket; the adviser checks "
        "the note and records it." % (draft["version"], call_read["id"]),
        "", HEADING, "", "| # | Finding | Lines | The call's words | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, _cell(r["finding"]), _cell(r["lines"]), words,
                                                         _cell(r["source"]), r["mark"]))
    out += ["", "Note: " + _plain(body["note"]), "",
            "Codes proposed: reason %s, outcome %s." % (body["reason_code"], body["outcome_code"]),
            "", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py "a message that names CALL-4301"        prints the call id
    print(find_call_id(" ".join(sys.argv[1:])))
