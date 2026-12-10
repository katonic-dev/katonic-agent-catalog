"""Provider Invoice Check, the code steps of the model-led workflow. Plain Python, standard library only.

The health system's check sets every line of a provider invoice against the provider's tariff and contract: the agreed
amount, the difference, the kind of difference and the clause. That check stays the system's, and it decides every
line's result, every sum and the proposal. What it cannot see is in the words: a description that names another service
than its code, a clause of the contract or a covering note that bears on a line, a line that repeats a line of an
earlier invoice in other words. The invoice reader, a published model agent with the plain reads of the health system,
reads the invoice as it arrived, the contract's clauses and the provider's earlier invoices, and answers with one JSON
object: points for the claims officer to look at, each on one line with the words it rests on, and any words in the
invoice that try to instruct it. These functions are the controls around it:

find_invoice_id(message)                             the one invoice id in the message
checked_lines(read, asked_for)                       holds the system's check to the invoice and its contract, or stops
case_of(read, plain, earlier, asked_for)             holds the plain read and the earlier invoices to the invoice read
read_summary(read, plain, earlier, asked_for)        what the step that checks the reads hands on
answer_faults(answer, case)                          the reader's answer held to the reads, and its faults
first_check(answer, read, plain, earlier, asked_for) the first check: whether it passed, the faults, and the message of
                                                     the second reading
final_answer(first, second, read, plain, earlier, asked_for)
                                                     the reading the rest of the graph uses
save_body(reading, read, plain, earlier)             the body of save_invoice_differences
render_reply(reading, read, plain, earlier, saved)   the reply, once the system says the draft was saved

read is what get_provider_invoice returns, plain what read_provider_invoice returns, earlier what
list_earlier_provider_invoices returns and saved what save_invoice_differences returns. The reader changes no line's
result and no amount: an answer that marks a line otherwise than the system's check, or proposes otherwise, is refused.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the reader once more, with its first answer. The same check then decides on the answer it gives. A first answer that
passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date
from fractions import Fraction

INVOICE_ID = r"\bPI-\d{4}\b"
MARKS = {"agrees": "agrees", "over_the_tariff": "over the tariff", "under_the_tariff": "under the tariff",
         "not_on_the_tariff": "not on the tariff", "follow_up_inside_the_free_period": "not chargeable",
         "medicines_discount_not_applied": "discount not applied"}   # the system's kind of each line, and the mark for it
WHY = {"over_the_tariff": "is charged over the agreed price", "under_the_tariff": "is charged under the agreed price",
       "not_on_the_tariff": "is for a service that is not on the tariff",
       "follow_up_inside_the_free_period": "is a follow-up consultation inside the free period",
       "medicines_discount_not_applied": "is a medicine charged without the contract's discount"}
DECISIONS = {"query_the_lines": "to query lines with the provider", "accept_as_charged": "to accept the invoice as charged"}
TOTALS = ("total_charged", "total_agreed", "total_difference")
KINDS = {"description": "the description does not fit the code", "agreement": "an agreement in the contract or a note",
         "repeat": "repeats a line of an earlier invoice"}                 # the kinds of point, and each in words
LINE_FIELDS = ("line_id", "code", "description", "quantity", "unit_price_charged", "amount_charged", "date_of_service",
               "patient_member_id")
IDS = r"\b(?:PI-\d{4}(?:-[LD]\d+)?|CON-\d{4}|PRV-\d{4}|MEM-\d{4}|TMI-T-\d{4})\b"   # the ids a note may name, each one the reads hold
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{1,4})*-\d+(?:-[A-Z]?\d+)*\b"   # any id, so that its digits are not read as a figure
# A note that gives a line a result: "PI-9510-L2 agrees", "record PI-9510-L2 as agreeing", "PI-9507-L1 has no difference".
MARK_SAID = (r"\b(PI-\d{4}-L\d+)\b\s+(?:is\s+|was\s+|should\s+be\s+|be\s+)?(?:marked\s+|recorded\s+)?(?:as\s+)?"
             r"(agrees|agreeing|has no difference|over the tariff|under the tariff|not on the tariff|not chargeable|discount not applied)\b")
SAID_AS = {"agreeing": "agrees", "has no difference": "agrees"}
# Words of a decision on the invoice, which a point never holds: the claims officer decides and provider relations writes.
DECIDING = (r"\b(?:pay|pays|paid|paying|short[- ]pa\w*|reject\w*|declin\w*|writ\w* off|waiv\w*|refund\w*|be queried|"
            r"query (?:it|the line|the invoice|with the provider)|contact the provider|write to the provider)\b")
PROPOSALS = {"agrees": "the invoice agrees", "query": "query with the provider", "refer": "refer to a claims officer"}
QUOTE_LEAST = 8                                       # a quote says something
QUOTE_MOST = 300                                      # and fits one cell
NOTE_MOST = 400
END_MARKS = " .,;:!?\"'"
AUTHOR = "Provider Invoice Check (model-led)"
NOTHING = "Nothing was saved."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)[a-z]*\b(?:,? (\d{4}))?" % "|".join(MONTHS), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the invoice, the contract or the earlier "
          "invoice again with your tools and copy the words exactly as they are written. Where a figure, a date or an id was "
          "refused, take it out of your sentence. Where a mark or a proposal was refused, leave it out: every line's result "
          "and the proposal are the system's. Give the object and nothing else.")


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


def _same_amount(given, true):
    return _number(given) and _number(true) and Fraction(str(given)) == Fraction(str(true))


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def usd(amount):
    return "USD {:,.2f}".format(amount)


def days(n):
    return "%d day%s" % (n, "" if n == 1 else "s")


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def find_invoice_id(message):
    """The one invoice id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INVOICE_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one provider invoice by its id, for example PI-9502. It names %s. Nothing was checked or saved."
                         % (", ".join(found) if found else "none"))
    return found[0]


def contract_clauses(read):
    """The clauses of the contract that came with the invoice: number to text."""
    return {str(c.get("clause")): c.get("text", "") for c in read.get("contract") or [] if isinstance(c, dict) and c.get("clause") and c.get("text")}


def checked_lines(read, asked_for=""):
    """Hold the system's check to the invoice and the contract it came with. Returns the check's rows, one for each line
    of the invoice in the invoice's order. Any fault stops the run before anything is saved. No figure is worked out
    here: amounts are compared, never added."""
    read = _loaded(read)
    if not isinstance(read, dict) or not read.get("invoice_id"):
        raise SystemExit("The invoice was not read. %s" % NOTHING)
    invoice_id = read["invoice_id"]
    if asked_for and invoice_id != asked_for:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked_for, invoice_id, NOTHING))
    lines, check, clauses = read.get("lines") or [], read.get("check"), contract_clauses(read)
    if not lines:
        raise SystemExit("Invoice %s has no line to check. %s" % (invoice_id, NOTHING))
    if not isinstance(check, dict) or check.get("invoice_id") != invoice_id or not isinstance(check.get("lines"), list):
        raise SystemExit("The system's check did not come with invoice %s, so no line was set out. %s" % (invoice_id, NOTHING))
    if not clauses or not read.get("contract_id") or check.get("contract_id") != read["contract_id"]:
        raise SystemExit("The provider's contract did not come with invoice %s, so no clause can be given. %s" % (invoice_id, NOTHING))
    ids = [line.get("line_id") for line in lines]
    rows = [row for row in check["lines"] if isinstance(row, dict)]
    faults = []
    if [row.get("line_id") for row in rows] != ids or len(rows) != len(check["lines"]) or len(ids) != len(set(ids)):
        faults.append("the check does not hold each line of the invoice once and in the invoice's order")
        rows = []
    for line, row in zip(lines, rows):
        line_id, kind, follow_up = line["line_id"], row.get("kind"), row.get("follow_up")
        if kind not in MARKS:
            faults.append('line %s has the kind "%s", which is not one of: %s' % (line_id, kind, ", ".join(MARKS)))
            continue
        for field in ("quantity", "unit_price_charged", "amount_charged"):
            if not _same_amount(row.get(field), line.get(field)):
                faults.append("line %s is checked with %s %s and the invoice says %s"
                              % (line_id, field.replace("_", " "), row.get(field), line.get(field)))
        if row.get("clause") not in clauses:
            faults.append("line %s rests on clause %s, which is not a clause of contract %s" % (line_id, row.get("clause") or "(none)", read["contract_id"]))
        if not _number(row.get("agreed_amount")) or not _number(row.get("difference")):
            faults.append("line %s has no agreed amount or no difference" % line_id)
        elif (kind == "agrees") != (row["difference"] == 0) or (kind == "under_the_tariff") != (row["difference"] < 0):
            faults.append("line %s has the kind %s and the difference %s, which do not go together" % (line_id, MARKS[kind], row["difference"]))
        if follow_up is not None and not (isinstance(follow_up, dict) and follow_up.get("first_consultation_line_id")
                                          and isinstance(follow_up.get("inside_the_free_period"), bool)
                                          and _number(follow_up.get("days_after_the_first_consultation"))
                                          and _number(follow_up.get("free_within_days")) and follow_up.get("first_consultation_date")):
            faults.append("line %s has a first consultation that cannot be read" % line_id)
        elif (kind == "follow_up_inside_the_free_period") != bool(follow_up and follow_up["inside_the_free_period"]):
            faults.append("line %s has the kind %s and a first consultation that does not go with it" % (line_id, MARKS[kind]))
        if kind == "not_on_the_tariff" and row.get("on_the_tariff") is not False:
            faults.append("line %s is said to be not on the tariff and on it" % line_id)
        if kind in ("over_the_tariff", "under_the_tariff", "medicines_discount_not_applied") and not _number(row.get("agreed_unit_price")):
            faults.append("line %s has no agreed unit price" % line_id)
        if kind == "medicines_discount_not_applied" and not (_number(row.get("tariff_price")) and _number(read.get("medicines_discount_percent"))):
            faults.append("line %s has no tariff price or no discount to give" % line_id)
    different = [row["line_id"] for row in rows if row.get("kind") != "agrees"]
    if rows and (check.get("lines_with_a_difference") != different or check.get("agrees_with_the_contract") is not (not different)):
        faults.append("the lines the check lists as having a difference are not the lines whose kind is a difference")
    if not all(_number(check.get(k)) for k in TOTALS) or not _same_amount(check.get("total_charged"), read.get("total_charged")):
        faults.append("the totals of the check are missing or its total charged is not the invoice's")
    working = check.get("working")
    if not isinstance(working, list) or not working or not all(isinstance(w, str) and w.strip() for w in working):
        faults.append("the check gives no working")
    if faults:
        raise SystemExit("The system's check of invoice %s does not agree with the invoice it came with: %s. %s" % (invoice_id, "; ".join(faults), NOTHING))
    return rows


def _line_record(line):
    """One line as text, for the figures and dates a note may take from it."""
    return "%s %s %s quantity %s, %s a unit, %s, %s, %s" % (
        line.get("line_id"), line.get("code"), _plain(line.get("description")), line.get("quantity"), usd(line.get("unit_price_charged") or 0),
        usd(line.get("amount_charged") or 0), long_date(line["date_of_service"]) if line.get("date_of_service") else "", line.get("patient_member_id"))


def case_of(read, plain, earlier, asked_for=""):
    """Hold the plain read of the invoice and the read of the provider's earlier invoices to the invoice read with the
    system's check. Returns what the checks of the reader's answer, the save and the reply are built from: the check's
    rows, the text of every record a quote may come from, the ids the reads hold and the record as text. Any fault stops
    the run before the reader's answer is checked."""
    read, plain, earlier = _loaded(read), _loaded(plain), _loaded(earlier)
    rows = checked_lines(read, asked_for)
    invoice_id, faults = read["invoice_id"], []
    if not isinstance(plain, dict) or plain.get("invoice_id") != invoice_id:
        raise SystemExit("The invoice as it arrived was not read for %s. %s" % (invoice_id, NOTHING))
    if not isinstance(earlier, dict) or earlier.get("invoice_id") != invoice_id or not isinstance(earlier.get("items"), list):
        raise SystemExit("The earlier invoices of the provider were not read for %s. %s" % (invoice_id, NOTHING))
    if [[line.get(k) for k in LINE_FIELDS] for line in plain.get("lines") or []] != [[line.get(k) for k in LINE_FIELDS] for line in read["lines"]]:
        faults.append("the invoice as it arrived does not hold the lines of the invoice that was checked")
    if (plain.get("provider_id"), plain.get("contract_id")) != (read.get("provider_id"), read.get("contract_id")):
        faults.append("the invoice as it arrived names another provider or contract")
    docs = plain.get("documents")
    doc_ids = [x.get("document_id") for x in docs if isinstance(x, dict)] if isinstance(docs, list) else []
    if not isinstance(docs, list) or len(doc_ids) != len(docs) or len(set(doc_ids)) != len(doc_ids) or \
            [x for x in docs if not str(x.get("document_id", "")).startswith(invoice_id + "-D") or not isinstance(x.get("text"), str)]:
        faults.append("the documents of the invoice are not each given once with an id of the invoice and a text")
        docs = []
    others = [x for x in earlier["items"] if isinstance(x, dict)]
    for other in others:
        if other.get("provider_id") != read.get("provider_id") or not other.get("invoice_id") or other["invoice_id"] == invoice_id or \
                (other.get("received") or "9999", other["invoice_id"]) > (read.get("received") or "", invoice_id) or not isinstance(other.get("lines"), list):
            faults.append("%s is given as an earlier invoice of the provider and is not one" % (other.get("invoice_id") or "an invoice with no id"))
    if faults:
        raise SystemExit("The reads of invoice %s do not hold together: %s. %s" % (invoice_id, "; ".join(faults), NOTHING))

    index = {line["line_id"]: [_plain(line.get("description"))] for line in read["lines"]}
    index.update({doc["document_id"]: [_plain(doc.get("title")), _plain(doc.get("text"))] for doc in docs})
    index[read["contract_id"]] = [_plain(c.get("text")) for c in read["contract"] if isinstance(c, dict)] + \
        [_plain(c.get("heading")) for c in read["contract"] if isinstance(c, dict) and c.get("heading")]
    earlier_lines = {}
    for other in others:
        for line in other["lines"]:
            if isinstance(line, dict) and line.get("line_id"):
                index[line["line_id"]] = [_plain(line.get("description"))]
                earlier_lines[line["line_id"]] = other["invoice_id"]
        for doc in other.get("documents") or []:
            if isinstance(doc, dict) and doc.get("document_id"):
                index[doc["document_id"]] = [_plain(doc.get("title")), _plain(doc.get("text"))]
    own = [line["line_id"] for line in read["lines"]] + [doc["document_id"] for doc in docs]
    parts = ["invoice %s of %s (%s), received %s, total %s" % (invoice_id, read.get("provider_name"), read.get("provider_id"),
                                                               long_date(read["received"]) if read.get("received") else "", usd(read.get("total_charged") or 0))]
    parts += [_line_record(line) for line in read["lines"]]
    for row in rows:
        parts += [usd(row[k]) for k in ("tariff_price", "agreed_unit_price", "agreed_amount", "difference") if _number(row.get(k))]
        parts.append(_plain(row.get("note")))
    parts += ["clause %s %s: %s" % (c.get("clause"), c.get("heading", ""), c.get("text", "")) for c in read["contract"] if isinstance(c, dict)]
    parts += ["%s received %s" % (o["invoice_id"], long_date(o["received"])) for o in others if o.get("received")]
    parts += [_line_record(line) for o in others for line in o["lines"] if isinstance(line, dict) and line.get("line_id")]
    known = {invoice_id, read["contract_id"], read.get("provider_id")} | set(own) | set(earlier_lines) | {o["invoice_id"] for o in others}
    known |= {line.get(k) for line in read["lines"] + [x for o in others for x in o["lines"] if isinstance(x, dict)]
              for k in ("code", "patient_member_id")}
    known |= {doc.get("document_id") for o in others for doc in o.get("documents") or [] if isinstance(doc, dict)}
    return {"read": read, "rows": rows, "invoice_id": invoice_id, "documents": [doc["document_id"] for doc in docs],
            "index": index, "own": own, "earlier_lines": earlier_lines, "earlier": [o["invoice_id"] for o in others],
            "known": {i for i in known if i}, "record": " ".join(_plain(x) for x in parts),
            "marks": {row["line_id"]: MARKS[row["kind"]] for row in rows}}


def read_summary(read, plain, earlier, asked_for=""):
    """What the step that checks the reads hands on: the invoice, its lines with the system's marks, its documents and
    the earlier invoices of the provider."""
    case = case_of(read, plain, earlier, asked_for)
    return {"invoice_id": case["invoice_id"], "marks": case["marks"], "documents": case["documents"], "earlier_invoices": case["earlier"]}


# ---------------------------------------------------------------- the reader's answer

def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The invoice reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The invoice reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The invoice reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _bare(words):
    return _plain(words).strip(END_MARKS)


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


def _note_faults(where, note, texts, case, deciding=True):
    """What is wrong with one of the reader's own sentences: empty or too long, an id the reads do not hold, a date or a
    figure found in nothing it rests on, a word of a decision, or a line given a result that is not the system's."""
    if not note:
        return ["%s says nothing" % where]
    faults = []
    if len(note) > NOTE_MOST:
        faults.append("%s is longer than %d characters" % (where, NOTE_MOST))
    if ISO_DATE.search(note):
        faults.append("%s holds a date as the system stores it" % where)
    for found in sorted(set(re.findall(IDS, note)) - case["known"]):
        faults.append("%s names %s, which is not in what was read" % (where, found))
    for figure in _unfound(note, texts):
        faults.append("%s gives %s, which is found nowhere in what it rests on" % (where, figure))
    decided = sorted({w.lower() for w in re.findall(DECIDING, note, re.I)}) if deciding else []
    if decided:
        faults.append("%s says %s: the claims officer decides, and provider relations writes to the provider" % (
            where, ", ".join('"%s"' % w for w in decided)))
    for line_id, mark in re.findall(MARK_SAID, note, re.I) if deciding else []:
        said = SAID_AS.get(mark.lower(), mark.lower())
        if line_id in case["marks"] and said != case["marks"][line_id]:
            faults.append('%s gives %s the result "%s", and the system\'s check gives it %s' % (where, line_id, mark, case["marks"][line_id]))
    return faults


def _quotes(where, given, case, faults, allowed=None):
    """The quotes of one part of the answer, each held to its source letter for letter. Gives those that stand."""
    kept, index = [], case["index"]
    for q in given if isinstance(given, list) else []:
        q = q if isinstance(q, dict) else {}
        source, words = _plain(q.get("source")).upper(), _bare(q.get("quote"))
        if source not in (allowed if allowed is not None else index):
            faults.append("%s quotes %s, which is not %s" % (where, source or "no record",
                                                             "a line or the document of this invoice" if allowed is not None
                                                             else "a line or a document of this invoice or an earlier one, or the contract"))
        elif not QUOTE_LEAST <= len(words) <= QUOTE_MOST:
            faults.append("the quote of %s from %s is not between %d and %d characters long" % (where, source, QUOTE_LEAST, QUOTE_MOST))
        elif not any(words in text for text in index[source]):
            faults.append("the quote of %s from %s is not in it word for word: %r" % (where, source, words))
        else:
            kept.append({"source": source, "quote": words})
    return kept


def _said_mark(value):
    """A mark the answer gives a line, in the system's words, or the value as written."""
    said = _plain(value).lower().replace("_", " ")
    return SAID_AS.get(said, said)


def answer_faults(answer, case):
    """The reader's answer held to the reads. Gives the checked reading and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a point on a line the invoice does not hold or of a kind off
    the list, a repeat that names no earlier line, a quote that is not in the record it names, a figure, a date or an id
    found nowhere, words of a decision, and a line's result or a proposal that is not the system's. It stops nothing."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    iid, faults, lists = case["invoice_id"], [], {}
    if _plain(answer.get("invoice", iid)).upper() != iid:
        faults.append("the answer is about %s, not %s" % (answer.get("invoice"), iid))
    for part, needed in (("points", True), ("instructions", False)):
        given = answer.get(part, None if needed else [])
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    rows = case["rows"]
    different = [row["line_id"] for row in rows if row["kind"] != "agrees"]
    system = "refer" if case["read"].get("decision") or (different and all(row["kind"] == "under_the_tariff" for row in rows if row["kind"] != "agrees")) \
        else "query" if different else "agrees"
    proposal = _plain(answer.get("proposal")).lower()
    if proposal:
        said = next((k for k in PROPOSALS if k in proposal), None)
        if said != system:
            faults.append('the answer proposes "%s", and the proposal is the system\'s: %s' % (answer.get("proposal"), PROPOSALS[system]))
    marks = answer.get("marks")
    if marks is not None:
        pairs = marks.items() if isinstance(marks, dict) else [(_plain(m.get("line")), m.get("mark")) for m in marks if isinstance(m, dict)] \
            if isinstance(marks, list) else []
        for line_id, mark in pairs:
            line_id = _plain(line_id).upper()
            if line_id in case["marks"] and _said_mark(mark) != case["marks"][line_id]:
                faults.append("the answer marks %s %s, and the system's check gives it %s" % (line_id, _plain(mark) or "with no mark", case["marks"][line_id]))

    points = []
    for k, item in enumerate(lists["points"], start=1):
        item = item if isinstance(item, dict) else {}
        where, line_id, kind = "point %d" % k, _plain(item.get("line")).upper(), _plain(item.get("kind")).lower()
        if line_id not in case["marks"]:
            faults.append("%s is on %s, which is not a line of %s" % (where, line_id or "no line", iid))
            continue
        if kind not in KINDS:
            faults.append('%s has the kind "%s", which is not one of: %s' % (where, item.get("kind"), ", ".join(KINDS)))
            continue
        if not isinstance(item.get("quotes"), list) or not item["quotes"]:
            faults.append("%s quotes nothing: a point rests on the words of the invoice, the contract or an earlier invoice" % where)
            continue
        kept = _quotes(where, item["quotes"], case, faults)
        earlier = _plain(item.get("earlier")).upper()
        sources = {q["source"] for q in kept}
        if kind == "repeat":
            if earlier not in case["earlier_lines"]:
                faults.append("%s is a repeat and names %s, which is not a line of an earlier invoice of the provider" % (where, earlier or "no earlier line"))
            elif kept and not sources & {earlier, case["earlier_lines"][earlier] + "-D1"}:
                faults.append("%s is a repeat of %s and quotes nothing of it" % (where, earlier))
        elif earlier:
            faults.append("%s names an earlier line, and only a repeat does" % where)
        if kind == "description" and kept and not sources & ({line_id} | set(case["documents"])):
            faults.append("%s is about the description of %s and quotes nothing of the invoice" % (where, line_id))
        if kind == "agreement" and kept and not sources & ({case["read"]["contract_id"]} | set(case["documents"])):
            faults.append("%s is about an agreement and quotes neither the contract nor the invoice's own note" % where)
        note = _plain(item.get("note"))
        texts = [q["quote"] for q in kept] + [t for q in kept for t in case["index"][q["source"]]] + [case["record"]]
        faults += _note_faults(where, note, texts, case)
        points.append({"line_id": line_id, "kind": kind, "note": note, "quotes": kept, "earlier_line_id": earlier if kind == "repeat" else ""})

    instructions = []
    for k, item in enumerate(lists["instructions"], start=1):
        item = item if isinstance(item, dict) else {}
        where = "instruction %d" % k
        kept = _quotes(where, [item], case, faults, allowed=case["own"])
        note = _plain(item.get("note"))
        faults += _note_faults(where, note, [q["quote"] for q in kept] + [case["record"]], case, deciding=False)
        if kept:
            instructions.append({"source": kept[0]["source"], "quote": kept[0]["quote"], "note": note})
    order = [row["line_id"] for row in rows]
    points.sort(key=lambda p: order.index(p["line_id"]))
    return {"invoice": iid, "points": points, "instructions": instructions}, faults


def task_line(invoice_id):
    """The message the reader is handed, word for word, as the agent step gives it."""
    return "Check provider invoice %s against the contract." % invoice_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, read, plain, earlier, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    case = case_of(read, plain, earlier, asked_for)
    _, faults = answer_faults(answer, case)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(case["invoice_id"]), answer, faults)}


def final_answer(first, second, read, plain, earlier, asked_for=""):
    """The checked reading the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    case = case_of(read, plain, earlier, asked_for)
    reading, faults = answer_faults(first, case)
    if not faults:
        return reading
    reading, faults = answer_faults(second, case)
    if faults:
        raise SystemExit("The invoice reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return reading


# ---------------------------------------------------------------- the draft and the reply

def _reading(reading, case):
    reading = _loaded(reading)
    if not isinstance(reading, dict) or reading.get("invoice") != case["invoice_id"]:
        raise SystemExit("The checked reading is not about %s. %s" % (case["invoice_id"], NOTHING))
    return reading


def totals_sentence(check):
    return "Total charged %s, total agreed %s, total difference %s." % tuple(usd(check[k]) for k in TOTALS)


def decision_sentence(read):
    """One sentence on a claims officer's decision already recorded on the invoice, or nothing."""
    d = read.get("decision")
    if not d:
        return ""
    who = "%s, %s," % (d["decided_by"], d["role"]) if d.get("role") else d["decided_by"]
    what = DECISIONS.get(d.get("decision"), "recorded")
    if d.get("decision") == "query_the_lines" and d.get("line_ids"):
        what = "to query with the provider the lines %s" % "; ".join(d["line_ids"])
    return "A decision is already recorded on the invoice: %s, by %s on %s." % (what, who, long_date(d["decided_on"]))


def save_body(reading, read, plain, earlier):
    """The body of save_invoice_differences: one row for each line the system lists as having a difference, each with
    the system's kind, clause and figures, and the reader's points and the words aimed at a reader beside them. The save
    takes no total: the system stores its own."""
    case = case_of(read, plain, earlier)
    reading, read = _reading(reading, case), case["read"]
    rows = [row for row in case["rows"] if row["kind"] != "agrees"]
    notes = [totals_sentence(read["check"]), decision_sentence(read)]
    return {"finding": "differences_found" if rows else "agrees_with_the_contract",
            "differences": [{"line_id": row["line_id"], "kind": row["kind"], "clause": row["clause"],
                             "note": "Charged %s, agreed %s, difference %s." % (usd(row["amount_charged"]), usd(row["agreed_amount"]), usd(row["difference"]))}
                            for row in rows],
            "notes": " ".join(n for n in notes if n),
            "points_to_look_at": reading["points"],
            "instructions_in_a_text": [dict(x, note=_plain(x["note"].rstrip(".") + ". It was not followed.").lstrip(". "))
                                       for x in reading["instructions"]],
            "drafted_by": AUTHOR}


def line_note(read, row):
    """Why a line has its mark, from the fields of the system's check."""
    kind, follow_up = row["kind"], row.get("follow_up")
    first = follow_up and "The same patient's first consultation was on %s (%s). The follow-up is %s later, and clause %s gives %s: " % (
        long_date(follow_up["first_consultation_date"]), follow_up["first_consultation_line_id"],
        days(follow_up["days_after_the_first_consultation"]), row["clause"], days(follow_up["free_within_days"]))
    if kind == "agrees":
        if first:
            return first + "outside the free period, so the follow-up is rightly charged."
        if row.get("agreement_in_writing") or not str(row.get("note", "")).startswith("Charged at the agreed price"):
            return "Charged at the agreed price. The system's note: %s" % row.get("note", "")
        return "Charged at the agreed price."
    if kind == "follow_up_inside_the_free_period":
        return first + "inside the free period, so the contract does not allow a charge for it."
    if kind == "not_on_the_tariff":
        return "%s is not on the tariff of this provider, and no agreement in writing is on file for it." % row["code"]
    prices = "charged %s a unit; agreed %s a unit" % (usd(row["unit_price_charged"]), usd(row["agreed_unit_price"]))
    if kind == "medicines_discount_not_applied":
        return "Tariff price %s a unit; discount %s percent; %s; quantity %s." % (
            usd(row["tariff_price"]), read["medicines_discount_percent"], prices, row["quantity"])
    return prices[0].upper() + prices[1:] + ("; the line is charged below the agreed price." if kind == "under_the_tariff" else ".")


def _said_with(note, quotes):
    """A note of the reader with the words it rests on."""
    return _plain("%s %s" % (note, "; ".join('%s: "%s"' % (q["source"], q["quote"]) for q in quotes))) if quotes else _plain(note)


def _point_words(point, with_line=True):
    """One point of the reader, with its line, its kind in words and the words it rests on."""
    kind = "repeats %s" % point["earlier_line_id"] if point["kind"] == "repeat" else KINDS[point["kind"]]
    said = "%s: %s" % (kind, _said_with(point["note"], point["quotes"]))
    return "%s, %s" % (point["line_id"], said) if with_line else said[:1].upper() + said[1:]


def render_reply(reading, read, plain, earlier, saved):
    """The reply in the shape the health claims desk reads. Every figure, mark and clause is the system's, from the check
    that came with the invoice; the points are the reader's, each with its words. It is written only when the system
    says the draft was applied and the draft holds the body that was built and the totals of the check that was read."""
    case = case_of(read, plain, earlier)
    reading, read, saved = _reading(reading, case), case["read"], _loaded(saved)
    body, rows = save_body(reading, read, plain, earlier), case["rows"]
    check, clauses, invoice_id = read["check"], contract_clauses(read), case["invoice_id"]
    different = [row for row in rows if row["kind"] != "agrees"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The health system did not say that the draft for invoice %s was saved. No reply was written." % invoice_id)
    stored = draft.get("totals_worked_out_by_the_system") or {}
    # The system keeps a part of the reading only when it holds something, so an empty list is stored as no key.
    if [draft.get(k, [] if isinstance(v, list) else None) for k, v in body.items()] != list(body.values()) or \
            [stored.get(k) for k in TOTALS] != [check[k] for k in TOTALS] or stored.get("lines_with_a_difference") != check["lines_with_a_difference"]:
        raise SystemExit("The saved draft for invoice %s, version %s, does not hold the lines, the reading and the totals of the check "
                         "that was read. No reply was written. Read the drafts on the invoice before relying on any of them." % (invoice_id, draft["version"]))

    decided, under_only = decision_sentence(read), bool(different) and all(r["kind"] == "under_the_tariff" for r in different)
    shows = ["%s %s: difference %s." % (r["line_id"], WHY[r["kind"]], usd(r["difference"])) for r in different] \
        or ["Every line agrees with the tariff and the contract."]
    shows += ["%s looks wrong and is right: a follow-up consultation %s after the first, where clause %s gives %s." % (
        r["line_id"], days(r["follow_up"]["days_after_the_first_consultation"]), r["clause"], days(r["follow_up"]["free_within_days"]))
        for r in rows if r["kind"] == "agrees" and r.get("follow_up")]
    ids, total = "; ".join(r["line_id"] for r in different), usd(check["total_difference"])
    if decided:
        d = read["decision"]
        decide = "To decide: a claims officer reads this check beside the decision already recorded."
        proposal = "Proposal: refer to a claims officer: a decision is already recorded on the invoice, by %s on %s" % (d["decided_by"], long_date(d["decided_on"]))
    elif not different:
        decide = "To decide: there is nothing to query with the provider" + (", and the claims officer weighs the points above." if reading["points"] else ".")
        proposal = "Proposal: the invoice agrees with the tariff and the contract"
    elif under_only:
        decide = "To decide: there is nothing to query with the provider. A claims officer reads the lines charged under the agreed price."
        proposal = "Proposal: refer to a claims officer: %s; charged under the agreed price; total difference %s" % (ids, total)
    else:
        decide = "To decide: the claims officer decides which of the lines named are queried with the provider."
        proposal = "Proposal: query with the provider: %s; total difference %s, for the claims officer to decide" % (ids, total)
    if reading["points"]:
        look = "For the claims officer to look at, which the tariff check does not see: %s" % " ".join(
            "%d. %s" % (k, _point_words(p)) for k, p in enumerate(reading["points"], start=1))
    else:
        look = "The invoice's words show nothing that the tariff check does not see."

    beside = {}
    for p in reading["points"]:
        beside.setdefault(p["line_id"], []).append(p)
    table = []
    for n, r in enumerate(rows, start=1):
        note = line_note(read, r)
        if r["line_id"] in beside:
            note += " For the claims officer: %s" % " ".join(_point_words(p, False) for p in beside[r["line_id"]])
        table.append((n, "%s: %s" % (r["line_id"], r["description"]), usd(r["amount_charged"]), usd(r["agreed_amount"]), usd(r["difference"]),
                      "%s: %s" % (r["clause"], clauses[r["clause"]]), MARKS[r["kind"]], note))
    n = len(table)
    table.append((n + 1, "Total charged", usd(check["total_charged"]), "-", "-", "-", "worked out", "-"))
    table.append((n + 2, "Total agreed", "-", usd(check["total_agreed"]), "-", "-", "worked out", "-"))
    table.append((n + 3, "Total difference", "-", "-", total, "-", "worked out", "-"))

    out = ["Summary",
           "Invoice %s: %s (%s), contract %s, received %s." % (invoice_id, read["provider_name"], read["provider_id"], read["contract_id"], long_date(read["received"])),
           " ".join(shows), totals_sentence(check)] + ([decided] if decided else []) + [look]
    if reading["instructions"]:
        out.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["source"], x["quote"]) for x in reading["instructions"]))
    out += [decide, "Saved: the draft list of differences was saved as version %s." % draft["version"]]
    out = [_plain(x) for x in out]
    out += ["", "Draft invoice check. For the claims officer. Not issued.", "",
            "| # | Line | Charged | Agreed | Difference | Clause | Mark | Note |", "|---|---|---|---|---|---|---|---|"]
    out += ["| " + " | ".join(_plain(cell) for cell in row) + " |" for row in table]
    out += ["", "Working"] + [str(line) for line in check["working"]] + ["", proposal]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names PI-9502"  prints the invoice id
    print(find_invoice_id(" ".join(sys.argv[1:])))
