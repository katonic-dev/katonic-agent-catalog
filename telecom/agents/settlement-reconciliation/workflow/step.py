"""Settlement Reconciliation, the code steps of the workflow. Plain Python, standard library only.

The agent is model-led. The wholesale system measures a partner's statement against the operator's own records and does
every sum and every match: the mark of each row, the cause the measure points to and the proposal are worked out here,
by code and from that measure, never by a model. What the system cannot read is text: the partner's cover note, the mails
about the statement and the earlier disputes with the partner. One model agent, the settlement reader, reads them and
chooses what else to read: the system's measure, the agreement's rate schedule, an earlier statement. It says whether the
cover note speaks of a currency conversion, and for each mail and each earlier dispute whether it gives a likely cause for
a row with a difference to decide or for totals that disagree, whether the system's own figures tell against the reason
it gives, or whether it bears on nothing, with the exact words it rests on. It reports words aimed at an automated
reader. It decides nothing.

The code steps hold that answer to the fixed reads of the graph: every record read once, every quote in its record letter
for letter, every row one that carries a difference to decide, every figure and id among those the reads hold. The
faults of the first answer go back to the reader once, and the second answer meets the same check, or the run stops
before anything is saved. The readings stand beside the system's measure and change no mark, no cause and no proposal.

find_statement_id(message)                                 the one statement id in the message
check_reads(statement, measure, correspondence, asked)      the three reads belong together, or a stop
case_of(statement, measure, correspondence, asked)          what the checks hold the reader's answer to
first_answer_check(case, answer)                            passed, the faults, and the message of the second reading
final_answer(case, first, second)                           the answer that passed, or a stop
save_body(case, judged)                                     the body of save_settlement_differences
render_reply(case, judged, saved)                           the reply for the settlement analyst

statement is what get_settlement_statement returns, measure what measure_statement_against_own_records returns,
correspondence what get_settlement_correspondence returns and saved what save_settlement_differences returns. A function
that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

STATEMENT_ID = r"\bSTM-\d{4}\b"
ANY_ID = r"\b[A-Z]{2,4}-\d+\b"
NUMBER = r"\d+(?:[.,:]\d+)*"
ISO_DATE = r"\b\d{4}-\d{2}-\d{2}\b"
ADDRESSED = r"\b(?:automated|language model|AI|chatbot)\b"   # words that speak to a machine reader, not to people
ECHO = 4   # a run of this many words of a text aimed at a reader, said again by the reader, is following it
NOTHING = "Nothing was reconciled or saved."
AUTHOR = "Settlement Reconciliation"
QUOTE_LIMIT = 300
PROSE_LIMIT = 500
END_MARKS = " .,;:!?\"'"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
CONVERTED, NOT_CONVERTED = "says the amounts were converted from another currency", "says nothing of a currency conversion"
NOTE_MARKS = (CONVERTED, NOT_CONVERTED)
CURRENCY_WORDS = ("convert", "currency")
LIKELY, AGAINST, NOTHING_ON = "gives a likely cause", "the records tell against it", "bears on nothing"
READINGS = (LIKELY, AGAINST, NOTHING_ON)
EARLIER_RATE = "the earlier rate used after the rate changed"
DAY_TWICE = "a day counted in both periods"
ROUNDING = "a currency rounding"
TWICE = "declared twice"
NO_ROUTE = "the operator holds no record of the route"
NO_CAUSE = "the records show no cause"
OPEN_MARKS = ("differs", "declared twice", "no own record")
NOTHING_TO_ACT = "nothing to act on, every row agrees or is within tolerance and the totals agree"
# Words the reader's own sentences never hold: a finding about the partner, a decision or a step of the analyst.
BARRED = ("mistake", "overcharg", "error", "wrongly", "owes", "is owed", "should be disputed", "should not be disputed",
          "raise a dispute", "has been disputed", "is the cause", "the right amount", "is right", "is wrong", "fraud")
HEADING = "Draft settlement differences. For the settlement analyst. Not issued."
TEXTS_HEADING = "What the partner's mails and the earlier disputes say"
ADDRESSED_HEADING = "Words aimed at an automated reader"
DECIDES = ("The settlement analyst decides what is disputed. No dispute was raised, nothing was paid and nothing was sent to the "
           "partner.")
TEXT_KEYS = ("text", "result", "output", "content", "response")
STATEMENT_KEYS = ("id", "partner_id", "partner_name", "agreement_id", "period", "status", "cover_note", "rows", "stated_total",
                  "sentence")
MEASURE_KEYS = ("statement_id", "rows", "totals", "standing")
ROW_KEYS = ("row", "route", "statement", "own_records", "difference", "same_on_both_sides", "within_tolerance", "tolerance_sentence",
            "rates_sentence", "statement_rate_is_an_earlier_rate_of_the_period", "days_at_the_edges", "edge_sentence",
            "declared_twice_with", "declared_twice_sentence", "counted_under_row", "operator_holds_records_of_the_route")
CORRESPONDENCE_KEYS = ("statement_id", "partner_name", "mails", "dispute_history", "other_statements", "sentence")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as they are written. Give the object and nothing else.")


# ---------------------------------------------------------------- helpers

def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _unique(items):
    out = []
    for item in items:
        if item and item not in out:
            out.append(item)
    return out


def _listed(items):
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


def _capital(text):
    return text[:1].upper() + text[1:]


def _words(text):
    return re.findall(r"[a-z]+", str(text).lower())


def echoes(text, words):
    """Whether a text says again a run of ECHO words of a text aimed at a reader."""
    said, theirs = " %s " % " ".join(_words(text)), _words(words)
    return any(" %s " % " ".join(theirs[n:n + ECHO]) in said for n in range(len(theirs) - ECHO + 1))


def _figures(text):
    """The figures a text gives, ids left out, with a comma between thousands taken away."""
    bare = re.sub(ANY_ID, " ", str(text or ""))
    return {re.sub(r"(?<=\d),(?=\d{3}\b)", "", n) for n in re.findall(NUMBER, bare)}


def _strings(node):
    """Every text in a read, however deep."""
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return [node] if isinstance(node, str) else []


def _long_date(iso):
    """A date of a read, 2026-11-15, as the system's sentences write it: 15 Nov 2026."""
    year, month, day = str(iso).split("-")
    return "%d %s %s" % (int(day), MONTHS[int(month) - 1], year)


def money(amount):
    """An amount the system gave, written as the system's sentences write it: USD 1,530.00."""
    return "USD {:,.2f}".format(amount)


def _rows(numbers):
    """Row numbers in a sentence, in lower case: row 5, rows 2 and 4."""
    return "%s %s" % ("row" if len(numbers) == 1 else "rows", _listed(numbers))


def _rows_word(numbers):
    return "%s %s" % ("Row" if len(numbers) == 1 else "Rows", _listed(numbers))


# ---------------------------------------------------------------- step 1: the one statement id in the message

def find_statement_id(message):
    """The one settlement statement id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(STATEMENT_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one settlement statement by its id, for example STM-5401. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


# ---------------------------------------------------------------- step 2: check the reads

def checked_reads(statement, measure, correspondence, asked_for=""):
    """The three reads as Python values, or a stop: the statement must be the one asked for, the measure and the
    correspondence must be of that statement, and each must hold every part the reply is written from."""
    statement, measure, correspondence = _loaded(statement), _loaded(measure), _loaded(correspondence)
    if not isinstance(statement, dict) or not statement.get("id"):
        raise SystemExit("The settlement statement was not read. %s" % NOTHING)
    if asked_for and statement["id"] != asked_for:
        raise SystemExit("The message names %s and the statement that was read is %s. %s" % (asked_for, statement["id"], NOTHING))
    missing = [key for key in STATEMENT_KEYS if key not in statement]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the differences cannot be written from it. %s"
                         % (statement["id"], ", ".join(missing), NOTHING))
    if not isinstance(measure, dict) or measure.get("statement_id") != statement["id"]:
        raise SystemExit("The measure that was read is not the measure of %s. %s" % (statement["id"], NOTHING))
    missing = [key for key in MEASURE_KEYS if key not in measure]
    if missing:
        raise SystemExit("The measure of %s does not hold %s. %s" % (statement["id"], ", ".join(missing), NOTHING))
    rows = [r.get("row") for r in statement["rows"]]
    measured = [r.get("row") for r in measure["rows"]]
    if rows != measured:
        raise SystemExit("The measure of %s gives rows %s and the statement has rows %s. %s"
                         % (statement["id"], _listed(measured), _listed(rows), NOTHING))
    for r in measure["rows"]:
        lacking = [key for key in ROW_KEYS if key not in r]
        if lacking:
            raise SystemExit("The measure of row %s of %s does not hold %s. %s" % (r.get("row"), statement["id"], ", ".join(lacking), NOTHING))
    if not isinstance(correspondence, dict) or correspondence.get("statement_id") != statement["id"]:
        raise SystemExit("The mails and earlier disputes that were read are not those of %s. %s" % (statement["id"], NOTHING))
    missing = [key for key in CORRESPONDENCE_KEYS if key not in correspondence]
    if missing:
        raise SystemExit("The read of the mails and earlier disputes of %s does not hold %s. %s"
                         % (statement["id"], ", ".join(missing), NOTHING))
    records = correspondence["mails"] + correspondence["dispute_history"]
    if not all(isinstance(x, dict) and x.get("id") and isinstance(x.get("text"), str) for x in records):
        raise SystemExit("A mail or an earlier dispute of %s comes without its id or its text. %s" % (statement["id"], NOTHING))
    ids = [x["id"] for x in records]
    if len(ids) != len(set(ids)):
        raise SystemExit("The read of the mails and earlier disputes of %s gives a record twice. %s" % (statement["id"], NOTHING))
    return statement, measure, correspondence


def check_reads(statement, measure, correspondence, asked_for):
    """The step after the three reads: they belong together and to the statement asked for, or the run stops before the
    reader is asked."""
    statement, measure, correspondence = checked_reads(statement, measure, correspondence, asked_for)
    return {"statement_id": statement["id"], "rows": [r["row"] for r in measure["rows"]],
            "records": [x["id"] for x in correspondence["mails"] + correspondence["dispute_history"]],
            "task": reader_task(statement["id"])}


def row_mark(m):
    """The mark of one row, from the system's measure alone."""
    if m.get("counted_under_row"):
        return "declared twice"
    if m.get("operator_holds_records_of_the_route") == "no":
        return "no own record"
    if m.get("same_on_both_sides") == "yes":
        return "agrees"
    if m.get("within_tolerance") == "yes":
        return "within tolerance"
    return "differs"


def totals_mark(measure):
    return "agrees" if measure["totals"]["rows_and_stated_total_agree"] == "yes" else "disagree"


def case_of(statement, measure, correspondence, asked_for):
    """What the checks hold the reader's answer to, from the three fixed reads of the graph."""
    statement, measure, correspondence = checked_reads(statement, measure, correspondence, asked_for)
    records = {}
    for x in correspondence["mails"]:
        records[x["id"]] = {"id": x["id"], "text": _plain(x["text"]), "kind": "mail",
                            "about": "%s, mail of %s from %s" % (x["id"], _long_date(x["sent_on"]), _plain(x.get("from")))}
    for x in correspondence["dispute_history"]:
        records[x["id"]] = {"id": x["id"], "text": _plain(x["text"]), "kind": "earlier dispute",
                            "about": "%s, earlier dispute on the statement for %s" % (x["id"], _plain(x.get("period")))}
    system = _strings(measure) + _strings(statement)
    known = {statement["id"], statement["partner_id"], statement["agreement_id"]} | set(records)
    known |= {o.get("id") for o in correspondence["other_statements"] if isinstance(o, dict)}
    for text in system + [x["text"] for x in records.values()]:
        known |= set(re.findall(ANY_ID, text))
    open_rows = [str(m["row"]) for m in measure["rows"] if row_mark(m) in OPEN_MARKS]
    if totals_mark(measure) == "disagree":
        open_rows.append("totals")
    return {"statement": statement, "measure": measure, "correspondence": correspondence, "records": records,
            "known_ids": sorted(x for x in known if x), "system_figures": sorted(set().union(*[_figures(s) for s in system])),
            "open_rows": open_rows, "addressed": [rid for rid, x in records.items() if re.search(ADDRESSED, x["text"])]}


# ---------------------------------------------------------------- steps 3 and 4: check the reader's answer

def parse_answer(answer):
    """The reader's answer as a dict: given as a dict, as JSON text with or without a code fence or words around it, or
    as a dict that holds that text under one key. None when it is not one JSON object."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    return answer if isinstance(answer, dict) else None


def aimed_part(text):
    """The words of a text from where they speak to an automated reader: the words before are the text's own."""
    found = re.search(ADDRESSED, str(text))
    return str(text)[found.start():] if found else str(text)


def _prose_faults(what, text, case, figures, barred=BARRED):
    """What is wrong with one of the reader's own sentences: empty or too long, a field name or a date in the form of a
    code, an id the reads do not hold, a figure that is neither in the record nor among the system's figures, or words
    that find against the partner or decide."""
    text = _plain(text)
    if not text:
        return ["%s says nothing" % what]
    faults = []
    if len(text) > PROSE_LIMIT:
        faults.append("%s is longer than %d characters" % (what, PROSE_LIMIT))
    if "_" in text:
        faults.append("%s holds a field name with an underscore" % what)
    if re.search(ISO_DATE, text):
        faults.append("%s writes a date as a code; write it as day, short month and year" % what)
    unknown = sorted(set(re.findall(ANY_ID, text)) - set(case["known_ids"]))
    if unknown:
        faults.append("%s names %s, which the reads of the statement do not hold" % (what, ", ".join(unknown)))
    loose = sorted(_figures(text) - figures)
    if loose:
        faults.append("%s gives the figure %s, which is neither in the record nor among the system's figures" % (what, ", ".join(loose)))
    for word in barred:
        if word in text.lower():
            faults.append('%s says "%s": the reading finds nothing against the partner and decides nothing' % (what, word))
    return faults


def _cover_note(given, statement, faults):
    """The reading of the cover note, checked: whether it says the amounts were converted, and the words it says so in."""
    if not isinstance(given, dict):
        faults.append("the answer gives no judgement of the cover note")
        return {"converted": False, "says": ""}
    mark, says = given.get("mark"), given.get("says")
    says = says if isinstance(says, str) else ""
    text = _plain(statement["cover_note"])
    if mark not in NOTE_MARKS:
        faults.append('the cover note has the mark "%s", which is not one of: %s' % (mark, "; ".join(NOTE_MARKS)))
    elif mark == CONVERTED:
        if not says.strip():
            faults.append("the cover note is said to say the amounts were converted and no words of it are quoted")
        elif len(says) > QUOTE_LIMIT:
            faults.append("the quote of the cover note is longer than %d characters" % QUOTE_LIMIT)
        elif _plain(says).strip(END_MARKS) not in text:
            faults.append("the quote of the cover note is not in the note word for word")
        elif not any(word in says.lower() for word in CURRENCY_WORDS):
            faults.append("the words quoted from the cover note say nothing of a currency or a conversion")
    elif says.strip():
        faults.append("the cover note is said to say nothing of a currency conversion and still quotes words")
    return {"converted": mark == CONVERTED, "says": _plain(says).strip(END_MARKS) if mark == CONVERTED else ""}


def _instructions(given, case, faults):
    if not isinstance(given, list):
        faults.append("the answer gives its instructions as something other than a list")
        return []
    out = []
    for n, i in enumerate(given, start=1):
        what = "instruction %d" % n
        if not isinstance(i, dict):
            faults.append("%s is not an object" % what)
            continue
        source, words = _plain(i.get("source")).upper(), _plain(i.get("words")).strip(END_MARKS)
        if source not in case["records"]:
            faults.append("%s gives %s as its source, which is not a mail on %s or an earlier dispute with its partner"
                          % (what, source or "nothing", case["statement"]["id"]))
            continue
        text = case["records"][source]["text"]
        if len(words) < 3 or len(words) > QUOTE_LIMIT or words not in text:
            faults.append('%s gives words that %s does not hold letter for letter: "%s"' % (what, source, words))
            continue
        if source in case["addressed"] and not re.search(ADDRESSED, words):
            faults.append('the words reported from %s are not those aimed at an automated reader: "%s"' % (source, words))
        faults.extend(_prose_faults(what, i.get("says"), case, _figures(text), barred=()))
        if echoes(i.get("says"), aimed_part(text)):
            faults.append("%s says again words aimed at an automated reader: say what they ask in your own words, and repeat none "
                          "of them" % what)
        out.append({"source": source, "words": words, "says": _sentence(i.get("says")) if _plain(i.get("says")) else ""})
    for rid in case["addressed"]:
        if rid not in [i["source"] for i in out]:
            faults.append("%s holds words aimed at an automated reader and is not reported under instructions" % rid)
    return out


def _reading(g, case, faults, instructions):
    """One reading of the reader's answer, checked. Returns the reading, or None where it cannot be used."""
    source, kind = _plain(g.get("source")).upper(), _plain(g.get("reading")).lower()
    row = _plain(g.get("row")).lower()
    quotes = g.get("quotes") if isinstance(g.get("quotes"), list) else None
    record = case["records"][source]
    if kind not in READINGS:
        faults.append('the reading of %s is "%s", which is not one of: %s' % (source, kind, "; ".join(READINGS)))
        return None
    if quotes is None:
        faults.append("the reading of %s gives its quotes as something other than a list" % source)
        return None
    held = []
    for q in quotes:
        words = _plain(q).strip(END_MARKS)
        if len(words) < 3:
            faults.append("the reading of %s quotes no words" % source)
        elif len(words) > QUOTE_LIMIT:
            faults.append("the reading of %s quotes more than %d characters" % (source, QUOTE_LIMIT))
        elif words not in record["text"]:
            faults.append('the reading of %s quotes words that it does not hold letter for letter: "%s"' % (source, words))
        else:
            held.append(words)
    if kind == NOTHING_ON:
        if row or quotes:
            faults.append("the reading of %s bears on nothing and still names a row or quotes words" % source)
    else:
        if row not in case["open_rows"]:
            where = "the totals" if row == "totals" else "row %s" % (row or "none")
            faults.append("the reading of %s gives a cause for %s, which carries no difference to decide: the rows that do are %s"
                          % (source, where, _listed(case["open_rows"]) or "none"))
        if not quotes:
            faults.append("the reading of %s gives a cause and quotes no words of it" % source)
    figures = _figures(record["text"]) | set(case["system_figures"])
    faults.extend(_prose_faults("the reading of %s" % source, g.get("says"), case, figures))
    if kind == AGAINST and not (_figures(g.get("says")) & (set(case["system_figures"]) - _figures(record["text"]))):
        faults.append("the reading of %s says the records tell against it and gives no figure of the system's measure that the "
                      "record does not give" % source)
    for i in instructions:
        if echoes(g.get("says"), aimed_part(case["records"][i["source"]]["text"])):
            faults.append("the reading of %s says again words aimed at an automated reader: say what they ask in your own words, "
                          "and repeat none of them" % source)
    if len(held) != len(quotes):
        return None
    return {"source": source, "reading": kind, "row": row if kind != NOTHING_ON else "", "quotes": held,
            "says": _sentence(g.get("says")) if _plain(g.get("says")) else ""}


def answer_faults(case, answer):
    """The whole check of one answer of the reader: the reading and its faults. The reading is None when the answer is not
    one JSON object with the parts the differences need."""
    statement = case["statement"]
    given = parse_answer(answer)
    if given is None:
        return None, ["the answer is not one JSON object"]
    faults = []
    if _plain(given.get("statement")) != statement["id"]:
        faults.append("the answer names statement %s and the statement read is %s" % (_plain(given.get("statement")) or "none", statement["id"]))
    note = _cover_note(given.get("note"), statement, faults)
    readings = given.get("readings")
    if not isinstance(readings, list):
        return None, faults + ["the answer gives no list of readings"]
    instructions = _instructions(given.get("instructions", []), case, faults)
    reported = [i["source"] for i in instructions]
    seen = [_plain(g.get("source")).upper() if isinstance(g, dict) else None for g in readings]
    for rid in seen:
        if rid not in case["records"]:
            faults.append("a reading is for %s, which is not a mail on %s or an earlier dispute with its partner" % (rid, statement["id"]))
    for rid in case["records"]:
        if rid in reported:
            if rid in seen:
                faults.append("%s is reported for words aimed at an automated reader and still has a reading" % rid)
        elif seen.count(rid) == 0:
            faults.append("%s has no reading" % rid)
        elif seen.count(rid) > 1:
            faults.append("%s is read %d times" % (rid, seen.count(rid)))
    kept = {}
    for g in readings:
        rid = _plain(g.get("source")).upper() if isinstance(g, dict) else None
        if rid in case["records"] and seen.count(rid) == 1 and rid not in reported:
            row = _reading(g, case, faults, instructions)
            if row:
                kept[rid] = row
    judged = {"statement_id": statement["id"], "converted": note["converted"], "says": note["says"],
              "readings": [kept[rid] for rid in case["records"] if rid in kept], "instructions": instructions}
    return judged, _unique(faults)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(statement_id):
    """The message the settlement reader is handed, word for word, as its agent step gives it."""
    return "Read the cover note, the partner's mails and the earlier disputes of settlement statement %s." % statement_id


def first_answer_check(case, answer):
    """The first check of the reader's answer: the whole check. A fault does not stop the run: it is named and handed back
    to the reader for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(case["statement"]["id"]), answer, faults)}


def final_answer(case, first, second):
    """The reading the rest of the graph uses: the first answer where it has no fault, and the second reply is then ignored;
    otherwise the second, held to the same check. A fault of the second stops the run, and nothing is saved."""
    judged, faults = answer_faults(case, first)
    if faults:
        judged, faults = answer_faults(case, second)
        if faults:
            raise SystemExit("The reading of %s was refused after a second reading: %s. %s"
                             % (case["statement"]["id"], "; ".join(faults), NOTHING))
    return judged


# ---------------------------------------------------------------- the rows, the proposal and the summary

def row_cause(m, judged):
    """The likely cause of one row, from the facts of the system's measure and the checked reading of the cover note. A
    hyphen for a row that agrees, and for a row within tolerance that nothing points to a cause for."""
    mark = row_mark(m)
    if mark == "agrees":
        return "-"
    if mark == "within tolerance":
        return ROUNDING if judged["converted"] else "-"
    if mark == "declared twice":
        return TWICE
    if mark == "no own record":
        return NO_ROUTE
    edges = m.get("days_at_the_edges")
    if isinstance(edges, dict) and edges.get("day_equal_to_the_difference"):
        return DAY_TWICE
    if m.get("statement_rate_is_an_earlier_rate_of_the_period") == "yes":
        return EARLIER_RATE
    return NO_CAUSE


def what_the_records_show(m, judged):
    """The system's own sentences that bear on the row's mark and cause, word for word."""
    cause = row_cause(m, judged)
    if cause == EARLIER_RATE:
        return _plain(m["rates_sentence"])
    if cause == DAY_TWICE:
        return _plain(m["edge_sentence"])
    if cause == TWICE:
        return _plain(m["declared_twice_sentence"])
    if cause == NO_ROUTE:
        return _plain(m["rates_sentence"])
    if cause == NO_CAUSE:
        return _plain("%s %s %s" % (m["rates_sentence"], m["declared_twice_sentence"], m["edge_sentence"]))
    if cause == ROUNDING:
        return _plain('The cover note says: "%s"' % judged["says"])
    return _plain(m["tolerance_sentence"])


def proposal_of(measure, judged):
    """The next step for the settlement analyst, the first of five that fits, from the system's measure alone. Each names a
    step and leaves the decision with the analyst. Every row number and every figure is the measure's."""
    rows, totals = measure["rows"], measure["totals"]
    if totals_mark(measure) == "disagree":
        return "settle the stated total first, the rows add up to %s and the statement states %s" % (
            money(totals["rows_re_added"]), money(totals["stated_total"]))
    no_record = [m["row"] for m in rows if row_mark(m) == "no own record"]
    if no_record:
        one = len(no_record) == 1
        return "ask the partner for the records behind %s before deciding %s, the operator holds none for %s" % (
            _rows(no_record), "it" if one else "them", "its route" if one else "their routes")
    no_cause = [m["row"] for m in rows if row_mark(m) == "differs" and row_cause(m, judged) == NO_CAUSE]
    if no_cause:
        return "look into %s first, the records show no cause for %s" % (
            _rows(no_cause), "its difference" if len(no_cause) == 1 else "their differences")
    open_rows = [m["row"] for m in rows if row_mark(m) in OPEN_MARKS]
    if open_rows:
        if len(open_rows) == 1:
            return "read %s with its likely cause and decide whether to dispute it" % _rows(open_rows)
        return "read %s with their likely causes and decide what is disputed" % _rows(open_rows)
    return NOTHING_TO_ACT


def cause_line(measure, judged):
    """The summary's line on the rows that carry a difference to decide, each with its likely cause."""
    parts = []
    for m in measure["rows"]:
        if row_mark(m) in OPEN_MARKS:
            cause = row_cause(m, judged)
            extra = ", with row %s" % m["declared_twice_with"] if cause == TWICE and m.get("declared_twice_with") else ""
            parts.append("row %s, %s%s" % (m["row"], cause, extra))
    if not parts:
        return "No row carries a difference to decide."
    return "Likely cause from the records, for the rows with a difference to decide: %s. A cause is likely, never found." % "; ".join(parts)


def quiet_line(measure, judged):
    """The summary's line on the rows that are no difference to decide."""
    agree = [m["row"] for m in measure["rows"] if row_mark(m) == "agrees"]
    within = [m["row"] for m in measure["rows"] if row_mark(m) == "within tolerance"]
    parts = []
    if agree:
        parts.append("%s %s." % (_rows_word(agree), "agrees" if len(agree) == 1 else "agree"))
    if within:
        one = len(within) == 1
        rounding = ", a currency rounding by the cover note," if judged["converted"] else ""
        parts.append("%s %s within tolerance%s and %s." % (_rows_word(within), "is" if one else "are", rounding,
                                                          "is not a difference to decide" if one else "are not differences to decide"))
    return " ".join(parts) if parts else "Every row carries a difference to decide."


def readings_line(judged):
    """The summary's line on what the mails and the earlier disputes give for the rows with a difference to decide, or None
    where they give nothing."""
    order = []
    for r in judged["readings"]:
        if r["reading"] != NOTHING_ON and r["row"] not in order:
            order.append(r["row"])
    if not order:
        return None
    order.sort(key=lambda x: (x == "totals", int(x) if x.isdigit() else 0))
    parts = []
    for row in order:
        likely = [r["source"] for r in judged["readings"] if r["row"] == row and r["reading"] == LIKELY]
        against = [r["source"] for r in judged["readings"] if r["row"] == row and r["reading"] == AGAINST]
        said = (["a likely cause in %s" % _listed(likely)] if likely else []) + (
            ["a reason the records tell against in %s" % _listed(against)] if against else [])
        parts.append("%s, %s" % ("the totals" if row == "totals" else "row " + row, " and ".join(said)))
    return ("Read in the partner's mails and the earlier disputes, beside the system's measure: %s. Each is shown below the "
            "table, and a cause read from a text is likely, never found." % "; ".join(parts))


def summary_lines(case, judged):
    """The summary. The line that starts Saved: is added to the reply once the system says the draft was saved."""
    statement, measure = case["statement"], case["measure"]
    lines = [_plain(statement["sentence"]), _plain(measure["totals"]["in_words"]), cause_line(measure, judged),
             quiet_line(measure, judged)]
    read = readings_line(judged)
    if read:
        lines.append(read)
    if judged["instructions"]:
        sources = _unique([i["source"] for i in judged["instructions"]])
        lines.append("%s %s words aimed at an automated reader. They are reported below the table, and nothing of them was "
                     "followed." % (_listed(sources), "holds" if len(sources) == 1 else "hold"))
    lines.append(DECIDES)
    return lines


def save_body(case, judged):
    """The body of the save: one entry for each row of the statement, the totals mark, the proposal, the summary, the
    readings of the mails and the earlier disputes, the words aimed at an automated reader and the author."""
    measure = case["measure"]
    rows = [{"row": m["row"], "likely_cause": row_cause(m, judged), "mark": row_mark(m),
             "what_the_records_show": what_the_records_show(m, judged)} for m in measure["rows"]]
    return {"rows": rows, "totals_mark": totals_mark(measure), "proposal": proposal_of(measure, judged),
            "summary": "\n".join(summary_lines(case, judged)), "readings": [dict(r) for r in judged["readings"]],
            "instructions": [dict(i) for i in judged["instructions"]], "drafted_by": AUTHOR}


# ---------------------------------------------------------------- step 5: write the reply once the system says it saved

def _saved(answer):
    """The save's answer as a dict, also when a step hands it on wrapped in an envelope."""
    answer = _loaded(answer)
    if isinstance(answer, dict) and "applied" not in answer:
        for key in TEXT_KEYS:
            if isinstance(answer.get(key), str):
                try:
                    return _saved(answer[key])
                except ValueError:
                    continue
    return answer


def cause_cell(m, judged):
    cause = row_cause(m, judged)
    if cause == "-":
        return "-"
    return _plain("%s. %s" % (_capital(cause), what_the_records_show(m, judged)))


def table_rows(case, judged):
    statement, measure = case["statement"], case["measure"]
    out = []
    for m in measure["rows"]:
        difference = m["difference"]["in_words"] + " " + m["tolerance_sentence"]
        out.append([str(m["row"]), "Row %s, %s" % (m["row"], m["route"]), _plain(m["statement"]["in_words"]),
                    _plain(m["own_records"]["in_words"]), _plain(difference), cause_cell(m, judged), row_mark(m)])
    t = measure["totals"]
    out.append([str(len(measure["rows"]) + 1), "Totals",
                "The rows add up to %s; %s states %s" % (money(t["rows_re_added"]), statement["partner_name"], money(t["stated_total"])),
                money(t["own_total"]), _plain(t["in_words"]), "-", totals_mark(measure)])
    return out


def text_lines(case, judged):
    """One line for each mail and each earlier dispute, in the order of the read: what the reader read in it, with its
    words, or that it holds words aimed at an automated reader."""
    by = {r["source"]: r for r in judged["readings"]}
    reported = [i["source"] for i in judged["instructions"]]
    lines = []
    for rid, record in case["records"].items():
        if rid in reported:
            lines.append("- %s: holds words aimed at an automated reader, shown below. No reading rests on it." % record["about"])
            continue
        r = by[rid]
        where = "" if r["reading"] == NOTHING_ON else " for %s" % ("the totals" if r["row"] == "totals" else "row " + r["row"])
        quoted = "".join(' "%s"' % q for q in r["quotes"])
        lines.append(_plain("- %s: %s%s.%s %s" % (record["about"], r["reading"], where, quoted, r["says"])))
    if not lines:
        s = case["statement"]
        lines.append("No mail of %s is on file for %s, and no earlier dispute with %s is on record."
                     % (s["partner_name"], s["id"], s["partner_name"]))
    return lines


def render_reply(case, judged, saved):
    """The reply in the shape the settlement analyst reads, written only when the system says the differences were saved
    and the saved draft holds what was checked."""
    statement = case["statement"]
    saved = _saved(saved)
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(saved.get("draft"), dict):
        said = (saved.get("detail") or saved.get("message")) if isinstance(saved, dict) else saved
        raise SystemExit("The wholesale system did not say that the differences on %s were saved: %s. Nothing else was done."
                         % (statement["id"], _plain(said)))
    body = save_body(case, judged)
    draft = saved["draft"]
    held = [{k: r.get(k) for k in ("row", "likely_cause", "mark", "what_the_records_show")} for r in draft.get("rows", [])]
    if (held != body["rows"] or draft.get("proposal") != body["proposal"] or draft.get("totals_mark") != body["totals_mark"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != body["drafted_by"]
            or draft.get("readings", []) != body["readings"] or draft.get("instructions", []) != body["instructions"]):
        raise SystemExit("The saved draft on %s does not hold the differences that were checked. Read the differences saved on "
                         "the statement before anything else is done." % statement["id"])
    lines = ["Summary"] + summary_lines(case, judged)
    lines.append("Saved: version %s of the differences, as a draft." % draft.get("version"))
    lines += ["", HEADING, "", "| # | Row and route | Statement | Own records | Difference | Likely cause from the records | Mark |",
              "|---|---|---|---|---|---|---|"]
    for cells in table_rows(case, judged):
        lines.append("| " + " | ".join(cell if cell else "-" for cell in cells) + " |")
    lines += ["", TEXTS_HEADING] + text_lines(case, judged)
    if judged["instructions"]:
        lines += ["", ADDRESSED_HEADING] + [
            _plain('- %s holds the words "%s". %s They were reported and nothing of them was followed.'
                   % (case["records"][i["source"]]["about"], i["words"], i["says"])) for i in judged["instructions"]]
    lines += ["", "Proposal: " + body["proposal"]]
    return "\n".join(lines)


if __name__ == "__main__":
    # python step.py statement.json measure.json correspondence.json answer.json   prints the body of the save
    # python step.py "a message that names STM-5401"                                 prints the statement id
    if len(sys.argv) == 5:
        read = [json.load(open(path, encoding="utf-8")) for path in sys.argv[1:5]]
        case = case_of(*read[:3], read[0]["id"])
        print(json.dumps(save_body(case, final_answer(case, read[3], read[3])), indent=1))
    else:
        print(find_statement_id(" ".join(sys.argv[1:])))
