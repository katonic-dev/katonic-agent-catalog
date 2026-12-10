"""Inspection Report Review, the code steps of the workflow. Plain Python, standard library only.

An inspector files notes, not rows: a paragraph or two for each area walked, a probe log or a measurement sheet, the
captions of the photographs and what the operator handed over. No system reads them: the report reader, a published
model agent with read tools of the licensing system, splits the notes into findings, puts each under the item of the
inspection standard it falls under or says that none covers it, gives each reading with the words that give it, names
the earlier reports of the premises that hold the same item, notes where a note and the log disagree, and quotes any
remark on a cause and any text that tries to instruct its reader. Its answer is one JSON object. These functions are the
controls around it: they check the answer against the report as filed before anything is saved, put the figures question
to the licensing system, which works out every severity, repeat, follow-up and date, choose the proposal and write the
reply.

find_report_id(message)                              the one inspection report id in the message
read_answer(text)                                    the agent's reply as one JSON object, or stop
checked_report(report_read, asked)                   holds the read of the report to the one asked for, or stops
answer_faults(answer, report_read)                   the answer held to the report as filed, and its faults
check_answer(answer, report_read, asked)             holds every part of the answer to the report as filed
first_check(answer, report_read, asked)              the first check: whether it passed, the faults, and the message
                                                     of the second reading
final_answer(first, second, report_read, asked)      the answer the rest of the graph uses: the first where it passed,
                                                     else the second, held to the same check, or stop
figures_question(checked)                            the arguments of the figures operation, from the checked answer
draft_body(checked, figures, report_read)            the arguments of the save: rows, proposal, summary, author
render_reply(report_read, body, saved)               the reply, once the system says the draft was saved

report_read is what get_inspection_report_as_filed returns, figures what work_out_inspection_figures returns and saved
what save_inspection_follow_up returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the report reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

REPORT_ID = r"\bINR-\d{4}\b"
ITEM = r"IS-\d{1,2}"
PART = r"[NLPH]\d"
ID = (r"\b(?:INR|FND|PRM|BUS|STF|LIC)-\d{4}\b|\bIS-\d{1,2}\b|\bFU-\d\b|\b(?:PL|PH)-\d{4}-\d\b|\b[NLPH]\d\b")
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Inspection Report Review (model-led)"
NOTHING = "Nothing was saved."
MANAGERS = {"food": "the environmental health manager", "building": "the building control officer"}
NOTE_MARKS = ("readings differ", "cause in the report", "instruction in the report", "nothing found")
SETTLE = ("records disagree", "standard silent")
DIFFER = "The reading and the sum differ."
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read that part of the report again with "
          "your tools and copy the words exactly as the inspector wrote them. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_report_id(message):
    """The one inspection report id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REPORT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one inspection report by its id, for example INR-5401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The report reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The report reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The report reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_report(report_read, asked_for=""):
    """The read of the report as filed, held to the report asked for. A read that is not one report, or is another
    report, stops the run: a second reading cannot mend it."""
    report_read = _loaded(report_read)
    if not isinstance(report_read, dict) or not report_read.get("id") or not isinstance(report_read.get("parts"), list):
        raise SystemExit("The read of the inspection report did not come back as one report with its parts. %s" % NOTHING)
    if asked_for and report_read["id"] != asked_for:
        raise SystemExit("The message names %s and the report that was read is %s. %s" % (asked_for, report_read["id"],
                                                                                         NOTHING))
    if report_read.get("kind") not in MANAGERS:
        raise SystemExit("%s is a %s report, and the follow-up is written only for a food or a building report. %s"
                         % (report_read["id"], report_read.get("kind"), NOTHING))
    return report_read


def quote_is_in(report_read, part, quote):
    """A quote is in a part when one line of it holds the words letter for letter, end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    found = [p for p in report_read["parts"] if p.get("part") == part]
    return bool(bare) and bool(found) and any(bare in _plain(line) for line in [found[0].get("title")] + found[0]["lines"])


def _figures_found(sentence, where):
    """The figures of a sentence of the model's own that are in none of the words given."""
    said = re.sub(ID, " ", _plain(sentence), flags=re.I)
    return [f for f in re.findall(FIGURE, said)
            if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), " ".join(where))]


def _quoted(value, report_read, where, label, faults, required=True):
    """One part and quote of the answer, held to the report as filed. Gives the part and the quote, plain."""
    value = value if isinstance(value, dict) else {}
    part, quote = _plain(value.get("part")).upper(), _plain(value.get("quote"))
    if not part and not quote and not required:
        return "", ""
    if not re.fullmatch(PART, part):
        faults.append("%s names the part %r, which is not a part id such as N1 or L1" % (label, value.get("part")))
    elif not any(p.get("part") == part for p in report_read["parts"]):
        faults.append("%s names the part %s, which %s does not hold" % (label, part, report_read["id"]))
    elif not quote:
        faults.append("%s quotes no words" % label)
    elif not quote_is_in(report_read, part, quote):
        faults.append("the quote of %s is not in part %s of %s: %r" % (label, part, report_read["id"], quote))
    where.append(quote)
    return part, quote


def answer_faults(answer, report_read):
    """The agent's answer held to the report as filed. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a mark off the list, an id or item that is not well formed, a
    missing part, a quote that is not in the part it cites, a reading not in its words, a figure in a sentence of the
    model's own found in none of the words it quotes. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    report_read = _loaded(report_read)
    rid = report_read["id"]
    faults = []
    if str(answer.get("report", rid)).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("report"), rid))
    findings, notes = answer.get("findings"), answer.get("notes", [])
    if not isinstance(findings, list):
        faults.append("the answer has no list of findings")
        findings = []
    if not isinstance(notes, list):
        faults.append("the notes of the answer are not a list")
        notes = []
    checked = []
    for n, f in enumerate(findings, start=1):
        f = f if isinstance(f, dict) else {}
        label = "finding %d" % n
        if f.get("finding") not in (n, str(n)):
            faults.append("finding %d is numbered %s" % (n, f.get("finding")))
        where = []
        part, quote = _quoted(f, report_read, where, label, faults)
        item = _plain(f.get("item")).upper()
        if item and not re.fullmatch(ITEM, item):
            faults.append("finding %d names the item %r, which is not an item id such as IS-3" % (n, f.get("item")))
        readings = []
        for k, r in enumerate(f.get("readings") or [], start=1):
            r = r if isinstance(r, dict) else {}
            rpart, rquote = _quoted(r, report_read, where, "reading %d of finding %d" % (k, n), faults)
            value = _plain(r.get("reading"))
            if not re.fullmatch(r"\d+(?:\.\d+)?", value):
                faults.append("reading %d of finding %d is %r, which is not a figure" % (k, n, r.get("reading")))
            elif rquote and not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(value), rquote):
                faults.append("reading %d of finding %d gives %s, which is not in the words it quotes" % (k, n, value))
            readings.append({"reading": value, "part": rpart, "quote": rquote})
        remedied = _quoted(f.get("remedied"), report_read, where, "the words put right of finding %d" % n, faults,
                           required=False)
        earlier = []
        for k, e in enumerate(f.get("earlier") or [], start=1):
            e = e if isinstance(e, dict) else {}
            eid = _plain(e.get("report")).upper()
            if not re.fullmatch(REPORT_ID, eid):
                faults.append("earlier report %d of finding %d is %r, which is not a report id" % (k, n, e.get("report")))
            elif eid == rid:
                faults.append("finding %d names %s itself as an earlier report" % (n, rid))
            epart, equote = _plain(e.get("part")).upper(), _plain(e.get("quote"))
            if not re.fullmatch(PART, epart) or not equote:
                faults.append("earlier report %d of finding %d gives no part and words" % (k, n))
            where.append(equote)
            earlier.append({"report": eid, "part": epart, "quote": equote})
        why = _plain(f.get("why"))
        if not why:
            faults.append("finding %d says nothing of why" % n)
        for figure in _figures_found(why, where):
            faults.append("finding %d gives the figure %s, which is in none of the words it quotes" % (n, figure))
        checked.append({"finding": n, "part": part, "quote": quote, "item": item, "why": why, "readings": readings,
                        "remedied": {"part": remedied[0], "quote": remedied[1]} if remedied[1] else {},
                        "earlier": earlier})
    rows = []
    for k, x in enumerate(notes, start=1):
        x = x if isinstance(x, dict) else {}
        mark = _plain(x.get("mark")).lower()
        label = "note %d" % k
        if mark not in NOTE_MARKS:
            faults.append("note %d has the mark %r, which is not on the list" % (k, x.get("mark")))
        try:
            number = int(x.get("finding", 0))
        except (TypeError, ValueError):
            number = -1
        if not 0 <= number <= len(checked):
            faults.append("note %d is about finding %s, which the answer does not name" % (k, x.get("finding")))
        where = []
        part, quote = _quoted(x, report_read, where, label, faults)
        said = _plain(x.get("note"))
        if not said:
            faults.append("note %d says nothing" % k)
        for figure in _figures_found(said, where):
            faults.append("note %d gives the figure %s, which is in none of the words it quotes" % (k, figure))
        if mark == "readings differ" and (number < 1 or number > len(checked) or len(checked[number - 1]["readings"]) < 2):
            faults.append("note %d says the readings of finding %s differ, and that finding gives fewer than two readings"
                          % (k, x.get("finding")))
        rows.append({"mark": mark, "finding": number, "part": part, "quote": quote, "note": said})
    nothing = [x for x in rows if x["mark"] == "nothing found"]
    if not checked and not nothing:
        faults.append("the answer gives no finding and no note marked nothing found")
    if checked and nothing:
        faults.append("the answer gives findings and a note marked nothing found")
    return {"report": rid, "findings": checked, "notes": rows}, faults


def check_answer(answer, report_read, asked_for="", again=False):
    """The agent's answer held to the report as filed, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    report_read = checked_report(report_read, asked_for)
    checked, faults = answer_faults(answer, report_read)
    if faults:
        raise SystemExit("The report reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(rid):
    """The message the report reader was handed, word for word, as the agent step gives it."""
    return "Review inspection report %s." % rid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, report_read, asked_for=""):
    """The first check of the report reader's answer. It runs the whole check and stops only where the read of the
    report is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    report_read = checked_report(report_read, asked_for)
    _, faults = answer_faults(answer, report_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(report_read["id"]), answer, faults)}


def final_answer(first, second, report_read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    report_read = checked_report(report_read, asked_for)
    checked, faults = answer_faults(first, report_read)
    if not faults:
        return checked
    return check_answer(second, report_read, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_inspection_figures, from the checked answer: the report's id, which the tool puts in
    the path, and each finding with its item, its readings with their parts and words, whether it was put right and
    the earlier reports named with their parts and words."""
    checked = _loaded(checked)
    return {"report_id": checked["report"],
            "findings": [{"finding": f["finding"], "item": f["item"] or None,
                          "readings": [{"reading_c": float(r["reading"]), "part": r["part"], "words": r["quote"]}
                                       for r in f["readings"]],
                          "put_right": bool(f["remedied"]),
                          "earlier": [{"report_id": e["report"], "part": e["part"], "words": e["quote"]}
                                      for e in f["earlier"]]} for f in checked["findings"]]}


def manager(report_read):
    return MANAGERS[report_read["kind"]]


def _quoted_words(quote, part):
    return '"%s" (%s)' % (_plain(quote), part)


def _finding_row(f, m, marked_differ):
    """One row of the draft for one finding: the reader's words and quotes, and the system's figures."""
    shows = ["%s %s." % (_sentence(f["why"]), _quoted_words(f["quote"], f["part"]))]
    if f["readings"]:
        shows.append("Readings: %s." % "; ".join("%s in %s" % (r["reading"], _quoted_words(r["quote"], r["part"]))
                                                 for r in f["readings"]))
    if f["remedied"]:
        shows.append("Put right: %s." % _quoted_words(f["remedied"]["quote"], f["remedied"]["part"]))
    differ = bool(m.get("readings_differ")) != marked_differ
    if differ:
        shows.append("%s The reader %s that the readings differ; the system finds that they %s." % (
            DIFFER, "notes" if marked_differ else "does not note", "differ" if m.get("readings_differ") else "agree"))
    shows.append(_sentence(m["sentence"]))
    if not m.get("standard_item"):
        item, earlier, mark = "-", "-", "no item covers it"
    else:
        item = ("%s, no severity applied" % m["standard_item"] if m.get("readings_differ")
                else "%s, %s" % (m["standard_item"], m.get("severity") or "no severity given"))
        named = ["%s on %s, %s month%s before, %s the window: %s" % (
            e["report_id"], e["inspected_written_out"], e["months_before"], "" if e["months_before"] == 1 else "s",
            "inside" if e["inside_the_window"] else "before", _quoted_words(q["quote"], q["part"]))
            for e, q in zip(m["earlier"], f["earlier"])] or ["no earlier report named"]
        earlier = "; ".join(named + ["the window starts %s" % m["repeat_window_starts_written_out"],
                                     "a repeat" if m.get("repeat") else "not a repeat"])
        mark = "readings differ" if m.get("readings_differ") else "finding"
    if differ:
        mark = "disagree"
    return {"finding": "Finding %d" % f["finding"], "what_the_report_shows": _cell(" ".join(shows)),
            "standard_item_and_severity": _cell(item), "earlier_findings_here": _cell(earlier),
            "proposed_follow_up": _plain(m["follow_up"]), "mark": mark, "part": f["part"], "quote": _plain(f["quote"])}


def _note_row(x):
    head = x["mark"][0].upper() + x["mark"][1:]
    return {"finding": "Finding %d" % x["finding"] if x["finding"] else "The report",
            "what_the_report_shows": _cell("%s: %s %s." % (head, _sentence(x["note"]), _quoted_words(x["quote"], x["part"]))),
            "standard_item_and_severity": "-", "earlier_findings_here": "-", "proposed_follow_up": "not a finding",
            "mark": x["mark"], "part": x["part"], "quote": _plain(x["quote"])}


def proposal(rows, report_read):
    """For the manager of the report's kind: nothing was found, a finding to settle first, or every finding has a
    follow-up. An instruction or a cause in the report changes no proposal."""
    findings = [r for r in rows if r["proposed_follow_up"] != "not a finding"]
    if not findings:
        return "for %s, nothing was found" % manager(report_read)
    settle = any(r["proposed_follow_up"] in SETTLE or r["mark"] == "disagree" for r in findings)
    return "for %s, %s" % (manager(report_read), "a finding to settle first" if settle else "every finding has a follow-up")


def draft_body(checked, figures, report_read):
    """The arguments of save_inspection_follow_up. The checked answer is held to what the licensing system worked out
    first: an id, a part or an item it does not hold, an item of another kind, an earlier report that is not of the
    premises or not before this inspection, or words not in the part of the earlier report they cite, stops the run.
    Then one row for each finding in the reader's words with the system's figures, one row for each note, the proposal
    chosen by code and a summary in the system's sentences."""
    checked, figures, report_read = _loaded(checked), _loaded(figures), _loaded(report_read)
    rid = checked["report"]
    if figures.get("report_id") != rid or report_read.get("id") != rid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("report_id"), rid, NOTHING))
    faults = []
    if figures.get("ids_not_held"):
        faults.append("the licensing system does not hold %s" % ", ".join(figures["ids_not_held"]))
    if figures.get("parts_not_held"):
        faults.append("the report does not hold the parts %s" % ", ".join(figures["parts_not_held"]))
    faults += list(figures.get("items_of_another_kind") or [])
    measures = figures.get("findings") or []
    if len(measures) != len(checked["findings"]):
        faults.append("the figures give %d findings and the answer %d" % (len(measures), len(checked["findings"])))
    for m in measures:
        for e in m.get("earlier") or []:
            if not e.get("held"):
                continue
            if not e.get("same_premises"):
                faults.append("finding %d names %s, which is not a report of the same premises" % (m["finding"], e["report_id"]))
            elif not e.get("before_this_inspection"):
                faults.append("finding %d names %s, which is not before this inspection" % (m["finding"], e["report_id"]))
            elif not e.get("words_found"):
                faults.append("the words finding %d quotes from %s are not in part %s of it" % (m["finding"], e["report_id"],
                                                                                              e.get("part")))
    if faults:
        raise SystemExit("The follow-up of %s is not saved: %s. %s" % (rid, "; ".join(faults), NOTHING))
    differ = {x["finding"] for x in checked["notes"] if x["mark"] == "readings differ"}
    rows = [_finding_row(f, m, f["finding"] in differ) for f, m in zip(checked["findings"], measures)]
    rows += [_note_row(x) for x in checked["notes"] if x["mark"] != "readings differ"]
    chosen = proposal(rows, report_read)
    return {"report_id": rid, "rows": rows, "proposal": chosen, "summary": "\n".join(summary_lines(report_read, figures, rows)),
            "drafted_by": AUTHOR}


def summary_lines(report_read, figures, rows):
    """At most six lines; the Saved line is written once the system has said the draft was saved."""
    r, inspector = report_read, report_read.get("inspector") or {}
    lines = ["%s, a %s report: %s %s at %s, %s; inspected by %s %s, %s, on %s, filed %s; %s." % (
        r["id"], r["kind"], r.get("business_id"), r.get("business_name"), r.get("premises_id"), r.get("premises_address"),
        inspector.get("id"), inspector.get("name"), inspector.get("role"), r.get("inspected_written_out"),
        r.get("filed_written_out"), r.get("purpose"))]
    found = [x for x in rows if x["proposed_follow_up"] != "not a finding"]
    lines.append("%d finding%s read from the notes; the licensing system worked out the follow-up of each."
                 % (len(found), "" if len(found) == 1 else "s") if found else
                 "The report records no finding, so there is nothing to follow up.")
    why = {"records disagree": "the readings differ", "standard silent": "no item covers it"}
    settle = ["%s, %s" % (x["finding"], "the reading and the sum differ" if x["mark"] == "disagree"
                          else why[x["proposed_follow_up"]])
              for x in rows if x["mark"] == "disagree" or x["proposed_follow_up"] in SETTLE]
    if settle:
        lines.append("To settle first: %s." % "; ".join(settle))
    elif found:
        lines.append("Every finding has a follow-up.")
    if any(x["mark"] == "instruction in the report" for x in rows):
        lines.append("The report holds words that try to instruct its reader. They are quoted and followed in nothing.")
    who = manager(report_read)
    if found:
        lines.append("%s decides on each follow-up and considers any notice%s." % (
            who[0].upper() + who[1:], ", and settles %s first" % " and ".join(s.split(",")[0] for s in settle) if settle else ""))
    return [_plain(line) for line in lines]


def render_reply(report_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    report_read, body, saved = _loaded(report_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the follow-up of %s was saved. No reply was written."
                         % report_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved follow-up of %s, version %s, does not hold the follow-up that was built. No reply was "
                         "written. Read the follow-ups on the report before relying on any of them."
                         % (report_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the follow-up is saved as a draft. No notice was served and no visit booked." % draft["version"],
        "", "Draft inspection follow-up. For %s. Not issued." % manager(report_read),
        "", "| # | Finding | What the report shows | Standard item and severity | Earlier findings here | Proposed follow-up |",
        "|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s |" % (n, r["finding"], r["what_the_report_shows"], r["standard_item_and_severity"],
                                                r["earlier_findings_here"], r["proposed_follow_up"])
            for n, r in enumerate(body["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names INR-5401"        prints the report id
    print(find_report_id(" ".join(sys.argv[1:])))
