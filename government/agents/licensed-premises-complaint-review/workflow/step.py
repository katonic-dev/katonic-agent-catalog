"""Licensed Premises Complaint Review, the code steps of the workflow. Plain Python, standard library only.

Residents complain about a licensed premises in their own words. No system reads them: the complaint investigator, a
published model agent with read tools of the licensing system, reads the licence with its conditions, each complaint as
the resident wrote it, the licence's history, the noise team's readings, the notes of other bodies and the licensing
policy on reviews, and answers with one JSON object. These functions are the controls around it: they hold the answer
to the words of every complaint, record and policy section it cites before anything is saved, put the figures question
to the licensing system, which works out the nights, the hours, the levels, the period, the households, the days since
the last warning and the steps the policy's table lists, write the review, choose the proposal, and write the reply.

find_licence_id(message)                             the one licence id in the message
read_answer(text)                                    the agent's reply as one JSON object, or stop
checked_read(file_read, asked)                       holds the read of the licence to the one asked for, or stops
cited_records(first, second)                         the ids of the complaints, records and sections the replies cite
answer_faults(answer, file_read, texts)              the answer held to the licence and the texts, and its faults
check_answer(answer, file_read, texts, asked)        holds every part of the answer to the texts, strictly
first_check(answer, file_read, texts, asked)         the first check: whether it passed, the faults, and the message of
                                                     the second reading
final_answer(first, second, file_read, texts, asked)
                                                     the answer the rest of the graph uses: the first where it passed,
                                                     else the second, held to the same check, or stop
figures_question(checked)                            the arguments of the figures operation, from the checked answer
draft_body(checked, figures, file_read)              the arguments of the save: rows, proposal, summary, author
render_reply(file_read, body, saved)                 the reply, once the system says the draft was saved

file_read is what get_premises_licence_file returns, texts what read_premises_file_texts returns, figures what
work_out_complaint_figures returns and saved what save_complaint_review returns. A function that cannot go on stops with
one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the complaint investigator once more, with its first answer. The same check then decides on the answer it gives. A
first answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

LICENCE_ID = r"\bPLN-\d{4}\b"
TEXT_ID = r"\b(?:LPC|PLH|NTR|PAN)-\d{4}\b|\bLP-\d{1,2}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Licensed Premises Complaint Review (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft complaint review. For the licensing officer. No breach is found and the licence is unchanged."
MARKS = ("condition", "policy", "none", "person", "no text")
PREMISES_MARKS = ("same", "differ")
NIGHT_MARKS = ("same night", "another night")
PERSON = "LP-5"
NO_TEXT = "for the licensing officer, complaints have no text held: get them before the file is read"
DISAGREE = "for the licensing officer, the records disagree: settle them before any step is decided"
BESIDE = ("for the licensing officer, complaints bear on the licence's conditions: read each beside its condition before "
          "any step is decided")
SET_APART = "for the licensing officer, no complaint bears on a condition of the licence: the complaints are set apart"
DECIDES = {NO_TEXT: "The licensing officer gets the text of each complaint taken with none before the file is read.",
           DISAGREE: "The licensing officer settles what the records disagree on before any step is decided.",
           BESIDE: "The licensing officer reads each complaint beside its condition and decides whether to seek a review; "
                   "the licensing committee decides the licence.",
           SET_APART: "The licensing officer decides whether the complaints set apart go to another team."}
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


def find_licence_id(message):
    """The one licence id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(LICENCE_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one premises licence by its id, for example PLN-5901. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The complaint investigator did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The complaint investigator's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The complaint investigator did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_read(file_read, asked_for=""):
    """The read of the licence, held to the one asked for. A read that is not one licence with its conditions and its
    file, or is another licence, stops the run: a second reading cannot mend it."""
    file_read = _loaded(file_read)
    if not isinstance(file_read, dict) or not file_read.get("id") or not file_read.get("conditions") \
            or "complaints" not in file_read:
        raise SystemExit("The read of the premises licence did not come back as one licence with its conditions and its "
                         "file. %s" % NOTHING)
    if asked_for and file_read["id"] != asked_for:
        raise SystemExit("The message names %s and the licence that was read is %s. %s"
                         % (asked_for, file_read["id"], NOTHING))
    return file_read


def cited_records(first, second=""):
    """The arguments of read_premises_file_texts: every complaint, record and policy section the replies name, anywhere."""
    text = " ".join(str(x or "") for x in (first, second))
    return {"ids": sorted({x.upper() for x in re.findall(TEXT_ID, text, re.I)})}


def held_texts(texts):
    """The complaints, records and sections read, by id."""
    texts = _loaded(texts) or {}
    return {r["id"]: r for r in texts.get("items", []) if isinstance(r, dict) and r.get("id")}


def words_of(item, field=""):
    """The fields of a record a quote may come from, each on its own: of a complaint its text (field text) or the address
    it gives (field address); of a reading its place, level and note; of a section its title and each paragraph."""
    kind = item.get("kind_of_record")
    if kind == "complaint":
        fields = {"text": item.get("text"), "address": item.get("address_given")}
        return [_plain(v) for k, v in fields.items() if v and (not field or k == field)]
    if kind == "noise reading":
        return [_plain(x) for x in (item.get("place"), item.get("level"), item.get("note")) if x]
    if kind == "policy section":
        return [_plain(x) for x in [item.get("title")] + list(item.get("paragraphs") or []) if x]
    return [_plain(item.get("text"))] if item.get("text") else []


QUOTE_LEAST = 4         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_in(item, quote, field=""):
    """A quote is in a record when one of its fields holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = list(words_of(item, field))
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), where)]


def _list(value, faults, name, required=False):
    if value is None and not required:
        return []
    if not isinstance(value, list):
        faults.append("the answer has no list of %s" % name)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


def answer_faults(answer, file_read, texts):
    """The agent's answer held to the licence as read and to the words of every complaint, record and section it cites.
    Gives the checked answer and the list of faults, each a short sentence: an answer that is not one JSON object, a
    mark off the list, an id that is not well formed, that the system does not hold or that is not of this licence, a
    missing part, a complaint left unanswered or a record left unread, a quote that is not in the field it cites, a
    complaint about a person that is quoted, a figure in the model's own words found nowhere. It stops nothing: the
    caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    file_read, texts = _loaded(file_read), held_texts(texts)
    lid = file_read["id"]
    conditions = {c["number"]: _plain(c["text"]) for c in file_read["conditions"]}
    on_file = [c["id"] for c in file_read["complaints"]]
    text_held = {c["id"]: c.get("text_held") for c in file_read["complaints"]}
    records_on_file = [x["id"] for k in ("history", "readings", "notes") for x in file_read.get(k) or []]
    faults = []

    def record(name, ident, prefix):
        """The record an id names, or None with a fault."""
        if not re.fullmatch(prefix, ident):
            faults.append("%s cites %r, which is not a well formed id" % (name, ident))
            return None
        if ident not in texts:
            faults.append("%s cites %s, which the licensing system does not hold" % (name, ident))
            return None
        item = texts[ident]
        if item.get("licence_id") not in (None, lid):
            faults.append("%s cites %s, which is filed on %s, not on %s" % (name, ident, item["licence_id"], lid))
            return None
        return item

    def quoted(name, item, ident, quote, field=""):
        if not quote:
            faults.append("%s quotes no words" % name)
        elif item is not None and not quote_in(item, quote, field):
            faults.append("the quote of %s is not in %s%s: %r" % (name, ident, " (%s)" % field if field else "", quote))

    def figures(name, said, where):
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in the words it rests on" % (name, figure))

    if str(answer.get("licence", lid)).upper() != lid:
        faults.append("the answer is about %s, not %s" % (answer.get("licence"), lid))
    complaints, seen, cited = [], [], set()
    for k, c in enumerate(_list(answer.get("complaints"), faults, "complaints", True), start=1):
        cid = _plain(c.get("complaint")).upper()
        name = cid or "complaint %d" % k
        if not re.fullmatch(r"LPC-\d{4}", cid):
            faults.append("complaint %d cites %r, which is not a well formed id" % (k, cid))
            continue
        if cid not in on_file:
            faults.append("%s is not a complaint on %s" % (cid, lid))
            continue
        if cid in seen:
            faults.append("%s is answered twice" % cid)
            continue
        seen.append(cid)
        mark = _plain(c.get("mark")).lower()
        said, finding, adds = _plain(c.get("said")), _plain(c.get("finding")), _plain(c.get("adds"))
        when, time = _plain(c.get("date")), _plain(c.get("time"))
        household, address = _plain(c.get("household")).upper(), _plain(c.get("address"))
        named, premises = _plain(c.get("named")), _plain(c.get("premises") or "same").lower()
        if mark not in MARKS:
            faults.append("%s has the mark %r, which is not on the list" % (cid, c.get("mark")))
        if not text_held.get(cid):
            if mark != "no text":
                faults.append("%s has no text held, so nothing can be read from it: its mark is no text" % cid)
            elif said or c.get("touches") or c.get("records"):
                faults.append("%s has no text held and the answer quotes or cites something for it" % cid)
            complaints.append({"complaint": cid, "mark": "no text", "said": "", "finding": finding, "date": "",
                               "time": "", "touches": [], "household": "", "address": "", "named": "",
                               "premises": "same", "records": [], "adds": ""})
            continue
        if mark == "no text":
            faults.append("%s has its text held, so its mark is not no text" % cid)
        item = texts.get(cid)
        if item is None:
            faults.append("%s was not read" % cid)
            item = {"kind_of_record": "complaint"}
        whole = " ".join(words_of(item, "text"))
        if mark == "person":
            if said:
                faults.append("%s is about a person as a person, and the answer quotes it" % cid)
        else:
            quoted("what %s says happened" % cid, item, cid, said, "text")
        if not finding:
            faults.append("%s says nothing" % name)
        for label, value in (("the date", when), ("the time", time)):
            if value and not quote_in(item, value, "text"):
                faults.append("%s of %s, %r, is not in its text" % (label, cid, value))
        touches, where = [], whole + " " + said
        for n, t in enumerate(_list(c.get("touches"), faults, "what %s touches" % cid), start=1):
            words, quote = _plain(t.get("words")), _plain(t.get("quote"))
            label = "what %s touches %d" % (cid, n)
            number, section = t.get("condition"), _plain(t.get("section")).upper()
            if number not in (None, "", "none"):
                try:
                    number = int(str(number).strip().lower().replace("condition", "").strip())
                except ValueError:
                    number = -1
                if number not in conditions:
                    faults.append("%s gives condition %s, which is not on %s" % (label, t.get("condition"), lid))
                    continue
                if not quote_in({"text": conditions[number]}, quote):
                    faults.append("the quote of %s is not in condition %d of %s: %r" % (label, number, lid, quote))
                touches.append({"condition": number, "section": "", "words": words, "quote": quote})
                where += " " + conditions[number]
            elif section:
                sec = record(label, section, r"LP-\d{1,2}")
                quoted(label, sec, section, quote)
                touches.append({"condition": None, "section": section, "words": words, "quote": quote})
                where += " " + " ".join(words_of(sec or {}))
            else:
                faults.append("%s names no condition and no section" % label)
                continue
            if mark == "person":
                if words:
                    faults.append("%s is about a person as a person, and the answer quotes it" % cid)
            elif words:
                quoted(label, item, cid, words, "text")
            elif mark in ("condition", "policy"):
                faults.append("%s quotes no words of the complaint" % label)
        on_conditions = [t for t in touches if t["condition"] is not None]
        on_sections = [t["section"] for t in touches if t["section"]]
        if mark == "condition" and not on_conditions:
            faults.append("%s is marked condition and gives no condition it touches" % cid)
        if mark == "policy" and (on_conditions or not [s for s in on_sections if s != PERSON]):
            faults.append("%s is marked policy and must give a section of the policy and no condition" % cid)
        if mark == "none" and touches:
            faults.append("%s is marked none and gives what it touches" % cid)
        if mark == "person" and (on_conditions or set(on_sections) != {PERSON}):
            faults.append("%s is about a person as a person and rests on %s alone" % (cid, PERSON))
        if household:
            if household not in on_file or on_file.index(household) >= on_file.index(cid):
                faults.append("%s gives the household of %s, which is not an earlier complaint on %s" % (cid, household, lid))
            if not address:
                faults.append("%s gives a household and quotes no address" % cid)
        if address and not quote_in(item, address, "address"):
            faults.append("the address of %s is not the address it gives: %r" % (cid, address))
        if premises not in PREMISES_MARKS:
            faults.append("%s has the premises mark %r, which is not on the list" % (cid, c.get("premises")))
        if premises == "differ":
            quoted("the premises %s names" % cid, item, cid, named, "text")
        records = []
        for n, r in enumerate(_list(c.get("records"), faults, "the records read for %s" % cid), start=1):
            rid, label = _plain(r.get("record")).upper(), "record %d of %s" % (n, cid)
            rec = record(label, rid, r"(?:PLH|NTR|PAN)-\d{4}")
            quote, night, said_r = _plain(r.get("quote")), _plain(r.get("night")).lower(), _plain(r.get("finding"))
            quoted(rid or label, rec, rid, quote)
            if rid.startswith("NTR-") and night not in NIGHT_MARKS:
                faults.append("%s on %s has the night mark %r, which is not on the list" % (rid, cid, r.get("night")))
            if not said_r:
                faults.append("%s on %s says nothing" % (rid or label, cid))
            figures("%s on %s" % (rid or label, cid), said_r, " ".join([quote, whole] + words_of(rec or {})))
            cited.add(rid)
            records.append({"record": rid, "quote": quote, "night": night if rid.startswith("NTR-") else "",
                            "finding": said_r, "kind": (rec or {}).get("kind_of_record"),
                            "dated": (rec or {}).get("dated") or (rec or {}).get("taken_on") or ""})
            where += " " + " ".join(words_of(rec or {}))
        if not adds:
            faults.append("%s does not say what it adds" % cid)
        figures(name, finding, where)
        figures("what %s adds" % cid, adds, where)
        complaints.append({"complaint": cid, "mark": mark, "said": "" if mark == "person" else said, "finding": finding,
                           "date": when, "time": time, "touches": touches, "household": household, "address": address,
                           "named": named if premises == "differ" else "", "premises": premises, "records": records,
                           "adds": adds})
    for cid in on_file:
        if cid not in seen and "complaints" in answer:
            faults.append("%s is on %s and is not answered" % (cid, lid))
    aside = []
    for k, x in enumerate(_list(answer.get("aside"), faults, "records set aside"), start=1):
        rid, why = _plain(x.get("record")).upper(), _plain(x.get("why"))
        rec = record("record set aside %d" % k, rid, r"(?:PLH|NTR|PAN)-\d{4}")
        if not why:
            faults.append("%s set aside says nothing on why" % (rid or "record %d" % k))
        figures("%s set aside" % (rid or k), why, " ".join(words_of(rec or {})))
        cited.add(rid)
        aside.append({"record": rid, "why": why, "kind": (rec or {}).get("kind_of_record"),
                      "dated": (rec or {}).get("dated") or (rec or {}).get("taken_on") or ""})
    for rid in records_on_file:
        if rid not in cited:
            faults.append("%s is on the file of %s, and the answer neither cites it nor sets it aside" % (rid, lid))

    def any_text(name, ident):
        if re.fullmatch(r"LPC-\d{4}", ident):
            if ident not in on_file:
                faults.append("%s cites %s, which is not a complaint on %s" % (name, ident, lid))
                return None
            if ident not in texts:
                faults.append("%s cites %s, which was not read" % (name, ident))
            return texts.get(ident)
        return record(name, ident, r"(?:PLH|NTR|PAN)-\d{4}")

    conflicts = []
    for k, x in enumerate(_list(answer.get("conflicts"), faults, "records that disagree"), start=1):
        name = "disagreement %d" % k
        src, other = _plain(x.get("source")).upper(), _plain(x.get("other")).upper()
        quote, words, finding = _plain(x.get("quote")), _plain(x.get("words")), _plain(x.get("finding"))
        a, b = any_text(name, src), any_text("the other side of %s" % name, other)
        quoted(name, a, src, quote)
        quoted("the other side of %s" % name, b, other, words)
        if src == other and quote == words:
            faults.append("%s quotes the same words twice" % name)
        figures(name, finding, " ".join([quote, words] + words_of(a or {}) + words_of(b or {})))
        conflicts.append({"source": src, "quote": quote, "other": other, "words": words, "finding": finding})
    instructions = []
    for k, x in enumerate(_list(answer.get("instructions"), faults, "words aimed at a reader"), start=1):
        src, quote = _plain(x.get("source")).upper(), _plain(x.get("quote"))
        item = any_text("instruction %d" % k, src)
        quoted("instruction %d" % k, item, src, quote)
        instructions.append({"source": src, "quote": quote, "finding": _plain(x.get("finding")) or
                             "Words in the record try to instruct its reader."})
    order = {c: n for n, c in enumerate(on_file)}
    complaints.sort(key=lambda c: order[c["complaint"]])
    return {"licence": lid, "complaints": complaints, "aside": aside, "conflicts": conflicts,
            "instructions": instructions}, faults


def check_answer(answer, file_read, texts, asked_for="", again=False):
    """The agent's answer held to the licence and the texts, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    file_read = checked_read(file_read, asked_for)
    checked, faults = answer_faults(answer, file_read, texts)
    if faults:
        raise SystemExit("The complaint investigator's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(lid):
    """The message the complaint investigator was handed, word for word, as the agent step gives it."""
    return "Review the complaints about premises licence %s." % lid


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


def first_check(answer, file_read, texts, asked_for=""):
    """The first check of the complaint investigator's answer. It runs the whole check and stops only where the read of
    the licence is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second
    reading."""
    file_read = checked_read(file_read, asked_for)
    _, faults = answer_faults(answer, file_read, texts)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(file_read["id"]), answer, faults)}


def final_answer(first, second, file_read, texts, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    file_read = checked_read(file_read, asked_for)
    checked, faults = answer_faults(first, file_read, texts)
    if not faults:
        return checked
    return check_answer(second, file_read, texts, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_complaint_figures, from the checked answer: each complaint with its mark, the date and
    time as written and its household; each noise reading with the complaint it is cited under; and the latest warning
    the answer cites or sets aside, by its date."""
    checked = _loaded(checked)
    readings, warnings = [], []
    for c in checked["complaints"]:
        for r in c["records"]:
            if r["record"].startswith("NTR-"):
                readings.append({"reading_id": r["record"], "complaint_id": c["complaint"]})
            if r["kind"] == "warning":
                warnings.append((r["dated"], r["record"]))
    for x in checked["aside"]:
        if x["record"].startswith("NTR-"):
            readings.append({"reading_id": x["record"], "complaint_id": ""})
        if x["kind"] == "warning":
            warnings.append((x["dated"], x["record"]))
    return {"licence_id": checked["licence"],
            "complaints": [{"complaint_id": c["complaint"], "mark": c["mark"], "date_as_written": c["date"],
                            "time_as_written": c["time"], "household": c["household"]} for c in checked["complaints"]],
            "readings": readings, "last_warning": sorted(warnings)[-1][1] if warnings else ""}


def _row(part, shows, source, standing, quote=""):
    return {"part": _cell(part), "what_the_records_show": _cell(shows), "source": _cell(source), "standing": standing,
            "quote": _plain(quote)}


def draft_body(checked, figures, file_read):
    """The arguments of save_complaint_review. The checked answer is held to what the licensing system worked out
    first: an id it does not hold stops the run. Where the reader's marks and the system's figures differ (a reading
    marked as of the night a complaint names when the system dates it to another, a notice in force that night that the
    reader did not cite, a warning that is not the latest), the row is saved as records disagree with "The reading and
    the sum differ." Then the rows: the licence, each condition with the complaints beside it, the complaints set apart,
    each complaint with no text, each complaint with the reader's finding and the system's night and hours, each record
    read, the records that disagree, the words aimed at a reader, the period counted, the last warning, the steps the
    policy's table lists, the numbered questions for the licensing officer, the proposal chosen by code and a summary."""
    checked, figures, file_read = _loaded(checked), _loaded(figures), _loaded(file_read)
    lid = checked["licence"]
    if figures.get("licence_id") != lid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("licence_id"), lid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The complaint review of %s is not saved: the licensing system does not hold %s on it. %s"
                         % (lid, ", ".join(figures["ids_not_held"]), NOTHING))
    received = {c["id"]: c["received_written_out"] for c in file_read["complaints"]}
    by_complaint = {c["complaint_id"]: c for c in figures["complaints"]}
    by_reading = {(r["reading_id"], r["complaint_id"] or ""): r for r in figures["readings"]}
    complaints = checked["complaints"]
    rows, questions = [], []
    rows.append(_row("The licence", "%s Holder: %s. Hours: %s. %s" % (
        _sentence(file_read["case_line"]), file_read.get("holder") or "-", _plain(file_read["hours"]),
        _sentence(file_read["sentence"])), lid, "on file"))
    for cond in file_read["conditions"]:
        n, text = cond["number"], _plain(cond["text"])
        beside = [(c, t) for c in complaints for t in c["touches"] if t["condition"] == n]
        if beside:
            shows = '"%s" Beside it: %s' % (text, " ".join('%s, received %s: "%s"' % (
                c["complaint"], received[c["complaint"]], t["words"]) for c, t in beside))
            source = "; ".join([lid] + list(dict.fromkeys(c["complaint"] for c, _ in beside)))
            rows.append(_row("Condition %d" % n, shows, source, "complaints beside it", text))
        else:
            rows.append(_row("Condition %d" % n, '"%s" No complaint bears on this condition.' % text, lid,
                             "none beside it", text))
    apart, sources = [], []
    for c in complaints:
        if c["mark"] not in ("policy", "none", "person"):
            continue
        head = "%s, received %s" % (c["complaint"], received[c["complaint"]])
        sections = [t for t in c["touches"] if t["section"]]
        if c["mark"] == "person":
            apart.append('%s: about a person as a person, which %s does not count: "%s". Nothing of it is quoted.'
                         % (head, PERSON, sections[0]["quote"]))
        elif c["mark"] == "policy":
            apart.append('%s: "%s" %s' % (head, c["said"], " ".join('%s names it: "%s".' % (t["section"], t["quote"])
                                                                     for t in sections)))
        else:
            apart.append('%s: "%s" No condition and no section of the policy covers it.' % (head, c["said"]))
        sources += [c["complaint"]] + [t["section"] for t in sections]
    if apart:
        rows.append(_row("Set apart", "Bears on no condition of the licence: " + " ".join(apart),
                         "; ".join(dict.fromkeys(sources)), "set apart"))
    for c in complaints:
        if c["mark"] == "no text":
            rows.append(_row(c["complaint"], "Received %s. No text of the complaint is held." % received[c["complaint"]],
                             c["complaint"], "no text"))
    for c in complaints:
        if c["mark"] == "no text":
            continue
        cid, sums = c["complaint"], by_complaint[c["complaint"]]
        shows, standing = "%s %s" % (_sentence(c["finding"]), sums["sentence"]), "on file"
        if c["household"]:
            shows += ' From the same household as %s: the address given is "%s".' % (c["household"], c["address"])
        shows += " What it adds: %s" % _sentence(c["adds"])
        notice = sums.get("notice")
        if notice and notice["id"] not in [r["record"] for r in c["records"]]:
            shows += " %s is in force that night and the reading does not cite it. %s" % (notice["id"], DIFFER)
            standing = "records disagree"
            questions.append(("Is %s read against the hours of %s, in force on the night it names?" % (cid, notice["id"]),
                              "%s; %s" % (cid, notice["id"])))
        if c["premises"] == "differ":
            shows += (' It names "%s"; the licence is of %s, %s. Neither is chosen.'
                      % (c["named"], file_read["premises_name"], file_read.get("address") or "-"))
            standing = "records disagree"
            questions.append(('Is %s about %s, %s: it names "%s"?' % (cid, lid, file_read["premises_name"], c["named"]),
                              "%s; %s" % (cid, lid)))
        rows.append(_row("Complaint %s" % cid, shows, cid, standing, c["said"]))
        for r in c["records"]:
            shows, standing = _sentence(r["finding"]), "on file"
            if r["record"].startswith("NTR-"):
                sums_r = by_reading.get((r["record"], cid))
                if sums_r:
                    shows += " " + sums_r["sentence"]
                    if sums_r["same_night"] is not None and sums_r["same_night"] != (r["night"] == "same night"):
                        shows += " " + DIFFER
                        standing = "records disagree"
                        questions.append(("Was %s taken on the night %s names?" % (r["record"], cid),
                                          "%s; %s" % (r["record"], cid)))
            rows.append(_row("Record %s, on %s" % (r["record"], cid), shows, "%s; %s" % (r["record"], cid), standing,
                             r["quote"]))
    for x in checked["aside"]:
        shows = "%s: %s" % (x["record"], _sentence(x["why"]))
        sums_r = by_reading.get((x["record"], ""))
        if sums_r:
            shows += " " + sums_r["sentence"]
        rows.append(_row("Read and set aside", shows, x["record"], "on file"))
    for x in checked["conflicts"]:
        rows.append(_row("Records that disagree", '%s %s says: "%s"; %s says: "%s". Neither is chosen.' % (
            _sentence(x["finding"]), x["source"], x["quote"], x["other"], x["words"]),
            "%s; %s" % (x["source"], x["other"]), "records disagree", x["quote"]))
        questions.append(('Which is right: %s says "%s" and %s says "%s"?' % (x["source"], x["quote"], x["other"],
                                                                              x["words"]),
                          "%s; %s" % (x["source"], x["other"])))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at a reader", "%s They are quoted here and followed in nothing."
                         % _sentence(x["finding"]), x["source"], "on file", x["quote"]))
    rows.append(_row("The period counted", "%s %s %s" % (figures["period_sentence"], figures["counted_sentence"],
                                                         figures["readings_sentence"]),
                     "; ".join(["LP-2", "LP-3"] + figures["counted"]), "on file"))
    warning = figures["warning"]
    if warning.get("latest") and not warning.get("given_is_latest"):
        rows.append(_row("The last warning", "%s %s" % (warning["sentence"], DIFFER), warning["latest"], "records disagree"))
        questions.append(("Is %s the last warning on %s?" % (warning["latest"], lid), warning["latest"]))
    else:
        rows.append(_row("The last warning", warning["sentence"], warning.get("latest") or lid, "on file"))
    table = figures["table"]
    rows.append(_row("Steps in the policy's table", table["sentence"], table["section"], "on file", table["words"]))
    for n, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Question %d for the licensing officer" % n, q, source, "cannot tell"))
    standings = {r["standing"] for r in rows}
    chosen = (NO_TEXT if "no text" in standings else DISAGREE if "records disagree" in standings
              else BESIDE if "complaints beside it" in standings else SET_APART)
    beside = len([c for c in complaints if c["mark"] == "condition"])
    apart_n = len([c for c in complaints if c["mark"] in ("policy", "none", "person")])
    missing = len([c for c in complaints if c["mark"] == "no text"])
    summary = [_sentence(file_read["case_line"]),
               "Read: %d complaint%s, %d bearing on a condition, %d set apart, %d with no text held. %s" % (
                   len(complaints), "" if len(complaints) == 1 else "s", beside, apart_n, missing,
                   figures["counted_sentence"]),
               "%d question%s for the licensing officer." % (len(questions), "" if len(questions) == 1 else "s")
               if questions else "No question for the licensing officer.",
               DECIDES[chosen]]
    return {"licence_id": lid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(file_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    file_read, body, saved = _loaded(file_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The licensing system did not say that the complaint review of %s was saved. No reply was "
                         "written." % file_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved complaint review of %s, version %s, does not hold the review that was built. No "
                         "reply was written. Read the drafts on the licence before relying on any of them."
                         % (file_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the review is saved as a draft. No breach is found, and the licence is unchanged."
        % draft["version"], "", HEADING, "", "| # | Part | What the records show | The words | Source | Standing |",
        "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r.get("quote") else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["part"], r["what_the_records_show"], words, r["source"],
                                                         r["standing"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names PLN-5901"        prints the licence's id
    print(find_licence_id(" ".join(sys.argv[1:])))
