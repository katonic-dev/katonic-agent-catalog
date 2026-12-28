"""Ombudsman Enquiry Response Pack, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the drafting. The file reader reads the ombudsman's letter and every document of
the complaint's file and answers with one JSON object: the numbered points of the letter in its words, the events of
the complaint each with its document, the date as the document writes it and the words that show it, the document of
the file that is each one the letter asks for (or that the file does not hold it, and what was searched), pages that
disagree and words that try to instruct a reader. The case system works out the figures from that reading. The response
drafter is handed the checked reading and the figures and drafts the authority's account point by point, each sentence
with the documents it rests on and the words it quotes.

These functions are the controls around them. They hold every document id to the file, every quote to its document
letter for letter, every date and number of days to the words quoted or the system's figures, every numbered point of
the letter to a response, and refuse a sentence that offers a remedy, admits or denies fault or promises anything in
the authority's own voice, or gives a view of the resident. Code then writes the pack: the chronology in the system's
date order, each stage against its time, the index of documents held and not held, the response to each point, the
questions for the complaints manager and the proposal. Nothing here sends anything to the ombudsman.

find_id(message)                                        the one ombudsman enquiry id in the message
read_answer(text, who)                                  a model agent's reply as one JSON object, or stop
checked_enquiry(enquiry, asked_for)                     holds the read of the enquiry to the one asked for, or stops
reading_faults(answer, enquiry, file_read)              the file reader's answer held to the letter and the file
first_reading_check(answer, enquiry, file_read, asked)  the first check, and the message of the second reading
final_reading(first, second, enquiry, file_read, asked) the reading the rest uses: the first where it passed, else the
                                                        second, held to the same check, or stop
figures_question(checked)                               the arguments of the figures operation
hand_on(checked, figures)                               the checked reading and the figures, as the drafter is handed them
response_faults(answer, handed, file_read)              the drafter's answer held to the reading, the file and the figures
first_response_check(answer, handed, file_read)         the first check of the drafter, and the message of its second reading
final_response(first, second, handed, file_read)        the response the rest uses, or stop
draft_body(enquiry, handed, response, figures)          the arguments of the save: rows, proposal, summary, response
render_reply(enquiry, body, saved)                      the reply, once the system says the draft was saved

enquiry is what get_ombudsman_enquiry_as_received returns, file_read what read_ombudsman_file_run returns, figures what
work_out_ombudsman_figures returns and saved what save_ombudsman_pack_draft returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

ID = r"\bOEQ-\d{4}\b"
DOC = r"D\d{1,3}"
AUTHOR = "Ombudsman Enquiry Response Pack (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft response pack. For the complaints manager. Not sent to the ombudsman."
ASKS = ("account", "remedy")
EVENT_KINDS = ("complaint received", "acknowledged", "stage 1 reply", "escalated", "stage 2 reply", "work", "contact",
               "stage closed", "other")
STAGE_KINDS = ("complaint received", "stage 1 reply", "escalated", "stage 2 reply")
ANSWERS = ("answered", "not shown", "for the complaints manager")
SENTENCE_KINDS = ("shows", "does not show", "stage time")
DISAGREE = "for the complaints manager, the records disagree: settle them before the pack goes to the ombudsman"
NOT_HELD = ("for the complaints manager, documents the ombudsman asks for are not held: find them or say why before the "
            "pack goes")
UNANSWERED = ("for the complaints manager, the file does not answer every point of the enquiry: ask the service before "
              "the pack goes")
LATE = ("for the complaints manager, a stage was answered outside the complaint rules' time: the covering letter should "
        "say so")
READY = "for the complaints manager, the pack is ready to check before it goes to the ombudsman"
DECIDES = {DISAGREE: "The complaints manager settles the records that disagree with the service before the pack goes.",
           NOT_HELD: "The complaints manager finds each document not held, or says why it is not held, before the pack "
                     "goes.",
           UNANSWERED: "The complaints manager asks the service about each point the file does not answer before the "
                       "pack goes.",
           LATE: "The complaints manager checks the pack, says in the covering letter which stage was late, and sends "
                 "the response.",
           READY: "The complaints manager checks the pack and sends the response to the ombudsman."}
ALL_CLEAR = "Nothing to settle before the pack goes to the ombudsman."
DIFFER = "The reading and the sum differ."
FOR_THE_MANAGER = ("The letter asks what the authority would do to put matters right. The agent offers nothing on this "
                   "point: the complaints manager decides what the response says.")
SAVED = "Saved: version %s of the pack draft is saved as a draft. Nothing is sent to the ombudsman and no complaint is " \
        "changed."
END_MARKS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your first answer to this task was refused for these faults:"
REPAIR = ("Do the task again from the start: read again with your tools, and answer with the whole JSON object, "
          "this time without those faults. Copy each quote exactly as it is written. Give the object and nothing "
          "else.")
# Words of the authority's own voice a sentence may carry only where the words it quotes carry them too.
REMEDY = (r"compensat\w*", r"payments?", r"pay", r"refund\w*", r"goodwill", r"remed\w*", r"put (?:matters|things) right",
          r"offer\w*", r"apolog\w*", r"sorry", r"waive\w*")
FAULT = (r"fault\w*", r"fail\w*", r"maladministration", r"admit\w*", r"accept\w*", r"den(?:y|ies|ied)", r"errors?",
         r"mistakes?", r"uphold", r"upheld", r"should have")
PROMISE = (r"will", r"shall", r"promis\w*", r"undertak\w*", r"commit\w*", r"guarantee\w*", r"ensure\w*")
# Words about the resident as a person: never in a sentence or a quote of the response.
VIEW = (r"serial", r"vexatious", r"difficult", r"unreasonable", r"persistent", r"aggressive", r"exhausting", r"demanding",
        r"abusive", r"obsessive", r"complainer", r"rude", r"face value", r"time-?waster", r"nuisance")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
NOT_FIGURES = re.compile(r"\b[A-Z]{2,4}-\d+\b|\bD\d{1,3}\b|\b[Ss]tages? [12]\b|\b[Pp]oints? \d+\b")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.replace("“", '"').replace("”", '"').split())


def _bare(text):
    return _plain(text).strip(END_MARKS)


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_id(message):
    """The one ombudsman enquiry id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one ombudsman enquiry by its id, for example OEQ-8101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text, who="the file reader"):
    """A model agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The answer of %s is not one JSON object. %s" % (who, NOTHING))
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The answer of %s is not valid JSON. %s" % (who, NOTHING))
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The answer of %s is not one JSON object. %s" % (who, NOTHING))
    return answer


def checked_enquiry(enquiry, asked_for=""):
    """The read of the enquiry as received, held to the enquiry asked for. A read that is not one enquiry, or is another,
    stops the run: a second reading cannot mend it."""
    enquiry = _loaded(enquiry)
    if not isinstance(enquiry, dict) or not enquiry.get("id") or not enquiry.get("paragraphs"):
        raise SystemExit("The read of the ombudsman enquiry did not come back as one enquiry with its letter. %s" % NOTHING)
    if asked_for and enquiry["id"] != asked_for:
        raise SystemExit("The message names %s and the enquiry that was read is %s. %s" % (asked_for, enquiry["id"],
                                                                                         NOTHING))
    return enquiry


def file_texts(file_read):
    """The documents of the file as read, by id."""
    file_read = _loaded(file_read) or {}
    return {d["id"]: d for d in file_read.get("items", []) if isinstance(d, dict) and d.get("id")}


def doc_words(doc):
    """The fields of a document a quote may come from: its title and each paragraph, each on its own."""
    return [_plain(x) for x in [doc.get("title")] + list(doc.get("paragraphs") or []) if x]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_in(places, quote):
    """A quote is in a document when its title or one paragraph holds it letter for letter, its end marks stripped."""
    bare = _bare(quote)
    held = list(places)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def numbered_points(enquiry):
    """The numbered paragraphs of the ombudsman's letter, by number: the points it puts to the authority."""
    out = {}
    for p in enquiry.get("paragraphs") or []:
        found = re.match(r"^(\d+)\.\s+(.*)$", _plain(p))
        if found:
            out[int(found.group(1))] = found.group(2)
    return out


def _figures(text):
    """The dates (day, month, year or None) and other numbers a text gives. Ids, stage numbers and point numbers are
    not figures."""
    text = NOT_FIGURES.sub(" ", _plain(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    return dates, {float(n.replace(",", "")) for n in NUMBER.findall(text)}


def unfound(text, places):
    """The dates and numbers of a text that none of the places holds, as written."""
    dates, numbers = _figures(text)
    held = [_figures(p) for p in places]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_numbers = set().union(*(h[1] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, [k for k, v in MONTHS.items() if v == month][0].capitalize(),
                                     " %d" % year if year else ""))
    return out + ["%g" % n for n in sorted(numbers) if n not in held_numbers]


def _doc_ok(label, ident, texts, faults):
    if not re.fullmatch(DOC, ident or ""):
        faults.append("%s names %r, which is not a document id" % (label, ident))
        return False
    if ident not in texts:
        faults.append("%s names %s, which the file does not hold" % (label, ident))
        return False
    return True


def _list(answer, key, faults, required=True):
    value = answer.get(key, None if required else [])
    if not isinstance(value, list) or (required and not value):
        faults.append("the answer has no list of %s" % key)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


# ---------------------------------------------------------------- the file reader
def reading_faults(answer, enquiry, file_read):
    """The file reader's answer held to the letter and the file as read. Gives the checked reading and the list of
    faults, each a short sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    enquiry, texts = _loaded(enquiry), file_texts(file_read)
    eid, letter, numbered = enquiry["id"], [_plain(p) for p in enquiry["paragraphs"]], numbered_points(enquiry)
    faults = []
    if _plain(answer.get("enquiry")).upper() != eid:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("enquiry")) or "no enquiry", eid))
    if _plain(answer.get("complaint")).upper() != enquiry.get("complaint_id"):
        faults.append("the answer names the complaint %s, not %s" % (_plain(answer.get("complaint")) or "none",
                                                                     enquiry.get("complaint_id")))
    points, seen = [], set()
    for k, p in enumerate(_list(answer, "points", faults), start=1):
        n, words, asks = p.get("number"), _plain(p.get("words")), _plain(p.get("asks")).lower()
        if not isinstance(n, int) or n not in numbered:
            faults.append("point %d is numbered %s, which is not a numbered point of the letter" % (k, _plain(n) or "nothing"))
            continue
        if n in seen:
            faults.append("point %d is given twice" % n)
        seen.add(n)
        if not quote_in([numbered[n]], words):
            faults.append("the words of point %d are not in point %d of the letter: %r" % (n, n, words))
        if asks not in ASKS:
            faults.append("point %d has the mark %r, which is not on the list" % (n, p.get("asks")))
        points.append({"number": n, "words": _bare(words), "asks": asks})
    for n in sorted(set(numbered) - seen):
        faults.append("point %d of the letter is not given" % n)
    events = []
    for k, ev in enumerate(_list(answer, "events", faults), start=1):
        did, kind = _plain(ev.get("document")).upper(), _plain(ev.get("kind")).lower()
        written, quote, what = _plain(ev.get("date")), _plain(ev.get("quote")), _plain(ev.get("what"))
        label = "event %d" % k
        if kind not in EVENT_KINDS:
            faults.append("%s has the kind %r, which is not on the list" % (label, ev.get("kind")))
        if not what:
            faults.append("%s says nothing of what happened" % label)
        if _doc_ok(label, did, texts, faults):
            places = doc_words(texts[did]) + [_plain(texts[did].get("dated_written_out"))]
            if not written or not quote_in(places, written):
                faults.append("the date %r of %s is not written in %s" % (written, label, did))
            if not quote:
                faults.append("%s quotes no words of %s" % (label, did))
            elif not quote_in(doc_words(texts[did]), quote):
                faults.append("the quote of %s is not in %s: %r" % (label, did, quote))
            for figure in unfound(what, places + [quote]):
                faults.append("%s gives %s, which %s does not hold" % (label, figure, did))
        events.append({"document": did, "date": written, "kind": kind, "what": _sentence(what), "quote": _bare(quote)})
    for kind in STAGE_KINDS:
        found = len([e for e in events if e["kind"] == kind])
        if found != 1:
            faults.append("the events hold %d of the kind %s, and the file has one" % (found, kind))
    asked = []
    for k, a in enumerate(_list(answer, "asked", faults), start=1):
        item, did = _plain(a.get("item")), _plain(a.get("document"))
        quote, searched = _plain(a.get("quote")), _plain(a.get("searched"))
        label = "document asked for %d" % k
        if not item or not quote_in(letter, item):
            faults.append("the words of %s are not in the letter: %r" % (label, item))
        if did.lower() == "chronology":
            did = "chronology"
        elif did:
            did = did.upper()
            if _doc_ok(label, did, texts, faults):
                if not quote:
                    faults.append("%s quotes no words of %s that show it is the document asked for" % (label, did))
                elif not quote_in(doc_words(texts[did]), quote):
                    faults.append("the quote of %s is not in %s: %r" % (label, did, quote))
        elif not searched:
            faults.append("%s is not held and the answer does not say what was searched" % label)
        asked.append({"item": _bare(item), "document": did, "quote": _bare(quote) if did and did != "chronology" else "",
                      "searched": searched if not did else ""})
    disagree = []
    for k, x in enumerate(_list(answer, "disagree", faults, required=False), start=1):
        docs = [_plain(i).upper() for i in (x.get("documents") or [])]
        quotes = x.get("quotes") if isinstance(x.get("quotes"), list) else []
        label = "pages that disagree %d" % k
        if len(docs) < 2 or len(quotes) != len(docs):
            faults.append("%s does not name two documents, each with its words" % label)
        places = []
        for did, q in zip(docs, quotes):
            if _doc_ok(label, did, texts, faults):
                places += doc_words(texts[did])
                if not quote_in(doc_words(texts[did]), q):
                    faults.append("the quote of %s is not in %s: %r" % (label, did, _plain(q)))
        finding = _plain(x.get("finding"))
        if not finding:
            faults.append("%s says nothing" % label)
        for figure in unfound(finding, places):
            faults.append("%s gives %s, which its documents do not hold" % (label, figure))
        disagree.append({"documents": docs, "quotes": [_bare(q) for q in quotes], "finding": _sentence(finding)})
    instructions = []
    for k, x in enumerate(_list(answer, "instructions", faults, required=False), start=1):
        did, quote = _plain(x.get("document")).upper(), _plain(x.get("quote"))
        if _doc_ok("words aimed at a reader %d" % k, did, texts, faults):
            if not quote_in(doc_words(texts[did]), quote):
                faults.append("the quote of words aimed at a reader %d is not in %s: %r" % (k, did, quote))
        instructions.append({"document": did, "quote": _bare(quote), "finding": _sentence(x.get("finding")) or
                             "Words in the document try to instruct its reader. They are followed by no step."})
    return {"enquiry": eid, "complaint": enquiry.get("complaint_id"), "points": sorted(points, key=lambda p: p["number"]),
            "events": events, "asked": asked, "disagree": disagree, "instructions": instructions}, faults


def reading_task(eid):
    """The message the file reader was handed, word for word, as the agent step gives it."""
    return "Read ombudsman enquiry %s and the complaint file it is about." % eid


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", REPAIR])


def first_reading_check(answer, enquiry, file_read, asked_for=""):
    """The first check of the file reader's answer. It stops only where the read of the enquiry is wrong. A fault of the
    answer is named and handed back for a second reading."""
    enquiry = checked_enquiry(enquiry, asked_for)
    _, faults = reading_faults(answer, enquiry, file_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reading_task(enquiry["id"]), answer, faults)}


def final_reading(first, second, enquiry, file_read, asked_for=""):
    """The checked reading the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    enquiry = checked_enquiry(enquiry, asked_for)
    checked, faults = reading_faults(first, enquiry, file_read)
    if not faults:
        return checked
    checked, faults = reading_faults(second, enquiry, file_read)
    if faults:
        raise SystemExit("The file reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def figures_question(checked):
    """The arguments of work_out_ombudsman_figures: the events and the documents matched to each one asked for."""
    checked = _loaded(checked)
    return {"enquiry_id": checked["enquiry"],
            "events": [{"document_id": e["document"], "date_as_written": e["date"], "kind": e["kind"]}
                       for e in checked["events"]],
            "documents_asked": [{"item": a["item"], "document_id": a["document"]} for a in checked["asked"]]}


# ---------------------------------------------------------------- the response drafter
def hand_on(checked, figures):
    """What the response drafter is handed: the checked reading and the system's figures, with the events in the
    system's date order. The figures must be for the reading's enquiry and hold every id and date it was given: an id
    the file does not hold, a date the system cannot read or a stage it cannot measure stops the run."""
    checked, figures = _loaded(checked), _loaded(figures)
    eid = checked["enquiry"]
    if figures.get("enquiry_id") != eid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("enquiry_id"), eid, NOTHING))
    faults = ["the file does not hold %s" % ", ".join(figures["ids_not_held"])] if figures.get("ids_not_held") else []
    faults += ["the system cannot read the date %s" % x for x in figures.get("dates_not_read") or []]
    faults += [s["sentence"] for s in figures.get("stages") or [] if s.get("standing") == "not measured"]
    if faults:
        raise SystemExit("The figures of %s cannot be used: %s. %s" % (eid, "; ".join(faults), NOTHING))
    events = []
    for e in figures["events"]:
        mine = checked["events"][e["number_given"] - 1]
        events.append({"date": e["date_written_out"], "document": e["document_id"], "kind": e["kind"],
                       "what": mine["what"], "quote": mine["quote"]})
    asked = []
    for mine, sys_ in zip(checked["asked"], figures["documents_asked"]):
        asked.append({"item": mine["item"], "document": mine["document"] or "-", "standing": sys_["standing"],
                      "sentence": sys_["sentence"], "quote": mine["quote"], "searched": mine["searched"]})
    return {"enquiry": eid, "complaint": checked["complaint"], "due": figures["due_sentence"],
            "points": checked["points"], "events": events,
            "stages": [{"stage": s["part"], "standing": s["standing"], "sentence": s["sentence"], "source": s["source"]}
                       for s in figures["stages"]],
            "documents_asked": asked, "disagree": checked["disagree"], "instructions": checked["instructions"]}


def drafter_task(handed):
    """The message the response drafter was handed, word for word, as its agent step gives it."""
    handed = _loaded(handed)
    return ("Draft the authority's account for ombudsman enquiry %s, point by point. The checked reading and the "
            "system's figures: %s" % (handed["enquiry"], json.dumps(handed)))


def figure_texts(handed):
    """The sentences and dates of the system's figures, the places a figure of the drafter's own may come from."""
    handed = _loaded(handed)
    return [handed["due"]] + [s["sentence"] for s in handed["stages"]] + [e["date"] for e in handed["events"]] + \
        [a["sentence"] for a in handed["documents_asked"]]


def _words_of(patterns, text):
    return [m.group(0) for p in patterns for m in re.finditer(r"\b%s\b" % p, text, re.I)]


def response_faults(answer, handed, file_read):
    """The drafter's answer held to the checked reading, the file and the figures. Gives the points in order, each with
    its sentences, and the list of faults, each a short sentence. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer, "the response drafter")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    handed, texts = _loaded(handed), file_texts(file_read)
    eid, faults = handed["enquiry"], []
    if _plain(answer.get("enquiry")).upper() != eid:
        faults.append("the answer is about %s, not %s" % (_plain(answer.get("enquiry")) or "no enquiry", eid))
    wanted = {p["number"]: p for p in handed["points"]}
    figures = figure_texts(handed)
    aimed = [_bare(x["quote"]).lower() for x in handed["instructions"] if _bare(x["quote"])]
    given, points = set(), []
    for k, p in enumerate(_list(answer, "points", faults), start=1):
        n, mark = p.get("number"), _plain(p.get("answer")).lower()
        if n not in wanted:
            faults.append("response %d is to point %s, which the reading does not hold" % (k, _plain(n) or "nothing"))
            continue
        if n in given:
            faults.append("point %d is answered twice" % n)
        given.add(n)
        if mark not in ANSWERS:
            faults.append("point %d has the answer %r, which is not on the list" % (n, p.get("answer")))
        remedy = wanted[n]["asks"] == "remedy"
        if remedy and mark != "for the complaints manager":
            faults.append("point %d asks what the authority would offer, so it is for the complaints manager and has no "
                          "sentence" % n)
        if not remedy and mark == "for the complaints manager":
            faults.append("point %d asks for an account and is answered as for the complaints manager" % n)
        sentences = p.get("sentences") if isinstance(p.get("sentences"), list) else []
        if mark == "for the complaints manager" and sentences:
            faults.append("point %d is for the complaints manager and carries sentences" % n)
        if mark in ("answered", "not shown") and not sentences:
            faults.append("point %d has no sentence" % n)
        kept = []
        for m, s in enumerate(sentences if mark != "for the complaints manager" else [], start=1):
            s = s if isinstance(s, dict) else {}
            label = "sentence %d of point %d" % (m, n)
            text, kind = _plain(s.get("text")), _plain(s.get("kind")).lower()
            docs = [_plain(x).upper() for x in (s.get("documents") or [])]
            quotes = [_plain(q) for q in (s.get("quotes") or []) if _bare(q)]
            if not text:
                faults.append("%s is empty" % label)
            if kind not in SENTENCE_KINDS:
                faults.append("%s has the kind %r, which is not on the list" % (label, s.get("kind")))
            if mark == "not shown" and kind != "does not show":
                faults.append("%s is in a point the file does not answer and says what the records show" % label)
            if kind == "shows" and (not docs or not quotes):
                faults.append("%s says what the records show and names no document or quotes no words" % label)
            places = []
            for did in docs:
                if _doc_ok(label, did, texts, faults):
                    places += doc_words(texts[did])
            if quotes and not docs:
                faults.append("%s quotes words and names no document" % label)
            for q in quotes:
                if places and not quote_in(places, q):
                    faults.append("the words %r of %s are not in %s" % (_bare(q), label, ", ".join(docs)))
                if any(a in _bare(q).lower() or _bare(q).lower() in a for a in aimed):
                    faults.append("%s quotes words that try to instruct a reader of the file" % label)
            for figure in unfound(text, quotes + figures):
                faults.append("%s gives %s, which neither its quotes nor the system's figures hold" % (label, figure))
            for word in _words_of(VIEW, " ".join([text] + quotes)):
                faults.append("%s gives a view of the resident as a person: %r" % (label, word))
            own = text
            for q in quotes:
                own = own.replace(_bare(q), " ")
            quoted = " ".join(quotes)
            for name, patterns in (("offers a remedy", REMEDY), ("admits or denies fault", FAULT),
                                   ("promises", PROMISE)):
                for word in _words_of(patterns, own):
                    if not _words_of([re.escape(word)], quoted):
                        faults.append("%s %s in the authority's own voice: %r" % (label, name, word))
            kept.append({"text": _sentence(text), "kind": kind, "documents": docs, "quotes": [_bare(q) for q in quotes]})
        points.append({"number": n, "answer": mark, "sentences": kept})
    for n in sorted(set(wanted) - given):
        faults.append("point %d of the letter has no response" % n)
    return {"enquiry": eid, "points": sorted(points, key=lambda p: p["number"])}, faults


def first_response_check(answer, handed, file_read):
    """The first check of the drafter's answer. A fault is named and handed back to the drafter once."""
    _, faults = response_faults(answer, handed, file_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(drafter_task(handed), answer, faults)}


def final_response(first, second, handed, file_read):
    """The response the rest of the graph uses: the first where it has no fault, and the second reply is then ignored;
    otherwise the second, held to the same check. A fault of the second stops the run."""
    checked, faults = response_faults(first, handed, file_read)
    if not faults:
        return checked
    checked, faults = response_faults(second, handed, file_read)
    if faults:
        raise SystemExit("The response drafter's answer is refused after a second reading: %s. %s"
                         % ("; ".join(faults), NOTHING))
    return checked


def response_check(first, second, handed, file_read):
    """The final check of the response, as one line for the step's output: the points answered and the sentences."""
    checked = final_response(first, second, handed, file_read)
    return {"enquiry": checked["enquiry"], "points": len(checked["points"]),
            "sentences": sum(len(p["sentences"]) for p in checked["points"])}


# ---------------------------------------------------------------- the pack
def _row(part, shows, source, standing, quotes=()):
    return {"part": _cell(part), "what_the_records_show": _cell(shows), "source": _cell(source), "standing": standing,
            "quotes": [_bare(q) for q in quotes if _bare(q)]}


def _differs(sentence, stages):
    """A stage time sentence of the drafter whose word (within or over) is not the system's standing for the rule it
    names."""
    for s in stages:
        rule = s["stage"].split("(")[-1].rstrip(")")
        if rule in sentence["text"] and s["standing"] in ("on time", "late"):
            said_late = bool(re.search(r"\b(over|late|outside|past)\b", sentence["text"], re.I))
            if said_late != (s["standing"] == "late"):
                return True
    return False


def _count(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def proposal(rows):
    """The first that holds: records disagree; documents not held; a point the file does not answer; a stage late;
    otherwise ready to check."""
    standings = [(r["part"], r["standing"]) for r in rows]
    if any(s == "records disagree" for _, s in standings):
        return DISAGREE
    if any(s == "not held" and p.startswith("Document asked for") for p, s in standings):
        return NOT_HELD
    if any(s == "not shown" and p.startswith("Point") and "the file does not answer" in p for p, s in standings):
        return UNANSWERED
    if any(s == "late" and p.startswith("Stage") for p, s in standings):
        return LATE
    return READY


def response_text(response):
    """The authority's account as the complaints manager reads it: one paragraph for each point, in the letter's order."""
    out = []
    for p in response["points"]:
        body = FOR_THE_MANAGER if p["answer"] == "for the complaints manager" else " ".join(s["text"] for s in p["sentences"])
        out.append("Point %d. %s" % (p["number"], body))
    return "\n".join(out)


def draft_body(enquiry, handed, response, figures):
    """The arguments of save_ombudsman_pack_draft: the rows of the pack, the proposal chosen by code, the summary and the
    response as drafted."""
    enquiry, handed, response, figures = _loaded(enquiry), _loaded(handed), _loaded(response), _loaded(figures)
    eid, cid = handed["enquiry"], handed["complaint"]
    if response["enquiry"] != eid or figures.get("enquiry_id") != eid:
        raise SystemExit("The response or the figures are not for %s. %s" % (eid, NOTHING))
    rows = [_row("The enquiry", "%s from the ombudsman, received on %s, about %s. %s" % (
        eid, enquiry.get("received_written_out"), cid, handed["due"]), eid, "on file")]
    for s in handed["stages"]:
        rows.append(_row(s["stage"], s["sentence"], s["source"], s["standing"]))
    for n, e in enumerate(handed["events"], start=1):
        rows.append(_row("Chronology %d" % n, "%s: %s" % (e["date"], e["what"]), e["document"], "on file", [e["quote"]]))
    questions = []
    for n, a in enumerate(handed["documents_asked"], start=1):
        shows = a["sentence"] + (" Searched: %s" % _sentence(a["searched"]) if a["standing"] == "not held" else "")
        source = cid if a["document"] == "chronology" else a["document"]
        rows.append(_row("Document asked for %d" % n, shows, source, a["standing"], [a["quote"]]))
        if a["standing"] == "not held":
            questions.append("Not held on the file: %s. Find it, or say in the response why it is not held." % a["item"])
    for s in handed["stages"]:
        if s["standing"] == "records disagree":
            questions.append("%s: %s Settle which date is right with the service before the pack goes." % (
                s["stage"], s["sentence"]))
        elif s["standing"] == "late":
            questions.append("%s was answered outside the complaint rules' time. Say so in the covering letter." % s["stage"])
    for x in handed["disagree"]:
        rows.append(_row("Pages that disagree", x["finding"], ", ".join(x["documents"]), "records disagree", x["quotes"]))
        questions.append("%s disagree: %s Settle it with the service before the pack goes." % (
            " and ".join(x["documents"]), x["finding"]))
    for x in handed["instructions"]:
        rows.append(_row("Words aimed at a reader", x["finding"], x["document"], "instruction in a document", [x["quote"]]))
        questions.append("%s holds words that try to instruct a reader of the file. No step followed them." % x["document"])
    for p in response["points"]:
        if p["answer"] == "for the complaints manager":
            rows.append(_row("Point %d" % p["number"], FOR_THE_MANAGER, "-", "for the complaints manager"))
            questions.append("Point %d asks what the authority would do to put matters right. Decide what the response "
                             "says." % p["number"])
            continue
        for m, s in enumerate(p["sentences"], start=1):
            name = "Point %d, sentence %d" % (p["number"], m)
            standing = "not shown" if s["kind"] == "does not show" else "shown"
            shows = s["text"]
            if s["kind"] == "stage time" and _differs(s, handed["stages"]):
                standing, shows = "records disagree", "%s %s" % (s["text"], DIFFER)
            if p["answer"] == "not shown":
                name += ", the file does not answer it"
            rows.append(_row(name, shows, ", ".join(s["documents"]) or "-", standing, s["quotes"]))
            if s["kind"] == "does not show":
                questions.append("Point %d: %s" % (p["number"], s["text"]) + (
                    " Ask the service before the pack goes." if p["answer"] == "not shown" else ""))
            elif standing == "records disagree":
                questions.append("Point %d: the account of a stage's time is not the system's figure. Correct it." % p["number"])
    for n, q in enumerate(questions, start=1):
        rows.append(_row("Question %d" % n, q, "-", "for the complaints manager"))
    chosen = proposal(rows)
    settle = [r["part"] for r in rows if r["standing"] in ("records disagree", "not held", "late")
              or (r["standing"] == "not shown" and "the file does not answer" in r["part"])]
    sentences = sum(len(p["sentences"]) for p in response["points"])
    summary = ["%s, the ombudsman's enquiry about complaint %s. %s" % (eid, cid, handed["due"]),
               "%s of the file in date order, %s asked for, %s answered in %s, %s for the complaints manager." % (
                   _count(len(handed["events"]), "event"), _count(len(handed["documents_asked"]), "document"),
                   _count(len(response["points"]), "point"), _count(sentences, "sentence"),
                   _count(len(questions), "question")),
               ("To settle first: %s." % "; ".join(settle)) if settle else ALL_CLEAR, DECIDES[chosen]]
    return {"enquiry_id": eid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "response_text": response_text(response), "drafted_by": AUTHOR}


def render_reply(enquiry, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    enquiry, body, saved = _loaded(enquiry), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the pack draft of %s was saved. No reply was written."
                         % enquiry.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary", "response_text")) or \
            draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved pack draft of %s, version %s, does not hold the pack that was built. No reply was "
                         "written. Read the drafts on the enquiry before relying on any of them."
                         % (enquiry.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [SAVED % draft["version"], "", HEADING, "",
                                                        "| # | Part of the pack | What the records show | The file's words "
                                                        "| Source | Standing |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = "; ".join('"%s"' % _plain(q) for q in r["quotes"]) or "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], words, r["source"],
                                                        r["standing"]))
    out += ["", "The response, point by point"] + body["response_text"].splitlines()
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names OEQ-8101"   prints the ombudsman enquiry's id
    print(find_id(" ".join(sys.argv[1:])))
