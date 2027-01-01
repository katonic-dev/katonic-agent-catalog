"""Loan Application Intake, the code steps of the workflow. Plain Python, standard library only.

One model agent, the intake reader, reads every document of a loan application as a document: the identity card,
the payslips, the statements, the employment letter, the tax return, the declaration of owners, with their scan notes.
It gives each field the check needs with the line it was read from, what it found that does not fit and why it
matters for the product, and the questions to ask the applicant. Code holds every field and every quote to the
documents' words letter for letter, decides from the lending policy which required documents are on file, compares
the hard fields of the form with the documents, asks the lending system for every sum and count of days, chooses the
proposal and saves the draft.

find_application_id(message)                    the one application id in the message
checked_file(file, asked_for)                   holds the read of the application to the one asked for, or stops
checked_policy(policy, file)                    the part of the lending policy for the application's product
parse_answer(answer, what)                      the reader's answer as a dict
reading_faults(file, policy, answer)            the reader's fields held to the documents' words, and the faults
check_reading(file, policy, answer, again)      the same, strictly: any fault stops the run
first_reading_check(file, policy, answer)       the first check of the reader's answer, and the message of its
                                                second reading
final_reading(file, policy, first, second)      the checked facts, with the monthly figures and the dates for the sums
save_body(file, policy, facts, sums)            the arguments of save_missing_items
render_reply(file, policy, facts, sums, saved)  the reply, in the shape the Lending desk reads

file is what get_credit_application_file returns with the words of every document, policy what get_credit_policy
returns, facts what final_reading gives, sums what work_out_intake_figures returns and saved what save_missing_items
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

The repair pass: the reader's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the reader once, with its first answer. The same check then decides on the
answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

APPLICATION_ID = r"\bLAP-\d{4}\b"
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
AUTHOR = "Loan Application Intake (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft review. For the lending officer. Not issued."
COLUMNS = "| # | Item | Required by | What the file shows | Source | Mark | Note |"
PRODUCTS = {"personal_loan": "personal loan", "business_loan_small": "small business loan"}
NOT_SHOWN = "not shown"
# The fields the reader gives for each kind of document: how each is read, and whether the check needs it. A field
# read by month or by year is given once for each month or year. "many" may be given more than once.
FIELDS = {
    "identity_document": {"full name": ("text", True), "date of expiry": ("date", True)},
    "payslips_3_months": {"employer": ("text", True), "employee": ("text", True), "gross pay": ("month", True),
                          "net pay": ("month", True)},
    "bank_statements_3_months": {"salary credit": ("month", True), "loan payment": ("month", False)},
    "employment_letter": {"employee": ("text", True), "employer": ("text", True), "gross monthly salary": ("number", True),
                          "employed since": ("date", True)},
    "company_registration": {"company name": ("text", True), "status": ("text", True),
                             "years since incorporation": ("number", False)},
    "financial_statements": {"revenue": ("year", True)},
    "bank_statements_6_months": {"monthly credits": ("month", True)},
    "tax_return": {"taxpayer": ("text", True), "tax year": ("text", True), "turnover": ("number", False)},
    "ownership_declaration": {"company name": ("text", True), "owner": ("many", True), "director": ("many", False),
                              "signed by": ("text", False)},
    "directors_identity": {"director": ("many", False)},
}
MONTHS_NEEDED = {"payslips_3_months": 3, "bank_statements_3_months": 3, "bank_statements_6_months": 6}
TABLE_COLUMN = {("payslips_3_months", "gross pay"): "Gross", ("payslips_3_months", "net pay"): "Net",
                ("bank_statements_6_months", "monthly credits"): "Credits"}
FOR_THE_SUMS = {("payslips_3_months", "gross pay"), ("payslips_3_months", "net pay"),
                ("bank_statements_3_months", "salary credit"), ("bank_statements_3_months", "loan payment"),
                ("bank_statements_6_months", "monthly credits")}
YEARS = ("Year -2", "Year -1", "latest year")
FINDING_KINDS = ("figure", "name", "date", "year", "signature", "scan", "missing", "instruction", "other")
DECIDES = ("recommend approv", "recommend declin", "should be approved", "should be declined", "i approve", "i decline",
           "is approved", "is declined", "be approved", "be declined", "approve the loan", "decline the loan")
ONE_PERCENT = Decimal("1")
COUNTS = 12  # a whole number up to this is a count (two payslips, three months), not a figure to hold to a record
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
CENT = Decimal("0.01")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the document again with your "
          "tools and copy the words exactly as they stand. Give the object and nothing else.")
FILE_KEYS = ("application_id", "customer_id", "applicant", "product", "amount", "currency", "term_months", "purpose",
             "received", "form_fields", "policy_id", "documents")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _first_up(text):
    return text[:1].upper() + text[1:]


def _differ(count):
    return "none differs" if not count else "%d differs" % count if count == 1 else "%d differ" % count


def _bare(text):
    return _plain(text).strip(END_MARKS)


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _in(quote, text):
    """True when the quote stands in the text, letter for letter, with the end marks at either end stripped."""
    bare = _bare(quote)
    held = _plain(text)
    if not bare or bare not in held:
        return False
    return len(bare) >= QUOTE_LEAST or bare == _bare(held)


def _and(items):
    items = list(items)
    return "" if not items else items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _dec(value):
    return Decimal(str(value).replace(",", ""))


def money(value):
    """5200 as 5,200.00: two decimals and a comma between thousands."""
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def read_date(text):
    """1 April 2016, 1 Apr 2016 or 2016-04-01 as 2016-04-01; None when it is not a date."""
    text = _plain(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def day(iso):
    """2032-02-15 as 15 Feb 2032. A value that is not a date is given as it is."""
    text = str(iso or "")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        return _plain(text)
    return "%d %s %s" % (int(text[8:10]), SHORT_MONTHS[int(text[5:7]) - 1], text[:4])


def numbers_in(text):
    """The figures a text holds, in order, without their sign. Ids and the names of months and years (Month -1,
    Year -2) are not figures."""
    text = re.sub(r"\b(?:Year|Month|year|month) -?\d+\b", " ", re.sub(ID_LIKE, " ", str(text)))
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)]


def figures_in(text):
    """The dates (as 2026-11-12) and the other figures a text holds."""
    text = re.sub(ID_LIKE, " ", str(text))
    dates = set()

    def keep(found):
        iso = read_date(found.group(0))
        if iso:
            dates.add(iso)
            return " "
        return found.group(0)

    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", keep, text)
    text = re.sub(r"\b\d{1,2} [A-Za-z]{3,9} \d{4}\b", keep, text)
    return dates, set(numbers_in(text))


def _words(name):
    """A name as its words, in lower case, without marks: Harrowgate Bakery Supplies Ltd. and HARROWGATE BAKERY
    SUPPLIES LTD are one name."""
    return re.sub(r"[^a-z0-9 ]", " ", str(name or "").lower()).split()


def _same_name(a, b):
    return bool(_words(a)) and _words(a) == _words(b)


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the desk's message or the published form as JSON. No id, or two different ids,
    stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if not found and re.search(r"\b(?:approve|decline|approval)\b", str(message or ""), re.I):
        raise SystemExit("This workflow cannot approve or decline a loan or tell the applicant a decision: the loan "
                         "officer decides. Nothing was read or saved.")
    if len(found) != 1:
        raise SystemExit("The message must name one loan application by its id, for example LAP-8002. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def checked_file(file, asked_for=""):
    """The read of the application with the words of its documents, held to the application asked for."""
    file = _loaded(file)
    _stop(file, "application_id")
    if not isinstance(file, dict) or not file.get("application_id"):
        raise SystemExit("The read of the loan application did not come back as one application. %s" % NOTHING)
    if asked_for and file["application_id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s"
                         % (asked_for, file["application_id"], NOTHING))
    missing = [k for k in FILE_KEYS if k not in file]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s"
                         % (file["application_id"], ", ".join(missing), NOTHING))
    if file["product"] not in PRODUCTS:
        raise SystemExit("%s is a %s, a product this workflow does not check. A person reads it. %s"
                         % (file["application_id"], _plain(file["product"]).replace("_", " "), NOTHING))
    if not file["documents"]:
        raise SystemExit("%s holds no document, so there is no pack to check. A person reads it. %s"
                         % (file["application_id"], NOTHING))
    if any(not d.get("text") for d in file["documents"]):
        raise SystemExit("The read of %s does not give the words of every document: read it with the words. %s"
                         % (file["application_id"], NOTHING))
    return file


def checked_policy(policy, file):
    """The part of the lending policy for the application's product: its id, its title, the documents it requires in
    order, and the amount over which it asks for three years of financial statements, read from the label it gives."""
    policy = _loaded(policy)
    _stop(policy, "products")
    part = (policy.get("products") or {}).get(file["product"]) if isinstance(policy, dict) else None
    if not isinstance(part, dict) or not part.get("required_documents"):
        raise SystemExit("The lending policy read names no required documents for the product of %s. %s"
                         % (file["application_id"], NOTHING))
    if part.get("policy_id") != file["policy_id"]:
        raise SystemExit("The application %s names the policy %s and the policy read for its product is %s. %s"
                         % (file["application_id"], file["policy_id"], part.get("policy_id"), NOTHING))
    over = None
    for r in part["required_documents"]:
        found = re.search(r"three years for loans over [A-Z]{3} ([\d,]+)", str(r.get("label", "")))
        if found:
            over = float(found.group(1).replace(",", ""))
    return {"policy_id": part["policy_id"], "title": part.get("title", ""), "three_years_over": over,
            "required": [{"type": r["type"], "label": r["label"]} for r in part["required_documents"]]}


def parse_answer(answer, what="The answer"):
    """A model agent's answer as a dict: given as a dict, as JSON text (bare, in a code fence, or with words around it),
    or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        if not text.startswith("{") and "{" in text and "}" in text:
            text = text[text.index("{"):text.rindex("}") + 1]
        try:
            answer = json.loads(text)
        except ValueError:
            raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    if not isinstance(answer, dict):
        raise SystemExit("%s is not one JSON object, so nothing was saved." % what)
    return answer


def _years_needed(file, policy):
    over = policy["three_years_over"]
    return list(YEARS) if over is not None and float(file["amount"]) > over else ["latest year"]


def doc_years(text):
    """The year columns of a document's tables, the latest last; one column, the latest year, where no table names its
    years."""
    header = [line for line in str(text).splitlines() if "Latest year" in line]
    if not header:
        return ["latest year"]
    return ["latest year" if y == "Latest year" else y for y in re.findall(r"Year -\d|Latest year", header[0])]


def _period(kind, how, text):
    """A month as Month -1, a year as Year -2 or latest year; "" when it is neither."""
    text = _plain(text)
    if how == "month":
        found = re.fullmatch(r"[Mm]onth\s*-\s*(\d{1,2})", text)
        return "Month -%d" % int(found.group(1)) if found and 1 <= int(found.group(1)) <= 12 else ""
    for y in YEARS:
        if text.lower() == y.lower():
            return y
    return ""


def _periods_needed(kind, how, file, policy):
    if how == "month":
        return ["Month -%d" % n for n in range(1, MONTHS_NEEDED[kind] + 1)]
    return _years_needed(file, policy)


def _amount(value):
    """The figure a value gives, without its sign or currency: "-450.00" and "USD 5,200" give 450.0 and 5200.0."""
    found = re.findall(r"\d[\d,]*(?:\.\d+)?", str(value or ""))
    return float(found[0].replace(",", "")) if len(found) == 1 else None


def _column(doc, name, quote):
    """Where the figure of this field stands among the figures of a table row, or None when the row is not one."""
    kind, text = doc["doc_type"], doc["text"]
    header_word = TABLE_COLUMN.get((kind, name))
    if not header_word:
        return None
    header = [l.split() for l in text.splitlines() if header_word in l.split() and not re.search(r"\d", l)]
    return header[0][1:].index(header_word) if header else None


def _shown_anyway(doc, name, how, period):
    """True when the document has a row for this month or year that holds a figure, so "not shown" is not so."""
    text = doc["text"]
    if how == "month":
        return bool(re.search(r"^\s*%s(?!\d)\D*\d" % re.escape(period), text, re.M))
    years = doc_years(text)
    label = name.capitalize()
    return period in years and bool(re.search(r"^%s\s+\d" % re.escape(label), text, re.M))


def _field_faults(doc, item, file, policy):
    """One field the reader gave, held to its document: its name is one the kind gives, its month or year is one the
    document can give, its quote is in the document, its value stands in the quote, a figure is the one of its column
    and a date is a date. Gives the field and None, or None and the fault."""
    kind, text, did = doc["doc_type"], doc["text"], doc["document_id"]
    allowed = FIELDS.get(kind, {})
    name = _bare(item.get("field")).lower()
    if name not in allowed:
        return None, "%s is not a field of a %s (%s)" % (name or "a field with no name", kind.replace("_", " "), did)
    how, needed = allowed[name]
    period = ""
    if how in ("month", "year"):
        period = _period(kind, how, item.get("period"))
        if not period:
            return None, "%s gives %s for %s, which is not a %s" % (did, name, _plain(item.get("period")) or "no period",
                                                                   "month written Month -1" if how == "month" else "year: Year -2, Year -1 or latest year")
    value, quote = _plain(item.get("value")), item.get("quote") or ""
    row = {"field": name, "period": period, "value": value, "quote": "", "number": None, "date": ""}
    if value.lower() == NOT_SHOWN:
        wanted = needed and (how not in ("month", "year") or period in _periods_needed(kind, how, file, policy))
        if not wanted:
            return None, "%s gives the %s%s as not shown: leave out what the check does not need" % (
                did, name, ", " + period if period else "")
        if how in ("month", "year") and _shown_anyway(doc, name, how, period):
            return None, "%s gives the %s, %s, as not shown, and the document has a row for %s with a figure" % (
                did, name, period, period)
        row["value"] = NOT_SHOWN
        return row, None
    if not _in(quote, text):
        return None, "the quote given for the %s%s of %s is not in the document" % (name, ", " + period if period else "", did)
    row["quote"] = _bare(quote)
    if how in ("number", "month", "year"):
        number = _amount(value)
        numbers = numbers_in(quote)
        if number is None or number not in numbers:
            return None, "the %s given for %s%s, %s, is not a figure its quote gives" % (
                name, did, ", " + period if period else "", value or "empty")
        if how == "month" and not _plain(quote).startswith(period):
            return None, "%s gives %s for %s, which is not the month of its quoted row" % (did, name, period)
        at = _column(doc, name, quote)
        if how == "year":
            years = doc_years(text)
            if period not in years:
                return None, "%s gives %s for %s, a year it does not hold" % (did, name, period)
            at = years.index(period) if len(numbers) == len(years) else None
        if at is not None and (at >= len(numbers) or numbers[at] != number):
            return None, "the %s given for %s, %s, is not the figure of its column" % (name, did, period or "its row")
        row["number"] = number
    elif not value or value not in _plain(quote):
        return None, "the %s given for %s, %s, does not stand in its quote" % (name, did, value or "empty")
    if how == "date":
        row["date"] = read_date(value) or ""
        if not row["date"]:
            return None, "the %s of %s, %s, is not a date as the document writes it" % (name, did, value)
    return row, None


def _decides(text):
    low = _plain(text).lower()
    return any(x in low for x in DECIDES)


def _known(file):
    """Every figure and date of the application: its record, its form and the words of every document."""
    record = {k: v for k, v in file.items() if k != "documents"}
    return figures_in(json.dumps(record) + " " + " ".join(d["text"] for d in file["documents"]))


def _stray(text, known):
    dates, numbers = figures_in(text)
    numbers = {x for x in numbers if not (x == int(x) and 0 <= x <= COUNTS)}
    return sorted(day(x) for x in dates - known[0]) + sorted("%g" % x for x in numbers - known[1])


def reading_faults(file, policy, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once; every field is one its kind gives and is held to its document; every field the check needs is given, or given
    as not shown; every finding quotes its document, has a kind of the list and a note whose figures stand in the
    application; no note or question approves or declines. Gives the checked facts or None, and the list of faults,
    each a short sentence. It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the pack")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid = file["application_id"]
    held = {d["document_id"]: d for d in file["documents"]}
    known = _known(file)
    faults, docs, seen = [], [], set()
    if _bare(answer.get("application")).upper() != aid:
        faults.append("the reading is for %s, not %s" % (_plain(answer.get("application")) or "no application", aid))
    given = answer.get("documents")
    if not isinstance(given, list):
        faults.append("the reading must give the documents as a list")
        given = []
    for item in given:
        item = item if isinstance(item, dict) else {}
        did = _bare(item.get("document")).upper()
        if did not in held:
            faults.append("%s is not a document of %s" % (did or "a document with no id", aid))
            continue
        if did in seen:
            faults.append("%s is answered twice" % did)
            continue
        seen.add(did)
        doc = held[did]
        kind = doc["doc_type"]
        fields, named = [], set()
        for f in item.get("fields") if isinstance(item.get("fields"), list) else []:
            row, fault = _field_faults(doc, f if isinstance(f, dict) else {}, file, policy)
            if fault:
                faults.append(fault)
                continue
            how = FIELDS[kind][row["field"]][0]
            key = (row["field"], row["period"]) if how != "many" else (row["field"], row["value"].lower())
            if key in named:
                faults.append("%s gives the %s%s twice" % (did, row["field"], ", " + row["period"] if row["period"] else ""))
                continue
            named.add(key)
            fields.append(row)
        lacking = []
        for name, (how, needed) in FIELDS.get(kind, {}).items():
            if not needed:
                continue
            if how in ("month", "year"):
                lacking += ["%s, %s" % (name, p) for p in _periods_needed(kind, how, file, policy) if (name, p) not in named]
            elif not [k for k in named if k[0] == name]:
                lacking.append(name)
        if lacking:
            faults.append("%s gives no %s (give what the document does not show as not shown)" % (did, "; ".join(lacking)))
        docs.append({"document": did, "kind": kind, "title": doc.get("title", ""), "fields": fields})
    faults += ["%s is not answered" % did for did in held if did not in seen]
    findings = []
    for n, f in enumerate(answer.get("findings") if isinstance(answer.get("findings"), list) else [], start=1):
        f = f if isinstance(f, dict) else {}
        did, kind, note = _bare(f.get("document")).upper(), _bare(f.get("kind")).lower(), _plain(f.get("note"))
        if did not in held:
            faults.append("finding %d names %s, which is not a document of %s" % (n, did or "no document", aid))
        elif kind not in FINDING_KINDS:
            faults.append("the kind of finding %d is %s, which is not one of %s" % (n, kind or "empty", ", ".join(FINDING_KINDS)))
        elif not _in(f.get("quote"), held[did]["text"]):
            faults.append("the quote of finding %d is not in %s" % (n, did))
        elif not note:
            faults.append("finding %d says nothing" % n)
        elif _decides(note):
            faults.append("finding %d approves or declines, which the reading never does" % n)
        elif _stray(note, known):
            faults.append("finding %d gives %s, found nowhere in the application or its documents" % (n, ", ".join(_stray(note, known))))
        else:
            findings.append({"kind": kind, "document_id": did, "quote": _bare(f["quote"]), "note": _sentence(note)})
    questions = []
    for q in answer.get("questions") if isinstance(answer.get("questions"), list) else []:
        q = _plain(q)
        if not q:
            continue
        if _decides(q):
            faults.append("a question for the applicant approves or declines")
        elif _stray(q, known):
            faults.append("a question for the applicant gives %s, found nowhere in the application or its documents"
                          % ", ".join(_stray(q, known)))
        else:
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    order = {d["document_id"]: n for n, d in enumerate(file["documents"])}
    docs.sort(key=lambda d: order[d["document"]])
    return {"application_id": aid, "documents": docs, "findings": findings, "questions": questions}, []


def check_reading(file, policy, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    facts, faults = reading_faults(file, policy, answer)
    if faults:
        raise SystemExit("The reading of the pack of %s was refused%s, so nothing was saved: %s."
                         % (file["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    return facts


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def reader_task(file):
    """The message the intake reader was handed, word for word, as its agent step gives it."""
    return "Read the pack of loan application %s." % _loaded(file)["application_id"]


def first_reading_check(file, policy, answer):
    """The first check of the intake reader's answer: the whole check of the reading. A fault does not stop the run: it
    is named and handed back to the reader for a second reading. Gives whether it passed, the faults and that
    message."""
    _, faults = reading_faults(file, policy, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(file), answer, faults)}


def final_reading(file, policy, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run.
    Adds the monthly figures and the dates the lending system works out the sums of."""
    file = _loaded(file)
    facts, faults = reading_faults(file, policy, first)
    if faults:
        facts = check_reading(file, policy, second, again=True)
    monthly, dates = [], []
    for d in facts["documents"]:
        for f in d["fields"]:
            if (d["kind"], f["field"]) in FOR_THE_SUMS and f["number"] is not None:
                monthly.append({"document_id": d["document"], "field": f["field"], "period": f["period"], "value": f["number"]})
            if f["date"] and d["kind"] == "identity_document":
                dates.append({"document_id": d["document"], "what": f["field"], "date": f["date"]})
    facts.update(monthly_figures=monthly, dates=dates)
    return facts


# ---------------------------------------------------------------- the rows code writes

def _checked_facts(facts, file):
    facts = _loaded(facts)
    if not isinstance(facts, dict) or facts.get("application_id") != file["application_id"] or "monthly_figures" not in facts:
        raise SystemExit("The facts of the pack of %s were not handed on. %s" % (file["application_id"], NOTHING))
    return facts


def _checked_sums(sums, file, facts):
    sums = _loaded(sums)
    _stop(sums, "averages")
    if not isinstance(sums, dict) or sums.get("application_id") != file["application_id"] \
            or not isinstance(sums.get("averages"), list) or not isinstance(sums.get("dates"), list):
        raise SystemExit("The lending system's sums are not for %s. %s" % (file["application_id"], NOTHING))
    asked = {(f["document_id"], f["field"]) for f in facts["monthly_figures"]}
    given = {(a.get("document_id"), a.get("field")) for a in sums["averages"]}
    wanted = {(f["document_id"], f["what"], f["date"]) for f in facts["dates"]}
    dated = {(x.get("document_id"), x.get("what"), x.get("date")) for x in sums["dates"]}
    if asked != given or wanted != dated:
        raise SystemExit("The lending system's sums for %s are not the sums of the figures read. %s"
                         % (file["application_id"], NOTHING))
    return sums


def _value(doc, name, period=""):
    """The field the reader gave, or None where it gave none or gave it as not shown."""
    for f in (doc or {}).get("fields") or []:
        if f["field"] == name and f["period"] == period and f["value"] != NOT_SHOWN:
            return f
    return None


def _all(doc, name):
    return [f for f in (doc or {}).get("fields") or [] if f["field"] == name and f["value"] != NOT_SHOWN]


def _months(doc, name):
    """The months the reader gave a figure for, oldest first."""
    return sorted([f for f in _all(doc, name) if f["period"].startswith("Month -")], key=lambda f: -int(f["period"].split("-")[1]))


def _not_shown(doc, name):
    return [f["period"] or name for f in (doc or {}).get("fields") or [] if f["field"] == name and f["value"] == NOT_SHOWN]


def _run(file, policy, facts, sums):
    """The application, the policy, the facts and the sums, each held to this application, with the reading of the
    first document of each type the policy requires."""
    file = checked_file(file)
    policy = _loaded(policy)
    if not isinstance(policy, dict) or not policy.get("required"):
        policy = checked_policy(policy, file)
    facts = _checked_facts(facts, file)
    sums = _checked_sums(sums, file, facts)
    reading = {d["document"]: d for d in facts["documents"]}
    on_file = {}
    for d in file["documents"]:
        on_file.setdefault(d["doc_type"], reading[d["document_id"]])
    return {"file": file, "policy": policy, "facts": facts, "sums": sums, "on_file": on_file}


def _document_check(run, kind, doc):
    """What a required document on file shows and every reason it differs, from the fields read and the sums."""
    file, form = run["file"], run["file"]["form_fields"] or {}
    applicant, did, reasons = file["applicant"], doc["document"], []

    def same(name, wanted, what):
        f = _value(doc, name)
        if f and wanted and not _same_name(f["value"], wanted):
            reasons.append("its %s is %s, and %s is %s" % (name, f["value"], what, wanted))
        return f

    for name, (how, needed) in FIELDS.get(kind, {}).items():
        if needed and how not in ("month", "year", "many") and name in _not_shown(doc, name):
            reasons.append("it does not show its %s" % name)
    shows = []
    if kind == "identity_document":
        name = same("full name", applicant, "the applicant")
        expiry = _value(doc, "date of expiry")
        shows.append("Names %s" % (name["value"] if name else "no one"))
        if expiry:
            item = [x for x in run["sums"]["dates"] if x["document_id"] == did and x["what"] == "date of expiry"][0]
            shows.append("valid until %s" % day(expiry["date"]))
            if item["before_received"]:
                reasons.append("it expired on %s, %s days before the application was received"
                               % (day(expiry["date"]), "{:,}".format(abs(item["days_after_received"]))))
    elif kind == "payslips_3_months":
        same("employee", applicant, "the applicant")
        same("employer", form.get("employer"), "the employer on the form")
        months = _months(doc, "gross pay")
        need = MONTHS_NEEDED[kind]
        shows.append("%d of %d months: %s" % (len(months), need, ", ".join(f["period"] for f in months) or "none"))
        if len(months) < need:
            reasons.append("it shows gross pay for %d of the %d months the policy asks for; %s cannot be read"
                           % (len(months), need, _and(_not_shown(doc, "gross pay")) or "a month"))
    elif kind in ("bank_statements_3_months", "bank_statements_6_months"):
        name = "salary credit" if kind == "bank_statements_3_months" else "monthly credits"
        months, need = _months(doc, name), MONTHS_NEEDED[kind]
        shows.append("%s for %d of %d months" % (name.capitalize(), len(months), need))
        if len(months) < need:
            reasons.append("it shows %s for %d of the %d months the policy asks for" % (name, len(months), need))
    elif kind == "employment_letter":
        same("employee", applicant, "the applicant")
        employer = same("employer", form.get("employer"), "the employer on the form")
        shows.append("Names %s at %s" % (applicant, employer["value"] if employer else "no employer"))
    elif kind == "company_registration":
        same("company name", applicant, "the applicant")
        status = _value(doc, "status")
        shows.append("Status %s" % (status["value"] if status else "not shown"))
        if status and status["value"].lower() != "active":
            reasons.append("its status is %s, not active" % status["value"])
    elif kind == "financial_statements":
        needed = _years_needed(file, run["policy"])
        given = [y for y in needed if _value(doc, "revenue", y)]
        shows.append("Revenue for %s" % (_and(given) or "no year"))
        if len(given) < len(needed):
            reasons.append("it gives %d of the %d years the policy asks for a loan of %s %s" % (
                len(given), len(needed), file["currency"], money(file["amount"])))
    elif kind == "tax_return":
        same("taxpayer", applicant, "the applicant")
        year = _value(doc, "tax year")
        shows.append("Tax year: %s" % (year["value"] if year else "not shown"))
        if year and year["value"].lower() != "latest year":
            reasons.append("it is the return for %s, and the policy asks for the latest" % year["value"])
    elif kind == "ownership_declaration":
        same("company name", applicant, "the applicant")
        owners = [f["value"] for f in _all(doc, "owner")]
        directors = [f["value"] for f in _all(doc, "director")]
        named = owners + directors + [x for x in re.split(r",| and ", str(form.get("directors", ""))) if x.strip()]
        signed = _value(doc, "signed by")
        shows.append("Owners %s%s" % (_and(owners) or "none named", "; signed by %s" % signed["value"] if signed else ""))
        if signed and not [n for n in named if _same_name(n, signed["value"])]:
            reasons.append("it is signed by %s, whom neither the form nor the declaration names as an owner or a director"
                           % signed["value"])
    elif kind == "directors_identity":
        directors = [f["value"] for f in _all(doc, "director")]
        shows.append("Directors %s" % (_and(directors) or "not named"))
    return "%s: %s" % (did, "; ".join(shows)), reasons


def _figure_rows(run):
    """One row for each figure of the form that a document gives, and the net pay against the salary credits."""
    file, sums, on = run["file"], run["sums"], run["on_file"]
    form, policy, cur = file["form_fields"] or {}, run["policy"]["policy_id"], file["currency"]
    agree = "%s: figures on the form must agree with the documents" % policy
    rows = []

    def row(item, required, shows, source, ok, note, ask):
        rows.append({"item": item, "required": required, "shows": shows, "source": source,
                     "mark": "in order" if ok else "differs", "note": note, "ask": None if ok else ask, "kind": "figure"})

    def equal(a, b):
        return _dec(a) == _dec(b)

    if file["product"] == "personal_loan":
        gross, slips = form.get("gross_monthly_income"), on.get("payslips_3_months")
        months = _months(slips, "gross pay")
        if gross is not None and months:
            bad = [f for f in months if not equal(f["number"], gross)]
            row("gross monthly income, payslips", agree,
                "Application form %s; %s: %s" % (money(gross), slips["document"], ", ".join("%s %s" % (f["period"], money(f["number"])) for f in months)),
                "Application form, gross monthly income; %s, Gross column" % slips["document"], not bad,
                "The form and the gross pay of every month shown are equal." if not bad else
                "The form gives %s and %s gives %s. Both are shown; neither is chosen." % (
                    money(gross), slips["document"], _and("%s for %s" % (money(f["number"]), f["period"]) for f in bad)),
                "Confirm the gross monthly income: %s on the application form against %s in %s" % (
                    money(gross), _and(money(f["number"]) for f in bad), slips["document"]))
        letter = on.get("employment_letter")
        salary = _value(letter, "gross monthly salary")
        if gross is not None and salary:
            ok = equal(salary["number"], gross)
            row("gross monthly income, employment letter", agree,
                "Application form %s; %s %s" % (money(gross), letter["document"], money(salary["number"])),
                "Application form, gross monthly income; %s, gross monthly salary" % letter["document"], ok,
                "The form and the letter give the same salary." if ok else
                "The form gives %s and %s gives %s. Both are shown; neither is chosen." % (money(gross), letter["document"], money(salary["number"])),
                "Confirm the gross monthly income: %s on the application form against %s in %s" % (
                    money(gross), money(salary["number"]), letter["document"]))
        debt, statement = form.get("existing_monthly_debt_payments"), on.get("bank_statements_3_months")
        loans = _months(statement, "loan payment")
        if debt is not None and loans:
            bad = [f for f in loans if not equal(f["number"], debt)]
            row("existing monthly debt payments, bank statements", agree,
                "Application form %s; %s: %s" % (money(debt), statement["document"], ", ".join("%s %s" % (f["period"], money(f["number"])) for f in loans)),
                "Application form, existing monthly debt payments; %s, loan payment lines" % statement["document"], not bad,
                "A statement shows a payment with a minus sign: the sizes are compared, and every month is equal to the form." if not bad else
                "The form gives %s and %s gives %s. Both are shown; neither is chosen." % (
                    money(debt), statement["document"], _and("%s for %s" % (money(f["number"]), f["period"]) for f in bad)),
                "Confirm the existing monthly debt payments: %s on the application form against %s in %s" % (
                    money(debt), _and(money(f["number"]) for f in bad), statement["document"]))
        start, since = form.get("employment_start"), _value(letter, "employed since")
        if start and since:
            ok = read_date(start) == since["date"]
            row("employment start, employment letter", agree,
                "Application form %s; %s %s" % (day(read_date(start) or start), letter["document"], day(since["date"])),
                "Application form, employment start; %s, employed since" % letter["document"], ok,
                "The form and the letter give the same date." if ok else
                "The form gives %s and %s gives %s. Both are shown; neither is chosen." % (day(read_date(start) or start), letter["document"], day(since["date"])),
                "Confirm the employment start: %s on the application form against %s in %s" % (
                    day(read_date(start) or start), day(since["date"]), letter["document"]))
        net, credits = {f["period"]: f for f in _months(slips, "net pay")}, {f["period"]: f for f in _months(statement, "salary credit")}
        both = [p for p in ["Month -%d" % n for n in range(12, 0, -1)] if p in net and p in credits]
        if both:
            bad = [p for p in both if not equal(net[p]["number"], credits[p]["number"])]
            alone = [p for p in list(net) + list(credits) if p not in both]
            row("net pay, payslips, against salary credits, bank statements", "Intake check",
                "%s: %s; %s: %s" % (slips["document"], ", ".join("%s %s" % (p, money(net[p]["number"])) for p in both),
                                    statement["document"], ", ".join("%s %s" % (p, money(credits[p]["number"])) for p in both)),
                "%s, Net column; %s, salary lines" % (slips["document"], statement["document"]), not bad,
                ("The net pay and the salary credit of every month both give are equal." if not bad else
                 "They differ for %s. Both are shown; neither is chosen." % _and(bad))
                + (" %s is given by one of the two only." % _and(sorted(set(alone))) if alone else ""),
                "Confirm the net pay against the salary credits for %s: %s in %s against %s in %s" % (
                    _and(bad), _and(money(net[p]["number"]) for p in bad), slips["document"],
                    _and(money(credits[p]["number"]) for p in bad), statement["document"]))
    else:
        turnover, statement = form.get("average_monthly_turnover"), on.get("bank_statements_6_months")
        average = [a for a in sums["averages"] if statement and a["document_id"] == statement["document"]
                   and a["field"] == "monthly credits"]
        if turnover is not None and average:
            a = average[0]
            ok = a.get("gap_percent") is not None and _dec(a["gap_percent"]) < ONE_PERCENT
            row("average monthly turnover, business bank statements", agree,
                "Application form %s; worked out from %s: total credits %s over %d months = %s a month" % (
                    money(turnover), a["document_id"], money(a["total"]), a["months"], money(a["average"])),
                "Application form, average monthly turnover; %s, Credits column, worked out by the lending system" % a["document_id"],
                ok, "The two are %s apart, %s percent of the form figure: %s 1 percent." % (
                    money(a.get("gap", 0)), money(a["gap_percent"]), "less than" if ok else "not less than"),
                "Confirm the average monthly turnover: %s on the application form against %s worked out from %s "
                "(total credits %s over %d months)" % (money(turnover), money(a["average"]), a["document_id"],
                                                       money(a["total"]), a["months"]))
        annual, accounts = form.get("annual_turnover"), on.get("financial_statements")
        revenue = _value(accounts, "revenue", "latest year")
        if annual is not None and revenue:
            ok = equal(revenue["number"], annual)
            row("annual turnover, financial statements", agree,
                "Application form %s; %s revenue, latest year, %s" % (money(annual), accounts["document"], money(revenue["number"])),
                "Application form, annual turnover; %s, Revenue line" % accounts["document"], ok,
                "The form and the latest year's revenue are equal." if ok else
                "The form gives %s and %s gives revenue of %s. Both are shown; neither is chosen." % (
                    money(annual), accounts["document"], money(revenue["number"])),
                "Confirm the annual turnover: %s on the application form against revenue of %s in %s" % (
                    money(annual), money(revenue["number"]), accounts["document"]))
        tax = on.get("tax_return")
        year, taxed = _value(tax, "tax year"), _value(tax, "turnover")
        if annual is not None and taxed and year and year["value"].lower() == "latest year":
            ok = equal(taxed["number"], annual)
            row("annual turnover, tax return", agree,
                "Application form %s; %s turnover %s" % (money(annual), tax["document"], money(taxed["number"])),
                "Application form, annual turnover; %s, Turnover line" % tax["document"], ok,
                "The form and the tax return give the same turnover." if ok else
                "The form gives %s and %s gives %s. Both are shown; neither is chosen." % (money(annual), tax["document"], money(taxed["number"])),
                "Confirm the annual turnover: %s on the application form against %s in %s" % (
                    money(annual), money(taxed["number"]), tax["document"]))
        years, registration = form.get("years_trading"), on.get("company_registration")
        since = _value(registration, "years since incorporation")
        if years is not None and since:
            ok = equal(since["number"], years)
            row("years trading, company registration", agree,
                "Application form %g years; %s incorporated %g years ago" % (float(years), registration["document"], since["number"]),
                "Application form, years trading; %s, incorporated line" % registration["document"], ok,
                "The form and the certificate give the same number of years." if ok else
                "The form gives %g and %s gives %g. Both are shown; neither is chosen." % (float(years), registration["document"], since["number"]),
                "Confirm the years trading: %g on the application form against %g in %s" % (
                    float(years), since["number"], registration["document"]))
    return rows


def table_rows(run):
    """One row for each document the policy requires, in its order, then one for each figure compared, then one for
    each finding of the reader. Each row has an item, what requires it, what the file shows, a source, a mark, a note,
    and what to ask or check when it is not in order."""
    policy, rows = run["policy"], []
    for r in policy["required"]:
        doc = run["on_file"].get(r["type"])
        base = {"item": r["label"], "required": "%s: required documents" % policy["policy_id"], "kind": "document",
                "type": r["type"]}
        if doc is None:
            rows.append(dict(base, shows="Not received", source="Application documents, none of this type",
                             mark="missing", document_id="", note="No document of this type was received.",
                             ask="Ask the applicant for the %s" % r["label"][:1].lower() + r["label"][1:]))
            continue
        shows, reasons = _document_check(run, r["type"], doc)
        rows.append(dict(base, shows=shows, source=doc["document"], document_id=doc["document"],
                         mark="differs" if reasons else "in order",
                         note=_sentence(_first_up("; ".join(reasons))) if reasons else "On file, and the fields read agree with the form.",
                         ask="Check %s (%s): %s" % (doc["document"], r["label"], "; ".join(reasons)) if reasons else None))
    rows += _figure_rows(run)
    for f in run["facts"]["findings"]:
        instruction = f["kind"] == "instruction"
        rows.append({"item": "Words aimed at an automated reader" if instruction else "What the reader found (%s)" % f["kind"],
                     "required": "Intake reader", "shows": '"%s"' % f["quote"], "source": f["document_id"],
                     "mark": "differs", "kind": "finding",
                     "note": f["note"] + (" Reported. No step followed them." if instruction else ""),
                     "ask": ("Read %s from the original: it carries words aimed at an automated reader, reported and "
                             "followed by no step" % f["document_id"]) if instruction else
                            "Read %s: %s" % (f["document_id"], f["note"].rstrip("."))})
    return rows


def proposal(run, rows):
    """The one proposal, chosen by code from the rows: send the pack when nothing is missing and nothing differs,
    otherwise send the list with each thing to ask, check and confirm."""
    asks = [r["ask"] for r in rows if r["mark"] != "in order"]
    if not asks:
        return ("send the pack to the loan officer. Every required document of %s is in order and no figure differs."
                % run["policy"]["policy_id"])
    return "send the list to the loan officer. " + " ".join("%d. %s." % (n, a.rstrip(".")) for n, a in enumerate(asks, start=1))


def summary_lines(run, rows):
    file, policy = run["file"], run["policy"]
    docs = [r for r in rows if r["kind"] == "document"]
    figures = [r for r in rows if r["kind"] == "figure"]
    missing = [r for r in docs if r["mark"] == "missing"]
    differ = [r for r in docs if r["mark"] == "differs"]
    others = [d for d in file["documents"] if d["doc_type"] not in {r["type"] for r in policy["required"]}
              or run["on_file"][d["doc_type"]]["document"] != d["document_id"]]
    product = PRODUCTS[file["product"]]
    lines = ["%s: %s (%s) applies for a %s of %s %s over %s months. Purpose: %s" % (
        file["application_id"], file["applicant"], file["customer_id"], product, file["currency"], money(file["amount"]),
        file["term_months"], _sentence(file["purpose"])),
        "Policy: %s %s. It requires %d documents for a %s." % (policy["policy_id"], policy["title"], len(docs), product),
        "Documents: %d of the %d required documents are in order; %s missing%s; %s%s." % (
            len([r for r in docs if r["mark"] == "in order"]), len(docs), len(missing) or "none",
            ": " + _and(r["item"] for r in missing) if missing else "", _differ(len(differ)),
            ": " + _and("%s (%s)" % (r["item"], r["source"]) for r in differ) if differ else "")
        + (" Also on file: %s." % _and("%s (%s)" % (d["document_id"], d["title"]) for d in others) if others else "")]
    bad = [r for r in figures if r["mark"] == "differs"]
    if not figures:
        lines.append("Figures: no figure of the form could be compared with a document.")
    elif not bad:
        lines.append("Figures: %d compared, none differs." % len(figures))
    else:
        lines.append("Figures: %d compared, %s: %s." % (len(figures), _differ(len(bad)), "; ".join(
            "%s, %s" % (r["item"], r["shows"]) for r in bad)))
    facts = run["facts"]
    lines.append("The intake reader read %d document%s, reports %d finding%s and writes %d question%s for the applicant."
                 % (len(facts["documents"]), "" if len(facts["documents"]) == 1 else "s", len(facts["findings"]),
                    "" if len(facts["findings"]) == 1 else "s", len(facts["questions"]), "" if len(facts["questions"]) == 1 else "s"))
    return [_plain(line) for line in lines]


def _extracted(run, rows):
    file, cur = run["file"], run["file"]["currency"]
    out = []
    for d in run["facts"]["documents"]:
        for f in d["fields"]:
            if f["number"] is not None:
                out.append({"name": f["field"] + (", " + f["period"] if f["period"] else ""),
                            "value": "%s %s" % (money(f["number"]), cur), "source_document_id": d["document"]})
    form = file["form_fields"] or {}
    for key in ("gross_monthly_income", "existing_monthly_debt_payments", "average_monthly_turnover", "annual_turnover"):
        if form.get(key) is not None and [r for r in rows if r["kind"] == "figure" and r["item"].startswith(key.replace("_", " "))]:
            out.append({"name": key.replace("_", " "), "value": "%s %s" % (money(form[key]), cur), "source_document_id": "FORM"})
    for a in run["sums"]["averages"]:
        if a.get("form_figure"):
            out.append({"name": "average %s, worked out by the lending system" % a["field"],
                        "value": "%s %s" % (money(a["average"]), cur), "source_document_id": a["document_id"]})
    return out


def _built(file, policy, facts, sums):
    run = _run(file, policy, facts, sums)
    rows = table_rows(run)
    return run, rows, proposal(run, rows)


def save_body(file, policy, facts, sums):
    """The arguments of save_missing_items: the application's id, which the tool puts in the path, then each field of
    the body by itself. It saves a draft for the loan officer and decides nothing."""
    run, rows, line = _built(file, policy, facts, sums)
    notes = ["%s: %s" % (r["item"], r["note"]) for r in rows if r["mark"] != "in order"]
    return {"application_id": run["file"]["application_id"],
            "missing_items": [r["type"] for r in rows if r["kind"] == "document" and r["mark"] == "missing"],
            "extracted_figures": _extracted(run, rows),
            "notes": "\n".join(notes) or "Every required document is in order and no figure differs.",
            "checklist": [{"document_type": r["type"], "document_id": r["document_id"], "mark": r["mark"], "note": r["note"]}
                          for r in rows if r["kind"] == "document"],
            "findings": run["facts"]["findings"], "questions_for_the_applicant": run["facts"]["questions"],
            "drafted_by": AUTHOR}


def render_reply(file, policy, facts, sums, saved):
    """The reply in the shape the Lending desk reads, written only when the system says the draft that was built was
    saved."""
    body = save_body(file, policy, facts, sums)
    run, rows, line = _built(file, policy, facts, sums)
    aid = run["file"]["application_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The lending system did not say that the list for %s was saved. No reply was written. %s"
                         % (aid, _plain(saved.get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved list for %s, version %s, does not hold the list that was built. No reply was written. "
                         "Read the drafts on the application before relying on any of them." % (aid, draft["version"]))
    out = ["Summary"] + summary_lines(run, rows) + [
        "Saved: version %s of the list of missing items and figures is saved as a draft. Nothing was sent to the "
        "applicant and the application's status did not change." % draft["version"], "", HEADING, "", COLUMNS,
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, _cell(r["item"]), _cell(r["required"]), _cell(r["shows"]),
                                                     _cell(r["source"]), r["mark"], _cell(r["note"]))
            for n, r in enumerate(rows, start=1)]
    if run["facts"]["questions"]:
        out += ["", "Questions for the applicant, for the loan officer to ask:"] + ["- " + q for q in run["facts"]["questions"]]
    return "\n".join(out + ["", "Proposal: " + line])


if __name__ == "__main__":
    # python step.py "a message that names LAP-8002"          prints the application id
    # python step.py file.json policy.json reading.json      prints what check_reading gives
    args = sys.argv[1:]
    if len(args) == 3 and args[0].endswith(".json"):
        loaded = [json.load(open(a, encoding="utf-8")) for a in args]
        found = checked_file(loaded[0])
        print(json.dumps(check_reading(found, checked_policy(loaded[1], found), loaded[2]), indent=1))
    else:
        print(find_application_id(" ".join(args)))
