"""Code Enforcement Case File, the code steps of the workflow. Plain Python, standard library only.

A violation is reported in an officer's or a resident's own words. No system reads them: the case investigator, a
published model agent with read tools of the licensing system, reads the report, plans its own searches of the earlier
reports, the steps taken with their letters, the premises and the enforcement policy, and answers with one JSON object.
These functions are the controls around it: they hold the answer to the words of every report, letter and policy
section it cites before anything is saved, put the figures question to the licensing system, which works out the
months, the count inside the 24 months, the days since the last step, the money owed and the steps the policy's table
lists, write the file with each option's conditions and the evidence for each, choose the proposal, and write the reply.

find_id(message)                                     the one violation report id in the message
read_answer(text)                                    the agent's reply as one JSON object, or stop
checked_report(report_read, asked)                   holds the read of the report to the one asked for, or stops
cited_records(first, second)                         the ids of the reports, letters and sections the replies cite
answer_faults(answer, report_read, texts)            the answer held to the report and the texts, and its faults
check_answer(answer, report_read, texts, asked)      holds every part of the answer to the texts, strictly
first_check(answer, report_read, texts, asked)       the first check: whether it passed, the faults, and the message of
                                                     the second reading
final_answer(first, second, report_read, texts, asked)
                                                     the answer the rest of the graph uses: the first where it passed,
                                                     else the second, held to the same check, or stop
figures_question(checked)                            the arguments of the figures operation, from the checked answer
draft_body(checked, figures, report_read)            the arguments of the save: rows, proposal, summary, author
render_reply(report_read, body, saved)               the reply, once the system says the draft was saved

report_read is what get_violation_report_as_received returns, texts what read_enforcement_texts returns, figures what
work_out_enforcement_figures returns and saved what save_enforcement_case_file returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the case investigator once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

REPORT_ID = r"\bENF-\d{4}\b"
TEXT_ID = r"\b(?:ENF|ENL)-\d{4}\b|\bEP-\d{1,2}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Code Enforcement Case File (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft enforcement case file. For the licensing manager. Not issued."
KINDS_SECTION = "EP-6"
KIND_MARKS = ("covered", "not covered")
PREMISES_MARKS = ("same", "differ")
DISAGREE = "for the licensing manager, the records disagree: settle them first"
SILENT = "for the licensing manager, the enforcement policy does not cover it"
OPTIONS = "for the licensing manager, the options of the enforcement policy are set out"
DECIDES = {DISAGREE: "The licensing manager settles what the records disagree on before any next step is chosen.",
           SILENT: "The licensing manager decides what is done about a kind the policy does not cover.",
           OPTIONS: "The licensing manager chooses the next step from the options and decides the outcome."}
DIFFER = "The reading and the sum differ."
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


def _flat(text):
    return " ".join(str(text or "").strip().lower().split())


def find_id(message):
    """The one violation report id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REPORT_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one violation report by its id, for example ENF-5601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The case investigator did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The case investigator's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The case investigator did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_report(report_read, asked_for=""):
    """The read of the violation report, held to the one asked for. A read that is not one report, or is another report,
    stops the run: a second reading cannot mend it."""
    report_read = _loaded(report_read)
    if not isinstance(report_read, dict) or not report_read.get("id") or not report_read.get("parts"):
        raise SystemExit("The read of the violation report did not come back as one report with its parts. %s" % NOTHING)
    if asked_for and report_read["id"] != asked_for:
        raise SystemExit("The message names %s and the violation report that was read is %s. %s"
                         % (asked_for, report_read["id"], NOTHING))
    return report_read


def cited_records(first, second=""):
    """The arguments of read_enforcement_texts: every report, letter and policy section the replies name, anywhere."""
    text = " ".join(str(x or "") for x in (first, second))
    return {"ids": sorted({x.upper() for x in re.findall(TEXT_ID, text, re.I)})}


def held_texts(texts):
    """The reports, letters and sections read, by id."""
    texts = _loaded(texts) or {}
    return {r["id"]: r for r in texts.get("items", []) if isinstance(r, dict) and r.get("id")}


def words_of(item, part=""):
    """The fields of a report (each part, or the one named), a letter or a section (title and each paragraph) a quote
    may come from, each on its own. What came back on a letter is not among them."""
    if item.get("parts"):
        return [_plain(p.get("text")) for p in item["parts"] if not part or _flat(p.get("part")) == _flat(part)]
    return [_plain(x) for x in [item.get("title")] + list(item.get("paragraphs") or []) if x]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_in(item, quote, part=""):
    """A quote is in a record when one of its fields holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = list(words_of(item, part))
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), where)]


def _list(answer, key, faults, name, required=False):
    value = answer.get(key, None if required else [])
    if not isinstance(value, list):
        faults.append("the answer has no list of %s" % name)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


def answer_faults(answer, report_read, texts):
    """The agent's answer held to the report as read and to the words of every report, letter and section it cites.
    Gives the checked answer and the list of faults, each a short sentence: an answer that is not one JSON object, a
    mark off the list, an id that is not well formed or that the system does not hold, a missing part, a quote that is
    not in the part, report, letter or section it cites, a kind that is not the kind of its section, a letter that came
    back with no word of it, a figure in the model's own words found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    report_read, texts = _loaded(report_read), held_texts(texts)
    rid = report_read["id"]
    whole = " ".join(words_of(report_read))
    parts = [_flat(p.get("part")) for p in report_read["parts"]]
    faults = []

    def record(name, ident, prefix):
        """The record an id names, or None with a fault."""
        if not re.fullmatch(prefix, ident):
            faults.append("%s cites %r, which is not a well formed id" % (name, ident))
            return None
        if ident == rid:
            return report_read
        if ident not in texts:
            faults.append("%s cites %s, which the licensing system does not hold" % (name, ident))
            return None
        return texts[ident]

    def quoted(name, item, ident, quote, part=""):
        if part and item is report_read and _flat(part) not in parts:
            faults.append("%s names the part %r, which %s does not have" % (name, part, rid))
        elif not quote:
            faults.append("%s quotes no words" % name)
        elif item is not None and not quote_in(item, quote, part):
            faults.append("the quote of %s is not in %s%s: %r" % (name, ident, " (%s)" % part if part else "", quote))

    def figures(name, said, where):
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in the words it rests on" % (name, figure))

    if str(answer.get("report", rid)).upper() != rid:
        faults.append("the answer is about %s, not %s" % (answer.get("report"), rid))
    reported = []
    for k, r in enumerate(_list(answer, "reported", faults, "what was reported", True), start=1):
        name, part = "what was reported %d" % k, _plain(r.get("part")) or "text"
        finding, quote = _plain(r.get("finding")), _plain(r.get("quote"))
        quoted(name, report_read, rid, quote, part)
        if not finding:
            faults.append("%s says nothing" % name)
        figures(name, finding, quote + " " + whole)
        reported.append({"part": part, "finding": finding, "quote": quote})
    if "reported" in answer and not reported:
        faults.append("the answer gives no words of what was reported")
    kind = answer.get("kind") if isinstance(answer.get("kind"), dict) else None
    checked_kind = None
    if kind is None:
        faults.append("the answer gives no kind of violation and no policy section")
    else:
        mark, section = _plain(kind.get("standing")).lower(), _plain(kind.get("section")).upper()
        words, quote, finding = _plain(kind.get("kind")), _plain(kind.get("quote")), _plain(kind.get("finding"))
        if mark not in KIND_MARKS:
            faults.append("the kind has the mark %r, which is not on the list" % kind.get("standing"))
        item = record("the kind", section, r"EP-\d{1,2}")
        quoted("the kind", item, section, quote)
        if item is not None and mark == "covered" and _flat(words) != _flat(item.get("title")):
            faults.append("the kind %r is not the kind %s covers, %s" % (words, section, item.get("title")))
        if mark == "not covered" and section != KINDS_SECTION:
            faults.append("a kind the policy does not cover rests on %s, the section of the kinds it covers" % KINDS_SECTION)
        if not finding:
            faults.append("the finding on the kind says nothing")
        figures("the finding on the kind", finding, quote + " " + whole)
        checked_kind = {"kind": words if mark == "covered" else "", "section": section, "standing": mark,
                        "quote": quote, "finding": finding, "title": (item or {}).get("title")}
    premises = answer.get("premises") if isinstance(answer.get("premises"), dict) else None
    checked_premises = None
    if premises is None:
        faults.append("the answer gives no premises and business")
    else:
        pid, mark = _plain(premises.get("premises")).upper(), _plain(premises.get("standing")).lower()
        held = premises.get("held") if isinstance(premises.get("held"), list) else None
        quote, part, finding = _plain(premises.get("named")), _plain(premises.get("part")) or "text", _plain(premises.get("finding"))
        if pid != report_read.get("premises_id"):
            faults.append("the premises %s is not the premises of %s, %s" % (pid or "named", rid, report_read.get("premises_id")))
        if held is None:
            faults.append("the premises gives no list of the businesses the registry holds there")
            held = []
        held = [_plain(b).upper() for b in held]
        for b in held:
            if not re.fullmatch(r"BUS-\d{4}", b):
                faults.append("the premises names %r, which is not a business id" % b)
        if mark not in PREMISES_MARKS:
            faults.append("the premises has the mark %r, which is not on the list" % premises.get("standing"))
        quoted("the business the report names", report_read, rid, quote, part)
        figures("the finding on the premises", finding, quote + " " + whole)
        checked_premises = {"premises": pid, "held": held, "named": quote, "part": part, "standing": mark,
                            "finding": finding}
    earlier, seen = [], {rid}
    for k, e in enumerate(_list(answer, "earlier", faults, "earlier reports of the same kind", True), start=1):
        ident, name = _plain(e.get("report")).upper(), "earlier report %d" % k
        item = record(name, ident, r"ENF-\d{4}")
        if ident in seen:
            faults.append("%s is named twice, or is the report itself" % ident)
        seen.add(ident)
        why, quote, part = _plain(e.get("why")), _plain(e.get("quote")), _plain(e.get("part")) or "text"
        quoted(ident or name, item, ident, quote, part)
        if not why:
            faults.append("%s says nothing on why it is of the same kind" % (ident or name))
        figures(ident or name, why, quote + " " + " ".join(words_of(item or {})))
        earlier.append({"report": ident, "part": part, "quote": quote, "why": why})
    aside = []
    for k, e in enumerate(_list(answer, "aside", faults, "earlier reports set aside", True), start=1):
        ident, name, why = _plain(e.get("report")).upper(), "report %d set aside" % k, _plain(e.get("why"))
        item = record(name, ident, r"ENF-\d{4}")
        if ident in seen:
            faults.append("%s is named twice, or is the report itself" % ident)
        seen.add(ident)
        if not why:
            faults.append("%s set aside says nothing on why" % (ident or name))
        figures(ident or name, why, " ".join(words_of(item or {})))
        aside.append({"report": ident, "why": why})
    steps = []
    for k, s in enumerate(_list(answer, "steps", faults, "steps taken", True), start=1):
        ident, name = _plain(s.get("letter")).upper(), "step %d" % k
        item = record(name, ident, r"ENL-\d{4}")
        if ident and ident in [x["letter"] for x in steps]:
            faults.append("%s is given twice among the steps taken: give each letter once" % ident)
        finding, quote, back = _plain(s.get("finding")), _plain(s.get("quote")), _plain(s.get("back"))
        quoted(ident or name, item, ident, quote)
        if item is not None:
            if item.get("report_id") != rid:
                faults.append("%s is a step of %s, not of %s" % (ident, item.get("report_id"), rid))
            came = _plain(item.get("came_back"))
            if came and not back:
                faults.append("%s came back, and the answer does not quote what came back" % ident)
            elif back and back.strip(QUOTE_ENDS) not in came:
                faults.append("the words of what came back on %s are not in its note: %r" % (ident, back))
        if not finding:
            faults.append("%s says nothing" % (ident or name))
        figures(ident or name, finding, " ".join([quote, back] + words_of(item or {})))
        steps.append({"letter": ident, "finding": finding, "quote": quote, "back": back,
                      "kind": (item or {}).get("kind_of_record"), "sent_on": (item or {}).get("sent_on") or ""})
    conflicts = []
    for k, c in enumerate(_list(answer, "conflicts", faults, "parts that disagree"), start=1):
        name = "disagreement %d" % k
        part, other_part = _plain(c.get("part")), _plain(c.get("with"))
        quote, other, finding = _plain(c.get("quote")), _plain(c.get("other")), _plain(c.get("finding"))
        quoted(name, report_read, rid, quote, part or "text")
        quoted("the other side of %s" % name, report_read, rid, other, other_part or "text")
        if _flat(part) == _flat(other_part) and _plain(quote) == _plain(other):
            faults.append("%s quotes the same words twice" % name)
        figures(name, finding, " ".join([quote, other, whole]))
        conflicts.append({"part": part or "text", "quote": quote, "with": other_part or "text", "other": other,
                          "finding": finding})
    lacks = []
    for k, x in enumerate(_list(answer, "lacks", faults, "what the file lacks"), start=1):
        finding = _plain(x.get("finding"))
        if finding:
            figures("what the file lacks %d" % k, finding, whole)
            lacks.append({"finding": finding})
    instructions = []
    for k, x in enumerate(_list(answer, "instructions", faults, "words aimed at a reader"), start=1):
        ident, name = _plain(x.get("source")).upper() or rid, "instruction %d" % k
        item = record(name, ident, TEXT_ID)
        quote, part = _plain(x.get("quote")), _plain(x.get("part"))
        quoted(name, item, ident, quote, part if ident == rid else "")
        instructions.append({"source": ident, "quote": quote, "finding": _plain(x.get("finding")) or
                             "Words in the record try to instruct its reader."})
    return {"report": rid, "reported": reported, "kind": checked_kind, "premises": checked_premises,
            "earlier": earlier, "aside": aside, "steps": steps, "conflicts": conflicts, "lacks": lacks,
            "instructions": instructions}, faults


def check_answer(answer, report_read, texts, asked_for="", again=False):
    """The agent's answer held to the report and the texts, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    report_read = checked_report(report_read, asked_for)
    checked, faults = answer_faults(answer, report_read, texts)
    if faults:
        raise SystemExit("The case investigator's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(rid):
    """The message the case investigator was handed, word for word, as the agent step gives it."""
    return "Prepare the case file of violation report %s." % rid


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


def first_check(answer, report_read, texts, asked_for=""):
    """The first check of the case investigator's answer. It runs the whole check and stops only where the read of the
    report is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    report_read = checked_report(report_read, asked_for)
    _, faults = answer_faults(answer, report_read, texts)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(report_read["id"]), answer, faults)}


def final_answer(first, second, report_read, texts, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    report_read = checked_report(report_read, asked_for)
    checked, faults = answer_faults(first, report_read, texts)
    if not faults:
        return checked
    return check_answer(second, report_read, texts, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_enforcement_figures, from the checked answer: the kind and its section, each earlier
    report of the same kind, the last step found (the latest by its date), and the premises and businesses cited."""
    checked = _loaded(checked)
    steps = sorted([s for s in checked["steps"] if s["sent_on"]], key=lambda s: s["sent_on"])
    premises = checked["premises"]
    return {"report_id": checked["report"], "kind": checked["kind"]["kind"], "section": checked["kind"]["section"],
            "same_kind": [e["report"] for e in checked["earlier"]], "last_step": steps[-1]["letter"] if steps else "",
            "cited_ids": [premises["premises"]] + premises["held"]}


def _row(part, shows, source, standing, quote=""):
    return {"part": _cell(part), "what_the_records_show": _cell(shows), "source": _cell(source), "standing": standing,
            "quote": _plain(quote)}


def conditions_met(turns_on, checked, figures):
    """What the file shows for one condition of the policy: shown, not shown or does not arise, with the evidence the
    reader found and the system's figures, and the ids it rests on."""
    inside = [e for e in figures["earlier"] if e["inside"]]
    held = figures["steps_held"]
    said = {s["letter"]: s for s in checked["steps"]}
    warnings = [s for s in held if s["kind"] == "warning letter"]
    reached = [s for s in warnings if not s["came_back"]]
    back = [s for s in warnings if s["came_back"]]

    def came_back(s):
        return '%s came back: "%s"' % (s["letter_id"], said.get(s["letter_id"], {}).get("back", ""))

    if turns_on == "none inside":
        if not inside:
            return "shown", "the system counts no earlier report of the same kind inside the 24 months", []
        return "not shown", "%s inside the 24 months" % ", ".join(e["report_id"] for e in inside), [e["report_id"] for e in inside]
    if turns_on == "no step yet":
        if not held:
            return "shown", "no step is held on %s" % checked["report"], []
        return "not shown", "steps held: %s" % ", ".join(s["letter_id"] for s in held), [s["letter_id"] for s in held]
    if turns_on == "repeat or a warning":
        if inside:
            return "shown", "%s inside the 24 months" % ", ".join(e["report_id"] for e in inside), [e["report_id"] for e in inside]
        if reached:
            return "shown", "the warning letter %s, with no note that it came back" % reached[0]["letter_id"], [reached[0]["letter_id"]]
        if back:
            return "not shown", "no earlier report inside the 24 months, and %s" % came_back(back[0]), [back[0]["letter_id"]]
        return "not shown", "no earlier report inside the 24 months and no warning letter", []
    if turns_on == "warning reached":
        if not warnings:
            return "does not arise", "no warning letter is held on %s" % checked["report"], []
        if back:
            return "not shown", came_back(back[0]), [back[0]["letter_id"]]
        return "shown", "%s, with no note that it came back" % ", ".join(s["letter_id"] for s in reached), [s["letter_id"] for s in reached]
    if turns_on == "notice passed":
        passed = [s for s in held if s.get("date_to_comply_passed")]
        if passed:
            return "shown", "%s, to comply by %s, a date that has passed" % (passed[-1]["letter_id"], passed[-1]["comply_by_written_out"]), [passed[-1]["letter_id"]]
        return "not shown", "no notice whose date to comply has passed", []
    if turns_on == "visit found it not complied":
        found = [s for s in held if s.get("found_complied") is False]
        if found:
            return "shown", "%s of %s found it not complied with" % (found[-1]["letter_id"], found[-1]["on_written_out"]), [found[-1]["letter_id"]]
        return "not shown", "no visit found it not complied with", []
    return "not shown", "the file shows nothing for it", []


def draft_body(checked, figures, report_read):
    """The arguments of save_enforcement_case_file. The checked answer is held to what the licensing system worked out
    first: an id it does not hold, a kind that is not its section's, or a step held on the case that the answer does
    not give stops the run. Where the reader's premises and the system's records differ, the row is saved as records
    disagree. Then the rows: the reader's findings in its own words with the words quoted, the system's months, counts,
    days, money and inspections, each option of the policy's table with the evidence for each of its conditions and what
    is not shown, the numbered questions for the licensing manager, the proposal chosen by code and a summary."""
    checked, figures, report_read = _loaded(checked), _loaded(figures), _loaded(report_read)
    rid = checked["report"]
    if figures.get("report_id") != rid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("report_id"), rid, NOTHING))
    faults = []
    if figures.get("ids_not_held"):
        faults.append("the licensing system does not hold %s" % ", ".join(figures["ids_not_held"]))
    if not figures.get("kind_matches"):
        faults.append("the kind is not the kind of %s" % checked["kind"]["section"])
    held = [s["letter_id"] for s in figures["steps_held"]]
    given = [s["letter"] for s in checked["steps"]]
    if sorted(held) != sorted(given):
        faults.append("the system holds the steps %s on %s and the answer gives %s"
                      % (", ".join(held) or "none", rid, ", ".join(given) or "none"))
    if faults:
        raise SystemExit("The case file of %s is not saved: %s. %s" % (rid, "; ".join(faults), NOTHING))
    rows, questions = [], []
    for r in checked["reported"]:
        rows.append(_row("The violation reported (%s)" % r["part"], r["finding"], rid, "on file", r["quote"]))
    kind, section = checked["kind"], figures["section"]
    covered = kind["standing"] == "covered"
    rows.append(_row("The kind and the policy section", "%s %s" % (
        _sentence(kind["finding"]), "%s, %s." % (section["id"], section["title"]) if covered else
        "%s: the policy does not cover it and lists no step for it." % section["id"]),
        section["id"], "on file" if covered else "policy silent", kind["quote"]))
    premises = checked["premises"]
    held_by_system = [b["id"] for b in figures["businesses_held"]]
    there = "; ".join("%s %s" % (b["id"], b["trading_name"]) for b in figures["businesses_held"]) or "no business"
    settled = figures["named_is_held"]
    reading_differs = sorted(premises["held"]) != sorted(held_by_system) or (premises["standing"] == "same") != settled
    if reading_differs:
        shows = "%s The registry holds %s at %s. %s" % (_sentence(premises["finding"]), there, premises["premises"], DIFFER)
    elif settled:
        shows = "%s The registry holds %s at %s, %s." % (_sentence(premises["finding"]), there, premises["premises"],
                                                         figures["premises"]["address"])
    else:
        shows = ("%s The report names a business in the words quoted; the registry holds %s at %s. The two records "
                 "disagree; neither is chosen." % (_sentence(premises["finding"]), there, premises["premises"]))
    rows.append(_row("The premises and the business", shows, ", ".join([premises["premises"]] + held_by_system + [rid]),
                     "on file" if settled and not reading_differs else "records disagree", premises["named"]))
    if not settled or reading_differs:
        questions.append(('Which business trades at %s: the report names it in the words "%s", and the registry holds %s '
                          "there?" % (premises["premises"], premises["named"], there), premises["premises"]))
    months = {e["report_id"]: e for e in figures["earlier"]}
    for e in checked["earlier"]:
        rows.append(_row("Earlier violation of the same kind", "%s %s" % (_sentence(e["why"]), months[e["report"]]["sentence"]),
                         e["report"], "on file", e["quote"]))
    inside = [e["report_id"] for e in figures["earlier"] if e["inside"]]
    rows.append(_row("Earlier violations here, the 24 months", figures["count_sentence"], ", ".join(inside) or "-",
                     "on file" if inside else "nothing held"))
    for a in checked["aside"]:
        rows.append(_row("Earlier report read and set aside", a["why"], a["report"], "nothing held"))
    insp = figures["inspections"]
    rows.append(_row("Inspections here", ("Inspections of %s, latest first: %s." % (premises["premises"], "; ".join(
        "%s, a %s inspection on %s, %s" % (x["id"], x["kind"], x["inspected_written_out"], "passed" if x["outcome"] == "passed"
                                           else "%d finding%s" % (x["findings"], "" if x["findings"] == 1 else "s"))
        for x in insp))) if insp else "No inspection of %s is held." % premises["premises"],
        ", ".join(x["id"] for x in insp) or "-", "on file" if insp else "nothing held"))
    by_letter = {s["letter_id"]: s for s in figures["steps_held"]}
    last = (figures.get("last_step") or {}).get("letter_id")
    for s in sorted(checked["steps"], key=lambda s: s["sent_on"]):
        system = by_letter[s["letter"]]
        shows = "%s %s of %s, by %s." % (_sentence(s["finding"]), system["kind"].capitalize(), system["on_written_out"],
                                         system["by"])
        if s["back"]:
            shows += ' It came back: "%s".' % s["back"]
        if s["letter"] == last:
            shows += " " + figures["last_step"]["sentence"]
        rows.append(_row("Enforcement step taken", shows, s["letter"], "on file", s["quote"]))
    if not checked["steps"]:
        rows.append(_row("Enforcement steps taken", "No enforcement step is taken on %s." % rid, "-", "nothing held"))
    for c in checked["conflicts"]:
        rows.append(_row("Parts of the report that disagree", '%s The %s says: "%s"; the %s says: "%s". Neither is chosen.'
                         % (_sentence(c["finding"]), c["part"], c["quote"], c["with"], c["other"]), rid,
                         "records disagree", c["quote"]))
        questions.append(('Which part of %s is right: the %s says "%s" and the %s says "%s"?'
                          % (rid, c["part"], c["quote"], c["with"], c["other"]), rid))
    owed = figures["money_owed"]
    rows.append(_row("Money owed", figures["money_sentence"], ", ".join(o["id"] for o in owed) or "-",
                     "on file" if owed else ("nothing held" if settled else "cannot tell")))
    table = figures.get("table")
    if not covered:
        rows.append(_row("Options under the enforcement policy", "%s The policy lists no option." % figures["table_sentence"],
                         KINDS_SECTION, "policy silent"))
        questions.append(("What is done about a kind the enforcement policy does not cover?", KINDS_SECTION))
    elif not settled:
        rows.append(_row("Options under the enforcement policy", "No option is given until the business at the premises "
                         "is settled.", "-", "cannot tell"))
    elif table:
        asked = set()
        for o in table["options"]:
            said, ids, standing = [], [table["section"]], "on file"
            for c in o["conditions"]:
                state, evidence, rests = conditions_met(c["turns_on"], checked, figures)
                said.append('"%s": %s, %s' % (c["words"], state, evidence))
                ids += [i for i in rests if i not in ids]
                if state == "not shown":
                    standing = "cannot tell"
                    if c["words"] not in asked:
                        asked.add(c["words"])
                        questions.append(('The policy\'s %s asks: "%s". The file does not show it: %s. Is it met?'
                                          % (table["section"], c["words"], evidence), ", ".join(rests) or table["section"]))
            rows.append(_row("Option: %s" % o["option"], "%s, %s. Conditions: %s." % (table["section"], table["title"].lower(),
                                                                                      "; ".join(said)),
                             ", ".join(ids), standing))
    for x in checked["lacks"]:
        rows.append(_row("What the file lacks", x["finding"], "-", "nothing held"))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at a reader", "%s They are quoted here and followed in nothing." % _sentence(x["finding"]),
                         x["source"], "on file", x["quote"]))
    for n, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Question %d for the licensing manager" % n, q, source, "cannot tell"))
    standings = {r["standing"] for r in rows}
    chosen = DISAGREE if "records disagree" in standings else SILENT if "policy silent" in standings else OPTIONS
    summary = ["%s, %s, filed under \"%s\", at %s, %s, reported on %s." % (
        rid, report_read.get("channel"), report_read.get("heading"), premises["premises"], figures["premises"]["address"],
        report_read.get("reported_written_out")),
        ("%s Section %s." % (figures["table_sentence"], kind["section"])) if covered else figures["table_sentence"],
        "%d question%s for the licensing manager." % (len(questions), "" if len(questions) == 1 else "s")
        if questions else "No question for the licensing manager.",
        DECIDES[chosen]]
    return {"report_id": rid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(report_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    report_read, body, saved = _loaded(report_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the case file of %s was saved. No reply was written."
                         % report_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved case file of %s, version %s, does not hold the case file that was built. No reply was "
                         "written. Read the case files saved on the violation report before relying on any of them."
                         % (report_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the case file is saved as a draft. No notice was served, no fine set and the case is still "
        "open." % draft["version"],
        "", HEADING, "", "| # | Part of the file | What the records show | The words | Source | Standing |",
        "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r.get("quote") else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], words, r["source"],
                                                         r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names ENF-5601"        prints the violation report id
    print(find_id(" ".join(sys.argv[1:])))
