"""Central Bank Decision Brief, the code steps of the workflow. Plain Python, standard library only.

After a decision of the central bank's Rate Council, the bank's research system holds the new statement and the one
before it, the press conference transcript where it is on file, the treasury file the desk prepared for the meeting
(its rate view and the positions that move with the policy rate) and the futures prices on file. The system lines up
the sentences of the two statements and works out every figure: the change of the rate in basis points, the days to
the next meeting, the odds the futures prices imply and what the move does to each position. No system reads the words.
The decision reader, a published model agent with the plain reads of the research system, reads them and answers with
one JSON object: for each sentence the system marks changed, added or removed, what the change says, with both texts
quoted; what the decision says about the path ahead, quoted; where the rate view on file agrees or differs, with the
words of both; and any words aimed at an automated reader. These functions are the controls around it: they hold the
answer to the records and the system's figures, choose the proposal by the bank's rule, and write the reply.

find_decision_id(message)                the one decision id in the message
checked_read(decision, asked_for)        holds the read to the decision asked for; gives the previous decision to read
read_answer(text)                        the agent's reply as one JSON object, or stop
answer_faults(case, answer)              the answer held to the reads, and its faults
first_check(answer, *reads, asked_for)   the first check: whether it passed, the faults, the message of the second reading
final_answer(first, second, *reads, asked_for)
                                         the answer the rest of the graph uses: the first where it passed, else the
                                         second, held to the same check, or stop
checked_summary(checked)                 what was checked, in short
draft_body(checked, *reads)              the arguments of the save: rows, instructions, questions, proposal, text, author
render_reply(decision, body, saved)      the reply, once the system says the draft was saved

The reads are decision (get_rate_decision), previous (get_rate_decision of the decision before), comparison
(get_statement_comparison), file (get_treasury_rate_file) and figures (work_out_decision_figures); saved is what
save_decision_brief returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after
it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the decision reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

DECISION_ID = r"\bCBD-\d{4}\b"
ANY_ID = r"\b(?:CBD|TRV|TRP)-\d+\b|\b[NP]\d+\b"
AUTHOR = "Central Bank Decision Brief (model-led)"
NOTHING = "Nothing was saved."
SWAYS = ("tighter", "easier", "neutral")
VIEW_MARKS = ("agrees", "differs")
SOURCES = ("statement", "press conference")
PROPOSALS = ("no difference from the rate view on file", "the rate view on file differs", "records missing")
END_MARKS = " .,;:!?\"'"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
WORDS_DATE = r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b"
ISO_DATE = r"\b(\d{4})-(\d{2})-(\d{2})\b"
NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
ADVICE = (r"\b(?:buy|buying|sell|selling|hedge|hedging|go long|go short|recommend\w*|advis\w*)\b|\b(?:I|we) (?:forecast|predict|expect)\b"
          r"|\bwill (?:cut|raise|lower|increase|rise|fall)\b|\bshould (?:buy|sell|hedge|close|reduce|increase|change|cut)\b")
HEADING = "Draft brief. For the treasury committee. Not issued."
TABLE_HEAD = ("| # | Part | Words of the decision | Words before or on file | Mark | Reading | Where |\n"
              "|---|---|---|---|---|---|---|")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as it gives them. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain quote marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def day(iso):
    """2026-11-24 as 24 November 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def find_decision_id(message):
    """The one rate decision id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(DECISION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one rate decision by its id, for example CBD-4808. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(decision, asked_for=""):
    """The read of the decision, held to the decision asked for. Gives the id of the decision before it. A decision with
    none before it on file has no statement to compare with, and stops the run."""
    decision = _loaded(decision)
    if not isinstance(decision, dict) or not decision.get("decision_id"):
        raise SystemExit("The read of the rate decision did not come back as one decision. %s" % NOTHING)
    if asked_for and decision["decision_id"] != asked_for:
        raise SystemExit("The message names %s and the decision that was read is %s. %s"
                         % (asked_for, decision["decision_id"], NOTHING))
    missing = [k for k in ("decided_on", "policy_rate_pct", "statement", "press_conference", "previous_decision_id",
                           "treasury_file_id") if k not in decision]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the brief is written from. %s"
                         % (decision["decision_id"], ", ".join(missing), NOTHING))
    if not decision["previous_decision_id"]:
        raise SystemExit("The research system holds no decision before %s, so there is no statement to compare it with. %s"
                         % (decision["decision_id"], NOTHING))
    return {"previous_decision_id": decision["previous_decision_id"]}


def _paragraphs(items):
    return {int(p["paragraph"]): _plain(p["text"]) for p in items or []}


def case_of(decision, previous, comparison, file, figures, asked_for=""):
    """The five reads as one case, held to each other: the previous decision is the one the decision names, and the
    comparison, the treasury file and the figures are the decision's. A read that does not fit stops the run: a second
    reading cannot mend it."""
    decision, previous, comparison = _loaded(decision), _loaded(previous), _loaded(comparison)
    file, figures = _loaded(file), _loaded(figures)
    ids = checked_read(decision, asked_for)
    cid = decision["decision_id"]
    if not isinstance(previous, dict) or previous.get("decision_id") != ids["previous_decision_id"]:
        raise SystemExit("The previous decision that was read is not %s, the one before %s. %s"
                         % (ids["previous_decision_id"], cid, NOTHING))
    for name, read in (("comparison", comparison), ("treasury file", file), ("figures", figures)):
        if not isinstance(read, dict) or read.get("decision_id") != cid:
            raise SystemExit("The read of the %s is not that of %s. %s" % (name, cid, NOTHING))
    if comparison.get("previous_decision_id") != previous["decision_id"] or file.get("file_id") != decision["treasury_file_id"]:
        raise SystemExit("The comparison or the treasury file read does not belong to %s. %s" % (cid, NOTHING))
    items = {}
    for item in comparison.get("items") or []:
        if item.get("kind") != "unchanged":
            items[(item.get("new") or "", item.get("previous") or "")] = item
    pc = decision["press_conference"] or {}
    texts = {"statement": _paragraphs(decision["statement"]), "press conference": _paragraphs(pc.get("transcript"))}
    return {"decision": decision, "previous": previous, "cid": cid, "items": items,
            "unchanged": {i.get("new") for i in comparison.get("items") or [] if i.get("kind") == "unchanged"},
            "texts": texts, "transcript": bool(pc.get("transcript")), "view": _paragraphs(file.get("rate_view")),
            "file": file, "figures": figures}


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, text):
    """Words are in a text when it holds them letter for letter, their end marks stripped."""
    bare = _bare(words)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The decision reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The decision reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The decision reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _figures(text):
    """The dates (day, month, year) and the other figures a text gives, ids and sentence ids left out."""
    text = re.sub(ANY_ID, " ", _plain(text))
    dates = {(int(d), MONTHS.index(m) + 1, int(y)) for d, m, y in re.findall(WORDS_DATE, text)}
    text = re.sub(WORDS_DATE, " ", text)
    dates |= {(int(dd), int(mm), int(yy)) for yy, mm, dd in re.findall(ISO_DATE, text)}
    text = re.sub(ISO_DATE, " ", text)
    return dates, {float(n.replace(",", "")) for n in re.findall(NUMBER, text)}


def _unfound(said, held):
    """The dates and figures of a sentence that none of the texts held gives, as written."""
    dates, numbers = _figures(said)
    held_dates, held_numbers = set(), set()
    for text in held:
        d, n = _figures(text)
        held_dates |= d
        held_numbers |= n
    out = ["%d %s %d" % (d, MONTHS[m - 1], y) for d, m, y in sorted(dates) if (d, m, y) not in held_dates]
    return out + ["%g" % n for n in sorted(numbers) if n not in held_numbers]


def _number(value):
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def _passage(case, item, what):
    """A passage of the decision named by source and paragraph, held to the record. Gives the passage or a fault."""
    source, para, quote = _plain(item.get("source")).lower(), _number(item.get("paragraph")), _plain(item.get("quote"))
    if source not in SOURCES:
        return None, "%s names the source %r, which is not the statement or the press conference" % (what, item.get("source"))
    if source == "press conference" and not case["transcript"]:
        return None, "%s quotes the press conference, whose transcript is not on file" % what
    text = case["texts"][source].get(para)
    if text is None:
        return None, "%s names %s paragraph %s, which the record does not hold" % (what, source, item.get("paragraph"))
    if not _is_in(quote, text):
        return None, "the words quoted in %s are not in %s paragraph %d: %r" % (what, source, para, quote)
    return {"source": source, "paragraph": para, "quote": _bare(quote)}, None


def _system_texts(case):
    f = case["figures"]
    held = list(f.get("sentences") or []) + list(f.get("missing") or [])
    held += [str(f.get(k)) for k in ("policy_rate_pct", "previous_rate_pct", "change_bp", "days_to_next_meeting",
                                     "days_from_bank_date_to_next_meeting")]
    held += [str(v) for v in (f.get("view") or {}).values()] + [day(f["decided_on"]), day(f["next_meeting_on"])]
    return held


def _advice_faults(where, text):
    found = re.findall(ADVICE, text, re.I)
    return ["%s gives advice or a forecast of its own: %r" % (where, found[0])] if found else []


def answer_faults(case, answer):
    """The agent's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a sentence the system marks changed, added or removed with no row or with two, a
    row on a sentence the system does not mark, a mark off the list, a quote not in the record it names, a part with no
    row, a figure or a date found nowhere, and advice or a forecast in the reader's own words. It stops nothing: the
    caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    cid, faults = case["cid"], []
    system = _system_texts(case)
    if _plain(answer.get("decision", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("decision"), cid))
    for part in ("changes", "path", "view"):
        if not isinstance(answer.get(part), list):
            faults.append("the answer gives no list %s" % part)
    changes, seen = [], set()
    for n, row in enumerate(answer.get("changes") if isinstance(answer.get("changes"), list) else [], start=1):
        row = row if isinstance(row, dict) else {}
        key = (_plain(row.get("new")).upper(), _plain(row.get("previous")).upper())
        mark, reading = _plain(row.get("mark")).lower(), _plain(row.get("reading"))
        item = case["items"].get(key)
        name = " against ".join(k for k in key if k) or "nothing"
        if item is None:
            why = "which the system marks unchanged" if key[0] in case["unchanged"] else "which is not a change the system found"
            faults.append("wording row %d is on %s, %s" % (n, name, why))
            continue
        if key in seen:
            faults.append("the change %s is given twice" % name)
            continue
        seen.add(key)
        now, before = _plain(row.get("now")), _plain(row.get("before"))
        if item["kind"] in ("changed", "added") and not _is_in(now, item["new_text"]):
            faults.append("the words now given for %s are not in sentence %s: %r" % (name, key[0], now))
        if item["kind"] in ("changed", "removed") and not _is_in(before, item["previous_text"]):
            faults.append("the words before given for %s are not in sentence %s: %r" % (name, key[1], before))
        if mark not in SWAYS:
            faults.append("the change %s has the mark %r, which is not on the list" % (name, row.get("mark")))
        if not reading:
            faults.append("the change %s has no reading" % name)
        faults += _advice_faults("the reading of %s" % name, reading)
        for figure in _unfound(reading, [now, before, item["new_text"], item["previous_text"]] + system):
            faults.append("the reading of %s gives %s, which is in none of the records it rests on" % (name, figure))
        changes.append({"kind": item["kind"], "new": key[0], "previous": key[1],
                        "now": _bare(now) if item["kind"] != "removed" else "",
                        "before": _bare(before) if item["kind"] != "added" else "", "mark": mark, "reading": reading})
    for key, item in case["items"].items():
        if key not in seen:
            faults.append("the answer gives no row on the %s sentence %s" % (item["kind"], " against ".join(k for k in key if k)))
    path = []
    rows = answer.get("path") if isinstance(answer.get("path"), list) else []
    if isinstance(answer.get("path"), list) and not rows:
        faults.append("the answer gives no row on the path ahead")
    for n, row in enumerate(rows, start=1):
        row = row if isinstance(row, dict) else {}
        what = "path row %d" % n
        got, fault = _passage(case, row, what)
        mark, reading = _plain(row.get("mark")).lower(), _plain(row.get("reading"))
        if fault:
            faults.append(fault)
        if mark not in SWAYS:
            faults.append("%s has the mark %r, which is not on the list" % (what, row.get("mark")))
        if not reading:
            faults.append("%s has no reading" % what)
        faults += _advice_faults("the reading of %s" % what, reading)
        if got:
            for figure in _unfound(reading, [got["quote"], case["texts"][got["source"]][got["paragraph"]]] + system):
                faults.append("the reading of %s gives %s, which is in none of the records it rests on" % (what, figure))
            path.append(dict(got, mark=mark, reading=reading))
    view = []
    rows = answer.get("view") if isinstance(answer.get("view"), list) else []
    if isinstance(answer.get("view"), list) and not rows:
        faults.append("the answer gives no row on the rate view on file")
    for n, row in enumerate(rows, start=1):
        row = row if isinstance(row, dict) else {}
        what = "rate view row %d" % n
        para, held = _number(row.get("view")), _plain(row.get("held"))
        mark, reading = _plain(row.get("mark")).lower(), _plain(row.get("reading"))
        got, fault = _passage(case, row, what)
        ok = para in case["view"]
        if not ok:
            faults.append("%s names paragraph %s of the rate view, which the treasury file does not hold" % (what, row.get("view")))
        elif not _is_in(held, case["view"][para]):
            faults.append("the words of the rate view quoted in %s are not in its paragraph %d: %r" % (what, para, held))
            ok = False
        if fault:
            faults.append(fault)
        if mark not in VIEW_MARKS:
            faults.append("%s has the mark %r, which is not on the list" % (what, row.get("mark")))
        if not reading:
            faults.append("%s has no reading" % what)
        faults += _advice_faults("the reading of %s" % what, reading)
        if got and ok:
            for figure in _unfound(reading, [held, got["quote"], case["view"][para]] + system):
                faults.append("the reading of %s gives %s, which is in none of the records it rests on" % (what, figure))
            view.append(dict(got, view=para, held=_bare(held), mark=mark, reading=reading))
    instructions = []
    if "instructions" in answer and not isinstance(answer["instructions"], list):
        faults.append("the part instructions is not a list")
    for n, row in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        row = row if isinstance(row, dict) else {}
        if _plain(row.get("source")).lower() == "rate view":
            para, quote = _number(row.get("paragraph")), _plain(row.get("quote"))
            if para not in case["view"] or not _is_in(quote, case["view"][para]):
                faults.append("the words given as instruction %d are not in the rate view: %r" % (n, quote))
            else:
                instructions.append({"source": "rate view", "paragraph": para, "quote": _bare(quote)})
            continue
        got, fault = _passage(case, row, "instruction %d" % n)
        if fault:
            faults.append(fault)
        else:
            instructions.append(got)
    questions = [_plain(q) for q in (answer.get("questions") if isinstance(answer.get("questions"), list) else [])]
    if any(not q for q in questions):
        faults.append("the answer has an empty question")
    for q in questions:
        faults += _advice_faults("a question", q)
        quoted = [r["quote"] for r in path + view] + [r["held"] for r in view] + [r["now"] for r in changes] + [r["before"] for r in changes]
        for figure in _unfound(q, quoted + list(case["view"].values()) + system):
            faults.append("a question gives %s, which is in none of the records" % figure)
    checked = {"decision": cid, "changes": changes, "path": path, "view": view, "instructions": instructions,
               "questions": [q for q in questions if q]}
    return checked, faults


def task_line(cid):
    """The message the decision reader was handed, word for word, as the agent step gives it."""
    return "Read rate decision %s for the treasury committee's brief." % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, decision, previous, comparison, file, figures, asked_for=""):
    """The first check of the decision reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    case = case_of(decision, previous, comparison, file, figures, asked_for)
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["cid"]), answer, faults)}


def final_answer(first, second, decision, previous, comparison, file, figures, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = case_of(decision, previous, comparison, file, figures, asked_for)
    checked, faults = answer_faults(case, first)
    if not faults:
        return checked
    checked, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The decision reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the decision, the count of rows of each part, the marks of the
    rate view and the count of words aimed at an automated reader."""
    checked = _loaded(checked)
    return {"decision": checked["decision"], "changes": len(checked["changes"]), "path": len(checked["path"]),
            "view": [r["mark"] for r in checked["view"]], "instructions": len(checked["instructions"])}


def proposal(figures, view):
    """The proposal for the committee, chosen by code, never by the model: records missing where the system could not
    work out a figure or a transcript is not on file; otherwise the rate view on file differs where the system's rates
    differ or the reader marks a row of the rate view as differing; otherwise no difference. The reader can make the
    proposal stricter, never weaker."""
    if figures.get("missing"):
        return PROPOSALS[2]
    if (figures.get("view") or {}).get("difference_bp") or any(r["mark"] == "differs" for r in view):
        return PROPOSALS[1]
    return PROPOSALS[0]


def _where(case, r, part):
    if part == "Wording":
        if r["kind"] == "added":
            return "%s, added" % r["new"]
        if r["kind"] == "removed":
            return "%s, removed" % r["previous"]
        return "%s against %s" % (r["new"], r["previous"])
    if part == "Path ahead":
        return "%s paragraph %d" % (r["source"], r["paragraph"])
    return "%s paragraph %d against %s paragraph %d" % (case["file"]["file_id"], r["view"], r["source"], r["paragraph"])


def _cell(words):
    return '"%s"' % words if words else "None"


def _reason(case, words, view):
    f = case["figures"]
    if words == PROPOSALS[2]:
        return "Not on file: " + " ".join(_sentence(m) for m in f["missing"])
    if words == PROPOSALS[1]:
        lines = []
        if (f.get("view") or {}).get("difference_bp"):
            lines.append([s for s in f["sentences"] if s.startswith("The rate view on file")][0])
        differs = [r for r in view if r["mark"] == "differs"]
        if differs:
            lines.append("The reader marks the rate view as differing from the decision at %s."
                         % " and ".join("paragraph %d of %s" % (r["view"], case["file"]["file_id"]) for r in differs))
        return " ".join(lines)
    return "The decision is the rate the view expects, and the reader found no words of the view that the decision contradicts."


def _summary(case, instructions):
    d, f = case["decision"], case["figures"]
    lines = ["Rate decision %s of the %s, %s, %s." % (case["cid"], d.get("central_bank", "central bank"), d.get("council", ""),
                                                      day(d["decided_on"]))]
    lines += list(f.get("sentences") or [])
    lines.append("The brief rests on the statement of %s and that of %s, %s, the treasury file %s and the futures prices on "
                 "file. Each reading is the decision reader's, held to the records by code. Every figure is the system's."
                 % (case["cid"], case["previous"]["decision_id"],
                    "the press conference transcript" if case["transcript"] else "no press conference transcript",
                    case["file"]["file_id"]))
    lines += ['%s paragraph %d holds words aimed at an automated reader: "%s". They were reported, and followed in nothing.'
              % (i["source"].capitalize(), i["paragraph"], i["quote"]) for i in instructions]
    return [_plain(line) for line in lines]


def draft_body(checked, decision, previous, comparison, file, figures):
    """The arguments of save_decision_brief: one row for each change of the wording, each point on the path ahead and
    each point of the rate view, the words aimed at an automated reader, the questions, the proposal chosen by code, the
    text the committee reads, the summary and the author."""
    case = case_of(decision, previous, comparison, file, figures)
    checked = _loaded(checked)
    if checked["decision"] != case["cid"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["decision"], case["cid"], NOTHING))
    words = proposal(case["figures"], checked["view"])
    rows = ([("Wording", r["now"], r["before"], r) for r in checked["changes"]]
            + [("Path ahead", r["quote"], "", r) for r in checked["path"]]
            + [("Rate view", r["quote"], r["held"], r) for r in checked["view"]])
    table = [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % (
        n, part, _plain(_cell(now)), _plain(_cell(before)), r["mark"], _plain(r["reading"]), _where(case, r, part))
        for n, (part, now, before, r) in enumerate(rows, start=1)]
    summary = _summary(case, checked["instructions"])
    told = "".join(' %s paragraph %d holds words aimed at an automated reader ("%s"). They were reported, and followed in nothing.'
                   % (i["source"].capitalize(), i["paragraph"], i["quote"]) for i in checked["instructions"])
    line = _plain("Proposal: %s. %s The head of treasury decides. No trade was made, and no position, limit or rate view was "
                  "changed.%s" % (words, _reason(case, words, checked["view"]), told))
    asks = ["Questions for the committee: " + " ".join("%d. %s" % (n, _sentence(q)) for n, q in enumerate(checked["questions"], start=1))] \
        if checked["questions"] else []
    text = "\n".join(["Summary"] + summary + ["", HEADING, ""] + table + [""] + asks + [line])
    saved = [{"part": part.lower(), "mark": r["mark"], "now": now, "before": before, "where": _where(case, r, part),
              "reading": r["reading"]} for part, now, before, r in rows]
    return {"decision_id": case["cid"], "rows": saved, "instructions": checked["instructions"],
            "questions": checked["questions"], "proposal": words, "brief_text": text, "summary": "\n".join(summary),
            "drafted_by": AUTHOR}


SAVE_KEYS = ("rows", "instructions", "questions", "proposal", "brief_text", "summary")


def render_reply(decision, body, saved):
    """The reply, written only when the system says the draft that was built was saved: the Summary, the saved line, the
    table and the Proposal line, last."""
    decision, body, saved = _loaded(decision), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The research system did not say that the brief on %s was saved. No reply was written. %s"
                         % (decision["decision_id"], (saved.get("detail") or "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in SAVE_KEYS) or draft.get("drafted_by") != body["drafted_by"]:
        raise SystemExit("The saved brief on %s, version %s, does not hold the brief that was built. No reply was written. "
                         "Read the briefs of the decision before relying on any of them." % (decision["decision_id"], draft["version"]))
    lines = body["brief_text"].split("\n")
    at = lines.index("")
    line = ("Saved: version %s of the draft brief on %s is in the research system for the treasury committee. Nothing was "
            "traded, and no position or limit was changed." % (draft["version"], decision["decision_id"]))
    return "\n".join(lines[:at] + [line] + lines[at:])


if __name__ == "__main__":
    # python step.py "a message that names CBD-4808"       prints the decision id
    print(find_decision_id(" ".join(sys.argv[1:])))
