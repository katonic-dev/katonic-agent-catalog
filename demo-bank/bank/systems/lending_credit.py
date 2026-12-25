"""Lending, part 2: the plain read of a loan application and the sums a credit analysis turns on. Registered on the
lending app by lending.build.

A reader that analyses an application itself reads it here: the application as it was received, with the list of its
documents and, if asked, the words of each. Nothing in that read is worked out: no ratio, no checklist marked against
the policy, no earlier draft. One operation works out the figures: given the figures read off the documents, line by
line and year by year, it gives each ratio the lending policy names for the product with its working, the policy's
limit and whether the ratio is inside it, the debt service with the new loan, the growth of revenue and the margin,
and the few sums a careful reader asks for besides. It decides nothing and saves nothing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Body, HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg
from ..fields import AMOUNT_WORDS, FiniteNumber, is_an_amount

PRODUCTS = {"personal_loan": "personal loan", "business_loan_small": "small business loan"}
STATEMENT_LINES = ("revenue", "other income", "ebitda", "interest expense", "profit before tax", "total current assets",
                   "total current liabilities", "long-term debt", "current portion of long-term debt", "total equity",
                   "one-off items", "due on demand in long-term debt")
LINES = {"financial_statements": STATEMENT_LINES, "tax_return": ("turnover", "taxable profit", "tax due"),
         "payslips_3_months": ("gross pay",)}
YEARS = ("Year -2", "Year -1", "latest year")
RATIO_NAMES = {"current_ratio": "current ratio", "debt_to_equity": "debt to equity",
               "debt_service_cover": "debt service cover", "debt_to_income": "debt to income"}
PLACES = {"current_ratio": 2, "debt_to_equity": 2, "debt_service_cover": 2, "debt_to_income": 3}
TERMS = {"current_ratio": (("total current assets",), ("total current liabilities",)),
         "debt_to_equity": (("long-term debt", "current portion of long-term debt"), ("total equity",)),
         "debt_service_cover": (("ebitda",), ("interest expense", "current portion of long-term debt"))}
THREE_YEARS_OVER = Decimal(100000)
CENT = Decimal("0.01")


class FigureRead(BaseModel):
    document_id: str = Field(..., min_length=1, description="The document the figure was read from, for example DOC-8302.")
    line: str = Field(..., min_length=1, description=(
        "The line, in plain words. Financial statements: revenue, other income, ebitda, interest expense, profit before "
        "tax, total current assets, total current liabilities, long-term debt, current portion of long-term debt, total "
        "equity, and from the notes one-off items (a one-off gain inside the earnings) and due on demand in long-term "
        "debt (a loan shown as long term that is repayable on demand). Tax return: turnover, taxable profit, tax due. "
        "Payslips: gross pay."))
    year: str = Field(..., min_length=1, description=(
        "The year or month as the document names it: Year -2, Year -1 or latest year for statements and a tax return; "
        "Month -1, Month -2 or Month -3 for payslips."))
    value: FiniteNumber = Field(..., description="The figure as the document gives it, for example 505000.")


class FiguresRead(BaseModel):
    figures: list[FigureRead] = Field(default_factory=list, description=(
        "Every figure read off the application's documents, one item for each line and year."))


def _dec(value) -> Decimal:
    return Decimal(str(value).replace(",", ""))


def money(value) -> str:
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def rounded(value: Decimal, places: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _shown(value: Decimal, places: int) -> str:
    return format(value, "." + str(places) + "f")


def _side(values: list) -> tuple[str, str]:
    if len(values) == 1:
        return money(values[0]), money(values[0])
    return "(" + " + ".join(money(v) for v in values) + ")", money(sum(values))


def working(result: Decimal, places: int, top: list, bottom: list) -> str:
    """1.43 = 505,000.00 / 352,000.00, or 0.26 = (120,000.00 + 60,000.00) / 697,500.00 = 180,000.00 / 697,500.00."""
    n_full, n_sum = _side(top)
    d_full, d_sum = _side(bottom)
    first, second = "%s / %s" % (n_full, d_full), "%s / %s" % (n_sum, d_sum)
    return "%s = %s" % (_shown(result, places), first) + ("" if first == second else " = " + second)


def _percent(value: Decimal) -> Decimal:
    return rounded(value * 100, 1)


def _year_key(year: str) -> str:
    text = " ".join(str(year).split())
    for y in YEARS:
        if text.lower() == y.lower():
            return y
    if text.lower().startswith("month -"):
        return "Month -" + text.split("-", 1)[1].strip()
    return text


def _inside(value: Decimal, rule: dict) -> bool:
    limit = _dec(rule["limit"])
    return value >= limit if rule["direction"] == "min" else value <= limit


def _divided(top: list, bottom: list, places: int):
    total = sum(bottom)
    return None if total == 0 else rounded(sum(top) / total, places)


def work_out(application: dict, policy_part: dict, docs: dict, figures: list[dict]) -> dict:
    """The figures of one application. figures are dicts with document_id, line, year and value, already held to the
    application's documents."""
    aid, currency = application["application_id"], application["currency"]
    business = application["product"] == "business_loan_small"
    monthly = application.get("indicative_monthly_installment")
    instalment = None
    if monthly is not None:
        yearly = _dec(monthly) * 12
        instalment = {"monthly": float(monthly), "yearly": float(yearly),
                      "sentence": f"The indicative monthly instalment on the application record is {money(monthly)}, "
                                  f"so {money(yearly)} a year."}
    by = {}
    for f in figures:
        by[(docs[f["document_id"]]["doc_type"], f["line"], f["year"])] = f

    def statement(line: str, year: str = "latest year"):
        return by.get(("financial_statements", line, year))

    out = {"application_id": aid, "product": PRODUCTS.get(application["product"], application["product"]),
           "policy_id": policy_part["policy_id"], "currency": currency, "instalment": instalment, "ratios": []}
    ratios = []
    if business:
        for rule in policy_part["ratios"]:
            name = rule["name"]
            places = PLACES[name]
            top_lines, bottom_lines = TERMS[name]
            used = [statement(x) for x in top_lines + bottom_lines]
            item = {"ratio": RATIO_NAMES[name], "name": name, "policy_id": policy_part["policy_id"],
                    "limit": rule["threshold"], "definition": rule["definition"], "value": None, "shown": None,
                    "working": None, "inside_the_limit": None,
                    "figures": [{k: f[k] for k in ("document_id", "line", "year", "value")} for f in used if f]}
            missing = [x for x, f in zip(top_lines + bottom_lines, used) if f is None]
            if missing:
                item["missing"] = missing
                item["sentence"] = (f"The {RATIO_NAMES[name]} cannot be worked out: the figures read give no "
                                    f"{' and no '.join(missing)} for the latest year.")
                ratios.append(item)
                continue
            top = [_dec(statement(x)["value"]) for x in top_lines]
            bottom = [_dec(statement(x)["value"]) for x in bottom_lines]
            result = _divided(top, bottom, places)
            if result is None:
                item["missing"] = []
                item["sentence"] = (f"The {RATIO_NAMES[name]} cannot be worked out: its divisor, "
                                    f"{' plus '.join(bottom_lines)}, is 0.00.")
                ratios.append(item)
                continue
            inside = _inside(result, rule)
            item.update(value=float(result), shown=_shown(result, places), working=working(result, places, top, bottom),
                        inside_the_limit=inside)
            item["sentence"] = (f"The {RATIO_NAMES[name]} is {item['working']}, against the limit {rule['threshold']}: "
                                f"{'inside' if inside else 'outside'} the limit.")
            ratios.append(item)
        out["ratios"] = ratios
        cover = [r for r in policy_part["ratios"] if r["name"] == "debt_service_cover"]
        ebitda, interest, current = statement("ebitda"), statement("interest expense"), statement("current portion of long-term debt")
        base = [_dec(interest["value"]), _dec(current["value"])] if interest and current else None

        def cover_with(earnings: Decimal, extra: list, what: str, key: str):
            if not cover or base is None:
                return
            bottom = base + extra
            result = _divided([earnings], bottom, 2)
            if result is None:
                return
            inside = _inside(result, cover[0])
            out[key] = {"value": float(result), "shown": _shown(result, 2), "working": working(result, 2, [earnings], bottom),
                        "limit": cover[0]["threshold"], "inside_the_limit": inside, "policy_test": False,
                        "sentence": f"Debt service cover {what} is {working(result, 2, [earnings], bottom)}, against "
                                    f"the limit {cover[0]['threshold']}: {'inside' if inside else 'outside'} the limit. "
                                    "It is not a policy test."}

        yearly = [_dec(instalment["yearly"])] if instalment else None
        if ebitda and yearly:
            cover_with(_dec(ebitda["value"]), yearly, "with the new loan's yearly debt service added", "with_the_new_loan")
        once = statement("one-off items")
        if ebitda and once and _dec(once["value"]) != 0:
            earnings = _dec(ebitda["value"]) - _dec(once["value"])
            out["one_off_items"] = {"ebitda": float(_dec(ebitda["value"])), "one_off_items": float(_dec(once["value"])),
                                    "ebitda_without_them": float(earnings),
                                    "sentence": f"EBITDA without the one-off items is {money(ebitda['value'])} - "
                                                f"{money(once['value'])} = {money(earnings)}."}
            cover_with(earnings, [], "without the one-off items", "without_one_off_items")
            if yearly:
                cover_with(earnings, yearly, "without the one-off items and with the new loan's yearly debt service "
                                             "added", "without_one_off_items_with_the_new_loan")
        demand = statement("due on demand in long-term debt")
        assets, liabilities = statement("total current assets"), statement("total current liabilities")
        rule = [r for r in policy_part["ratios"] if r["name"] == "current_ratio"]
        if demand and assets and liabilities and rule and _dec(demand["value"]) != 0:
            bottom = [_dec(liabilities["value"]), _dec(demand["value"])]
            result = _divided([_dec(assets["value"])], bottom, 2)
            if result is not None:
                inside = _inside(result, rule[0])
                out["due_on_demand_as_current"] = {
                    "value": float(result), "shown": _shown(result, 2), "limit": rule[0]["threshold"],
                    "working": working(result, 2, [_dec(assets["value"])], bottom), "inside_the_limit": inside,
                    "policy_test": False,
                    "sentence": f"Current ratio with the debt due on demand counted as current is "
                                f"{working(result, 2, [_dec(assets['value'])], bottom)}, against the limit "
                                f"{rule[0]['threshold']}: {'inside' if inside else 'outside'} the limit. It is not a "
                                "policy test."}
        years = [y for y in YEARS if statement("revenue", y)]
        revenue = [(y, _dec(statement("revenue", y)["value"])) for y in years]
        growth = []
        for (y0, v0), (y1, v1) in zip(revenue, revenue[1:]):
            if v0 == 0:
                continue
            change = _percent(v1 / v0 - 1)
            verb = "grew" if change > 0 else "fell" if change < 0 else "did not change,"
            growth.append({"from": y0, "to": y1, "percent": float(change),
                           "working": f"{money(v1)} / {money(v0)} - 1",
                           "sentence": f"From {y0} to {y1} revenue {verb} {abs(change)} percent ({money(v1)} / "
                                       f"{money(v0)} - 1)."})
        out["revenue"] = [{"year": y, "value": float(v)} for y, v in revenue]
        out["growth"] = growth
        if ebitda and revenue and revenue[-1][0] == "latest year" and revenue[-1][1] != 0:
            margin = _percent(_dec(ebitda["value"]) / revenue[-1][1])
            out["margin"] = {"percent": float(margin), "working": f"{money(ebitda['value'])} / {money(revenue[-1][1])}",
                             "sentence": f"EBITDA margin, latest year: {margin} percent ({money(ebitda['value'])} / "
                                         f"{money(revenue[-1][1])})."}
            if "one_off_items" in out:
                plain = _percent(_dec(out["one_off_items"]["ebitda_without_them"]) / revenue[-1][1])
                out["margin"]["without_one_off_items"] = float(plain)
                out["margin"]["sentence"] += (f" Without the one-off items: {plain} percent "
                                              f"({money(out['one_off_items']['ebitda_without_them'])} / "
                                              f"{money(revenue[-1][1])}).")
        given = sorted({f["year"] for f in figures if docs[f["document_id"]]["doc_type"] == "financial_statements"
                        and f["year"] in YEARS}, key=YEARS.index)
        need = 3 if _dec(application["amount"]) > THREE_YEARS_OVER else 1
        out["years_of_statements"] = {
            "given": given, "count_given": len(given), "count_required": need,
            "sentence": (f"The policy asks for {'three years' if need == 3 else 'the latest year'} of financial statements "
                         f"for a loan of {currency} {money(application['amount'])}. The figures read give "
                         f"{len(given)} year{'' if len(given) == 1 else 's'}: {', '.join(given) or 'none'}.")}
        taxable, before = by.get(("tax_return", "taxable profit", "latest year")), statement("profit before tax")
        if taxable and before:
            gap = _dec(before["value"]) - _dec(taxable["value"])
            out["tax_return_compared"] = {
                "taxable_profit": float(_dec(taxable["value"])), "profit_before_tax": float(_dec(before["value"])),
                "difference": float(abs(gap)), "agree": gap == 0,
                "sentence": (f"The taxable profit in {taxable['document_id']}, {money(taxable['value'])}, is the profit "
                             f"before tax in {before['document_id']}." if gap == 0 else
                             f"The taxable profit in {taxable['document_id']}, {money(taxable['value'])}, is "
                             f"{money(abs(gap))} {'below' if gap > 0 else 'above'} the profit before tax in "
                             f"{before['document_id']}, {money(before['value'])}.")}
    else:
        form = application.get("form_fields") or {}
        rule = policy_part["ratios"][0]
        existing, income = form.get("existing_monthly_debt_payments"), form.get("gross_monthly_income")
        item = {"ratio": "debt to income", "name": "debt_to_income", "policy_id": policy_part["policy_id"],
                "limit": rule["threshold"], "definition": rule["definition"], "value": None, "shown": None,
                "working": None, "inside_the_limit": None, "figures": []}
        missing = [n for n, v in (("existing monthly debt payments on the form", existing),
                                  ("gross monthly income on the form", income),
                                  ("indicative monthly instalment on the record", monthly)) if v is None]
        if missing:
            item.update(missing=missing, sentence="Debt to income cannot be worked out: there is no " + " and no ".join(missing) + ".")
        else:
            top = [_dec(existing), _dec(monthly)]
            pay = [f for f in figures if f["line"] == "gross pay"]
            incomes = [("the application form", _dec(income))]
            for f in pay:
                if _dec(f["value"]) not in [v for _, v in incomes]:
                    incomes.append((f"{f['document_id']}, {f['year']}", _dec(f["value"])))
            results = []
            for where, value in incomes:
                result = _divided(top, [value], 3)
                if result is not None:
                    results.append({"by": where, "value": float(result), "working": working(result, 3, top, [value]),
                                    "inside_the_limit": _inside(result, rule)})
            if results:
                first = results[0]
                item.update(value=first["value"], shown=_shown(_dec(first["value"]), 3), working=first["working"],
                            inside_the_limit=first["inside_the_limit"])
                if len(results) > 1:
                    item["differs"] = results
                    item["sentence"] = ("The sources give different gross pay, so debt to income is worked out on each: "
                                        + "; ".join(f"{r['working']} by {r['by']}" for r in results) + ". Neither is chosen.")
                else:
                    item["sentence"] = (f"Debt to income is {first['working']}, against the limit {rule['threshold']}: "
                                        f"{'inside' if first['inside_the_limit'] else 'outside'} the limit.")
                    if pay:
                        item["sentence"] += f" The gross pay of each month in {pay[0]['document_id']} is the form's gross monthly income."
            else:
                item.update(missing=[], sentence="Debt to income cannot be worked out: the gross monthly income is 0.00.")
        item["figures"] = [{"document_id": "FORM", "line": "existing monthly debt payments", "year": "", "value": existing},
                           {"document_id": "FORM", "line": "gross monthly income", "year": "", "value": income},
                           {"document_id": "RECORD", "line": "indicative monthly instalment", "year": "", "value": monthly}]
        out["ratios"] = [item]
    out["sentence"] = "Sums only. No ratio is judged, the application is not decided and nothing was saved."
    return out


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def application(application_id: str) -> dict:
        a = d()["applications"].get(application_id.strip().upper())
        if a is None:
            raise not_found("loan application", application_id, "The lending system holds no loan application with that "
                                                                 "id. Nothing else was looked up and nothing was saved.")
        return a

    @reg(app, "get", "/applications/{application_id}/file", "get_credit_application_file",
         "Get one loan application as received, with the list of its documents",
         "Read one loan application as it was received: the applicant and the customer id, the product, the amount, the "
         "term, the indicative rate and monthly instalment on the application record, the purpose on the form, the "
         "figures the applicant wrote on the form, the id of the lending policy for the product, and the list of every "
         "document received, each with its id, its type and its title. The words of each document come with "
         "get_application_document, or here with with_text set to true. Nothing is worked out and nothing is judged: no "
         "ratio, no checklist marked against the policy, and no earlier draft (drafts_on_file only counts them). An id "
         "the system does not hold answers 404 with the id written out.")
    def get_credit_application_file(
            application_id: str = Path(..., description="The loan application's id, for example LAP-8003."),
            with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        a = application(application_id)
        policy = d()["credit_policy"]["products"].get(a["product"], {})
        docs = [{k: v for k, v in x.items() if k != "application_id" and (with_text or k != "text")}
                for x in d()["application_docs"].get(a["application_id"], {}).values()]
        keys = ("application_id", "status", "customer_id", "applicant", "product", "amount", "currency", "term_months",
                "indicative_apr_pct", "indicative_monthly_installment", "purpose", "received", "form_fields")
        return {**{k: a.get(k) for k in keys}, "product_in_words": PRODUCTS.get(a["product"], a["product"]),
                "policy_id": policy.get("policy_id"), "documents": docs,
                "drafts_on_file": {"credit_memos": len(a.get("credit_memo_drafts", [])),
                                   "missing_items": len(a.get("missing_items_drafts", []))},
                "sentence": (f"{a['application_id']} as received, with {len(docs)} document{'' if len(docs) == 1 else 's'}: "
                             + "; ".join(f"{x['document_id']} {x['title']}" for x in docs) + ".")}

    @reg(app, "post", "/applications/{application_id}/ratios", "work_out_credit_ratios",
         "Work out the ratios of a loan application from the figures read (reads only)",
         "Given a loan application and the figures read off its documents (each with the document's id, the line, the "
         "year and the value), work out what the lending policy names for the product. For a small business loan: the "
         "current ratio, debt to equity and debt service cover of the latest year, each with its working, the policy's "
         "limit and whether it is inside the limit, or the figure it lacks; debt service cover with the new loan's yearly "
         "debt service added (the indicative monthly instalment on the application record times twelve); where the "
         "figures read give one-off items, EBITDA and debt service cover without them; where they give a loan due on "
         "demand inside long-term debt, the current ratio with it counted as current; the growth of revenue from each "
         "year to the next and the EBITDA margin of the latest year, as percentages to one decimal place; the years of "
         "statements given against the years the policy asks for; and the tax return's taxable profit set beside the "
         "statements' profit before tax. For a personal loan: debt to income from the form and the record, worked out "
         "again on any gross pay of the payslips that is not the form's. Ratios to two places, debt to income to three, "
         "each rounded half up. The figures beside a policy ratio are not policy tests. Sums only: it judges nothing, "
         "decides nothing and saves nothing. A document that is not the application's, a line that is not one of the "
         "document's kind, a year it does not know, a figure too small or too large to be an amount of money or one line and year given twice with different values is refused "
         "with 422. An application id the system does not hold answers 404.")
    def work_out_credit_ratios(
            application_id: str = Path(..., description="The loan application's id, for example LAP-8003."),
            body: FiguresRead = Body(FiguresRead())):
        a = application(application_id)
        docs = d()["application_docs"].get(a["application_id"], {})
        part = d()["credit_policy"]["products"].get(a["product"])
        if not part:
            raise HTTPException(422, f"The lending policy names no ratios for the product of {a['application_id']}. Nothing was worked out.")
        faults, figures, seen = [], [], {}
        for f in body.figures:
            did = f.document_id.strip().upper()
            line = " ".join(f.line.lower().split())
            year = _year_key(f.year)
            if did not in docs:
                faults.append(f"{did} is not a document of {a['application_id']}")
                continue
            kind = docs[did]["doc_type"]
            if line not in LINES.get(kind, ()):
                faults.append(f"{line} is not a line of the {kind.replace('_', ' ')} ({did})")
                continue
            months = kind == "payslips_3_months"
            if (months and not year.startswith("Month -")) or (not months and year not in YEARS):
                faults.append(f"{f.year} is not a year the system knows for {did}")
                continue
            if not is_an_amount(f.value):
                faults.append(f"{line}, {year}, of {did} is {f.value:g}, and a figure must be {AMOUNT_WORDS}")
                continue
            key = (did, line, year)
            if key in seen and seen[key] != f.value:
                faults.append(f"{line}, {year}, of {did} is given twice with different values")
                continue
            seen[key] = f.value
            figures.append({"document_id": did, "line": line, "year": year, "value": f.value})
        if faults:
            raise HTTPException(422, "The ratios were not worked out: " + "; ".join(faults) + ". Nothing was saved.")
        figures = list({(x["document_id"], x["line"], x["year"]): x for x in figures}.values())
        return work_out(a, part, docs, figures)
