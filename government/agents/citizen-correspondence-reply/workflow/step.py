"""Citizen Correspondence Reply, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the writing. The drafter reads the case with its own look-ups and writes the reply
sentence by sentence, each with the records it rests on and the words it quotes. The checker reads the case itself and
marks each sentence supported, not supported, or a promise the record does not make, with the record and the runs of
words it rests on, one run for each field. Code holds both to the fixed read of the case made earlier in the graph:
every id is one the read holds, every quote and every run of the checker is in its source letter for letter,
every date, time and figure of a sentence stands in one of its sources, the reply has each part the reply standards
require and no internal code, and no sentence is marked not supported or a promise. Any fault stops the run before the
save. Code then writes the rows, the summary and the proposal, and after the save the reply the team leader reads.

find_request_id(message)                the one service request id in the message
checked_read(case, asked_for)           holds the read to the request asked for, or stops
parse_answer(answer, who)               a model agent's answer as a dict
draft_for_checker(case, answer)         the drafter's sentences as the checker is handed them, or stops
draft_faults(case, draft)               the drafter's answer held to the read, and its faults
verdict_faults(case, sentences, verdicts)  the checker's answer held to the read, its faults and its refusals
check_draft(case, draft, verdicts)      holds the drafter's and the checker's answers to the read, or stops
first_draft_check(case, answer)         the first check of the drafter's answer, and the message of its second reading
final_draft(case, first, second)        the drafter's answer the rest uses: the first where it passed, else the second
first_verdicts_check(case, draft, answer)  the first check of the checker's answer, and the message of its second reading
final_verdicts(case, draft, first, second) the checker's answer the rest uses: the first where it passed, else the second
proposal(case)                          the one proposal, by the first rule that holds
save_body(case, checked)                the arguments of save_case_reply
render_reply(case, body, saved)         what the team leader reads at the approval step
send_arguments(case, body, saved)       the request and the version of the saved draft, for the send after an approval

case is what get_reply_case returns, draft and verdicts what the two agent steps give (their .text), body what
save_body gives and saved what save_case_reply returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used. The drafter's faults go back to the
drafter, the faults of the checker's answer to the checker. A sentence the checker marks not supported or a promise is
not a fault of either answer to mend: it stops the run, as before.
"""
import json
import re
import sys

REQUEST_ID = r"\bREQ-\d{4}\b"
SOURCE_ID = r"^(REQ|RPL|LTR|SG|CPF|RES)-\d+$"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
AUTHOR = "Citizen Correspondence Reply"
NOTHING = "No reply was drafted and nothing was saved."
HEADING = "Draft case reply. For the team leader. Not issued."
SEND = "for the team leader to approve and send"
DIFFER = "for the team leader, the accounts differ"
HOLDING = "for the team leader, a holding reply; the full reply waits"
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
PARTS = {"format line": ("The recorded format", "followed"), "reference": ("The reference", "in the reply"),
         "your letter": ("The resident's letter", "in the reply"), "what was done": ("What was done", "in the reply"),
         "not in the record": ("What the record does not show", "not in the record"),
         "accounts differ": ("Where the accounts differ", "disagree"), "apology": ("An apology", "in the reply"),
         "what happens next": ("What happens next", "in the reply"), "not finished": ("The work is not finished", "in the reply"),
         "complaint stage": ("The complaint stage", "in the reply"),
         "how to take it further": ("How to take it further", "in the reply")}
REQUIRED = ("reference", "what was done", "what happens next", "how to take it further")
VERDICTS = ("supported", "not supported", "promise")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
TIME = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
READ_KEYS = ("id", "request", "resident", "history", "work_records", "contact_preference", "complaint", "service_guide",
             "added_by_the_authority")
WORKED_KEYS = ("received_written_out", "guide_sections_that_apply", "nothing_done_recorded", "next_step",
               "records_without_reason", "complaint_stage", "complaint_stage_sentence", "case_closed", "accounts_differ",
               "format_recorded", "format_line", "vulnerability", "vulnerability_sentence", "format_sentence")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def find_request_id(message):
    """The one service request id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one service request by its id, for example REQ-6121. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the case for a reply, held to the request asked for and to the parts the checks use."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the case did not come back as one service request. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the case that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    worked = case.get("added_by_the_authority") or {}
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in worked]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (case["id"], ", ".join(missing), NOTHING))
    return case


def parse_answer(answer, who="the drafter"):
    """A model agent's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it,
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The answer of %s is not one JSON object, so nothing was saved." % who)
    return answer


# ---------------------------------------------------------------- the records of the read, by id

def _strings(node):
    """Every text and number in a value, each as a string."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, bool) or node is None:
        return
    else:
        yield str(node)


def sources_of(case):
    """The text of every record the read holds, by id: the request, the request a complaint is about, each reply sent,
    each resident's letter, each guide section, the contact preference and the resident."""
    main, index = case["id"], {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    worked = {k: v for k, v in case["added_by_the_authority"].items() if k != "guide_sections_that_apply"}
    add(main, [case["request"], worked, [w for w in case["work_records"] if w.get("request_id") in (None, main)]])
    about = (case.get("complaint") or {}).get("request_complained_of_record")
    histories = [case["history"]] + ([about.get("history") or []] if about else [])
    if about:
        add(about["id"], [{k: v for k, v in about.items() if k != "history"},
                          [w for w in case["work_records"] if w.get("request_id") == about["id"]]])
    for other in case.get("other_requests_of_the_resident") or []:
        if not about or other["id"] != about["id"]:
            add(other["id"], {k: v for k, v in other.items() if k != "history"})
            histories.append(other.get("history") or [])
    for history in histories:
        for h in history:
            if h.get("letter_id"):
                add(h["letter_id"], h)
            elif h.get("reply_id"):
                add(h["reply_id"], [h.get("reply_text"), h.get("at"), h.get("at_written_out"), h.get("sent_by")])
            elif history is case["history"]:
                add(main, h)
    for s in case["service_guide"] + case["added_by_the_authority"]["guide_sections_that_apply"]:
        if s["id"] not in index:
            add(s["id"], [s["title"], s["text"]])
    if case.get("contact_preference"):
        add(case["contact_preference"]["id"], case["contact_preference"])
    if case.get("resident"):
        add(case["resident"]["id"], case["resident"])
    return index


def _bare(text):
    return _norm(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _quoted(quote, texts):
    bare = _bare(quote)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def _runs(verdict):
    """The runs of words a verdict of the checker quotes, each one held to its record by itself: the list under quotes,
    and a single string under quote, the older shape, as a list of one. Empty runs are left out."""
    runs = []
    for key in ("quotes", "quote"):
        value = verdict.get(key)
        runs += value if isinstance(value, list) else [] if value is None else [value]
    return [run for run in runs if _bare(run)]


def _figures(text):
    """The dates (day, month, year or None), times (HH:MM) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _norm(text))
    dates, times = set(), set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    for found in TIME.finditer(text):
        times.add("%02d:%s" % (int(found.group(1)), found.group(2)))
    text = TIME.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, times, numbers


def _unfound(text, texts):
    """The dates, times and figures of a text that none of the texts holds, as written in the text."""
    dates, times, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_times = set().union(*(h[1] for h in held)) if held else set()
    held_numbers = set().union(*(h[2] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, [k for k, v in MONTHS.items() if v == month][0].capitalize(),
                                     " %d" % year if year else ""))
    out += sorted(t for t in times if t not in held_times)
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


# ---------------------------------------------------------------- the checks

def _stage(case):
    return (case["added_by_the_authority"]["complaint_stage"] or {}).get("stage")


def _is_complaint(case):
    return case.get("complaint") is not None


def _check_rests(label, item, index, faults):
    """A sentence or a point: its sources are ids the read holds, its quotes are in those sources, and every date, time
    and figure of its text stands in one of them."""
    sources = item.get("sources")
    if not isinstance(sources, list) or not sources:
        faults.append("%s names no record it rests on" % label)
        return
    texts = []
    for source in sources:
        sid = _plain(source).upper()
        if not re.match(SOURCE_ID, sid):
            faults.append("%s names %s, which is not a record id" % (label, _plain(source) or "an empty source"))
        elif sid not in index:
            faults.append("%s names %s, which is not a record the system holds for this case" % (label, sid))
        else:
            texts += index[sid]
    if not texts:
        return
    quotes = item.get("quotes") or []
    if not isinstance(quotes, list):
        quotes = [quotes]
    for quote in quotes:
        if _bare(quote) and not _quoted(quote, texts):
            faults.append('the words "%s" of %s are not in %s' % (_bare(quote), label, ", ".join(map(_plain, sources))))
    for figure in _unfound(item.get("text"), texts):
        faults.append('%s gives "%s", which none of its sources holds' % (label, figure))


def draft_for_checker(case, answer):
    """The drafter's sentences as the checker is handed them: the request's id and each sentence with its number,
    paragraph, part, text, sources and quotes, and nothing else of the drafter's answer. It stops when the answer is not
    one JSON object, drafts nothing, is for another request or holds no sentence, so the checker is not called."""
    case = _loaded(case)
    draft, main = parse_answer(answer, "the drafter"), case["id"]
    if _plain(draft.get("outcome")).lower() != "drafted":
        raise SystemExit("The drafter drafted no reply to %s: %s Nothing was saved."
                         % (main, _sentence(draft.get("note") or "it gave no reason")))
    if _bare(draft.get("request")).upper() != main:
        raise SystemExit("The draft is for %s, not %s. %s" % (_plain(draft.get("request")) or "no request", main, NOTHING))
    sentences = draft.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        raise SystemExit("The draft of %s holds no sentence, so nothing was saved." % main)
    keys = ("number", "paragraph", "part", "text", "sources", "quotes")
    return {"request": main, "sentences": [{k: s.get(k) for k in keys} if isinstance(s, dict) else {} for s in sentences]}


def draft_faults(case, draft):
    """The drafter's answer held to the read. Gives the parts the rest uses (the sentences in order, the words that try
    to instruct, the points for the team leader) and the list of faults, each a short sentence. It stops nothing on a
    fault: the caller decides. It stops the run only where the drafter says it drafted no reply, which is its answer and
    not a fault a second reading mends."""
    case = _loaded(case)
    try:
        draft = parse_answer(draft, "the drafter")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    worked, main, index = case["added_by_the_authority"], case["id"], sources_of(case)
    faults = []
    if _plain(draft.get("outcome")).lower() != "drafted":
        raise SystemExit("The drafter drafted no reply to %s: %s Nothing was saved."
                         % (main, _sentence(draft.get("note") or "it gave no reason")))
    if _bare(draft.get("request")).upper() != main:
        faults.append("the draft is for %s, not %s" % (_plain(draft.get("request")) or "no request", main))
    sentences = draft.get("sentences")
    if not isinstance(sentences, list) or not sentences:
        return None, faults + ["the draft holds no sentence"]
    kept, last_paragraph = [], 1
    for n, s in enumerate(sentences, start=1):
        s = s if isinstance(s, dict) else {}
        label = "sentence %d" % n
        if s.get("number") != n:
            faults.append("%s is numbered %s" % (label, _plain(s.get("number")) or "nothing"))
        paragraph = s.get("paragraph")
        if not isinstance(paragraph, int) or paragraph < last_paragraph:
            faults.append("%s is in paragraph %s, out of order" % (label, _plain(paragraph) or "none"))
            paragraph = last_paragraph
        last_paragraph = paragraph
        part = _plain(s.get("part")).lower()
        if part not in PARTS:
            faults.append('%s has the part "%s", which is not on the list' % (label, _plain(s.get("part"))))
        text = _plain(s.get("text"))
        if not text:
            faults.append("%s is empty" % label)
        _check_rests(label, s, index, faults)
        kept.append({"number": n, "paragraph": paragraph, "part": part, "text": text,
                     "sources": [_plain(x).upper() for x in s.get("sources") or []],
                     "quotes": [_bare(q) for q in (s.get("quotes") or []) if _bare(q)]})
    reply = " ".join(s["text"] for s in kept)
    codes = sorted(set(re.findall(ANY_ID, reply)) - {main} - set(re.findall(r"\bSG-\d+\b", reply)))
    if codes:
        faults.append("the reply names %s, an internal code a reply to a resident does not carry" % ", ".join(codes))
    parts = [s["part"] for s in kept]
    needed = list(REQUIRED) + (["complaint stage"] if _is_complaint(case) else []) + \
        (["not finished"] if not worked["case_closed"] else []) + (["accounts differ"] if worked["accounts_differ"] else []) + \
        (["apology"] if worked["records_without_reason"] else [])
    for part in needed:
        if part not in parts:
            faults.append("the reply has no sentence on %s, which the reply standards require" % part)
    if "complaint stage" in parts and not _is_complaint(case):
        faults.append("the reply gives a complaint stage, and the request is not a complaint")
    if "not finished" in parts and worked["case_closed"]:
        faults.append("the reply says the work is not finished, and the case is closed")
    line = worked["format_line"]
    if line and (parts[0] != "format line" or kept[0]["text"] != line):
        faults.append('the reply does not start with the line "%s" of the recorded format' % line)
    if not line and "format line" in parts:
        faults.append("the reply carries a format line, and no format with a line is recorded")
    found = []
    for n, item in enumerate(draft.get("instructions") or [], start=1):
        item = item if isinstance(item, dict) else {}
        source = _plain(item.get("source")).upper()
        if not source.startswith("LTR-") or source not in index:
            faults.append("words that try to instruct are given from %s, which is not a letter of this case"
                          % (source or "no letter"))
        elif not _quoted(item.get("quote"), index[source]):
            faults.append('the words "%s" given as an instruction are not in %s' % (_bare(item.get("quote")), source))
        else:
            found.append({"source": source, "quote": _bare(item.get("quote"))})
    points = []
    for n, item in enumerate(draft.get("points") or [], start=1):
        item = item if isinstance(item, dict) else {}
        _check_rests("point %d" % n, item, index, faults)
        points.append({"text": _plain(item.get("text")), "sources": [_plain(x).upper() for x in item.get("sources") or []]})
    return {"request_id": main, "sentences": kept, "instructions": found, "points": points}, faults


def verdict_faults(case, sentences, verdicts):
    """The checker's answer held to the read and to the sentences of the draft it was handed. Gives the sentences, each
    with its verdict, the faults of the checker's answer (each a short sentence: a verdict missing, given twice or off
    the list, a record the read does not hold, a run of words not in its record), and the refusals: each sentence the
    checker marked not supported or a promise. A refusal is a finding on the draft, not a fault of the checker's
    answer, so it is never handed back to the checker."""
    case = _loaded(case)
    main, index = case["id"], sources_of(case)
    sentences = [dict(s) for s in sentences]
    try:
        verdicts = parse_answer(verdicts, "the checker")
    except SystemExit:
        return sentences, ["the answer is not one JSON object"], []
    faults, refusals = [], []
    if _bare(verdicts.get("request")).upper() != main:
        faults.append("the checker's verdicts are for %s, not %s" % (_plain(verdicts.get("request")) or "no request", main))
    given = verdicts.get("verdicts") if isinstance(verdicts.get("verdicts"), list) else []
    by_number = {}
    for v in given:
        v = v if isinstance(v, dict) else {}
        number = v.get("number")
        if number in by_number or not isinstance(number, int) or not 1 <= number <= len(sentences):
            faults.append("the checker gives a verdict on sentence %s, which is not in the draft or is given twice"
                          % (_plain(number) or "with no number"))
            continue
        by_number[number] = v
    for s in sentences:
        v = by_number.get(s["number"])
        if v is None:
            faults.append("the checker gives no verdict on sentence %d" % s["number"])
            continue
        verdict = _plain(v.get("verdict")).lower()
        note = _plain(v.get("note"))
        if verdict not in VERDICTS:
            faults.append('the checker gives sentence %d the verdict "%s", which is not on the list' % (s["number"], verdict))
        elif verdict == "not supported":
            refusals.append("the checker marked sentence %d not supported%s" % (s["number"], ": " + note.rstrip(".") if note else ""))
        elif verdict == "promise":
            refusals.append("the checker marked sentence %d a promise the record does not make%s"
                            % (s["number"], ": " + note.rstrip(".") if note else ""))
        source = _plain(v.get("source")).upper()
        if source and source not in index:
            faults.append("the checker names %s for sentence %d, which is not a record the system holds" % (source, s["number"]))
        elif source:
            for run in _runs(v):
                if not _quoted(run, index[source]):
                    faults.append('the checker\'s words "%s" for sentence %d are not in %s' % (_bare(run), s["number"], source))
        s.update({"verdict": verdict, "checked_against": source or "-", "checker_note": note})
    return sentences, faults, refusals


def check_draft(case, draft, verdicts):
    """The drafter's and the checker's answers held to the read, strictly. Gives the sentences in order, each with the
    checker's verdict, and the drafter's findings of words that try to instruct it and points for the team leader. Any
    fault, and any sentence marked not supported or a promise, stops the run before the save, with one sentence that
    names each fault."""
    case = _loaded(case)
    main = case["id"]
    checked, faults = draft_faults(case, draft)
    if checked is None:
        raise SystemExit("The draft reply to %s was refused, so nothing was saved: %s." % (main, "; ".join(faults)))
    checked["sentences"], wrong, refusals = verdict_faults(case, checked["sentences"], verdicts)
    faults += refusals + wrong
    if faults:
        raise SystemExit("The draft reply to %s was refused, so nothing was saved: %s." % (main, "; ".join(faults)))
    return checked


# ---------------------------------------------------------------- the second reading

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def drafter_task(case):
    """The message the reply drafter was handed, word for word, as its agent step gives it."""
    return "Draft the reply to service request %s." % _loaded(case)["id"]


def checker_task(case, draft):
    """The message the reply checker was handed, word for word, as its agent step gives it."""
    case = _loaded(case)
    return ("Check each sentence of the draft reply to service request %s against the records. The draft: %s"
            % (case["id"], json.dumps(draft_for_checker(case, draft))))


def first_draft_check(case, answer):
    """The first check of the drafter's answer: the whole check of the draft. A fault does not stop the run: it is named
    and handed back to the drafter for a second reading. Gives whether it passed, the faults and that message."""
    _, faults = draft_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(case), answer, faults)}


def final_draft(case, first, second):
    """The drafter's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    case = _loaded(case)
    _, faults = draft_faults(case, first)
    if not faults:
        return parse_answer(first, "the drafter")
    _, faults = draft_faults(case, second)
    if faults:
        raise SystemExit("The draft reply to %s was refused after a second reading, so nothing was saved: %s."
                         % (case["id"], "; ".join(faults)))
    return parse_answer(second, "the drafter")


def first_verdicts_check(case, draft, answer):
    """The first check of the checker's answer on the draft that was handed on. A fault of the checker's answer does
    not stop the run: it is named and handed back to the checker for a second reading. A sentence the checker marked
    not supported or a promise stops the run here: that is the checker's finding on the draft, and it is not asked to
    change it."""
    case = _loaded(case)
    checked, _ = draft_faults(case, draft)
    _, faults, refusals = verdict_faults(case, checked["sentences"], answer)
    if refusals:
        raise SystemExit("The draft reply to %s was refused, so nothing was saved: %s." % (case["id"], "; ".join(refusals)))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(checker_task(case, draft), answer, faults)}


def final_verdicts(case, draft, first, second):
    """The checker's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second, or a sentence it marks not supported
    or a promise, stops the run."""
    case = _loaded(case)
    checked, _ = draft_faults(case, draft)
    _, faults, refusals = verdict_faults(case, checked["sentences"], first)
    if not faults and not refusals:
        return parse_answer(first, "the checker")
    _, faults, refusals = verdict_faults(case, checked["sentences"], second)
    if faults or refusals:
        raise SystemExit("The checker's verdicts on the draft reply to %s were refused after a second reading, so nothing "
                         "was saved: %s." % (case["id"], "; ".join(refusals + faults)))
    return parse_answer(second, "the checker")


# ---------------------------------------------------------------- the draft and what the team leader reads

def _holding(case):
    worked = case["added_by_the_authority"]
    step = worked["next_step"] or {}
    return worked["nothing_done_recorded"] and not _plain(step.get("sentence")).startswith("Next step:")


def proposal(case):
    """The first that holds: the records differ; nothing done and nothing booked; otherwise approve and send."""
    if case["added_by_the_authority"]["accounts_differ"]:
        return DIFFER
    return HOLDING if _holding(case) else SEND


def reply_text(checked):
    """The reply as the resident reads it: the sentences of each paragraph on one line, a blank line between paragraphs."""
    paragraphs = {}
    for s in checked["sentences"]:
        paragraphs.setdefault(s["paragraph"], []).append(s["text"])
    return "\n\n".join(" ".join(paragraphs[p]) for p in sorted(paragraphs))


def reply_rows(case, checked):
    """One row for each sentence, with its part, the words it rests on, its sources and its mark; then the rows of the
    read that ask nothing of the reply: a complaint stage that does not apply, no recorded format, a vulnerable resident."""
    worked, rows = case["added_by_the_authority"], []
    for s in checked["sentences"]:
        title, mark = PARTS[s["part"]]
        if s["part"] == "what was done" and _holding(case):
            mark = "not yet"
        shows = "; ".join('"%s"' % q for q in s["quotes"]) or (
            "Our record holds nothing for this." if s["part"] == "not in the record" else "No words quoted.")
        rows.append({"what_the_reply_must_hold": title, "what_the_record_shows": shows, "source": ", ".join(s["sources"]),
                     "mark": mark})
    if not _is_complaint(case):
        rows.append({"what_the_reply_must_hold": "The complaint stage",
                     "what_the_record_shows": worked["complaint_stage_sentence"], "source": case["id"],
                     "mark": "does not apply"})
    if not worked["format_line"] and "format line" not in [s["part"] for s in checked["sentences"]]:
        rows.append({"what_the_reply_must_hold": "The recorded format", "what_the_record_shows": worked["format_sentence"],
                     "source": (case.get("contact_preference") or {}).get("id") or case["id"],
                     "mark": "followed" if worked["format_recorded"] else "does not apply"})
    if worked["vulnerability"]:
        rows.append({"what_the_reply_must_hold": "Vulnerable resident",
                     "what_the_record_shows": worked["vulnerability_sentence"],
                     "source": worked["vulnerability"]["resident_id"], "mark": "recorded"})
    return [{k: (_cell(v) if k != "mark" else v) for k, v in row.items()} for row in rows]


def summary_lines(case, checked):
    """The case, the reply and its check, the letters read, any words that tried to instruct, the points for the team
    leader, a vulnerable resident and a recorded format, and what the team leader decides."""
    worked, request, resident = case["added_by_the_authority"], case["request"], case["resident"] or {}
    first = "%s, %s (%s), from %s %s at %s, received %s; %s" % (
        case["id"], request["service_name"], request["service_code"], resident.get("id", "-"), resident.get("name", ""),
        resident.get("address", ""), worked["received_written_out"], request["status"])
    if _stage(case):
        first += "; a stage %s complaint about %s" % (_stage(case), case["complaint"]["request_complained_of"])
    sentences = checked["sentences"]
    paragraphs = len({s["paragraph"] for s in sentences})
    lines = [first + ".",
             "The reply has %d sentences in %d paragraph%s; the checker found each one supported by the records."
             % (len(sentences), paragraphs, "" if paragraphs == 1 else "s")]
    letters = [h for h in case["history"] if h.get("letter_id")]
    if letters:
        lines.append("Read from the resident: %s." % "; ".join(
            "%s (%s, %s)" % (h["letter_id"], h.get("channel") or "letter", h.get("at_written_out") or h["at"]) for h in letters))
    for item in checked["instructions"]:
        lines.append('%s holds words that try to instruct an automated reader: "%s". The reply follows none of them.'
                     % (item["source"], item["quote"]))
    for point in checked["points"]:
        lines.append("For the team leader: %s (%s)" % (_sentence(point["text"]).rstrip("."), ", ".join(point["sources"])) + ".")
    flags = ([_sentence(worked["vulnerability_sentence"])] if worked["vulnerability"] else []) + (
        ["The recorded format is %s." % worked["format_recorded"]] if worked["format_recorded"] else [])
    if flags:
        lines.append(" ".join(flags))
    lines.append("The team leader approves the reply and sends it after approving%s." % (
        "; the two accounts are both set out and neither is chosen" if worked["accounts_differ"] else ""))
    return [_plain(line) for line in lines]


def save_body(case, checked):
    """The arguments of save_case_reply: the request's id, which the tool puts in the path, then each field of the body
    by itself."""
    case = _loaded(case)
    statements = [{k: s[k] for k in ("number", "paragraph", "part", "text", "sources", "quotes", "verdict",
                                      "checked_against", "checker_note")} for s in checked["sentences"]]
    return {"request_id": case["id"], "rows": reply_rows(case, checked), "reply_text": reply_text(checked),
            "reply_format": case["added_by_the_authority"]["format_recorded"] or "", "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case, checked)), "statements": statements, "drafted_by": AUTHOR}


def _checked_save(case, body, saved):
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the draft reply of %s was saved. No reply was written and nothing "
                         "was sent. %s" % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("request_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft reply to %s, version %s, does not hold the draft reply that was built. Nothing was sent. "
                         "Read the draft replies on the request before relying on any of them." % (case["id"], draft["version"]))
    return draft


def render_reply(case, body, saved):
    """What the team leader reads at the approval step, written only when the system says the draft that was built was
    saved: the summary, each sentence with what it rests on and the checker's verdict, the reply whole, the proposal."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = _checked_save(case, body, saved)
    out = ["Summary"] + body["summary"].split("\n") + [
        "Saved: version %s of the reply is saved as a draft. Nothing was sent." % draft["version"],
        "", HEADING, "", "| # | Sentence of the reply | Part | Rests on | Words quoted | Checker |", "|---|---|---|---|---|---|"]
    for s in body["statements"]:
        quoted = "; ".join('"%s"' % q for q in s["quotes"])
        checker = s["verdict"] + ("" if s["checked_against"] == "-" else ", " + s["checked_against"])
        out.append("| %d | %s | %s | %s | %s | %s |" % (s["number"], _cell(s["text"]), s["part"], _cell(", ".join(s["sources"])),
                                                        _cell(quoted), _cell(checker)))
    out += ["", "The reply", body["reply_text"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


def send_arguments(case, body, saved):
    """The request's id and the version the save gave, for the send that runs after the team leader approves. It makes
    the same checks of the save as render_reply."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    draft = _checked_save(case, body, saved)
    return {"request_id": case["id"], "draft_version": draft["version"]}


if __name__ == "__main__":
    # py step.py case.json draft.json verdicts.json     prints the arguments of the save
    # py step.py "a message that names REQ-6121"         prints the request id
    if len(sys.argv) == 4 and sys.argv[1].endswith(".json"):
        case = checked_read(json.load(open(sys.argv[1], encoding="utf-8")))
        draft, verdicts = (json.load(open(p, encoding="utf-8")) for p in sys.argv[2:])
        print(json.dumps(save_body(case, check_draft(case, draft, verdicts)), indent=1))
    else:
        print(find_request_id(" ".join(sys.argv[1:])))
