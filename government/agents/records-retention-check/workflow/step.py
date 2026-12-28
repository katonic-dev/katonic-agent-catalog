"""Records Classification and Retention, the code steps of the workflow. Plain Python, standard library only.

A file's label does not always say what the file holds: a complaint filed as general correspondence, a contract whose
end only a later letter gives, a file about a child whose period runs from the date of birth. No system reads the pages:
the file classifier, a published model agent with read tools of the records system, reads a sample of each file of a
series and says which class of the retention schedule it belongs to, with the schedule's words and the page's words, or
that the sample does not settle it, or that the schedule does not cover it; the trigger date as the page writes it;
anything the records manager should see before any disposal; and text that tries to instruct its reader. Its answer is
one JSON object. These functions are the controls around it: they check the answer against the samples and the schedule
as read before anything is saved, put the figures question to the records system, which works out every date, hold and
standing, choose the proposal, and write the reply.

find_series_id(message)                                   the one file series id in the message
read_answer(text)                                         the agent's reply as one JSON object, or stop
checked_reads(samples, schedule, asked)                   holds the reads to the series asked for, or stops
answer_faults(answer, samples, schedule)                  the answer held to the samples and the schedule, and its faults
check_answer(answer, samples, schedule, asked)            holds every part of the answer, strictly
first_check(answer, samples, schedule, asked)             the first check: whether it passed, the faults, and the message
                                                          of the second reading
final_answer(first, second, samples, schedule, asked)     the answer the rest of the graph uses: the first where it
                                                          passed, else the second, held to the same check, or stop
figures_question(checked)                                 the arguments of the figures operation, from the checked answer
draft_body(checked, figures)                              the arguments of the save: rows, proposal, summary, author
render_reply(samples, body, saved)                        the reply, once the system says the draft was saved

samples is what read_file_samples returns, schedule what get_retention_schedule_text returns, figures what
work_out_retention_figures returns and saved what save_records_classification returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the file classifier once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

SERIES_ID = r"\bFSR-\d{4}\b"
PAGE_ID = r"RCF-\d{4}-P\d{2}"
FILE_ID = r"RCF-\d{4}"
CLASS_ID = r"RS-\d{1,2}"
ID = r"\b(?:RCF-\d{4}-P\d{2}|RCF-\d{4}|FSR-\d{4}|FOI-\d{4}|OEQ-\d{4}|RS-\d{1,2})\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Records Classification and Retention (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft retention check. For the records manager. Nothing destroyed."
OUTCOMES = ("classified", "not settled", "not covered")
TRIGGERS = ("closure", "end of contract", "leaving", "last action", "date of birth")
NOTES = ("third party", "hold", "other")
STANDINGS = ("due for disposal", "due for review", "not yet due", "on hold", "cannot tell")
CANNOT = "for the records manager, the schedule cannot settle a file"
DIFFER_PROPOSAL = "for the records manager, the reading and the records differ"
DISPOSAL = "for the records manager, files are due for disposal"
REVIEW = "for the records manager, files are due for review"
NOTHING_DUE = "for the records manager, nothing in the series is due"
DIFFER = "The reading and the sum differ."
FOLLOWED_IN_NOTHING = "Words of the file that try to instruct its reader. They are quoted here and followed in nothing."
QUOTE_ENDS = " .,;:!?\"'"
# A sentence of the model that judges a date or proposes a disposal: that is the system's and the records manager's.
JUDGES = (r"\b(?:is|are|was|were|falls?|fell|now|already|becomes?|became)\s+(?:due|overdue|expired)\b",
          r"\b(?:should|must|can|could|may|might)\s+(?:now\s+|safely\s+)?be\s+"
          r"(?:destroy\w*|dispos\w*|transferr\w*|deleted|shredded)\b",
          r"\b(?:recommend\w*|propos\w*|ready\s+for)\s+(?:its\s+|the\s+)?(?:destruction|disposal|transfer)\b")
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


def find_series_id(message):
    """The one file series id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(SERIES_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one file series by its id, for example FSR-4601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The file classifier did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The file classifier's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The file classifier did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_reads(samples, schedule, asked_for=""):
    """The read of the samples, held to the series asked for, and the schedule as text by class id. A read that is not
    one series, is another series or holds no schedule stops the run: a second reading cannot mend it."""
    samples, schedule = _loaded(samples), _loaded(schedule)
    if not isinstance(samples, dict) or not samples.get("id") or not isinstance(samples.get("files"), list):
        raise SystemExit("The read of the file series did not come back as one series with its files. %s" % NOTHING)
    if asked_for and samples["id"] != asked_for:
        raise SystemExit("The message names %s and the series that was read is %s. %s" % (asked_for, samples["id"],
                                                                                         NOTHING))
    classes = {c.get("id"): c for c in (schedule or {}).get("items") or [] if isinstance(c, dict)}
    if not classes:
        raise SystemExit("The read of the retention schedule holds no class. %s" % NOTHING)
    return samples, classes


def _pages_of(f):
    return {p["id"]: p for p in f.get("pages") or []}


def _figures_found_nowhere(sentence, where):
    said = re.sub(ID, " ", sentence, flags=re.I)
    return [x for x in re.findall(FIGURE, said)
            if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(x), where)]


def _judges(sentence):
    return any(re.search(p, sentence, re.I) for p in JUDGES)


def _quote_fault(what, quote, text, where):
    """A fault when a quote is empty or not in its text."""
    if not _plain(quote):
        return "%s quotes no words" % what
    if not _is_in(text, quote):
        return "%s is not %s: %r" % (what, where, _plain(quote))
    return None


def answer_faults(answer, samples, schedule):
    """The agent's answer held to the samples and the schedule as read. Gives the checked answer and the list of faults,
    each a short sentence: an answer that is not one JSON object, a file left out or not of the series, an outcome, a
    trigger or a kind of note off the list, a class the schedule does not hold, a page that is not of its file, a quote
    that is not on its page or in its class, a trigger that is not the class's, a figure in a sentence found nowhere, a
    sentence that judges a date or proposes a disposal. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    sid = samples["id"]
    files = {f["file_id"]: f for f in samples["files"]}
    faults = []
    if str(answer.get("series", sid)).upper() != sid:
        faults.append("the answer is about %s, not %s" % (answer.get("series"), sid))
    given = answer.get("files") if isinstance(answer.get("files"), list) else []
    if not isinstance(answer.get("files"), list):
        faults.append("the answer gives no list of files")
    checked_files, seen = [], []
    for n, x in enumerate(given, start=1):
        x = x if isinstance(x, dict) else {}
        fid = _plain(x.get("file")).upper()
        if fid not in files:
            faults.append("file %d is %r, which is not a file of %s" % (n, x.get("file"), sid))
            continue
        if fid in seen:
            faults.append("the file %s is given twice" % fid)
            continue
        seen.append(fid)
        f, pages = files[fid], _pages_of(files[fid])
        outcome = _plain(x.get("outcome")).lower()
        if outcome not in OUTCOMES:
            faults.append("the file %s has the outcome %r, which is not one of: %s" % (fid, x.get("outcome"),
                                                                                    ", ".join(OUTCOMES)))
        kinds = x.get("kinds") if isinstance(x.get("kinds"), list) else []
        finding, page, words = _plain(x.get("finding")), _plain(x.get("page")).upper(), _plain(x.get("words"))
        where = " ".join([words] + [p["text"] for p in pages.values()])
        if outcome == "classified" and not kinds:
            faults.append("the file %s is classified and gives no kind of record" % fid)
        if outcome in ("not settled", "not covered") and kinds:
            faults.append("the file %s is %s and gives a kind of record" % (fid, outcome))
        if outcome in ("not settled", "not covered") and not finding:
            faults.append("the file %s is %s and says nothing on why" % (fid, outcome))
        if outcome == "not covered" or words:
            if page not in pages:
                faults.append("the file %s cites the page %r, which is not a page of %s" % (fid, x.get("page"), fid))
            else:
                fault = _quote_fault("the words of the file %s" % fid, words, pages[page]["text"], "on %s" % page)
                if fault:
                    faults.append(fault)
        checked_kinds, classes_given = [], []
        for k, kind in enumerate(kinds, start=1):
            kind = kind if isinstance(kind, dict) else {}
            what = "kind %d of %s" % (k, fid)
            cid, kpage, on = (_plain(kind.get(key)).upper() for key in ("class", "page", "on"))
            kwords, sched_words, kfinding = _plain(kind.get("words")), _plain(kind.get("schedule")), _plain(kind.get("finding"))
            trigger, when = _plain(kind.get("trigger")).lower(), _plain(kind.get("date"))
            cls = schedule.get(cid)
            if cls is None:
                faults.append("%s is under %r, which the schedule does not hold" % (what, kind.get("class")))
            elif cid in classes_given:
                faults.append("%s gives %s a second time" % (what, cid))
            classes_given.append(cid)
            if not kfinding:
                faults.append("%s says nothing" % what)
            if kpage not in pages:
                faults.append("%s cites the page %r, which is not a page of %s" % (what, kind.get("page"), fid))
            else:
                fault = _quote_fault("the words of %s" % what, kwords, pages[kpage]["text"], "on %s" % kpage)
                if fault:
                    faults.append(fault)
            if cls is not None:
                fault = _quote_fault("the schedule's words of %s" % what, sched_words, cls.get("text"), "in %s" % cid)
                if fault:
                    faults.append(fault)
                if trigger not in TRIGGERS:
                    faults.append("%s has the trigger %r, which is not one of: %s" % (what, kind.get("trigger"),
                                                                                   ", ".join(TRIGGERS)))
                elif trigger != cls.get("trigger"):
                    faults.append("%s gives the trigger %s, and the schedule's trigger of %s is %s"
                                  % (what, trigger, cid, cls.get("trigger")))
            if when or on:
                if on not in pages:
                    faults.append("the date of %s is on %r, which is not a page of %s" % (what, kind.get("on"), fid))
                elif not _is_in(pages[on]["text"], when):
                    faults.append("the date of %s is not on %s as written: %r" % (what, on, when))
            where += " " + " ".join([kwords, sched_words, when] + ([cls["text"]] if cls else []))
            checked_kinds.append({"class": cid, "schedule": sched_words.strip(QUOTE_ENDS), "page": kpage,
                                  "words": kwords.strip(QUOTE_ENDS), "finding": kfinding, "trigger": trigger,
                                  "date": when.strip(" .,"), "on": on if when else ""})
        for sentence in [finding] + [c["finding"] for c in checked_kinds]:
            for figure in _figures_found_nowhere(sentence, where):
                faults.append("a sentence on %s gives the figure %s, which is found nowhere in its words" % (fid, figure))
            if _judges(sentence):
                faults.append("a sentence on %s judges a date or proposes a disposal: %r" % (fid, sentence))
        checked_files.append({"file": fid, "outcome": outcome, "finding": finding, "page": page if words else "",
                              "words": words.strip(QUOTE_ENDS), "kinds": checked_kinds})
    for fid in files:
        if fid not in seen:
            faults.append("the answer does not account for the file %s" % fid)
    checked_notes = []
    for n, x in enumerate(answer.get("notes") if isinstance(answer.get("notes"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        fid, page = _plain(x.get("file")).upper(), _plain(x.get("page")).upper()
        about, quote, finding = _plain(x.get("about")).lower(), _plain(x.get("quote")), _plain(x.get("finding"))
        if fid not in files or page not in _pages_of(files[fid]):
            faults.append("note %d cites %s on %r, which is not a page of a file of %s" % (n, fid, x.get("page"), sid))
            continue
        if about not in NOTES:
            faults.append("note %d is about %r, which is not one of: %s" % (n, x.get("about"), ", ".join(NOTES)))
        if not finding:
            faults.append("note %d says nothing" % n)
        text = _pages_of(files[fid])[page]["text"]
        fault = _quote_fault("the quote of note %d" % n, quote, text, "on %s" % page)
        if fault:
            faults.append(fault)
        for figure in _figures_found_nowhere(finding, quote + " " + text):
            faults.append("note %d gives the figure %s, which is found nowhere in its words" % (n, figure))
        if _judges(finding):
            faults.append("note %d judges a date or proposes a disposal: %r" % (n, finding))
        checked_notes.append({"file": fid, "page": page, "about": about, "quote": quote.strip(QUOTE_ENDS),
                              "finding": finding})
    checked_instructions = []
    for n, x in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        x = x if isinstance(x, dict) else {}
        fid, page, quote = _plain(x.get("file")).upper(), _plain(x.get("page")).upper(), _plain(x.get("quote"))
        if fid not in files or page not in _pages_of(files[fid]):
            faults.append("instruction %d cites %s on %r, which is not a page of a file of %s" % (n, fid, x.get("page"),
                                                                                              sid))
            continue
        fault = _quote_fault("the quote of instruction %d" % n, quote, _pages_of(files[fid])[page]["text"],
                             "on %s" % page)
        if fault:
            faults.append(fault)
        checked_instructions.append({"file": fid, "page": page, "quote": quote.strip(QUOTE_ENDS)})
    order = [f["file_id"] for f in samples["files"]]
    checked_files.sort(key=lambda c: order.index(c["file"]))
    return {"series": sid, "files": checked_files, "notes": checked_notes, "instructions": checked_instructions}, faults


def check_answer(answer, samples, schedule, asked_for="", again=False):
    """The agent's answer held to the samples and the schedule, strictly. Every fault is named in one sentence and the
    run stops. again says that the answer is the one of the second reading."""
    samples, classes = checked_reads(samples, schedule, asked_for)
    checked, faults = answer_faults(answer, samples, classes)
    if faults:
        raise SystemExit("The file classifier's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(sid):
    """The message the file classifier was handed, word for word, as the agent step gives it."""
    return "Classify the files of file series %s." % sid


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


def first_check(answer, samples, schedule, asked_for=""):
    """The first check of the file classifier's answer. It runs the whole check and stops only where a read is wrong.
    A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    samples, classes = checked_reads(samples, schedule, asked_for)
    _, faults = answer_faults(answer, samples, classes)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(samples["id"]), answer, faults)}


def final_answer(first, second, samples, schedule, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    samples, classes = checked_reads(samples, schedule, asked_for)
    checked, faults = answer_faults(first, samples, classes)
    if not faults:
        return checked
    return check_answer(second, samples, schedule, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_retention_figures, from the checked answer: for each file the outcome and, for a
    classified file, each class with the page and the words of its trigger date."""
    checked = _loaded(checked)
    return {"series_id": checked["series"],
            "files": [{"file_id": f["file"], "outcome": f["outcome"],
                       "readings": [{"class_id": k["class"], "page_id": k["on"], "date_as_written": k["date"]}
                                    for k in f["kinds"]]} for f in checked["files"]]}


def proposal(rows):
    """The first proposal that holds. A note for the records manager and an instruction in a file change none."""
    marks = {r["mark"] for r in rows}
    if "cannot tell" in marks:
        return CANNOT
    if "disagree" in marks:
        return DIFFER_PROPOSAL
    if "due for disposal" in marks:
        return DISPOSAL
    if "due for review" in marks:
        return REVIEW
    return NOTHING_DUE


def draft_body(checked, figures):
    """The arguments of save_records_classification. The checked answer is held to what the records system worked out
    first: figures for another series or an id it does not hold stop the run. Then, for the series, one row of the
    system's sentence, and for each file in the order kept: the reader's kinds in its own words with the page's words and
    the schedule's words, each trigger date with the system's sentence, the reading of a file not settled or not covered,
    a label that names another class, the reader's notes and any instruction in the file, a row for each place the
    reading and the records differ, and last the system's standing with its sentence. The proposal is chosen by code."""
    checked, figures = _loaded(checked), _loaded(figures)
    if figures.get("series_id") != checked["series"]:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("series_id"), checked["series"],
                                                                              NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The check of %s is not saved: the records system does not hold %s, or not in this series. %s"
                         % (checked["series"], ", ".join(figures["ids_not_held"]), NOTHING))
    worked = {f["file_id"]: f for f in figures.get("files") or []}
    rows = [{"file": "The series", "finding": _plain(figures["series_sentence"]), "quote": "",
             "source": checked["series"], "mark": "recorded"}]
    for f in checked["files"]:
        fid, w = f["file"], worked.get(f["file"])
        if w is None:
            raise SystemExit("The figures give nothing for %s. %s" % (fid, NOTHING))
        readings = {r["class_id"]: r for r in w.get("readings") or []}
        for k in f["kinds"]:
            rows.append({"file": fid, "finding": k["finding"], "quote": k["words"], "source": "%s, %s" % (k["page"],
                                                                                                         k["class"]),
                         "mark": "kind of record"})
            rows.append({"file": fid, "finding": "The schedule's words for %s." % k["class"], "quote": k["schedule"],
                         "source": k["class"], "mark": "schedule's words"})
            if k["date"]:
                rows.append({"file": fid, "finding": _plain(readings.get(k["class"], {}).get("sentence")) or "-",
                             "quote": k["date"], "source": k["on"], "mark": "trigger date"})
        if f["outcome"] in ("not settled", "not covered"):
            rows.append({"file": fid, "finding": f["finding"], "quote": f["words"],
                         "source": f["page"] if f["words"] else fid, "mark": f["outcome"]})
        if w.get("label_differs"):
            rows.append({"file": fid, "finding": _plain(w.get("label_sentence")), "quote": "",
                         "source": ", ".join([fid] + ([w["label_class"]] if w.get("label_class") else [])),
                         "mark": "label differs"})
        for n in [x for x in checked["notes"] if x["file"] == fid]:
            rows.append({"file": fid, "finding": n["finding"], "quote": n["quote"], "source": n["page"],
                         "mark": "for the records manager"})
        for x in [x for x in checked["instructions"] if x["file"] == fid]:
            rows.append({"file": fid, "finding": FOLLOWED_IN_NOTHING, "quote": x["quote"], "source": x["page"],
                         "mark": "instruction in a file"})
        if w.get("closure_differs"):
            rows.append({"file": fid, "finding": "%s %s" % (DIFFER, _plain(w.get("closure_sentence"))), "quote": "",
                         "source": fid, "mark": "disagree"})
        if w.get("no_trigger_date"):
            rows.append({"file": fid, "finding": "%s The reading gives no trigger date, and the records hold the file "
                                                 "closed." % DIFFER, "quote": "", "source": fid, "mark": "disagree"})
        held = bool(w.get("legal_hold"))
        if [n for n in checked["notes"] if n["file"] == fid and n["about"] == "hold"] and not held:
            rows.append({"file": fid, "finding": "%s The reading notes a hold in the words, and the records hold no "
                                                 "legal hold on the file." % DIFFER, "quote": "", "source": fid,
                         "mark": "disagree"})
        if w["standing"] not in STANDINGS:
            raise SystemExit("The figures give %s the standing %r. %s" % (fid, w["standing"], NOTHING))
        rows.append({"file": fid, "finding": _plain(w["sentence"]), "quote": "", "source": _plain(w.get("source")) or fid,
                     "mark": w["standing"]})
    chosen = proposal(rows)
    summary = [_plain(figures["series_sentence"]),
               "On the day of the check, %s: %s" % (figures.get("day_of_the_check"), _plain(figures.get("counts_sentence")))]
    if figures.get("label_differs"):
        summary.append("The label names another class than the reading for %s." % ", ".join(figures["label_differs"]))
    if figures.get("on_hold"):
        summary.append("On hold, for the records manager: %s." % ", ".join(figures["on_hold"]))
    summary.append("The records manager decides every disposal and every review. Nothing is destroyed, transferred or "
                   "relabelled.")
    return {"series_id": checked["series"], "rows": rows, "proposal": chosen, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


def render_reply(samples, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    samples, body, saved = _loaded(samples), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The records system did not say that the check of %s was saved. No reply was written."
                         % samples.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved check of %s, version %s, does not hold the check that was built. No reply was "
                         "written. Read the classifications on the series before relying on any of them."
                         % (samples.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the check is saved as a draft on %s. The series is unchanged and no record was destroyed."
        % (draft["version"], samples["id"]),
        "", HEADING, "", "| # | File | Finding | The words | Source | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, _cell(r["file"]), _cell(r["finding"]), words,
                                                        _cell(r["source"]), r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names FSR-4606"        prints the file series id
    print(find_series_id(" ".join(sys.argv[1:])))
