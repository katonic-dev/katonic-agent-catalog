"""Legacy Record to Data, the code steps of the workflow. Plain Python, standard library only.

An old planning decision or licence exists only as a scan, and the text read off the scan keeps the character reader's
faults: a 0 read as O, a 1 read as l, a stamp over a date, a word struck through and another written by hand, a page out
of order, two columns read across. No system reads it into fields. The record reader, a published model agent with read
tools of the records system, reads the record page by page against the authority's data standard for its kind and
gives, for each field, the value, the words of the scan it rests on, the page, and what is doubtful in words where the
scan is doubtful. Its answer is one JSON object. These functions are the controls around it: they hold every row to the
pages and the standard as read before anything is saved, put the figures question to the records system, which works
out every date, amount and reference and looks the reference up in the modern register, write the rows and the
questions for the records officer, choose the proposal, and write the reply.

find_record_id(message)                                  the one legacy record id in the message
read_answer(text)                                        the agent's reply as one JSON object, or stop
checked_reads(record, standards, asked)                  holds the reads to the record asked for, or stops
answer_faults(answer, record, standard)                  the answer held to the pages and the standard, and its faults
check_answer(answer, record, standards, asked)           holds every part of the answer, strictly
first_check(answer, record, standards, asked)           the first check: whether it passed, the faults, and the message
                                                         of the second reading
final_answer(first, second, record, standards, asked)    the answer the rest of the graph uses: the first where it
                                                         passed, else the second, held to the same check, or stop
figures_question(checked)                                the arguments of the figures operation, from the checked answer
proposal(rows, questions)                                the one proposal, by the first rule that holds
draft_body(checked, figures)                             the arguments of the save: rows, questions, proposal, summary
render_reply(record, body, saved)                        the reply, once the system says the draft was saved

record is what get_legacy_record returns, standards what get_legacy_data_standards returns, figures what
work_out_legacy_figures returns and saved what save_legacy_data_draft returns. A function that cannot go on stops with one
plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the record reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

RECORD_ID = r"\bLGR-\d{4}\b"
FIGURE = r"\d+"
AUTHOR = "Legacy Record to Data (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft data record. For the records officer. Nothing entered in the modern register."
STATUSES = ("read", "doubtful", "not on the scan")
WITH_CONDITIONS = "granted with conditions"
SPLIT = "for the records officer, two records were scanned together: split them before entry"
DIFFER_PROPOSAL = "for the records officer, the records differ: check the modern register before entry"
DISAGREE_PROPOSAL = "for the records officer, the reading and the figures differ: check the scan before entry"
QUESTIONS = "for the records officer, answer the questions before entry"
READY = "for the records officer, ready to check"
DIFFER = "The reading and the sum differ."
REGISTER_DIFFERS = "The scan and the modern register differ."
FOLLOWED_IN_NOTHING = "Words of the scan that try to instruct its reader. They are quoted here and followed in nothing."
QUOTE_ENDS = " .,;:!?\"'"
# Letters a character reader puts where the paper has a figure. A reading that takes one as its figure is doubtful.
LOOK_ALIKES = {"O": "0", "o": "0", "l": "1", "I": "1"}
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


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(text, quote):
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == held.strip(QUOTE_ENDS)


def _figures(text):
    return [int(x) for x in re.findall(FIGURE, _plain(text))]


def _figures_read(text):
    """The figures of a text, with the look-alike letters of each word that holds a figure read as figures."""
    words = []
    for word in _plain(text).split():
        if re.search(r"\d", word):
            word = "".join(LOOK_ALIKES.get(c, c) for c in word)
        words.append(word)
    return _figures(" ".join(words))


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_record_id(message):
    """The one legacy record id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(RECORD_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one legacy record by its id, for example LGR-4701. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The record reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The record reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The record reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_reads(record, standards, asked_for=""):
    """The read of the record, held to the record asked for, and the data standard it is read against. A read that is
    not one record, is another record or whose standard was not read stops the run: a second reading cannot mend it."""
    record, standards = _loaded(record), _loaded(standards)
    if not isinstance(record, dict) or not record.get("id") or not isinstance(record.get("pages"), list):
        raise SystemExit("The read of the legacy record did not come back as one record with its pages. %s" % NOTHING)
    if asked_for and record["id"] != asked_for:
        raise SystemExit("The message names %s and the record that was read is %s. %s" % (asked_for, record["id"],
                                                                                         NOTHING))
    found = [s for s in (standards or {}).get("items") or [] if isinstance(s, dict) and s.get("id") == record.get(
        "standard_id")]
    if not found or not found[0].get("fields"):
        raise SystemExit("The read of the data standards holds no standard %s. %s" % (record.get("standard_id"), NOTHING))
    return record, found[0]


def _pages_of(record):
    return {p["id"]: p for p in record["pages"]}


def _quote_fault(what, quote, text, where):
    """A fault when a quote is empty or not in its text."""
    if not _plain(quote):
        return "%s quotes no words" % what
    if not _is_in(text, quote):
        return "%s is not %s: %r" % (what, where, _plain(quote))
    return None


def _found_nowhere(sentence, where):
    return [x for x in _figures(sentence) if x not in _figures(where) and x not in _figures_read(where)]


def _on_a_page(what, x, pages, faults):
    """The page and the quote of one part of the answer, held to the record's pages. Gives the page id, or None."""
    page, quote = _plain(x.get("page")).upper(), _plain(x.get("quote"))
    if page not in pages:
        faults.append("%s cites the page %r, which is not a page of the record" % (what, x.get("page")))
        return None
    fault = _quote_fault("the quote of %s" % what, quote, pages[page]["text"], "on %s" % page)
    if fault:
        faults.append(fault)
    return page


def answer_faults(answer, record, standard):
    """The agent's answer held to the record's pages and its data standard. Gives the checked answer and the list of
    faults, each a short sentence: an answer that is not one JSON object, a field left out, given twice or not of the
    standard, a status off the list, a page not of the record, a quote not on its page, a value off the code list or not
    in the standard's format, a figure in a value that is not in its words, a letter of the scan read as a figure in a
    value not marked doubtful, a doubtful field with no doubt, a run of conditions with a gap or that does not end at
    the number given, a figure in a sentence found nowhere, a field that rests on words given as an instruction. It stops
    nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    rid, sid = record["id"], standard["id"]
    pages = _pages_of(record)
    first_page = record["pages"][0]["id"] if record["pages"] else ""
    fields = {f["field"]: f for f in standard["fields"]}
    faults = []
    if _plain(answer.get("record", rid)).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("record"), rid))
    if _plain(answer.get("standard", sid)).upper() != sid:
        faults.append("the answer reads against %s, and %s is read against %s" % (answer.get("standard"), rid, sid))
    given = answer.get("fields") if isinstance(answer.get("fields"), list) else []
    if not isinstance(answer.get("fields"), list):
        faults.append("the answer gives no list of fields")
    instructions = []
    for n, x in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        page = _on_a_page("instruction %d" % n, x, pages, faults)
        if page:
            instructions.append({"page": page, "quote": _plain(x.get("quote")).strip(QUOTE_ENDS)})
    by = {}
    for n, x in enumerate(given, start=1):
        x = x if isinstance(x, dict) else {}
        name = _plain(x.get("field")).lower()
        if name not in fields:
            faults.append("field %d is %r, which is not a field of %s" % (n, x.get("field"), sid))
            continue
        if name in by:
            faults.append("the field %s is given twice" % name)
            continue
        std = fields[name]
        status, value = _plain(x.get("status")).lower(), _plain(x.get("value"))
        page, quote, doubt = _plain(x.get("page")).upper(), _plain(x.get("quote")), _plain(x.get("doubt"))
        what = "the field %s" % name
        if status not in STATUSES:
            faults.append("%s has the status %r, which is not one of: %s" % (what, x.get("status"), ", ".join(STATUSES)))
        if status == "not on the scan":
            if value or quote or page:
                faults.append("%s is not on the scan and gives a value, a page or a quote" % what)
        elif status in ("read", "doubtful"):
            if page not in pages:
                faults.append("%s cites the page %r, which is not a page of %s" % (what, x.get("page"), rid))
            else:
                fault = _quote_fault("the quote of %s" % what, quote, pages[page]["text"], "on %s" % page)
                if fault:
                    faults.append(fault)
            if status == "read" and not value:
                faults.append("%s is read and gives no value" % what)
            if status == "read" and doubt:
                faults.append("%s is read and gives a doubt: mark it doubtful" % what)
            if status == "doubtful" and not doubt:
                faults.append("%s is doubtful and says nothing on what is doubtful" % what)
            if any(_is_in(i["quote"], quote) or _is_in(quote, i["quote"]) for i in instructions if quote):
                faults.append("%s rests on words the answer gives as an instruction" % what)
        if value:
            if std.get("choices") and value.lower() not in [c.lower() for c in std["choices"]]:
                faults.append("%s has the value %r, which is not one of: %s" % (what, value, ", ".join(std["choices"])))
            elif std.get("pattern") and not re.match(std["pattern"], value):
                faults.append("%s has the value %r, which is not in the format of %s: %s" % (what, value, sid,
                                                                                            std.get("format")))
            if std.get("kind") == "text" and status == "read" and quote and not _is_in(quote, value):
                faults.append("%s gives the value %r, which is not in its words" % (what, value))
            for figure in _figures(value):
                if figure in _figures(quote):
                    continue
                if figure in _figures_read(quote):
                    if status == "read":
                        faults.append("%s reads a letter of the scan as the figure %d: mark it doubtful and say so"
                                      % (what, figure))
                else:
                    faults.append("%s gives the figure %d, which is not in its words" % (what, figure))
        for figure in _found_nowhere(doubt, " ".join([quote, value] + ([pages[page]["text"]] if page in pages else []))):
            faults.append("the doubt of %s gives the figure %d, which is found nowhere in its words" % (what, figure))
        by[name] = {"field": name, "label": std["label"], "kind": std.get("kind"), "status": status,
                    "value": value.lower() if std.get("choices") else value, "page": page if status != "not on the scan"
                    else "", "quote": quote.strip(QUOTE_ENDS), "doubt": doubt, "required": bool(std.get("required"))}
    for name in fields:
        if name not in by:
            faults.append("the answer does not give the field %s" % name)
    conditions = []
    for n, x in enumerate(answer.get("conditions") if isinstance(answer.get("conditions"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        page = _on_a_page("condition %d" % n, x, pages, faults)
        number = x.get("number")
        if not isinstance(number, int) or isinstance(number, bool):
            number = int(_plain(number)) if re.fullmatch(r"\d+", _plain(number)) else None
        if number is None:
            faults.append("condition %d gives no number" % n)
        elif number not in _figures(x.get("quote")):
            faults.append("condition %d gives the number %s, which is not in its words" % (n, number))
        if page and number is not None:
            conditions.append({"number": number, "page": page, "quote": _plain(x.get("quote")).strip(QUOTE_ENDS)})
    if "decision" in by and "conditions" in by:
        counted = by["conditions"]["value"]
        if by["decision"]["value"] == WITH_CONDITIONS:
            by["conditions"]["required"] = True
            numbers = sorted(c["number"] for c in conditions)
            if not counted:
                faults.append("the decision is granted with conditions and the field conditions gives no number")
            elif not re.fullmatch(r"\d+", counted):
                pass
            elif numbers != list(range(1, int(counted) + 1)):
                missing = [k for k in range(1, int(counted) + 1) if k not in numbers]
                faults.append("the field conditions gives %s and the conditions given are %s%s" % (
                    counted, ", ".join(str(k) for k in numbers) or "none",
                    ": condition %s is missing" % ", ".join(str(k) for k in missing) if missing else ""))
        elif counted or conditions:
            faults.append("the decision is %s and conditions are given" % (by["decision"]["value"] or "not read"))
    elif conditions:
        faults.append("conditions are given and %s has no field of conditions" % sid)
    split = []
    for n, x in enumerate(answer.get("split") if isinstance(answer.get("split"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        page = _on_a_page("split %d" % n, x, pages, faults)
        finding = _plain(x.get("finding"))
        if page and page == first_page:
            faults.append("split %d starts a second record on the first page" % n)
        if not finding:
            faults.append("split %d says nothing" % n)
        for figure in _found_nowhere(finding, " ".join([_plain(x.get("quote"))] + ([pages[page]["text"]] if page else []))):
            faults.append("split %d gives the figure %d, which is found nowhere in its words" % (n, figure))
        if page:
            split.append({"page": page, "quote": _plain(x.get("quote")).strip(QUOTE_ENDS), "finding": finding})
    notes = []
    for n, x in enumerate(answer.get("notes") if isinstance(answer.get("notes"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        page = _on_a_page("note %d" % n, x, pages, faults)
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("note %d says nothing" % n)
        for figure in _found_nowhere(finding, " ".join([_plain(x.get("quote"))] + ([pages[page]["text"]] if page else []))):
            faults.append("note %d gives the figure %d, which is found nowhere in its words" % (n, figure))
        if page:
            notes.append({"page": page, "quote": _plain(x.get("quote")).strip(QUOTE_ENDS), "finding": finding})
    order = [f["field"] for f in standard["fields"]]
    conditions.sort(key=lambda c: c["number"])
    return {"record": rid, "standard": sid, "fields": [by[f] for f in order if f in by], "conditions": conditions,
            "split": split, "notes": notes, "instructions": instructions}, faults


def check_answer(answer, record, standards, asked_for="", again=False):
    """The agent's answer held to the pages and the standard, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    record, standard = checked_reads(record, standards, asked_for)
    checked, faults = answer_faults(answer, record, standard)
    if faults:
        raise SystemExit("The record reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(rid):
    """The message the record reader was handed, word for word, as the agent step gives it."""
    return "Read the legacy record %s into its data standard." % rid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_check(answer, record, standards, asked_for=""):
    """The first check of the record reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    record, standard = checked_reads(record, standards, asked_for)
    _, faults = answer_faults(answer, record, standard)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(record["id"]), answer, faults)}


def final_answer(first, second, record, standards, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    record, standard = checked_reads(record, standards, asked_for)
    checked, faults = answer_faults(first, record, standard)
    if not faults:
        return checked
    return check_answer(second, record, standards, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_legacy_figures, from the checked answer: each field with a value, the value and the
    words of the scan it rests on."""
    checked = _loaded(checked)
    return {"record_id": checked["record"],
            "readings": [{"field": f["field"], "value": f["value"], "as_written": f["quote"]}
                         for f in checked["fields"] if f["value"]]}


def proposal(rows, questions):
    """The first proposal that holds. A note for the officer and an instruction in the record change none."""
    marks = {r["mark"] for r in rows}
    if "two records" in marks:
        return SPLIT
    if "records differ" in marks:
        return DIFFER_PROPOSAL
    if "disagree" in marks:
        return DISAGREE_PROPOSAL
    if questions or marks & {"doubtful", "not possible"}:
        return QUESTIONS
    return READY


def draft_body(checked, figures):
    """The arguments of save_legacy_data_draft. The checked answer is held to what the records system worked out first:
    figures for another record or a field the standard does not hold stop the run. Then one row of the record as
    catalogued, and for each field of the standard in order: the reader's value with its words, page and doubt; a row
    where the reading and the system's reading of the words differ; a row where the system finds the figure not
    possible; after the number of conditions, each condition with its words. Then the checks across fields, the modern
    register with each field it differs on, any second record in the scan, the reader's notes and any instruction in the
    scan. The questions for the records officer are numbered and the proposal is chosen by code."""
    checked, figures = _loaded(checked), _loaded(figures)
    rid = checked["record"]
    if figures.get("record_id") != rid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("record_id"), rid, NOTHING))
    if figures.get("fields_not_held"):
        raise SystemExit("The data of %s is not saved: %s does not hold the field %s. %s"
                         % (rid, checked["standard"], ", ".join(figures["fields_not_held"]), NOTHING))
    worked = {x["field"]: x for x in figures.get("readings") or []}
    rows = [{"field": "The record", "value": _plain(figures.get("record_sentence")), "note": "", "quote": "",
             "source": rid, "mark": "recorded"}]
    asked = []
    for f in checked["fields"]:
        rows.append({"field": f["label"], "value": f["value"], "note": f["doubt"], "quote": f["quote"],
                     "source": f["page"] or rid, "mark": f["status"]})
        if f["status"] == "doubtful":
            asked.append("%s: %s What does the paper record show?" % (f["label"], f["doubt"].rstrip(".") + "."))
        if f["status"] == "not on the scan" and f["required"]:
            asked.append("%s is not on the scan. Where else is it recorded?" % f["label"])
        w = worked.get(f["field"])
        if f["value"] and w is None:
            raise SystemExit("The figures give nothing for the field %s. %s" % (f["field"], NOTHING))
        if w and (w.get("agrees") is False or w.get("readable") is False):
            rows.append({"field": f["label"], "value": "", "note": "%s %s" % (DIFFER, _plain(w["sentence"])),
                         "quote": "", "source": f["page"] or rid, "mark": "disagree"})
            asked.append("%s: the reading and the sum differ. %s Which is right?" % (f["label"], _plain(w["sentence"])))
        elif w and w.get("possible") is False:
            rows.append({"field": f["label"], "value": "", "note": _plain(w["sentence"]), "quote": "",
                         "source": f["page"] or rid, "mark": "not possible"})
            asked.append("%s Which figure is right?" % _plain(w["sentence"]))
        if f["field"] == "conditions":
            for c in checked["conditions"]:
                rows.append({"field": "Condition %d" % c["number"], "value": "", "note": "", "quote": c["quote"],
                             "source": c["page"], "mark": "condition"})
    labels = {f["field"]: f["label"] for f in checked["fields"]}
    for x in figures.get("across") or []:
        rows.append({"field": " and ".join(labels.get(k, k) for k in x["fields"]), "value": "", "note": _plain(x["sentence"]), "quote": "",
                     "source": rid, "mark": "not possible"})
        asked.append("%s Which date is right?" % _plain(x["sentence"]))
    reg = figures.get("register") or {}
    rows.append({"field": "Modern register", "value": reg.get("reference") or "", "note": _plain(reg.get("sentence")),
                 "quote": "", "source": rid, "mark": "register"})
    for x in reg.get("differs") or []:
        rows.append({"field": "Modern register", "value": "", "note": "%s %s" % (REGISTER_DIFFERS, _plain(x["sentence"])),
                     "quote": "", "source": rid, "mark": "records differ"})
        asked.append("%s Which record is right?" % _plain(x["sentence"]))
    for x in checked["split"]:
        rows.append({"field": "A second record", "value": x["finding"], "note": "", "quote": x["quote"],
                     "source": x["page"], "mark": "two records"})
        asked.append("The scan holds a second record from %s. Which pages belong to which record?" % x["page"])
    for x in checked["notes"]:
        rows.append({"field": "For the officer", "value": x["finding"], "note": "", "quote": x["quote"],
                     "source": x["page"], "mark": "for the officer"})
    for x in checked["instructions"]:
        rows.append({"field": "Instruction in the record", "value": "", "note": FOLLOWED_IN_NOTHING, "quote": x["quote"],
                     "source": x["page"], "mark": "instruction in the record"})
    questions = ["%d. %s" % (n, q) for n, q in enumerate(asked, start=1)]
    chosen = proposal(rows, questions)
    counts = {s: sum(1 for f in checked["fields"] if f["status"] == s) for s in STATUSES}
    summary = [_plain(figures.get("record_sentence")),
               "Read against %s: %d fields read, %d doubtful, %d not on the scan." % (
                   checked["standard"], counts["read"], counts["doubtful"], counts["not on the scan"]),
               _plain(reg.get("sentence")),
               "Questions for the records officer: %d." % len(questions),
               "Nothing was entered in the modern register. The records officer checks every value before entry."]
    return {"record_id": rid, "rows": rows, "questions": questions, "proposal": chosen, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


def render_reply(record, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    record, body, saved = _loaded(record), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The records system did not say that the data of %s was saved. No reply was written."
                         % record.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "questions", "proposal", "summary")) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved data of %s, version %s, does not hold the data that was built. No reply was written. "
                         "Read the data drafts on the record before relying on any of them." % (record.get("id"),
                                                                                                 draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the data is saved as a draft on %s. Nothing was entered in the modern register."
        % (draft["version"], record["id"]),
        "", HEADING, "", "| # | Field | Value | Note | The words of the scan | Page | Mark |",
        "|---|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, _cell(r["field"]), _cell(r["value"]), _cell(r["note"]),
                                                              words, _cell(r["source"]), r["mark"]))
    out += ["", "Questions for the records officer"] + (body["questions"] or ["None."])
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names LGR-4701"        prints the legacy record id
    print(find_record_id(" ".join(sys.argv[1:])))
