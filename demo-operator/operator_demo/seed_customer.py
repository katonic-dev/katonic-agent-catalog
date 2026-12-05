"""Seed data for the customer system: customers, accounts and lines.

The customer system holds the people. Each area that needs people for its cases gives them here, through a
function customer_records(today) in its own seed file, built with the three makers below. So a person is
written once, beside the case they belong to, and every system reads the same record.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date, whole_months_between

VULNERABLE_PROCEDURE = "the operator's procedure for vulnerable customers"
VULNERABLE_ROLE = "care team leader"


def customer(cid: str, name: str, *, kind: str = "person", date_of_birth: str | None = None, document_kind: str | None = "identity card",
             document_number: str | None = None, marketing_contact: bool = True, recorded_as_vulnerable_on: str | None = None,
             recorded_as_vulnerable_by: str = VULNERABLE_ROLE) -> dict:
    """One customer. kind is person or business. A business has no date of birth and its document is its registration.
    recorded_as_vulnerable_on is the date care staff recorded the customer as vulnerable, by the operator's own procedure,
    or None. The marker holds that date and the role of the person who recorded it, and no reason: no health, money or
    family detail is kept with it."""
    on = recorded_as_vulnerable_on
    return {"id": cid, "name": name, "kind": kind, "status": "active", "date_of_birth": date_of_birth,
            "identity_document": {"kind": document_kind, "number": document_number} if document_number else None,
            "marketing_contact": marketing_contact,
            "vulnerable": {"recorded_as_vulnerable": bool(on), "recorded_on": on, "recorded_by_role": recorded_as_vulnerable_by if on else None}}


def vulnerable_marker(cus: dict) -> dict:
    """The marker as every read gives it: whether the customer is recorded as vulnerable, the date it was recorded, the role
    of the person who recorded it, and a sentence. It carries no reason. A record with no marker reads as not recorded."""
    held = cus.get("vulnerable") or {}
    on, role = held.get("recorded_on"), held.get("recorded_by_role")
    if held.get("recorded_as_vulnerable") and on:
        sentence = (f"The customer record of {cus['id']} says the customer is recorded as vulnerable, recorded on {long_date(on)} "
                    f"by the {role}.")
        return {"recorded_as_vulnerable": True, "recorded_on": on, "recorded_by_role": role, "sentence": sentence}
    return {"recorded_as_vulnerable": False, "recorded_on": None, "recorded_by_role": None,
            "sentence": f"The customer record of {cus['id']} does not record the customer as vulnerable."}


def is_vulnerable(cus: dict | None) -> bool:
    return bool(((cus or {}).get("vulnerable") or {}).get("recorded_as_vulnerable"))


def account(aid: str, customer_id: str, *, opened: str, service_address: str, contact_number: str, kind: str = "consumer",
            billing_address: str | None = None, security_answer_set: bool = True, authorised_people: list | None = None,
            notes: list | None = None, changes: list | None = None, number_block: dict | None = None,
            bill_day: int = 20, unpaid_balance: float = 0.0) -> dict:
    """One account. notes are {author_role, date, text}. changes are {what, channel, date, changed_from, changed_to}.
    authorised_people are {name, relation}. number_block is {first, last, purpose} for a business's own block of numbers.
    bill_day is the day of the month the bill cycle closes. unpaid_balance is in USD. The tenure in months is worked out
    from the date opened when the data is built."""
    return {"id": aid, "customer_id": customer_id, "kind": kind, "status": "active", "opened": opened,
            "bill_day": bill_day, "unpaid_balance": unpaid_balance, "tenure_months": None,
            "service_address": service_address, "billing_address": billing_address or service_address,
            "contact_number": contact_number, "security_answer_set": security_answer_set,
            "authorised_people": list(authorised_people or []), "notes": list(notes or []), "changes": list(changes or []),
            "number_block": number_block}


def line(lid: str, account_id: str, number: str, *, opened: str, kind: str = "mobile postpaid", plan_name: str = "Larkstone Everyday",
         sim_id: str | None = None, sim_last_changed: str | None = None, opened_with_document_number: str | None = None,
         opened_at_address: str | None = None, status: str = "active", plan_id: str | None = None,
         add_ons: list | None = None, minimum_term_ends: str | None = None, status_history: list | None = None) -> dict:
    """One line. opened_with is the line-opening record: the identity document number and the service address given when
    the line was opened, which may differ from what the account holds. sim.last_changed is a date and a time.
    plan_id is the catalogue's id of the plan (PLN-..) and add_ons the catalogue's ids of the add-ons the line holds.
    minimum_term_ends is a date, or None where no term runs. status_history is a list of
    {status, from, to, reason}: to is None for the status the line has now."""
    return {"id": lid, "account_id": account_id, "number": number, "kind": kind, "plan_id": plan_id, "plan_name": plan_name,
            "add_ons": list(add_ons or []), "minimum_term_ends": minimum_term_ends, "status": status,
            "status_history": list(status_history or []), "opened": opened,
            "opened_with": {"identity_document_number": opened_with_document_number, "service_address": opened_at_address},
            "sim": {"id": sim_id or f"LKS-SIM-{lid[4:]}", "last_changed": sim_last_changed}}


def contact(cid: str, account_id: str, *, date: str, channel: str, note: str, line_id: str | None = None,
            author_role: str = "care agent", about: str = "") -> dict:
    """One contact with a customer (in the words of TMF683, a party interaction): a call, a chat, a shop visit, a letter or
    an email. date is a date. note is what the member of staff wrote, as text. about is a few words on the matter."""
    return {"id": cid, "account_id": account_id, "line_id": line_id, "date": date, "channel": channel, "status": "completed",
            "author_role": author_role, "about": about, "note": note}


def _contributors():
    from . import (seed_billing, seed_business, seed_care, seed_compliance_privacy, seed_customer_contacts, seed_customer_leaving,
                   seed_fraud_patterns, seed_fraud_scams, seed_fraud_swaps, seed_orders)
    return [seed_fraud_patterns.customer_records, seed_fraud_swaps.customer_records, seed_fraud_scams.customer_records,
            seed_care.customer_records, seed_customer_contacts.customer_records, seed_customer_leaving.customer_records,
            seed_billing.customer_records, seed_orders.customer_records, seed_business.customer_records,
            seed_compliance_privacy.customer_records]


def _own(today: date) -> dict:
    """Two plain customers of the operator's own, so that the system is never empty and a search has something to miss."""
    return {
        "customers": [customer("CUS-1190", "Hollis Brightwater", date_of_birth="1979-04-02", document_number="MID-440-218-77"),
                      customer("CUS-1191", "Petra Lindqvist-Shaw", date_of_birth="1991-10-19", document_number="MID-518-903-12")],
        "accounts": [account("ACC-1190", "CUS-1190", opened=d_ago(today, 1400), service_address="3 Weavers Yard, Port Ilvane, Meridia",
                             contact_number="+999 555 1190"),
                     account("ACC-1191", "CUS-1191", opened=d_ago(today, 610), service_address="27 Kiln Street, Tallowby, Meridia",
                             contact_number="+999 555 1191")],
        "lines": [line("LIN-1290", "ACC-1190", "+999 555 1190", opened=d_ago(today, 1400), sim_last_changed=f"{d_ago(today, 1400)}T10:00"),
                  line("LIN-1291", "ACC-1191", "+999 555 1191", opened=d_ago(today, 610), sim_last_changed=f"{d_ago(today, 610)}T15:30")],
    }


def build_people(today: date) -> dict:
    """Customers, accounts, lines and contacts, from every area that gives them. The same records for every system."""
    customers, accounts, lines, contacts = {}, {}, {}, {}
    for part in [_own(today)] + [give(today) for give in _contributors()]:
        for target, key in ((customers, "customers"), (accounts, "accounts"), (lines, "lines"), (contacts, "contacts")):
            for record in part.get(key, []):
                if record["id"] in target:
                    raise ValueError(f"{record['id']} is given twice to the customer system")
                target[record["id"]] = record
    for acc in accounts.values():
        if acc["customer_id"] not in customers:
            raise ValueError(f"{acc['id']} names the customer {acc['customer_id']}, which nobody gave")
    numbers: dict = {}
    for ln in lines.values():
        if ln["account_id"] not in accounts:
            raise ValueError(f"{ln['id']} names the account {ln['account_id']}, which nobody gave")
        if ln["number"] in numbers:
            raise ValueError(f"{ln['id']} and {numbers[ln['number']]} hold the same number {ln['number']}")
        numbers[ln["number"]] = ln["id"]
    for con in contacts.values():
        if con["account_id"] not in accounts:
            raise ValueError(f"{con['id']} names the account {con['account_id']}, which nobody gave")
        if con["line_id"] and con["line_id"] not in lines:
            raise ValueError(f"{con['id']} names the line {con['line_id']}, which nobody gave")
    for acc in accounts.values():
        acc["tenure_months"] = whole_months_between(acc["opened"], today.isoformat())
    for cus in customers.values():
        cus["vulnerable"] = vulnerable_marker(cus)
    return {"cu_customers": dict(sorted(customers.items())), "cu_accounts": dict(sorted(accounts.items())),
            "cu_lines": dict(sorted(lines.items())), "cu_contacts": dict(sorted(contacts.items()))}


def build_customer(today: date) -> dict:
    from . import seed_customer_contacts, seed_customer_leaving
    data = build_people(today)
    for part in (seed_customer_contacts, seed_customer_leaving):
        made = part.build_part(today, data)
        clash = set(made) & set(data)
        if clash:
            raise ValueError(f"Two parts of the customer system use the same record set name: {sorted(clash)}")
        data.update(made)
    return data


def counts(d: dict) -> dict:
    from . import seed_customer_contacts, seed_customer_leaving
    out = {"customers": len(d.get("cu_customers", {})), "accounts": len(d.get("cu_accounts", {})), "lines": len(d.get("cu_lines", {})),
           "contacts": len(d.get("cu_contacts", {}))}
    out.update(seed_customer_contacts.counts(d))
    out.update(seed_customer_leaving.counts(d))
    return out


# ------------------------------------------------------------------ whole records, for every system

def lines_of(d: dict, account_id: str) -> list[dict]:
    return [ln for ln in d["cu_lines"].values() if ln["account_id"] == account_id]


def account_whole(d: dict, account_id: str) -> dict | None:
    """One account with its customer and every line whole, as get_account gives it. None when the system does not hold it."""
    acc = d["cu_accounts"].get(account_id)
    if acc is None:
        return None
    lines = lines_of(d, account_id)
    cus = d["cu_customers"][acc["customer_id"]]
    return {**acc, "customer": {**cus, "vulnerable": vulnerable_marker(cus)}, "lines": lines, "line_count": len(lines)}


def contacts_of(d: dict, account_id: str, since: str | None = None) -> list[dict]:
    """The contacts of one account, oldest first. since is a date: contacts on or after it. None for all of them."""
    found = [c for c in d.get("cu_contacts", {}).values() if c["account_id"] == account_id and (since is None or c["date"] >= since)]
    return sorted(found, key=lambda c: (c["date"], c["id"]))


# Every consumer account has one sign-in: the address a customer signs in with, at a reserved example domain. A business
# account has none. A read for a customer's own use takes the sign-in from the identity the platform forwards.
SIGN_IN_DOMAIN = "customers.larkstone.example"


def sign_in_of(acc: dict) -> str | None:
    """The sign-in of a consumer account, for example acc-1140@customers.larkstone.example. None for a business account."""
    return f"{acc['id'].lower()}@{SIGN_IN_DOMAIN}" if acc.get("kind") == "consumer" else None


def account_of_sign_in(d: dict, sign_in: str, more: dict | None = None) -> str | None:
    """The id of the account a sign-in belongs to, compared without regard to capital letters or spaces at the ends. more
    maps further sign-ins to accounts (the operator's setting OPERATOR_CUSTOMER_SIGN_INS) and is read first. None where
    the sign-in is no customer's, or names an account the customer system does not hold."""
    want = sign_in.strip().lower()
    if not want:
        return None
    accounts = d.get("cu_accounts", {})
    named = (more or {}).get(want)
    if named is not None:
        return named if named in accounts else None
    return next((acc["id"] for acc in accounts.values() if sign_in_of(acc) == want), None)


def line_by_number(d: dict, number: str) -> dict | None:
    """The line that holds a phone number, compared without spaces. None when no Larkstone line holds it."""
    want = "".join(number.split())
    for ln in d["cu_lines"].values():
        if "".join(ln["number"].split()) == want:
            return ln
    return None


def __getattr__(name):
    """The arrivals of the customer system are those of its parts."""
    if name == "EVENTS":
        from . import seed_customer_contacts, seed_customer_leaving
        return {**getattr(seed_customer_contacts, "EVENTS", {}), **getattr(seed_customer_leaving, "EVENTS", {})}
    raise AttributeError(name)
