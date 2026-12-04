"""Seed of the sampling part of the internal audit system: the sampling rules RX-SS-1 to RX-SS-6, and the sampling
requests RXSS-9601 to RXSS-9605, each for an audit area, with the whole population of the test and the set rules to
run over it.

Before a test the auditor takes the whole population (every payment, change or write-off of the period), runs the set
rules over every item and decides the sample. Audit Sample Selection Proposal reads one request with every set rule
run. The auditor sets the sample; nothing here selects it.
"""

from __future__ import annotations

import random
from datetime import date

RULES = [
    ("RX-SS-1", "Method by size", "A population of fewer than 60 items is tested in full. From 60 to 250 items, 25 items "
     "are picked at random. Over 250 items, 40 items are picked at an even interval."),
    ("RX-SS-2", "Over the threshold", "Every item at or over the request's threshold is an exception, tested in full."),
    ("RX-SS-3", "Same person", "Every item keyed and approved by the same person is an exception, tested in full."),
    ("RX-SS-4", "No approval", "Every item with no approver on record is an exception, tested in full."),
    ("RX-SS-5", "Repeated", "Every item with the same payee and amount as another item is an exception, tested in full."),
    ("RX-SS-6", "The auditor sets the sample", "The proposal counts and lists. The auditor sets the method and the sample, "
     "and exceptions are taken out of the population the sample is drawn from."),
]
TESTS = {"RX-SS-2": "over the threshold", "RX-SS-3": "same person", "RX-SS-4": "no approval", "RX-SS-5": "repeated"}
PEOPLE = ["EMP-3003", "EMP-3006", "EMP-3010", "EMP-3012", "EMP-3017"]
PAYEES = ["RXV-1", "RXV-2", "RXV-3", "RXV-4", "RXV-5", "RXV-6"]

# request, area, what the population is, size, threshold (USD), set rules run, planted exceptions:
# (item number, field, value)
REQUESTS = [
    ("RXSS-9601", "RXA-1", "Supplier payments of the quarter", 300, 50000, ["RX-SS-2", "RX-SS-3", "RX-SS-4", "RX-SS-5"],
     [(17, "amount", 62500), (128, "amount", 50000), (233, "amount", 81200), (91, "same", None), (145, "repeat", 44)]),
    ("RXSS-9602", "RXA-2", "Payroll changes of the half year", 120, None, ["RX-SS-3", "RX-SS-4"],
     [(8, "same", None), (63, "same", None), (102, "approver", None)]),
    ("RXSS-9603", "RXA-6", "Credit notes of the quarter", 40, 10000, ["RX-SS-2", "RX-SS-3"], []),
    ("RXSS-9604", "RXA-3", "Stock write-offs of the half year", 80, 5000, ["RX-SS-2", "RX-SS-4"],
     [(22, "amount", 7400), (71, "amount", 5000)]),
    ("RXSS-9605", "RXA-7", "Treasury payments of the quarter", 251, 250000, ["RX-SS-2", "RX-SS-5"],
     [(150, "repeat", 12)]),
]
STATUS = "awaiting the auditor"
ARRIVALS = [0, 2]


def population(number: int, size: int, threshold, planted) -> list:
    """Every item of the population, built the same way each time, with the planted exceptions put in."""
    rng = random.Random(number)
    top = (threshold or 40000) - 1
    items = []
    for n in range(1, size + 1):
        keyed = PEOPLE[rng.randrange(len(PEOPLE))]
        approver = PEOPLE[(PEOPLE.index(keyed) + 1 + rng.randrange(len(PEOPLE) - 1)) % len(PEOPLE)]
        items.append({"item": f"T{n:03d}", "amount": min(top, 200 + 37 * n + rng.randrange(30)),
                      "payee_id": PAYEES[n % len(PAYEES)], "keyed_by": keyed, "approved_by": approver})
    for n, field, value in planted:
        it = items[n - 1]
        if field == "amount":
            it["amount"] = value
        elif field == "same":
            it["approved_by"] = it["keyed_by"]
        elif field == "approver":
            it["approved_by"] = None
        elif field == "repeat":
            other = items[value - 1]
            it["payee_id"], it["amount"] = other["payee_id"], other["amount"]
    return items


def request_record(rid, area, what, size, threshold, tests, planted, built_from=None) -> dict:
    seed = int((built_from or rid).split("-")[1])
    return {"id": rid, "area_id": area, "population_title": what, "threshold_usd": threshold, "set_rules": list(tests),
            "items": population(seed, size, threshold, planted), "status": STATUS}


def build(today: date) -> dict:
    return {
        "au_sampling_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "au_sampling_requests": {r[0]: request_record(*r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"sampling requests": len(d.get("au_sampling_requests", {}))}


def _arrive(store, n: int):
    """A new sampling request: one on file, opened again."""
    row = REQUESTS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXSS-{9901 + n}"
    store.data["au_sampling_requests"][rid] = request_record(rid, *row[1:], built_from=row[0])
    return rid, f"The auditor opened a sampling request for {row[2].lower()}, in {rid}. It awaits the auditor."


EVENTS = {"sampling-request": _arrive}
