"""Loan Application Intake, the code steps of the workflow. Plain Python, standard library only.

The bank's lending system gives every fact this job rests on: one read of the application gives the applicant, the
product, the amount, the figures written on the application form and the checklist of the documents the product
requires, each marked received with its document id or missing; one read lists the documents received; one read gives
the lending policy with the required documents of each product in its order; and one read of each document gives its
text as the lending system holds it: labelled lines, text tables of months and figures, and short sentences in a fixed
form. Code reads each line it needs by its label, checks that each document shows what its type should show, compares
every figure on the form with each document that gives it, and writes every row. No person wrote free text here that
must be judged, and the workflow has no model step.

A Tool step cannot loop, so the workflow reads six documents, the most any product of the policy requires: the
documents on file in the checklist's order, and where fewer are on file, the first of them again in each slot left.

find_application_id(message)          the one application id in the message
checked_application(application, id)  holds the read to the application asked for, or stops
plan(application, listed)             the ids of the documents the next six steps read
save_body(application, listed, policy, documents)
                                      the body of save_missing_items, once every read is checked
render_reply(application, listed, policy, documents, saved)
                                      the reply, in the shape the agent's instructions set

application is what get_loan_application returns, listed what list_application_documents returns, policy what
get_credit_policy returns, documents the six reads of get_application_document in order, and saved what
save_missing_items returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after
it does not run.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

APPLICATION_ID = r"\bLAP-\d{4}\b"
AUTHOR = "Loan Application Intake (workflow form)"
NOTHING = "Nothing was saved."
HEADING = "Draft review. For the lending officer. Not issued."
COLUMNS = "| # | Item | Required by | What the file shows | Source | Mark | Note |"
TO_PACK = "send the pack to the loan officer"
TO_LIST = "send the list to the loan officer"
SLOTS = 6
PRODUCTS = {"personal_loan": "personal loan", "business_loan_small": "small business loan"}
READ_KEYS = ("application_id", "customer_id", "applicant", "product", "amount", "currency", "term_months", "purpose",
             "received", "form_fields", "document_checklist")
MONTHS = {"payslips_3_months": 3, "bank_statements_3_months": 3, "bank_statements_6_months": 6}
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 12: "twelve"}
CALENDAR = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
LINE = r"^(.*?\S)\s+(\d[\d,]*(?:\.\d+)?(?:\s+\d[\d,]*(?:\.\d+)?)*)\s*$"
NUMBER = r"\d[\d,]*(?:\.\d+)?"
ACCOUNT_LINE = r"^(Month\s+-?\d+)\s+(.*?\S)\s+([+-])\s*(\d[\d,]*(?:\.\d+)?)\s*$"
THREE_YEARS = r"three years for loans over ([A-Z]{3}) (\d[\d,]*)"
CENT = Decimal("0.01")
ONE_PERCENT = Decimal("0.01")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _and(items):
    """a, b and c."""
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _dec(value):
    return Decimal(str(value).replace(",", ""))


def money(value):
    """1250000 as 1,250,000.00: two decimals and a comma between thousands."""
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def _count(n):
    return NUMBER_WORDS.get(n, str(n))


def _same(a, b):
    """Two names compared without regard to case, spaces or a full stop at the end."""
    return " ".join(str(a or "").lower().rstrip(".").split()) == " ".join(str(b or "").lower().rstrip(".").split())


def _holds(text, name):
    return " ".join(str(name or "").lower().split()) in " ".join(str(text or "").lower().split())


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def find_application_id(message):
    """The one application id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one loan application by its id, for example LAP-8002. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_application(application, asked_for=""):
    """The read of the application, held to the application asked for and to the parts the review is written from."""
    application = _loaded(application)
    _stop(application, "application_id")
    if not isinstance(application, dict) or not application.get("application_id"):
        raise SystemExit("The read of the application did not come back as one application. %s" % NOTHING)
    if asked_for and application["application_id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s"
                         % (asked_for, application["application_id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in application]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s"
                         % (application["application_id"], ", ".join(missing), NOTHING))
    if application["product"] not in PRODUCTS:
        raise SystemExit("%s is a %s, a product this workflow does not check. A person reads it. %s"
                         % (application["application_id"], _plain(application["product"]).replace("_", " "), NOTHING))
    if not isinstance(application["document_checklist"], list) or not application["document_checklist"]:
        raise SystemExit("The read of %s gives no checklist of required documents. %s" % (application["application_id"], NOTHING))
    return application


def _received(application):
    """The checklist entries marked received, in the checklist's order."""
    return [c for c in application["document_checklist"] if c.get("received") and c.get("document_id")]


def _checked_list(listed, application):
    """The list of documents received, held to the application and to its checklist."""
    listed = _loaded(listed)
    _stop(listed, "items")
    aid = application["application_id"]
    if not isinstance(listed, dict) or listed.get("application_id") != aid or not isinstance(listed.get("items"), list):
        raise SystemExit("The list of documents read is not the list of %s. %s" % (aid, NOTHING))
    types = {x.get("document_id"): x.get("doc_type") for x in listed["items"]}
    for c in _received(application):
        if types.get(c["document_id"]) != c["type"]:
            raise SystemExit("The checklist of %s shows %s as %s received, and the list of its documents does not hold "
                             "it as that type. A person reads the application. %s"
                             % (aid, c["document_id"], c.get("label", c["type"]), NOTHING))
    return listed


def plan(application, listed):
    """The ids the six document reads use: the documents on file in the checklist's order, the first again in each
    slot left."""
    application = checked_application(application)
    _checked_list(listed, application)
    ids = [c["document_id"] for c in _received(application)]
    aid = application["application_id"]
    if not ids:
        raise SystemExit("The checklist of %s shows no document received, so there is no document to read: every required "
                         "document is missing. A person asks the applicant for the pack. %s" % (aid, NOTHING))
    if len(ids) > SLOTS:
        raise SystemExit("%s has %d documents on file and this workflow reads %d. A person reads the application. %s"
                         % (aid, len(ids), SLOTS, NOTHING))
    out = {"application_id": aid}
    for i in range(SLOTS):
        out["document_%d" % (i + 1)] = ids[i] if i < len(ids) else ids[0]
    return out


def _checked_policy(policy, application):
    """The policy's part for the product, held to the application's checklist."""
    policy = _loaded(policy)
    _stop(policy, "products")
    product = ((policy or {}).get("products") or {}).get(application["product"]) if isinstance(policy, dict) else None
    if not isinstance(product, dict) or not product.get("required_documents"):
        raise SystemExit("The lending policy read gives no required documents for the %s. %s"
                         % (PRODUCTS[application["product"]], NOTHING))
    if application.get("policy_id") and product.get("policy_id") != application["policy_id"]:
        raise SystemExit("The application names policy %s and the policy read for its product is %s. %s"
                         % (application["policy_id"], product.get("policy_id"), NOTHING))
    want = [r.get("type") for r in product["required_documents"]]
    have = [c.get("type") for c in application["document_checklist"]]
    if want != have:
        raise SystemExit("The checklist of %s is not the list of documents %s requires. A person reads the application. %s"
                         % (application["application_id"], product.get("policy_id"), NOTHING))
    return product


def _checked_documents(documents, application):
    """Each document on file, read once, by its id: held to the application and to the checklist's type."""
    documents = _loaded(documents)
    if not isinstance(documents, list):
        raise SystemExit("The document reads did not come back as a list. %s" % NOTHING)
    by_id = {}
    for d in documents:
        d = _loaded(d)
        _stop(d, "document_id")
        if isinstance(d, dict) and d.get("document_id"):
            by_id[d["document_id"]] = d
    out = {}
    for c in _received(application):
        d = by_id.get(c["document_id"])
        if not d or d.get("application_id") != application["application_id"] or not isinstance(d.get("text"), str):
            raise SystemExit("The documents read do not hold %s of %s, which its checklist shows as received. %s"
                             % (c["document_id"], application["application_id"], NOTHING))
        if d.get("doc_type") != c["type"]:
            raise SystemExit("%s is held as %s, and the checklist of %s has it as %s. A person reads the application. %s"
                             % (c["document_id"], _plain(d.get("doc_type")).replace("_", " "), application["application_id"],
                                c.get("label", c["type"]), NOTHING))
        out[c["type"]] = d
    return out


def table_lines(text):
    """Each line of a text table that ends in figures: its label in lower case, the label as written, and the figures."""
    out = []
    for line in (text or "").splitlines():
        found = re.match(LINE, line.strip())
        if found:
            label = found.group(1).strip()
            out.append((" ".join(label.lower().split()), label, [_dec(x) for x in re.findall(NUMBER, found.group(2))]))
    return out


def month_columns(text, column):
    """The month rows of a text table, read from the column with this heading: [(month, value of that column)]."""
    lines = (text or "").splitlines()
    header = [l.split() for l in lines if column in [w.lower() for w in l.split()] and not re.search(r"\d", l)]
    if not header:
        return []
    columns = [w.lower() for w in header[0][1:]]
    at = columns.index(column)
    return [(" ".join(label.split()), values[at]) for key, label, values in table_lines(text)
            if key.startswith("month") and len(values) == len(columns)]


def account_lines(text):
    """The dated lines of a personal account statement: [(month, description, signed amount)]."""
    out = []
    for line in (text or "").splitlines():
        found = re.match(ACCOUNT_LINE, line.strip())
        if found:
            amount = _dec(found.group(4))
            out.append((" ".join(found.group(1).split()), found.group(2), amount if found.group(3) == "+" else -amount))
    return out


def _months_of(rows):
    seen = []
    for row in rows:
        if row[0] not in seen:
            seen.append(row[0])
    return seen


def _labelled(text, label):
    """The value after "Label:" up to the end of its sentence or line."""
    found = re.search(r"\b%s:\s*([^\n]+?)(?:\.\s|\.$|\n|$)" % re.escape(label), text or "")
    return found.group(1).strip() if found else None


def _letter_date(text):
    """The date after "since" in a letter, as 2016-04-01."""
    found = re.search(r"\bsince\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})\b", text or "")
    if not found or found.group(2).lower() not in CALENDAR:
        return None, None
    month = CALENDAR.index(found.group(2).lower()) + 1
    return "%s-%02d-%02d" % (found.group(3), month, int(found.group(1))), "%s %s %s" % found.groups()


def _years_needed(application, requirement, policy_id):
    """Three years of financial statements where the policy's label asks for them for a loan over its amount."""
    found = re.search(THREE_YEARS, requirement.get("label", ""))
    if found and found.group(1) == application["currency"] and _dec(application["amount"]) > _dec(found.group(2)):
        return 3, "as %s asks for a loan over %s %s" % (policy_id, found.group(1), money(found.group(2)))
    return 1, ""


def _short(text, size=200):
    text = _plain(text)
    if len(text) <= size:
        return text
    return text[:size].rsplit(" ", 1)[0] + " (more in the document)"


def document_row(requirement, entry, document, application, policy_id):
    """The row of one required document: in order, missing, or differs, with what its text shows."""
    kind, label = requirement["type"], requirement.get("label") or requirement["type"].replace("_", " ")
    row = {"item": label, "required": "%s: required documents" % policy_id, "kind": "document", "type": kind}
    if not entry.get("received") or document is None:
        row.update(shows="Not received: the checklist marks it missing.", source="Application checklist", mark="missing",
                   note="Ask the applicant for it. Nothing is written about what it would show.")
        return row
    doc, text, form = document["document_id"], document["text"], application["form_fields"] or {}
    who = application["applicant"]
    faults, shows, source = [], "", doc
    if kind == "identity_document":
        name, until = _labelled(text, "Name"), re.search(r"Valid until:\s*(\d{4}-\d{2}-\d{2})", text)
        if name is None:
            faults.append("the text gives no name")
        elif not _same(name, who):
            faults.append("the name is %s and the applicant is %s" % (name, who))
        if not until:
            faults.append("the text does not say until when it is valid")
        elif until.group(1) < str(application["received"]):
            faults.append("it was valid until %s, before the application was received on %s" % (until.group(1), application["received"]))
        shows = "On file. Name %s. Valid until %s." % (name or "not given", until.group(1) if until else "not given")
        source = "%s, the lines Name and Valid until" % doc
    elif kind == "payslips_3_months":
        gross, net = month_columns(text, "gross"), month_columns(text, "net")
        employer, employee = _labelled(text, "Employer"), _labelled(text, "Employee")
        if not gross or not net:
            faults.append("the text has no table with a Gross and a Net column")
        elif len(gross) < MONTHS[kind]:
            faults.append("it shows %s months and the policy asks for %s" % (_count(len(gross)), _count(MONTHS[kind])))
        if employer and form.get("employer") and not _same(employer, form["employer"]):
            faults.append("the employer is %s and the form gives %s" % (employer, form["employer"]))
        if employee and not _same(employee, who):
            faults.append("the employee is %s and the applicant is %s" % (employee, who))
        shows = "On file: %s months (%s) with gross and net pay. Employer %s. Employee %s." % (
            _count(len(gross)), ", ".join(m for m, v in gross) or "none", employer or "not given", employee or "not given")
        source = "%s, the Employer and Employee line and the month rows" % doc
    elif kind == "bank_statements_3_months":
        rows = account_lines(text)
        months = _months_of(rows)
        if len(months) < MONTHS[kind]:
            faults.append("it shows %s months of account lines and the policy asks for %s" % (_count(len(months)), _count(MONTHS[kind])))
        credits = [r for r in rows if r[2] > 0 and "salary" in r[1].lower()]
        shows = "On file: %s months (%s) of account lines, %d of them salary credits." % (
            _count(len(months)), ", ".join(months) or "none", len(credits))
        source = "%s, the dated account lines" % doc
    elif kind == "employment_letter":
        salary = re.search(r"gross monthly salary of\s+(?:([A-Z]{3})\s+)?(%s)" % NUMBER, text, re.I)
        if not _holds(text, who):
            faults.append("the letter does not name the applicant, %s" % who)
        if form.get("employer") and not _holds(text, form["employer"]):
            faults.append("the letter does not name %s, the employer on the form" % form["employer"])
        if not salary:
            faults.append("the letter gives no gross monthly salary")
        shows = "On file. It names %s and %s and gives %s." % (
            who if _holds(text, who) else "another person", form.get("employer") if form.get("employer") and _holds(text, form["employer"]) else "no employer of the form",
            "a gross monthly salary of %s %s" % (salary.group(1) or application["currency"], money(salary.group(2))) if salary else "no gross monthly salary")
        source = "%s, the letter's sentence" % doc
    elif kind == "company_registration":
        number, status = re.search(r"Registration number\s+([A-Z0-9-]+)", text), _labelled(text, "Status")
        if not _holds(text, who):
            faults.append("the certificate does not name the applicant, %s" % who)
        if status is None:
            faults.append("the text gives no status")
        elif status.lower() != "active":
            faults.append("the status is %s" % status)
        shows = "On file. %s, registration number %s, status %s." % (
            who if _holds(text, who) else "Another company", number.group(1) if number else "not given", status or "not given")
        source = "%s, the certificate's lines" % doc
    elif kind == "financial_statements":
        revenue = [v for k, l, v in table_lines(text) if k == "revenue"]
        need, why = _years_needed(application, requirement, policy_id)
        years = len(revenue[0]) if revenue else 0
        if not _holds(text, who):
            faults.append("the statements do not name the applicant, %s" % who)
        if not revenue:
            faults.append("the text has no Revenue line")
        elif years < need:
            faults.append("they give %s year and %s years are needed, %s" % (_count(years), _count(need), why))
        shows = "On file: %s year%s (%s)%s, revenue of the latest year %s." % (
            _count(years), "" if years == 1 else "s",
            ", ".join(["Year -%d" % (years - 1 - i) for i in range(years - 1)] + ["latest year"]) if years else "none",
            ", " + why if years >= need > 1 else "", money(revenue[0][-1]) if revenue else "not given")
        source = "%s, the Revenue line" % doc
    elif kind == "bank_statements_6_months":
        credits = month_columns(text, "credits")
        if not credits:
            faults.append("the text has no table with a Credits column")
        elif len(credits) < MONTHS[kind]:
            faults.append("it shows %s months and the policy asks for %s" % (_count(len(credits)), _count(MONTHS[kind])))
        shows = "On file: %s months (%s) of monthly credits and debits." % (_count(len(credits)), ", ".join(m for m, v in credits) or "none")
        source = "%s, the month rows" % doc
    elif kind == "directors_identity":
        if "director" not in text.lower():
            faults.append("the text does not read as identity documents of the directors")
        shows = "On file: identity extracts of the directors%s." % (", which the text says are valid" if "valid" in text.lower() else "")
        source = "%s, the text" % doc
    else:
        word = {"tax_return": "tax", "ownership_declaration": "owner"}.get(kind, kind.split("_")[0])
        if word not in text.lower():
            faults.append("the text does not read as a %s" % label.lower())
        shows = "On file: %s" % _short(text)
        source = "%s, the text" % doc
    if faults:
        row.update(shows=shows, source=source, mark="differs",
                   note="%s. The loan officer reads %s." % (_plain("; ".join(faults))[:1].upper() + _plain("; ".join(faults))[1:], doc))
    else:
        note = "On file, and its text shows what this document should show."
        if kind == "identity_document":
            note += " The identity number and the date of birth are left out."
        row.update(shows=shows, source=source, mark="in order", note=note)
    return row


def _figure(name, value, source, unit):
    return {"name": name, "value": ("%s %s" % (money(value), unit)).strip() if unit is not None else str(value), "source_document_id": source}


def stated_row(item, policy_rule, form_name, form_value, doc, where, values, unit, extra=""):
    """A form figure set beside the figures one document states: in order when each is equal, differs when one is not.
    values is [(where in the document, value)]."""
    others = [(w, v) for w, v in values if v != form_value]
    shown = "Application form %s; %s %s" % (money(form_value), doc, "; ".join("%s %s" % (w, money(v)) for w, v in values))
    row = {"item": item, "required": policy_rule, "kind": "figure", "shows": shown,
           "source": "Application form, %s; %s, %s" % (form_name, doc, where),
           "saved": [_figure(form_name, form_value, "FORM", unit)] + [_figure("%s, %s" % (item, w), v, doc, unit) for w, v in values]}
    if others:
        row.update(mark="differs", form=money(form_value), other="%s in %s" % (_and(sorted({money(v) for w, v in others})), doc),
                   note=("The form gives %s and %s gives %s. Both are shown and neither is chosen: the loan officer confirms "
                         "the figure with the applicant.%s" % (money(form_value), doc, _and("%s %s" % (w, money(v)) for w, v in others), extra)))
    else:
        row.update(mark="in order", note="The form and %s give the same figure.%s" % (doc, extra))
    return row


def worked_row(item, policy_rule, form_name, form_value, doc, values, total_line, unit):
    """A form figure set beside an average worked out from a document's months: in order when less than 1 percent away."""
    months = len(values)
    total = sum((v for m, v in values), Decimal(0))
    average = total / months
    gap = abs(_dec(form_value) - average)
    working = "total credits %s over %s months = %s a month" % (money(total), _count(months), money(average))
    shown = "Application form %s; %s, worked out: %s" % (money(form_value), doc, working)
    row = {"item": item, "required": policy_rule, "kind": "figure", "shows": shown,
           "source": "Application form, %s; %s, Credits column of %s" % (form_name, doc, _and(m for m, v in values)),
           "saved": [_figure(form_name, form_value, "FORM", unit), _figure("total credits, %s months" % _count(months), total, doc, unit),
                     _figure("average monthly credits, worked out", average, doc, unit)]}
    share = gap / _dec(form_value) if _dec(form_value) else None
    percent = "" if share is None else " (%s percent of the form figure)" % format((share * 100).quantize(CENT, rounding=ROUND_HALF_UP), ".2f")
    total_note = ""
    if total_line is not None and total_line != total:
        total_note = " %s also gives a total of %s, which is not the sum of its months, %s." % (doc, money(total_line), money(total))
    if share is not None and share < ONE_PERCENT and not total_note:
        row.update(mark="in order", note="The gap is %s%s, less than 1 percent of the form figure, so the two agree. The form's "
                                         "value and the worked-out value are both shown." % (money(gap), percent))
    else:
        row.update(mark="differs", form=money(form_value), other="%s worked out from %s (%s)" % (money(average), doc, working),
                   note="The gap is %s%s, 1 percent or more. Both are shown and neither is chosen: the loan officer confirms "
                        "the turnover with the applicant.%s" % (money(gap), percent, total_note))
    return row


def figure_rows(application, policy_id, docs):
    """The rows of the figures compared: each form figure a document gives, then each figure two documents give."""
    form, cur = application["form_fields"] or {}, application["currency"]
    rule = "%s: figures on the form must agree with the documents" % policy_id
    rows = []
    if application["product"] == "personal_loan":
        pay, statements, letter = docs.get("payslips_3_months"), docs.get("bank_statements_3_months"), docs.get("employment_letter")
        gross = form.get("gross_monthly_income")
        if gross is not None and pay and month_columns(pay["text"], "gross"):
            values = month_columns(pay["text"], "gross")
            rows.append(stated_row("gross monthly income, payslips", rule, "gross monthly income", _dec(gross), pay["document_id"],
                                   "Gross column of each month", [("gross " + m, v) for m, v in values], cur))
        salary = re.search(r"gross monthly salary of\s+(?:([A-Z]{3})\s+)?(%s)" % NUMBER, letter["text"], re.I) if letter else None
        if gross is not None and salary:
            rows.append(stated_row("gross monthly income, employment letter", rule, "gross monthly income", _dec(gross),
                                   letter["document_id"], "gross monthly salary in the letter", [("gross monthly salary", _dec(salary.group(2)))], cur))
        debt = form.get("existing_monthly_debt_payments")
        lines = [r for r in account_lines(statements["text"]) if r[2] < 0 and re.search(r"loan|instal|repayment", r[1], re.I)] if statements else []
        if debt is not None and lines:
            by_month = {}
            for m, d, v in lines:
                by_month[m] = by_month.get(m, Decimal(0)) + abs(v)
            rows.append(stated_row("existing monthly debt payments", rule, "existing monthly debt payments", _dec(debt),
                                   statements["document_id"], "loan payment lines of each month",
                                   [("loan payments " + m, v) for m, v in by_month.items()], cur,
                                   " The statement writes a payment with a minus sign; its size is compared."))
        start = form.get("employment_start")
        since, written = _letter_date(letter["text"]) if letter else (None, None)
        if start and since:
            row = {"item": "employment start", "required": rule, "kind": "figure",
                   "shows": "Application form %s; %s since %s (%s)" % (start, letter["document_id"], written, since),
                   "source": "Application form, employment start; %s, the letter's sentence" % letter["document_id"],
                   "saved": [_figure("employment start", start, "FORM", None), _figure("employment start", since, letter["document_id"], None)]}
            if since == str(start):
                row.update(mark="in order", note="The form and %s give the same date." % letter["document_id"])
            else:
                row.update(mark="differs", form=str(start), other="%s in %s" % (since, letter["document_id"]),
                           note="The form gives %s and %s gives %s. Both are shown and neither is chosen: the loan officer "
                                "confirms the date with the applicant." % (start, letter["document_id"], since))
            rows.append(row)
        if pay and statements and month_columns(pay["text"], "net"):
            net = dict(month_columns(pay["text"], "net"))
            credits = {}
            for m, d, v in account_lines(statements["text"]):
                if v > 0 and "salary" in d.lower():
                    credits[m] = credits.get(m, Decimal(0)) + v
            if credits:
                months = [m for m in net if m in credits]
                apart = [m for m in net if m not in credits] + [m for m in credits if m not in net]
                unequal = [m for m in months if net[m] != credits[m]]
                p, s = pay["document_id"], statements["document_id"]
                row = {"item": "net pay against salary credits", "required": "Intake check", "kind": "figure",
                       "shows": "; ".join("%s net %s, salary credit %s" % (m, money(net[m]), money(credits[m])) for m in months) or "no month in both",
                       "source": "%s, Net column of each month; %s, salary credit lines" % (p, s),
                       "saved": [_figure("net pay, " + m, v, p, cur) for m, v in net.items()] +
                                [_figure("salary credit, " + m, v, s, cur) for m, v in credits.items()]}
                if unequal or apart or not months:
                    why = []
                    if unequal:
                        why.append("%s gives net pay and %s a salary credit that are not equal for %s" % (p, s, _and(unequal)))
                    if apart:
                        why.append("%s is in one document and not the other" % _and(apart))
                    row.update(mark="differs", form="net pay in %s" % p, other="salary credits in %s" % s,
                               note="%s. Both are shown and neither is chosen: the loan officer checks them." % "; ".join(why or ["no month is in both"]))
                else:
                    row.update(mark="in order", note="The net pay of each month in %s is the salary credit of that month in %s." % (p, s))
                rows.append(row)
        return rows
    statements, accounts, registration = docs.get("bank_statements_6_months"), docs.get("financial_statements"), docs.get("company_registration")
    monthly = form.get("average_monthly_turnover")
    credits = month_columns(statements["text"], "credits") if statements else []
    if monthly is not None and credits:
        total_line = [v[0] for k, l, v in table_lines(statements["text"]) if k == "total credits"]
        rows.append(worked_row("average monthly turnover", rule, "average monthly turnover", _dec(monthly), statements["document_id"],
                               credits, total_line[0] if total_line else None, cur))
    annual = form.get("annual_turnover")
    revenue = [v for k, l, v in table_lines(accounts["text"]) if k == "revenue"] if accounts else []
    if annual is not None and revenue:
        latest = revenue[0][-1]
        extra = " %s over twelve months is %s a month." % (money(latest), money(latest / 12))
        rows.append(stated_row("annual turnover", rule, "annual turnover", _dec(annual), accounts["document_id"],
                               "Revenue line, latest year", [("revenue, latest year", latest)], cur, extra))
    years = form.get("years_trading")
    found = re.search(r"Incorporated\s+(\d+)\s+years?\s+ago", registration["text"]) if registration else None
    if years is not None and found:
        doc = registration["document_id"]
        row = {"item": "years trading", "required": rule, "kind": "figure",
               "shows": "Application form %s years; %s incorporated %s years ago" % (years, doc, found.group(1)),
               "source": "Application form, years trading; %s, the line Incorporated" % doc,
               "saved": [_figure("years trading", "%s years" % years, "FORM", None), _figure("years since incorporation", "%s years" % found.group(1), doc, None)]}
        if int(found.group(1)) == int(years):
            row.update(mark="in order", note="The form and %s give the same number of years." % doc)
        else:
            row.update(mark="differs", form="%s years" % years, other="%s years in %s" % (found.group(1), doc),
                       note="The form gives %s years and %s gives %s. Both are shown and neither is chosen: the loan officer "
                            "confirms it with the applicant." % (years, doc, found.group(1)))
        rows.append(row)
    return rows


def review(application, listed, policy, documents):
    """Every row of the table, every line of the summary, the missing items and figures to save, and the proposal."""
    application = checked_application(application)
    _checked_list(listed, application)
    product = _checked_policy(policy, application)
    docs = _checked_documents(documents, application)
    policy_id, aid = product["policy_id"], application["application_id"]
    entries = {c["type"]: c for c in application["document_checklist"]}
    rows = [document_row(r, entries[r["type"]], docs.get(r["type"]), application, policy_id) for r in product["required_documents"]]
    rows += figure_rows(application, policy_id, docs)
    documents_rows = [r for r in rows if r["kind"] == "document"]
    figures = [r for r in rows if r["kind"] == "figure"]
    missing = [r for r in documents_rows if r["mark"] == "missing"]
    wrong = [r for r in documents_rows if r["mark"] == "differs"]
    differ = [r for r in figures if r["mark"] == "differs"]
    fine = len(documents_rows) - len(missing) - len(wrong)
    lines = ["%s: %s (%s) applies for a %s of %s %s over %s months. Purpose: %s." % (
        aid, application["applicant"], application["customer_id"], PRODUCTS[application["product"]], application["currency"],
        money(application["amount"]), application["term_months"], application["purpose"]),
        "Policy: %s, %s, requires %s documents for a %s." % (policy_id, product.get("title", ""), _count(len(documents_rows)),
                                                            PRODUCTS[application["product"]])]
    line = "Documents: %d of the %d required are in order, %d %s missing" % (fine, len(documents_rows), len(missing), "is" if len(missing) == 1 else "are")
    if missing:
        line += " (%s)" % _and(r["item"] for r in missing)
    line += " and %d %s" % (len(wrong), "differs" if len(wrong) == 1 else "differ")
    if wrong:
        line += " (%s)" % _and("%s, %s" % (r["item"], r["source"].split(",")[0]) for r in wrong)
    lines.append(line + ".")
    if not figures:
        lines.append("Figures: no figure on the form is given by a document on file, so none is compared.")
    elif not differ:
        lines.append("Figures: %d compared, and none differs." % len(figures))
    else:
        lines.append("Figures: %d compared, %d differ%s: %s." % (len(figures), len(differ), "s" if len(differ) == 1 else "",
                                                               "; ".join("%s, %s on the application form against %s" % (r["item"], r["form"], r["other"])
                                                                         if r["form"][:1].isdigit() else "%s, %s against %s" % (r["item"], r["form"], r["other"])
                                                                         for r in differ)))
    asks = ["Ask the applicant for the %s." % (r["item"][:1].lower() + r["item"][1:]) for r in missing]
    asks += ["Check %s, %s: %s" % (r["source"].split(",")[0], r["item"], r["note"]) for r in wrong]
    asks += ["Confirm %s: %s against %s." % (r["item"], r["form"], r["other"]) for r in differ]
    if asks:
        proposal = "%s. %s" % (TO_LIST, " ".join("%d. %s" % (n, a) for n, a in enumerate(asks, start=1)))
    else:
        proposal = "%s. Every required document of %s is in order and no figure differs." % (TO_PACK, policy_id)
    saved, seen = [], set()
    for r in figures:
        for f in r["saved"]:
            key = (f["name"], f["value"], f["source_document_id"])
            if key not in seen:
                seen.add(key)
                saved.append(f)
    notes = " ".join([_plain("%s, %s: %s" % (r["item"], r["source"].split(",")[0], r["note"])) for r in wrong] +
                     [_plain("%s: %s on the application form against %s. %s" % (r["item"], r["form"], r["other"], r["note"])) for r in differ])
    clean = [{k: (_plain(v) if isinstance(v, str) else v) for k, v in r.items() if k != "saved"} for r in rows]
    return {"rows": clean, "lines": [_plain(l) for l in lines], "missing_items": [r["type"] for r in missing],
            "figures": saved, "notes": notes, "proposal": _plain(proposal)}


def save_body(application, listed, policy, documents):
    """The fields of save_missing_items, each given to the Tool step as its own argument."""
    application = _loaded(application)
    found = review(application, listed, policy, documents)
    return {"application_id": application["application_id"], "missing_items": found["missing_items"],
            "extracted_figures": found["figures"], "notes": found["notes"], "drafted_by": AUTHOR}


def render_reply(application, listed, policy, documents, saved):
    """The reply in the shape the instructions set, written only when the system says the list that was built was saved."""
    application, saved = _loaded(application), _loaded(saved)
    body = save_body(application, listed, policy, documents)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict) or not draft.get("version"):
        raise SystemExit("The lending system did not say that the list of missing items for %s was saved. No reply was "
                         "written. %s" % (application["application_id"], _plain((saved or {}).get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()):
        raise SystemExit("The saved list of missing items for %s, version %s, does not hold the list that was built. No reply "
                         "was written. Read the missing items drafts on the application before relying on any of them."
                         % (application["application_id"], draft["version"]))
    found = review(application, listed, policy, documents)
    out = ["Summary"] + found["lines"] + [
        "Saved: version %s of the list of missing items and figures is saved as a draft. Nothing was sent to the applicant "
        "and the application's status did not change." % draft["version"], "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["item"], r["required"], r["shows"], r["source"], r["mark"], r["note"])
            for n, r in enumerate(found["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + found["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names LAP-8002"   prints the application id
    print(find_application_id(" ".join(sys.argv[1:])))
