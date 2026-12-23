"""Seed data, customer records: one record for each person who holds a policy, with how to reach them and what they agreed to.

A customer record joins nothing by itself: the customers system reads the policies, claims, billing accounts and complaints
of the other systems at the time it is asked. Every person is simulated.
"""

from __future__ import annotations

from datetime import date

from .seed_data_services import YEARS_OF_BIRTH
from .seed_policy import d_ago

BORN = {**YEARS_OF_BIRTH, "Aldous Pennicott": 1945}

CONTACTS = [
    ("Henrietta Quillby", 30, "telephone", "inbound", "Asked why a premium was collected twice. Told that a complaint was opened."),
    ("Henrietta Quillby", 9, "telephone", "inbound", "Said she had lost her job and asked for more time to pay. No promise was made."),
    ("Aldous Pennicott", 3, "telephone", "outbound", "Called about the fire. He asked that every call go to his daughter, Maud Pennicott, first."),
    ("Barnaby Quenell", 2, "email", "inbound", "Asked which of his two homes the claim for the burst pipe was opened on."),
    ("Ludovic Harrowell", 5, "telephone", "inbound", "Said he has paid what he owed and asked for his policy back."),
    ("Yvaine Corrimond", 4, "email", "outbound", "Told that her payment was returned by the bank."),
]


def _since(first_policy_start: str, insured_by: str | None) -> str:
    """The day a person became a customer: the start of the first policy held and, where a claim on an earlier policy that
    has ended says the person was insured before that, the same day of the year as many whole years back as it takes."""
    since = date.fromisoformat(first_policy_start)
    while insured_by and since.isoformat() > insured_by:
        since = since.replace(year=since.year - 1, day=min(since.day, 28) if since.month == 2 else since.day)
    return since.isoformat()


def build_customers(today: date, policies: dict, known: dict | None = None) -> dict:
    """known: what another system already holds about a person, by (name, address): the year of birth, the telephone
    number and insured_by, the date of a loss on an earlier policy. A holder found there gets those in the customer
    record, so the two records never differ."""
    customers, by_name, known = {}, {}, known or {}
    # In the order the policy system lists them, so a policy added at the end of the list never renumbers a customer.
    for policy in policies.values():
        name = policy["holder"]
        if name in by_name:
            continue
        n = len(customers)
        cid = f"CUS-{6001 + n}"
        first, last = name.split()[0].lower(), name.split()[-1].lower()
        by_name[name] = cid
        on_record = dict(known.get((name, policy["address"]), {}))
        since = _since(policy["period_start"], on_record.pop("insured_by", None))
        customers[cid] = {
            "customer_id": cid, "name": name, "address": policy["address"],
            "year_of_birth": BORN.get(name, 1952 + (n * 7) % 45),
            "email": f"{first}.{last}@mail.example", "telephone": f"+00 555 01{n:02d}",
            **on_record,
            "preferred_contact": ["email", "telephone", "post"][n % 3],
            "consents": {"paperless_documents": n % 4 != 0, "marketing": n % 5 == 0,
                         "recorded_on": max(d_ago(today, 200 + 13 * (n % 17)), since)},   # never before the person was a customer
            "customer_since": since, "contacts": [], "note_drafts": []}
    customers[by_name["Aldous Pennicott"]].update(preferred_contact="telephone")
    customers[by_name["Aldous Pennicott"]]["consents"]["paperless_documents"] = False
    customers[by_name["Teodor Brackwell"]]["consents"]["paperless_documents"] = True
    for name, ago, channel, direction, text in CONTACTS:
        rec = customers[by_name[name]]
        rec["contacts"].append({"contact_id": f"{rec['customer_id']}-C{len(rec['contacts']) + 1}", "on": d_ago(today, ago),
                                "channel": channel, "direction": direction, "text": text})
    return customers
