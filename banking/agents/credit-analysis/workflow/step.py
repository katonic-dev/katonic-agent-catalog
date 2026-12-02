"""Credit Analysis, the code steps of the workflow. Plain Python, standard library only.

The bank's lending system gives every fact this job rests on: one read of the application gives the applicant, the
product, the amount, the term, the indicative rate and monthly instalment, the figures written on the application form
and the checklist of documents with each document's id; one read gives the lending policy with the ratios it names for
each product, each with its definition, its limit and the direction of the limit; one read gives the text of the
document the ratios are read from (the financial statements of a business loan, the payslips of a personal loan),
which the system holds as a text table of labelled lines; and one read of the customer records gives the customer's
existing exposure. Every figure a ratio needs is a labelled line of that table or a field of the application, so code
reads it, works the ratio out and compares it with the limit. No person wrote free text here that must be judged, and
the workflow has no model step.

find_application_id(message)          the one application id in the message
checked_application(application, id)  holds the read to the application asked for, or stops
plan(application)                     the customer and the document the next steps read
save_body(application, policy, document, exposure)
                                      the body of save_credit_memo, once every read is checked
render_reply(application, policy, document, exposure, saved)
                                      the reply, in the shape the agent's instructions set

application is what get_loan_application returns, policy what get_credit_policy returns, document what
get_application_document returns, exposure what get_customer_exposure returns, and saved what save_credit_memo
returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

APPLICATION_ID = r"\bLAP-\d{4}\b"
AUTHOR = "Credit Analysis (workflow form)"
NOTHING = "Nothing was saved."
HEADING = "Draft review. For the lending officer. Not issued."
COLUMNS = "| # | Item | Required by | What the file shows | Source | Mark | Note |"
REFER = "refer to the credit officer"
FORM = "FORM"
RECORD = "RECORD"
PRODUCTS = {"personal_loan": "personal loan", "business_loan_small": "small business loan"}
DOCUMENT_READ = {"personal_loan": "payslips_3_months", "business_loan_small": "financial_statements"}
READ_KEYS = ("application_id", "customer_id", "applicant", "product", "amount", "currency", "term_months", "purpose",
             "form_fields", "document_checklist")
DEFINITIONS = {"debt_to_income": "(existing monthly debt payments + new monthly instalment) divided by gross monthly income", "current_ratio": "current assets divided by current liabilities, latest year", "debt_to_equity": "interest-bearing debt (long-term debt plus current portion) divided by total equity, latest year", "debt_service_cover": "EBITDA divided by (interest expense + scheduled principal repayments due in the next year), latest year"}
RATIO_NAMES = {"debt_to_income": "debt to income", "current_ratio": "current ratio", "debt_to_equity": "debt to equity", "debt_service_cover": "debt service cover"}
PLACES = {"debt_to_income": 3, "current_ratio": 2, "debt_to_equity": 2, "debt_service_cover": 2}
STATEMENT_LINES = (("total current assets", "total current assets"), ("total current liabilities", "total current liabilities"),
                   ("long-term debt", "long-term debt"), ("current portion of long-term debt", "current portion of long-term debt"),
                   ("total equity", "total equity"), ("ebitda", "EBITDA"), ("interest expense", "interest expense"),
                   ("revenue", "revenue"))
TERMS = {"current_ratio": (("total current assets",), ("total current liabilities",)), "debt_to_equity": (("long-term debt", "current portion of long-term debt"), ("total equity",)), "debt_service_cover": (("ebitda",), ("interest expense", "current portion of long-term debt")), "debt_to_income": (("existing monthly debt payments", "indicative monthly instalment"), ("gross monthly income",))}
LINE = r"^(.*?\S)\s+(\d[\d,]*(?:\.\d+)?(?:\s+\d[\d,]*(?:\.\d+)?)*)\s*$"
NUMBER = r"\d[\d,]*(?:\.\d+)?"
CENT = Decimal("0.01")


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


def _or(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " or " + items[-1]


def _dec(value):
    return Decimal(str(value).replace(",", ""))


def money(value):
    """1250000 as 1,250,000.00: two decimals and a comma between thousands."""
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def rounded(value, places):
    """Rounded half up to the places given: 1.2349 to 1.23, 0.6786 to 0.679."""
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _stop(read, what):
    """A read that is the system's refusal ends the run with the system's own words."""
    if isinstance(read, dict) and read.get("detail") and not read.get(what):
        raise SystemExit("%s %s" % (_plain(read["detail"]), NOTHING))


def find_application_id(message):
    """The one application id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(APPLICATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one loan application by its id, for example LAP-8003. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_application(application, asked_for=""):
    """The read of the application, held to the application asked for and to the parts the memo is written from."""
    application = _loaded(application)
    _stop(application, "application_id")
    if not isinstance(application, dict) or not application.get("application_id"):
        raise SystemExit("The read of the application did not come back as one application. %s" % NOTHING)
    if asked_for and application["application_id"] != asked_for:
        raise SystemExit("The message names %s and the application that was read is %s. %s"
                         % (asked_for, application["application_id"], NOTHING))
    missing = [k for k in READ_KEYS if k not in application]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the memo is written from. %s"
                         % (application["application_id"], ", ".join(missing), NOTHING))
    if application["product"] not in DOCUMENT_READ:
        raise SystemExit("%s is a %s, a product this workflow does not analyse. A person reads it. %s"
                         % (application["application_id"], _plain(application["product"]).replace("_", " "), NOTHING))
    return application


def _document_entry(application):
    want = DOCUMENT_READ[application["product"]]
    found = [c for c in application["document_checklist"] if c.get("type") == want]
    if not found or not found[0].get("received") or not found[0].get("document_id"):
        label = found[0].get("label", want) if found else want.replace("_", " ")
        raise SystemExit("The checklist of %s does not show %s as received, and the ratios are read from it. A person "
                         "reads the application. %s" % (application["application_id"], label, NOTHING))
    return found[0]


def plan(application):
    """The ids the next Tool steps read with: the document the ratios are read from, and the customer."""
    application = _loaded(application)
    return {"application_id": application["application_id"], "customer_id": application["customer_id"],
            "document_id": _document_entry(application)["document_id"]}


def _checked_policy(policy, application):
    """The policy's part for the product, held to the definitions this workflow applies."""
    policy = _loaded(policy)
    _stop(policy, "products")
    product = ((policy or {}).get("products") or {}).get(application["product"]) if isinstance(policy, dict) else None
    if not isinstance(product, dict) or not product.get("ratios"):
        raise SystemExit("The lending policy read gives no ratios for the %s. %s" % (PRODUCTS[application["product"]], NOTHING))
    if application.get("policy_id") and product.get("policy_id") != application["policy_id"]:
        raise SystemExit("The application names policy %s and the policy read for its product is %s. %s"
                         % (application["policy_id"], product.get("policy_id"), NOTHING))
    for r in product["ratios"]:
        name = r.get("name")
        if name not in DEFINITIONS or (name == "debt_to_income") != (application["product"] == "personal_loan"):
            raise SystemExit("%s names the ratio %s, which this workflow does not work out. A person works it out. %s"
                             % (product.get("policy_id"), _plain(name).replace("_", " "), NOTHING))
        if r.get("definition") != DEFINITIONS[name]:
            raise SystemExit("%s now defines %s as \"%s\", which is not the definition this workflow applies. A person "
                             "works it out. %s" % (product.get("policy_id"), RATIO_NAMES[name], _plain(r.get("definition")), NOTHING))
        if r.get("direction") not in ("min", "max") or r.get("limit") is None or not r.get("threshold"):
            raise SystemExit("%s gives no limit and direction for %s. %s" % (product.get("policy_id"), RATIO_NAMES[name], NOTHING))
    return product


def _checked_document(document, application):
    document = _loaded(document)
    _stop(document, "document_id")
    entry = _document_entry(application)
    if not isinstance(document, dict) or document.get("document_id") != entry["document_id"] \
            or document.get("application_id") != application["application_id"] or not isinstance(document.get("text"), str):
        raise SystemExit("The document read is not %s of %s, the document the ratios are read from. %s"
                         % (entry["document_id"], application["application_id"], NOTHING))
    return document


def _checked_exposure(exposure, application):
    exposure = _loaded(exposure)
    _stop(exposure, "customer_id")
    if not isinstance(exposure, dict) or exposure.get("customer_id") != application["customer_id"] \
            or not all(isinstance(exposure.get(k), list) for k in ("loans", "limits", "collateral")):
        raise SystemExit("The exposure read is not that of %s, the customer of %s. %s"
                         % (application["customer_id"], application["application_id"], NOTHING))
    return exposure


def table_lines(text):
    """Each line of a text table that ends in figures: its label in lower case, the label as written, and the figures."""
    out = []
    for line in (text or "").splitlines():
        found = re.match(LINE, line.strip())
        if found:
            label = found.group(1).strip()
            out.append((" ".join(label.lower().split()), label, [_dec(x) for x in re.findall(NUMBER, found.group(2))]))
    return out


def year_names(count):
    """The columns of a statement, the latest last: Year -2, Year -1, latest year."""
    return ["Year -%d" % (count - 1 - i) for i in range(count - 1)] + ["latest year"]


def statement_figures(document):
    """The lines of the financial statements the ratios and the summary use, by label: the figures of each year."""
    found = {}
    for key, label, values in table_lines(document["text"]):
        if key in dict(STATEMENT_LINES):
            if key in found and found[key] != values:
                raise SystemExit("%s gives two different lines for %s. A person reads the statements. %s"
                                 % (document["document_id"], dict(STATEMENT_LINES)[key], NOTHING))
            found[key] = values
    return found


def payslip_gross(document):
    """The gross pay of each month of the payslips, read from the column headed Gross: [(month, amount)]."""
    lines = (document.get("text") or "").splitlines()
    header = [l.split() for l in lines if "gross" in l.lower().split() and not re.search(r"\d", l)]
    if not header:
        return []
    columns = [w.lower() for w in header[0][1:]]
    at = columns.index("gross")
    return [(label, values[at]) for key, label, values in table_lines(document["text"])
            if key.startswith("month") and len(values) == len(columns)]


def _terms_business(application, document):
    """Each figure the ratios of a business loan use: its name, its value of the latest year, and where it is read."""
    figures, doc = statement_figures(document), document["document_id"]
    out = {}
    for key, name in STATEMENT_LINES:
        values = figures.get(key)
        out[key] = {"name": name, "where": doc, "values": [] if not values else [
            {"value": values[-1], "source": "%s, %s, latest year" % (doc, name), "code": doc, "saved": name + ", latest year"}]}
    return out, figures


def _terms_personal(application, document):
    """Each figure debt to income uses: the form's, the record's, and the payslips' gross pay where it is read."""
    form, doc = application["form_fields"] or {}, document["document_id"]

    def from_form(field, name):
        value = form.get(field)
        return {"name": name, "where": "the application form", "values": [] if value is None else [
            {"value": _dec(value), "source": "Application form, " + name, "code": FORM, "saved": name}]}

    out = {"existing monthly debt payments": from_form("existing_monthly_debt_payments", "existing monthly debt payments"),
           "gross monthly income": from_form("gross_monthly_income", "gross monthly income")}
    value = application.get("indicative_monthly_installment")
    out["indicative monthly instalment"] = {"name": "indicative monthly instalment", "where": "the application record", "values": [] if value is None else [
        {"value": _dec(value), "source": "Application record, indicative monthly instalment", "code": RECORD,
         "saved": "indicative monthly instalment"}]}
    pay = payslip_gross(document)
    gross = out["gross monthly income"]
    if pay and gross["values"]:
        form_value = gross["values"][0]["value"]
        others = {}
        for month, amount in pay:
            if amount != form_value:
                others.setdefault(amount, []).append(month)
        if not others:
            gross["values"][0]["source"] += "; %s, gross pay of each of its %d months" % (doc, len(pay))
        for amount, months in sorted(others.items()):
            gross["values"].append({"value": amount, "source": "%s, gross pay, %s" % (doc, _and(months)), "code": doc,
                                    "saved": "gross pay, " + _and(months)})
    return out, pay


def _side(values):
    """One side of a division: the figures, in brackets where there are several, and their sum."""
    if len(values) == 1:
        return money(values[0]), money(values[0])
    return "(" + " + ".join(money(v) for v in values) + ")", money(sum(values))


def working(result, places, numerator, denominator):
    """1.43 = 505,000.00 / 352,000.00, or 0.26 = (120,000.00 + 60,000.00) / 697,500.00 = 180,000.00 / 697,500.00."""
    n_full, n_sum = _side(numerator)
    d_full, d_sum = _side(denominator)
    first, second = "%s / %s" % (n_full, d_full), "%s / %s" % (n_sum, d_sum)
    return "%s = %s" % (format(result, "." + str(places) + "f"), first) + ("" if first == second else " = " + second)


def _meets(value, rule):
    limit = _dec(rule["limit"])
    return value >= limit if rule["direction"] == "min" else value <= limit


def _divide(numerator, denominator, places):
    total = sum(denominator)
    if total == 0:
        return None
    return rounded(sum(numerator) / total, places)


def ratio_row(rule, policy_id, terms):
    """The row of one ratio the policy names: worked out and compared with the limit, or missing, or differs."""
    name = rule["name"]
    places, label = PLACES[name], RATIO_NAMES[name]
    top, bottom = TERMS[name]
    required = "%s: %s" % (policy_id, rule["threshold"])
    used = [terms[k] for k in top + bottom]
    source = "; ".join(v["source"] for t in used for v in t["values"][:1]) or "; ".join(sorted({t["where"] for t in used}))
    defined = "The policy's definition: %s." % rule["definition"]
    absent = [t for t in used if not t["values"]]
    row = {"key": name, "item": label, "required": required, "source": source, "saved": None}
    if absent:
        by_place = {}
        for t in absent:
            by_place.setdefault(t["where"], []).append(t["name"])
        gaps = ["%s has no line for %s" % (where, _or(names)) for where, names in by_place.items()]
        present = [t for t in used if t["values"]]
        given = " It gives %s." % _and("%s %s" % (t["name"], money(t["values"][0]["value"])) for t in present) if present else ""
        row.update(shows="Cannot be worked out: %s.%s" % ("; ".join(gaps), given), mark="missing",
                   note="The ratio needs %s, which the file does not give. No value is given, and no figure is taken from "
                        "another line. %s" % (_and(t["name"] for t in absent), defined))
        return row
    alternatives = [t for t in used if len(t["values"]) > 1]
    first = {t["name"]: t["values"][0]["value"] for t in used}
    if alternatives:
        shown = []
        for t in alternatives:
            for v in t["values"]:
                pick = dict(first, **{t["name"]: v["value"]})
                numerator, denominator = [pick[terms[k]["name"]] for k in top], [pick[terms[k]["name"]] for k in bottom]
                result = _divide(numerator, denominator, places)
                if result is not None:
                    shown.append("%s with %s" % (working(result, places, numerator, denominator), v["source"]))
        row.update(source="; ".join(v["source"] for t in used for v in t["values"]), shows="; ".join(shown), mark="differs",
                   note="The sources give different values for %s: %s. Both are shown and neither is chosen; the credit "
                        "officer checks which is right. %s" % (
                            _and(t["name"] for t in alternatives),
                            "; ".join("%s %s" % (v["source"], money(v["value"])) for t in alternatives for v in t["values"]),
                            defined))
        return row
    numerator, denominator = [first[terms[k]["name"]] for k in top], [first[terms[k]["name"]] for k in bottom]
    result = _divide(numerator, denominator, places)
    if result is None:
        row.update(shows="Cannot be worked out: the divisor, %s, is 0.00." % _and(terms[k]["name"] for k in bottom),
                   mark="missing", note="A ratio cannot be divided by 0.00. No value is given. %s" % defined)
        return row
    text = working(result, places, numerator, denominator)
    shown = format(result, "." + str(places) + "f")
    if _meets(result, rule):
        mark, note = "in order", "%s meets the limit, %s. %s" % (shown, rule["threshold"], defined)
    else:
        mark, note = "outside policy", "%s does not meet the limit, %s: the credit officer weighs it. %s" % (shown, rule["threshold"], defined)
    if name == "debt_service_cover":
        note += " The current portion of long-term debt in the latest balance sheet is the principal due in the next year."
    row.update(shows=text, mark=mark, note=note, value=result,
               saved={"name": name, "value": float(result), "threshold": rule["threshold"], "calculation": text})
    return row


def new_loan_row(application, policy_id, rule, terms):
    """For a business loan: debt service cover with the new loan's yearly debt service added. Not a policy test."""
    monthly = application.get("indicative_monthly_installment")
    if monthly is None:
        return None
    yearly = _dec(monthly) * 12
    numerator = [terms["ebitda"]["values"][0]["value"]]
    denominator = [terms["interest expense"]["values"][0]["value"], terms["current portion of long-term debt"]["values"][0]["value"], yearly]
    result = _divide(numerator, denominator, 2)
    text = "%s. The new loan's yearly debt service is %s x 12 = %s" % (working(result, 2, numerator, denominator),
                                                                       money(monthly), money(yearly))
    mark = "in order" if _meets(result, rule) else "outside policy"
    source = "; ".join(terms[k]["values"][0]["source"] for k in ("ebitda", "interest expense", "current portion of long-term debt"))
    return {"key": "new_loan", "item": "debt service cover with the new loan",
            "required": "Not a policy test: this workflow's own calculation, set beside %s: %s" % (policy_id, rule["threshold"]),
            "shows": text, "source": source + "; Application record, indicative monthly instalment", "mark": mark,
            "note": "The same ratio with the new loan's indicative monthly instalment of %s, from the application record, "
                    "times twelve added to the debt service. It is not saved as a policy ratio. The credit officer weighs it."
                    % money(monthly), "saved": None}


def _percent(value):
    return format(rounded(value * 100, 1), ".1f")


def revenue_lines(figures, doc):
    """The revenue of each year with the growth from each year to the next, and the latest EBITDA margin."""
    revenue, ebitda = figures.get("revenue"), figures.get("ebitda")
    if not revenue:
        first = "%s has no line for revenue, so no growth and no EBITDA margin is given." % doc
        return [first]
    names = year_names(len(revenue))
    line = "Revenue in %s: %s." % (doc, ", ".join("%s %s" % (n, money(v)) for n, v in zip(names, revenue)))
    if len(revenue) == 1:
        line += " The statements give the latest year only, so there is no earlier year to compare with, and no growth is given."
    else:
        moves = []
        for i in range(1, len(revenue)):
            before, after = revenue[i - 1], revenue[i]
            if before == 0:
                moves.append("from %s to %s no growth can be worked out, as %s is 0.00" % (names[i - 1], names[i], names[i - 1]))
                continue
            change = after / before - 1
            verb = "grew" if change > 0 else ("fell" if change < 0 else "did not change,")
            moves.append("from %s to %s it %s %s percent (%s / %s - 1)" % (names[i - 1], names[i], verb, _percent(abs(change)),
                                                                         money(after), money(before)))
        moved = "; ".join(moves)
        line += " " + moved[:1].upper() + moved[1:] + "."
    if not ebitda:
        margin = "%s has no line for EBITDA, so no EBITDA margin is given." % doc
    elif revenue[-1] == 0:
        margin = "Revenue of the latest year is 0.00, so no EBITDA margin is given."
    else:
        margin = "EBITDA margin, latest year: %s percent (%s / %s)." % (_percent(ebitda[-1] / revenue[-1]), money(ebitda[-1]), money(revenue[-1]))
    return [line, margin]


def exposure_line(exposure):
    """The customer's existing exposure as the bank's records show it, kept apart from the ratios."""
    loans = ["loan %s (%s, %s), outstanding %s of %s, monthly instalment %s" % (
        l.get("loan_id"), l.get("product"), l.get("status"), money(l.get("outstanding", 0)), money(l.get("principal", 0)),
        money(l.get("monthly_instalment", 0))) for l in exposure["loans"]]
    limits = ["%s limit %s, drawn %s (%s percent used)" % (l.get("type"), money(l.get("limit", 0)), money(l.get("drawn", 0)),
                                                         l.get("utilisation_pct")) for l in exposure["limits"]]
    collateral = ["%s, %s, value %s" % (c.get("type"), c.get("description"), money(c.get("value", 0))) for c in exposure["collateral"]]
    return "Existing exposure in the bank's records for %s (%s): loans: %s; limits: %s; collateral: %s. It is not part of any ratio." % (
        exposure["customer_id"], exposure.get("currency", ""), "; ".join(loans) or "none", "; ".join(limits) or "none",
        "; ".join(collateral) or "none")


def exposure_compared(application, exposure, terms):
    """The exposure set beside what the file shows: the statements' debt, or the form's monthly debt payments."""
    if application["product"] == "personal_loan":
        held = sum((_dec(l.get("monthly_instalment", 0)) for l in exposure["loans"]), Decimal(0))
        form = terms["existing monthly debt payments"]["values"]
        if not form:
            return "The bank's records show monthly instalments of %s in all; the application form gives no existing monthly debt payments to set beside them." % money(held)
        if form[0]["value"] == held:
            return "The bank's records show monthly instalments of %s in all, the same as the existing monthly debt payments on the application form." % money(held)
        return ("The bank's records show monthly instalments of %s in all, and the application form gives existing monthly "
                "debt payments of %s. Both are shown and neither is chosen." % (money(held), money(form[0]["value"])))
    held = sum((_dec(l.get("outstanding", 0)) for l in exposure["loans"]), Decimal(0))
    parts = [terms[k]["values"] for k in ("long-term debt", "current portion of long-term debt")]
    if not all(parts):
        return "The statements give no debt figure to set beside the %s the bank's records show outstanding on loans." % money(held)
    debt = parts[0][0]["value"] + parts[1][0]["value"]
    if debt == held:
        return "The statements' interest-bearing debt, %s, is the same as the loans outstanding in the bank's records, %s." % (money(debt), money(held))
    return ("The statements give interest-bearing debt of %s and the bank's records show %s outstanding on loans. Both are "
            "shown and neither is chosen." % (money(debt), money(held)))


def analysis(application, policy, document, exposure):
    """Every row of the table, every line of the summary, the ratios and figure sources to save, and the proposal."""
    application = checked_application(application)
    product = _checked_policy(policy, application)
    document = _checked_document(document, application)
    exposure = _checked_exposure(exposure, application)
    business = application["product"] == "business_loan_small"
    policy_id, doc = product["policy_id"], document["document_id"]
    if business:
        terms, figures = _terms_business(application, document)
    else:
        terms, pay = _terms_personal(application, document)
    rows = [ratio_row(r, policy_id, terms) for r in product["ratios"]]
    extra = []
    dscr = [r for r in rows if r["key"] == "debt_service_cover"]
    if business and dscr and dscr[0]["mark"] in ("in order", "outside policy"):
        rule = [r for r in product["ratios"] if r["name"] == "debt_service_cover"][0]
        added = new_loan_row(application, policy_id, rule, terms)
        if added:
            rows.append(added)
        else:
            extra.append("The application record holds no indicative monthly instalment, so the debt service cover with the new loan is not worked out.")
    names = [RATIO_NAMES[r["name"]] for r in product["ratios"]]
    lines = ["%s: %s (%s) asks for a %s of %s %s over %s months at an indicative %s percent. Purpose: %s." % (
        application["application_id"], application["applicant"], application["customer_id"], PRODUCTS[application["product"]],
        application["currency"], money(application["amount"]), application["term_months"],
        application.get("indicative_apr_pct", "unknown"), application["purpose"]),
        "Policy: %s, %s. It names %s. The figures are read from %s, %s." % (
            policy_id, product.get("title", ""), _and(names), doc, document.get("title", ""))]
    if business:
        read = [(name, terms[key]["values"][0]["value"]) for key, name in STATEMENT_LINES if terms[key]["values"] and key != "revenue"]
        gaps = [name for key, name in STATEMENT_LINES if not terms[key]["values"] and key != "revenue"]
        line = "Latest year in %s: %s." % (doc, ", ".join("%s %s" % (n, money(v)) for n, v in read)) if read else "%s gives none of the figures the ratios use." % doc
        if read and gaps:
            line += " %s has no line for %s." % (doc, _or(gaps))
        lines += [line] + revenue_lines(figures, doc)
    else:
        given = ["%s %s on %s" % (t["name"], money(t["values"][0]["value"]), t["where"]) for t in terms.values() if t["values"]]
        gaps = ["%s on %s" % (t["name"], t["where"]) for t in terms.values() if not t["values"]]
        line = "Figures: %s." % _and(given) if given else "Figures: none of the figures debt to income uses is on the application."
        if gaps:
            line += " There is no %s." % _or(gaps)
        if pay:
            line += " %s gives gross pay of %s." % (doc, ", ".join("%s in %s" % (money(v), m) for m, v in pay))
        else:
            line += " %s gives no gross pay column that this workflow reads." % doc
        lines.append(line)
    lines += extra + [exposure_line(exposure), exposure_compared(application, exposure, terms)]
    ratios = [r["saved"] for r in rows if r["saved"]]
    sources = []
    if business:
        for key, name in STATEMENT_LINES:
            values = figures.get(key) or []
            if key == "revenue":
                sources += [{"figure": "revenue, " + n, "value": "%s %s" % (money(v), application["currency"]), "source_document_id": doc}
                            for n, v in zip(year_names(len(values)), values)]
            elif values:
                sources.append({"figure": name + ", latest year", "value": "%s %s" % (money(values[-1]), application["currency"]),
                                "source_document_id": doc})
        if [r for r in rows if r["key"] == "new_loan"]:
            sources.append({"figure": "indicative monthly instalment", "value": "%s %s" % (money(application["indicative_monthly_installment"]), application["currency"]),
                            "source_document_id": RECORD})
    else:
        for t in terms.values():
            for v in t["values"]:
                sources.append({"figure": v["saved"], "value": "%s %s" % (money(v["value"]), application["currency"]),
                                "source_document_id": v["code"]})
        for month, amount in pay:
            if not [s for s in sources if s["source_document_id"] == doc and month in s["figure"]]:
                sources.append({"figure": "gross pay, " + month, "value": "%s %s" % (money(amount), application["currency"]),
                                "source_document_id": doc})
    if not sources:
        raise SystemExit("No figure could be read for %s from %s or the application, so there is no memo to save. A person "
                         "reads the application. %s" % (application["application_id"], doc, NOTHING))
    outside = [r for r in rows if r["mark"] == "outside policy" and r["key"] != "new_loan"]
    missing = [r for r in rows if r["mark"] == "missing"]
    differs = [r for r in rows if r["mark"] == "differs"]
    reasons = []
    if outside:
        reasons.append("Outside policy: %s." % _and("%s %s (%s)" % (r["item"], r["shows"].split(" = ")[0], r["required"].split(": ", 1)[1]) for r in outside))
    if missing:
        reasons.append("Not worked out, as figures they need are not in the file: %s." % _and(r["item"] for r in missing))
    if differs:
        reasons.append("The sources differ for %s." % _and(r["item"] for r in differs))
    if not reasons:
        reasons.append("Every ratio %s names is in order: %s." % (policy_id, _and("%s %s" % (r["item"], r["shows"].split(" = ")[0])
                                                                                for r in rows if r["key"] != "new_loan")))
    proposal = "%s. %s The credit officer decides." % (REFER, " ".join(reasons))
    clean = [{k: (_plain(v) if isinstance(v, str) else v) for k, v in r.items()} for r in rows]
    return {"rows": clean, "lines": [_plain(l) for l in lines], "ratios": ratios, "sources": sources, "proposal": _plain(proposal)}


def save_body(application, policy, document, exposure):
    """The fields of save_credit_memo, each given to the Tool step as its own argument."""
    application = _loaded(application)
    found = analysis(application, policy, document, exposure)
    return {"application_id": application["application_id"], "memo_text": "\n".join(found["lines"]),
            "ratios": found["ratios"], "figure_sources": found["sources"], "recommendation": "refer", "drafted_by": AUTHOR}


def render_reply(application, policy, document, exposure, saved):
    """The reply in the shape the instructions set, written only when the system says the memo that was built was saved."""
    application, saved = _loaded(application), _loaded(saved)
    body = save_body(application, policy, document, exposure)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict) or not draft.get("version"):
        raise SystemExit("The lending system did not say that the credit memo for %s was saved. No reply was written. %s"
                         % (application["application_id"], _plain((saved or {}).get("detail", "")) if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("application_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items()):
        raise SystemExit("The saved credit memo for %s, version %s, does not hold the memo that was built. No reply was "
                         "written. Read the credit memo drafts on the application before relying on any of them."
                         % (application["application_id"], draft["version"]))
    found = analysis(application, policy, document, exposure)
    out = ["Summary"] + found["lines"] + [
        "Saved: version %s of the credit memo is saved as a draft, with the recommendation %s. It does not decide the application."
        % (draft["version"], REFER), "", HEADING, "", COLUMNS, "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["item"], r["required"], r["shows"], r["source"], r["mark"], r["note"])
            for n, r in enumerate(found["rows"], start=1)]
    return "\n".join(out + ["", "Proposal: " + found["proposal"]])


if __name__ == "__main__":
    # python step.py "a message that names LAP-8003"   prints the application id
    # python step.py application.json                  prints the ids the next steps read with
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(plan(checked_application(json.load(open(sys.argv[1], encoding="utf-8")))), indent=1))
    else:
        print(find_application_id(" ".join(sys.argv[1:])))
