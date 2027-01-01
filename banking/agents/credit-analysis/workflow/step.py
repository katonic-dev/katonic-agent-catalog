"""Credit Analysis, the code steps of the workflow. Plain Python, standard library only.

Two model agents do the reading and the analysis. The document reader reads every document of the loan application and
gives the figures of each document for each year, each with the line it was read from, every note that bears on
repayment and anything that does not fit, each with the words of the document. The credit analyst is handed those
checked facts and the lending system's sums, chooses its own look-ups and writes the points of the credit memo, each
with its sources. Code holds both answers to what was read, and the lending system works out every ratio and sum.

find_application_id(message)                          the one application id in the message
checked_file(file, asked_for)                         holds the read of the application to the one asked for, or stops
parse_answer(answer, what)                            a model agent's answer as a dict
facts_faults(file, answer)                            the reader's facts held to the documents' words, and the faults
check_facts(file, answer)                             holds the reader's facts to the words, strictly
first_facts_check(file, answer)                       the first check of the reader's answer, and the message of its
                                                      second reading
final_facts(file, first, second)                      the checked facts of the first answer where it passed, else the
                                                      second's
analyst_message(checked, sums)                        the message the credit analyst is handed
finding_faults(file, checked, answer, sums, exposure, contacts)
                                                      the analyst's points held to the records and the sums, and the faults
first_finding_check(...)                              the first check of the analyst's answer, and the message of its
                                                      second reading
final_finding(...)                                    the analyst's answer: the first where it passed, else the second
save_body(file, checked, answer, sums, exposure, contacts)
                                                      the arguments of save_credit_memo
render_reply(file, checked, answer, sums, exposure, contacts, saved)
                                                      the reply, in the shape the Lending desk reads

file is what get_credit_application_file returns with the words of every document, checked what check_facts gives, sums
what work_out_credit_ratios returns, exposure what get_customer_exposure returns, contacts what list_customer_contacts
returns and saved what save_credit_memo returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: each model agent's answer has a first check that stops nothing on a fault of that answer. It names the
faults, and the graph hands them back to the agent that made them once, with its first answer. The same check then
decides on the answer it gives. A first answer that passed is always the one used.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

APPLICATION_ID = r"\bLAP-\d{4}\b"
RECORD_ID = re.compile(r"^(?:LAP-\d{4}|DOC-\d{4,6}|CUS-\d{4}|MTB-POL-\d{3}|LN-\d{4}|CNT-\d{4})$")
ID_LIKE = r"\b[A-Z][A-Z0-9]{0,3}-[0-9A-Z][0-9A-Z-]*\b"
LABELS_OF_YEARS = r"\b(?:Year|Month|year|month|[Nn]ote) -?\d+\b"
AUTHOR = "Credit Analysis (model-led)"
NOTHING = "Nothing was saved."
HEADING = "Draft review. For the lending officer. Not issued."
COLUMNS = "| # | Item | Required by | What the file shows | Source | Mark | Note |"
REFER = "refer to the credit officer"
DIFFER = "The reading and the sum differ."
PRODUCTS = {"personal_loan": "personal loan", "business_loan_small": "small business loan"}
YEARS = ("Year -2", "Year -1", "latest year")
STATEMENT_LABELS = {"revenue": "Revenue", "other income": "Other income", "ebitda": "EBITDA",
                    "interest expense": "Interest expense", "profit before tax": "Profit before tax",
                    "total current assets": "Total current assets", "total current liabilities": "Total current liabilities",
                    "long-term debt": "Long-term debt", "current portion of long-term debt": "Current portion of long-term debt",
                    "total equity": "Total equity"}
NOTE_LINES = ("one-off items", "due on demand in long-term debt")
LINES = {"financial_statements": tuple(STATEMENT_LABELS) + NOTE_LINES,
         "tax_return": ("turnover", "taxable profit", "tax due"), "payslips_3_months": ("gross pay",)}
RATIO_LINES = ("total current assets", "total current liabilities", "long-term debt", "current portion of long-term debt",
               "total equity", "ebitda", "interest expense")
TOPICS = ("purpose", "trend", "ratio", "difference", "note", "exposure", "contact", "instruction", "pack")
RATIO_MARKS = ("inside the limit", "outside the limit", "not worked out", "sources differ")
DECIDES = ("recommend approv", "recommend declin", "should be approved", "should be declined", "i approve", "i decline",
           "is approved", "is declined", "be approved", "be declined", "recommend that the loan", "recommend the loan")
EXTRAS = (("with_the_new_loan", "debt service cover with the new loan"),
          ("without_one_off_items", "debt service cover without the one-off items"),
          ("without_one_off_items_with_the_new_loan", "debt service cover without the one-off items, with the new loan"),
          ("due_on_demand_as_current", "current ratio with the debt due on demand as current"))
COUNTS = 12  # a whole number up to this is a count (two loans, three years), not a figure to hold to a record
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
END_MARKS = " .,;:!?\"'“”‘’"
CENT = Decimal("0.01")
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the documents or the records "
          "again with your tools and copy the words exactly as they stand. Give the object and nothing else.")
FILE_KEYS = ("application_id", "customer_id", "applicant", "product", "amount", "currency", "term_months",
             "indicative_apr_pct", "indicative_monthly_installment", "purpose", "received", "form_fields", "policy_id",
             "documents")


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
    """1250000 as 1,250,000.00: two decimals and a comma between thousands."""
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def _number(value):
    try:
        return float(str(value).replace(",", ""))
    except ValueError:
        return None


def read_date(text):
    """12 November 2026, 12 Nov 2026 or 2026-11-12 as 2026-11-12; None when it is not a date."""
    text = _plain(text)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    found = re.fullmatch(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", text)
    word = found.group(2).lower() if found else ""
    for month, name in enumerate(FULL_MONTHS, start=1):
        if word in (name, name[:3]) and 1 <= int(found.group(1)) <= 31:
            return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1)))
    return None


def _written(iso):
    year, month, day = iso.split("-")
    return "%d %s %s" % (int(day), SHORT_MONTHS[int(month) - 1], year)


def numbers_in(text):
    """The figures a text holds, in order. Ids, the names of years and months (Year -1) and notes (note 3) are not
    figures."""
    text = re.sub(LABELS_OF_YEARS, " ", re.sub(ID_LIKE, " ", str(text)))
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


def find_application_id(message):
    """The one application id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the desk's message or the published form as JSON. No id, or two different ids,
    stops the run."""
    found = sorted({x.upper() for x in re.findall(APPLICATION_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one loan application by its id, for example LAP-8003. It names %s. %s"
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
        raise SystemExit("The read of %s lacks %s, which the memo is written from. %s"
                         % (file["application_id"], ", ".join(missing), NOTHING))
    if file["product"] not in PRODUCTS:
        raise SystemExit("%s is a %s, a product this workflow does not analyse. A person reads it. %s"
                         % (file["application_id"], _plain(file["product"]).replace("_", " "), NOTHING))
    if not file["documents"] or any(not d.get("text") for d in file["documents"]):
        raise SystemExit("The read of %s does not give the words of every document: read it with the words. %s"
                         % (file["application_id"], NOTHING))
    return file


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


def _form(file):
    """The application as the credit analyst is given it: plain keys, no field name with an underscore."""
    form = {k.replace("_", " "): v for k, v in (file["form_fields"] or {}).items()}
    return {"id": file["application_id"], "applicant": "%s %s" % (file["customer_id"], file["applicant"]),
            "product": PRODUCTS[file["product"]], "policy": file["policy_id"], "amount": file["amount"],
            "currency": file["currency"], "term in months": file["term_months"],
            "indicative rate in percent": file["indicative_apr_pct"],
            "indicative monthly instalment": file["indicative_monthly_installment"], "purpose": file["purpose"],
            "received": file["received"], "form": form}


def doc_years(text):
    """The year columns of a document's tables, the latest last; one column, the latest year, where no table names its
    years."""
    header = [line for line in str(text).splitlines() if "Latest year" in line]
    if not header:
        return ["latest year"]
    return ["latest year" if y == "Latest year" else y for y in re.findall(r"Year -\d|Latest year", header[0])]


def _year(text):
    text = _plain(text)
    for y in YEARS:
        if text.lower() == y.lower():
            return y
    found = re.fullmatch(r"[Mm]onth -(\d)", text)
    return "Month -%s" % found.group(1) if found else text


def _column(doc, quote, year):
    """Where a figure of this year stands among the figures of a table row, or None when the row is not a table row."""
    numbers = numbers_in(quote)
    if len(numbers) < 2:
        return None
    if doc["doc_type"] == "payslips_3_months":
        header = [l.split() for l in doc["text"].splitlines() if "Gross" in l.split() and not re.search(r"\d", l)]
        return header[0][1:].index("Gross") if header else None
    years = doc_years(doc["text"])
    return years.index(year) if len(numbers) == len(years) and year in years else None


def _required(doc):
    """The (line, year) pairs a reader must give for a document: every year of each statement line the ratios, the
    trend and the margin use, every month of the payslips, and the taxable profit of a tax return."""
    text, kind = doc["text"], doc["doc_type"]
    if kind == "financial_statements":
        years = doc_years(text)
        return [(line, y) for line, label in STATEMENT_LABELS.items()
                if re.search(r"^%s\s+\d" % re.escape(label), text, re.M) for y in years]
    if kind == "payslips_3_months":
        return [("gross pay", "Month -%s" % n) for n in re.findall(r"^Month -(\d)\s+\d", text, re.M)]
    if kind == "tax_return" and "Taxable profit" in text:
        return [("taxable profit", "latest year")]
    return []


def _passages(item, held, aid, what):
    """The notes or the things that do not fit, each held to its document's words."""
    out, faults = [], []
    for note in item if isinstance(item, list) else []:
        note = note if isinstance(note, dict) else {}
        did = _bare(note.get("document")).upper()
        if did not in held:
            faults.append("a %s names %s, which is not a document of %s" % (what, did or "no document", aid))
        elif not _in(note.get("quote"), held[did]["text"]):
            faults.append("the quote of a %s on %s is not in the document" % (what, did))
        elif not _plain(note.get("note")):
            faults.append("a %s on %s says nothing" % (what, did))
        else:
            out.append({"document": did, "quote": _bare(note["quote"]), "note": _sentence(note["note"])})
    return out, faults


def facts_faults(file, answer):
    """The reader's answer held to the documents' words: the application is the one read; every document is answered
    once; every figure is a line of its document's kind and a year the document gives; every quote is in its document;
    every value is the figure its quoted line gives for that year; every line and year a document holds that the
    ratios, the trend or the margin use is given; every note and every thing that does not fit quotes its document.
    Gives the checked facts, with the figures for the lending system's sums, or None, and the list of faults, each a
    short sentence. It stops nothing: the caller decides."""
    file = _loaded(file)
    try:
        answer = parse_answer(answer, "The reading of the documents")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid = file["application_id"]
    held = {d["document_id"]: d for d in file["documents"]}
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
        kind, text = doc["doc_type"], doc["text"]
        years = doc_years(text) if kind != "payslips_3_months" else None
        figures, named = [], set()
        for fig in item.get("figures") if isinstance(item.get("figures"), list) else []:
            fig = fig if isinstance(fig, dict) else {}
            line, year, quote = _bare(fig.get("line")).lower(), _year(fig.get("year")), fig.get("quote") or ""
            value = _number(fig.get("value")) if fig.get("value") is not None else None
            if line not in LINES.get(kind, ()):
                faults.append("%s is not a line of a %s (%s)" % (line or "a figure with no line", kind.replace("_", " "), did))
                continue
            if (line, year) in named:
                faults.append("%s gives %s for %s twice" % (did, line, year))
                continue
            named.add((line, year))
            if years is not None and year not in years:
                faults.append("%s gives %s for %s, a year it does not hold" % (did, line, fig.get("year") or "no year"))
                continue
            if years is None and not (year.startswith("Month -") and _plain(quote).startswith(year)):
                faults.append("%s gives gross pay for %s, which is not the month of its quoted row" % (did, fig.get("year") or "no month"))
                continue
            if not _in(quote, text):
                faults.append("the quote given for %s, %s, of %s is not in the document" % (line, year, did))
                continue
            numbers = numbers_in(quote)
            at = _column(doc, quote, year)
            if value is None or value not in numbers or (at is not None and at < len(numbers) and numbers[at] != value):
                faults.append("the %s given for %s of %s is not the figure its quoted line gives" % (line, year, did))
                continue
            figures.append({"line": line, "year": year, "value": value, "quote": _bare(quote)})
        lacking = ["%s, %s" % (line, y) for line, y in _required(doc) if (line, y) not in named]
        if lacking:
            faults.append("%s gives no %s" % (did, "; ".join(lacking)))
        docs.append({"document": did, "kind": kind.replace("_", " "), "title": doc.get("title", ""), "figures": figures})
    faults += ["%s is not answered" % did for did in held if did not in seen]
    notes, more = _passages(answer.get("notes"), held, aid, "note")
    misfits, other = _passages(answer.get("misfits"), held, aid, "thing that does not fit")
    faults += more + other
    if faults:
        return None, list(dict.fromkeys(faults))
    order = {d["document_id"]: n for n, d in enumerate(file["documents"])}
    docs.sort(key=lambda d: order[d["document"]])
    ask = [{"document_id": d["document"], "line": f["line"], "year": f["year"], "value": f["value"]}
           for d in docs for f in d["figures"]]
    return {"application_id": aid, "customer_id": file["customer_id"], "documents": docs, "notes": notes,
            "misfits": misfits, "ask_figures": ask}, []


def check_facts(file, answer, again=False):
    """The reader's answer held to the documents' words, strictly. Any fault stops the run before anything is saved,
    with one sentence that names each fault. again says that the answer is the one of the second reading."""
    file = _loaded(file)
    checked, faults = facts_faults(file, answer)
    if faults:
        raise SystemExit("The reading of the documents of %s was refused%s, so nothing was saved: %s."
                         % (file["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    return checked


def _checked_sums(sums, file):
    sums = _loaded(sums)
    _stop(sums, "ratios")
    if not isinstance(sums, dict) or sums.get("application_id") != file["application_id"] or not isinstance(sums.get("ratios"), list):
        raise SystemExit("The lending system's sums are not for %s. %s" % (file["application_id"], NOTHING))
    return sums


def analyst_message(checked, sums):
    """The message the credit analyst is handed: the application as received, the facts that were held and the lending
    system's sums."""
    checked, sums = _loaded(checked), _loaded(sums)
    if not isinstance(checked, dict) or not checked.get("application_id") or not isinstance(sums, dict):
        raise SystemExit("The facts of the documents were not handed on. %s" % NOTHING)
    given = {"application": checked["form"], "documents": checked["documents"], "notes": checked["notes"],
             "misfits": checked["misfits"], "sums": sums}
    return ("Analyse loan application %s for the credit memo. The application as received, the figures and passages the "
            "document reader took off its documents (each held to the document's words) and the lending system's sums "
            "are in this JSON object:\n%s" % (checked["application_id"], json.dumps(given, ensure_ascii=False)))


def final_facts(file, first, second):
    """The checked facts the rest of the graph uses: those of the first answer where it has no fault, and the second
    reply is then ignored; otherwise those of the second, held to the same check. A fault of the second stops the run.
    The application form is added for the credit analyst's message."""
    file = _loaded(file)
    checked, faults = facts_faults(file, first)
    if faults:
        checked = check_facts(file, second, again=True)
    checked["form"] = _form(file)
    return checked


def _checked_exposure(exposure, file):
    exposure = _loaded(exposure)
    _stop(exposure, "customer_id")
    if not isinstance(exposure, dict) or exposure.get("customer_id") != file["customer_id"] \
            or not all(isinstance(exposure.get(k), list) for k in ("loans", "limits", "collateral")):
        raise SystemExit("The exposure read is not that of %s, the customer of %s. %s"
                         % (file["customer_id"], file["application_id"], NOTHING))
    return exposure


def _checked_contacts(contacts, file):
    contacts = _loaded(contacts)
    _stop(contacts, "items")
    if not isinstance(contacts, dict) or contacts.get("customer_id") != file["customer_id"] \
            or not isinstance(contacts.get("items"), list):
        raise SystemExit("The contacts read are not those of %s, the customer of %s. %s"
                         % (file["customer_id"], file["application_id"], NOTHING))
    return contacts


def _records(file, checked, sums, exposure, contacts):
    """The text of each record a point may name, by id, so that a figure in a point can be held to it."""
    out = {}

    def add(ident, value):
        out.setdefault(ident, []).append(json.dumps(value, ensure_ascii=False))

    add(file["application_id"], {k: v for k, v in file.items() if k != "documents"})
    add(file["customer_id"], exposure)
    add(file["policy_id"], [r for r in sums["ratios"]])
    for d in checked["documents"]:
        add(d["document"], d["figures"])
    for n in checked["notes"] + checked["misfits"]:
        add(n["document"], n["quote"])
    for loan in exposure["loans"]:
        add(loan.get("loan_id"), loan)
    for c in contacts["items"]:
        add(c.get("contact_id"), c)
    return out


def system_marks(sums):
    """What the lending system's sums say of each ratio the policy names, as one of the analyst's marks, with the
    system's sentence."""
    out = {}
    for r in sums["ratios"]:
        if r.get("differs"):
            mark = "sources differ"
        elif r.get("value") is None:
            mark = "not worked out"
        else:
            mark = "inside the limit" if r.get("inside_the_limit") else "outside the limit"
        out[r["ratio"]] = (mark, r.get("sentence", ""))
    return out


def _decides(text):
    low = _plain(text).lower()
    return any(x in low for x in DECIDES)


def finding_faults(file, checked, answer, sums, exposure, contacts):
    """The analyst's answer held to the records: the application is the one read; every point has a topic of the
    list, words, at least one source and only well formed ids the system returned in this run; every quote is in its
    document; every figure and date in a point stands in its quotes, in a record it names or in the lending system's
    sums; each ratio the policy names has one point with one of the four marks; there is a point on the purpose and on
    the exposure, and on the trend for a business loan; no point or question approves, declines or recommends either.
    A ratio point whose mark the sums contradict is not a fault: it is kept and shown as the reading and the sum
    differ, for the credit officer. Gives the points and the questions, or None, and the list of faults, each a short
    sentence. It stops nothing on a fault of the answer: the caller decides. Sums or records of another application or
    customer stop the run: a second reading cannot mend them."""
    file, checked = _loaded(file), _loaded(checked)
    sums = _checked_sums(sums, file)
    exposure, contacts = _checked_exposure(exposure, file), _checked_contacts(contacts, file)
    try:
        answer = parse_answer(answer, "The analysis")
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    aid = file["application_id"]
    texts = {d["document_id"]: d["text"] for d in file["documents"]}
    records = _records(file, checked, sums, exposure, contacts)
    held = {x for x in records if x}
    marks, every = system_marks(sums), json.dumps(sums)
    faults, points, ratio_points = [], [], {}
    if _bare(answer.get("application")).upper() != aid:
        faults.append("the analysis is for %s, not %s" % (_plain(answer.get("application")) or "no application", aid))
    given = answer.get("points")
    if not isinstance(given, list) or not given:
        faults.append("the analysis must give its points as a list")
        given = []
    for n, item in enumerate(given, start=1):
        item = item if isinstance(item, dict) else {}
        topic = _bare(item.get("topic")).lower()
        point = _plain(item.get("point"))
        name = "point %d" % n
        here = []
        if topic not in TOPICS:
            here.append("the topic of %s is %s, which is not one of the list" % (name, _plain(item.get("topic")) or "empty"))
        if not point:
            here.append("%s says nothing" % name)
        elif _decides(point):
            here.append("%s approves, declines or recommends either, which the analysis never does" % name)
        sources = [_bare(s).upper() for s in item.get("sources") or [] if _bare(s)] if isinstance(item.get("sources"), list) else []
        if not sources:
            here.append("%s names no source" % name)
        for s in sources:
            if not RECORD_ID.match(s):
                here.append("%s names %s, which is not a well formed id" % (name, s))
            elif s not in held:
                here.append("%s names %s, which the system does not hold for this application" % (name, s))
        quotes = []
        for q in item.get("quotes") if isinstance(item.get("quotes"), list) else []:
            q = q if isinstance(q, dict) else {}
            did = _bare(q.get("document")).upper()
            if did not in texts:
                here.append("%s quotes %s, which is not a document of %s" % (name, did or "no document", aid))
            elif not _in(q.get("words"), texts[did]):
                here.append("a quote of %s is not in %s" % (name, did))
            else:
                quotes.append({"document_id": did, "words": _bare(q["words"])})
        ratio, mark = _bare(item.get("ratio")).lower(), _bare(item.get("mark")).lower()
        if topic == "ratio":
            if ratio not in marks:
                here.append("%s is on %s, which is not a ratio the policy names" % (name, ratio or "no ratio"))
            elif ratio in ratio_points:
                here.append("the %s has two points" % ratio)
            if mark not in RATIO_MARKS:
                here.append("the mark of %s is %s, which is not one of the four" % (name, _plain(item.get("mark")) or "empty"))
        if not here:
            known = [q["words"] for q in quotes] + [every]
            for s in sources:
                known += records.get(s, [])
            dates, numbers = figures_in(" ".join(known))
            said_dates, said_numbers = figures_in(point)
            said_numbers = {x for x in said_numbers if not (x == int(x) and 0 <= x <= COUNTS)}
            stray = sorted(_written(x) for x in said_dates - dates) + sorted("%g" % x for x in said_numbers - numbers)
            if stray:
                here.append("%s gives %s, found in no quote, record or sum it names" % (name, ", ".join(stray)))
        if here:
            faults += here
            continue
        row = {"topic": topic, "point": _sentence(point), "sources": sources, "quotes": quotes}
        if topic == "ratio":
            row.update(ratio=ratio, mark=mark)
            if marks[ratio][0] != mark:
                row["point"] = "%s The reading marks the %s %s: %s The system's sums give %s: %s" % (
                    DIFFER, ratio, mark, _sentence(point), marks[ratio][0], _sentence(marks[ratio][1]))
                row["differs"] = True
            ratio_points[ratio] = row
        points.append(row)
    faults += ["the %s has no point" % r for r in marks if r not in ratio_points]
    topics = {p["topic"] for p in points}
    wanted = ["purpose", "exposure"] + (["trend"] if file["product"] == "business_loan_small" else [])
    faults += ["the analysis has no point on the %s" % t for t in wanted if t not in topics and given]
    questions = []
    if isinstance(answer.get("questions"), list):
        everything = figures_in(" ".join(sum(records.values(), [])) + every + " ".join(texts.values()))
        for q in answer["questions"]:
            q = _plain(q)
            if not q:
                continue
            d, n = figures_in(q)
            if d - everything[0] or n - everything[1]:
                faults.append("a question for the applicant gives a figure found in no record of the run")
            if _decides(q):
                faults.append("a question for the applicant approves, declines or recommends either")
            questions.append(_sentence(q))
    if faults:
        return None, list(dict.fromkeys(faults))
    return {"points": points, "questions": questions}, []


def check_finding(file, checked, answer, sums, exposure, contacts, again=False):
    """The analyst's answer held to the records, the quotes and the sums, strictly. Any fault stops the run before
    anything is saved, with one sentence that names each fault. again says that the answer is the one of the second
    reading."""
    file = _loaded(file)
    found, faults = finding_faults(file, checked, answer, sums, exposure, contacts)
    if faults:
        raise SystemExit("The analysis of %s was refused%s, so nothing was saved: %s."
                         % (file["application_id"], " after a second reading" if again else "", "; ".join(faults)))
    return found


# ---------------------------------------------------------------- the second reading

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
    """The message the document reader was handed, word for word, as its agent step gives it."""
    return "Read the documents of loan application %s." % _loaded(file)["application_id"]


def first_facts_check(file, answer):
    """The first check of the document reader's answer: the whole check of the facts. A fault does not stop the run: it
    is named and handed back to the document reader for a second reading. Gives whether it passed, the faults and that
    message."""
    _, faults = facts_faults(file, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(reader_task(file), answer, faults)}


def first_finding_check(file, checked, answer, sums, exposure, contacts):
    """The first check of the credit analyst's answer: the whole check of the points. A fault does not stop the run: it
    is named and handed back to the analyst for a second reading, with the message it was first handed."""
    _, faults = finding_faults(file, checked, answer, sums, exposure, contacts)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(analyst_message(checked, sums), answer, faults)}


def final_finding(file, checked, first, second, sums, exposure, contacts):
    """The analyst's answer the rest of the graph uses: the first where it has no fault, and the second reply is then
    ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = finding_faults(file, checked, first, sums, exposure, contacts)
    if not faults:
        return parse_answer(first, "The analysis")
    check_finding(file, checked, second, sums, exposure, contacts, again=True)
    return parse_answer(second, "The analysis")


# ---------------------------------------------------------------- the memo

def _source_of(fig):
    where = {"FORM": "Application form", "RECORD": "Application record"}.get(fig["document_id"])
    if where:
        return "%s, %s" % (where, fig["line"])
    return "%s, %s, %s" % (fig["document_id"], fig["line"], fig["year"])


def _ratio_mark(r):
    if r.get("differs"):
        return "differs"
    if r.get("value") is None:
        return "missing"
    return "in order" if r.get("inside_the_limit") else "outside policy"


def table_rows(sums, found):
    """One row for each ratio the policy names, from the lending system's sums, with the analyst's point beside it, then
    one row for each sum beside a ratio that is not a policy test."""
    policy = sums["policy_id"]
    points = {p["ratio"]: p for p in found["points"] if p["topic"] == "ratio"}
    rows = []
    for r in sums["ratios"]:
        if r.get("differs"):
            shows = "; ".join("%s by %s" % (x["working"], x["by"]) for x in r["differs"])
        elif r.get("value") is None:
            shows = "Cannot be worked out: %s" % r.get("sentence", "")
        else:
            shows = r["working"]
        sources = "; ".join(_source_of(f) for f in r.get("figures") or [] if f.get("value") is not None)
        note = points[r["ratio"]]["point"] + " The policy's definition: %s." % r.get("definition", "")
        rows.append({"item": r["ratio"], "required": "%s: %s" % (policy, r["limit"]), "shows": shows,
                     "source": sources or "-", "mark": _ratio_mark(r), "note": note, "key": r["name"]})
    for key, item in EXTRAS:
        x = sums.get(key)
        if not x:
            continue
        rows.append({"item": item, "required": "Not a policy test: the lending system's own sum, set beside %s: %s"
                                               % (policy, x["limit"]),
                     "shows": x["working"], "source": "The lending system's sums of the figures read",
                     "mark": "in order" if x["inside_the_limit"] else "outside policy", "note": x["sentence"], "key": key})
    tax = sums.get("tax_return_compared")
    if tax:
        rows.append({"item": "taxable profit and profit before tax",
                     "required": "%s: figures must agree with the documents; both are recorded" % policy,
                     "shows": "Taxable profit %s; profit before tax %s" % (money(tax["taxable_profit"]), money(tax["profit_before_tax"])),
                     "source": "The tax return and the financial statements, latest year",
                     "mark": "in order" if tax["agree"] else "differs", "note": tax["sentence"], "key": "tax"})
    return rows


def summary_lines(file, checked, sums, exposure, found):
    """At most nine lines; the Saved line is written after them once the system has said the draft was saved."""
    business = file["product"] == "business_loan_small"
    names = _and(r["ratio"] for r in sums["ratios"])
    lines = ["%s: %s (%s) asks for a %s of %s %s over %s months at an indicative %s percent. Purpose on the form: %s." % (
        file["application_id"], file["applicant"], file["customer_id"], PRODUCTS[file["product"]], file["currency"],
        money(file["amount"]), file["term_months"], file["indicative_apr_pct"], _sentence(file["purpose"]).rstrip(".")),
        "Policy: %s. It names %s. The document reader read %s." % (
            file["policy_id"], names, _and("%s (%s)" % (d["document"], d["kind"]) for d in checked["documents"]))]
    figures = [(d["document"], f) for d in checked["documents"] for f in d["figures"]]
    if business:
        latest = [(doc, f) for doc, f in figures if f["year"] == "latest year" and f["line"] in RATIO_LINES]
        doc = latest[0][0] if latest else "the statements"
        lines.append("Latest year in %s: %s." % (doc, ", ".join("%s %s" % (f["line"], money(f["value"])) for _, f in latest))
                     if latest else "The figures read give none of the lines the ratios use for the latest year.")
        if sums.get("revenue"):
            lines.append("Revenue: %s. %s" % (", ".join("%s %s" % (r["year"], money(r["value"])) for r in sums["revenue"]),
                                              " ".join(g["sentence"] for g in sums["growth"]) or
                                              "There is no earlier year to compare with, so no growth is given."))
        if sums.get("margin"):
            lines.append(sums["margin"]["sentence"])
        years = sums.get("years_of_statements") or {}
        if years and years.get("count_given", 0) < years.get("count_required", 0):
            lines.append(years["sentence"])
    else:
        r = sums["ratios"][0]
        lines.append("Figures: %s." % "; ".join("%s %s" % (_source_of(f), money(f["value"])) for f in r["figures"]
                                                if f.get("value") is not None)
                     + "".join(" %s gives gross pay of %s in %s." % (doc, money(f["value"]), f["year"]) for doc, f in figures
                               if f["line"] == "gross pay"))
    loans = ["%s (%s, %s), outstanding %s, monthly instalment %s" % (
        l.get("loan_id"), l.get("product"), l.get("status"), money(l.get("outstanding", 0)), money(l.get("monthly_instalment", 0)))
        for l in exposure["loans"]]
    limits = ["%s limit %s, drawn %s" % (l.get("type"), money(l.get("limit", 0)), money(l.get("drawn", 0))) for l in exposure["limits"]]
    lines.append("Existing exposure in the bank's records for %s (%s): loans: %s; limits: %s. It is not part of any ratio." % (
        exposure["customer_id"], exposure.get("currency", ""), "; ".join(loans) or "none", "; ".join(limits) or "none"))
    passages = len(checked["notes"]) + len(checked["misfits"])
    lines.append("The document reader noted %d passage%s of the documents; the credit analyst gives %d point%s, each "
                 "with its sources, below and beside the ratios." % (passages, "" if passages == 1 else "s",
                                                                     len(found["points"]), "" if len(found["points"]) == 1 else "s"))
    differ = [p["ratio"] for p in found["points"] if p.get("differs")]
    if differ:
        lines.append("The reading and the sum differ on the %s: the credit officer sees both." % _and(differ))
    return [_plain(line) for line in lines]


def proposal(sums, found, rows):
    """The one proposal: always refer to the credit officer, with the reason chosen by code from the sums."""
    policy = sums["policy_id"]
    ratio_rows = [r for r in rows if r["key"] in {x["name"] for x in sums["ratios"]}]
    reasons = []
    outside = [r for r in ratio_rows if r["mark"] == "outside policy"]
    missing = [r for r in ratio_rows if r["mark"] == "missing"]
    differs = [r for r in ratio_rows if r["mark"] == "differs"]
    if outside:
        reasons.append("Outside policy: %s." % _and("%s %s (%s)" % (r["item"], r["shows"].split(" = ")[0], r["required"].split(": ", 1)[1])
                                                    for r in outside))
    if missing:
        reasons.append("Not worked out: %s." % _and(r["item"] for r in missing))
    if differs:
        reasons.append("The sources differ for %s." % _and(r["item"] for r in differs))
    if not reasons:
        reasons.append("Every ratio %s names is in order: %s." % (policy, _and("%s %s" % (r["item"], r["shows"].split(" = ")[0])
                                                                               for r in ratio_rows)))
    beside = [r for r in rows if r["key"] not in {x["name"] for x in sums["ratios"]} and r["mark"] in ("outside policy", "differs")]
    if beside:
        reasons.append("Beside the policy: %s." % _and(
            "%s %s" % (r["item"], r["shows"].split(" = ")[0]) if r["mark"] == "outside policy" else "%s differ" % r["item"]
            for r in beside))
    years = sums.get("years_of_statements") or {}
    if years and years.get("count_given", 0) < years.get("count_required", 0):
        reasons.append("The statements give %d year%s where the policy asks for %d." % (
            years["count_given"], "" if years["count_given"] == 1 else "s", years["count_required"]))
    differ = [p["ratio"] for p in found["points"] if p.get("differs")]
    if differ:
        reasons.append("The reading and the sum differ on the %s." % _and(differ))
    others = [p for p in found["points"] if p["topic"] not in ("ratio",)]
    reasons.append("The analysis gives %d point%s beside the ratios." % (len(others), "" if len(others) == 1 else "s"))
    return _plain("%s. %s The credit officer decides." % (REFER, " ".join(reasons)))


def _figure_sources(file, checked, sums):
    currency = file["currency"]
    out = [{"figure": "%s, %s" % (f["line"], f["year"]), "value": "%s %s" % (money(f["value"]), currency),
            "source_document_id": d["document"]} for d in checked["documents"] for f in d["figures"]]
    if file["product"] == "personal_loan":
        out += [{"figure": f["line"], "value": "%s %s" % (money(f["value"]), currency), "source_document_id": f["document_id"]}
                for f in sums["ratios"][0].get("figures") or [] if f.get("value") is not None]
    elif sums.get("with_the_new_loan") and file["indicative_monthly_installment"] is not None:
        out.append({"figure": "indicative monthly instalment", "value": "%s %s" % (money(file["indicative_monthly_installment"]), currency),
                    "source_document_id": "RECORD"})
    return out


def _built(file, checked, answer, sums, exposure, contacts):
    file, checked = _loaded(file), _loaded(checked)
    sums = _checked_sums(sums, file)
    found = check_finding(file, checked, answer, sums, exposure, contacts)
    rows = table_rows(sums, found)
    lines = summary_lines(file, checked, sums, _checked_exposure(exposure, file), found)
    return file, checked, sums, found, rows, lines


def save_body(file, checked, answer, sums, exposure, contacts):
    """The arguments of save_credit_memo: the application's id, which the tool puts in the path, then each field of the
    body by itself. The recommendation is always refer: no step can save another."""
    file, checked, sums, found, rows, lines = _built(file, checked, answer, sums, exposure, contacts)
    ratios = [{"name": r["name"], "value": r["value"], "threshold": r["limit"], "calculation": r["working"]}
              for r in sums["ratios"] if r.get("value") is not None and not r.get("differs")]
    sources = _figure_sources(file, checked, sums)
    if not sources:
        raise SystemExit("No figure could be read for %s, so there is no memo to save. A person reads the application. %s"
                         % (file["application_id"], NOTHING))
    points = [{"topic": p["topic"] + (", " + p["ratio"] if p["topic"] == "ratio" else ""), "point": p["point"],
               "sources": p["sources"], "quotes": p["quotes"]} for p in found["points"]]
    return {"application_id": file["application_id"], "memo_text": "\n".join(lines), "ratios": ratios,
            "figure_sources": sources, "points": points, "questions_for_the_applicant": found["questions"],
            "recommendation": "refer", "drafted_by": AUTHOR}


def render_reply(file, checked, answer, sums, exposure, contacts, saved):
    """The reply in the shape the Lending desk reads, written only when the system says the memo that was built was
    saved."""
    body = save_body(file, checked, answer, sums, exposure, contacts)
    file, checked, sums, found, rows, lines = _built(file, checked, answer, sums, exposure, contacts)
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The lending system did not say that the credit memo for %s was saved. No reply was written. %s"
                         % (file["application_id"], _plain(saved.get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k, [] if k in ("points", "questions_for_the_applicant") else None) != v for k, v in kept.items()) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved credit memo for %s, version %s, does not hold the memo that was built. No reply was "
                         "written. Read the credit memo drafts on the application before relying on any of them."
                         % (file["application_id"], draft["version"]))
    out = ["Summary"] + lines + [
        "Saved: version %s of the credit memo is saved as a draft, with the points of the analysis and the recommendation "
        "%s. It does not decide the application." % (draft["version"], REFER), "", HEADING, "", COLUMNS,
        "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, _cell(r["item"]), _cell(r["required"]), _cell(r["shows"]),
                                                     _cell(r["source"]), r["mark"], _cell(r["note"]))
            for n, r in enumerate(rows, start=1)]
    others = [p for p in found["points"] if p["topic"] != "ratio"]
    if others:
        out += ["", "Analysis for the credit officer:"]
        for p in others:
            quoted = "".join(' Quoted from %s: "%s".' % (q["document_id"], _plain(q["words"])) for q in p["quotes"])
            out.append("- %s: %s Sources: %s.%s" % (p["topic"].capitalize(), p["point"], ", ".join(p["sources"]), quoted))
    if found["questions"]:
        out += ["", "Questions for the applicant:"] + ["- " + q for q in found["questions"]]
    return "\n".join(out + ["", "Proposal: " + proposal(sums, found, rows)])


if __name__ == "__main__":
    # python step.py "a message that names LAP-8003"          prints the application id
    # python step.py file.json reading.json                  prints what check_facts gives
    args = sys.argv[1:]
    if len(args) == 2 and args[0].endswith(".json"):
        print(json.dumps(check_facts(checked_file(json.load(open(args[0], encoding="utf-8"))),
                                     json.load(open(args[1], encoding="utf-8"))), indent=1))
    else:
        print(find_application_id(" ".join(args)))
