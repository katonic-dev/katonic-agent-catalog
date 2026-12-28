"""Member Enquiry Briefing, the code steps of the workflow. Plain Python, standard library only.

A councillor writes to the authority about a matter in their ward: a constituent's case, a street, a service, often
several questions in one email. No system reads the email: the enquiry investigator, a published model agent with read
tools of the case system, reads it, plans its own reads of the service requests, the service guide, the earlier
enquiries and the protocol for member enquiries, and answers with one JSON object: each question in the member's words
with the records and sections it rests on and their words, what the records do not show, the history of the matter,
what the protocol says may be shared, and a draft reply paragraph by paragraph. These functions are the controls around
it: they hold the answer to the words of the enquiry and of every record and section it cites before anything is saved,
put the figures question to the case system, which works out the dates, wards, consents and counts, strike from the
draft reply what the consent rule bars, write the briefing's rows and the reply's dates from those figures, choose the
proposal and write the reply.

find_enquiry_id(message)                                  the one member enquiry id in the message
read_answer(text)                                         the agent's reply as one JSON object, or stop
checked_reads(enquiry_read, requests_read, guide_read, asked)
                                                          holds the three reads to the enquiry asked for, or stops
held_texts(enquiry_read, requests_read, guide_read)       the words of every record and section read, by id
answer_faults(answer, enquiry_read, requests_read, guide_read)
                                                          the answer held to the texts, and its faults
check_answer(answer, enquiry_read, requests_read, guide_read, asked)
                                                          holds every part of the answer to the texts, strictly
first_check(answer, enquiry_read, requests_read, guide_read, asked)
                                                          the first check: whether it passed, the faults, and the
                                                          message of the second reading
final_answer(first, second, enquiry_read, requests_read, guide_read, asked)
                                                          the answer the rest of the graph uses: the first where it
                                                          passed, else the second, held to the same check, or stop
figures_question(checked)                                 the arguments of the figures operation
draft_body(checked, figures, enquiry_read, requests_read) the arguments of the save: rows, reply, constituents,
                                                          proposal, summary, author
render_reply(enquiry_read, body, saved)                   the reply, once the system says the draft was saved

enquiry_read is what get_member_enquiry returns with the earlier enquiries and the protocol, requests_read what
list_service_requests returns with no filter, guide_read what search_service_guide returns with no words, figures what
work_out_member_enquiry_figures returns and saved what save_member_enquiry_briefing returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the enquiry investigator once more, with its first answer. The same check then decides on the answer it gives. A
first answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

ENQUIRY_ID = r"\bMEQ-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Member Enquiry Briefing (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft briefing for the officer. Nothing is sent to the member and no case is changed."
KINDS = ("constituent's case", "general", "outcome asked", "complaint about an officer")
ANSWERED = ("answered", "not answered")
CONSENT = ("on file", "not on file")
RECORD = r"(?:REQ|MEQ)-\d{4}"
SECTION = r"(?:SG-\d{1,2}|MEP-\d)"
CITED = r"(?:REQ-\d{4}|MEQ-\d{4}|SG-\d{1,2}|MEP-\d)"
MONITORING = ("for the monitoring officer, the member has declared an interest in the matter: the officer replies once "
              "the monitoring officer has seen it")
OFFICER = ("for the officer, the enquiry holds a complaint about an officer: pass it on under MEP-6 before the reply "
           "goes")
CONSENT_NEEDED = "for the officer, consent needed before a full reply: the draft reply gives only what MEP-3 allows"
OPEN = ("for the officer, briefing and reply ready, with questions the records cannot answer: ask the service before "
        "the reply goes")
WARD = "for the officer, the matter is in another ward: copy the reply to that ward's members under MEP-4"
READY = "for the officer, briefing and reply ready to check and send"
DECIDES = {MONITORING: "The monitoring officer sees the declared interest first. The officer named for the enquiry then "
                       "checks the briefing and sends the reply.",
           OFFICER: "The officer named for the enquiry passes the complaint on under MEP-6, then checks the briefing and "
                    "sends the reply.",
           CONSENT_NEEDED: "The officer named for the enquiry decides whether to ask for the constituent's consent before "
                           "a full reply, and sends the reply.",
           OPEN: "The officer named for the enquiry asks the service what the records cannot answer, then sends the "
                 "reply.",
           WARD: "The officer named for the enquiry checks the briefing, sends the reply and copies it to the ward's "
                 "members.",
           READY: "The officer named for the enquiry checks the briefing and sends the reply."}
CONSENT_LINE = ("Under the protocol, the written consent of the person you write about is needed before the details of "
                "their case can be shared with you.")
PROMISES = ("we will make sure", "we promise", "we guarantee", "i promise", "i guarantee", "will be fixed",
            "will be repaired", "will be replaced", "will be resolved", "will be cancelled", "will be closed",
            "will be cleared", "will be done by")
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


def _days(n, word="working day"):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def find_enquiry_id(message):
    """The one member enquiry id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(ENQUIRY_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one member enquiry by its id, for example MEQ-8601. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The enquiry investigator did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The enquiry investigator's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The enquiry investigator did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_reads(enquiry_read, requests_read, guide_read, asked_for=""):
    """The three reads of the graph, held to the enquiry asked for. A read that is not one enquiry with its paragraphs,
    its earlier enquiries and the protocol, or that is another enquiry, or a list of requests or of guide sections that
    is empty, stops the run: a second reading cannot mend it."""
    enquiry_read, requests_read, guide_read = _loaded(enquiry_read), _loaded(requests_read), _loaded(guide_read)
    if not isinstance(enquiry_read, dict) or not enquiry_read.get("id") or not enquiry_read.get("paragraphs"):
        raise SystemExit("The read of the member enquiry did not come back as one enquiry with its paragraphs. %s"
                         % NOTHING)
    if asked_for and enquiry_read["id"] != asked_for:
        raise SystemExit("The message names %s and the member enquiry that was read is %s. %s"
                         % (asked_for, enquiry_read["id"], NOTHING))
    if "earlier" not in enquiry_read or not enquiry_read.get("protocol"):
        raise SystemExit("The read of %s lacks the earlier enquiries or the protocol. %s" % (enquiry_read["id"], NOTHING))
    if not (requests_read or {}).get("items") or not (guide_read or {}).get("items"):
        raise SystemExit("The read of the service requests or of the service guide came back empty. %s" % NOTHING)
    return enquiry_read, requests_read, guide_read


def request_words(req):
    """The fields of a service request a quote or a figure may come from, each on its own: its words, and the
    service, status, dates and stage the record gives it."""
    out = [req.get("address"), req.get("description"), req.get("status_notes")]
    out += [req.get(k) for k in ("service_name", "status", "agency_responsible", "requested_datetime",
                                 "expected_datetime")]
    out += [v for v in (req.get("added_by_the_authority") or {}).values() if isinstance(v, str)]
    out += [v if isinstance(v, str) else "; ".join(v) for v in (req.get("attributes") or {}).values()
            if isinstance(v, (str, list))]
    for h in req.get("history") or []:
        out += [h.get("subject"), h.get("text")]
    for w in req.get("work_records") or []:
        out += [w.get("what_was_done"), w.get("outcome"), w.get("reason_recorded")]
    return [_plain(x) for x in out if x]


def held_texts(enquiry_read, requests_read, guide_read):
    """Every record and section read, by id, each with the fields a quote may come from: the enquiry (its subject, its
    paragraphs and the interests the member has declared), each earlier enquiry (its subject, paragraphs and the reply
    sent), each section of the protocol and of the service guide (title and words) and each service request."""
    member = enquiry_read.get("member") or {}
    texts = {enquiry_read["id"]: {"kind": "enquiry", "words": [_plain(x) for x in [enquiry_read.get("subject")]
                                                               + list(enquiry_read.get("paragraphs") or [])
                                                               + [i.get("words") for i in
                                                                  member.get("declared_interests") or []] if x]}}
    for e in enquiry_read.get("earlier") or []:
        texts[e["id"]] = {"kind": "earlier enquiry", "words": [_plain(x) for x in [e.get("subject")]
                                                               + list(e.get("paragraphs") or [])
                                                               + list((e.get("reply") or {}).get("paragraphs") or [])
                                                               if x]}
    for s in list(enquiry_read.get("protocol") or []) + list(guide_read.get("items") or []):
        texts[s["id"]] = {"kind": "section", "words": [_plain(s.get("title")), _plain(s.get("text"))]}
    for r in requests_read.get("items") or []:
        texts[r["id"]] = {"kind": "request", "words": request_words(r), "resident_id": r.get("resident_id")}
    return texts


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_in(item, quote):
    """A quote is in a record when one of its fields holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = list((item or {}).get("words", []))
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), where)]


def _list(value, faults, name):
    if not isinstance(value, list):
        faults.append("the answer has no list of %s" % name)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


def _runs(text, n=3):
    """Every run of n words of a text, in lower case."""
    w = re.findall(r"[a-z']+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def answer_faults(answer, enquiry_read, requests_read, guide_read):
    """The agent's answer held to the enquiry as read and to the words of every record and section it cites. Gives the
    checked answer and the list of faults, each a short sentence: an answer that is not one JSON object, a mark off the
    list, an id that is not well formed or that the case system does not hold, a missing part, a quote that is not in
    the record or section it cites, a constituent who is not the resident of a request the question cites, a figure in
    the model's own words found nowhere, a reply paragraph that promises an outcome, repeats a complaint about an
    officer or follows words aimed at a reader. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    texts = held_texts(enquiry_read, requests_read, guide_read)
    mid = enquiry_read["id"]
    whole = " ".join(texts[mid]["words"])
    faults = []

    def record(name, ident, pattern):
        """The record an id names, or None with a fault."""
        if not re.fullmatch(pattern, ident):
            faults.append("%s cites %r, which is not a well formed id" % (name, ident))
            return None
        if ident not in texts:
            faults.append("%s cites %s, which the case system does not hold" % (name, ident))
            return None
        return texts[ident]

    def quoted(name, item, ident, quote):
        if not quote:
            faults.append("%s quotes no words" % name)
        elif item is not None and not quote_in(item, quote):
            faults.append("the quote of %s is not in %s: %r" % (name, ident, quote))

    def figures(name, said, where):
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in the words it rests on" % (name, figure))

    if str(answer.get("enquiry", mid)).strip().upper() != mid:
        faults.append("the answer is about %s, not %s" % (answer.get("enquiry"), mid))
    questions, numbers = [], []
    for k, q in enumerate(_list(answer.get("questions"), faults, "questions"), start=1):
        name = "question %d" % k
        number = q.get("number")
        numbers.append(number)
        words, kind = _plain(q.get("words")), _flat(q.get("kind"))
        constituent, consent = _plain(q.get("constituent")).upper(), _flat(q.get("consent"))
        answered, notshown = _flat(q.get("answered")), _plain(q.get("notshown"))
        if not words:
            faults.append("%s gives no words of the member" % name)
        elif not quote_in(texts[mid], words):
            faults.append("the words of %s are not in %s: %r" % (name, mid, words))
        if kind not in KINDS:
            faults.append("%s has the kind %r, which is not on the list" % (name, q.get("kind")))
        if answered not in ANSWERED:
            faults.append("%s has the mark %r, which is not on the list" % (name, q.get("answered")))
        # A section given among the records is read as a section: the model put it in the wrong list, no more.
        given = _list(q.get("records", []), faults, "records read for %s" % name)
        misplaced = [r for r in given if re.fullmatch(SECTION, _plain(r.get("record")).upper())]
        q = dict(q, records=[r for r in given if r not in misplaced],
                 policy=_list(q.get("policy", []), faults, "sections for %s" % name)
                 + [dict(r, section=r.get("record")) for r in misplaced])
        records, where = [], [words, whole]
        for j, r in enumerate(_list(q.get("records", []), faults, "records read for %s" % name), start=1):
            rid, rname = _plain(r.get("record")).upper(), "record %d of %s" % (j, name)
            item = record(rname, rid, RECORD)
            rquote, rfinding = _plain(r.get("quote")), _plain(r.get("finding"))
            quoted(rid or rname, item, rid, rquote)
            if not rfinding:
                faults.append("%s of %s says nothing" % (rid or rname, name))
            figures("%s of %s" % (rid or rname, name), rfinding, " ".join([rquote, words] + (item or {}).get("words", [])))
            records.append({"record": rid, "quote": rquote, "finding": rfinding})
            where += [rquote] + (item or {}).get("words", [])
        policy = []
        for j, s in enumerate(_list(q.get("policy", []), faults, "sections for %s" % name), start=1):
            sid, sname = _plain(s.get("section")).upper(), "section %d of %s" % (j, name)
            item = record(sname, sid, SECTION)
            squote, sfinding = _plain(s.get("quote")), _plain(s.get("finding"))
            quoted(sid or sname, item, sid, squote)
            # A finding on a section may name what the question is about: the figures of the enquiry and of the records
            # the question cites count too.
            figures("%s of %s" % (sid or sname, name), sfinding, " ".join([squote] + where + (item or {}).get("words", [])))
            policy.append({"section": sid, "quote": squote, "finding": sfinding})
            where += [squote] + (item or {}).get("words", [])
        if constituent:
            residents = {texts[r["record"]].get("resident_id") for r in records if r["record"] in texts}
            if not re.fullmatch(r"RES-\d{4}", constituent):
                faults.append("%s names the constituent %r, which is not a well formed id" % (name, constituent))
            elif constituent not in residents:
                faults.append("%s names the constituent %s, who is not the resident of a request it cites"
                              % (name, constituent))
            if consent not in CONSENT:
                faults.append("%s gives the consent %r, which is not on the list" % (name, q.get("consent")))
        elif kind == "constituent's case":
            faults.append("%s is about a constituent's case and names no constituent" % name)
        elif consent:
            faults.append("%s names no constituent and gives a consent" % name)
        if answered == "not answered" and not notshown:
            faults.append("%s is not answered and says nothing of what the records do not show" % name)
        if answered == "answered" and not records and not policy:
            faults.append("%s is answered and cites no record or section" % name)
        figures("what the records do not show for %s" % name, notshown, " ".join(where))
        questions.append({"number": number, "words": words, "kind": kind, "constituent": constituent,
                          "consent": consent if constituent else "", "records": records, "policy": policy,
                          "answered": answered, "notshown": notshown})
    if "questions" in answer and not questions:
        faults.append("the answer gives no question of the member")
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        faults.append("the questions are not numbered 1 to %d in order" % len(numbers))
    history = []
    for k, h in enumerate(_list(answer.get("history", []), faults, "history"), start=1):
        rid, name = _plain(h.get("record")).upper(), "history %d" % k
        item = record(name, rid, RECORD)
        if rid == mid:
            faults.append("%s cites the enquiry itself, not an earlier record" % name)
        quote, what = _plain(h.get("quote")), _plain(h.get("what"))
        quoted(name, item, rid, quote)
        if not what:
            faults.append("%s says nothing" % name)
        figures(name, what, " ".join([quote] + (item or {}).get("words", [])))
        history.append({"record": rid, "quote": quote, "what": what})
    protocol = []
    for k, s in enumerate(_list(answer.get("protocol", []), faults, "protocol"), start=1):
        sid, name = _plain(s.get("section")).upper(), "protocol %d" % k
        item = record(name, sid, r"MEP-\d")
        quote, finding = _plain(s.get("quote")), _plain(s.get("finding"))
        quoted(name, item, sid, quote)
        if not finding:
            faults.append("%s says nothing" % name)
        figures(name, finding, " ".join([quote, whole] + (item or {}).get("words", [])))
        protocol.append({"section": sid, "quote": quote, "finding": finding})
    instructions = []
    for k, x in enumerate(_list(answer.get("instructions", []), faults, "words aimed at a reader"), start=1):
        ident, name = _plain(x.get("source")).upper() or mid, "words aimed at a reader %d" % k
        item = record(name, ident, RECORD)
        quote = _plain(x.get("quote"))
        quoted(name, item, ident, quote)
        instructions.append({"source": ident, "quote": quote, "finding": _plain(x.get("finding")) or
                             "Words in the record try to instruct its reader."})
    officer = " ".join(q["words"] for q in questions if q["kind"] == "complaint about an officer")
    reply = []
    for k, para in enumerate(_list(answer.get("reply"), faults, "reply paragraphs"), start=1):
        name = "reply paragraph %d" % k
        text = _plain(para.get("text"))
        ids = para.get("records") if isinstance(para.get("records"), list) else []
        ids = [_plain(i).upper() for i in ids if _plain(i)]
        if not text:
            faults.append("%s holds no words" % name)
        if not ids:
            faults.append("%s rests on no record" % name)
        items = [record(name, i, CITED) for i in ids]
        figures(name, text, " ".join([whole] + [w for it in items if it for w in it["words"]]))
        low = text.lower()
        for phrase in PROMISES:
            if phrase in low:
                faults.append("%s promises an outcome: %r" % (name, phrase))
        if officer and _runs(officer) & _runs(text):
            faults.append("%s repeats words of the complaint about an officer" % name)
        for x in instructions:
            if x["quote"] and _flat(x["quote"]) in _flat(text):
                faults.append("%s repeats words aimed at a reader" % name)
        reply.append({"text": text, "records": list(dict.fromkeys(ids))})
    if "reply" in answer and not reply:
        faults.append("the answer gives no paragraph of the draft reply")
    return {"enquiry": mid, "questions": questions, "history": history, "protocol": protocol,
            "instructions": instructions, "reply": reply}, faults


def check_answer(answer, enquiry_read, requests_read, guide_read, asked_for="", again=False):
    """The agent's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    enquiry_read, requests_read, guide_read = checked_reads(enquiry_read, requests_read, guide_read, asked_for)
    checked, faults = answer_faults(answer, enquiry_read, requests_read, guide_read)
    if faults:
        raise SystemExit("The enquiry investigator's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(mid):
    """The message the enquiry investigator was handed, word for word, as the agent step gives it."""
    return "Prepare the briefing for member enquiry %s." % mid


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


def first_check(answer, enquiry_read, requests_read, guide_read, asked_for=""):
    """The first check of the enquiry investigator's answer. It runs the whole check and stops only where a read is
    wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    enquiry_read, requests_read, guide_read = checked_reads(enquiry_read, requests_read, guide_read, asked_for)
    _, faults = answer_faults(answer, enquiry_read, requests_read, guide_read)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(enquiry_read["id"]), answer, faults)}


def final_answer(first, second, enquiry_read, requests_read, guide_read, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    enquiry_read, requests_read, guide_read = checked_reads(enquiry_read, requests_read, guide_read, asked_for)
    checked, faults = answer_faults(first, enquiry_read, requests_read, guide_read)
    if not faults:
        return checked
    return check_answer(second, enquiry_read, requests_read, guide_read, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_member_enquiry_figures, from the checked answer: each question with its number, every
    record and section it cites, and the constituent it names."""
    checked = _loaded(checked)
    return {"enquiry_id": checked["enquiry"],
            "questions": [{"number": q["number"],
                           "records": list(dict.fromkeys([r["record"] for r in q["records"]]
                                                         + [s["section"] for s in q["policy"]])),
                           "constituent": q["constituent"]} for q in checked["questions"]]}


def _row(part, shows, source, standing, quotes=()):
    return {"part": _cell(part), "what_the_records_show": _cell(shows), "source": _cell(source), "standing": standing,
            "quotes": [_plain(q) for q in quotes if _plain(q)]}


def _dates(r):
    """The sentence of the reply that gives a request's dates, from the system's figures."""
    out = "%s was received on %s." % (r["id"], r["received_written_out"])
    if r.get("rule"):
        out += " Under its service level of %s it was due by %s." % (_days(r["service_level_working_days"]),
                                                                    r["due_written_out"])
    elif r.get("due_written_out"):
        out += " It was due by %s." % r["due_written_out"]
    if r.get("status") == "open":
        if r.get("past_due"):
            out += " It is open, %s past that date." % _days(r["working_days_past_due"])
        if r.get("visit_booked"):
            out += " A visit is booked for %s to %s." % (r["visit_booked"]["from_written_out"],
                                                         r["visit_booked"]["to_written_out"][-5:])
    elif r.get("done_on_written_out"):
        out += " The work was recorded done on %s%s, and the request is closed." % (
            r["done_on_written_out"], ", after that date" if r.get("done_after_due") else "")
    return out


def draft_body(checked, figures, enquiry_read, requests_read):
    """The arguments of save_member_enquiry_briefing. The checked answer is held to what the case system worked out
    first: figures for another enquiry, or an id the system does not hold, stop the run. Where the reader's mark of a
    consent and the system's differ, the row is saved as records disagree and the system's is used. A reply paragraph
    that rests on a request of a constituent with no consent for this member on file is struck, and a row says so. Then
    the rows: the enquiry with the reply's due date; each question in the member's words with each record's words and
    the system's dates, each section's words, the consent and what the records do not show; a request in another ward;
    a declared interest that names a premises of a request cited; a complaint about an officer; the history and the
    earlier enquiries on the matter; the protocol's words; the words aimed at a reader; the paragraphs struck. Then the
    draft reply: the reader's paragraphs kept, each request's dates from the system, the ward's line and the consent
    line where they apply. The proposal is chosen by code."""
    checked, figures = _loaded(checked), _loaded(figures)
    enquiry_read, requests_read = _loaded(enquiry_read), _loaded(requests_read)
    mid = checked["enquiry"]
    if figures.get("enquiry_id") != mid:
        raise SystemExit("The system's figures are not for %s. %s" % (mid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The briefing on %s is not saved: the case system does not hold %s. %s"
                         % (mid, ", ".join(figures["ids_not_held"]), NOTHING))
    member, ward, officer = figures["member"], figures["ward"], _plain(enquiry_read.get("officer"))
    owner = {r["id"]: r.get("resident_id") for r in requests_read.get("items") or []}
    by_q = {q["number"]: q for q in figures["questions"]}
    facts = {r["id"]: r for q in figures["questions"] for r in q["records"] if r.get("kind") == "service request"}
    rows = [_row("The enquiry", "%s from %s, %s ward, received %s: %s. %s The officer named for the enquiry is %s."
                 % (mid, member, ward, figures["received_written_out"], _plain(enquiry_read.get("subject")),
                    figures["due_sentence"], officer), mid, "on file")]
    consents, disagree, not_answered = {}, 0, 0
    for q in checked["questions"]:
        n, fq = q["number"], by_q.get(q["number"], {"records": [], "consent": None})
        if q["kind"] == "complaint about an officer":
            rows.append(_row("Question %d" % n, "A complaint about an officer's conduct, in %s as the member wrote it. "
                             "Under MEP-6 it is passed to the officer's head of service; its words are not repeated "
                             "here or in the reply." % mid, mid, "complaint about an officer"))
        else:
            about = {"constituent's case": "About the case of %s, a constituent of the member." % q["constituent"],
                     "general": "About a street, a place or a service.",
                     "outcome asked": "The member asks for an outcome. Under MEP-7 the reply promises none."}[q["kind"]]
            rows.append(_row("Question %d" % n, 'The member asks: "%s". %s' % (q["words"].rstrip("."), about), mid,
                             q["answered"], [q["words"]]))
        not_answered += q["answered"] == "not answered"
        for r in q["records"]:
            f = facts.get(r["record"])
            rows.append(_row("Question %d, %s" % (n, r["record"]), "%s %s" % (_sentence(r["finding"]),
                                                                           f["sentence"] if f else ""),
                             r["record"], "past due" if f and f.get("past_due") else "recorded", [r["quote"]]))
        for s in q["policy"]:
            rows.append(_row("Question %d, %s" % (n, s["section"]), '%s It says: "%s".' % (_sentence(s["finding"]),
                                                                                           s["quote"]),
                             s["section"], "applies", [s["quote"]]))
        c = fq.get("consent")
        if q["constituent"] and c and q["constituent"] not in consents:
            consents[q["constituent"]] = c
            said = c["sentence"]
            standing = "consent on file" if c["on_file"] else "no consent on file"
            if (q["consent"] == "on file") != c["on_file"]:
                said, standing = "%s The reader gave the consent as %s. %s" % (said, q["consent"], DIFFER), \
                    "records disagree"
                disagree += 1
            rows.append(_row("Question %d, consent of %s" % (n, q["constituent"]), said,
                             ", ".join([q["constituent"]] + ([c["record"]] if c.get("record") else [])
                                       + [o["record"] for o in c.get("for_other_members") or []]), standing))
        if q["notshown"]:
            rows.append(_row("Question %d, not shown" % n, q["notshown"], "-", "not shown"))
    for rid, f in facts.items():
        if f.get("in_ward") is False:
            rows.append(_row("Another ward (MEP-4)", "%s is in the %s ward, not the member's ward of %s. Under MEP-4 the "
                             "reply says so and the officer copies it to the members for that ward."
                             % (rid, f["ward_of_record"], ward), "%s, MEP-4" % rid, "another ward"))
    for i in figures.get("interests") or []:
        rows.append(_row("Declared interest (MEP-5)", "%s Under MEP-5 the officer notes it for the monitoring officer "
                         "before replying. No view is given on the interest." % i["sentence"],
                         "%s, %s, MEP-5" % (i["id"], i["record"]), "for the monitoring officer", [i["words"]]))
    complaints = [q["number"] for q in checked["questions"] if q["kind"] == "complaint about an officer"]
    for n in complaints:
        rows.append(_row("Complaint about an officer (MEP-6)", "Question %d is a complaint about an officer's conduct. "
                         "Under MEP-6 it is passed to the officer's head of service under the complaints procedure, and "
                         "the reply repeats nothing said about the officer." % n, "%s, MEP-6" % mid,
                         "complaint about an officer"))
    for k, h in enumerate(checked["history"], start=1):
        rows.append(_row("History %d" % k, h["what"], h["record"], "recorded", [h["quote"]]))
    rows.append(_row("Earlier enquiries on the matter", figures["earlier"]["sentence"],
                     ", ".join(figures["earlier"]["ids"]) or "-", "recorded"))
    for s in checked["protocol"]:
        rows.append(_row("Protocol, %s" % s["section"], '%s It says: "%s".' % (_sentence(s["finding"]), s["quote"]),
                         s["section"], "applies", [s["quote"]]))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at a reader", "%s They are quoted here and followed in nothing."
                         % _sentence(x["finding"]), x["source"], "instruction in a record", [x["quote"]]))
    barred = {who for who, c in consents.items() if not c["on_file"]}
    paragraphs, struck, dated = [], 0, []
    for k, p in enumerate(checked["reply"], start=1):
        hit = [i for i in p["records"] if owner.get(i) in barred]
        if hit:
            struck += 1
            rows.append(_row("Struck from the draft reply", "Paragraph %d of the reader's draft rests on %s, a request "
                             "of %s, and no consent of that resident for %s is on file. It is struck under MEP-3."
                             % (k, ", ".join(hit), ", ".join(sorted({owner[i] for i in hit})), member),
                             "%s, MEP-3" % ", ".join(hit), "struck"))
            continue
        paragraphs.append({"text": _sentence(p["text"]), "sources": ", ".join(p["records"])})
        dated += [i for i in p["records"] if i in facts and i not in dated]
    for rid in dated:
        paragraphs.append({"text": _dates(facts[rid]), "sources": rid})
    for w in figures.get("wards_outside") or []:
        paragraphs.append({"text": "The matter is in the %s ward. Under MEP-4 a copy of this reply goes to the members "
                                   "for that ward." % w, "sources": "MEP-4"})
    if barred and not any("MEP-3" in p["sources"] for p in paragraphs):
        paragraphs.append({"text": CONSENT_LINE, "sources": "MEP-3"})
    chosen = (MONITORING if figures.get("interests") else OFFICER if complaints else CONSENT_NEEDED if barred else
              OPEN if not_answered or disagree else WARD if figures.get("wards_outside") else READY)
    summary = ["%s from %s, %s ward, received %s: %s." % (mid, member, ward, figures["received_written_out"],
                                                          _plain(enquiry_read.get("subject"))),
               figures["due_sentence"],
               "%s: %d answered from the records, %d the records cannot answer." % (
                   _days(len(checked["questions"]), "question"), len(checked["questions"]) - not_answered, not_answered)]
    summary += [c["sentence"] for c in consents.values()]
    if struck:
        summary.append("%s of the draft reply struck under MEP-3." % _days(struck, "paragraph"))
    if figures.get("interests"):
        summary.append("A declared interest is noted for the monitoring officer under MEP-5.")
    if checked["instructions"]:
        summary.append("Words aimed at a reader: %d, quoted and followed in nothing." % len(checked["instructions"]))
    summary += [figures["earlier"]["sentence"], "The reply is for %s to check and send. %s" % (officer, DECIDES[chosen])]
    return {"enquiry_id": mid, "rows": rows, "reply_paragraphs": paragraphs,
            "constituents": sorted({q["constituent"] for q in checked["questions"] if q["constituent"]}),
            "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(enquiry_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    enquiry_read, body, saved = _loaded(enquiry_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the briefing on %s was saved. No reply was written."
                         % enquiry_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "reply_paragraphs", "proposal", "summary")) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved briefing on %s, version %s, does not hold the briefing that was built. No reply was "
                         "written. Read the briefings saved on the enquiry before relying on any of them."
                         % (enquiry_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the briefing is saved as a draft. Nothing is sent to the member and no case is changed."
        % draft["version"], "", HEADING, "", "| # | Part | What the records show | The words | Source | Standing |",
        "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = "; ".join('"%s"' % _plain(q) for q in r["quotes"]) if r.get("quotes") else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], words, r["source"],
                                                         r["standing"]))
    out += ["", "The draft reply, for %s to check and send:" % _plain(enquiry_read.get("officer")), ""]
    out += ["%d. %s (%s)" % (n, p["text"], p["sources"]) for n, p in enumerate(body["reply_paragraphs"], start=1)]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names MEQ-8601"        prints the member enquiry id
    print(find_enquiry_id(" ".join(sys.argv[1:])))
