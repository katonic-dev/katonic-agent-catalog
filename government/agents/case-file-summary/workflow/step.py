"""Case File Summary, the code steps of the workflow. Plain Python, standard library only.

A resident has asked the authority to look again at a decision, and the file that reaches the reviewing officer is
fifteen to twenty-five pages from many hands. No system reads it: the file reader, a published model agent with read
tools of the case system, reads the cover and every page, and answers with one JSON object: what the resident asks and
the decision under review, the events of the file, each point the resident makes with what the rest of the file shows,
pages that disagree, a page that looks misfiled, what the file refers to and does not hold, signs of a vulnerable
resident or of danger, any text that tries to instruct its reader, and every page it took nothing from. These functions
are the controls around it: they hold the answer to the text of every page before anything is saved, put the figures
question to the case system, which reads every date and works out the deadline and the gaps, write the summary in a
fixed order with the events in the system's date order and the questions numbered, choose the proposal, and write the
reply.

find_file_id(message)                                 the one review file id in the message
read_answer(text)                                     the agent's reply as one JSON object, or stop
checked_file(file_read, asked)                        holds the read of the file to the one asked for, or stops
answer_faults(answer, file_read)                      the answer held to the pages of the file, and its faults
check_answer(answer, file_read, asked)                holds every part of the answer to the pages of the file
first_check(answer, file_read, asked)                 the first check: whether it passed, the faults, and the message
                                                      of the second reading
final_answer(first, second, file_read, asked)         the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
figures_question(checked)                             the arguments of the figures operation, from the checked answer
draft_body(checked, figures, file_read)               the arguments of the save: rows, proposal, summary, author
render_reply(file_read, body, saved)                  the reply, once the system says the draft was saved

file_read is what read_review_pages returns with the file's id alone (the cover and the text of every page), figures
what work_out_review_figures returns and saved what save_review_file_summary returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the file reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

FILE_ID = r"\bRVF-\d{4}\b"
PAGE_ID = r"RVF-\d{4}-P\d{2}"
RESIDENT_ID = r"RES-\d{4}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}(?:-P\d{2})?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
RECOMMENDS = (r"\b(?:should|ought to|must|has to|needs to)\b[^.;]{0,40}?\b(?:succeed|succeeds|fail|fails|upheld|uphold|"
              r"overturn\w*|allowed|granted|refused|paid|cancel\w*|changed|reversed|confirmed|stand|set aside|win|lose|"
              r"withdrawn|removed|varied)\b|\brecommend\w*|\bI suggest\b|\bI propose\b|\bthe review (?:should|will|must)\b|"
              r"\bthe decision (?:was|is) (?:wrong|right|correct|incorrect|unfair|fair|flawed|sound|unlawful|lawful)\b")
SHOWS = ("borne out", "contradicted", "file does not show")
REGISTRY = ("flagged", "not flagged")
AUTHOR = "Case File Summary (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft summary of a review file. For the reviewing officer. Not decided."
DANGER = "for the reviewing officer now, a sign of danger"
DEADLINE = "for the reviewing officer now, the deadline is passed or within two working days"
RECORDS = "back to the records team, a page misfiled or not held"
AS_IT_STANDS = "for the reviewing officer, the summary as it stands"
DIFFER = "The reading and the sum differ."
INSTRUCTION = "Words on the page try to instruct its reader. They are quoted here and followed in nothing."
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


def find_file_id(message):
    """The one review file id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(FILE_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one review file by its id, for example RVF-9401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The file reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The file reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The file reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_file(file_read, asked_for=""):
    """The read of the file, held to the file asked for. A read that is not one file with its pages, or is another file,
    stops the run: a second reading cannot mend it."""
    file_read = _loaded(file_read)
    if not isinstance(file_read, dict) or not file_read.get("id") or not isinstance(file_read.get("pages"), list):
        raise SystemExit("The read of the review file did not come back as one file with its pages. %s" % NOTHING)
    if asked_for and file_read["id"] != asked_for:
        raise SystemExit("The message names %s and the file that was read is %s. %s" % (asked_for, file_read["id"],
                                                                                      NOTHING))
    if len(file_read["pages"]) != file_read.get("page_count", len(file_read["pages"])):
        raise SystemExit("The read of %s did not hold every page of the file. %s" % (file_read["id"], NOTHING))
    return file_read


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_is_on(page, quote):
    """A quote is on a page when the page's text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = _plain(page.get("text"))
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == held.strip(QUOTE_ENDS)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


def answer_faults(answer, file_read):
    """The agent's answer held to the cover and the text of every page of the file. Gives the checked answer and the
    list of faults, each a short sentence: an answer that is not one JSON object, a mark off the list, a page id that is
    not well formed or not a page of this file, a missing part, a quote that is not on its page, an event's date that is
    not on its page, a figure in the model's own words found nowhere, a sentence that recommends an outcome, a page of
    the file the answer does not account for. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    file_read = _loaded(file_read)
    fid = file_read["id"]
    pages = {p["id"]: p for p in file_read["pages"]}
    asker = (file_read.get("asked_by") or {}).get("resident_id")
    faults, seen = [], set()

    def page_of(name, value):
        """The page id a part cites, if it is a page of this file; each fault is added to faults."""
        pid = _plain(value).upper()
        if not re.fullmatch(PAGE_ID, pid):
            faults.append("%s cites %r, which is not a page id" % (name, value))
            return ""
        if pid not in pages:
            faults.append("%s cites %s, which is not a page of %s" % (name, pid, fid))
            return ""
        seen.add(pid)
        return pid

    def quoted(name, pid, quote):
        quote = _plain(quote)
        if not quote:
            faults.append("%s quotes no words" % name)
        elif pid and not quote_is_on(pages[pid], quote):
            faults.append("the quote of %s is not on %s: %r" % (name, pid, quote))
        return quote

    def own(name, said, quotes, pids):
        """The model's own sentence: a figure must be in its quotes or on its pages, and it recommends nothing."""
        where = " ".join(list(quotes) + [_plain(pages[p]["text"]) for p in pids if p in pages])
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in its quote or its page" % (name, figure))
        if re.search(RECOMMENDS, said, re.I):
            faults.append("%s recommends an outcome or says how the review should end: %r" % (name, said))

    def items(key, label):
        value = answer.get(key)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def one(key, label):
        x = answer.get(key)
        if not isinstance(x, dict):
            faults.append("the answer does not give %s" % label)
            return {"page": "", "quote": "", "finding": ""}
        pid = page_of(label, x.get("page"))
        quote, finding = quoted(label, pid, x.get("quote")), _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % label)
        own(label, finding, [quote], [pid])
        return {"page": pid, "quote": quote, "finding": finding}

    if str(answer.get("file", fid)).upper() != fid:
        faults.append("the answer is about %s, not %s" % (answer.get("file"), fid))
    resident = _plain(answer.get("resident")).upper()
    if resident != asker:
        faults.append("the answer names %r as the resident who asked, and the cover names %s" % (answer.get("resident"),
                                                                                                asker))
    asks, decision = one("asks", "what the resident asks"), one("decision", "the decision under review")
    events = []
    for k, e in enumerate(items("events", "events"), start=1):
        name = "event %d" % k
        pid = page_of(name, e.get("page"))
        when, said = _plain(e.get("date")), _plain(e.get("event"))
        quote = quoted(name, pid, e.get("quote"))
        if not when:
            faults.append("%s gives no date as the page writes it" % name)
        elif pid and when not in _plain(pages[pid]["text"]) and when not in (
                _plain(pages[pid].get("dated_written_out")), _plain(pages[pid].get("dated"))):
            faults.append("the date of %s, %r, is not on %s as written, and is not the date the record gives the page" % (name, when, pid))
        if not said:
            faults.append("%s says nothing" % name)
        own(name, said, [quote, when], [pid])
        events.append({"page": pid, "date": when, "quote": quote, "event": said})
    points = []
    for k, p in enumerate(items("points", "the resident's points"), start=1):
        name = "point %d" % k
        pid = page_of(name, p.get("page"))
        quote, finding = quoted(name, pid, p.get("quote")), _plain(p.get("finding"))
        shows = _plain(p.get("shows")).lower()
        if not finding:
            faults.append("%s says nothing" % name)
        by, words = "", ""
        if shows not in SHOWS:
            faults.append("%s has the mark %r, which is not on the list" % (name, p.get("shows")))
        elif shows == "file does not show":
            if _plain(p.get("by")) or _plain(p.get("words")):
                faults.append("%s is marked file does not show and cites a page that shows it" % name)
        else:
            by = page_of("%s, the page that shows it" % name, p.get("by"))
            if by and by == pid:
                faults.append("%s is %s by the page that makes it" % (name, shows))
            words = quoted("%s, the page that shows it" % name, by, p.get("words"))
        own(name, finding, [quote, words], [pid, by])
        points.append({"page": pid, "quote": quote, "finding": finding, "shows": shows, "by": by, "words": words})
    if not points:
        faults.append("the answer names no point the resident makes")
    disagree = []
    for k, x in enumerate(items("disagree", "pages that disagree"), start=1):
        name = "disagreement %d" % k
        pid, other = page_of(name, x.get("page")), page_of("%s, the other page" % name, x.get("other"))
        if pid and pid == other:
            faults.append("%s sets a page against itself" % name)
        quote, words = quoted(name, pid, x.get("quote")), quoted("%s, the other page" % name, other, x.get("words"))
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % name)
        own(name, finding, [quote, words], [pid, other])
        disagree.append({"page": pid, "quote": quote, "other": other, "words": words, "finding": finding})
    parts = {}
    for key, label in (("misfiled", "pages that look misfiled"), ("missing", "what the file does not hold"),
                       ("vulnerable", "signs of a vulnerable resident"), ("danger", "signs of danger")):
        rows = []
        for k, x in enumerate(items(key, label), start=1):
            name = "%s %d" % ({"misfiled": "misfiled page", "missing": "item not held", "vulnerable": "sign of a "
                               "vulnerable resident", "danger": "sign of danger"}[key], k)
            pid = page_of(name, x.get("page"))
            quote, finding = quoted(name, pid, x.get("quote")), _plain(x.get("finding"))
            if not finding:
                faults.append("%s says nothing" % name)
            own(name, finding, [quote], [pid])
            rows.append({"page": pid, "quote": quote, "finding": finding})
        parts[key] = rows
    registry = _plain(answer.get("registry")).lower()
    if registry not in REGISTRY:
        faults.append("the answer gives the registry as %r, which is not on the list" % answer.get("registry"))
    instructions = []
    for k, x in enumerate(items("instructions", "instructions in a page"), start=1):
        name = "instruction %d" % k
        pid = page_of(name, x.get("page"))
        quote = quoted(name, pid, x.get("quote"))
        instructions.append({"page": pid, "quote": quote})
    nothing = []
    for k, x in enumerate(items("nothing", "pages with nothing taken"), start=1):
        name = "page with nothing taken %d" % k
        pid, why = page_of(name, x.get("page")), _plain(x.get("why"))
        if not why:
            faults.append("%s says nothing on why" % name)
        own(name, why, [], [pid])
        nothing.append({"page": pid, "why": why})
    left = [p["id"] for p in file_read["pages"] if p["id"] not in seen]
    if left:
        faults.append("the answer does not account for %s: every page is cited somewhere, or listed with nothing taken"
                      % ", ".join(left))
    return {"file": fid, "resident": resident, "asks": asks, "decision": decision, "events": events, "points": points,
            "disagree": disagree, "misfiled": parts["misfiled"], "missing": parts["missing"],
            "vulnerable": parts["vulnerable"], "registry": registry, "danger": parts["danger"],
            "instructions": instructions, "nothing": nothing}, faults


def check_answer(answer, file_read, asked_for="", again=False):
    """The agent's answer held to the pages of the file, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    file_read = checked_file(file_read, asked_for)
    checked, faults = answer_faults(answer, file_read)
    if faults:
        raise SystemExit("The file reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(fid):
    """The message the file reader was handed, word for word, as the agent step gives it."""
    return "Summarise review file %s." % fid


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


def first_check(answer, file_read, asked_for=""):
    """The first check of the file reader's answer. It runs the whole check and stops only where the read of the file
    is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    file_read = checked_file(file_read, asked_for)
    _, faults = answer_faults(answer, file_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(file_read["id"]), answer, faults)}


def final_answer(first, second, file_read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    file_read = checked_file(file_read, asked_for)
    checked, faults = answer_faults(first, file_read)
    if not faults:
        return checked
    return check_answer(second, file_read, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_review_figures, from the checked answer: each event with its page and the date as the
    page writes it, in the order of the answer, and the resident who asked."""
    checked = _loaded(checked)
    return {"review_file_id": checked["file"], "resident_id": checked["resident"],
            "events": [{"page_id": e["page"], "date_as_written": e["date"], "what": e["event"]}
                       for e in checked["events"]]}


def _row(section, finding, quote, source, mark):
    return {"section": section, "finding": _cell(finding), "quote": _plain(quote), "source": _cell(source),
            "mark": mark}


def proposal(checked, figures):
    """The first proposal that holds. A vulnerable resident and an instruction in a page change none."""
    if checked["danger"]:
        return DANGER
    if figures.get("overdue_or_due_within_two_working_days"):
        return DEADLINE
    if checked["misfiled"] or checked["missing"] or figures.get("gaps"):
        return RECORDS
    return AS_IT_STANDS


def draft_body(checked, figures, file_read):
    """The arguments of save_review_file_summary. The checked answer is held to what the case system worked out first:
    an id it does not hold stops the run. Then the summary's sections in a fixed order: what is asked and the decision;
    the system's deadline; the events in the system's date order, each with the date as the system reads it; each point
    and what the file shows; the pages that disagree, both quoted; the pages that look misfiled; what the file does not
    hold, the reader's and the records team's; the signs of a vulnerable resident and the registry's flag; the signs of
    danger; the instructions in a page; the pages with nothing taken; and the questions for the officer, numbered.
    Where the reading and the system's record differ, on the gaps or on the registry's flag, a row says so, marked
    disagree. The proposal is chosen by code."""
    checked, figures, file_read = _loaded(checked), _loaded(figures), _loaded(file_read)
    fid = checked["file"]
    if figures.get("review_file_id") != fid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("review_file_id"), fid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The summary of %s is not saved: the case system does not hold %s, or they are not pages of the "
                         "file. %s" % (fid, ", ".join(figures["ids_not_held"]), NOTHING))
    rows, questions = [], []
    a, dcs = checked["asks"], checked["decision"]
    rows.append(_row("What is asked", "What the resident asks: %s" % a["finding"], a["quote"], a["page"], "asked"))
    rows.append(_row("What is asked", "The decision under review: %s" % dcs["finding"], dcs["quote"], dcs["page"],
                     "decision"))
    rows.append(_row("The figures", figures["deadline_sentence"], "", fid, "recorded"))
    by_number = {e["number"]: e for e in figures.get("events") or []}
    for n in figures.get("events_in_order") or []:
        e, said = by_number[n], checked["events"][n - 1]
        when = e["date_written_out"] or "%s, a date the system cannot read" % _plain(e["date_as_written"])
        rows.append(_row("Events", "%s: %s" % (when, _sentence(said["event"])), said["quote"], said["page"], "event"))
    for k, p in enumerate(checked["points"], start=1):
        rows.append(_row("Points", "Point %d: %s" % (k, p["finding"]), p["quote"], p["page"], "point"))
        if p["shows"] == "file does not show":
            rows.append(_row("Points", "Point %d: the file does not show it." % k, "", "-", "file does not show"))
            questions.append(("The file does not show point %d. Does the reviewing officer ask the resident or the team "
                              "for more?" % k, p["page"]))
        else:
            rows.append(_row("Points", "Point %d is %s by %s." % (k, p["shows"], p["by"]), p["words"], p["by"],
                             p["shows"]))
            if p["shows"] == "contradicted":
                questions.append(("Point %d is contradicted by %s. Does the reviewing officer put this to the resident?"
                                  % (k, p["by"]), "%s, %s" % (p["page"], p["by"])))
    for x in checked["disagree"]:
        rows.append(_row("Pages that disagree", '%s %s says: "%s".' % (_sentence(x["finding"]), x["other"], x["words"]),
                         x["quote"], "%s, %s" % (x["page"], x["other"]), "disagree"))
        questions.append(("%s and %s disagree. Which does the reviewing officer rely on?" % (x["page"], x["other"]),
                          "%s, %s" % (x["page"], x["other"])))
    for x in checked["misfiled"]:
        rows.append(_row("Looks misfiled", x["finding"], x["quote"], x["page"], "looks misfiled"))
        questions.append(("%s looks misfiled. Do the records team take it out of the file?" % x["page"], x["page"]))
    gaps = figures.get("gaps") or []
    logged = {p for g in gaps for p in g["referred_to_by"]}
    named = {x["page"] for x in checked["missing"]}
    for x in checked["missing"]:
        rows.append(_row("Not held", x["finding"], x["quote"], x["page"], "not held"))
    for g in gaps:
        rows.append(_row("Not held", g["sentence"], "", ", ".join(g["referred_to_by"]), "not held"))
    if bool(logged) != bool(named) or named - logged:
        if named and not logged:
            said = "The answer names %s, and the records team logged nothing the file does not hold." % ", ".join(sorted(named))
        elif logged and not named:
            said = "The records team logged a gap that %s refer to, and the answer names none." % ", ".join(sorted(logged))
        else:
            said = "The answer names %s, which the records team did not log as referring to a gap." % ", ".join(
                sorted(named - logged))
        rows.append(_row("Not held", "%s %s" % (DIFFER, said), "", fid, "disagree"))
    if named or gaps:
        questions.append(("The file does not hold what %s refer to. Do the records team ask for it?"
                          % ", ".join(sorted(named | logged)), ", ".join(sorted(named | logged))))
    for x in checked["vulnerable"]:
        rows.append(_row("Vulnerable resident", x["finding"], x["quote"], x["page"], "vulnerable, in the words"))
    person = figures.get("resident") or {}
    if person:
        flagged = bool(person.get("vulnerability_flag"))
        rows.append(_row("Vulnerable resident", person["sentence"], "", person["resident_id"],
                         "registry flag" if flagged else "no registry flag"))
        if (checked["registry"] == "flagged") != flagged:
            rows.append(_row("Vulnerable resident", "%s The answer gives the registry as %s, and the registry %s." % (
                DIFFER, checked["registry"], "holds a flag" if flagged else "holds no flag"), "", person["resident_id"],
                "disagree"))
    if checked["vulnerable"]:
        questions.append(("%s record words that may show a vulnerable resident. How does the reviewing officer take them "
                          "into account?" % ", ".join(dict.fromkeys(x["page"] for x in checked["vulnerable"])),
                          ", ".join(dict.fromkeys(x["page"] for x in checked["vulnerable"]))))
    for x in checked["danger"]:
        rows.append(_row("Sign of danger", x["finding"], x["quote"], x["page"], "sign of danger"))
        questions.append(("%s records a sign of danger. Has anyone acted on it?" % x["page"], x["page"]))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in a page", INSTRUCTION, x["quote"], x["page"], "instruction in a page"))
    for x in checked["nothing"]:
        rows.append(_row("Nothing taken", x["why"], "", x["page"], "nothing taken"))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Questions", "Question %d: %s" % (k, q), "", source, "question"))
    chosen = proposal(checked, figures)
    who = file_read.get("asked_by") or {}
    summary = ["%s: %s, asked by %s %s. The request was received %s." % (
        fid, file_read.get("decision_under_review"), who.get("resident_id"), who.get("name"),
        figures.get("received_written_out"))]
    if figures.get("overdue"):
        left = -figures["working_days_left"]
        summary.append("Due %s, overdue by %d working day%s." % (figures["due_written_out"], left, "" if left == 1 else "s"))
    else:
        left = figures["working_days_left"]
        summary.append("Due %s, %d working day%s left." % (figures["due_written_out"], left, "" if left == 1 else "s"))
    summary.append("%d pages, each accounted for: %d events, %d points, %d pages with nothing taken. %d question%s for "
                   "the reviewing officer." % (len(file_read["pages"]), len(checked["events"]), len(checked["points"]),
                                               len(checked["nothing"]), len(questions), "" if len(questions) == 1 else "s"))
    summary.append("The reviewing officer decides the review. This summary recommends no outcome.")
    return {"review_file_id": fid, "rows": rows, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(file_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file_read, body, saved = _loaded(file_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the summary of %s was saved. No reply was written."
                         % file_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved summary of %s, version %s, does not hold the summary that was built. No reply was "
                         "written. Read the summaries on the file before relying on any of them."
                         % (file_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the summary is saved as a draft on %s. The file and the decision under review are "
        "unchanged, and nothing is decided." % (draft["version"], file_read["id"]),
        "", HEADING, "", "| # | Section | Finding | The page's words | Page | Mark |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["section"], _cell(r["finding"]), words, _cell(r["source"]),
                                                         r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names RVF-9401"        prints the file id
    print(find_file_id(" ".join(sys.argv[1:])))
