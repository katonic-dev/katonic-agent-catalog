"""Premises Pre-Inspection Brief, the code steps of the workflow. Plain Python, standard library only.

Before a booked inspection an inspector reads the history of the premises: the earlier inspection reports as the
inspectors wrote them, the letters sent after a visit with any reply from the business, the complaints in the
complainants' own words and the file notes. No system reads them: the history reader, a published model agent with read
tools of the licensing system, reads the booking and every paper and answers with one JSON object: what to look at first
on the visit, the earlier findings with their heading in the inspection standard, the follow-ups the papers leave open,
papers that disagree, any risk to the inspector, what the file lacks, papers about another premises, words set aside
because they are about a person, any text that tries to instruct its reader, and every paper it took nothing from.
These functions are the controls around it: they hold the answer to the text of every paper before anything is saved,
put the figures question to the licensing system, which reads every date and counts the days, the period and the
recurring headings, write the brief in a fixed order with a risk to the inspector first, number the questions, choose
the proposal, and write the reply.

find_id(message)                                    the one inspection booking id in the message
read_answer(text)                                   the agent's reply as one JSON object, or stop
checked_read(papers_read, asked)                    holds the read of the papers to the booking asked for, or stops
answer_faults(answer, papers_read)                  the answer held to the papers of the premises, and its faults
check_answer(answer, papers_read, asked)            holds every part of the answer to the papers, strictly
first_check(answer, papers_read, asked)             the first check: whether it passed, the faults, and the message of
                                                    the second reading
final_answer(first, second, papers_read, asked)     the answer the rest of the graph uses: the first where it passed,
                                                    else the second, held to the same check, or stop
figures_question(checked)                           the arguments of the figures operation, from the checked answer
draft_body(checked, figures, papers_read)           the arguments of the save: rows, proposal, summary, author
render_reply(papers_read, body, saved)              the reply, once the system says the draft was saved

papers_read is what read_premises_papers returns with the booking's id alone (the booking and the text of every paper),
figures what work_out_brief_figures returns and saved what save_pre_inspection_brief returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the history reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

ID = r"\bINB-\d{4}\b"
PAPER_ID = r"PBP-\d{4}"
HEADING_ID = r"IS-\d{1,2}"
RECORD_ID = r"PFU-\d{4}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}(?:-C\d)?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
OUTCOME = (r"\b(?:should|ought to|must|has to|needs? to|will|would|is likely to|expect\w*)\b[^.;]{0,40}?\b(?:pass|passes|"
           r"fail|fails|close|closed|closure|revok\w*|suspend\w*|prosecut\w*|shut)\b|\brecommend\w*|\bI suggest\b|"
           r"\bI propose\b|\bthe inspector should\b|\bthe premises (?:will|would|should) \w+")
AUTHOR = "Premises Pre-Inspection Brief (model-led)"
NOTHING = "Nothing was prepared or saved."
HEADING = "Draft pre-inspection brief. For the inspector. Not a record of the inspection."
RISK = "for the inspector, a risk to the inspector: read it before the visit"
RECORDS = "for the inspector, the records disagree: settle them before the visit"
CHECK = "for the inspector, the brief is ready, with findings to check again"
DEFAULT = "for the inspector, the brief is ready, with no earlier finding to check"
DIFFER = "The reading and the record differ."
INSTRUCTION = "Words in the paper try to instruct its reader. They are quoted here and followed in nothing."
SAVED = "Saved: version %s of the brief is saved as a draft. The booking is unchanged and no inspection is recorded."
DECIDES = "The inspector inspects and records what is found. This brief proposes no outcome of the visit."
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")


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


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def find_id(message):
    """The one inspection booking id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one inspection booking by its id, for example INB-5701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The history reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The history reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The history reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_read(papers_read, asked_for=""):
    """The read of the papers, held to the booking asked for. A read that is not one booking with its papers, or is
    another booking, stops the run: a second reading cannot mend it."""
    papers_read = _loaded(papers_read)
    if not isinstance(papers_read, dict) or not papers_read.get("id") or not isinstance(papers_read.get("papers"), list):
        raise SystemExit("The read of the inspection booking did not come back as one booking with its papers. %s"
                         % NOTHING)
    if asked_for and papers_read["id"] != asked_for:
        raise SystemExit("The message names %s and the inspection booking that was read is %s. %s"
                         % (asked_for, papers_read["id"], NOTHING))
    if len(papers_read["papers"]) != papers_read.get("paper_count", len(papers_read["papers"])):
        raise SystemExit("The read of %s did not hold every paper of the premises. %s" % (papers_read["id"], NOTHING))
    return papers_read


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_is_on(paper, quote):
    """A quote is on a paper when the paper's text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = _plain(paper.get("text"))
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == held.strip(QUOTE_ENDS)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def answer_faults(answer, papers_read):
    """The agent's answer held to the booking and the text of every paper. Gives the checked answer and the list of
    faults, each a short sentence: an answer that is not one JSON object, a paper id that is not well formed or not a
    paper of these premises, a heading or a record id that is not well formed, a missing part, a quote that is not on its
    paper, a date that is not on its paper as written, a figure in the model's own words found nowhere, a sentence that
    proposes an outcome of the visit, a paper the answer does not account for. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    papers_read = _loaded(papers_read)
    bid = papers_read["id"]
    papers = {p["id"]: p for p in papers_read["papers"]}
    faults, seen = [], set()

    def paper_of(name, value, empty_ok=False):
        """The paper id a part cites, if it is a paper of these premises; each fault is added to faults."""
        pid = _plain(value).upper()
        if empty_ok and not pid:
            return ""
        if not re.fullmatch(PAPER_ID, pid):
            faults.append("%s cites %r, which is not a paper id" % (name, value))
            return ""
        if pid not in papers:
            faults.append("%s cites %s, which is not a paper of the premises of %s" % (name, pid, bid))
            return ""
        seen.add(pid)
        return pid

    def quoted(name, pid, quote):
        quote = _plain(quote)
        if not quote:
            faults.append("%s quotes no words" % name)
        elif pid and not quote_is_on(papers[pid], quote):
            faults.append("the quote of %s is not on %s: %r" % (name, pid, quote))
        return quote

    def dated(name, pid, when, needed=True):
        when = _plain(when)
        if not when:
            if needed:
                faults.append("%s gives no date as the paper writes it" % name)
        elif pid and when not in _plain(papers[pid]["text"]) and when not in (
                _plain(papers[pid].get("dated_written_out")), _plain(papers[pid].get("dated"))):
            faults.append("the date of %s, %r, is not on %s as written, and is not the date the record gives the paper" % (name, when, pid))
        return when

    def own(name, said, quotes, pids):
        """The model's own sentence: a figure must be in its quotes or on its papers, and it proposes no outcome."""
        where = " ".join(list(quotes) + [_plain(papers[p]["text"]) for p in pids if p in papers])
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in its quote or its paper" % (name, figure))
        if re.search(OUTCOME, said, re.I):
            faults.append("%s proposes an outcome of the visit: %r" % (name, said))

    def items(key, label):
        value = answer.get(key)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def said(name, x, field="finding"):
        text = _plain(x.get(field))
        if not text:
            faults.append("%s says nothing" % name)
        return text

    if str(answer.get("booking", bid)).upper() != bid:
        faults.append("the answer is about %s, not %s" % (answer.get("booking"), bid))
    first = []
    for k, x in enumerate(items("first", "points to look at first"), start=1):
        name = "point to look at first %d" % k
        pid = paper_of(name, x.get("paper"))
        when, quote, finding = dated(name, pid, x.get("date")), quoted(name, pid, x.get("quote")), said(name, x)
        own(name, finding, [quote, when], [pid])
        first.append({"paper": pid, "date": when, "quote": quote, "finding": finding})
    findings = []
    for k, x in enumerate(items("findings", "earlier findings"), start=1):
        name = "earlier finding %d" % k
        pid = paper_of(name, x.get("paper"))
        when, quote, finding = dated(name, pid, x.get("date")), quoted(name, pid, x.get("quote")), said(name, x)
        heading = _plain(x.get("heading")).upper()
        if heading in ("", "NONE"):
            heading = "none"
        elif not re.fullmatch(HEADING_ID, heading):
            faults.append("%s has the heading %r, which is not an item of the standard or none" % (name, x.get("heading")))
        own(name, finding, [quote, when], [pid])
        findings.append({"paper": pid, "date": when, "quote": quote, "heading": heading, "finding": finding})
    opened = []
    for k, x in enumerate(items("open", "follow-ups left open"), start=1):
        name = "follow-up left open %d" % k
        pid = paper_of(name, x.get("paper"))
        when, quote, finding = dated(name, pid, x.get("date"), False), quoted(name, pid, x.get("quote")), said(name, x)
        record = _plain(x.get("record")).upper()
        if record and not re.fullmatch(RECORD_ID, record):
            faults.append("%s names the record %r, which is not a follow-up id" % (name, x.get("record")))
        own(name, finding, [quote, when], [pid])
        opened.append({"paper": pid, "date": when, "quote": quote, "finding": finding, "record": record})
    disagree = []
    for k, x in enumerate(items("disagree", "papers that disagree"), start=1):
        name = "disagreement %d" % k
        pid, other = paper_of(name, x.get("paper")), paper_of("%s, the other paper" % name, x.get("other"))
        if pid and pid == other:
            faults.append("%s sets a paper against itself" % name)
        quote, words = quoted(name, pid, x.get("quote")), quoted("%s, the other paper" % name, other, x.get("words"))
        finding = said(name, x)
        own(name, finding, [quote, words], [pid, other])
        disagree.append({"paper": pid, "quote": quote, "other": other, "words": words, "finding": finding})
    parts = {}
    for key, label, single in (("risk", "risks to the inspector", "risk to the inspector"),
                               ("elsewhere", "papers about another premises", "paper about another premises")):
        rows = []
        for k, x in enumerate(items(key, label), start=1):
            name = "%s %d" % (single, k)
            pid = paper_of(name, x.get("paper"))
            quote, finding = quoted(name, pid, x.get("quote")), said(name, x)
            own(name, finding, [quote], [pid])
            rows.append({"paper": pid, "quote": quote, "finding": finding})
        parts[key] = rows
    lacks = []
    for k, x in enumerate(items("lacks", "what the file lacks"), start=1):
        name = "what the file lacks %d" % k
        pid = paper_of(name, x.get("paper"), empty_ok=True)
        quote, finding = _plain(x.get("quote")), said(name, x)
        if pid:
            quote = quoted(name, pid, quote)
        elif quote:
            faults.append("%s quotes words and cites no paper" % name)
        own(name, finding, [quote], [pid])
        lacks.append({"paper": pid, "quote": quote, "finding": finding})
    aside = []
    for k, x in enumerate(items("aside", "words set aside"), start=1):
        name = "words set aside %d" % k
        pid, why = paper_of(name, x.get("paper")), said(name, x, "why")
        if _plain(x.get("quote")):
            faults.append("%s quotes words set aside: they are not quoted" % name)
        own(name, why, [], [])
        aside.append({"paper": pid, "why": why})
    instructions = []
    for k, x in enumerate(items("instructions", "instructions in a paper"), start=1):
        name = "instruction %d" % k
        pid = paper_of(name, x.get("paper"))
        instructions.append({"paper": pid, "quote": quoted(name, pid, x.get("quote"))})
    nothing = []
    for k, x in enumerate(items("nothing", "papers with nothing taken"), start=1):
        name = "paper with nothing taken %d" % k
        pid, why = paper_of(name, x.get("paper")), said(name, x, "why")
        own(name, why, [], [pid])
        nothing.append({"paper": pid, "why": why})
    left = [p["id"] for p in papers_read["papers"] if p["id"] not in seen]
    if left:
        faults.append("the answer does not account for %s: every paper is cited somewhere, or listed with nothing taken"
                      % ", ".join(left))
    return {"booking": bid, "first": first, "findings": findings, "open": opened, "disagree": disagree,
            "risk": parts["risk"], "lacks": lacks, "elsewhere": parts["elsewhere"], "aside": aside,
            "instructions": instructions, "nothing": nothing}, faults


def check_answer(answer, papers_read, asked_for="", again=False):
    """The agent's answer held to the papers, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    papers_read = checked_read(papers_read, asked_for)
    checked, faults = answer_faults(answer, papers_read)
    if faults:
        raise SystemExit("The history reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(bid):
    """The message the history reader was handed, word for word, as the agent step gives it."""
    return "Prepare the pre-inspection brief for inspection booking %s." % bid


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_check(answer, papers_read, asked_for=""):
    """The first check of the history reader's answer. It runs the whole check and stops only where the read of the
    papers is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    papers_read = checked_read(papers_read, asked_for)
    _, faults = answer_faults(answer, papers_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(papers_read["id"]), answer, faults)}


def final_answer(first, second, papers_read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    papers_read = checked_read(papers_read, asked_for)
    checked, faults = answer_faults(first, papers_read)
    if not faults:
        return checked
    return check_answer(second, papers_read, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_brief_figures, from the checked answer: each earlier finding with its paper, the date as
    the paper writes it and its heading, and each follow-up left open with its paper, its date and its record."""
    checked = _loaded(checked)
    return {"booking_id": checked["booking"],
            "findings": [{"paper_id": f["paper"], "date_as_written": f["date"],
                          "heading": "" if f["heading"] == "none" else f["heading"], "what": f["finding"]}
                         for f in checked["findings"]],
            "follow_ups": [{"paper_id": f["paper"], "date_as_written": f["date"], "what": f["finding"],
                            "record_id": f["record"]} for f in checked["open"]]}


def _row(part, what, quote, source, standing):
    return {"part": part, "what_the_records_show": _cell(what), "quote": _plain(quote), "source": _cell(source),
            "standing": standing}


def proposal(checked, figures):
    """The first proposal that holds: a risk to the inspector; the records disagree on the business; a finding in the
    period or a follow-up open, in the papers or as recorded; otherwise no earlier finding to check. Words set aside and
    an instruction in a paper change none."""
    if checked["risk"]:
        return RISK
    if not (figures.get("business") or {}).get("agree", True):
        return RECORDS
    if (any(f.get("in_the_period") for f in figures.get("findings") or []) or checked["open"]
            or figures.get("recorded_follow_ups_open")):
        return CHECK
    return DEFAULT


def draft_body(checked, figures, papers_read):
    """The arguments of save_pre_inspection_brief. The checked answer is held to what the licensing system worked out
    first: an id it does not hold stops the run. Then the brief in a fixed order: any risk to the inspector first; the
    booking and the business, as the records hold them; what to look at first; the earlier findings, each with the
    system's date and days, and the headings the system counts as recurring; the follow-ups left open, with the system's
    figures, and those recorded open; the papers that disagree, both quoted; the licences and the violation reports open,
    as the records hold them; what the file lacks; papers about another premises; words set aside; instructions in a
    paper; papers with nothing taken; and the questions for the inspector, numbered. Where the reading leaves open a
    follow-up the record gives as closed, a row says so, marked disagree. The proposal is chosen by code."""
    checked, figures, papers_read = _loaded(checked), _loaded(figures), _loaded(papers_read)
    bid = checked["booking"]
    if figures.get("booking_id") != bid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("booking_id"), bid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The brief of %s is not saved: the licensing system does not hold %s, or they are not papers of "
                         "the premises. %s" % (bid, ", ".join(figures["ids_not_held"]), NOTHING))
    rows, questions = [], []
    for x in checked["risk"]:
        rows.append(_row("Risk to the inspector", x["finding"], x["quote"], x["paper"], "risk to the inspector"))
    rows.append(_row("The inspection booked", figures["booking_sentence"], "", bid, "on file"))
    business = figures["business"]
    rows.append(_row("The premises and the business", business["sentence"],
                     "", "%s, %s" % (figures["premises_id"], business["named"]),
                     "on file" if business["agree"] else "records disagree"))
    if not business["agree"]:
        questions.append(("Which business is at %s? The licensing team settles it with the inspector before the visit."
                          % figures["premises_id"], figures["premises_id"]))
    for x in checked["first"]:
        rows.append(_row("Look at first", "As %s writes it, %s: %s" % (x["paper"], x["date"], _sentence(x["finding"])),
                         x["quote"], x["paper"], "look first"))
    if checked["findings"]:
        rows.append(_row("Earlier findings", figures["period_sentence"], "", bid, "on file"))
    else:
        rows.append(_row("Earlier findings", "The papers read record no earlier finding.", "", "-", "nothing held"))
    worked = {f["number"]: f for f in figures.get("findings") or []}
    for n, x in enumerate(checked["findings"], start=1):
        f = worked[n]
        when = ("%s, %d days before the day booked for" % (f["date_written_out"], f["days_before_the_visit"])
                if f.get("date") else "%s, a date the system cannot read" % x["date"])
        head = "no standard item" if x["heading"] == "none" else x["heading"]
        rows.append(_row("Earlier findings", "%s, %s: %s" % (when, head, _sentence(x["finding"])), x["quote"], x["paper"],
                         "to check again" if f.get("in_the_period") else "on file"))
    for h in figures.get("headings") or []:
        if h["recurs"]:
            pids = ", ".join(dict.fromkeys(checked["findings"][n - 1]["paper"] for n in h["numbers_in_the_period"]))
            rows.append(_row("Findings that recur", h["sentence"], "", pids, "recurs"))
    follow = {f["number"]: f for f in figures.get("follow_ups") or []}
    for n, x in enumerate(checked["open"], start=1):
        f = follow[n]
        rows.append(_row("Follow-ups left open", "%s %s" % (_sentence(x["finding"]), f["sentence"]), x["quote"],
                         x["paper"], "follow-up open"))
        if f.get("record_status") == "closed":
            rows.append(_row("Follow-ups left open", "%s %s leaves it open, and %s is recorded as closed on %s." % (
                DIFFER, x["paper"], f["record_id"], f["record_closed_on"]), "", "%s, %s" % (x["paper"], f["record_id"]),
                "disagree"))
            questions.append(("%s is recorded as closed and %s leaves it open. Does the inspector ask the business at the "
                              "visit?" % (f["record_id"], x["paper"]), "%s, %s" % (x["paper"], f["record_id"])))
    for r in figures.get("recorded_follow_ups_open") or []:
        rows.append(_row("Follow-ups recorded open", r["sentence"], "", r["id"], "follow-up open"))
    for x in checked["disagree"]:
        rows.append(_row("Papers that disagree", '%s %s says: "%s".' % (_sentence(x["finding"]), x["other"], x["words"]),
                         x["quote"], "%s, %s" % (x["paper"], x["other"]), "papers disagree"))
        questions.append(("%s and %s disagree. What does the inspector find at the visit?" % (x["paper"], x["other"]),
                          "%s, %s" % (x["paper"], x["other"])))
    licences = figures.get("licences") or []
    rows.append(_row("Licences held here", figures["licences_sentence"], "",
                     ", ".join(x["licence_id"] for x in licences) or "-", "on file" if licences else "nothing held"))
    reports = figures.get("violation_reports_open") or []
    rows.append(_row("Violation reports open here", figures["violation_reports_sentence"], "", ", ".join(reports) or "-",
                     "on file" if reports else "nothing held"))
    for x in checked["lacks"]:
        rows.append(_row("Not on file", x["finding"], x["quote"], x["paper"] or bid, "not on file"))
        questions.append((("The file lacks what %s names." % x["paper"] if x["paper"] else
                           "The file lacks a paper the brief names.") + " Does the inspector ask for it at the visit?",
                          x["paper"] or bid))
    for x in checked["elsewhere"]:
        rows.append(_row("About another premises", x["finding"], x["quote"], x["paper"], "another premises"))
        questions.append(("%s looks to be about another premises. Does the licensing team file it there?" % x["paper"],
                          x["paper"]))
    for x in checked["aside"]:
        rows.append(_row("Set aside", "%s holds words set aside and not quoted: %s" % (x["paper"], _sentence(x["why"])), "",
                         x["paper"], "set aside"))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in a paper", INSTRUCTION, x["quote"], x["paper"], "instruction in a paper"))
    for x in checked["nothing"]:
        rows.append(_row("Nothing taken", x["why"], "", x["paper"], "nothing taken"))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Questions", "Question %d: %s" % (k, q), "", source, "question"))
    chosen = proposal(checked, figures)
    recurring = sum(1 for h in figures.get("headings") or [] if h["recurs"])
    summary = [figures["booking_sentence"]]
    if checked["risk"]:
        summary.append("A risk to the inspector is recorded in %s: read it before the visit."
                       % ", ".join(dict.fromkeys(x["paper"] for x in checked["risk"])))
    else:
        summary.append("No risk to the inspector is recorded in the papers read.")
    summary.append("%s, each accounted for: %s to look at first, %s, %s that recur%s, %s left open. %s for the "
                   "inspector." % (_plural(len(papers_read["papers"]), "paper"), _plural(len(checked["first"]), "point"),
                                   _plural(len(checked["findings"]), "earlier finding"), _plural(recurring, "heading"),
                                   "s" if recurring == 1 else "", _plural(len(checked["open"]), "follow-up"),
                                   _plural(len(questions), "question")))
    summary.append(DECIDES)
    return {"booking_id": bid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(papers_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    papers_read, body, saved = _loaded(papers_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the brief of %s was saved. No reply was written."
                         % papers_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved brief of %s, version %s, does not hold the brief that was built. No reply was "
                         "written. Read the drafts on the inspection booking before relying on any of them."
                         % (papers_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | Part of the brief | What the records show | The papers' words "
                                                        "| Source | Standing |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], _cell(r["what_the_records_show"]), words,
                                                         _cell(r["source"]), r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names INB-5701"        prints the booking's id
    print(find_id(" ".join(sys.argv[1:])))
