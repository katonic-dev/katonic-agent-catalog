"""Claims Leakage Review, the code steps of the workflow. Plain Python, standard library only.

A closed claim's record holds the invoices, the settlement record and the payments. Who was at fault, whether an item is
one the schedule lists, and what a payment was for are written in the papers on the file: the invoices, the statements,
the letters and the file notes. The leakage reader, a published model agent with the plain reads of the investigations
system, reads the claim as its papers read, opens the papers it chooses and answers with one JSON object: the limit of
the wording each invoice line falls under, the other party a paper names as at fault, the invoices that are for another
claim, what each payment with no invoice on the file was for, and any words that try to instruct it. Every statement
carries the paper's id and its words. These functions are the controls around it: they hold the answer to the claim as
read, have the investigations system apply the six handling standards to what was found and do every sum, build the
draft finding and write the reply.

find_claim_id(message)                                           the one closed claim id in the message
read_summary(claim, calculation, documents, asked_for)           holds the three reads to the claim asked for
answer_faults(answer, claim, calculation, docs)                  the answer held to the reads, and its faults
first_check(answer, claim, calculation, documents, asked_for)    the first check: whether it passed, the faults, and
                                                                 the message of the second reading
final_answer(first, second, claim, calculation, documents, asked_for)
                                                                 the answer the rest of the graph uses: the first where
                                                                 it passed, else the second, held to the same check
reading_body(checked)                                            the reading the system works the leakage out on
save_body(checked, claim, calculation, documents, workout)       the body of save_leakage_finding
render_reply(claim, calculation, documents, checked, workout, saved)
                                                                 the reply, once the system says the finding was saved

claim is what get_closed_claim_payment_file returns, calculation what calculate_what_should_have_been_paid returns on
the claim as marked, documents what get_closed_claim_documents returns, workout what work_out_leakage returns on the
reading, and saved what save_leakage_finding returns. The code adds nothing up and compares no amount with a limit. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the leakage reader once more, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import date

CLAIM_ID = r"\bCLM-\d{4}\b"
ID = r"\b(?:CLM-\d{4}(?:-[LPD]\d+)?|POL-\d{4}|LS-\d|REC-\d{4}|[A-Z]{2,4}-\d{3,4}(?:-[A-Z])?)\b"
FIGURE = r"\d+(?:[.,]\d+)*"
STANDARDS = ("LS-1", "LS-2", "LS-3", "LS-4", "LS-5", "LS-6")
DEDUCTIBLE = "LS-1"     # the standard the row of the deductible names
LIMITS = "LS-2"         # the standard the rows of invoice lines name
PAID_ONCE = "LS-5"      # the standard the rows of payments name
RESULTS = ("met", "not_met", "cannot_tell")
WITHIN = "paid_within_the_standards"
OUTSIDE = "paid_outside_the_standards"
CANNOT_TELL = "cannot_tell_needs_a_person"
FIGURES = ("should_have_been_paid", "amount_paid", "difference", "standards_not_met", "standards_that_cannot_be_told", "outcome")
# The closed list the reader chooses from for each invoice line: no limit, or the kind of line a limit of the wording names.
LIMIT_MARKS = ("none", "windscreen", "personal belongings", "hire car", "vehicle", "unlisted item", "listed item", "trace and access")
# Where the record's category of a line gives it a limit, the mark the reader must give the line: a limit on the record
# cannot be read away.
RECORD_MARKS = {"windscreen": "windscreen", "personal_belongings": "personal belongings", "hire_car": "hire car", "vehicle": "vehicle",
                "contents_item": "unlisted item", "unlisted_item": "unlisted item", "trace_and_access": "trace and access"}
PARTS = ("read", "lines", "fault", "invoices", "payments")   # the parts every answer holds
EXTRA_PARTS = ("instructions",)                               # the part that may be left out when empty
QUOTE_LEAST = 10        # a quote is at least this long, so that it says something
QUOTE_MOST = 300        # and at most this long, so that it fits one cell
QUOTE_ENDS = " .,;:!?\"'"
NOT_WORKED_OUT = "not worked out"
AUTHOR = "Claims Leakage Review (model-led)"
NOTHING = "Nothing was reviewed or saved."
NO_ACTION = "The review recovers no money, reopens no claim and contacts nobody."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the paper again with your tools and "
          "copy the words exactly as it writes them. Where a figure was refused, take it out of your sentence. Give the "
          "object and nothing else.")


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


def usd(amount):
    return "USD {:,.2f}".format(amount)


def long_date(iso):
    day = date.fromisoformat(iso)
    return "%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def find_claim_id(message):
    """The one closed claim the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(CLAIM_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one closed claim by its id, for example CLM-6104. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def roles_only(text, claim):
    """A finding names no member of the insurer's staff. Where a sentence holds the name of a person who approved
    the claim, the role is written in its place."""
    record = ((claim.get("payment_file") or {}).get("settlement_record") or {})
    for person in (record.get("approved_by"), record.get("second_approval")):
        if isinstance(person, dict) and person.get("name") and person.get("role"):
            text = text.replace(person["name"], "a %s" % person["role"])
    return text


def _calc_faults(claim, c):
    """A calculation of the system held to the payment file that was read, and to itself. Each fault in a few words."""
    file = claim["payment_file"]
    faults = []
    allowed = {row["line_id"]: row["amount_allowed"] for row in (file.get("settlement_record") or {}).get("lines_allowed", [])}
    on_file = [(line["line_id"], inv["invoice_number"], line["amount"], allowed.get(line["line_id"], line["amount"]))
               for inv in file.get("invoices", []) for line in inv.get("lines", [])]
    lines = c.get("lines") if isinstance(c.get("lines"), list) else []
    if [(x.get("line_id"), x.get("invoice_number"), x.get("amount_invoiced"), x.get("amount_allowed_on_the_file")) for x in lines] != on_file:
        faults.append("its invoice lines are not the lines of the payment file, with the amounts invoiced and allowed")
    if not all(_number(x.get("amount_under_the_standards")) and _number(x.get("allowed_over_the_limit")) and x.get("limit_sentence") for x in lines):
        faults.append("a line has no amount under the standards, no amount over the limit or no sentence on the limit")
    deductible = c.get("deductible") if isinstance(c.get("deductible"), dict) else {}
    if not _number(c.get("amount_paid")) or c.get("amount_paid") != file.get("total_paid"):
        faults.append("the amount paid is not the total paid of the payment file")
    if not _number(deductible.get("due")) or deductible.get("taken") != (file.get("settlement_record") or {}).get("deductible_taken"):
        faults.append("the deductible taken is not the one of the settlement record")
    payments = {p["payment_id"] for p in file.get("payments", [])}
    if any(not {x.get("payment_id"), x.get("repeats_payment_id")} <= payments for x in c.get("payments_that_repeat_an_invoice") or []):
        faults.append("it names a payment that is not on the payment file")
    rows = c.get("standards") if isinstance(c.get("standards"), list) else []
    if [row.get("standard_id") for row in rows] != list(STANDARDS) or any(row.get("result") not in RESULTS or not row.get("measured")
                                                                         or not row.get("title") for row in rows):
        faults.append("its rows of standards are not %s, each once, with a title, a result and a sentence" % ", ".join(STANDARDS))
    not_met = [row.get("standard_id") for row in rows if row.get("result") == "not_met"]
    cannot = [row.get("standard_id") for row in rows if row.get("result") == "cannot_tell"]
    outcome = CANNOT_TELL if cannot else OUTSIDE if not_met else WITHIN
    if c.get("standards_not_met") != not_met or c.get("standards_that_cannot_be_told") != cannot or c.get("outcome") != outcome or not c.get("outcome_sentence"):
        faults.append("its outcome and its lists of standards do not follow from its own results")
    worked_out = _number(c.get("should_have_been_paid")) and _number(c.get("difference"))
    if outcome == CANNOT_TELL and (worked_out or not c.get("what_is_missing")):
        faults.append("it cannot tell and still gives an amount that should have been paid, or does not say what is missing")
    if outcome != CANNOT_TELL and not worked_out:
        faults.append("it gives no amount that should have been paid and no difference")
    return faults


def checked_reads(claim, calculation, documents, asked_for=""):
    """The three reads as Python values, held to each other, or a stop: the closed claim asked for with its payment file,
    the system's calculation on that claim as marked, and the papers on its file, each once with its text and one paper
    for each invoice. A read that does not fit stops the run: a second reading cannot mend it."""
    claim, calculation, documents = _loaded(claim), _loaded(calculation), _loaded(documents)
    if not isinstance(claim, dict) or not claim.get("claim_id") or not isinstance(claim.get("payment_file"), dict):
        if asked_for:
            raise SystemExit("The investigations system holds no closed claim with the id %s. %s" % (asked_for, NOTHING))
        raise SystemExit("The closed claim was not read with its payment file. %s" % NOTHING)
    claim_id = claim["claim_id"]
    if asked_for and claim_id != asked_for:
        raise SystemExit("The message names %s and the closed claim that was read is %s. %s" % (asked_for, claim_id, NOTHING))
    c = calculation if isinstance(calculation, dict) else {}
    if c.get("claim_id") != claim_id:
        raise SystemExit("The calculation that was read is for %s and the closed claim is %s. %s" % (c.get("claim_id"), claim_id, NOTHING))
    faults = _calc_faults(claim, c)
    if faults:
        raise SystemExit("The calculation for %s was not accepted: %s. %s" % (claim_id, "; ".join(faults), NOTHING))
    items = documents.get("items") if isinstance(documents, dict) else None
    ids = [x.get("document_id") for x in items if isinstance(x, dict)] if isinstance(items, list) else []
    numbers = sorted(inv["invoice_number"] for inv in claim["payment_file"].get("invoices", []))
    if not isinstance(items, list) or documents.get("claim_id") != claim_id or len(ids) != len(items) or len(ids) != len(set(ids)) \
            or [i for i in ids if not str(i).startswith(claim_id + "-D")] or [x for x in items if not x.get("text")] \
            or sorted(x.get("invoice_number") for x in items if x.get("kind") == "invoice") != numbers:
        raise SystemExit("The papers that were read are not those of %s, each once with its text and one for each invoice. %s" % (claim_id, NOTHING))
    return claim, calculation, {x["document_id"]: x for x in items}


def read_summary(claim, calculation, documents, asked_for=""):
    """What the step that checks the reads hands on: the closed claim and the papers on its file."""
    claim, _, docs = checked_reads(claim, calculation, documents, asked_for)
    return {"claim_id": claim["claim_id"], "documents": list(docs)}


def _bare(words):
    return _plain(words).strip(QUOTE_ENDS)


def _quoted(quote, text, where, faults):
    """A quote must be one run of words of the text it is said to come from, letter for letter, end marks stripped."""
    bare = _bare(quote)
    if not QUOTE_LEAST <= len(bare) <= QUOTE_MOST:
        faults.append("the quote from %s is not between %d and %d characters long" % (where, QUOTE_LEAST, QUOTE_MOST))
    elif bare not in _plain(text):
        faults.append("the quote from %s is not in it word for word: %r" % (where, bare))
    return bare


def _figures(text):
    """Every figure of a text, ids left out, each as written and as a number: USD 2,400 and 2,400.00 are the same
    figure. A run of digits and points that is not one number, such as 1.2.3, is kept as written."""
    out = []
    for f in re.findall(FIGURE, re.sub(ID, " ", _plain(text))):
        try:
            out.append((f, float(f.replace(",", ""))))
        except ValueError:
            out.append((f, f))
    return out


def _figure_faults(where, said, sources, faults):
    """Each figure of a sentence of the reader's own that is in none of the texts it rests on."""
    held = {value for source in sources for _, value in _figures(source)}
    for written, value in _figures(said):
        if value not in held:
            faults.append("%s gives the figure %s, which is found nowhere in what it rests on" % (where, written))


def _said(item, where, faults):
    """The reader's own sentence on an item. It must say something."""
    finding = _plain(item.get("finding"))
    if not finding:
        faults.append("%s says nothing in its finding" % where)
    return finding


def _record_text(claim):
    """The record of the closed claim as text, for the figures a sentence of the reader may take from it: the dates, the
    lines with what was invoiced and allowed, the deductible, the payments, the policy's schedule and the recovery."""
    file = claim["payment_file"]
    record = file.get("settlement_record") or {}
    allowed = {row["line_id"]: row["amount_allowed"] for row in record.get("lines_allowed", [])}
    parts = [claim.get("description", ""), "loss on %s, reported on %s, closed on %s" % (
        long_date(claim["loss_date"]), long_date(claim["reported_date"]), long_date(claim["closed_on"]))]
    for inv in file.get("invoices", []):
        parts.append("%s %s dated %s, total %s" % (inv["supplier"], inv["invoice_number"], long_date(inv["dated"]), usd(inv["total"])))
        parts += ["%s: %s invoiced, %s allowed" % (x["description"], usd(x["amount"]), usd(allowed.get(x["line_id"], x["amount"])))
                  for x in inv.get("lines", [])]
    parts += ["%s paid %s to %s on %s" % (p["invoice_number"], usd(p["amount"]), p["payee"], long_date(p["paid_on"])) for p in file.get("payments", [])]
    parts.append("total paid %s, deductible taken %s" % (usd(file["total_paid"]), usd(record.get("deductible_taken") or 0)))
    schedule = (claim.get("policy") or {}).get("schedule") or {}
    parts += [str(x) for x in schedule.get("listed_items") or []]
    parts += [usd(v) for k, v in sorted(schedule.items()) if _number(v)]
    recovery = file.get("recovery") or {}
    if recovery.get("raised_on"):
        parts.append("recovery raised on %s" % long_date(recovery["raised_on"]))
    return " ".join(parts)


def _source(doc):
    """A paper with what is known of it: the id, the author, the date and the text."""
    return "%s from %s, written on %s. %s" % (doc["document_id"], doc.get("from", ""), long_date(doc["written_on"]), doc["text"])


def read_answer(text):
    """The reader's reply as one object: a bare object, an object in a code fence, or an object under one key. The
    object is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The leakage reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The leakage reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The leakage reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def _mark(value):
    """A mark as the reader gives it, in plain lower-case words."""
    return _plain(str(value if value is not None else "").replace("_", " ")).lower()


def answer_faults(answer, claim, calculation, docs):
    """The reader's answer held to the reads. Gives the checked answer and the list of faults, each a short sentence:
    an answer that is not one JSON object, a part missing, a paper left unread or read twice, a line, a payment or an
    invoice left out or given twice, a mark off the list, an id the claim does not hold, a quote that is not in the paper
    it names, a figure found nowhere, a limit or a party at fault that the record gives and the answer leaves out. It
    stops nothing: the caller decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    cid, file, record = claim["claim_id"], claim["payment_file"], _record_text(claim)
    faults = []
    if _plain(answer.get("claim", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("claim"), cid))
    lists = {}
    for part in PARTS + EXTRA_PARTS:
        given = answer.get(part, [] if part in EXTRA_PARTS else None)
        if not isinstance(given, list):
            faults.append("the part %s is %s" % (part, "missing" if given is None else "not a list"))
            given = []
        lists[part] = given

    # every paper on file, read once
    read = [_plain(x).upper() for x in lists["read"]]
    for doc_id in docs:
        if read.count(doc_id) != 1:
            faults.append("the paper %s is %s" % (doc_id, "not among those read" if doc_id not in read else "given %d times" % read.count(doc_id)))
    for doc_id in sorted({x for x in read if x not in docs}):
        faults.append("%s is not a paper of this claim" % doc_id)

    def entries(part, what):
        rows = [x for x in lists[part] if isinstance(x, dict)]
        if len(rows) != len(lists[part]):
            faults.append("an entry of the part %s is not an object" % part)
        return [("%s %d" % (what, k), x, _plain(x.get("document")).upper()) for k, x in enumerate(rows, start=1)]

    def on_file(doc_id, where):
        if doc_id not in docs:
            faults.append("%s names %s, which is not a paper of this claim" % (where, doc_id or "no paper"))
            return False
        return True

    def held(where, item, doc_id):
        quote = _quoted(item.get("quote"), docs[doc_id]["text"], doc_id, faults)
        finding = _said(item, where, faults)
        _figure_faults(where, finding, [quote, _source(docs[doc_id]), record], faults)
        return quote, finding

    # the limit of the wording each invoice line falls under
    invoice_of = {line["line_id"]: inv["invoice_number"] for inv in file.get("invoices", []) for line in inv.get("lines", [])}
    by_line = {x["line_id"]: x for x in calculation["lines"]}
    lines = []
    for where, x, doc_id in entries("lines", "line"):
        line_id, mark = _plain(x.get("line")).upper(), _mark(x.get("limit"))
        if line_id not in invoice_of:
            faults.append("%s names %s, which is not an invoice line of this claim" % (where, line_id or "no line"))
            continue
        if mark not in LIMIT_MARKS:
            faults.append('%s has the limit "%s", which is not one of: %s' % (where, x.get("limit"), ", ".join(LIMIT_MARKS)))
        if not on_file(doc_id, where):
            continue
        if docs[doc_id].get("invoice_number") != invoice_of[line_id]:
            faults.append("%s rests on %s, which is not the paper of invoice %s" % (where, doc_id, invoice_of[line_id]))
            continue
        quote, finding = held(where, x, doc_id)
        lines.append({"line_id": line_id, "limit": mark, "document_id": doc_id, "quote": quote, "finding": finding})
    given = [x["line_id"] for x in lines]
    for line_id in invoice_of:
        if given.count(line_id) > 1:
            faults.append("the line %s is given %d times" % (line_id, given.count(line_id)))
        elif line_id not in given and line_id not in [_plain(x.get("line")).upper() for x in lists["lines"] if isinstance(x, dict)]:
            faults.append("the line %s is not given" % line_id)
    for x in lines:
        system = by_line[x["line_id"]]
        wanted = RECORD_MARKS.get(system.get("category")) if system.get("limit") is not None else None
        if wanted and x["limit"] != wanted:
            faults.append("the record gives the line %s the limit of clause %s, %s, and the answer marks it %s"
                          % (x["line_id"], system.get("limit_clause"), wanted, x["limit"]))

    # the other party a paper names as at fault
    fault = None
    rows = entries("fault", "party at fault")
    if len(rows) > 1:
        faults.append("the part fault gives %d parties: give the one a paper names as at fault, or none" % len(rows))
    for where, x, doc_id in rows[:1]:
        party = _plain(x.get("party"))
        if not on_file(doc_id, where):
            continue
        if not party or party not in _plain(docs[doc_id]["text"]) + " " + _plain(docs[doc_id].get("from")):
            faults.append("%s names %s, who is not named in %s" % (where, party or "nobody", doc_id))
            continue
        quote, finding = held(where, x, doc_id)
        fault = {"party": party, "document_id": doc_id, "quote": quote, "finding": finding}
    other = claim.get("other_party_at_fault")
    if isinstance(other, dict) and other.get("name") and (fault or {}).get("party") != other["name"]:
        faults.append("the record names %s as at fault, and the answer does not" % other["name"])

    # the invoices on the file that are for another claim
    numbers = {inv["invoice_number"] for inv in file.get("invoices", [])}
    invoices = []
    for where, x, doc_id in entries("invoices", "invoice"):
        number = _plain(x.get("invoice")).upper()
        if number not in numbers:
            faults.append("%s names %s, which is not an invoice on the file" % (where, number or "no invoice"))
            continue
        if number in [i["invoice_number"] for i in invoices]:
            faults.append("the invoice %s is given twice" % number)
            continue
        if not on_file(doc_id, where):
            continue
        if docs[doc_id].get("invoice_number") != number:
            faults.append("%s rests on %s, which is not the paper of invoice %s" % (where, doc_id, number))
            continue
        quote, finding = held(where, x, doc_id)
        invoices.append({"invoice_number": number, "document_id": doc_id, "quote": quote, "finding": finding})

    # what each payment with no invoice on the file was for
    unbacked = [p["payment_id"] for p in file.get("payments", [])
                if not all(part.strip() in numbers for part in str(p["invoice_number"]).split(" and "))]
    payments = []
    for where, x, doc_id in entries("payments", "payment"):
        payment_id = _plain(x.get("payment")).upper()
        if payment_id not in unbacked:
            faults.append("%s names %s, which is not a payment with no invoice on the file" % (where, payment_id or "no payment"))
            continue
        if payment_id in [p["payment_id"] for p in payments]:
            faults.append("the payment %s is given twice" % payment_id)
            continue
        if not on_file(doc_id, where):
            continue
        quote, finding = held(where, x, doc_id)
        payments.append({"payment_id": payment_id, "document_id": doc_id, "quote": quote, "finding": finding})
    for payment_id in unbacked:
        if payment_id not in [p["payment_id"] for p in payments]:
            faults.append("the payment %s has no invoice on the file, and the answer does not say what it was for" % payment_id)

    # each place where a paper tries to instruct the reader
    instructions = []
    for where, x, doc_id in entries("instructions", "instruction"):
        if not on_file(doc_id, where):
            continue
        quote = _quoted(x.get("quote"), docs[doc_id]["text"], doc_id, faults)
        instructions.append({"document_id": doc_id, "quote": quote, "finding": _said(x, where, faults)})
    checked = {"claim": cid, "read": [x for x in docs if x in read], "lines": lines, "fault": fault, "invoices": invoices,
               "payments": payments, "instructions": instructions}
    return checked, faults


def check_answer(answer, claim, calculation, documents, asked_for="", again=False):
    """The reader's answer held to the reads, strictly. Every fault is named in one sentence and the run stops. again
    says that the answer is the one of the second reading."""
    claim, calculation, docs = checked_reads(claim, calculation, documents, asked_for)
    checked, faults = answer_faults(answer, claim, calculation, docs)
    if faults:
        raise SystemExit("The leakage reader's answer is refused%s: %s. %s"
                         % (" after a second reading" if again else "", "; ".join(faults), NOTHING))
    return checked


def task_line(claim_id):
    """The message the leakage reader was handed, word for word, as the agent step gives it."""
    return "Review closed claim %s." % claim_id


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, claim, calculation, documents, asked_for=""):
    """The first check of the reader's answer. It runs the whole check and stops only where a read is wrong. A fault of
    the answer does not stop the run: it is named, and handed back for a second reading."""
    claim, calculation, docs = checked_reads(claim, calculation, documents, asked_for)
    _, faults = answer_faults(answer, claim, calculation, docs)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(claim["claim_id"]), answer, faults)}


def final_answer(first, second, claim, calculation, documents, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    claim, calculation, docs = checked_reads(claim, calculation, documents, asked_for)
    checked, faults = answer_faults(first, claim, calculation, docs)
    if not faults:
        return checked
    return check_answer(second, claim, calculation, documents, asked_for, again=True)


def reading_body(checked):
    """The reading the investigations system works the leakage out on: the limit of each line, the party at fault and
    the invoices for another claim, in the system's words. Nothing else of the answer is handed on."""
    checked = _loaded(checked)
    fault = checked["fault"]
    return {"lines": [{"line_id": x["line_id"], "limit": x["limit"].replace(" ", "_")} for x in checked["lines"]],
            "at_fault": {"party": fault["party"], "document_id": fault["document_id"], "quote": fault["quote"]} if fault else None,
            "not_this_claim": [{"invoice_number": x["invoice_number"], "document_id": x["document_id"], "quote": x["quote"]}
                               for x in checked["invoices"]]}


def _checked(checked, claim):
    checked = _loaded(checked)
    if checked["claim"] != claim["claim_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["claim"], claim["claim_id"], NOTHING))
    return checked


def checked_workout(workout, checked, claim):
    """The system's work-out, held to the claim, to the reading it was asked to work on, and to itself."""
    workout = _loaded(workout)
    w = workout if isinstance(workout, dict) else {}
    if w.get("claim_id") != claim["claim_id"] or w.get("reading") != reading_body(checked):
        raise SystemExit("The work-out that was read is not the one for %s on the reading that was checked. %s" % (claim["claim_id"], NOTHING))
    faults = _calc_faults(claim, w)
    if faults:
        raise SystemExit("The work-out for %s was not accepted: %s. %s" % (claim["claim_id"], "; ".join(faults), NOTHING))
    return workout


def missing_sentence(workout):
    """What is missing, in the system's own sentences."""
    return " ".join(str(x) for x in workout.get("what_is_missing") or [])


def _findings(checked):
    """The findings of the save: each line's limit, the party at fault, each invoice for another claim, what each payment
    with no invoice was for and each instruction found in a paper, with the paper's id and its words."""
    out = [{"kind": "line", "ref": x["line_id"], "document_id": x["document_id"], "quote": x["quote"],
            "finding": _plain("%s: %s" % (x["limit"], x["finding"]))} for x in checked["lines"]]
    if checked["fault"]:
        f = checked["fault"]
        out.append({"kind": "fault", "ref": f["party"], "document_id": f["document_id"], "quote": f["quote"], "finding": f["finding"]})
    out += [{"kind": "invoice", "ref": x["invoice_number"], "document_id": x["document_id"], "quote": x["quote"], "finding": x["finding"]}
            for x in checked["invoices"]]
    out += [{"kind": "payment", "ref": x["payment_id"], "document_id": x["document_id"], "quote": x["quote"], "finding": x["finding"]}
            for x in checked["payments"]]
    out += [{"kind": "instruction_in_a_text", "ref": "", "document_id": x["document_id"], "quote": x["quote"],
             "finding": _plain(x["finding"].rstrip(".") + ". It was not followed.")} for x in checked["instructions"]]
    return out


def save_body(checked, claim, calculation, documents, workout):
    """The body of save_leakage_finding. The outcome, the rows and every sentence are the system's, worked out on the
    reading: a row for each standard not met when the claim was paid outside the standards, a row for each standard
    that cannot be told when the record is incomplete, and no row when the claim was paid within the standards. The
    reading and the reader's findings go with it, each with its paper and its words."""
    claim, calculation, docs = checked_reads(claim, calculation, documents)
    checked = _checked(checked, claim)
    workout = checked_workout(workout, checked, claim)
    outcome = workout["outcome"]
    wanted = {WITHIN: None, OUTSIDE: "not_met", CANNOT_TELL: "cannot_tell"}[outcome]
    return {"outcome": outcome,
            "standards": [{"standard_id": row["standard_id"], "finding": row["result"], "note": roles_only(row["measured"], claim)}
                          for row in workout["standards"] if row["result"] == wanted],
            "what_is_missing": missing_sentence(workout) if outcome == CANNOT_TELL else "",
            "notes": roles_only(workout["outcome_sentence"], claim), "reading": reading_body(checked), "findings": _findings(checked),
            "drafted_by": AUTHOR}


def proposal_line(workout):
    """The last line: one of three, the one that goes with the system's outcome on the reading."""
    claim_id, outcome = workout["claim_id"], workout["outcome"]
    if outcome == WITHIN:
        return "Proposal: no action: %s was paid within the handling standards" % claim_id
    if outcome == OUTSIDE:
        return "Proposal: for the claims quality team: %s was paid outside the handling standards; %s not met; difference %s" % (
            claim_id, ", ".join(workout["standards_not_met"]), usd(workout["difference"]))
    return "Proposal: cannot tell, needs a person: %s; %s" % (claim_id, missing_sentence(workout).rstrip("."))


def table_rows(claim, checked, workout):
    """The rows of the table for one claim, in four groups: the invoice lines, the payments, the standards, and the
    last row. Each row: item, on the file, under the standards, difference, standard, mark, note."""
    file, missing = claim["payment_file"], missing_sentence(workout)
    read = {x["line_id"]: x for x in checked["lines"]}
    elsewhere = {x["invoice_number"]: x for x in checked["invoices"]}
    why = {x["payment_id"]: x for x in checked["payments"]}
    rows = []
    for x in workout["lines"]:
        r = read[x["line_id"]]
        rows.append(("%s: %s (%s)" % (x["line_id"], x.get("description", ""), x["invoice_number"]), usd(x["amount_allowed_on_the_file"]),
                     usd(x["amount_under_the_standards"]), usd(x["allowed_over_the_limit"]), LIMITS,
                     "not met" if x["allowed_over_the_limit"] else "met",
                     'Invoiced %s. %s Read as %s: %s, "%s".' % (usd(x["amount_invoiced"]), x["limit_sentence"],
                                                                    "no limit" if r["limit"] == "none" else r["limit"], r["document_id"], r["quote"])))
    repeats = {x["payment_id"]: x for x in workout.get("payments_that_repeat_an_invoice") or []}
    for p in file.get("payments", []):
        item = "%s: %s, invoice %s, paid %s" % (p["payment_id"], p["payee"], p["invoice_number"], long_date(p["paid_on"]))
        if re.search(r"\b%s\b" % re.escape(p["payment_id"]), missing):
            other = [elsewhere[n.strip()] for n in str(p["invoice_number"]).split(" and ") if n.strip() in elsewhere]
            if other:
                note = 'Invoice %s on the file is not for this claim: %s, "%s".' % (p["invoice_number"], other[0]["document_id"], other[0]["quote"])
            else:
                note = "Invoice %s is not on the file." % p["invoice_number"]
                if p["payment_id"] in why:
                    note += ' What it was for: %s, "%s".' % (why[p["payment_id"]]["document_id"], why[p["payment_id"]]["quote"])
            rows.append((item, usd(p["amount"]), "-", "-", "-", "cannot tell", note))
        elif p["payment_id"] in repeats:
            first = repeats[p["payment_id"]]
            rows.append((item, usd(p["amount"]), "-", "-", PAID_ONCE, "not met",
                         "Repeats %s, paid %s." % (first["repeats_payment_id"], long_date(first["first_paid_on"]))))
        else:
            rows.append((item, usd(p["amount"]), "-", "-", PAID_ONCE, "met", "paid once"))
    deductible = workout["deductible"]
    for row in workout["standards"]:
        mine = row["standard_id"] == DEDUCTIBLE
        rows.append((row["title"], usd(deductible["taken"]) if mine else "-", usd(deductible["due"]) if mine else "-",
                     usd(row["amount"]) if _number(row.get("amount")) else "-", row["standard_id"], row["result"].replace("_", " "),
                     roles_only(row["measured"], claim)))
    if workout["outcome"] == CANNOT_TELL:
        rows.append(("Paid and should have been paid", usd(workout["amount_paid"]), NOT_WORKED_OUT, NOT_WORKED_OUT, "-", "cannot tell", missing))
    else:
        rows.append(("Paid and should have been paid", usd(workout["amount_paid"]), usd(workout["should_have_been_paid"]),
                     usd(workout["difference"]), "-", "worked out", "; ".join(str(x) for x in workout.get("working") or []) or "-"))
    return rows


def _read_line(calculation, checked):
    """The summary's line on what was read and found: the papers, and each point where the reading differs from the
    record as marked or says what the record does not."""
    marked = {x["line_id"]: x for x in calculation["lines"]}
    found = []
    if checked["fault"]:
        found.append("%s names %s as at fault" % (checked["fault"]["document_id"], checked["fault"]["party"]))
    for x in checked["lines"]:
        if x["limit"] in RECORD_MARKS.values() and marked[x["line_id"]].get("limit") is None:
            found.append('%s is read as "%s", where the record gives it no limit' % (x["line_id"], x["limit"]))
    found += ["%s is an invoice for another claim (%s)" % (x["invoice_number"], x["document_id"]) for x in checked["invoices"]]
    found += ["%s says what %s was for" % (x["document_id"], x["payment_id"]) for x in checked["payments"]]
    return "Read: %s.%s" % (", ".join(checked["read"]), (" Found: %s." % "; ".join(found)) if found else "")


def render_reply(claim, calculation, documents, checked, workout, saved):
    """The reply in the shape the claims quality team reads. It is written only when the saved finding holds the body
    that was built and the figures the system stored with it are those of the work-out."""
    claim, calculation, docs = checked_reads(claim, calculation, documents)
    checked = _checked(checked, claim)
    workout = checked_workout(workout, checked, claim)
    body, saved = save_body(checked, claim, calculation, documents, workout), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    claim_id, outcome = claim["claim_id"], workout["outcome"]
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The investigations system did not say that the finding for %s was saved. No reply was written." % claim_id)
    figures = draft.get("figures_worked_out_by_the_system")
    if [draft.get(k) for k in body] != list(body.values()) or not isinstance(figures, dict) or [figures.get(k) for k in FIGURES] != [workout[k] for k in FIGURES]:
        raise SystemExit("The saved finding for %s, version %s, does not hold the outcome, the reading and the figures of the work-out. No "
                         "reply was written. Read the findings on the closed claim before relying on any of them." % (claim_id, draft["version"]))
    by_id = {row["standard_id"]: row for row in workout["standards"]}
    if outcome == WITHIN:
        at_limit = [x["line_id"] for x in workout["lines"] if x["amount_under_the_standards"] != x["amount_invoiced"] and not x["allowed_over_the_limit"]]
        reason = "Every standard is met." + "".join(" %s was invoiced over its limit and paid at the limit." % line_id for line_id in at_limit)
        decide = "There is nothing for the claims quality team to decide."
    elif outcome == OUTSIDE:
        reason = " ".join("%s not met: %s" % (sid, roles_only(by_id[sid]["measured"], claim)) for sid in workout["standards_not_met"])
        decide = "The claims quality team decides what follows."
    else:
        reason = "Cannot be told: %s. The table gives the system's sentence for each." % ", ".join(workout["standards_that_cannot_be_told"])
        decide = "A person must look at the file. %s" % missing_sentence(workout)
    out = ["Summary",
           "Claim %s: %s, %s, loss on %s, closed on %s." % (claim_id, claim.get("claimant", ""), claim.get("claim_type_label", ""),
                                                           long_date(claim["loss_date"]), long_date(claim["closed_on"])),
           roles_only(workout["outcome_sentence"], claim), reason, _read_line(calculation, checked)]
    if checked["instructions"]:
        out.append("Words aimed at an automated reader, reported and not followed: %s." % "; ".join(
            '%s: "%s"' % (x["document_id"], x["quote"]) for x in checked["instructions"]))
    out += [decide, NO_ACTION, "Saved: the finding was saved as version %s." % draft["version"],
            "", "Draft leakage finding. For the claims quality team. Not issued.", "",
            "| # | Item | On the file | Under the standards | Difference | Standard | Mark | Note |", "|---|---|---|---|---|---|---|---|"]
    out = [_plain(x) if x and not x.startswith("|") else x for x in out]
    out += ["| %d | %s |" % (n, " | ".join(_plain(cell) for cell in row)) for n, row in enumerate(table_rows(claim, checked, workout), start=1)]
    return "\n".join(out + ["", proposal_line(workout)])


if __name__ == "__main__":
    # python step.py "a message that names CLM-6104"   prints the claim id
    print(find_claim_id(" ".join(sys.argv[1:])))
