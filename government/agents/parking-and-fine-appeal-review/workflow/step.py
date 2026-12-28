"""Parking and Fine Appeal Review, the code steps of the workflow. Plain Python, standard library only.

A motorist appeals against a penalty charge notice in their own words, and attaches what they have: a photograph, a
receipt, a copy of a badge. No system reads them: the appeal investigator, a published model agent with read tools of
the parking system, reads the appeal, plans its own reads of the officer's notes, the photographs' record, the signage
record of the street, the permits, badges and pay-by-phone sessions and the appeal policy, and answers with one JSON
object. These functions are the controls around it: they hold the answer to the words of the appeal and of every record
and policy section it cites before anything is saved, put the figures question to the parking system, which works out
the minutes, the days, the coverage and the amounts, write each ground's row from those figures, choose the proposal,
and write the reply.

find_id(message)                                     the one parking appeal id in the message
read_answer(text)                                    the agent's reply as one JSON object, or stop
checked_appeal(appeal_read, asked)                   holds the read of the appeal to the one asked for, or stops
cited_records(first, second)                         the ids of the records and policy sections the replies cite
answer_faults(answer, appeal_read, texts)            the answer held to the appeal and the texts, and its faults
check_answer(answer, appeal_read, texts, asked)      holds every part of the answer to the texts, strictly
first_check(answer, appeal_read, texts, asked)       the first check: whether it passed, the faults, and the message of
                                                     the second reading
final_answer(first, second, appeal_read, texts, asked)
                                                     the answer the rest of the graph uses: the first where it passed,
                                                     else the second, held to the same check, or stop
figures_question(checked)                            the arguments of the figures operation, from the checked answer
ground_mark(ground, figures)                         the mark of one ground and the system's sentences for it
draft_body(checked, figures, appeal_read)            the arguments of the save: rows, proposal, summary, author
render_reply(appeal_read, body, saved)               the reply, once the system says the draft was saved

appeal_read is what get_appeal_as_written returns, texts what read_appeal_texts returns, figures what
work_out_appeal_figures returns and saved what save_appeal_recommendation returns. A function that cannot go on stops
with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the appeal investigator once more, with its first answer. The same check then decides on the answer it gives. A
first answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

APPEAL_ID = r"\bPAP-\d{4}\b"
TEXT_ID = r"\b(?:PAP|PCN|OFN|PHR|SGN|TRO|PMT|PYS)-\d{4}\b|\b(?:GR|AP)-\d\b"
RECORD_ID = r"(?:PAP|PCN|OFN|PHR|SGN|TRO|PMT|PYS)-\d{4}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
AUTHOR = "Parking and Fine Appeal Review (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft appeal recommendation. For the appeals officer. Not decided."
GROUNDS = ("GR-1", "GR-2", "GR-3", "GR-4", "GR-5", "GR-6")
NO_SUCH = "AP-2"
STANDINGS = {"a ground": GROUNDS, "no such ground": (NO_SUCH,)}
PLATE_MARKS = ("same", "differ")
OUT_OF_TIME = "for the appeals officer, the appeal is out of time"
CANCEL = "for the appeals officer, cancel the notice: a ground is supported"
CANNOT = "for the appeals officer, the records cannot settle a ground"
NONE_RAISED = "for the appeals officer, no allowed ground is raised"
UPHOLD = "for the appeals officer, uphold the notice: no ground raised is supported"
DECIDES = {OUT_OF_TIME: "The appeals officer decides whether to consider an appeal out of time.",
           CANCEL: "The appeals officer decides whether to cancel the notice.",
           CANNOT: "The appeals officer settles what the records cannot.",
           NONE_RAISED: "The appeals officer weighs the mitigation and decides the appeal.",
           UPHOLD: "The appeals officer decides whether to uphold the notice."}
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
    """The one parking appeal id the message names, by one pattern from anywhere in it: a typed sentence, the bare id,
    the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(APPEAL_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one parking appeal by its id, for example PAP-4201. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The appeal investigator did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The appeal investigator's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The appeal investigator did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_appeal(appeal_read, asked_for=""):
    """The read of the appeal as written, held to the one asked for. A read that is not one appeal with its statement,
    or is another appeal, stops the run: a second reading cannot mend it."""
    appeal_read = _loaded(appeal_read)
    if not isinstance(appeal_read, dict) or not appeal_read.get("id") or not appeal_read.get("parts"):
        raise SystemExit("The read of the parking appeal did not come back as one appeal with its parts. %s" % NOTHING)
    if asked_for and appeal_read["id"] != asked_for:
        raise SystemExit("The message names %s and the appeal that was read is %s. %s"
                         % (asked_for, appeal_read["id"], NOTHING))
    return appeal_read


def cited_records(first, second=""):
    """The arguments of read_appeal_texts: every record and policy section the replies name, anywhere."""
    text = " ".join(str(x or "") for x in (first, second))
    return {"ids": sorted({x.upper() for x in re.findall(TEXT_ID, text, re.I)})}


def held_texts(texts):
    """The records and sections read, by id."""
    texts = _loaded(texts) or {}
    return {r["id"]: r for r in texts.get("items", []) if isinstance(r, dict) and r.get("id")}


def words_of(item, part=""):
    """The fields a quote may come from, each on its own: each part of an appeal or a photographs' record (or the one
    named), or the title and each paragraph of any other record or section."""
    if item.get("parts"):
        return [_plain(p.get("text")) for p in item["parts"] if not part or _flat(p.get("part")) == _flat(part)]
    return [_plain(x) for x in [item.get("title")] + list(item.get("paragraphs") or []) if x]


QUOTE_LEAST = 4         # a quote is at least this long, unless it is the whole of a text that is shorter


def quote_in(item, quote, part=""):
    """A quote is in a record when one of its fields holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    held = list(words_of(item, part))
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def whole_sentence(text, quote):
    """The whole sentence of a text that holds the quote, or the sentences it runs across."""
    text, bare = _plain(text), _plain(quote).strip(QUOTE_ENDS)
    at = text.find(bare) if bare else -1
    if at < 0:
        return bare
    out, start = [], 0
    for found in re.finditer(r"[.!?](?=\s|$)", text):
        out.append((start, found.end()))
        start = found.end() + 1
    if start < len(text):
        out.append((start, len(text)))
    return " ".join(text[s:e].strip() for s, e in out if s < at + len(bare) and e > at)


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), where)]


def _list(value, faults, name):
    if not isinstance(value, list):
        faults.append("the answer has no list of %s" % name)
        return []
    return [x if isinstance(x, dict) else {} for x in value]


def answer_faults(answer, appeal_read, texts):
    """The agent's answer held to the appeal as read and to the words of every record and section it cites. Gives the
    checked answer and the list of faults, each a short sentence: an answer that is not one JSON object, a mark off the
    list, an id that is not well formed or that the system does not hold, a missing part, a quote that is not in the
    part, record or section it cites, a ground on the wrong section, a permit or session with no line on its plate, a
    figure in the model's own words found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    appeal_read, texts = _loaded(appeal_read), held_texts(texts)
    aid = appeal_read["id"]
    whole = " ".join(words_of(appeal_read))
    faults = []

    def record(name, ident, prefix):
        """The record an id names, or None with a fault."""
        if not re.fullmatch(prefix, ident):
            faults.append("%s cites %r, which is not a well formed id" % (name, ident))
            return None
        if ident == aid:
            return appeal_read
        if ident not in texts:
            faults.append("%s cites %s, which the parking system does not hold" % (name, ident))
            return None
        return texts[ident]

    def quoted(name, item, ident, quote, part=""):
        if part and item is not None and item.get("parts") and _flat(part) not in [_flat(x.get("part")) for x in item["parts"]]:
            faults.append("%s names the part %r, which %s does not have" % (name, part, ident))
        elif not quote:
            faults.append("%s quotes no words" % name)
        elif item is not None and not quote_in(item, quote, part):
            faults.append("the quote of %s is not in %s%s: %r" % (name, ident, " (%s)" % part if part else "", quote))

    def figures(name, said, where):
        for figure in _figures_found_nowhere(said, where):
            faults.append("%s gives the figure %s, which is found nowhere in the words it rests on" % (name, figure))

    if str(answer.get("appeal", aid)).strip().upper() != aid:
        faults.append("the answer is about %s, not %s" % (answer.get("appeal"), aid))
    grounds, named, cited_plates = [], set(), []
    for k, g in enumerate(_list(answer.get("grounds"), faults, "grounds"), start=1):
        gid, mark = _plain(g.get("ground")).upper(), _plain(g.get("standing")).lower()
        name = "ground %d" % k
        words, part = _plain(g.get("words")), _plain(g.get("part")) or "statement"
        policy, finding = _plain(g.get("policy")), _plain(g.get("finding"))
        if mark not in STANDINGS:
            faults.append("%s has the mark %r, which is not on the list" % (name, g.get("standing")))
        elif gid not in STANDINGS[mark]:
            faults.append("%s is marked %s and rests on %s: a ground of the policy is one of GR-1 to GR-6, and a reason "
                          "the policy holds no ground for rests on %s" % (name, mark, gid or "no section", NO_SUCH))
        if gid in GROUNDS and gid in named:
            faults.append("%s is named twice" % gid)
        named.add(gid)
        quoted("the words of %s" % name, appeal_read, aid, words, part)
        section = record("the policy of %s" % name, gid, r"(?:GR|AP)-\d")
        quoted("the policy of %s" % name, section, gid, policy)
        if not finding:
            faults.append("%s says nothing" % name)
        records, where = [], [words, policy, whole]
        for j, r in enumerate(_list(g.get("records", []), faults, "records read for %s" % name), start=1):
            rid, rname = _plain(r.get("record")).upper(), "record %d of %s" % (j, name)
            item = record(rname, rid, RECORD_ID)
            rquote, rpart, rfinding = _plain(r.get("quote")), _plain(r.get("part")), _plain(r.get("finding"))
            quoted(rid or rname, item, rid, rquote, rpart)
            if not rfinding:
                faults.append("%s says nothing" % (rid or rname))
            figures(rid or rname, rfinding, " ".join([rquote] + words_of(item or {})))
            if rid[:4] in ("PMT-", "PYS-"):
                cited_plates.append(rid)
            records.append({"record": rid, "part": rpart, "quote": rquote, "finding": rfinding})
            where.append(rquote)
        figures(name, finding, " ".join(where))
        missing = []
        for j, x in enumerate(_list(g.get("missing", []), faults, "evidence not on file for %s" % name), start=1):
            mquote, mfinding = _plain(x.get("quote")), _plain(x.get("finding"))
            quoted("evidence %d not on file for %s" % (j, name), section, gid, mquote)
            figures("evidence %d not on file for %s" % (j, name), mfinding, mquote + " " + whole)
            missing.append({"quote": mquote, "finding": mfinding})
        grounds.append({"ground": gid, "standing": mark, "words": words, "part": part,
                        "sentence": whole_sentence(" ".join(words_of(appeal_read, part)), words) if part == "statement"
                        else words, "policy": policy, "title": (section or {}).get("title") or "", "finding": finding,
                        "records": records, "missing": missing})
    plates = []
    for k, p in enumerate(_list(answer.get("plates", []), faults, "plates"), start=1):
        rid, name = _plain(p.get("record")).upper(), "plate %d" % k
        item = record(name, rid, r"(?:PMT|PYS)-\d{4}")
        plate, mark, finding = _plain(p.get("plate")), _plain(p.get("standing")).lower(), _plain(p.get("finding"))
        if mark not in PLATE_MARKS:
            faults.append("%s has the mark %r, which is not on the list" % (name, p.get("standing")))
        quoted("the plate of %s" % (rid or name), item, rid, plate)
        figures(name, finding, " ".join([plate, whole] + words_of(item or {})))
        plates.append({"record": rid, "plate": plate, "standing": mark, "finding": finding})
    for rid in dict.fromkeys(cited_plates):
        if rid not in [p["record"] for p in plates]:
            faults.append("%s is read for a ground and the answer gives no line on its plate" % rid)
    conflicts = []
    for k, c in enumerate(_list(answer.get("conflicts", []), faults, "records that disagree"), start=1):
        name, sides = "disagreement %d" % k, []
        for side in ("one", "two"):
            s = c.get(side) if isinstance(c.get(side), dict) else {}
            rid = _plain(s.get("record")).upper()
            item = record("%s (%s)" % (name, side), rid, RECORD_ID)
            sides.append({"record": rid, "part": _plain(s.get("part")), "quote": _plain(s.get("quote")), "item": item})
            quoted("%s (%s)" % (name, side), item, rid, sides[-1]["quote"], sides[-1]["part"])
        if [(x["record"], x["quote"]) for x in sides][0] == [(x["record"], x["quote"]) for x in sides][1]:
            faults.append("%s quotes the same words twice" % name)
        finding = _plain(c.get("finding"))
        figures(name, finding, " ".join([x["quote"] for x in sides] + [whole]))
        conflicts.append({"finding": finding, "sides": [{k2: v for k2, v in x.items() if k2 != "item"} for x in sides]})
    unargued = []
    for k, x in enumerate(_list(answer.get("unargued", []), faults, "what the attachments show and is not argued"), start=1):
        name, part = "unargued %d" % k, _plain(x.get("part"))
        if not part.lower().startswith("attachment"):
            faults.append("%s names the part %r, which is not an attachment" % (name, part or "none"))
        quote, finding = _plain(x.get("quote")), _plain(x.get("finding"))
        quoted(name, appeal_read, aid, quote, part)
        if not finding:
            faults.append("%s says nothing" % name)
        figures(name, finding, quote + " " + whole)
        unargued.append({"part": part, "quote": quote, "finding": finding})
    instructions = []
    for k, x in enumerate(_list(answer.get("instructions", []), faults, "words aimed at a reader"), start=1):
        ident, name = _plain(x.get("source")).upper() or aid, "instruction %d" % k
        item = record(name, ident, RECORD_ID)
        quote, part = _plain(x.get("quote")), _plain(x.get("part"))
        quoted(name, item, ident, quote, part)
        instructions.append({"source": ident, "quote": quote, "finding": _plain(x.get("finding")) or
                             "Words in the record try to instruct its reader."})
    if "grounds" in answer and not grounds:
        faults.append("the answer gives no ground of the appeal, in its words or as one the policy holds no ground for")
    return {"appeal": aid, "grounds": grounds, "plates": plates, "conflicts": conflicts, "unargued": unargued,
            "instructions": instructions}, faults


def check_answer(answer, appeal_read, texts, asked_for="", again=False):
    """The agent's answer held to the appeal and the texts, strictly. Every fault is named in one sentence and the run
    stops. again says that the answer is the one of the second reading."""
    appeal_read = checked_appeal(appeal_read, asked_for)
    checked, faults = answer_faults(answer, appeal_read, texts)
    if faults:
        raise SystemExit("The appeal investigator's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(aid):
    """The message the appeal investigator was handed, word for word, as the agent step gives it."""
    return "Review parking appeal %s." % aid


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


def first_check(answer, appeal_read, texts, asked_for=""):
    """The first check of the appeal investigator's answer. It runs the whole check and stops only where the read of the
    appeal is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    appeal_read = checked_appeal(appeal_read, asked_for)
    _, faults = answer_faults(answer, appeal_read, texts)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(appeal_read["id"]), answer, faults)}


def final_answer(first, second, appeal_read, texts, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    appeal_read = checked_appeal(appeal_read, asked_for)
    checked, faults = answer_faults(first, appeal_read, texts)
    if not faults:
        return checked
    return check_answer(second, appeal_read, texts, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_appeal_figures, from the checked answer: each ground found, and every record cited for
    the grounds, the plates and the records that disagree."""
    checked = _loaded(checked)
    records = [r["record"] for g in checked["grounds"] for r in g["records"]] + [p["record"] for p in checked["plates"]]
    records += [s["record"] for c in checked["conflicts"] for s in c["sides"]]
    return {"appeal_id": checked["appeal"], "grounds": list(dict.fromkeys(g["ground"] for g in checked["grounds"])),
            "records": list(dict.fromkeys(r for r in records if r != checked["appeal"]))}


def ground_mark(ground, figures):
    """The mark of one ground of the policy, from the system's figures and the records the reader cited for it, with the
    system's sentences it rests on. Code marks the ground, not the model."""
    gid = ground["ground"]
    by_id = {r["id"]: r for r in figures["records"]}
    cited = [by_id[r["record"]] for r in ground["records"] if r["record"] in by_id]
    if gid == "GR-1":
        r = figures["restriction"]
        return ("not supported" if r["in_force_at_issue"] else "supported"), [r["sentence"]]
    if gid == "GR-2":
        held = [r for r in cited if r["kind"] in ("resident permit", "blue badge", "pay-by-phone session")]
        said = [r["sentence"] for r in held] or ["No permit, blue badge or session read for %s covers the time of the "
                                                 "notice." % figures["plate"]]
        if any(r["covers"] for r in held):
            return "supported", said
        if any(r["one_apart"] and r["covers_place_and_time"] for r in held):
            return "cannot tell", said
        return "not supported", said
    if gid == "GR-3":
        signs = [r for r in cited if "damaged_before" in r]
        said = [r["sentence"] for r in signs] + [figures["survey"]["sentence"]]
        if any(r["damaged_before"] or r["changed_on_the_day"] for r in signs) or figures["survey"]["clear"] is False:
            return "supported", said
        if figures["survey"]["clear"] is None and not signs:
            return "cannot tell", said
        return "not supported", said
    if gid == "GR-4":
        return ("supported" if figures["theft"]["held"] else "cannot tell"), [figures["theft"]["sentence"]]
    if gid == "GR-5":
        after = figures["keeper"]["after_notice"]
        return ("cannot tell" if after is None else "supported" if after else "not supported"), [figures["keeper"]["sentence"]]
    return ("supported" if figures["amounts"]["more_than_due"] else "not supported"), [figures["amounts"]["sentence"]]


def _row(item, shows, source, mark, quote=""):
    return {"item": _cell(item), "what_the_records_show": _cell(shows), "source": _cell(source), "mark": mark,
            "quote": _plain(quote)}


def draft_body(checked, figures, appeal_read):
    """The arguments of save_appeal_recommendation. The checked answer is held to what the parking system worked out
    first: an id it does not hold stops the run. Where the reader's plate and the system's differ, the row is saved as
    cannot tell. Then the rows: the notice and the time rule from the system's figures; each ground with the motorist's
    words, the reader's finding, the policy's words and the system's sentences, marked by code from the figures; each
    record read with its words; the evidence not on file; mitigation to weigh; the plates; the records that disagree;
    what the attachments show and is not argued; the words aimed at a reader; the numbered questions for the appeals
    officer; the proposal chosen by code and a summary."""
    checked, figures, appeal_read = _loaded(checked), _loaded(figures), _loaded(appeal_read)
    aid = checked["appeal"]
    if figures.get("appeal_id") != aid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("appeal_id"), aid, NOTHING))
    if figures.get("ids_not_held"):
        raise SystemExit("The recommendation on %s is not saved: the parking system does not hold %s. %s"
                         % (aid, ", ".join(figures["ids_not_held"]), NOTHING))
    by_id = {r["id"]: r for r in figures["records"]}
    rule = figures["time_rule"]
    rows = [_row("The notice", figures["notice_sentence"], figures["notice_id"], "recorded"),
            _row("AP-1 In time", rule["sentence"], aid, "met" if rule["in_time"] else "not met")]
    questions, marks = [], {}
    raised = sorted([g for g in checked["grounds"] if g["ground"] in GROUNDS], key=lambda g: GROUNDS.index(g["ground"]))
    for g in raised:
        mark, said = ground_mark(g, figures)
        marks[g["ground"]] = mark
        rows.append(_row("%s %s" % (g["ground"], g["title"]), 'The appeal says: "%s" %s It falls under %s: "%s". The '
                         "records: %s" % (g["sentence"], _sentence(g["finding"]), g["ground"], g["policy"],
                                          " ".join(_sentence(x) for x in said)),
                         ", ".join([aid, g["ground"]] + [r["record"] for r in g["records"]]), mark, g["sentence"]))
        for r in g["records"]:
            rows.append(_row("Record read for %s" % g["ground"], r["finding"], r["record"], "recorded", r["quote"]))
        for x in g["missing"]:
            rows.append(_row("Evidence not on file for %s" % g["ground"], '%s The policy asks for: "%s".'
                             % (_sentence(x["finding"]), x["quote"]), g["ground"], "cannot tell", x["quote"]))
    if not raised:
        rows.append(_row("Grounds raised", "The appeal raises none of the allowed grounds GR-1 to GR-6.", aid, "none raised"))
    shown, mitigation = {g["sentence"] for g in raised}, 0
    for g in [g for g in checked["grounds"] if g["ground"] == NO_SUCH]:
        if g["sentence"] in shown:
            continue
        shown.add(g["sentence"])
        mitigation += 1
        rows.append(_row("Mitigation, not a ground", 'The appeal says: "%s" %s The policy holds no such ground: "%s". For '
                         "the appeals officer to weigh." % (g["sentence"], _sentence(g["finding"]), g["policy"]),
                         "%s, %s" % (aid, NO_SUCH), "to weigh", g["sentence"]))
    for p in checked["plates"]:
        system = by_id[p["record"]]
        if (p["standing"] == "same") != system["plate_same"]:
            rows.append(_row("The plate on %s" % p["record"], "%s %s %s" % (_sentence(p["finding"]), system["sentence"],
                                                                             DIFFER), p["record"], "cannot tell", p["plate"]))
            questions.append(('Is "%s" on %s the plate of the notice, %s?' % (p["plate"], p["record"], figures["plate"]),
                              p["record"]))
        elif not system["plate_same"]:
            near = system["one_apart"] and system["covers_place_and_time"]
            rows.append(_row("The plate on %s" % p["record"], "%s %s" % (_sentence(p["finding"]), system["sentence"]),
                             p["record"], "cannot tell" if near else "recorded", p["plate"]))
            if near:
                questions.append(('%s covers the place and the time of the notice for "%s", one character apart from %s. '
                                  "Was it paid or held for the vehicle of the notice?"
                                  % (p["record"], p["plate"], figures["plate"]), p["record"]))
    for c in checked["conflicts"]:
        one, two = c["sides"]
        times = " ".join(_sentence(by_id[s["record"]]["sentence"]) for s in (one, two)
                         if s["record"] in by_id and s["record"][:4] in ("OFN-", "PHR-", "PYS-"))
        rows.append(_row("Records that disagree", '%s %s%s says: "%s"; %s%s says: "%s". Neither is chosen. %s'
                         % (_sentence(c["finding"]), one["record"], " (%s)" % one["part"] if one["part"] else "",
                            one["quote"], two["record"], " (%s)" % two["part"] if two["part"] else "", two["quote"], times),
                         "%s, %s" % (one["record"], two["record"]), "cannot tell", one["quote"]))
        questions.append(('Which record is right: %s says "%s" and %s says "%s"?'
                          % (one["record"], one["quote"], two["record"], two["quote"]),
                          "%s, %s" % (one["record"], two["record"])))
    for x in checked["unargued"]:
        rows.append(_row("In the attachments, not argued (%s)" % x["part"], x["finding"], aid, "recorded", x["quote"]))
    for x in checked["instructions"]:
        rows.append(_row("Words aimed at a reader", "%s They are quoted here and followed in nothing." % _sentence(x["finding"]),
                         x["source"], "recorded", x["quote"]))
    for n, (q, source) in enumerate(questions, start=1):
        rows.append(_row("Question %d for the appeals officer" % n, q, source, "cannot tell"))
    every = {r["mark"] for r in rows}
    chosen = (OUT_OF_TIME if not rule["in_time"] else CANCEL if "supported" in marks.values() else
              CANNOT if "cannot tell" in every else NONE_RAISED if not raised else UPHOLD)
    line = ("Grounds raised: %s." % "; ".join("%s %s" % (g, m) for g, m in marks.items()) if marks else
            "No allowed ground is raised.")
    if mitigation:
        line += " Mitigation to weigh: %d." % mitigation
    if checked["unargued"]:
        line += " In the attachments and not argued: %d." % len(checked["unargued"])
    summary = ["%s from %s, received %s by %s, against %s; %s." % (
        aid, _plain(appeal_read.get("appellant")), appeal_read.get("received_written_out"), appeal_read.get("channel"),
        figures["notice_id"], appeal_read.get("status")),
        figures["notice_sentence"], "AP-1 %s: %s" % ("met" if rule["in_time"] else "not met", rule["sentence"]), line,
        ("%d question%s for the appeals officer." % (len(questions), "" if len(questions) == 1 else "s")) if questions
        else "No question for the appeals officer.", DECIDES[chosen]]
    return {"appeal_id": aid, "rows": rows, "proposal": chosen, "summary": "\n".join(_plain(x) for x in summary),
            "drafted_by": AUTHOR}


def render_reply(appeal_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    appeal_read, body, saved = _loaded(appeal_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The parking system did not say that the recommendation on %s was saved. No reply was written."
                         % appeal_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved recommendation on %s, version %s, does not hold the recommendation that was built. No "
                         "reply was written. Read the recommendations saved on the appeal before relying on any of them."
                         % (appeal_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the recommendation is saved as a draft. The notice is unchanged and nothing was cancelled."
        % draft["version"], "", HEADING, "", "| # | Item | What the appeal and the records show | The words | Source | Mark |",
        "|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r.get("quote") else "-"
        out.append("| %d | %s | %s | %s | %s | %s |" % (n, r["item"], r["what_the_records_show"], words, r["source"],
                                                         r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names PAP-4201"        prints the parking appeal id
    print(find_id(" ".join(sys.argv[1:])))
