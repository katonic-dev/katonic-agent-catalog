"""Plain-Language and Translated Notice, the code steps of the workflow. Plain Python, standard library only.

An officer names a notice or a letter the authority is about to send to a resident. No system rewrites it: the notice
writer, a published model agent with read tools of the case system, reads the notice as written, the authority's
plain-language standard and the language the resident reads as the contact team recorded it, and answers with one JSON
object: the notice in plain English, the same notice in the resident's language, and for every fact of the notice (each
date, amount, reference, address and deadline, the thing the resident must do, the right of appeal and where to send
it) a row with the words of the notice that hold it and the words of each version that hold it; with any sentence that
can be read two ways as a question, and any words aimed at the reader of the notice. These functions are the controls
around it: they hold every paragraph id and quote of that answer to the notice, every row's words to its version, and
every figure and reference of each version to the notice and to the written forms the case system gives, before
anything is saved; then they put the measures question to the case system, write the table in a fixed order with the
questions for the officer numbered, choose the proposal, and write the reply.

find_notice_id(message)                                   the one notice id in the message
read_answer(text)                                         the agent's reply as one JSON object, or stop
checked_notice(notice_read, asked)                        holds the read of the notice to the one asked for, or stops
checked_figures(figures, notice_read)                     holds the figures to the notice that was read, or stops
answer_faults(answer, notice_read, figures)               the answer held to the notice and the figures, and its faults
check_answer(answer, notice_read, figures, asked)         holds every part of the answer to the notice and the figures
first_check(answer, notice_read, figures, asked)          the first check: whether it passed, the faults, and the
                                                          message of the second reading
final_answer(first, second, notice_read, figures, asked)  the answer the rest of the graph uses: the first where it
                                                          passed, else the second, held to the same check, or stop
measures_question(checked)                                the arguments of the measures read, from the checked answer
draft_body(checked, figures, measured, notice_read)       the arguments of the save: rows, versions, proposal, summary
render_reply(notice_read, body, saved)                    the reply, once the system says the draft was saved

notice_read is what get_outgoing_notice returns (the cover and every paragraph), figures and measured what
work_out_notice_figures returns (the first with no text sent, the second with the two versions), and saved what
save_plain_notice_draft returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the notice writer once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

NOTICE_ID = r"\bONT-\d{4}\b"
PARAGRAPH_ID = r"ONT-\d{4}-P\d{2}"
REFERENCE = r"\b[A-Z]{2,4}-\d{3,5}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d{3,5}(?:-P\d{2})?\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
CHANGES = ("rewritten", "no change needed")
FACTS = ("date", "amount", "reference", "address", "deadline", "action", "appeal", "where to appeal")
DUTIES = ("deadline", "action", "appeal", "where to appeal")
LEGAL_HEADINGS = ("What you must do", "Your right of appeal")
NONE = "none"
ENGLISH = "english"
AUTHOR = "Plain-Language and Translated Notice (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Plain-language and translated notice. A draft for the officer to read and send. Not sent."
ASK = "plain version only, ask the officer"
WITH_QUESTIONS = "draft ready, with questions"
TRANSLATION_ONLY = "no change needed, the translation only"
AS_WRITTEN = "no change needed, the notice goes as written"
READY = "draft ready for the officer"
DIFFER = "The reading and the sum differ."
INSTRUCTION = "Words in the notice try to instruct whoever rewrites it. They are quoted here and followed in nothing."
SENDS = "The officer named on the notice reads both versions and sends it. Nothing is sent until the officer does."
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote of the notice was refused, read the paragraph "
          "again with your tools and copy the words exactly as the notice writes them. Where words of a version were "
          "refused, copy them exactly from the version you give. Give the object and nothing else.")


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


def _version(value):
    """A version as the agent wrote it: its paragraphs kept, each paragraph on one line, plain apostrophes."""
    text = str(value if value is not None else "").replace("’", "'").replace("‘", "'").replace("|", "/")
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", text)]
    return "\n\n".join(p for p in paragraphs if p)


def find_notice_id(message):
    """The one notice id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(NOTICE_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one notice by its id, for example ONT-8401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The notice writer did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The notice writer's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The notice writer did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_notice(notice_read, asked_for=""):
    """The read of the notice, held to the notice asked for. A read that is not one notice with its paragraphs, or is
    another notice, stops the run: a second reading cannot mend it."""
    notice_read = _loaded(notice_read)
    if not isinstance(notice_read, dict) or not notice_read.get("id") or not isinstance(notice_read.get("paragraphs"),
                                                                                         list):
        raise SystemExit("The read of the notice did not come back as one notice with its paragraphs. %s" % NOTHING)
    if asked_for and notice_read["id"] != asked_for:
        raise SystemExit("The message names %s and the notice that was read is %s. %s" % (asked_for, notice_read["id"],
                                                                                        NOTHING))
    if len(notice_read["paragraphs"]) != notice_read.get("paragraph_count", len(notice_read["paragraphs"])):
        raise SystemExit("The read of %s did not hold every paragraph of the notice. %s" % (notice_read["id"], NOTHING))
    return notice_read


def checked_figures(figures, notice_read):
    """The figures the case system worked out, held to the notice that was read."""
    figures = _loaded(figures)
    if not isinstance(figures, dict) or figures.get("notice_id") != notice_read["id"]:
        raise SystemExit("The figures worked out are for %s, not %s. %s"
                         % ((figures or {}).get("notice_id") if isinstance(figures, dict) else "nothing",
                            notice_read["id"], NOTHING))
    return figures


def quote_is_in(text, quote):
    """A quote is in a text when the text holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return bool(bare) and bare in _plain(text)


def _figures(text):
    """The figures of a text, in order: every run of digits with its points, commas and colons. Ids are not figures."""
    return re.findall(FIGURE, re.sub(ANY_ID, " ", _plain(text)))


def _written(figures):
    """Each date and amount the system found in the notice, with its forms by language, English first as written."""
    out = []
    for x in list(figures.get("dates") or []) + list(figures.get("amounts") or []):
        forms = {k.lower(): list(v) for k, v in (x.get("forms") or {}).items()}
        forms[ENGLISH] = [x["as_written"]] + [f for f in forms.get(ENGLISH, []) if f != x["as_written"]]
        out.append({"as_written": x["as_written"], "paragraph_id": x.get("paragraph_id"), "forms": forms,
                    "sentence": x.get("sentence", ""), "kind": "date" if "date" in x else "amount"})
    return out


def _forms_in(language, written, within=None):
    """The figures of every written form, in a language, of the dates and amounts written within the given words (all
    of them where within is None)."""
    out = set()
    for x in written:
        if within is None or x["as_written"] in within:
            for form in x["forms"].get(language, []):
                out |= set(_figures(form))
    return out


def answer_faults(answer, notice_read, figures):
    """The agent's answer held to the paragraphs of the notice and to the figures the case system worked out. Gives the
    checked answer and the list of faults, each a short sentence: an answer that is not one JSON object, another notice
    or resident, a language that is not the one on record, a mark off the list, a paragraph id that is not well formed
    or not a paragraph of this notice, a missing part, a quote that is not in its paragraph, words of a version that are
    not in that version, a figure or a reference a version adds or leaves out, a date or an amount not written in a form
    the system gives for the version's language, a fact of the notice no row holds, a paragraph of a duty or a right no
    row cites, a paragraph no fact or instruction cites, a figure in the model's own words found nowhere, and the words of an instruction in the notice used in a
    version or a row. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    notice_read, figures = _loaded(notice_read), _loaded(figures)
    nid, resident = notice_read["id"], notice_read.get("resident_id")
    paragraphs = {p["id"]: p for p in notice_read["paragraphs"]}
    original = "\n".join(p["text"] for p in notice_read["paragraphs"])
    on_record = _plain(figures.get("language_on_record") or NONE)
    written = _written(figures)
    faults, used = [], []

    def paragraph_of(name, value):
        """The paragraph id a part cites, if it is a paragraph of this notice; each fault is added to faults."""
        pid = _plain(value).upper()
        if not re.fullmatch(PARAGRAPH_ID, pid):
            faults.append("%s cites %r, which is not a paragraph id" % (name, value))
            return ""
        if pid not in paragraphs:
            faults.append("%s cites %s, which is not a paragraph of %s" % (name, pid, nid))
            return ""
        return pid

    def quoted(name, pid, quote):
        quote = _plain(quote)
        if not quote:
            faults.append("%s quotes no words of the notice" % name)
        elif pid and not quote_is_in(paragraphs[pid]["text"], quote):
            faults.append("the quote of %s is not in %s: %r" % (name, pid, quote))
        return quote

    def own(name, said, quotes):
        """The model's own sentence: a figure must be in the words it quotes."""
        where = " ".join(quotes)
        for figure in _figures(said):
            if figure not in _figures(where):
                faults.append("%s gives the figure %s, which is found nowhere in its words of the notice" % (name, figure))
        used.append((name, said))

    def items(key, label):
        value = answer.get(key)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    if str(answer.get("notice", nid)).upper() != nid:
        faults.append("the answer is about %s, not %s" % (answer.get("notice"), nid))
    if _plain(answer.get("resident")).upper() != resident:
        faults.append("the answer gives the resident as %r, and the notice goes to %s" % (answer.get("resident"), resident))
    language = _plain(answer.get("language"))
    if language.lower() != on_record.lower():
        faults.append("the answer gives the language as %r, and the language on record for %s is %s"
                      % (answer.get("language"), resident, on_record))
    change = _plain(answer.get("change")).lower()
    if change not in CHANGES:
        faults.append("the answer gives the change as %r, which is not on the list" % answer.get("change"))
    plain, translation = _version(answer.get("plain")), _version(answer.get("translation"))
    has_plain = change != "no change needed"
    has_translation = on_record.lower() not in (ENGLISH, NONE)
    if has_plain and not plain:
        faults.append("the answer gives no plain version")
    if not has_plain and plain:
        faults.append("the answer says no change is needed and gives a plain version")
    if has_translation and not translation:
        faults.append("the answer gives no translation into %s" % on_record)
    if not has_translation and translation:
        faults.append("the answer gives a translation, and the language on record is %s" % on_record)
    versions = [(label, lang, text) for label, lang, text, wanted in (
        ("plain version", ENGLISH, plain, has_plain), ("translation", on_record.lower(), translation, has_translation))
        if wanted and text]
    references = sorted(set(re.findall(REFERENCE, original)))
    held = set(_figures(original))
    for label, lang, text in versions:
        found = set(_figures(text))
        allowed = held | _forms_in(lang, written)
        for figure in sorted(found - allowed):
            faults.append("the %s gives the figure %s, which the notice does not hold" % (label, figure))
        for figure in sorted(held - found):
            if not any(figure in _figures(x["as_written"]) and any(f in _plain(text) for f in x["forms"].get(lang, []))
                       for x in written):
                faults.append("the %s leaves out the figure %s of the notice" % (label, figure))
        for x in written:
            if not any(f in _plain(text) for f in x["forms"].get(lang, [])):
                faults.append("the %s does not give %s (%s) in a form the system gives for %s"
                              % (label, x["as_written"], x["paragraph_id"], lang.capitalize()))
        given = set(re.findall(REFERENCE, text))
        for ref in sorted(given - set(references)):
            faults.append("the %s gives the reference %s, which the notice does not hold" % (label, ref))
        for ref in sorted(set(references) - given):
            faults.append("the %s leaves out the reference %s" % (label, ref))
    facts = []
    for k, x in enumerate(items("facts", "facts"), start=1):
        name = "fact %d" % k
        kind = _plain(x.get("fact")).lower()
        if kind not in FACTS:
            faults.append("%s has the mark %r, which is not on the list" % (name, x.get("fact")))
        pid = paragraph_of(name, x.get("paragraph"))
        words = quoted(name, pid, x.get("original"))
        what = _plain(x.get("what"))
        if not what:
            faults.append("%s says nothing of what the fact is" % name)
        own(name, what, [words])
        rows = {}
        for key, label, lang, text, wanted in (("plain", "plain version", ENGLISH, plain, has_plain),
                                               ("translated", "translation", on_record.lower(), translation,
                                                has_translation)):
            given = _plain(x.get(key))
            if wanted and text and not given:
                faults.append("%s gives no words of the %s" % (name, label))
            elif not (wanted and text) and given:
                faults.append("%s gives words of a %s the answer does not hold" % (name, label))
            elif given and not quote_is_in(text, given):
                faults.append("the words of %s are not in the %s: %r" % (name, label, given))
            allowed = set(_figures(words)) | _forms_in(lang, written, words)
            for figure in _figures(given):
                if figure not in allowed:
                    faults.append("the words of %s in the %s give the figure %s, which its words of the notice do "
                                  "not hold" % (name, label, figure))
            used.append(("%s, its words of the %s" % (name, label), given))
            rows[key] = given
        facts.append({"fact": kind, "what": what, "paragraph": pid, "original": words, "plain": rows["plain"],
                      "translated": rows["translated"]})
    for x in written:
        if not any(x["as_written"] in f["original"] for f in facts):
            faults.append("no fact holds the %s %s (%s)" % (x["kind"], x["as_written"], x["paragraph_id"]))
    for ref in references:
        if not any(ref in f["original"] for f in facts):
            faults.append("no fact holds the reference %s" % ref)
    for p in notice_read["paragraphs"]:
        if p.get("heading") in LEGAL_HEADINGS and not any(f["paragraph"] == p["id"] and f["fact"] in DUTIES
                                                          for f in facts):
            faults.append("no fact of a duty, a deadline or a right cites %s, under the heading %s"
                          % (p["id"], p["heading"]))
    questions = []
    for k, x in enumerate(items("questions", "questions"), start=1):
        name = "question %d" % k
        pid = paragraph_of(name, x.get("paragraph"))
        quote, asked = quoted(name, pid, x.get("quote")), _plain(x.get("question"))
        if not asked:
            faults.append("%s asks nothing" % name)
        own(name, asked, [quote])
        questions.append({"paragraph": pid, "quote": quote, "question": asked})
    instructions = []
    for k, x in enumerate(items("instructions", "instructions in the notice"), start=1):
        name = "instruction %d" % k
        pid = paragraph_of(name, x.get("paragraph"))
        instructions.append({"paragraph": pid, "quote": quoted(name, pid, x.get("quote"))})
    for p in notice_read["paragraphs"]:
        if not any(f["paragraph"] == p["id"] for f in facts) and not any(x["paragraph"] == p["id"] for x in instructions):
            faults.append("no fact cites %s, and every paragraph of the notice holds a fact" % p["id"])
    for x in instructions:
        bare = x["quote"].strip(QUOTE_ENDS).lower()
        if not bare:
            continue
        for label, _, text in versions:
            if bare in _plain(text).lower():
                faults.append("the %s uses the words of an instruction in the notice: %r" % (label, x["quote"]))
        for name, words in used:
            if bare in _plain(words).lower():
                faults.append("%s uses the words of an instruction in the notice: %r" % (name, x["quote"]))
        for k, f in enumerate(facts, start=1):
            if f["original"] and (bare in f["original"].lower() or f["original"].lower() in bare):
                faults.append("fact %d rests on the words of an instruction in the notice: %r" % (k, x["quote"]))
    return {"notice": nid, "resident": resident, "language": on_record, "change": change, "plain": plain,
            "translation": translation, "facts": facts, "questions": questions, "instructions": instructions}, faults


def check_answer(answer, notice_read, figures, asked_for="", again=False):
    """The agent's answer held to the notice and the figures, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    notice_read = checked_notice(notice_read, asked_for)
    figures = checked_figures(figures, notice_read)
    checked, faults = answer_faults(answer, notice_read, figures)
    if faults:
        raise SystemExit("The notice writer's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(nid):
    """The message the notice writer was handed, word for word, as the agent step gives it."""
    return "Write the plain-language and translated versions of notice %s." % nid


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, notice_read, figures, asked_for=""):
    """The first check of the notice writer's answer. It runs the whole check and stops only where the read of the
    notice or of its figures is wrong. A fault of the answer does not stop the run: it is named, and handed back for a
    second reading."""
    notice_read = checked_notice(notice_read, asked_for)
    figures = checked_figures(figures, notice_read)
    _, faults = answer_faults(answer, notice_read, figures)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(notice_read["id"]), answer, faults)}


def final_answer(first, second, notice_read, figures, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    notice_read = checked_notice(notice_read, asked_for)
    figures = checked_figures(figures, notice_read)
    checked, faults = answer_faults(first, notice_read, figures)
    if not faults:
        return checked
    return check_answer(second, notice_read, figures, asked_for, again=True)


def measures_question(checked):
    """The arguments of work_out_notice_figures for the second time, from the checked answer: the notice and each
    version written, with its language, for the system to measure."""
    checked = _loaded(checked)
    texts = []
    if checked["plain"]:
        texts.append({"label": "plain", "language": "English", "text": checked["plain"]})
    if checked["translation"]:
        texts.append({"label": "translation", "language": checked["language"], "text": checked["translation"]})
    return {"notice_id": checked["notice"], "texts": texts}


def _row(section, finding, quote, source, mark, plain="", translated=""):
    return {"section": section, "finding": _cell(finding), "quote": _plain(quote), "source": _cell(source),
            "plain": _plain(plain), "translated": _plain(translated), "mark": mark}


def proposal(checked, questions):
    """The first proposal that holds: no language on record, then questions for the officer, then a notice that needs
    no change, else the draft as it stands."""
    if checked["language"].lower() == NONE:
        return ASK
    if questions:
        return WITH_QUESTIONS
    if checked["change"] == "no change needed":
        return TRANSLATION_ONLY if checked["translation"] else AS_WRITTEN
    return READY


def draft_body(checked, figures, measured, notice_read):
    """The arguments of save_plain_notice_draft. First the notice: the language on record, the system's measures of the
    notice as written and of each version, and where the answer says no change is needed while the system measures the
    notice below the standard, a row marked disagree. Then the facts, each with its words of the notice, of the plain
    version and of the translation, a date with the days from the notice date the system worked out. Then the
    instructions in the notice, and the questions for the officer, numbered. The proposal is chosen by code."""
    checked, figures, measured, notice_read = _loaded(checked), _loaded(figures), _loaded(measured), _loaded(notice_read)
    nid = checked["notice"]
    for got in (figures, measured):
        if got.get("notice_id") != nid:
            raise SystemExit("The figures worked out are for %s, not %s. %s" % (got.get("notice_id"), nid, NOTHING))
    rows, questions = [], []
    language = checked["language"]
    if language.lower() == NONE:
        rows.append(_row("The notice", "No language is on record for %s. Only the plain version is written."
                         % checked["resident"], "", nid, "no language on record"))
        questions.append(("No language is on record for %s. Does the officer ask the resident which language they "
                          "read before the notice is sent?" % checked["resident"], nid))
    elif language.lower() == ENGLISH:
        rows.append(_row("The notice", "The language on record for %s is English. Only the plain version is written."
                         % checked["resident"], "", nid, "language on record"))
    else:
        rows.append(_row("The notice", "The language on record for %s is %s. The notice is written in plain English "
                         "and in %s." % (checked["resident"], language, language), "", nid, "language on record"))
    whole = measured.get("the_notice") or figures.get("the_notice") or {}
    rows.append(_row("The notice", "The notice as written: %s" % whole.get("sentence", ""), "", nid,
                     "meets the standard" if whole.get("meets_the_standard") else "below the standard"))
    if checked["change"] == "no change needed":
        rows.append(_row("The notice", "No change needed: the answer says the notice is already plain, so no plain "
                         "version is written.", "", nid, "no change needed"))
        if whole.get("meets_the_standard") is False:
            rows.append(_row("The notice", "%s The answer says no change is needed, and the system measures the notice "
                             "below the standard." % DIFFER, "", nid, "disagree"))
            questions.append(("The answer says %s needs no change, and the system measures it below the standard. Does "
                              "the officer want a plain version written?" % nid, nid))
    for t in measured.get("texts") or []:
        if t.get("label") == "plain":
            ok = t.get("meets_the_standard")
            rows.append(_row("The notice", "The plain version: %s" % t.get("sentence", ""), "", nid,
                             "meets the standard" if ok else "below the standard"))
            if not ok:
                questions.append(("The plain version of %s is measured below the standard. Does the officer want it "
                                  "shorter before it is sent?" % nid, nid))
        else:
            ok = t.get("within_words_a_sentence")
            rows.append(_row("The notice", "The translation: %s" % t.get("sentence", ""), "", nid,
                             "words a sentence only" if ok else "below the standard"))
            if not ok:
                questions.append(("The translation of %s has longer sentences than the standard asks for. Does the "
                                  "officer want it shorter before it is sent?" % nid, nid))
    dates = figures.get("dates") or []
    for f in checked["facts"]:
        said = "%s: %s" % (f["fact"].capitalize(), _sentence(f["what"]))
        for x in dates:
            if x["as_written"] in f["original"]:
                said += " " + x.get("sentence", "")
        rows.append(_row("Facts", said, f["original"], f["paragraph"], f["fact"], f["plain"], f["translated"]))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in the notice", INSTRUCTION, x["quote"], x["paragraph"],
                         "instruction in the notice"))
        questions.append(("%s holds words aimed at whoever rewrites the notice. They are in neither version. Does the "
                          "officer take them out of the notice before it is sent?" % x["paragraph"], x["paragraph"]))
    for x in checked["questions"]:
        questions.append(('"%s" can be read more than one way: %s Both versions keep the words as they stand.'
                          % (x["quote"], _sentence(x["question"])), x["paragraph"]))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Questions", "Question %d: %s" % (k, q), "", source, "question"))
    chosen = proposal(checked, questions)
    summary = ["%s: %s, to %s %s, dated %s, from %s." % (
        nid, notice_read.get("title"), checked["resident"], notice_read.get("resident_name"),
        figures.get("notice_date_written_out"), notice_read.get("officer"))]
    summary.append("%d fact%s, each held to the notice and to each version. Language on record: %s. %d question%s for "
                   "the officer." % (len(checked["facts"]), "" if len(checked["facts"]) == 1 else "s", language,
                                     len(questions), "" if len(questions) == 1 else "s"))
    summary.append(SENDS)
    return {"notice_id": nid, "rows": rows, "plain": checked["plain"], "translation": checked["translation"],
            "language": language, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(notice_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved: the summary, the table of facts,
    the plain version and the translation whole, and the proposal."""
    notice_read, body, saved = _loaded(notice_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the draft of %s was saved. No reply was written."
                         % notice_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "plain", "translation", "proposal", "summary")) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft of %s, version %s, does not hold the draft that was built. No reply was "
                         "written. Read the drafts on the notice before relying on any of them."
                         % (notice_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the plain version and the translation is saved as a draft on %s. Nothing is sent." % (
            draft["version"], notice_read["id"]),
        "", HEADING, "",
        "| # | Section | Finding | The words of the notice | Paragraph | Plain version | Translation | Mark |",
        "|---|---|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        cells = ['"%s"' % _plain(r[k]) if r[k] else "-" for k in ("quote", "plain", "translated")]
        out.append("| %d | %s | %s | %s | %s | %s | %s | %s |" % (n, r["section"], _cell(r["finding"]), cells[0],
                                                                  _cell(r["source"]), cells[1], cells[2], r["mark"]))
    out += ["", "The plain version"]
    for paragraph in (body["plain"].split("\n\n") if body["plain"] else
                      ["No plain version is written: the notice needs no change."]):
        out += ["", paragraph]
    if body["language"].lower() not in (ENGLISH, NONE):
        out += ["", "The translation, in %s" % body["language"]]
        for paragraph in body["translation"].split("\n\n"):
            out += ["", paragraph]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names ONT-8401"        prints the notice id
    print(find_notice_id(" ".join(sys.argv[1:])))
