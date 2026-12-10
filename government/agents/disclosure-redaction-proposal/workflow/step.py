"""Disclosure Redaction Proposal, the code steps of the workflow. Plain Python, standard library only.

The run starts where Information Request Review stops: from the review saved on an information request, which puts some
records in scope and sets others aside. No system knows which words of those records are exempt: the redaction reader,
a published model agent with read tools of the case system, reads every page of the records in scope with the exemptions
section by section and the authority's redaction guidance, and proposes the passages to redact, each with the exact
words, its page and the section of the exemption it rests on. Its answer is one JSON object. These functions are the
controls around it: they hold the answer to the pages and the sections before anything is saved, put the passages to the
case system, which works out where each stands, the same words left unproposed elsewhere, the names it lists as
disclosed, what is already published and the counts, write one row for each passage from the system's answers, choose
the proposal, and write the reply.

find_request_id(message)                               the one information request id in the message
checked_review(reviews, asked)                         the latest saved review of the request, or stop: the review comes first
scope_records(reviews, asked)                          the records in the review's scope, for the read of their pages
read_answer(text)                                      the agent's reply as one JSON object, or stop
answer_faults(answer, review, pages, sections)         the answer held to the pages and the sections, and its faults
check_answer(answer, reviews, pages, sections, asked)  holds every part of the answer to the pages and the sections
first_check(answer, reviews, pages, sections, asked)   the first check: whether it passed, the faults, and the message of
                                                       the second reading
final_answer(first, second, reviews, pages, sections, asked)
                                                       the answer the rest of the graph uses: the first where it passed,
                                                       else the second, held to the same check, or stop
figures_question(checked)                              the arguments of the figures operation, from the checked answer
draft_body(checked, figures, reviews, pages, sections) the arguments of the save: rows, proposal, summary, author
render_reply(body, saved)                              the reply, once the system says the draft was saved

reviews is what list_information_request_reviews returns, pages what read_record_pages returns, sections what
get_exemption_sections returns, figures what work_out_redaction_figures returns and saved what save_redaction_draft
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the redaction reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

REQUEST_ID = r"\bFOI-\d{4}\b"
RECORD_ID = r"DOC-\d{4}"
SECTION_ID = r"EX-\d\(\d\)"
ROW_RECORD = r"(DOC-\d{4}), (.*)"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}(?:\(\d\))?"
FIGURE = r"\d+(?:[.,:]\d+)*"
IN_SCOPE = ("release", "may be exempt", "disagree", "rules silent")
FLAGGED = ("may be exempt", "disagree", "rules silent")
QUALIFIED = ("EX-2", "EX-3", "EX-4")
WHOLE = ("EX-3", "EX-5", "EX-6", "EX-7")
AUTHOR = "Disclosure Redaction Proposal (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft redaction proposal. For the information officer. Nothing is redacted or released."
PI_TEST = ("for the information officer, passages are marked under a qualified exemption: a public interest test is "
           "needed before release")
CHECK_EACH = "for the information officer, passages are marked for redaction: check each before release"
CLEAN = "for the information officer, nothing is marked: the records can be released as they are"
DIFFER = "The reading and the system differ:"
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where words were refused, read the page again with your tools and "
          "copy the words exactly as the page writes them, from one paragraph. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _sentence(text):
    text = _plain(text)
    return text if not text or text[-1:] in ".!?" else text + "."


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_request_id(message):
    """The one information request id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one information request by its id, for example FOI-6321. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_review(reviews, asked_for=""):
    """The latest review saved on the request, as the save of Information Request Review writes it: the records in scope
    (a record's own row marked release, may be exempt, disagree or rules silent), the records set aside, and the
    exemptions flagged on each record with their passage. No review, a read of another request, or a review that puts no
    record in scope stops the run: the review comes first."""
    reviews = _loaded(reviews)
    if not isinstance(reviews, dict) or "items" not in reviews:
        raise SystemExit("The read of the saved reviews did not come back as a list. %s" % NOTHING)
    fid = reviews.get("information_request_id") or asked_for
    if asked_for and fid != asked_for:
        raise SystemExit("The message names %s and the reviews read are of %s. %s" % (asked_for, fid, NOTHING))
    if not reviews["items"]:
        raise SystemExit("No review is saved on %s. The review comes first: run Information Request Review on %s, then "
                         "start this agent again. %s" % (fid, fid, NOTHING))
    latest = reviews["items"][-1]
    scope, aside, flagged = [], [], {}
    for row in latest.get("rows") or []:
        found = re.fullmatch(ROW_RECORD, _plain(row.get("record_or_point")))
        if not found:
            continue
        did, rest = found.group(1), found.group(2)
        if re.fullmatch(r"EX-\d", rest):
            if row.get("mark") in FLAGGED:
                flagged.setdefault(did, []).append(rest)
        elif rest.startswith("words aimed"):
            continue
        elif row.get("mark") in IN_SCOPE and did not in scope:
            scope.append(did)
        elif row.get("mark") == "set aside" and did not in aside:
            aside.append(did)
    if not scope:
        raise SystemExit("Version %s of the review of %s puts no record in scope, so there is nothing to read for "
                         "redaction. %s" % (latest.get("version"), fid, NOTHING))
    return {"request": fid, "version": latest.get("version"), "drafted_by": latest.get("drafted_by"),
            "in_scope": scope, "set_aside": aside, "flagged": flagged}


def scope_records(reviews, asked_for=""):
    """The arguments of read_record_pages: the records the latest review puts in scope."""
    return {"record_ids": checked_review(reviews, asked_for)["in_scope"]}


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The redaction reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The redaction reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The redaction reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def held_pages(pages):
    """The text of each page of the records read, by record id: a list, page 1 first."""
    pages = _loaded(pages) or {}
    return {r["id"]: [_plain_page(p) for p in r.get("pages") or []] for r in pages.get("items", [])
            if isinstance(r, dict) and r.get("id")}


def _plain_page(page):
    return "\n".join(_plain(x) for x in page.get("paragraphs") or [])


def held_sections(sections):
    """The sections of the exemptions, by id."""
    sections = _loaded(sections) or {}
    return {s["id"]: s for s in sections.get("items", []) if isinstance(s, dict) and s.get("id")}


def on_page(text, words):
    """Words are on a page when one paragraph of it holds them letter for letter, end marks stripped."""
    words = _bare(words)
    return bool(words) and "\n" not in words and words in text


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), where)]


def _page_number(value):
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def _place(name, item, review, texts, faults, words_needed=True):
    """The record, page and words of one item of the answer, held to the review's scope and the pages read. Gives the
    record id, the page number, the words and the page's text, or None for the text where a fault was found."""
    ident = _plain(item.get("document")).upper()
    page = _page_number(item.get("page"))
    words = _plain(item.get("words"))
    if not re.fullmatch(RECORD_ID, ident):
        faults.append("%s names %r, which is not a record id" % (name, item.get("document")))
        return ident, page, words, None
    if ident not in texts:
        faults.append("%s names %s, which %s" % (name, ident, "the review set aside: it is not read for redaction"
                                                 if ident in review["set_aside"] else
                                                 "is not in the scope of the saved review"))
        return ident, page, words, None
    if page is None or not 1 <= page <= len(texts[ident]):
        faults.append("%s names page %r of %s, which %s does not have" % (name, item.get("page"), ident, ident))
        return ident, page, words, None
    text = texts[ident][page - 1]
    if not words:
        if words_needed:
            faults.append("%s gives no words" % name)
        return ident, page, words, text
    if "..." in words or "…" in words:
        faults.append("the words of %s hold three dots: %r" % (name, words))
    elif not on_page(text, words):
        faults.append("the words of %s are not on page %d of %s: %r" % (name, page, ident, words))
    return ident, page, words, text


def _section(name, value, sections, faults):
    sid = _plain(value).upper()
    if not re.fullmatch(SECTION_ID, sid):
        faults.append("%s names %r, which is not a section of an exemption" % (name, value))
        return sid, None
    if sid not in sections:
        faults.append("%s names %s, which the system does not hold" % (name, sid))
        return sid, None
    return sid, sections[sid]


def answer_faults(answer, review, texts, sections):
    """The agent's answer held to the review, the pages and the sections. Gives the checked answer and the list of faults,
    each a short sentence: an answer that is not one JSON object, a record out of scope, a page or a section the system
    does not hold, words that are not on their page, a section's words not in the section, a missing part, a figure in the
    model's own words found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    fid = review["request"]
    faults = []
    if str(answer.get("request", fid)).upper() != fid:
        faults.append("the answer is about %s, not %s" % (answer.get("request"), fid))
    parts = {}
    for key, label in (("passages", "passages proposed"), ("left", "passages left"), ("people", "people not placed"),
                       ("instructions", "instructions in a document")):
        value = answer.get(key, None if key in ("passages", "left") else [])
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % label)
            value = []
        parts[key] = [x if isinstance(x, dict) else {} for x in value]
    passages, seen = [], set()
    for k, p in enumerate(parts["passages"], start=1):
        name = "passage %d" % k
        ident, page, words, text = _place(name, p, review, texts, faults)
        sid, section = _section(name, p.get("section"), sections, faults)
        exemption = section["exemption"] if section else ""
        if exemption in WHOLE:
            faults.append("%s rests on %s, which is about a whole record or the request, never a passage" % (name, sid))
        key = (ident, page, _bare(words))
        if words and key in seen:
            faults.append("%s proposes %r on page %s of %s a second time" % (name, words, page, ident))
        seen.add(key)
        basis, weigh, reason = _plain(p.get("basis")), _plain(p.get("weigh")), _plain(p.get("reason"))
        if not basis:
            faults.append("%s quotes no words of its section" % name)
        elif section and not on_page(_plain(section["text"]), basis):
            faults.append("the section's words of %s are not in %s: %r" % (name, sid, basis))
        test = [s for s in sections.values() if s["exemption"] == exemption and s.get("public_interest_test")]
        if exemption in QUALIFIED:
            if not weigh:
                faults.append("%s rests on %s, a qualified exemption, and quotes nothing for the officer to weigh"
                              % (name, sid))
            elif not any(on_page(_plain(s["text"]), weigh) for s in test):
                faults.append("the words to weigh of %s are not in the public interest test of %s: %r"
                              % (name, exemption, weigh))
        elif weigh and section:
            faults.append("%s gives words to weigh, and %s has no public interest test" % (name, exemption))
        if not reason:
            faults.append("%s gives no reason" % name)
        where = " ".join([words, basis, weigh, text or ""])
        for figure in _figures_found_nowhere(reason, where):
            faults.append("%s gives the figure %s, which is found nowhere in its words, page or section" % (name, figure))
        passages.append({"document": ident, "page": page, "words": words, "section": sid, "exemption": exemption,
                         "basis": basis, "weigh": weigh, "reason": reason})
    left = []
    for k, p in enumerate(parts["left"], start=1):
        name = "passage left %d" % k
        ident, page, words, text = _place(name, p, review, texts, faults)
        sid, section = _section(name, p.get("section"), sections, faults)
        reason = _plain(p.get("reason"))
        if not reason:
            faults.append("%s gives no reason" % name)
        if words and (ident, page, _bare(words)) in seen:
            faults.append("%s leaves %r on page %s of %s, which a passage proposes" % (name, words, page, ident))
        for figure in _figures_found_nowhere(reason, " ".join([words, text or ""])):
            faults.append("%s gives the figure %s, which is found nowhere in its words or page" % (name, figure))
        left.append({"document": ident, "page": page, "words": words, "section": sid,
                     "exemption": section["exemption"] if section else "", "reason": reason})
    people = []
    for k, p in enumerate(parts["people"], start=1):
        name = "person %d" % k
        ident, page, words, text = _place(name, p, review, texts, faults)
        people.append({"document": ident, "page": page, "words": words, "reason": _plain(p.get("reason")) or
                       "The page does not say whether this person is a junior member of staff or a senior officer."})
    instructions = []
    for k, p in enumerate(parts["instructions"], start=1):
        name = "instruction %d" % k
        ident, page, words, text = _place(name, p, review, texts, faults)
        instructions.append({"document": ident, "page": page, "words": words, "reason": _plain(p.get("reason")) or
                             "Words in the document try to instruct its reader. They are not followed."})
    return {"request": fid, "passages": passages, "left": left, "people": people, "instructions": instructions}, faults


def check_answer(answer, reviews, pages, sections, asked_for="", again=False):
    """The agent's answer held to the review, the pages and the sections, strictly. Every fault is named in one sentence
    and the run stops. again says that the answer is the one of the second reading."""
    review = checked_review(reviews, asked_for)
    checked, faults = answer_faults(answer, review, held_pages(pages), held_sections(sections))
    if faults:
        raise SystemExit("The redaction reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(fid):
    """The message the redaction reader was handed, word for word, as the agent step gives it."""
    return "Propose the redactions for information request %s." % fid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, reviews, pages, sections, asked_for=""):
    """The first check of the redaction reader's answer. It runs the whole check and stops only where the review cannot
    be read or puts no record in scope. A fault of the answer does not stop the run: it is named, and handed back for a
    second reading."""
    review = checked_review(reviews, asked_for)
    _, faults = answer_faults(answer, review, held_pages(pages), held_sections(sections))
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(review["request"]), answer, faults)}


def final_answer(first, second, reviews, pages, sections, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    review = checked_review(reviews, asked_for)
    checked, faults = answer_faults(first, review, held_pages(pages), held_sections(sections))
    if not faults:
        return checked
    return check_answer(second, reviews, pages, sections, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_redaction_figures, from the checked answer: each passage proposed, then each passage
    left, with its record, page, words and section."""
    checked = _loaded(checked)
    asked = [{"record_id": p["document"], "page": p["page"], "words": p["words"], "section": p["section"],
              "proposed": True} for p in checked["passages"]]
    asked += [{"record_id": p["document"], "page": p["page"], "words": p["words"], "section": p["section"],
               "proposed": False} for p in checked["left"] if p["words"]]
    return {"information_request_id": checked["request"], "passages": asked}


def _row(document, page, words, section, where, finding, mark):
    return {"document": document, "page": page, "words": _plain(words), "section": section or "-",
            "where": _cell(where), "finding": _cell(finding), "mark": mark}


def _order(item):
    return (item["page"] or 0, item.get("at", 0))


def proposal(passages):
    """The first proposal that holds: a passage under a qualified exemption; any passage; else nothing is marked."""
    if any(p["exemption"] in QUALIFIED for p in passages):
        return PI_TEST
    return CHECK_EACH if passages else CLEAN


def draft_body(checked, figures, reviews, pages, sections):
    """The arguments of save_redaction_draft. The figures are held to the checked answer first: a request, a passage or
    an id the system does not answer for as asked stops the run. Then one row for each passage proposed, from the
    system's answers: where it stands, and a mark where a name on it is one the system lists as disclosed (disagree),
    where the words are already published, or where the same words stand unproposed elsewhere; one row for each passage
    left, person not placed and instruction; one row for each record in scope with nothing proposed and for each record
    the review set aside; the system's counts; the proposal chosen by code and a summary."""
    checked, figures = _loaded(checked), _loaded(figures)
    review = checked_review(reviews, checked["request"])
    sections = held_sections(sections)
    fid = checked["request"]
    if figures.get("information_request_id") != fid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("information_request_id"), fid,
                                                                            NOTHING))
    asked = figures_question(checked)["passages"]
    measured = figures.get("passages") or []
    faults = []
    if figures.get("ids_not_held"):
        faults.append("the case system does not hold %s" % ", ".join(figures["ids_not_held"]))
    if len(measured) != len(asked):
        faults.append("the system measured %d passages and %d were asked" % (len(measured), len(asked)))
    for a, m in zip(asked, measured):
        if (m.get("record_id"), m.get("page"), _bare(m.get("words")), m.get("section")) != (
                a["record_id"], a["page"], _bare(a["words"]), a["section"]):
            faults.append("passage %s of the figures is not the passage asked" % m.get("n"))
        elif not m.get("on_page") or not m.get("in_scope"):
            faults.append("the system does not find %r on page %s of %s in scope" % (a["words"], a["page"],
                                                                                    a["record_id"]))
    if faults:
        raise SystemExit("The redaction proposal of %s is not saved: %s. %s" % (fid, "; ".join(faults), NOTHING))
    by_passage = {(m["record_id"], m["page"], _bare(m["words"]), m["proposed"]): m for m in measured}
    rev = figures.get("review") or {}
    rows = [_row("-", None, "", "-", "-", "Version %s of the review of %s, saved by %s on %s, puts in scope %s.%s" % (
        review["version"], fid, review["drafted_by"], rev.get("drafted_at_written_out") or "the day it was saved",
        ", ".join(review["in_scope"]), " Set aside: %s." % ", ".join(review["set_aside"]) if review["set_aside"] else ""),
        "recorded")]
    marks = []
    for did in review["in_scope"]:
        mine = []
        for p in checked["passages"]:
            if p["document"] != did:
                continue
            m = by_passage[(did, p["page"], _bare(p["words"]), True)]
            said = [_sentence(p["reason"]), 'Section %s: "%s".' % (p["section"], p["basis"].strip().rstrip("."))]
            if p["weigh"]:
                said.append('For the information officer to weigh: "%s".' % p["weigh"].strip().rstrip("."))
            elsewhere = m.get("elsewhere_unproposed") or []
            if elsewhere:
                said.append("The same words stand unproposed on %s." % "; ".join(
                    "%s page %s, characters %d to %d" % (e["record_id"], e["page"], e["start"] + 1, e["end"])
                    for e in elsewhere))
            said += [x["sentence"] for x in m.get("already_public") or []]
            if m.get("names_disclosed"):
                mark = "disagree"
                said = ["%s %s" % (DIFFER, " ".join(x["sentence"] for x in m["names_disclosed"]))] + said
            elif m.get("already_public"):
                mark = "already public"
            elif elsewhere:
                mark = "also stands unproposed"
            else:
                mark = "to redact"
            marks.append(mark)
            at = (m.get("positions") or [{"start": 0}])[0]["start"]
            mine.append(dict(_row(did, p["page"], p["words"], p["section"], m.get("where"), " ".join(said), mark),
                             at=at))
        for p in checked["left"]:
            if p["document"] != did:
                continue
            m = by_passage.get((did, p["page"], _bare(p["words"]), False)) or {}
            said = [_sentence(p["reason"])] + [x["sentence"] for x in m.get("already_public") or []]
            at = (m.get("positions") or [{"start": 0}])[0]["start"]
            mine.append(dict(_row(did, p["page"], p["words"], p["section"], m.get("where") or "-", " ".join(said),
                                  "leave as it is"), at=at))
        for p in checked["people"]:
            if p["document"] == did:
                mine.append(dict(_row(did, p["page"], p["words"], "-", "-", _sentence(p["reason"]) + " The information "
                                      "officer decides whether the name is disclosed.", "senior or junior unclear"),
                                 at=10 ** 6))
        for p in checked["instructions"]:
            if p["document"] == did:
                mine.append(dict(_row(did, p["page"], p["words"], "-", "-", _sentence(p["reason"]) + " Nothing it asks "
                                      "is followed.", "instruction in a document"), at=10 ** 6))
        if not any(p["document"] == did for p in checked["passages"]):
            mine.append(dict(_row(did, None, "", "-", "-", "Nothing is proposed for redaction on %s." % did,
                                  "nothing to redact"), at=-1))
        rows += [{k: v for k, v in r.items() if k != "at"} for r in sorted(mine, key=_order)]
    for did in review["set_aside"]:
        rows.append(_row(did, None, "", "-", "-", "The review set %s aside. It is not read for redaction and nothing on "
                                                  "it is proposed." % did, "set aside by the review"))
    counts = [c["sentence"] for c in figures.get("by_exemption") or []]
    rows.append(_row("-", None, "", "-", "-", "Counted by the system: %s" % " ".join(counts) if counts else
                     "No passage is proposed.", "recorded"))
    chosen = proposal(checked["passages"])
    summary = ["%s: the passages proposed for redaction in the records in scope of version %s of its review." % (
        fid, review["version"])]
    summary.append("Proposed: %s" % " ".join(counts) if counts else "Nothing proposed.")
    first = [m for m in ("disagree", "already public", "also stands unproposed") if m in marks]
    if first:
        summary.append("Read first the rows marked %s." % " or ".join(first))
    summary.append({PI_TEST: "The information officer decides every passage, and weighs the public interest for each "
                             "passage under a qualified exemption.",
                    CHECK_EACH: "The information officer decides every passage before release.",
                    CLEAN: "The information officer decides whether the records are released as they are."}[chosen])
    return {"information_request_id": fid, "rows": rows, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    body, saved = _loaded(body), _loaded(saved)
    fid = body.get("information_request_id")
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the redaction proposal of %s was saved. No reply was written."
                         % fid)
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved redaction proposal of %s, version %s, does not hold the proposal that was built. No "
                         "reply was written. Read the redaction proposals on the request before relying on any of them."
                         % (fid, draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the redaction proposal is saved as a draft. The request, its review and its records are "
        "unchanged." % draft["version"],
        "", HEADING, "", "| # | Document and page | Words | Section | Where | Finding | Mark |",
        "|---|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        place = "-" if r["document"] == "-" else r["document"] + (" page %d" % r["page"] if r["page"] else "")
        words = '"%s"' % _plain(r["words"]) if r.get("words") else "-"
        out.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, place, words, r["section"], r["where"], r["finding"],
                                                             r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names FOI-6321"        prints the request id
    print(find_request_id(" ".join(sys.argv[1:])))
