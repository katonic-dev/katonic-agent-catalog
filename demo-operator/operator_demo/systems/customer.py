"""Customer: customers, accounts and lines."""

from __future__ import annotations

from fastapi import Path, Query

from . import customer_contacts, customer_leaving
from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_customer import account_whole, line_by_number, lines_of, vulnerable_marker

KEY = "customer"
TITLE = "Customer"
LINE = "Customers, their accounts and their lines, each line with its number, its plan, its SIM and the record of how it was opened."


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in text).split() if w]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The customer system of the simulated operator. It holds customers (people and businesses), their accounts with the notes "
        "and the changes made on each, and their lines, each with its phone number, its plan, its SIM and the record of how it was "
        "opened. Every operation here reads. The words customer, account and status follow the public standard TMF629; everything "
        "else is the operator's own and is in plain words. The operator is not an implementation of that standard. Phone numbers "
        "start +999 555, a country code no real country uses. The four reads of this first part give the people. Two more parts sit on the same system: the contact history "
        "with transcripts and cases, and the measures behind a subscriber leaving."))
    st = ctx.store

    def d() -> dict:
        return st.data

    cus_p = Path(..., description="The customer's id, for example CUS-1190.")
    acc_p = Path(..., description="The account's id, for example ACC-1190.")
    lin_p = Path(..., description="The line's id, for example LIN-1290.")

    def customer_whole(c: dict) -> dict:
        accounts = [account_whole(d(), a["id"]) for a in d()["cu_accounts"].values() if a["customer_id"] == c["id"]]
        return {**c, "vulnerable": vulnerable_marker(c), "accounts": accounts, "account_count": len(accounts), "line_count": sum(a["line_count"] for a in accounts)}

    @reg(app, "get", "/customers", "search_customers", "Search the customers",
         "Find customers by a name or by a phone number. A customer matches when the name holds any one of the words sent, never "
         "only when it holds all of them, or when one of the customer's lines holds the whole phone number sent (spaces do not "
         "matter). With nothing sent every customer is listed. Each comes back whole: the customer, every account of theirs with "
         "its notes and changes, and every line. Nothing found answers with an empty list and a sentence that says what was looked "
         "for. It reads only.")
    def search_customers(text: str = Query("", description="Words of a name, or a whole phone number. Leave empty to list every customer.")):
        raw = text.strip()
        by_number = line_by_number(d(), raw) if raw.startswith("+") or raw.replace(" ", "").isdigit() else None
        words = _words(raw)
        items = []
        for c in d()["cu_customers"].values():
            if not raw or (by_number and d()["cu_accounts"][by_number["account_id"]]["customer_id"] == c["id"]) \
                    or (not by_number and any(w in _words(c["name"]) for w in words)):
                items.append(customer_whole(c))
        note = (f"The customer system holds no customer whose name holds any of these words, and no line with this number: {raw}."
                if not items else f"Customers listed: {len(items)}.")
        return listing(items, looked_for=raw, sentence=note)

    @reg(app, "get", "/customers/{customer_id}", "get_customer", "Get one customer",
         "Read one customer, whole, in one call: the id, the name, whether a person or a business, the date of birth and the "
         "identity document the operator holds for a person, whether the customer may be contacted for marketing, whether "
         "the customer is recorded as vulnerable, and every account of theirs with its lines. The marker recorded as vulnerable "
         "is the operator's own record, set by care staff by the operator's procedure for vulnerable customers: it gives the "
         "date it was recorded and the role of the person who recorded it, with a sentence, and it carries no reason. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_customer(customer_id: str = cus_p):
        c = d()["cu_customers"].get(customer_id.strip().upper())
        if c is None:
            raise not_found("customer", customer_id, "The customer system holds no customer with that id. Nothing else was looked up.")
        return customer_whole(c)

    @reg(app, "get", "/accounts/{account_id}", "get_account", "Get one account with its customer and its lines",
         "Read one account, whole, in one call: the account with its service address, billing address, contact number, the people "
         "recorded as authorised to act on it, its notes (each with its author's role and its date) and the changes made on it "
         "(each with what changed, the channel and the date); the customer; and every line of the account with its number, plan, "
         "SIM and the record of how it was opened. The customer comes with whether they are recorded as vulnerable, as the read of "
         "the customer gives it. A note is text as a member of staff wrote it. The system does not read it. An "
         "id the system does not hold answers 404 with the id written out. It reads only.")
    def get_account(account_id: str = acc_p):
        acc = account_whole(d(), account_id.strip().upper())
        if acc is None:
            raise not_found("account", account_id, "The customer system holds no account with that id. Nothing else was looked up.")
        return acc

    @reg(app, "get", "/lines/{line_id}", "get_line", "Get one line",
         "Read one line, whole: its id, phone number, kind, plan, status, the date it was opened, the record of how it was opened "
         "(the identity document number and the service address given then, which may differ from what the account holds), and "
         "its SIM with the date and time the SIM last changed. The account and the customer come with it, and the count of other "
         "lines on the account. The customer comes with whether they are recorded as vulnerable, as the read of the "
         "customer gives it. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_line(line_id: str = lin_p):
        ln = d()["cu_lines"].get(line_id.strip().upper())
        if ln is None:
            raise not_found("line", line_id, "The customer system holds no line with that id. Nothing else was looked up.")
        acc = d()["cu_accounts"][ln["account_id"]]
        cus = d()["cu_customers"][acc["customer_id"]]
        return {**ln, "account": acc, "customer": {**cus, "vulnerable": vulnerable_marker(cus)},
                "other_lines_on_the_account": len(lines_of(d(), acc["id"])) - 1}

    # The contact history with transcripts and cases, and the signs of a subscriber leaving, are parts of this
    # system kept in files of their own.
    customer_contacts.register(app, ctx)
    customer_leaving.register(app, ctx)

    return app
