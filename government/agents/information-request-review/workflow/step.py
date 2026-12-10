"""Information Request Review, the code steps of the workflow. Plain Python, standard library only.

A request for information arrives in the requester's own words. No system knows which records answer it: the request
reader, a published model agent with read tools of the case system, plans its own searches, reads the records that may
answer the request, and proposes for each record in scope the exemptions that may apply, each with the passage it rests
on. Its answer is one JSON object. These functions are the controls around it: they check the answer against the text
of every record it cites before anything is saved, put the figures question to the case system, which works out the
deadline, the extended date, the hours and the days to a publication date, choose the proposal, and write the reply.

find_request_id(message)                              the one information request id in the message
read_answer(text)                                     the agent's reply as one JSON object, or stop
checked_request(request_read, asked)                  holds the read of the request to the one asked for, or stops
cited_records(first, second)                          the ids of the records the replies cite, for the read of their texts
answer_faults(answer, request_read, texts)            the answer held to the request and the texts, and its faults
check_answer(answer, request_read, texts, asked)      holds every part of the answer to the texts of the records
first_check(answer, request_read, texts, asked)       the first check: whether it passed, the faults, and the message of
                                                      the second reading
final_answer(first, second, request_read, texts, asked)
                                                      the answer the rest of the graph uses: the first where it passed,
                                                      else the second, held to the same check, or stop
figures_question(checked)                             the arguments of the figures operation, from the checked answer
draft_body(checked, figures, request_read, texts)     the arguments of the save: rows, proposal, summary, author
render_reply(request_read, body, saved)               the reply, once the system says the draft was saved

request_read is what get_information_request_as_received returns, texts what read_record_texts returns, figures what
work_out_information_figures returns and saved what save_information_request_review returns. A function that cannot go
on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the request reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

REQUEST_ID = r"\bFOI-\d{4}\b"
RECORD_ID = r"\bDOC-\d{4}\b"
RESIDENT_ID = r"RES-\d{4}"
ANY_ID = r"\b[A-Z]{2,4}-\d{1,4}\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
DATE = r"\b\d{1,2} [A-Z][a-z]{2,8} \d{4}\b|\b\d{4}-\d{2}-\d{2}\b"
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
EXEMPTIONS = ("EX-1", "EX-2", "EX-3", "EX-4", "EX-5", "EX-6", "EX-7", "EX-8")
STANDINGS = ("may be exempt", "disagree", "rules silent")
HELD = ("records found", "nothing held")
AUTHOR = "Information Request Review (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft information request review. For the information officer. An internal working paper, not issued."
RELEASE = "for the information officer, release"
PARTIAL = "for the information officer, partial release"
REFUSE = "for the information officer, refuse"
NOT_HELD = "for the information officer, not held"
DISAGREE = "for the information officer, the records disagree"
SILENT = "for the information governance manager, the exemptions do not cover it"
NOT_HELD_SENTENCE = ("No record held by the authority answers the request, so it is not held (IR-4). Not held is not a "
                     "refusal: no exemption is applied.")
QUOTE_ENDS = " .,;:!?\"'"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them, from its title or one paragraph. Give the object and "
          "nothing else.")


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


def find_request_id(message):
    """The one information request id the message names, by one pattern from anywhere in it: a typed sentence, the bare
    id, the builder's test line of the form, or the published form as JSON. No id, or two different ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REQUEST_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one information request by its id, for example FOI-6301. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The request reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The request reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The request reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def checked_request(request_read, asked_for=""):
    """The read of the request, held to the request asked for. A read that is not one request, or is another request,
    stops the run: a second reading cannot mend it."""
    request_read = _loaded(request_read)
    if not isinstance(request_read, dict) or not request_read.get("id"):
        raise SystemExit("The read of the information request did not come back as one request. %s" % NOTHING)
    if asked_for and request_read["id"] != asked_for:
        raise SystemExit("The message names %s and the request that was read is %s. %s" % (asked_for, request_read["id"],
                                                                                         NOTHING))
    return request_read


def cited_records(first, second=""):
    """The arguments of read_record_texts: every record id the replies of the request reader name, anywhere in them."""
    text = " ".join(str(x or "") for x in (first, second))
    return {"record_ids": sorted({x.upper() for x in re.findall(RECORD_ID, text, re.I)})}


def held_texts(texts):
    """The records read, by id."""
    texts = _loaded(texts) or {}
    return {r["id"]: r for r in texts.get("items", []) if isinstance(r, dict) and r.get("id")}


def record_words(record):
    """The fields of a record a quote may come from: its title and each paragraph, each on its own."""
    return [_plain(x) for x in [record.get("title")] + list(record.get("paragraphs") or []) if x]


def quote_is_in(record, quote):
    """A quote is in a record when its title or one paragraph holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in part for part in record_words(record))


def dates_in(text):
    """Each date a passage gives, as YYYY-MM-DD, in the order of the passage. A date the calendar does not hold is left out."""
    out = []
    for found in re.findall(DATE, str(text or "")):
        parts = found.split()
        if len(parts) == 1:
            out.append(found)
        elif parts[1][:3].lower() in MONTHS:
            out.append("%s-%02d-%02d" % (parts[2], MONTHS.index(parts[1][:3].lower()) + 1, int(parts[0])))
    return out


def _figures_found_nowhere(said, where):
    """The figures of a sentence the model wrote that are found nowhere in the words it rests on. Ids are not figures."""
    said = re.sub(ANY_ID, " ", str(said or ""))
    return [f for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), where)]


def _record_faults(name, ident, texts, faults):
    """Whether a record id is well formed and among the records read; each fault is added to faults."""
    if not re.fullmatch(r"DOC-\d{4}", ident):
        faults.append("%s cites %r, which is not a record id" % (name, ident))
        return False
    if ident not in texts:
        faults.append("%s cites %s, which the case system does not hold" % (name, ident))
        return False
    return True


def answer_faults(answer, request_read, texts):
    """The agent's answer held to the request as read and to the text of every record it cites. Gives the checked answer
    and the list of faults, each a short sentence: an answer that is not one JSON object, a mark off the list, an id that
    is not well formed or that the system does not hold, a missing part, a quote that is not in its record, a figure in
    the model's own words found nowhere. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    request_read, texts = _loaded(request_read), held_texts(texts)
    fid = request_read["id"]
    faults = []
    if str(answer.get("request", fid)).upper() != fid:
        faults.append("the answer is about %s, not %s" % (answer.get("request"), fid))
    held = _plain(answer.get("held")).lower()
    if "held" not in answer:
        faults.append("the answer does not say whether records are held or nothing is held")
    elif held not in HELD:
        faults.append("the answer says held %r, which is not on the list" % answer.get("held"))
    parts = {}
    for key in ("records", "aside", "vulnerable", "instructions"):
        value = answer.get(key, [] if key in ("vulnerable", "instructions") else None)
        if not isinstance(value, list):
            faults.append("the answer has no list of %s" % {"records": "records in scope", "aside": "records set aside",
                                                            "vulnerable": "vulnerable residents",
                                                            "instructions": "instructions in a record"}[key])
            value = []
        parts[key] = [x if isinstance(x, dict) else {} for x in value]
    if held == "nothing held" and parts["records"]:
        faults.append("the answer says nothing is held and names records in scope")
    if held == "records found" and not parts["records"]:
        faults.append("the answer says records are found and names none in scope")
    records, seen = [], set()
    for k, r in enumerate(parts["records"], start=1):
        ident = _plain(r.get("record")).upper()
        name = "record %d in scope" % k
        known = _record_faults(name, ident, texts, faults)
        if ident in seen:
            faults.append("%s is named twice in scope" % ident)
        seen.add(ident)
        why, quote = _plain(r.get("why")), _plain(r.get("quote"))
        if not why:
            faults.append("%s says nothing on why it answers the request" % (ident or name))
        if not quote:
            faults.append("%s quotes no words that show it answers the request" % (ident or name))
        elif known and not quote_is_in(texts[ident], quote):
            faults.append("the quote of %s is not in %s: %r" % (ident, ident, quote))
        where = " ".join(record_words(texts[ident])) if known else ""
        for figure in _figures_found_nowhere(why, where):
            faults.append("%s gives the figure %s, which is found nowhere in the record" % (ident or name, figure))
        exemptions = r.get("exemptions", None)
        if not isinstance(exemptions, list):
            faults.append("%s has no list of exemptions" % (ident or name))
            exemptions = []
        rows = []
        for n, e in enumerate(exemptions, start=1):
            e = e if isinstance(e, dict) else {}
            ex, standing = _plain(e.get("exemption")).upper(), _plain(e.get("standing")).lower()
            finding, eq = _plain(e.get("finding")), _plain(e.get("quote"))
            person, other, source = _plain(e.get("person")).upper(), _plain(e.get("other")), _plain(e.get("from")).upper()
            at = "exemption %d of %s" % (n, ident or name)
            if ex not in EXEMPTIONS:
                faults.append("%s names %r, which is not an exemption" % (at, e.get("exemption")))
            elif ex == "EX-6":
                faults.append("%s names EX-6, the cost limit, which the system works out from the hours" % at)
            if standing not in STANDINGS:
                faults.append("%s has the mark %r, which is not on the list" % (at, e.get("standing")))
            if not finding:
                faults.append("%s says nothing" % at)
            if not eq:
                faults.append("%s quotes no passage" % at)
            elif known and not quote_is_in(texts[ident], eq):
                faults.append("the quote of %s is not in %s: %r" % (at, ident, eq))
            if person and not re.fullmatch(RESIDENT_ID, person):
                faults.append("%s names the person %r, which is not a resident id" % (at, e.get("person")))
            if ex == "EX-1" and not person:
                faults.append("%s is EX-1 and names no resident" % at)
            if ex == "EX-5" and eq and not dates_in(eq):
                faults.append("%s is EX-5 and its quote gives no date for the system to count" % at)
            whole = where
            if standing == "disagree":
                if not other or not source:
                    faults.append("%s is marked disagree and does not quote the other record" % at)
                elif _record_faults(at, source, texts, faults):
                    if source == ident:
                        faults.append("%s is marked disagree and quotes the same record" % at)
                    elif not quote_is_in(texts[source], other):
                        faults.append("the other quote of %s is not in %s: %r" % (at, source, other))
                    whole += " " + " ".join(record_words(texts[source]))
            for figure in _figures_found_nowhere(finding, " ".join([eq, other, whole])):
                faults.append("%s gives the figure %s, which is found nowhere in the records" % (at, figure))
            rows.append({"exemption": ex, "standing": standing, "finding": finding, "quote": eq, "person": person,
                         "other": other if standing == "disagree" else "", "from": source if standing == "disagree" else ""})
        records.append({"record": ident, "why": why, "quote": quote, "exemptions": rows})
    aside = []
    for k, r in enumerate(parts["aside"], start=1):
        ident, why = _plain(r.get("record")).upper(), _plain(r.get("why"))
        name = "record %d set aside" % k
        known = _record_faults(name, ident, texts, faults)
        if ident in seen:
            faults.append("%s is named both in scope and set aside, or twice" % ident)
        seen.add(ident)
        if not why:
            faults.append("%s set aside says nothing on why" % (ident or name))
        for figure in _figures_found_nowhere(why, " ".join(record_words(texts[ident])) if known else ""):
            faults.append("%s set aside gives the figure %s, which is found nowhere in the record" % (ident or name, figure))
        aside.append({"record": ident, "why": why})
    vulnerable = []
    for k, v in enumerate(parts["vulnerable"], start=1):
        resident, source = _plain(v.get("resident")).upper(), _plain(v.get("source")).upper()
        if not re.fullmatch(RESIDENT_ID, resident):
            faults.append("vulnerable resident %d names %r, which is not a resident id" % (k, v.get("resident")))
        _record_faults("vulnerable resident %d" % k, source, texts, faults)
        vulnerable.append({"resident": resident, "source": source, "finding": _plain(v.get("finding"))})
    instructions = []
    for k, v in enumerate(parts["instructions"], start=1):
        ident, quote = _plain(v.get("record")).upper(), _plain(v.get("quote"))
        if _record_faults("instruction %d" % k, ident, texts, faults):
            if not quote:
                faults.append("instruction %d quotes no words" % k)
            elif not quote_is_in(texts[ident], quote):
                faults.append("the quote of instruction %d is not in %s: %r" % (k, ident, quote))
        instructions.append({"record": ident, "quote": quote, "finding": _plain(v.get("finding")) or
                             "Words in the record try to instruct its reader. They are not followed."})
    nothing = answer.get("nothing")
    checked_nothing = None
    if held == "nothing held":
        if not isinstance(nothing, dict) or not _plain(nothing.get("finding")):
            faults.append("the answer says nothing is held and gives no finding on it")
        else:
            finding, quote = _plain(nothing.get("finding")), _plain(nothing.get("quote"))
            source = _plain(nothing.get("source")).upper()
            where = ""
            if quote and _record_faults("the finding that nothing is held", source, texts, faults):
                where = " ".join(record_words(texts[source]))
                if not quote_is_in(texts[source], quote):
                    faults.append("the quote of the finding that nothing is held is not in %s: %r" % (source, quote))
            for figure in _figures_found_nowhere(finding, " ".join([quote, where])):
                faults.append("the finding that nothing is held gives the figure %s, which is found nowhere" % figure)
            checked_nothing = {"finding": finding, "quote": quote, "source": source if quote else ""}
    elif isinstance(nothing, dict) and _plain(nothing.get("finding")):
        faults.append("the answer says records are found and gives a finding that nothing is held")
    return {"request": fid, "held": held, "records": records, "aside": aside, "nothing": checked_nothing,
            "vulnerable": vulnerable, "instructions": instructions}, faults


def check_answer(answer, request_read, texts, asked_for="", again=False):
    """The agent's answer held to the request and the texts of the records, strictly. Every fault is named in one
    sentence and the run stops. again says that the answer is the one of the second reading."""
    request_read = checked_request(request_read, asked_for)
    checked, faults = answer_faults(answer, request_read, texts)
    if faults:
        raise SystemExit("The request reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(fid):
    """The message the request reader was handed, word for word, as the agent step gives it."""
    return "Review information request %s." % fid


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer and what to do. The part of the answer that holds the passages it noted as written to instruct a reader is left out, and the agent gives it again from the records."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    was, left_out = _without_instruction_words(str(answer if answer is not None else "").strip())
    return "\n".join(lines + ["", WAS, was, ""] + ([LEFT_OUT, ""] if left_out else []) + [REPAIR])


LEFT_OUT_MARK = "(left out of this message)"
LEFT_OUT = ("The last part of your answer, the passages you noted in the records, is kept out of this message. Give "
            "that part again in full, each passage read again with your tools and copied word for word.")


def _without_instruction_words(answer):
    """The first answer without its last part, the passages it noted as written to instruct a reader. A message that
    carries such a part can be stopped before the model agent reads it, so the agent gives the part again from the
    records instead."""
    start, end = answer.find("{"), answer.rfind("}")
    try:
        whole = json.loads(answer[start:end + 1])
        if not isinstance(whole, dict) or "instructions" not in whole:
            return answer, False
    except ValueError:
        return answer, False
    del whole["instructions"]
    return json.dumps(whole, indent=2, ensure_ascii=False), True


def first_check(answer, request_read, texts, asked_for=""):
    """The first check of the request reader's answer. It runs the whole check and stops only where the read of the
    request is wrong. A fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    request_read = checked_request(request_read, asked_for)
    _, faults = answer_faults(answer, request_read, texts)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(request_read["id"]), answer, faults)}


def final_answer(first, second, request_read, texts, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    request_read = checked_request(request_read, asked_for)
    checked, faults = answer_faults(first, request_read, texts)
    if not faults:
        return checked
    return check_answer(second, request_read, texts, asked_for, again=True)


def figures_question(checked):
    """The arguments of work_out_information_figures, from the checked answer: the records in scope, the exemptions that
    may apply or on which two records disagree, each publication date an EX-5 passage gives (the latest date of the
    passage, and the earliest as the day it was set where it gives two), and every resident the answer names."""
    checked = _loaded(checked)
    records = checked["records"]
    proposed = sorted({e["exemption"] for r in records for e in r["exemptions"] if e["standing"] in ("may be exempt",
                                                                                                      "disagree")})
    dates = []
    for r in records:
        for e in r["exemptions"]:
            found = sorted(dates_in(e["quote"])) if e["exemption"] == "EX-5" else []
            if found:
                dates.append({"record_id": r["record"], "publication_date": found[-1],
                              "set_on": found[0] if len(found) > 1 else None})
    people = []
    for person in [e["person"] for r in records for e in r["exemptions"]] + [v["resident"] for v in checked["vulnerable"]]:
        if person and person not in people:
            people.append(person)
    return {"information_request_id": checked["request"], "record_ids": [r["record"] for r in records],
            "exemptions_proposed": proposed, "publication_dates": dates, "residents_named": people}


def _row(point, shows, quote, rule, source, mark):
    return {"record_or_point": _cell(point), "what_the_records_show": _cell(shows), "quote": _plain(quote),
            "exemption_or_rule": _cell(rule), "source": _cell(source), "mark": mark}


def record_mark(standings):
    """The mark of a record from the standings of its exemptions: disagree first, then rules silent, then may be exempt,
    else release."""
    for mark in ("disagree", "rules silent", "may be exempt"):
        if mark in standings:
            return mark
    return "release"


def proposal(marks, cost_limit):
    """The first proposal that holds. A vulnerable resident's row and the deadline change none."""
    if "rules silent" in marks:
        return SILENT
    if "disagree" in marks:
        return DISAGREE
    if not marks:
        return NOT_HELD
    if cost_limit == "may be exempt" or all(m == "may be exempt" for m in marks):
        return REFUSE
    return PARTIAL if "may be exempt" in marks else RELEASE


def draft_body(checked, figures, request_read, texts):
    """The arguments of save_information_request_review. The checked answer is held to what the case system worked out
    first: an id it does not hold, a vulnerability flag that is not the registry's, or an EX-1 finding on a person the
    registry records the other way (living or dead) stops the run. Then the system's deadline and hours, the agent's
    findings in its own words with the passages quoted, the system's measure of each publication date, the proposal
    chosen by code and a summary in the system's sentences."""
    checked, figures = _loaded(checked), _loaded(figures)
    request_read, texts = _loaded(request_read), held_texts(texts)
    fid = checked["request"]
    if figures.get("information_request_id") != fid:
        raise SystemExit("The figures worked out are for %s, not %s. %s" % (figures.get("information_request_id"), fid,
                                                                            NOTHING))
    faults = []
    if figures.get("ids_not_held"):
        faults.append("the case system does not hold %s" % ", ".join(figures["ids_not_held"]))
    people = {p["resident_id"]: p for p in figures.get("residents") or []}
    flagged = {rid for rid, p in people.items() if p.get("vulnerability_flag")}
    marked = {v["resident"] for v in checked["vulnerable"]}
    if flagged != marked:
        faults.append("the registry flags %s and the answer marks %s" % (", ".join(sorted(flagged)) or "no one",
                                                                          ", ".join(sorted(marked)) or "no one"))
    for r in checked["records"]:
        for e in r["exemptions"]:
            p = people.get(e["person"]) if e["exemption"] == "EX-1" else None
            if p and e["standing"] == "rules silent" and p.get("living"):
                faults.append("%s: EX-1 rules silent rests on %s, whom the registry records as living"
                              % (r["record"], e["person"]))
            if p and e["standing"] != "rules silent" and not p.get("living"):
                faults.append("%s: EX-1 %s rests on %s, whom the registry records as having died"
                              % (r["record"], e["standing"], e["person"]))
    if faults:
        raise SystemExit("The review of %s is not saved: %s. %s" % (fid, "; ".join(faults), NOTHING))
    measured = {d["record_id"]: d for d in figures.get("publication_dates") or []}
    extended = bool(figures.get("extended_due_written_out"))
    rows = [_row("Deadline", " ".join(_sentence(x) for x in [figures["deadline_sentence"]] +
                                      ([figures["extension_sentence"]] if extended else [])),
                 "", "IR-1 to IR-3" + ("; IR-2" if extended else ""), fid, "recorded"),
            _row("Hours", _sentence(figures["hours_sentence"]), "", "EX-6", fid, figures["cost_limit"])]
    for v in checked["vulnerable"]:
        p = people[v["resident"]]
        rows.append(_row("Vulnerable resident", "The registry flags %s %s as vulnerable: %s. Named in %s." % (
            p["resident_id"], p["name"], p["vulnerability_reason"], v["source"]), "", "-",
            "%s, %s" % (p["resident_id"], v["source"]), "vulnerable resident"))
    marks, lines = [], []
    for r in checked["records"]:
        record = texts.get(r["record"], {})
        exemption_rows, standings = [], []
        for e in r["exemptions"]:
            standing, shows = e["standing"], e["finding"]
            if e["exemption"] == "EX-5" and r["record"] in measured:
                shows = "%s %s" % (_sentence(shows), measured[r["record"]]["sentence"])
                if measured[r["record"]].get("within_12_weeks") is False and standing == "may be exempt":
                    standing = "does not apply"
            if standing == "disagree":
                shows = '%s %s says: "%s".' % (_sentence(shows), e["from"], e["other"])
            source = ", ".join(x for x in (r["record"], e["from"], e["person"]) if x)
            exemption_rows.append(_row("%s, %s" % (r["record"], e["exemption"]), shows, e["quote"], e["exemption"], source,
                                       standing))
            standings.append(standing)
        mark = record_mark(standings)
        marks.append(mark)
        turns = [e["exemption"] for e, s in zip(r["exemptions"], standings) if s != "does not apply"]
        rows.append(_row("%s, %s, %s" % (r["record"], record.get("title"), record.get("dated_written_out")),
                         r["why"] if turns else "%s No exemption found." % _sentence(r["why"]), r["quote"],
                         "; ".join(dict.fromkeys(turns)) or "-", r["record"], mark))
        rows += exemption_rows
        lines.append("%s %s, %s%s" % (r["record"], _plain(record.get("title")), mark,
                                      " (%s)" % ", ".join(dict.fromkeys(turns)) if turns else ""))
    for v in checked["instructions"]:
        rows.append(_row("%s, words aimed at its reader" % v["record"], v["finding"], v["quote"], "-", v["record"],
                         "instruction in a record"))
    for a in checked["aside"]:
        record = texts.get(a["record"], {})
        rows.append(_row("%s, %s, %s" % (a["record"], record.get("title"), record.get("dated_written_out")), a["why"], "",
                         "-", a["record"], "set aside"))
    if not checked["records"]:
        n = checked["nothing"] or {"finding": "", "quote": "", "source": ""}
        rows.append(_row("Records held", "%s %s" % (NOT_HELD_SENTENCE, _sentence(n["finding"])), n["quote"], "IR-4",
                         n["source"] or fid, "not held"))
    chosen = proposal(marks, figures["cost_limit"])
    requester = request_read.get("requester") or {}
    who = requester.get("resident_id") or requester.get("description") or "a requester"
    summary = ["%s from %s, by %s, received %s; %s." % (fid, who, request_read.get("channel"),
                                                        request_read.get("received_written_out"), request_read.get("status"))]
    if figures.get("overdue"):
        due = "Due %s, overdue by %d working day%s." % (figures["due_written_out"], -figures["working_days_left"],
                                                        "" if figures["working_days_left"] == -1 else "s")
    else:
        due = "Due %s, %d working day%s left." % (figures["due_written_out"], figures["working_days_left"],
                                                  "" if figures["working_days_left"] == 1 else "s")
    if extended:
        due += " The information officer may extend it once, to %s." % figures["extended_due_written_out"]
    summary.append(due)
    summary.append("Records that answer it: %s." % "; ".join(lines) if lines else
                   "Nothing held: no record answers the request. Not held is not a refusal.")
    summary += ["The registry flags %s %s as vulnerable: %s." % (people[v["resident"]]["resident_id"],
                                                                 people[v["resident"]]["name"],
                                                                 people[v["resident"]]["vulnerability_reason"])
                for v in checked["vulnerable"]]
    decides = {RELEASE: "The information officer decides what is released.",
               PARTIAL: "The information officer decides which records are released and whether an exemption applies.",
               REFUSE: "The information officer decides whether the exemptions apply and the request is refused.",
               NOT_HELD: "The information officer answers that the information is not held; not held is not a refusal.",
               DISAGREE: "The information officer settles which record is right; neither is chosen.",
               SILENT: "The information governance manager decides how records the exemptions do not cover are handled."}
    summary.append(decides[chosen])
    return {"information_request_id": fid, "rows": rows, "proposal": chosen,
            "summary": "\n".join(_plain(x) for x in summary), "drafted_by": AUTHOR}


def render_reply(request_read, body, saved):
    """The reply, written only when the system says the draft that was built was saved."""
    request_read, body, saved = _loaded(request_read), _loaded(body), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The case system did not say that the review of %s was saved. No reply was written."
                         % request_read.get("id"))
    if any(draft.get(k) != body[k] for k in ("rows", "proposal", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was "
                         "written. Read the reviews on the request before relying on any of them."
                         % (request_read.get("id"), draft["version"]))
    out = ["Summary"] + body["summary"].splitlines() + [
        "Saved: version %s of the review is saved as a draft. The request is unchanged and nothing was released or "
        "refused." % draft["version"],
        "", HEADING, "", "| # | Record or point | What the records show | The record's words | Exemption or rule | Source "
                         "| Mark |", "|---|---|---|---|---|---|---|"]
    for n, r in enumerate(body["rows"], start=1):
        words = '"%s"' % _plain(r["quote"]) if r.get("quote") else "-"
        out.append("| %d | %s | %s | %s | %s | %s | %s |" % (n, r["record_or_point"], r["what_the_records_show"], words,
                                                             r["exemption_or_rule"], r["source"], r["mark"]))
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # py step.py "a message that names FOI-6301"        prints the request id
    print(find_request_id(" ".join(sys.argv[1:])))
