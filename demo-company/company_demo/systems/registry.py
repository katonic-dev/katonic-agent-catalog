"""Registry: the fixed register both packs read. The three entities, the departments and their cost centres, the grades,
the positions, the employees with their entity, grade, manager, start date and the limits they hold, the vendors with their
country, email domain and terms, the customers, the simulated banks and countries, and the approval matrix AL-1 to AL-9.

Every other system reads the register and none changes it. Every operation here reads.
"""

from __future__ import annotations

from fastapi import HTTPException, Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_date
from ..seed_registry import (GRADE_RANK, NON_PO_LIST_WORDS, approver_limit, customer_of, employee_of, management_line, named,
                             terms_in_words, vendor_of)
from .payables_shared import read_date

KEY = "registry"
TITLE = "Registry"
LINE = "The fixed register: entities, cost centres, departments, positions, employees, vendors, customers and the approval matrix."


def words(text) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def flat(text) -> str:
    return " ".join(str(text or "").strip().lower().replace("_", " ").replace("-", " ").split())


def looked_for(found_words, **filters) -> str:
    parts = [f"{k.replace('_', ' ')} {v}" for k, v in filters.items() if v]
    if found_words:
        parts.append(f"any of the words {', '.join(sorted(found_words))}")
    return "; ".join(parts) or "everything"


def answer(items: list, what: str, kind: str) -> dict:
    return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                    f"Looked for: {what}. The register holds no {kind} that matches."))


KINDS = ("purchase orders", "expense claims", "requisitions", "offers", "payments", "manual journals")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The fixed register of the simulated Tarnwell Group. It holds the three entities, the fifteen departments with two cost "
        "centres each, the grades G1 to G7, the positions, the employees (entity, department, cost centre, grade, manager, "
        "start date and the approval limits each holds), the vendors (what they supply, country, email domain on file, terms "
        "and whether their supplies are on the list an invoice with no purchase order may come from), the customers, the "
        "simulated banks and countries, and the approval matrix AL-1 to AL-9 (who may approve what amount; an amount equal to a "
        "limit is within it). Every other system reads the register and none changes it. Every operation here reads."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def emp_view(e: dict) -> dict:
        line = management_line(d(), e["id"])
        return {**e, "added_by_the_company": {
            "start_date_written_out": long_date(e["start_date"]),
            "entity": named(d(), e.get("entity_id")),
            "department": named(d(), e.get("department_id")),
            "cost_centre": named(d(), e.get("cost_centre_id")),
            "manager": named(d(), e["manager_id"]) if e.get("manager_id") else "none (reports to the board)",
            "management_line_upward": [{"id": m["id"], "name": m["name"], "title": m["title"], "grade": m["grade"]} for m in line],
            "direct_reports": [x["id"] for x in d().get("rg_employees", {}).values() if x.get("manager_id") == e["id"]],
            "limits_by_kind": [x for x in (approver_limit(d(), e["id"], k) for k in KINDS) if x["limit_id"]],
        }}

    # ------------------------------------------------------------ employees
    @reg(app, "get", "/employees", "list_employees", "List or search the employees",
         "List the employees the register holds: id, name, title, position_id, entity_id, department_id, cost_centre_id, grade "
         "(G1 to G7), manager_id (empty for the chief executive), start_date (YYYY-MM-DD) and limits (the ids of the approval "
         "limits held). Filters, all optional: an entity, a department, a grade, a manager (the direct reports of that "
         "employee), and words over the id, the name and the title. The words match any word, never all of them; with no words "
         "everything is listed. A search that finds nothing answers 200 with an empty list and a sentence saying what was "
         "looked for. It reads only.")
    def list_employees(entity_id: str | None = Query(None, description="Only employees of this entity, for example ENT-2."),
                       department_id: str | None = Query(None, description="Only employees of this department, for example DEP-11."),
                       grade: str | None = Query(None, description="Only employees of this grade, for example G4."),
                       manager_id: str | None = Query(None, description="Only the direct reports of this employee, for example EMP-3003."),
                       q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("rg_employees", {}).values()
                 if (not entity_id or x.get("entity_id") == entity_id.strip().upper())
                 and (not department_id or x.get("department_id") == department_id.strip().upper())
                 and (not grade or x.get("grade") == grade.strip().upper())
                 and (not manager_id or x.get("manager_id") == manager_id.strip().upper())
                 and (not want or want & set(words(f"{x['id']} {x.get('name', '')} {x.get('title', '')}")))]
        return answer(items, looked_for(want, entity=entity_id, department=department_id, grade=grade, manager=manager_id),
                      "employee")

    @reg(app, "get", "/employees/{employee_id}", "get_employee", "Get one employee with their manager and limits",
         "Read one employee: id, name, title, position_id, entity_id, department_id, cost_centre_id, grade, manager_id, "
         "start_date and limits. Under added_by_the_company: the start date written out, the entity, department, cost centre "
         "and manager by name, the management line upward (nearest manager first, each with grade), the direct reports, and "
         "for each kind of approval the employee holds a limit for (purchase orders, expense claims, requisitions, offers, "
         "payments, manual journals) the highest limit held and its amount, or no upper limit. An amount equal to a limit is "
         "within it. An id the register does not hold answers 404 with the id written out. It reads only.")
    def get_employee(employee_id: str = Path(..., description="The employee id, for example EMP-3004.")):
        e = employee_of(d(), employee_id)
        if e is None:
            raise not_found("employee", employee_id.strip().upper(), "The register holds no employee with that id. Nothing "
                                                                     "else was looked up.")
        return emp_view(e)

    # ------------------------------------------------------------ vendors and customers
    @reg(app, "get", "/vendors", "list_vendors", "List or search the vendors",
         "List the vendors the register holds: id, name, supplies, country, email_domain (the one on file), terms in words "
         "(net 30, or 2% 10, net 30) with discount_percent, discount_days and net_days read from them, and on_the_non_po_list "
         f"(yes when the supplies are on the list an invoice with no purchase order may come from: {NON_PO_LIST_WORDS}). "
         "Filters, both optional: a country and words over the id, the name and the supplies, matching any word. A search that "
         "finds nothing answers 200 with an empty list and a sentence. Bank details are the payables system's. It reads only.")
    def list_vendors(country: str | None = Query(None, description="Only vendors in this country, for example Ostrenia."),
                     q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("rg_vendors", {}).values()
                 if (not country or flat(x.get("country")) == flat(country))
                 and (not want or want & set(words(f"{x['id']} {x.get('name', '')} {x.get('supplies', '')}")))]
        return answer(items, looked_for(want, country=country), "vendor")

    @reg(app, "get", "/vendors/{vendor_id}", "get_vendor", "Get one vendor with its terms",
         "Read one vendor: id, name, supplies, country, email_domain, terms, discount_percent, discount_days, net_days and "
         "on_the_non_po_list. Under added_by_the_company: the terms in words (a discount is taken off the invoice's gross when "
         "paid within the discount days of the invoice date; otherwise the invoice is due the net days after it). An id the "
         "register does not hold answers 404 with the id written out. It reads only.")
    def get_vendor(vendor_id: str = Path(..., description="The vendor id, for example VEN-503.")):
        v = vendor_of(d(), vendor_id)
        if v is None:
            raise not_found("vendor", vendor_id.strip().upper(), "The register holds no vendor with that id. Nothing else was "
                                                                 "looked up.")
        return {**v, "added_by_the_company": {"terms_in_words": terms_in_words(v["terms"]),
                                              "non_po_list": NON_PO_LIST_WORDS}}

    @reg(app, "get", "/customers", "list_customers", "List or search the customers",
         "List the customers the register holds: id, name, buys_from (the entity), country, terms and net_days. Filters, both "
         "optional: the entity they buy from and words over the id and the name, matching any word. A search that finds nothing "
         "answers 200 with an empty list and a sentence. Credit limits, invoices and dunning are the receivables system's. It "
         "reads only.")
    def list_customers(buys_from: str | None = Query(None, description="Only customers of this entity, for example ENT-3."),
                       q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [x for x in d().get("rg_customers", {}).values()
                 if (not buys_from or x.get("buys_from") == buys_from.strip().upper())
                 and (not want or want & set(words(f"{x['id']} {x.get('name', '')}")))]
        return answer(items, looked_for(want, buys_from=buys_from), "customer")

    @reg(app, "get", "/customers/{customer_id}", "get_customer", "Get one customer",
         "Read one customer: id, name, buys_from, country, terms and net_days. Under added_by_the_company: the entity it buys "
         "from by name and the terms in words. An id the register does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_customer(customer_id: str = Path(..., description="The customer id, for example CUS-601.")):
        c = customer_of(d(), customer_id)
        if c is None:
            raise not_found("customer", customer_id.strip().upper(), "The register holds no customer with that id. Nothing "
                                                                     "else was looked up.")
        return {**c, "added_by_the_company": {"buys_from": named(d(), c.get("buys_from")),
                                              "terms_in_words": terms_in_words(c["terms"])}}

    # ------------------------------------------------------------ cost centres and the approval matrix
    @reg(app, "get", "/cost-centres", "list_cost_centres", "List the entities, departments and cost centres",
         "List the cost centres: id, name, department_id, entity_id and manager_id (the head of the department, who approves "
         "an invoice with no purchase order within their limit). Also gives the entities (id, name, town) and the departments "
         "(id, name, entity_id, its two cost centres, head_id). Filters, both optional: an entity and a department. Every "
         "department holds two cost centres; a cost centre not listed is not held. A list that finds nothing answers 200 with "
         "an empty list and a sentence. It reads only.")
    def list_cost_centres(entity_id: str | None = Query(None, description="Only this entity, for example ENT-1."),
                          department_id: str | None = Query(None, description="Only this department, for example DEP-24.")):
        items = [{**x, "manager": named(d(), x.get("manager_id"))} for x in d().get("rg_cost_centres", {}).values()
                 if (not entity_id or x.get("entity_id") == entity_id.strip().upper())
                 and (not department_id or x.get("department_id") == department_id.strip().upper())]
        out = answer(items, looked_for(set(), entity=entity_id, department=department_id), "cost centre")
        out["entities"] = list(d().get("rg_entities", {}).values())
        out["departments"] = list(d().get("rg_departments", {}).values())
        return out

    @reg(app, "get", "/approval-matrix", "get_approval_matrix", "Get the approval matrix, or one person's limit for an amount",
         "Read the approval matrix AL-1 to AL-9: each limit's id, who holds it, what it approves, the amount up to and including "
         "which it approves, the amounts by kind of approval, and for AL-9 the amount by holder. Also the grades G1 to G7 with "
         "their meaning. An amount equal to a limit is within it; a limit counts for the person who holds it on the date of the "
         "approval, and an employee holds nothing before the start date. Optional: an employee, a kind of approval (purchase "
         "orders, expense claims, requisitions, offers, payments, manual journals), an amount and a date (YYYY-MM-DD; empty, "
         "today or a hyphen is the company date). The kind, the amount and the date are read for the employee named, and without "
         "an employee they change nothing; with an employee and a kind the answer adds under added_by_the_company the "
         "highest limit that employee holds for the kind on the date, and with an amount whether it covers the amount and the "
         "amount over. An employee the register does not hold answers 404 with the id written out; a kind that is not one of the "
         "six, a date that cannot be read and an amount below zero answer 422. It reads only.")
    def get_approval_matrix(employee_id: str | None = Query(None, description="An employee, for example EMP-3025."),
                            kind: str | None = Query(None, description="purchase orders, expense claims, requisitions, offers, payments or manual journals."),
                            amount: float | None = Query(None, ge=0, allow_inf_nan=False, description="An amount in USD, zero or more, to check against the limit, for example 6200."),
                            on: str | None = Query(None, description="The date of the approval, YYYY-MM-DD. Empty, today or a hyphen is the company date.")):
        out = listing(list(d().get("rg_approval_limits", {}).values()), grades=list(d().get("rg_grades", {}).values()),
                      sentence="An amount equal to a limit is within it. A limit counts for the person who holds it on the "
                               "date of the approval.")
        want = next((k for k in KINDS if flat(k).rstrip("s") == flat(kind).rstrip("s")), None)
        if flat(kind) and want is None:
            raise HTTPException(422, f"{kind.strip()!r} is not a kind of approval the matrix holds. Send one of: "
                                     f"{', '.join(KINDS)}. Nothing was looked up and nothing was saved.")
        day, _ = read_date(on, st.settings.company_today)
        if employee_id:
            e = employee_of(d(), employee_id)
            if e is None:
                raise not_found("employee", employee_id.strip().upper(), "The register holds no employee with that id.")
            kinds = [want] if want else list(KINDS)
            limits = [approver_limit(d(), e["id"], k, day) for k in kinds]
            for lim in limits:
                if amount is not None and lim["limit_id"]:
                    ok = lim["no_upper_limit"] or round(amount, 2) <= round(lim["up_to"], 2)
                    lim["covers_the_amount"] = ok
                    lim["amount_over"] = 0.0 if ok else round(amount - lim["up_to"], 2)
                elif amount is not None:
                    lim["covers_the_amount"], lim["amount_over"] = False, round(amount, 2)
            out["added_by_the_company"] = {"employee": named(d(), e["id"]), "grade": e["grade"], "date_read": day,
                                           "date_read_written_out": long_date(day), "limits": limits,
                                           "grade_rank": GRADE_RANK.get(e["grade"])}
        return out

    return app
