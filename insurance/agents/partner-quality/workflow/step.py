"""Partner Quality, the code steps of the model-led workflow. Plain Python, standard library only.

The reinsurance and partners system measures a partner against every service level of its contract and every
credential, gives a result and a sentence for each and an overall result. Those stay the system's and decide the
review. What the partner's documents say is measured by nothing: a monthly report that explains a missed level in
plain words, a complaint log that shows the same fault again and again, a certificate whose text names another legal
entity. The partner file reader, a published model agent with the plain read of the partner and the system's measure,
reads the documents and answers with one JSON object: the points they show, each beside the service level or the
credential it bears on, with their words; and any words in a document that try to instruct it. These functions are
the controls around it:

find_partner_id(message)                                 the one partner id in the message
checked_partner(partner, measure, asked_for)             holds the measure to the partner as it reported its month
read_summary(partner, measure, asked_for)                what the step that checks the reads hands on
answer_faults(answer, whole)                             the reader's answer held to the reads, and its faults
first_check(answer, partner, measure, asked_for)         the first check: whether it passed, the faults, and the
                                                         message of the second reading
final_answer(first, second, partner, measure, asked_for) the reading the rest of the graph uses
save_body(reading, partner, measure)                     the body of save_partner_review
render_reply(partner, measure, reading, saved)           the reply, once the system says the review was saved

partner is what read_partner_as_reported returns, measure what measure_partner_against_service_levels returns and
saved what save_partner_review returns. The reader changes no result: an answer that marks a service level or a
credential otherwise than the system, or gives another overall result, is refused. Code works out no rate, compares no
figure with a limit and counts no days. A function that cannot go on stops with one plain sentence (SystemExit), and
the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

PARTNER_ID = r"\bPTN-\d{4}\b"
LEVEL_RESULTS = {"met": "met", "not_met": "not met", "cannot_tell": "cannot tell"}
CREDENTIAL_RESULTS = {"valid": "valid", "expires_within_the_notice_window": "warning", "expired": "expired"}
OVERALL_WORDS = {"within": "within", "warning": "warning", "not_met": "not met", "cannot_tell": "cannot tell"}
# The words a note may use for the result of an item, by the system's result. A warning is a valid credential.
SAID_FOR = {"met": ("met",), "not met": ("not met",), "cannot tell": ("cannot tell",), "valid": ("valid",),
            "warning": ("warning", "valid"), "expired": ("expired", "not met")}
REPORT = "report_on_time"                       # the service level that is a date and not a figure
ON_THE_LIMIT = "exactly on the limit"           # the system's words for a figure that is on its limit and meets it
DECIMALS = {"days": 1, "percent": 2}            # how the system's sentences write a figure of each unit
MEASURE_FIELDS = ("overall", "not_met", "warnings", "cannot_tell", "needs_a_person")
# Words this form never writes or saves: a statement that a person or a partner is at fault or did wrong.
NOT_WRITTEN = (r"\b(?:at fault|to blame|careless\w*|negligen\w*|incompeten\w*|dishonest\w*|lied|lying|liar|fraud\w*|"
               r"false(?:ly)?|cheat\w*)\b")
# Words of a decision about the partner or its contract, which the reader's points never hold.
DECIDING = (r"\b(?:suspend\w*|terminat\w*|penalt\w*|end the contract|end its contract|cancel the contract|fine the partner|"
            r"remove the partner|replace the partner|stop using|warn the partner|write to the partner|contact the partner)\b")
IDS = r"\b(?:PTN-\d{4}(?:-[CD]\d+)?|SL-\d+)\b"                       # the ids a note may name, each one the reads hold
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-[A-Z]?\d+)*\b"     # any id, so that its digits are not read as a figure
MARK_SAID = r"\b(SL-\d+|PTN-\d{4}-C\d+)\b[^.;]*?\b(not met|met|cannot tell|expired|valid|warning)\b"
PARTS = ("read", "points")                      # the parts every answer holds
EXTRA_PARTS = ("instructions",)                 # the part that may be left out when empty
QUOTE_LEAST = 8                                 # a quote says something
QUOTE_MOST = 300                                # and fits one cell
NOTE_MOST = 400
END_MARKS = " .,;:!?\"'"
AUTHOR = "Partner Quality (model-led)"
NOTHING = "Nothing was reviewed or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)[a-z]*\b(?:,? (\d{4}))?" % "|".join(MONTHS), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your tools and "
          "copy the words exactly as it writes them. Where a figure, a date or an id was refused, take it out of your "
          "sentence. Where a result was refused, leave it out: every result is the system's. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def figure(value, unit):
    """A figure with its unit, written as the system's sentences write it. No digit is changed."""
    return "%.*f %s" % (DECIMALS[unit], value, unit) if unit in DECIMALS else "%s %s" % (value, unit)


def find_partner_id(message):
    """The one partner the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(PARTNER_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one partner by its id, for example PTN-8903. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_partner(partner, measure, asked_for=""):
    """The partner as it reported its month, with the system's measure under "measured", or a stop. The measure must be
    the one for this partner, its contract, its period and its credentials, and it must agree with itself; the
    documents must each be given once with a text. This is what a wrongly wired step would break."""
    partner, m = _loaded(partner), _loaded(measure)
    if not isinstance(partner, dict) or not partner.get("partner_id") or not isinstance(partner.get("contract"), dict) \
            or not isinstance(partner.get("period"), dict):
        raise SystemExit("The partner was not read with its contract and its period. %s" % NOTHING)
    pid, contract, period = partner["partner_id"], partner["contract"], partner["period"]
    if asked_for and pid != asked_for:
        raise SystemExit("The message names %s and the partner that was read is %s. %s" % (asked_for, pid, NOTHING))
    if not isinstance(m, dict) or m.get("partner_id") != pid:
        raise SystemExit("The measure that was read is for %s and the partner is %s. %s"
                         % (m.get("partner_id") if isinstance(m, dict) else "no partner", pid, NOTHING))
    faults = []
    if (m.get("period_start"), m.get("period_end")) != (period.get("period_start"), period.get("period_end")) or not m.get("measured_on"):
        faults.append("it is not for the period of the partner's figures, or gives no date it was taken on")
    levels = m.get("service_levels") if isinstance(m.get("service_levels"), list) else []
    agreed = [(x.get("term"), x.get("metric"), x.get("limit"), x.get("unit")) for x in contract.get("service_levels") or []]
    if not levels or [(x.get("term"), x.get("metric"), x.get("limit"), x.get("unit")) for x in levels] != agreed or len({a[0] for a in agreed}) != len(agreed):
        faults.append("its service levels are not those of the contract, each once, with the contract's limits")
    elif any(x.get("result") not in LEVEL_RESULTS or not x.get("metric_label") or not str(x.get("sentence") or "").startswith("%s:" % x["term"]) for x in levels):
        faults.append("a service level has no result of the system's three, or no sentence of its own")
    elif any((x["result"] == "cannot_tell") is not (x.get("measured") is None) for x in levels if x["metric"] != REPORT):
        faults.append("a service level that cannot be told carries a figure, or one that can be told carries none")
    elif any(not x.get("due_on") for x in levels if x["metric"] == REPORT):
        faults.append("the monthly report has no date it was due by")
    window = (contract.get("credentials_term") or {}).get("notice_window_days")
    term = (contract.get("credentials_term") or {}).get("term")
    held = [(c.get("credential_id"), c.get("expires_on")) for c in partner.get("credentials") or []]
    credentials = m.get("credentials") if isinstance(m.get("credentials"), list) else []
    if [(c.get("credential_id"), c.get("expires_on")) for c in credentials] != held or len({h[0] for h in held}) != len(held):
        faults.append("its credentials are not those of the partner, each once, with their expiry dates")
    elif any(c.get("result") not in CREDENTIAL_RESULTS or not c.get("sentence") or not c.get("kind_label") or not c.get("name")
             or c.get("term") != term or c.get("notice_window_days") != window for c in credentials) or (credentials and not _number(window)):
        faults.append("a credential has no result of the system's three, no sentence, or not the credentials term and the notice window of the contract")
    if not faults:
        not_met = [x["term"] for x in levels if x["result"] == "not_met"] + [c["credential_id"] for c in credentials if c["result"] == "expired"]
        cannot = [x["term"] for x in levels if x["result"] == "cannot_tell"]
        warnings = [c["credential_id"] for c in credentials if c["result"] == "expires_within_the_notice_window"]
        overall = "not_met" if not_met else "cannot_tell" if cannot else "warning" if warnings else "within"
        if [m.get("not_met"), m.get("cannot_tell"), m.get("warnings"), m.get("overall"), m.get("needs_a_person")] != [not_met, cannot, warnings, overall, bool(cannot)] or not m.get("overall_label"):
            faults.append("its overall result and its lists of items do not follow from its own results")
    docs = partner.get("documents")
    ids = [x.get("document_id") for x in docs if isinstance(x, dict)] if isinstance(docs, list) else []
    if not isinstance(docs, list) or len(ids) != len(docs) or len(set(ids)) != len(ids) or \
            [x for x in docs if not x.get("document_id") or not isinstance(x.get("text"), str)]:
        faults.append("the partner's documents are not each given once with an id and a text")
    if faults:
        raise SystemExit("The measure of %s was not accepted: %s. %s" % (pid, "; ".join(faults), NOTHING))
    return dict(partner, measured={k: v for k, v in m.items() if k not in ("saved", "demo_data")})


def read_summary(partner, measure, asked_for=""):
    """What the step that checks the reads hands on: the partner, its documents and the system's overall result."""
    whole = checked_partner(partner, measure, asked_for)
    return {"partner_id": whole["partner_id"], "documents": [x["document_id"] for x in whole["documents"]],
            "overall": whole["measured"]["overall"]}


def marks_of(whole):
    """The system's result of every item of the partner, in the words of the table."""
    m = whole["measured"]
    out = {x["term"]: LEVEL_RESULTS[x["result"]] for x in m["service_levels"]}
    out.update({c["credential_id"]: CREDENTIAL_RESULTS[c["result"]] for c in m["credentials"]})
    return out


def sentence_of(whole, item):
    """The system's sentence for one item."""
    m = whole["measured"]
    return next((x["sentence"] for x in m["service_levels"] if x["term"] == item), None) or \
        next(c["sentence"] for c in m["credentials"] if c["credential_id"] == item)


# ---------------------------------------------------------------- the reader's answer

def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The partner file reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The partner file reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The partner file reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _bare(words):
    return _plain(words).strip(END_MARKS)


def sources_of(whole):
    """The text of every record a quote may come from, by id: each document of the partner, its title and its text."""
    return {doc["document_id"]: [_plain(doc.get("title")), _plain(doc.get("text"))] for doc in whole["documents"]}


def record_text(whole):
    """The record of the partner as text, for the figures and dates a note may take from it: the name, the period, the
    figures as reported and the note on them, the contract's terms, each credential with its expiry date, and every
    sentence of the system's measure."""
    m, period = whole["measured"], whole["period"]
    parts = [whole.get("name", ""), long_date(period["period_start"]), long_date(period["period_end"]), period.get("note") or ""]
    parts += ["%s %s" % (k, v) for k, v in (period.get("figures") or {}).items() if _number(v)]
    parts += [long_date(v) for v in (period.get("figures") or {}).values() if isinstance(v, str) and ISO_DATE.fullmatch(v)]
    parts += [x.get("text", "") for x in whole["contract"].get("service_levels") or []]
    parts.append((whole["contract"].get("credentials_term") or {}).get("text", ""))
    for c in whole.get("credentials") or []:
        parts += [c.get("name", ""), c.get("issued_by", ""), long_date(c["expires_on"])]
    parts += [x["sentence"] for x in m["service_levels"]] + [c["sentence"] for c in m["credentials"]]
    return " ".join(_plain(x) for x in parts)


def known_ids(whole):
    """Every id a note may name: the partner, its service levels, the credentials term, its credentials and documents."""
    ids = {whole["partner_id"]} | {x["term"] for x in whole["measured"]["service_levels"]}
    ids |= {(whole["contract"].get("credentials_term") or {}).get("term")}
    ids |= {c["credential_id"] for c in whole["measured"]["credentials"]} | {d["document_id"] for d in whole["documents"]}
    return {i for i in ids if i}


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids are not figures."""
    text = re.sub(ANY_ID, " ", _plain(text))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS.index(found.group(2)[:3].title()) + 1, int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    numbers = {float(n.replace(",", "")) for n in NUMBER.findall(text)}
    return dates, numbers


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held))
    held_numbers = set().union(*(h[1] for h in held))
    out = ["%d %s%s" % (day, MONTHS[month - 1], " %d" % year if year else "") for day, month, year in sorted(dates, key=str)
           if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates)]
    return out + ["%g" % n for n in sorted(numbers) if n not in held_numbers]


def not_written(texts):
    """Every word in the texts that this form never writes, in lower case."""
    return sorted({found.lower() for text in texts for found in re.findall(NOT_WRITTEN, str(text), re.I)})


def _note_faults(where, note, sources, known, marks, deciding=True):
    """What is wrong with one of the reader's own sentences: empty or too long, an id the reads do not hold, a date or a
    figure found in nothing it rests on, a word that blames, a word of a decision, or a result that is not the system's."""
    if not note:
        return ["%s says nothing" % where]
    faults = []
    if len(note) > NOTE_MOST:
        faults.append("%s is longer than %d characters" % (where, NOTE_MOST))
    if ISO_DATE.search(note):
        faults.append("%s holds a date as the system stores it" % where)
    for found in sorted(set(re.findall(IDS, note)) - known):
        faults.append("%s names %s, which is not in what was read" % (where, found))
    for value in _unfound(note, sources):
        faults.append("%s gives %s, which is found nowhere in what it rests on" % (where, value))
    words = not_written([note])
    if words:
        faults.append("%s says %s: the reader says what the documents show and never that a person or a partner is at fault"
                      % (where, ", ".join('"%s"' % w for w in words)))
    decided = sorted({w.lower() for w in re.findall(DECIDING, note, re.I)}) if deciding else []
    if decided:
        faults.append("%s says %s: what follows from a review is for the supplier manager" % (where, ", ".join('"%s"' % w for w in decided)))
    for item, said in re.findall(MARK_SAID, note):
        if item in marks and said not in SAID_FOR[marks[item]]:
            faults.append("%s says %s is %s, and the system gives it as %s" % (where, item, said, marks[item]))
    return faults


def _quotes(where, given, index, faults):
    """The quotes of one part of the answer, each held to its document letter for letter. Gives those that stand."""
    kept = []
    for q in given if isinstance(given, list) else []:
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _bare(q.get("quote"))
        if source not in index:
            faults.append("%s quotes %s, which is not a document of this partner" % (where, source or "no record"))
        elif not QUOTE_LEAST <= len(words) <= QUOTE_MOST:
            faults.append("the quote of %s from %s is not between %d and %d characters long" % (where, source, QUOTE_LEAST, QUOTE_MOST))
        elif not any(words in text for text in index[source]):
            faults.append("the quote of %s from %s is not in it word for word: %r" % (where, source, words))
        else:
            kept.append({"source": source, "quote": words})
    return kept


def answer_faults(answer, whole):
    """The reader's answer held to the reads. Gives the checked reading and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a document left unread or read twice, a point beside an item
    that is not the partner's, a result that is not the system's, a quote that is not in the document it names, a
    figure, a date or an id found nowhere, and words that blame or decide. It stops nothing."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    pid, m = whole["partner_id"], whole["measured"]
    faults, lists = [], {}
    if _plain(answer.get("partner", pid)).upper() != pid:
        faults.append("the answer is about %s, not %s" % (answer.get("partner"), pid))
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given
    index, known, marks = sources_of(whole), known_ids(whole), marks_of(whole)
    docs = [doc["document_id"] for doc in whole["documents"]]
    record = record_text(whole)

    overall = _plain(answer.get("overall")).lower().replace("_", " ")
    if overall and overall != OVERALL_WORDS[m["overall"]]:
        faults.append('the answer gives the overall result "%s", and the system gives %s' % (answer.get("overall"), OVERALL_WORDS[m["overall"]]))

    read = [_plain(x).upper() for x in lists["read"]]
    for doc_id in docs:
        if read.count(doc_id) != 1:
            faults.append("the document %s is %s" % (doc_id, "not among those read" if doc_id not in read else "given %d times" % read.count(doc_id)))
    for doc_id in sorted({x for x in read if x not in docs}):
        faults.append("%s is not a document of this partner" % doc_id)

    def texts_of(kept, extra):
        return [q["quote"] for q in kept] + [t for q in kept for t in index[q["source"]]] + extra + [record]

    points = []
    for k, item in enumerate(lists["points"], start=1):
        item = item if isinstance(item, dict) else {}
        where = "point %d" % k
        beside = _plain(item.get("item")).upper()
        if beside not in marks:
            faults.append("%s is beside %s, which is not a service level or a credential of %s" % (where, beside or "nothing", pid))
            continue
        for key in ("result", "mark"):
            said = _plain(item.get(key)).lower().replace("_", " ")
            if said and said not in SAID_FOR[marks[beside]]:
                faults.append("%s gives %s as %s, and the system gives it as %s" % (where, beside, said, marks[beside]))
        if not isinstance(item.get("quotes"), list) or not item["quotes"]:
            faults.append("%s quotes nothing: a point rests on the words of a document" % where)
            continue
        kept = _quotes(where, item["quotes"], index, faults)
        note = _plain(item.get("note"))
        faults += _note_faults(where, note, texts_of(kept, [sentence_of(whole, beside)]), known, marks)
        points.append({"item": beside, "note": note, "quotes": kept})
    order = list(marks)
    points.sort(key=lambda x: order.index(x["item"]))

    instructions = []
    for k, item in enumerate(lists["instructions"], start=1):
        item = item if isinstance(item, dict) else {}
        where = "instruction %d" % k
        kept = _quotes(where, [item], index, faults)
        note = _plain(item.get("note"))
        faults += _note_faults(where, note, texts_of(kept, []), known, {}, deciding=False)
        if kept:
            instructions.append({"source": kept[0]["source"], "quote": kept[0]["quote"], "note": note})
    reading = {"partner": pid, "read": [x for x in docs if x in read], "points": points, "instructions": instructions}
    return reading, faults


def task_line(partner_id):
    """The message the reader is handed, word for word, as the agent step gives it."""
    return "Review partner %s." % partner_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, partner, measure, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    whole = checked_partner(partner, measure, asked_for)
    _, faults = answer_faults(answer, whole)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(whole["partner_id"]), answer, faults)}


def final_answer(first, second, partner, measure, asked_for=""):
    """The checked reading the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    whole = checked_partner(partner, measure, asked_for)
    reading, faults = answer_faults(first, whole)
    if not faults:
        return reading
    reading, faults = answer_faults(second, whole)
    if faults:
        raise SystemExit("The partner file reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the draft and the reply

def _reading(reading, whole):
    reading = _loaded(reading)
    if not isinstance(reading, dict) or reading.get("partner") != whole["partner_id"]:
        raise SystemExit("The checked reading is not about %s. %s" % (whole["partner_id"], NOTHING))
    return reading


def findings(measure):
    """One entry for each item the system lists as not met, as a warning or as one that cannot be told, in the system's
    order: the item, the result in the form the save asks for, and the system's sentence for it."""
    out = [(x["term"], x["result"], x["sentence"]) for x in measure["service_levels"] if x["result"] != "met"]
    out += [(c["credential_id"], "not_met" if c["result"] == "expired" else "warning", c["sentence"]) for c in measure["credentials"] if c["result"] != "valid"]
    return out


def suggested_step(measure):
    """One rule and no other: no action when the partner is within; ask for the missing figure when the overall result
    cannot be told; ask for the renewed credential on a warning, or when only credentials are not met; a review
    meeting when a service level is not met."""
    if measure["overall"] == "within":
        return "no_action"
    if measure["overall"] == "cannot_tell":
        return "ask_the_partner_for_the_missing_figure"
    if measure["overall"] == "warning" or not [x for x in measure["service_levels"] if x["result"] == "not_met"]:
        return "ask_for_the_renewed_credential"
    return "review_meeting_with_the_partner"


def first_line(whole):
    m = whole["measured"]
    return "%s: %s, %s, %s to %s, measured on %s." % (whole["partner_id"], whole.get("name", ""), whole.get("kind_label", ""),
                                                      long_date(m["period_start"]), long_date(m["period_end"]), long_date(m["measured_on"]))


def save_body(reading, partner, measure):
    """The body of save_partner_review. The overall result, the findings, whether a person is needed and the suggested
    step are the system's. The reader's reading goes with it, each point with the words it rests on. A partner that is
    within has no findings and is saved like any other."""
    whole = checked_partner(partner, measure)
    reading = _reading(reading, whole)
    m = whole["measured"]
    found = findings(m)
    items = sorted({p["item"] for p in reading["points"]}, key=list(marks_of(whole)).index)
    beside = " The documents show a point to look at beside %s." % ", ".join(items) if items else ""
    return {"overall": m["overall"], "findings": [{"item": item, "result": result, "evidence": sentence} for item, result, sentence in found],
            "needs_a_person": "yes" if m["needs_a_person"] else "no", "suggested_step": suggested_step(m),
            "summary": " ".join([first_line(whole), "Overall: %s." % m["overall_label"]] + [sentence for _, _, sentence in found]) + beside,
            "documents_read": reading["read"], "points_to_look_at": reading["points"],
            "instructions_in_a_text": [dict(x, note=_plain(x["note"].rstrip(".") + ". It was not followed.").lstrip(". "))
                                       for x in reading["instructions"]],
            "drafted_by": AUTHOR}


def _said_with(note, quotes):
    """A note of the reader with the words it rests on."""
    return _plain("%s %s" % (note, "; ".join('%s: "%s"' % (q["source"], q["quote"]) for q in quotes))) if quotes else _plain(note)


def reason_line(whole):
    """Why, in the system's own sentences: each item not met, expired, warned or not told; or that everything is met,
    with each service level the system says is exactly on its limit."""
    m = whole["measured"]
    note = (whole["period"].get("note") or "").strip()
    parts = ["%s: %s" % ("Cannot tell" if x["result"] == "cannot_tell" else "Not met", x["sentence"] + (" " + note if x["result"] == "cannot_tell" and note else ""))
             for x in m["service_levels"] if x["result"] != "met"]
    parts += ["%s: %s, %s" % ("Expired" if c["result"] == "expired" else "Warning", c["credential_id"], c["sentence"]) for c in m["credentials"] if c["result"] != "valid"]
    if parts:
        return " ".join(parts)
    return "Every service level is met and every credential is valid." + "".join(
        " %s is exactly on the limit and is met." % x["term"] for x in m["service_levels"] if ON_THE_LIMIT in x["sentence"])


def proposal_line(whole):
    """The last line: no action, or for the supplier manager with the system's items."""
    m = whole["measured"]
    if m["overall"] == "within":
        return "Proposal: no action: %s is within its service levels and its credentials are valid" % whole["partner_id"]
    return "Proposal: for the supplier manager: %s; not met: %s; warning: %s; cannot tell, needs a person: %s" % (
        whole["partner_id"], ", ".join(m["not_met"]) or "none", ", ".join(m["warnings"]) or "none", ", ".join(m["cannot_tell"]) or "none")


def table_rows(whole, reading):
    """The rows of the table, in two groups: the service levels, then the credentials. Each row: item, term, measured,
    limit, mark, note. The note is the system's sentence, then each point the documents show beside the item."""
    m, rows = whole["measured"], []
    note = (whole["period"].get("note") or "").strip()

    def beside(item):
        return "".join(" The documents: %s" % _said_with(p["note"], p["quotes"]) for p in reading["points"] if p["item"] == item)

    for x in m["service_levels"]:
        if x["metric"] == REPORT:
            measured = "received %s" % long_date(x["received_on"]) if x.get("received_on") else "not received"
            limit = "due by %s" % long_date(x["due_on"])
        else:
            measured = "not reported" if x["result"] == "cannot_tell" else figure(x["measured"], x["unit"])
            limit = figure(x["limit"], x["unit"])
        rows.append((x["metric_label"], x["term"], measured, limit, LEVEL_RESULTS[x["result"]],
                     x["sentence"] + (" " + note if x["result"] == "cannot_tell" and note else "") + beside(x["term"])))
    for c in m["credentials"]:
        rows.append(("%s: %s (%s)" % (c["credential_id"], c["kind_label"], c["name"]), c["term"],
                     "%s %s" % ("expired" if c["result"] == "expired" else "expires", long_date(c["expires_on"])),
                     "notice window %s days" % c["notice_window_days"], CREDENTIAL_RESULTS[c["result"]], c["sentence"] + beside(c["credential_id"])))
    return rows


def render_reply(partner, measure, reading, saved):
    """The reply for the supplier manager. Every result, figure and sentence of a measure is the system's; the points are
    the reader's, each with its words. It is written only when the system says the review was applied and the draft
    holds the body that was built, with the system's own measure the measure that was read."""
    whole = checked_partner(partner, measure)
    reading = _reading(reading, whole)
    body, saved, m = save_body(reading, partner, measure), _loaded(saved), whole["measured"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    pid = whole["partner_id"]
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The reinsurance and partners system did not say that the review of %s was saved. No reply was written." % pid)
    own = draft.get("measured_by_the_system")
    kept = [{k: f.get(k) for k in ("item", "result", "evidence")} for f in draft.get("findings") or [] if isinstance(f, dict)]
    # The system keeps a part of the reading only when it holds something, so an empty list is stored as no key.
    others = [k for k in body if k != "findings"]
    if kept != body["findings"] or [draft.get(k, [] if isinstance(body[k], list) else None) for k in others] != [body[k] for k in others] \
            or not isinstance(own, dict) or [own.get(k) for k in MEASURE_FIELDS] != [m[k] for k in MEASURE_FIELDS]:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built, or the system's own measure stored "
                         "with it is not the measure that was read. No reply was written. Read the reviews saved on the partner before "
                         "relying on any of them." % (pid, draft["version"]))
    decide = {"within": "There is nothing for the supplier manager to decide.",
              "cannot_tell": "A person must get the missing figure before the service level can be measured. Nothing is assumed."}.get(
        m["overall"], "The supplier manager decides what follows from this review.")
    read = "Read: %s." % ", ".join(reading["read"]) if reading["read"] else "Read: no document of the month is on file for this partner."
    if reading["points"]:
        look = "For the supplier manager to look at, beside the measures, which no result changes: %s" % " ".join(
            "%d. Beside %s: %s" % (k, p["item"], _said_with(p["note"], p["quotes"])) for k, p in enumerate(reading["points"], start=1))
    else:
        look = "The documents show nothing beside the measures."
    out = ["Summary", first_line(whole), "Overall: %s." % m["overall_label"], reason_line(whole), read, look]
    if reading["instructions"]:
        out.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["source"], x["quote"]) for x in reading["instructions"]))
    out += [decide, "Saved: the review was saved as version %s." % draft["version"],
            "", "Draft partner review. For the supplier manager. Not issued.", "",
            "| # | Item | Term | Measured | Limit | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out = [_plain(x) if x and not x.startswith("|") else x for x in out]
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(table_rows(whole, reading), start=1)]
    reply = "\n".join(out + ["", proposal_line(whole)])
    quoted = [q["quote"] for p in reading["points"] for q in p["quotes"]] + [x["quote"] for x in reading["instructions"]]
    rest = reply
    for words in quoted:
        rest = rest.replace(words, " ")
    found = not_written([rest])
    if found:
        raise SystemExit("The reply for %s would hold words this form never writes (%s). No reply was written. The review was saved "
                         "as version %s." % (pid, ", ".join(found), draft["version"]))
    return reply


if __name__ == "__main__":
    # python step.py "a message that names PTN-8910"   prints the partner id
    print(find_partner_id(" ".join(sys.argv[1:])))
