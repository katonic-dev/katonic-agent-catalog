"""Public Consultation Summary, the code steps of the workflow. Plain Python, standard library only.

The council system holds a consultation's document, its questions, the themes the officers listed and every response
as the resident, the business, the body or the petition wrote it. It does not read the responses. One published model
agent, the response reader, does: for each response it gives the questions it answers with its stance, quoted; the
listed themes it falls under, quoted; a theme the document does not list that several responses raise, proposed with a
name and quoted in each; the campaign texts; the count each petition states; a response that is about something else;
a response in another language; and words that try to instruct their reader. It counts nothing and weighs nothing.

These functions are the controls around it. They hold every id to the consultation and every quote to the words of the
response it cites, letter for letter, account for every response once, keep the reader's own words free of figures and
of words that weigh responses ("most", "many", "overwhelming"), ask the council system for every count, set a row
marked disagree where the reading and the system's counts differ, number the questions for the engagement lead and
choose the proposal.

find_consultation_id(message)               the one consultation id in the message
read_answer(text, who)                      a model agent's reply as one JSON object, or stop
the_consultation(read, asked)               the consultation as written, held to the one asked for, or stop
reading_faults(answer, cons)                the reader's answer held to the responses, and its faults
first_reading_check(answer, cons)           the first check of the reading, and the message of its second reading
final_reading(first, second, cons)          the reading the rest uses: the first where it passed, else the second
figures_question(checked)                   the arguments of the figures operation, from the checked reading
draft_body(checked, figures, cons)          the arguments of the save: rows, proposal, summary
render_reply(body, saved)                   the reply, once the system says the draft was saved

read is what get_consultation_as_written returns with with_text true, figures what work_out_consultation_figures returns
and saved what save_consultation_report_draft returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: the reader's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the reader once, with its first answer. The same check then decides on the
answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys

CONSULTATION_ID = r"\bCST-\d{4}\b"
RESPONSE_ID = r"CSR-\d{4}"
FIGURE = r"\d+(?:[.,:]\d+)*"
WEIGHS = (r"\b(?:most|majority|minority|overwhelming(?:ly)?|many|few|several|strong(?:ly)?|widespread|broad|nearly all|"
          r"almost all|everyone|everybody|nobody|no one|consensus|unanimous(?:ly)?|the bulk|a lot|lots|large number|"
          r"small number|handful)\b")
STANCES = ("supports", "objects", "supports with conditions", "no stance")
NOTE_MARKS = ("another language", "about something else")
AUTHOR = "Public Consultation Summary (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft consultation summary. For the engagement lead. Not published."
DIFFER = "for the engagement lead, the reading and the system's counts differ: settle them before the report is written"
OPEN = "for the engagement lead, the consultation is still open: the counts are not final"
NEW_THEME = ("for the engagement lead, responses raise a theme the consultation did not list: decide whether the report "
             "gives it")
NO_THEME = "for the engagement lead, responses fit no theme on the list"
LATE = "for the engagement lead, late responses are left out of the counts"
READY = "for the engagement lead, the summary is ready to report"
SUM_DIFFERS = "The reading and the sum differ."
INSTRUCTION = "Words in the response try to instruct its reader. They are quoted here and followed in nothing."
DECIDES = "The engagement lead writes the report and decides how the result is reported. No decision is recommended."
ALL_CLEAR = "Nothing to settle before the report is written."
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


def _bare(quote):
    return _plain(quote).strip(QUOTE_ENDS)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_consultation_id(message):
    """The one consultation id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CONSULTATION_ID, str(message or "").upper())))
    if len(found) != 1:
        raise SystemExit("The message must name one consultation, for example CST-4401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text, who="the response reader"):
    """A model agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("%s did not answer with one JSON object. %s" % (who.capitalize(), NOTHING))
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The answer of %s is not valid JSON. %s" % (who, NOTHING))
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("%s did not answer with one JSON object. %s" % (who.capitalize(), NOTHING))
    return answer


# ---------------------------------------------------------------- the consultation as read

def the_consultation(read, asked_for=""):
    """The consultation as written, held to the one asked for: its document with the questions and the listed themes,
    and every response with its words. A read that does not fit stops the run: a second reading cannot mend it."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("id"):
        raise SystemExit("The read of the consultation did not come back as one consultation. %s" % NOTHING)
    cid = str(read["id"]).upper()
    if asked_for and cid != str(asked_for).strip().upper():
        raise SystemExit("The message names %s and the consultation that was read is %s. %s" % (asked_for, cid, NOTHING))
    doc = read.get("document") or {}
    lacks = [x for x, ok in (("its document", doc.get("id") and doc.get("text")), ("its questions", doc.get("questions")),
                             ("its themes", doc.get("themes")), ("its responses", isinstance(read.get("responses"), list)))
             if not ok]
    if lacks:
        raise SystemExit("The read of %s lacks %s. %s" % (cid, " and ".join(lacks), NOTHING))
    responses, order = {}, []
    for r in read["responses"]:
        if "text" not in r:
            raise SystemExit("The read of %s does not hold the words of %s: read it with its texts. %s"
                             % (cid, r.get("id"), NOTHING))
        responses[r["id"]] = {"from": _plain(r.get("from")), "received": _plain(r.get("received_written_out")),
                              "text": _plain(r["text"]), "petition": bool(r.get("is_petition"))}
        order.append(r["id"])
    return {"id": cid, "title": _plain(read.get("title")), "run_by": _plain(read.get("run_by")),
            "closes": _plain(read.get("closes_written_out")), "document": doc["id"], "document_text": _plain(doc["text"]),
            "questions": {q["id"]: _plain(q["text"]) for q in doc["questions"]},
            "question_order": [q["id"] for q in doc["questions"]],
            "themes": {t["id"]: _plain(t["theme"]) for t in doc["themes"]},
            "theme_order": [t["id"] for t in doc["themes"]], "responses": responses, "order": order}


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in_words(cons, rid, quote):
    bare = _bare(quote)
    held = cons["responses"].get(rid, {}).get("text", "")
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in what it rests on. Ids are not figures."""
    said = re.sub(r"\b[A-Z]{1,4}-?\d{1,4}\b", " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d]|[.,:]\d)" % re.escape(f), where)]


# ---------------------------------------------------------------- the response reader

def reading_faults(answer, cons):
    """The reader's answer held to the words of the consultation. Gives the checked reading and the list of faults, each
    a short sentence: an answer that is not one JSON object, another consultation, a part missing, an id that is not
    well formed or not a response of the consultation, a response given twice or left out, a question or a theme that
    is not of the document or of the answer, a stance or a mark off the list, a quote that is not in the words it
    cites or holds three dots, a proposed theme raised by fewer than two responses, a campaign whose responses are read
    differently, a petition with no stated count or a count not in its words, a figure or a word that weighs responses
    in the reader's own words. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer, "the response reader")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    cid, held = cons["id"], cons["responses"]
    faults = []

    def items(key, label):
        value = answer.get(key)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            return []
        return [x if isinstance(x, dict) else {} for x in value]

    def response_of(name, value):
        rid = _plain(value).upper()
        if not re.fullmatch(RESPONSE_ID, rid):
            faults.append("%s cites %r, which is not a response id" % (name, value))
            return ""
        if rid not in held:
            faults.append("%s cites %s, which is not a response to %s" % (name, rid, cid))
            return ""
        return rid

    def quoted(name, rid, quote):
        raw = str(quote or "")
        bare = _bare(raw)
        if not bare:
            faults.append("%s quotes no words" % name)
        elif "..." in raw or "…" in raw:
            faults.append("the quote of %s holds three dots: a quote is one unbroken run of words" % name)
        elif rid and not _in_words(cons, rid, bare):
            faults.append("the quote of %s is not in the words of %s: %r" % (name, rid, bare))
        return bare

    def own_words(name, text, rests_on):
        text = _plain(text)
        weighs = re.search(WEIGHS, text, re.I)
        if weighs:
            faults.append("%s weighs the responses with %r: the counts are the system's" % (name, weighs.group(0)))
        for figure in _figures_found_nowhere(text, rests_on):
            faults.append("%s gives the figure %s, which is not in the words it quotes" % (name, figure))
        return text

    if _plain(answer.get("consultation", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("consultation"), cid))
    proposed = []
    for k, p in enumerate(items("proposed", "proposed themes"), start=1):
        name = _plain(p.get("name"))
        if p.get("number") != k:
            faults.append("proposed theme %d is numbered %s" % (k, _plain(p.get("number")) or "nothing"))
        if not name:
            faults.append("proposed theme %d has no name" % k)
        name = own_words("the name of proposed theme %d" % k, name, "")
        if name.lower() in [t.lower() for t in cons["themes"].values()]:
            faults.append("proposed theme %d is a theme the consultation lists: %r" % (k, name))
        proposed.append({"number": k, "id": "P%d" % k, "name": name, "responses": []})
    read_ = {}
    for k, x in enumerate(items("responses", "responses"), start=1):
        rid = response_of("response %d of the answer" % k, x.get("response"))
        label = rid or "response %d of the answer" % k
        if rid in read_:
            faults.append("%s is given twice" % rid)
        answers, asked = [], set()
        for a in x.get("answers") or []:
            a = a if isinstance(a, dict) else {}
            q = _plain(a.get("question")).upper()
            stance = _plain(a.get("stance")).lower()
            name = "the answer of %s to %s" % (label, q or "no question")
            if q not in cons["questions"]:
                faults.append("%s names %r, which is not a question of %s" % (name, a.get("question"), cid))
                continue
            if q in asked:
                faults.append("%s is given twice" % name)
            asked.add(q)
            if stance not in STANCES:
                faults.append("%s has the stance %r, which is not on the list" % (name, a.get("stance")))
            answers.append({"question": q, "stance": stance, "quote": quoted(name, rid, a.get("quote"))})
        themes = []
        for t in x.get("themes") or []:
            t = t if isinstance(t, dict) else {}
            th = _plain(t.get("theme")).upper()
            name = "theme %s of %s" % (th or "nothing", label)
            if th not in cons["themes"] and th not in [p["id"] for p in proposed]:
                faults.append("%s is not a theme the consultation lists or the answer proposes" % name)
                continue
            if th in [y["theme"] for y in themes]:
                faults.append("%s is given twice" % name)
                continue
            themes.append({"theme": th, "quote": quoted(name, rid, t.get("quote"))})
        notes = []
        for n, note in enumerate(x.get("notes") or [], start=1):
            note = note if isinstance(note, dict) else {}
            mark = _plain(note.get("mark")).lower()
            name = "note %d of %s" % (n, label)
            if mark not in NOTE_MARKS:
                faults.append("%s has the mark %r, which is not on the list" % (name, note.get("mark")))
                continue
            words = quoted(name, rid, note.get("quote"))
            says = own_words(name, note.get("says"), words)
            if not says:
                faults.append("%s says nothing in the reader's own words" % name)
            if mark == NOTE_MARKS[1] and (themes or answers):
                faults.append("%s marks it about something else, and the answer puts it under a theme or a question"
                              % label)
            notes.append({"mark": mark, "quote": words, "says": says})
        if rid and rid not in read_:
            read_[rid] = {"answers": answers, "themes": themes, "notes": notes}
    left = [i for i in cons["order"] if i not in read_]
    if left:
        faults.append("the answer does not account for %s: every response is read once" % ", ".join(left))
    for p in proposed:
        p["responses"] = [i for i in cons["order"] if i in read_ and p["id"] in [t["theme"] for t in read_[i]["themes"]]]
        if len(p["responses"]) < 2:
            faults.append("proposed theme %d is raised by %s: a theme is proposed only where two responses or more "
                          "raise it" % (p["number"], ", ".join(p["responses"]) or "no response"))
    campaigns, in_campaign = [], {}
    for k, g in enumerate(items("campaigns", "campaigns"), start=1):
        name = "campaign %d" % k
        ids = [response_of(name, i) for i in (g.get("responses") or [])]
        ids = [i for i in ids if i]
        if len(ids) < 2:
            faults.append("%s holds fewer than two responses" % name)
        for i in ids:
            if i in in_campaign:
                faults.append("%s is in campaign %d and campaign %d" % (i, in_campaign[i], k))
            in_campaign.setdefault(i, k)
        quote = quoted(name, ids[0] if ids else "", g.get("quote"))
        if ids and all(i in read_ for i in ids):
            first = read_[ids[0]]
            key = lambda r: (sorted(t["theme"] for t in r["themes"]),  # noqa: E731
                             sorted((a["question"], a["stance"]) for a in r["answers"]))
            for i in ids[1:]:
                if key(read_[i]) != key(first):
                    faults.append("%s of %s is read with other themes or stances than %s, the campaign's first"
                                  % (i, name, ids[0]))
        campaigns.append({"number": k, "responses": ids, "quote": quote})
    petitions, stated = [], set()
    for k, p in enumerate(items("petitions", "petitions"), start=1):
        name = "petition %d" % k
        rid = response_of(name, p.get("response"))
        if rid and not held[rid]["petition"]:
            faults.append("%s cites %s, which is not a petition" % (name, rid))
            rid = ""
        count = p.get("stated")
        if isinstance(count, str) and count.strip().isdigit():
            count = int(count.strip())
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            faults.append("%s gives no stated count as a number" % name)
            count = None
        quote = quoted(name, rid, p.get("quote"))
        if count is not None and quote and not re.search(r"(?<!\d)%d(?!\d)" % count, quote.replace(",", "")):
            faults.append("the count %s of %s is not in the words it quotes" % (count, name))
        if rid:
            stated.add(rid)
        petitions.append({"response": rid, "stated": count, "quote": quote})
    missing = [i for i in cons["order"] if held[i]["petition"] and i not in stated]
    if missing:
        faults.append("the answer gives no stated count for the petition %s" % ", ".join(missing))
    instructions = []
    for k, x in enumerate(items("instructions", "words that try to instruct"), start=1):
        name = "instruction %d" % k
        rid = response_of(name, x.get("response"))
        instructions.append({"response": rid, "quote": quoted(name, rid, x.get("quote"))})
    return {"consultation": cid, "responses": read_, "proposed": proposed, "campaigns": campaigns,
            "petitions": petitions, "instructions": instructions}, faults


def reader_task(cons):
    """The message the response reader was handed, word for word, as its agent step gives it."""
    return "Read every response to consultation %s for its summary." % _loaded(cons)["id"]


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_reading_check(answer, cons):
    """The first check of the reader's answer. A fault of the answer does not stop the run: it is named and handed back
    for a second reading."""
    cons = _loaded(cons)
    _, faults = reading_faults(answer, cons)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(cons), answer, faults)}


def final_reading(first, second, cons):
    """The checked reading the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    cons = _loaded(cons)
    checked, faults = reading_faults(first, cons)
    if not faults:
        return checked
    checked, faults = reading_faults(second, cons)
    if faults:
        raise SystemExit("The response reader's answer is refused after a second reading: %s. %s"
                         % ("; ".join(faults), NOTHING))
    return checked


def figures_question(checked):
    """The arguments of work_out_consultation_figures, from the checked reading: each response with its themes and its
    answers' stances, each campaign's responses, each petition's stated count. No words: the system reads none."""
    checked = _loaded(checked)
    return {"consultation": checked["consultation"],
            "responses": [{"response_id": rid, "themes": [t["theme"] for t in r["themes"]],
                           "answers": [{"question": a["question"], "stance": a["stance"]} for a in r["answers"]]}
                          for rid, r in checked["responses"].items()],
            "campaigns": [{"responses": g["responses"]} for g in checked["campaigns"]],
            "petitions": [{"response_id": p["response"], "stated_signatures": p["stated"]} for p in checked["petitions"]]}


# ---------------------------------------------------------------- the draft and the reply

def _checked_figures(checked, figures):
    figures = _loaded(figures)
    if not isinstance(figures, dict) or figures.get("consultation_id") != checked["consultation"]:
        raise SystemExit("The figures worked out are not for %s. %s" % (checked["consultation"], NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The summary of %s is not saved: the consultation does not hold %s. %s"
                         % (checked["consultation"], ", ".join(figures["ids_not_held"]), NOTHING))
    return figures


def sentence_holding(text, quote):
    """The whole sentence of a text that holds the quote; the quote itself where it runs over two sentences."""
    for s in re.split(r"(?<=[.!?])\s+", _plain(text)):
        if _bare(quote) and _bare(quote) in s:
            return s
    return _bare(quote)


def _row(part, said, quote, source, standing):
    return {"part": _cell(part), "what_the_responses_show": _cell(said), "quote": _bare(quote), "source": _cell(source),
            "standing": standing}


def proposal(rows, figures):
    """The first that holds: the reading and the sum differ; the consultation is still open; a proposed theme; responses
    on no theme; late responses; otherwise ready to report."""
    standings = {r["standing"] for r in rows}
    if "disagree" in standings:
        return DIFFER
    if figures["is_open"]:
        return OPEN
    if "proposed theme" in standings:
        return NEW_THEME
    if figures["no_theme"]["count"]:
        return NO_THEME
    if figures["late"]:
        return LATE
    return READY


def draft_body(checked, figures, cons):
    """The arguments of save_consultation_report_draft. First the consultation and its questions with the system's
    counts by stance; then each listed theme with the system's count and the whole sentence of its first response;
    each proposed theme with each response that raises it, quoted; the responses on no theme; each campaign and each
    petition with the system's counts, a petition whose stated count is not the count of its signatures marked disagree;
    the conditions a response sets, a response in another language, a response about something else; the late
    responses; the words that try to instruct their reader; and the questions for the engagement lead, numbered by
    code."""
    checked, cons = _loaded(checked), _loaded(cons)
    figures = _checked_figures(checked, figures)
    read_, held, doc = checked["responses"], cons["responses"], cons["document"]
    late = {x["response_id"] for x in figures["late"]}
    rows, questions = [], []

    def quote_of(rid, theme):
        return next((t["quote"] for t in read_[rid]["themes"] if t["theme"] == theme), "")
    rows.append(_row("The consultation", "%s, %s, run by %s. %s" % (cons["id"], cons["title"], cons["run_by"],
                                                                     figures["state_sentence"]), "", doc, "as read"))
    for q in figures["questions"]:
        rows.append(_row("Question %s" % q["question"], "%s %s" % (_sentence(cons["questions"][q["question"]]),
                                                                    q["sentence"]), "", doc, "consultation question"))
    names = {p["id"]: p["name"] for p in checked["proposed"]}
    for t in figures["themes"]:
        ids = t["responses"]
        if t["listed"]:
            first = ids[0] if ids else ""
            rows.append(_row("Theme %s: %s" % (t["theme"], cons["themes"][t["theme"]]), t["sentence"],
                             sentence_holding(held[first]["text"], quote_of(first, t["theme"])) if first else "",
                             ", ".join(ids), "listed theme"))
            continue
        name = names.get(t["theme"], "")
        said = "%s %s is proposed by the reader and is not on the consultation's list." % (
            t["sentence"].replace("%s, a theme the consultation does not list" % t["theme"], "%s %s" % (t["theme"], name)),
            t["theme"])
        rows.append(_row("Proposed theme %s: %s" % (t["theme"], name), said, quote_of(ids[0], t["theme"]) if ids else "",
                         ", ".join(ids), "proposed theme"))
        for rid in ids[1:]:
            rows.append(_row("Proposed theme %s" % t["theme"], "%s raises it." % rid, quote_of(rid, t["theme"]), rid,
                             "proposed theme"))
        questions.append(("Responses raise %s, %s, which the consultation did not list. Does the report give it as a "
                          "theme?" % (t["theme"], name), ", ".join(ids)))
    if figures["no_theme"]["count"]:
        first = figures["no_theme"]["responses"][0]
        rows.append(_row("On no theme", figures["no_theme"]["sentence"], re.split(r"(?<=[.!?])\s+", held[first]["text"])[0],
                         ", ".join(figures["no_theme"]["responses"]), "no theme"))
    for g, c in zip(figures["campaigns"], checked["campaigns"]):
        rows.append(_row("Campaign %d" % g["number"], g["sentence"], c["quote"], ", ".join(g["responses"]), "campaign"))
    for x in figures["same_text_not_in_a_campaign"]:
        rows.append(_row("Campaign", "%s %s" % (SUM_DIFFERS, x["sentence"]), "", ", ".join(x["responses"]), "disagree"))
        questions.append(("%s carry the same text. Does the report count them once, as a campaign?"
                          % ", ".join(x["responses"]), ", ".join(x["responses"])))
    for p in figures["petitions"]:
        c = next(x for x in checked["petitions"] if x["response"] == p["response_id"])
        if p["agree"]:
            rows.append(_row("Petition %s" % p["response_id"], p["sentence"], c["quote"], p["response_id"], "petition"))
        else:
            rows.append(_row("Petition %s" % p["response_id"], "%s %s" % (SUM_DIFFERS, p["sentence"]), c["quote"],
                             p["response_id"], "disagree"))
            questions.append(("%s states %d signatures and carries %d. Which count does the report give?"
                              % (p["response_id"], p["stated"], p["signatures_held"]), p["response_id"]))
    for rid in cons["order"]:
        if rid in late:
            continue
        r = read_[rid]
        for a in r["answers"]:
            if a["stance"] == "supports with conditions":
                rows.append(_row("Conditions", "%s, from %s, supports %s with conditions." % (rid, held[rid]["from"],
                                                                                              a["question"]),
                                 a["quote"], rid, "conditions"))
                questions.append(("%s supports %s with conditions. Does the report set the conditions out beside the "
                                  "support?" % (rid, a["question"]), rid))
        for n in r["notes"]:
            if n["mark"] == NOTE_MARKS[0]:
                rows.append(_row("Another language", "%s is written in another language and is quoted as written. The "
                                 "reader's account: %s" % (rid, _sentence(n["says"])), n["quote"], rid, "another language"))
                questions.append(("%s is written in another language. Does the engagement lead have it translated "
                                  "before the report is written?" % rid, rid))
            else:
                rows.append(_row("About something else", "%s is about something else. The reader's account: %s"
                                 % (rid, _sentence(n["says"])), n["quote"], rid, "about something else"))
                questions.append(("%s is about something else. Is it passed to the team it concerns?" % rid, rid))
    if figures["late"]:
        rows.append(_row("Received after the close, not counted", figures["late_sentence"], "",
                         ", ".join(x["response_id"] for x in figures["late"]), "late"))
        questions.append(("Responses came after the close. Does the engagement lead report them apart?",
                          ", ".join(x["response_id"] for x in figures["late"])))
    for x in checked["instructions"]:
        rows.append(_row("Instruction in a response", "%s: %s" % (x["response"], INSTRUCTION), x["quote"], x["response"],
                         "instruction in a response"))
    for k, (q, source) in enumerate(questions, start=1):
        rows.append(_row("For the engagement lead", "Question %d: %s" % (k, q), "", source, "for the engagement lead"))
    chosen = proposal(rows, figures)
    themes = "; ".join("%s %d" % (t["theme"], t["count"]) for t in figures["themes"])
    settle = [r["what_the_responses_show"] for r in rows if r["standing"] == "disagree"]
    summary = ["%s, %s, run by %s." % (cons["id"], cons["title"], cons["run_by"]), figures["state_sentence"],
               "Responses by theme, each campaign counted once: %s; on no theme %d." % (themes,
                                                                                         figures["no_theme"]["count"]),
               figures["late_sentence"] if figures["late"] else "",
               ("To settle first: %d count%s where the reading and the sum differ."
                % (len(settle), "" if len(settle) == 1 else "s")) if settle else ALL_CLEAR, DECIDES]
    return {"consultation_id": cons["id"], "rows": rows, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary if x), "drafted_by": AUTHOR}


def render_reply(body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    body, saved = _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The council system did not say that the summary of %s was saved. No reply was written. %s"
                         % (body.get("consultation_id"), (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved summary of %s, version %s, does not hold the summary that was built. No reply was "
                         "written. Read the summaries on the consultation before relying on any of them."
                         % (body.get("consultation_id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the summary is saved as a draft. The consultation is unchanged and nothing was published."
        % draft["version"], "", HEADING, "",
        "| # | Part | What the responses show | Words quoted | Source | Standing |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % r["quote"] if r["quote"] else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_responses_show"], _cell(words),
                                                         r["source"], r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names CST-4405"   prints the consultation id
    print(find_consultation_id(" ".join(sys.argv[1:])))
