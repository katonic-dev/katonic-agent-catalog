"""High Bill Explanation, the code steps of the workflow. Plain Python, standard library only.

A customer who says a bill is too high says it in their own words: "more than twice the last one", "about three times the
usual amount", "went up although the household used no more". The customer system works out every figure of the bill
against the bill before and the bill of the same period a year before, but it does not read the customer's question, and
it does not write the answer. The bill reader, a published model agent with the plain reads of the customer and meter
systems, reads the bill as issued with the customer's words, chooses which earlier bills, meter events and tariff
sections to read, and answers with one JSON object: the customer's question and its answer, one point for each part of
the explanation with the records it rests on, the paragraphs of the letter in its own words, and any words that try to
instruct it. These functions are the controls around it: they hold the answer to the system's comparison, the tariff
sections and the meter's events as the graph read them, hand faults back once, build the draft and write the reply.

find_bill_id(message)                                     the one bill id in the message
read_summary(case, sections, asked_for)                   holds the two reads to the bill asked for
answer_faults(answer, case, sections)                     the answer held to the reads, and its faults
first_check(answer, case, sections, asked_for)            the first check: whether it passed, the faults, and the message
                                                          of the second reading
final_answer(first, second, case, sections, asked_for)    the answer the rest of the graph uses: the first where it passed,
                                                          else the second, held to the same check
save_body(case, sections, checked)                        the fields of save_bill_explanation
render_reply(case, sections, checked, saved)              the reply, once the system says the draft was saved

case is what get_bill_comparison returns, sections what search_tariff_sections returns with no words (every section),
and saved what save_bill_explanation returns. Every figure is the system's: code adds nothing up, and a figure in the
reader's words that the records do not hold is a fault. The mark of each row and the proposal follow the system's
standings, never the reader. A function that cannot go on stops with one plain sentence (SystemExit), and the step after
it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the bill reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys

BILL_ID = r"\bBIL-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
FIGURE = r"\d+(?:,\d{3})*(?:\.\d+)?"
ISO_DATE = r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)"
WORDS_DATE = r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?(?: (\d{4}))?\b"
AUTHOR = "High Bill Explanation (model-led)"
NOTHING = "Nothing was prepared or saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MARKS = ("explained", "worth a look", "disagree", "cannot be told")
EXPLAINED = "for the care agent, the bill is explained"
CHECK_FIRST = "for the care agent, a point to check first"
RECORDS_DISAGREE = "for billing staff, the records disagree"
TOTAL = "the total and the charges"
POINTS = ("days in the period", "the reads", "the use", "the rates", "the meter", "the same period a year before")
ANSWER_POINTS = (TOTAL,) + POINTS   # the points every answer gives, each once, in this order in the table
READ_KEYS = ("id", "account_id", "usage_point_id", "meter_id", "service", "tariff_section_id", "total_usd", "enquiries", "reads",
             "lines", "added_by_the_utility")
WORKED_KEYS = ("this_bill", "against_the_bill_before", "against_the_same_period_a_year_before", "estimated_reads", "rates",
               "meter_flags", "points_worked_out", "overall_standing", "points_sentence")
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
FINDING_MOST = 600
PARAGRAPHS_MOST = 8
PARAGRAPH_MOST = 900
QUOTE_ENDS = " .,;:!?\"'"
DECIDES = "The care agent decides what to tell the customer and sends the letter; billing staff decide any change to a bill."
NOT_CHANGED = "This letter does not change your bill."
LAST_PARAGRAPH = "If you have a question about this bill, please ask our care agent. " + NOT_CHANGED
# What the letter never says: a credit, a refund or a cancelled bill; a change made to the bill; a leak named as found or
# as the cause; one of two reads that disagree named as the right one.
NO_OFFER = r"\b(?:credit|credits|credited|refund|refunds|refunded|discount|discounts|waive|waived|compensation|compensate|cancel|cancels|cancelled|canceled)\b"
NO_CHANGE = (r"\b(?:we|it|your bill|the bill|this bill) (?:will|shall|have|has|is going to)(?: be| been)? (?:change|changed|correct|"
             r"corrected|reduce|reduced|lower|lowered|amend|amended|reissue|reissued|re-issue|re-issued)\b")
NO_LEAK = (r"\b(?:a |the )?leaks? (?:was|were|has been|have been|is|are) (?:found|detected|confirmed|present)\b|\bfound a leak\b|"
           r"\bthere is a leak\b|\byou have a leak\b|\b(?:caused|explained) by a leak\b|\b(?:due to|because of) a leak\b|"
           r"\b(?:the|a) leak (?:caused|explains|accounts for)\b|\bleak at (?:your|the) (?:property|home|premises)\b")
NO_CHOICE = (r"\b(?:the )?(?:right|correct|wrong|incorrect|true) (?:read|reading)\b|\b(?:read|reading) (?:is|was) (?:right|correct|"
             r"wrong|incorrect)\b")
NO_ESTIMATE = r"\bestimated\b|\bcatch-up\b|\bcatch up\b|\bcatches up\b"
NO_RATE_CHANGE = r"\brate (?:changed|rose|went up|increased)\b|\bnew rate\b|\bchange of (?:the )?rate\b|\brate change\b"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools and "
          "copy the words exactly as it writes them. Where a figure or a date was refused, take it out or give it exactly as "
          "the records give it. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes and quotation marks."""
    text = str(value if value is not None else "").replace("|", "/")
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        text = text.replace(curly, straight)
    return " ".join(text.split())


def _capital(text):
    return text[:1].upper() + text[1:]


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def when(iso):
    """2026-11-29T10:20 as 29 Nov 2026 at 10:20, and 2026-11-26 as 26 Nov 2026."""
    day = "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])
    return day + (" at " + iso[11:16] if len(iso) >= 16 else "")


def money(amount):
    """An amount as the system writes it: USD, a comma between thousands and two decimals."""
    return "USD {:,.2f}".format(amount)


def _units(n, unit):
    return "{:,} {}".format(n, unit if unit == "kWh" or n == 1 else unit + "s")


def find_bill_id(message):
    """The one bill id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(BILL_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one bill by its id, for example BIL-5101. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


# ---------------------------------------------------------------- the reads of the graph

def _point(case, what):
    return next((p for p in case["added_by_the_utility"]["points_worked_out"] if p.get("what_changed") == what), None)


def _bill_before(case):
    return case["added_by_the_utility"]["against_the_bill_before"].get("bill")


def _year_before(case):
    return case["added_by_the_utility"]["against_the_same_period_a_year_before"].get("bill")


def checked_read(case, asked_for=""):
    """The read of the bill's comparison, held to the bill asked for and to the parts the checks are made from."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("id"):
        raise SystemExit("The read of the bill did not come back as one bill. %s" % NOTHING)
    if asked_for and case["id"] != asked_for:
        raise SystemExit("The message names %s and the bill that was read is %s. %s" % (asked_for, case["id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in case] + [k for k in WORKED_KEYS if k not in (case.get("added_by_the_utility") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks are made from. %s" % (case["id"], ", ".join(missing), NOTHING))
    worked = case["added_by_the_utility"]
    given = [p.get("what_changed") for p in worked["points_worked_out"]]
    wrong = ["%s (%s)" % (p.get("what_changed"), p.get("standing")) for p in worked["points_worked_out"]
             if p.get("standing") not in MARKS or not p.get("sentence")]
    if wrong or given != list(POINTS) or worked["overall_standing"] not in MARKS:
        raise SystemExit("The read of %s does not give the six points of the comparison, each with a standing in the words of "
                         "the marks: %s. %s" % (case["id"], ", ".join(wrong) or ", ".join(str(g) for g in given), NOTHING))
    return case


def checked_sections(case, sections):
    """The read of the tariff sections: every section, each once with its text, the bill's own among them. By id."""
    sections = _loaded(sections)
    items = sections.get("items") if isinstance(sections, dict) else sections
    if not isinstance(items, list):
        raise SystemExit("The read of the tariff sections did not come back as a list. %s" % NOTHING)
    by_id = {}
    for item in items:
        if not isinstance(item, dict) or not item.get("id") or not _plain(item.get("text")) or item["id"] in by_id:
            raise SystemExit("The read of the tariff sections gives a section with no id or no text, or one twice. %s" % NOTHING)
        by_id[item["id"]] = item
    if case["tariff_section_id"] not in by_id:
        raise SystemExit("The read of the tariff sections does not hold %s, the section %s names. %s"
                         % (case["tariff_section_id"], case["id"], NOTHING))
    return by_id


def read_summary(case, sections, asked_for=""):
    """What the step that checks the reads hands on: the bill, its tariff section and the sections read."""
    case = checked_read(case, asked_for)
    by_id = checked_sections(case, sections)
    return {"bill_id": case["id"], "tariff_section_id": case["tariff_section_id"], "sections": list(by_id)}


# ---------------------------------------------------------------- what the records hold, for the checks

def _events(case):
    return case["added_by_the_utility"]["meter_flags"].get("events_in_the_period") or []


def _bill_text(bill):
    return " ".join(_plain(line.get("description")) for line in (bill or {}).get("lines") or [])


def record_texts(case, by_id):
    """Every record the answer may cite, by id, with the text a quote from it is held to (empty where it has none)."""
    worked = case["added_by_the_utility"]
    this = worked["this_bill"]
    out = {case["id"]: _bill_text(case)}
    for bill in (_bill_before(case), _year_before(case)):
        if bill:
            out[bill["id"]] = _bill_text(bill)
            for side in ("opening_read", "closing_read"):
                out.setdefault(bill[side]["read_id"], "")
    for bill_id in worked["estimated_reads"].get("estimated_bills") or []:
        out.setdefault(bill_id, "")
    for side in ("opening_read", "closing_read"):
        out.setdefault(this[side]["read_id"], "")
    last = worked["estimated_reads"].get("last_actual_read") or {}
    if last.get("read_id"):
        out.setdefault(last["read_id"], "")
    flags = worked["meter_flags"]
    out[flags["meter_id"]] = ""
    for differ in flags.get("reads_that_differ") or []:
        out.setdefault(differ["meter_read_id"], "")
    for event in _events(case):
        out[event["id"]] = _plain(event.get("text"))
    for enquiry in case["enquiries"]:
        out[enquiry["id"]] = _plain(enquiry.get("customer_said"))
    for section_id, section in by_id.items():
        out[section_id] = _plain(section["text"])
    return out


def _record_dump(case, by_id):
    return json.dumps(case, ensure_ascii=False) + " " + " ".join(_plain(s["text"]) for s in by_id.values())


def _numbers(text):
    """Every figure of a text, ids and dates left out, each as written and as a number: USD 2,400 and 2,400.00 are the
    same figure, and so are -2.3 and +2.3."""
    text = re.sub(ANY_ID, " ", text)
    text = re.sub(ISO_DATE, " ", text)
    text = re.sub(WORDS_DATE, " ", text)
    text = re.sub(r"\b\d{1,2}:\d{2}\b", " ", text)
    return [(f, float(f.replace(",", ""))) for f in re.findall(FIGURE, text)]


def held_figures(case, by_id):
    """Every figure the records hold, as numbers."""
    return {value for _, value in _numbers(_record_dump(case, by_id))}


def held_dates(case, by_id):
    """Every date the records hold, as (day, month, year)."""
    dump = _record_dump(case, by_id)
    out = {(int(d), int(m), int(y)) for y, m, d in re.findall(ISO_DATE, dump)}
    out |= {(int(d), MONTHS.index(m[:3]) + 1, int(y)) for d, m, y in re.findall(WORDS_DATE, dump) if y}
    return out


def _text_faults(where, text, figures, dates, faults):
    """A figure or a date in the reader's own words that the records do not hold, and a date not written in words."""
    if re.search(ISO_DATE, text):
        faults.append("%s writes a date as figures (%s): write it as day, month and year" % (where, re.search(ISO_DATE, text).group(0)))
    for d, m, y in re.findall(WORDS_DATE, text):
        day, month = int(d), MONTHS.index(m[:3]) + 1
        if not [x for x in dates if x[0] == day and x[1] == month and (not y or x[2] == int(y))]:
            faults.append("%s gives the date %s %s%s, which the records do not hold" % (where, d, m, " " + y if y else ""))
    for written, value in _numbers(text):
        if value not in figures:
            faults.append("%s gives the figure %s, which is found nowhere in the records" % (where, written))


def _said_plainly(pattern, text):
    """The first place a text says what the pattern names, leaving out a place where it is denied just before: "no rate
    changed" and "neither is the right read" say nothing of the kind."""
    for found in re.finditer(pattern, text):
        if not re.search(r"\b(?:no|not|never|neither|nor|without)\b|n't\b", text[max(0, found.start() - 25):found.start()]):
            return found.group(0)
    return ""


def _rule_faults(where, text, case, faults, letter=False):
    """The rules every sentence of the reader keeps: no credit or cancelled bill offered in the letter, no change to the
    bill promised, no leak named as found or as a cause, neither of two reads that disagree chosen, no estimate where
    both reads are actual, no change of rate where none changed."""
    worked = case["added_by_the_utility"]
    low = text.lower()
    if letter and re.search(NO_OFFER, low):
        faults.append('%s offers or names a credit, a refund, a discount, a waiver or a cancelled bill ("%s"): billing staff '
                      'decide any change to a bill' % (where, re.search(NO_OFFER, low).group(0)))
    if re.search(NO_CHANGE, low):
        faults.append('%s says the bill will be changed ("%s"): billing staff decide any change to a bill'
                      % (where, re.search(NO_CHANGE, low).group(0)))
    if re.search(NO_LEAK, low):
        faults.append('%s names a leak as found or as the cause ("%s"): the records name no cause' % (where, re.search(NO_LEAK, low).group(0)))
    if _said_plainly(NO_CHOICE, low):
        faults.append('%s calls a read right or wrong ("%s"): where two reads disagree, both stand and neither is chosen'
                      % (where, _said_plainly(NO_CHOICE, low)))
    this = worked["this_bill"]
    if this["opening_read"]["kind"] == "actual" and this["closing_read"]["kind"] == "actual" and _said_plainly(NO_ESTIMATE, low):
        faults.append('%s speaks of an estimate ("%s"), and both reads of %s are actual' % (where, _said_plainly(NO_ESTIMATE, low), case["id"]))
    if not worked["rates"].get("changes_inside_the_period") and _said_plainly(NO_RATE_CHANGE, low):
        faults.append('%s speaks of a change of rate ("%s"), and no rate of %s changed inside the period'
                      % (where, _said_plainly(NO_RATE_CHANGE, low), case["tariff_section_id"]))


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, record, faults):
    """A quote must be one run of words of the record it is said to come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not text:
        faults.append("%s quotes %s, which has no words to quote" % (where, record))
    elif not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the quote of %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in text:
        faults.append("the quote of %s is not in %s word for word: %r" % (where, record, bare))
    return bare


# ---------------------------------------------------------------- the reader's answer

def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    if isinstance(text, dict):
        answer = text
    else:
        text = str(text or "")
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise SystemExit("The bill reader did not answer with one JSON object. %s" % NOTHING)
        try:
            answer = json.loads(text[start:end + 1])
        except ValueError:
            raise SystemExit("The bill reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The bill reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _name(value):
    """A point as the reader gives it, in plain lower-case words."""
    return _plain(str(value if value is not None else "").replace("_", " ")).lower().rstrip(".")


def _ids(value):
    items = value if isinstance(value, list) else [value] if isinstance(value, str) else []
    out = []
    for item in items:
        for found in re.findall(ANY_ID, _plain(item).upper()) or [_plain(item).upper()]:
            if found and found not in out:
                out.append(found)
    return out


def _required(case):
    """For each point, the figures and the records the system gives that a right answer cannot leave out."""
    worked = case["added_by_the_utility"]
    this, before, year = worked["this_bill"], _bill_before(case), _year_before(case)
    catch, rates, flags = worked["estimated_reads"], worked["rates"], worked["meter_flags"]
    need = {p: {"figures": [], "records": []} for p in ANSWER_POINTS}
    need[TOTAL]["figures"] = [this["total_usd"]] + ([before["total_usd"]] if before else [])
    need[TOTAL]["records"] = [case["id"]] + ([before["id"]] if before else [])
    need["days in the period"]["figures"] = [this["days"]] + ([before["days"]] if before else [])
    if catch.get("applies"):
        need["the reads"]["figures"] = [catch["catch_up"], catch["catch_up_usd_at_the_rate"]]
        need["the reads"]["records"] = list(catch.get("estimated_bills") or [])
    need["the use"]["figures"] = [this["consumption"]]
    need["the rates"]["records"] = [rates["tariff_section_id"]]
    if rates.get("effect_of_the_change"):
        need["the rates"]["figures"] = [rates["effect_of_the_change"]["added_by_the_change_usd"]]
    need["the meter"]["records"] = [flags["meter_id"]]
    events = [e for e in _events(case) if e.get("kind") == "continuous flow"]
    if flags.get("continuous_flow_days"):
        need["the meter"]["figures"] = [flags["continuous_flow_days"]]
        need["the meter"]["records"] += [events[0]["id"], events[-1]["id"]] if events else []
    for differ in flags.get("reads_that_differ") or []:
        need["the meter"]["figures"] += [differ["bill_says"], differ["meter_system_holds"]]
        need["the meter"]["records"].append(differ["meter_read_id"])
    if year:
        need["the same period a year before"]["records"] = [year["id"]]
    return need


def answer_faults(answer, case, by_id):
    """The reader's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence: an
    answer that is not one JSON object, a part missing, a point left out, given twice or off the list, a record the
    comparison does not hold, a quote that is not in its record, a figure or a date the records do not hold, a figure or
    a record the system gives for a point and the answer leaves out, the customer's question left unanswered, and a
    sentence that breaks a rule of the letter. It stops nothing: the caller decides."""
    try:
        answer = read_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    texts = record_texts(case, by_id)
    figures, dates = held_figures(case, by_id), held_dates(case, by_id)
    worked = case["added_by_the_utility"]
    faults = []
    if _plain(answer.get("bill", case["id"])).upper() != case["id"]:
        faults.append("the answer is about %s, not %s" % (answer.get("bill"), case["id"]))

    def cited(where, value):
        ids = _ids(value)
        for found in ids:
            if found not in texts:
                faults.append("%s names %s, which is not a record of this bill's comparison, its meter's events in the "
                              "period, its enquiries or the tariff sections" % (where, found))
        return [x for x in ids if x in texts]

    def held(where, text, letter=False):
        text = _plain(text)
        _text_faults(where, text, figures, dates, faults)
        _rule_faults(where, text, case, faults, letter)
        return text

    # the customer's question, and the reader's answer to it
    question = answer.get("question")
    checked_question = None
    if case["enquiries"]:
        if not isinstance(question, dict):
            faults.append("the part question is missing: the bill has an enquiry, and the customer's question is to be answered")
        else:
            enquiry = _plain(question.get("enquiry")).upper()
            said = {e["id"]: _plain(e.get("customer_said")) for e in case["enquiries"]}
            if enquiry not in said:
                faults.append("the question names %s, which is not an enquiry on %s" % (enquiry or "no enquiry", case["id"]))
            else:
                quote = _quoted(question.get("quote"), said[enquiry], "the question", enquiry, faults)
                reply = _plain(question.get("answer"))
                if not reply:
                    faults.append("the question has no answer")
                elif len(reply) > FINDING_MOST:
                    faults.append("the answer to the question is longer than %d characters" % FINDING_MOST)
                held("the answer to the question", reply, letter=True)
                checked_question = {"enquiry": enquiry, "quote": quote, "answer": reply}

    # one point for each part of the explanation, each with the records it rests on
    points = answer.get("points")
    if not isinstance(points, list):
        faults.append("the part points is %s" % ("missing" if points is None else "not a list"))
        points = []
    need = _required(case)
    checked_points = {}
    for k, item in enumerate(points, start=1):
        if not isinstance(item, dict):
            faults.append("point %d is not an object" % k)
            continue
        name = _name(item.get("point"))
        where = "the point %s" % (name or k)
        if name not in ANSWER_POINTS:
            faults.append('point %d is "%s", which is not one of: %s' % (k, item.get("point"), ", ".join(ANSWER_POINTS)))
            continue
        if name in checked_points:
            faults.append("the point %s is given twice" % name)
            continue
        records = cited(where, item.get("records"))
        if not records:
            faults.append("%s names no record it rests on" % where)
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        elif len(finding) > FINDING_MOST:
            faults.append("%s is longer than %d characters" % (where, FINDING_MOST))
        held(where, finding)
        quote = ""
        if _plain(item.get("quote")):
            source = next((r for r in records if texts.get(r) and _bare(item.get("quote")) in texts[r]),
                          next((r for r in records if texts.get(r)), records[0] if records else ""))
            quote = _quoted(item.get("quote"), texts.get(source, ""), where, source or "no record", faults)
        given = {value for _, value in _numbers(finding)}
        for value in need[name]["figures"]:
            if abs(value) not in given:
                faults.append("%s leaves out %s, which the system gives for it" % (where, "{:,}".format(value) if isinstance(value, int) else "{:,.2f}".format(value)))
        for record in need[name]["records"]:
            if record not in records:
                faults.append("%s does not name %s, which the system gives for it" % (where, record))
        if name == "the reads" and worked["estimated_reads"].get("closing_estimated") and "estimat" not in finding.lower():
            faults.append("%s does not say that the closing read of %s was estimated" % (where, case["id"]))
        checked_points[name] = {"point": name, "records": records, "finding": finding, "quote": quote}
    for name in ANSWER_POINTS:
        if name not in checked_points and name not in [_name(x.get("point")) for x in points if isinstance(x, dict)]:
            faults.append("the point %s is not given" % name)

    # the letter, paragraph by paragraph, in the reader's words
    letter = answer.get("letter")
    if isinstance(letter, str):
        letter = [p for p in re.split(r"\n\s*\n", letter)]
    if not isinstance(letter, list):
        faults.append("the part letter is %s" % ("missing" if letter is None else "not a list of paragraphs"))
        letter = []
    paragraphs = [_plain(p) for p in letter if _plain(p)]
    if paragraphs and re.match(r"^(?:dear|hello|hi)\b", paragraphs[0].lower()) and len(paragraphs[0]) <= 40:
        paragraphs = paragraphs[1:]
    while paragraphs and len(paragraphs[-1]) <= 60 and re.match(r"^(?:customer care|yours|kind regards|regards|best)", paragraphs[-1].lower()):
        paragraphs = paragraphs[:-1]
    paragraphs = [_plain(p.replace(NOT_CHANGED, "")) for p in paragraphs]
    paragraphs = [p for p in paragraphs if p]
    if not paragraphs:
        faults.append("the letter has no paragraph")
    if len(paragraphs) > PARAGRAPHS_MOST or [p for p in paragraphs if len(p) > PARAGRAPH_MOST]:
        faults.append("the letter has more than %d paragraphs or a paragraph longer than %d characters" % (PARAGRAPHS_MOST, PARAGRAPH_MOST))
    whole = " ".join(paragraphs)
    for k, paragraph in enumerate(paragraphs, start=1):
        held("paragraph %d of the letter" % k, paragraph, letter=True)
        for found in sorted(set(re.findall(ANY_ID, paragraph))):
            if found != case["id"] and not found.startswith("TS-"):
                faults.append("paragraph %d of the letter names %s: the letter names only the bill and a tariff section" % (k, found))
    letter_figures = {value for _, value in _numbers(whole)}
    catch, rates, flags = worked["estimated_reads"], worked["rates"], worked["meter_flags"]
    if paragraphs and catch.get("applies") and float(catch["catch_up"]) not in letter_figures:
        faults.append("the letter does not give the %s the estimated bills missed, which accounts for the bill"
                      % _units(catch["catch_up"], worked["this_bill"]["unit"]))
    if paragraphs and rates.get("effect_of_the_change") and rates["effect_of_the_change"]["added_by_the_change_usd"] not in letter_figures:
        faults.append("the letter does not give the %s the change of rate adds" % money(rates["effect_of_the_change"]["added_by_the_change_usd"]))
    if paragraphs and flags.get("continuous_flow_days") and not ("continuous" in whole.lower() and "pipe" in whole.lower()):
        faults.append("the letter does not say that the meter recorded continuous flow and ask the customer to check the pipes on "
                      "their side of the meter")
    for differ in flags.get("reads_that_differ") or []:
        shown = [v for v in (differ["bill_says"], differ["meter_system_holds"]) if float(v) in letter_figures]
        if len(shown) == 1:
            faults.append("the letter gives one of the two reads that disagree (%s) and not the other: give both or neither" % "{:,}".format(shown[0]))

    # words in a record that try to instruct the reader
    instructions = answer.get("instructions", [])
    if not isinstance(instructions, list):
        faults.append("the part instructions is not a list")
        instructions = []
    checked_instructions = []
    for k, item in enumerate(instructions, start=1):
        where = "instruction %d" % k
        if not isinstance(item, dict):
            faults.append("%s is not an object" % where)
            continue
        records = cited(where, item.get("record"))
        if len(records) != 1:
            faults.append("%s names no record, or more than one" % where)
            continue
        quote = _quoted(item.get("quote"), texts[records[0]], where, records[0], faults)
        finding = _plain(item.get("finding"))
        if not finding:
            faults.append("%s says nothing in its finding" % where)
        checked_instructions.append({"record": records[0], "quote": quote, "finding": finding})

    checked = {"bill": case["id"], "question": checked_question,
               "points": [checked_points[p] for p in ANSWER_POINTS if p in checked_points],
               "letter": paragraphs, "instructions": checked_instructions}
    return checked, faults


def check_answer(answer, case, sections, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    case = checked_read(case, asked_for)
    by_id = checked_sections(case, sections)
    checked, faults = answer_faults(answer, case, by_id)
    if faults:
        raise SystemExit("The bill reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(bill_id):
    """The message the bill reader was handed, word for word, as the agent step gives it."""
    return "Explain bill %s." % bill_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, sections, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    case = checked_read(case, asked_for)
    by_id = checked_sections(case, sections)
    _, faults = answer_faults(answer, case, by_id)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["id"]), answer, faults)}


def final_answer(first, second, case, sections, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = checked_read(case, asked_for)
    by_id = checked_sections(case, sections)
    checked, faults = answer_faults(first, case, by_id)
    if not faults:
        return checked
    return check_answer(second, case, sections, asked_for, again=True)


# ---------------------------------------------------------------- the draft and the reply

def _row(what, shows, source, mark):
    return {"what_changed": _plain(what), "what_the_records_show": _plain(shows) or "-", "source": _plain(source) or "-", "mark": mark}


def explanation_rows(case, checked):
    """One row for each point of the reader's answer, in the order of the table: the reader's finding with its words and
    records, and the mark the system gives the point. The row on the total takes the mark of the use."""
    rows = []
    for point in checked["points"]:
        system = _point(case, "the use" if point["point"] == TOTAL else point["point"])
        shows = point["finding"] + (' "%s"' % point["quote"] if point["quote"] else "")
        rows.append(_row(_capital(point["point"]), shows, "; ".join(point["records"]), system["standing"]))
    return [dict({"number": n}, **row) for n, row in enumerate(rows, start=1)]


def proposal(case):
    standing = case["added_by_the_utility"]["overall_standing"]
    return RECORDS_DISAGREE if standing == "disagree" else EXPLAINED if standing == "explained" else CHECK_FIRST


def letter_text(checked):
    """The letter: the reader's paragraphs between the greeting and the last paragraph, which says once that the letter
    does not change the bill."""
    return "\n\n".join(["Dear customer,"] + checked["letter"] + [LAST_PARAGRAPH, "Customer care"])


def _explained(case, what):
    point = _point(case, what)
    return bool(point) and point["standing"] == "explained"


def _causes(case):
    """The changes the system marks explained that account for the bill, each as a phrase with the system's figures."""
    worked = case["added_by_the_utility"]
    this, against, catch, rates = worked["this_bill"], worked["against_the_bill_before"], worked["estimated_reads"], worked["rates"]
    out = []
    days = against.get("days_change")
    if _explained(case, "days in the period") and days:
        out.append("a period of %d days, %d %s %s than the bill before" % (this["days"], abs(days), "day" if abs(days) == 1 else "days",
                                                                            "more" if days > 0 else "fewer"))
    if _explained(case, "the reads") and catch.get("applies"):
        out.append("%s (%s) of use the estimated bills missed, which the actual read of %s catches up" % (
            _units(catch["catch_up"], this["unit"]), money(catch["catch_up_usd_at_the_rate"]), when(this["closing_read"]["read_on"])))
    effect = rates.get("effect_of_the_change")
    changes = rates.get("changes_inside_the_period") or []
    if _explained(case, "the rates") and effect and changes:
        out.append("the change of the %s rate of %s on %s, which adds %s" % (changes[0]["charge"], rates["tariff_section_id"],
                                                                            when(changes[0]["from"]), money(effect["added_by_the_change_usd"])))
    return out


def summary_lines(case, checked):
    """The summary for the care agent; the Saved line follows once the system has said the draft was saved."""
    worked = case["added_by_the_utility"]
    this = worked["this_bill"]
    lines = ["%s, %s: %s at %s, %s, %s." % (case["id"], case["service"], case["account_id"], case["usage_point_id"],
                                             this["period_written"], money(case["total_usd"]))]
    asked = ["%s, logged %s by %s: %s" % (e["id"], when(e["logged_at"]), e.get("channel", ""), _plain(e.get("customer_said")))
             for e in case["enquiries"]]
    lines.append("; ".join(asked) if asked else "No enquiry is logged on the bill.")
    question = checked.get("question")
    if question:
        lines.append('The customer\'s question (%s): "%s". The reader\'s answer: %s' % (question["enquiry"], question["quote"], question["answer"]))
    not_explained = [p for p in worked["points_worked_out"] if p["standing"] != "explained"]
    shows = "The system: " + worked["points_sentence"]
    if worked["overall_standing"] == "explained":
        causes = _causes(case)
        if causes:
            shows += " The change comes from " + " and ".join(causes) + "."
    else:
        shows += " " + " ".join("%s: %s" % (_capital(p["what_changed"]), p["sentence"]) for p in not_explained)
    lines.append(shows)
    decide = DECIDES
    if worked["overall_standing"] == "disagree":
        decide += (" To settle first: the read on the bill and the read the meter system holds differ; neither read is chosen, and "
                   "billing staff settle which one stands.")
    elif worked["overall_standing"] != "explained":
        decide += " To check first: %s." % ", ".join(p["what_changed"] for p in not_explained if p["standing"] != "cannot be told"
                                                     or p["what_changed"] != "the same period a year before")
    lines.append(decide)
    if checked["instructions"]:
        lines.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["record"], x["quote"]) for x in checked["instructions"]))
    return [_plain(line) for line in lines]


def _checked(checked, case):
    checked = _loaded(checked)
    if not isinstance(checked, dict) or checked.get("bill") != case["id"]:
        raise SystemExit("The checked answer is not about %s. %s" % (case["id"], NOTHING))
    return checked


def save_body(case, sections, checked):
    """The fields of save_bill_explanation, each given to the Tool step as its own argument."""
    case = checked_read(case)
    checked_sections(case, sections)
    checked = _checked(checked, case)
    return {"bill_id": case["id"], "rows": explanation_rows(case, checked), "letter": letter_text(checked), "proposal": proposal(case),
            "summary": "\n".join(summary_lines(case, checked)), "drafted_by": AUTHOR}


def render_reply(case, sections, checked, saved):
    """The reply in the shape the care desk reads, written only when the system says the draft that was built was saved."""
    case, saved = checked_read(case), _loaded(saved)
    checked = _checked(checked, case)
    body = save_body(case, sections, checked)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The customer system did not say that the explanation of %s was saved. No reply was written. %s"
                         % (case["id"], (saved or {}).get("message", "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k != "drafted_by"}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved explanation of %s, version %s, does not hold the explanation that was built. No reply was written. "
                         "Read the explanations on the bill before relying on any of them." % (case["id"], draft["version"]))
    out = ["Summary"] + summary_lines(case, checked) + [
        "Saved: version %s of the explanation is saved as a draft. The bill is unchanged." % draft["version"],
        "", "Draft bill explanation. For the care agent. Not issued.", "",
        "| # | What changed | What the records show | Source | Mark |", "|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s |" % (r["number"], r["what_changed"], r["what_the_records_show"], r["source"], r["mark"])
            for r in body["rows"]]
    out += ["", "The letter to the customer", body["letter"]]
    return "\n".join(out + ["", "Proposal: " + body["proposal"]])


if __name__ == "__main__":
    # python step.py case.json sections.json answer.json   prints the body of the save
    # python step.py "a message that names BIL-5101"         prints the bill id
    if len(sys.argv) == 4 and sys.argv[1].endswith(".json"):
        case, sections = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3]]
        answer = open(sys.argv[3], encoding="utf-8").read()
        print(json.dumps(save_body(case, sections, check_answer(answer, case, sections)), indent=1))
    else:
        print(find_bill_id(" ".join(sys.argv[1:])))
