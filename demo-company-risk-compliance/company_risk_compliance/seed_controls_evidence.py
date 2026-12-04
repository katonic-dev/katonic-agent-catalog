"""Seed of the evidence request part of the control testing system: the evidence request rules RX-ER-1 to RX-ER-4,
the test calendar RXT-89 and RXT-101 to RXT-109, the evidence store RXE-1 to RXE-10, and the evidence rounds RXQ-1101
to RXQ-1105.

The test calendar lists each test of a control: the period it covers, the tester, and the evidence items its test
script asks the control's owner for, with the day they are due. An evidence round is the control tester's set of
requests to the owners of the controls due for testing. The evidence store holds each file an owner gave, with the test
it was given for and the day it arrived. Control Evidence Request Tracker reads one round with every test measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-ER-1", "What the test asks for", "Each control due for testing in the round is asked for the evidence items its "
     "test script lists, by the day the round gives."),
    ("RX-ER-2", "Arrived", "An item has arrived when the evidence store holds a file for it, given for this test. A file "
     "given for another test, even of the same control, does not count."),
    ("RX-ER-3", "The due date", "An item that has not arrived is overdue from the day after its due date. An item due on "
     "the day of the review is not yet overdue."),
    ("RX-ER-4", "The tester accepts", "Arrival is not acceptance: the control tester accepts or queries each file. A "
     "reminder is a draft until the control tester sends it."),
]
TESTER = "EMP-3687"
PERIOD_FROM, PERIOD_TO = 152, 61      # the period tested, days before the company date
EARLIER_FROM, EARLIER_TO = 243, 153   # the period of the test before it

# test, control, the evidence items its test script lists, due days before the company date (negative: ahead),
# the earlier period (True) or the period tested
TESTS = [
    ("RXT-89", "RXC-9", ["the restore test report"], 75, True),
    ("RXT-101", "RXC-1", ["the listing of the invoices paid in the period", "the match exceptions report"], 3, False),
    ("RXT-102", "RXC-4", ["the bank statements of the three months", "the signed reconciliations of the three months"], 3,
     False),
    ("RXT-103", "RXC-5", ["the list of journals over the limit", "the approvals of the journals sampled"], 5, False),
    ("RXT-104", "RXC-2", ["the log of bank detail changes", "the call-back records"], 0, False),
    ("RXT-105", "RXC-8", ["the forklift licence register", "the monthly check sign-off sheets"], -4, False),
    ("RXT-106", "RXC-12", [], -4, False),
    ("RXT-107", "RXC-7", ["the final inspection records of the batches sampled"], -4, False),
    ("RXT-108", "RXC-3", ["the access review sign-off", "the list of changes made after the review"], 2, False),
    ("RXT-109", "RXC-9", ["the restore test report"], 2, False),
]

# file, test, item, the file's name, arrived days before the company date, given by
FILES = [
    ("RXE-1", "RXT-101", "the listing of the invoices paid in the period", "invoices-paid-listing.xlsx", 6, "EMP-3004"),
    ("RXE-2", "RXT-101", "the match exceptions report", "match-exceptions.pdf", 3, "EMP-3003"),
    ("RXE-3", "RXT-102", "the bank statements of the three months", "bank-statements.pdf", 9, "EMP-3011"),
    ("RXE-4", "RXT-102", "the signed reconciliations of the three months", "bank-reconciliations-signed.pdf", 5,
     "EMP-3152"),
    ("RXE-5", "RXT-103", "the list of journals over the limit", "journals-over-limit.xlsx", 10, "EMP-3011"),
    ("RXE-6", "RXT-105", "the forklift licence register", "forklift-licence-register.xlsx", 2, "EMP-3034"),
    ("RXE-7", "RXT-107", "the final inspection records of the batches sampled", "final-inspection-records.pdf", 1,
     "EMP-3029"),
    ("RXE-8", "RXT-108", "the access review sign-off", "access-review-signoff.pdf", 12, "EMP-3018"),
    ("RXE-9", "RXT-108", "the list of changes made after the review", "access-changes-after-review.xlsx", 0, "EMP-3019"),
    ("RXE-10", "RXT-89", "the restore test report", "restore-test-report.pdf", 70, "EMP-3018"),
]

# round, requested days before the company date, the tests of the round
ROUNDS = [
    ("RXQ-1101", 14, ["RXT-101", "RXT-102"]),
    ("RXQ-1102", 16, ["RXT-103", "RXT-104"]),
    ("RXQ-1103", 10, ["RXT-105", "RXT-107"]),
    ("RXQ-1104", 15, ["RXT-106", "RXT-108"]),
    ("RXQ-1105", 12, ["RXT-109"]),
]
STATUS = "awaiting the control tester"
ARRIVALS = [2, 0]


def test_record(today: date, tid, control, items, due, earlier) -> dict:
    first, last = (EARLIER_FROM, EARLIER_TO) if earlier else (PERIOD_FROM, PERIOD_TO)
    return {"id": tid, "control_id": control, "tester_id": TESTER, "period_from": d_ago(today, first),
            "period_to": d_ago(today, last), "items": list(items), "evidence_due_on": d_ago(today, due)}


def round_record(today: date, rid: str, requested: int, tests: list) -> dict:
    return {"id": rid, "tester_id": TESTER, "requested_on": d_ago(today, requested), "tests": list(tests),
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "ct_evidence_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ct_test_calendar": {t[0]: test_record(today, *t) for t in TESTS},
        "ct_evidence_store": {i: {"id": i, "test_id": test, "item": item, "file": name, "arrived_on": d_ago(today, ago),
                                  "given_by": who} for i, test, item, name, ago, who in FILES},
        "ct_evidence_rounds": {r[0]: round_record(today, *r) for r in ROUNDS},
    }


def counts(d: dict) -> dict:
    return {"evidence rounds": len(d.get("ct_evidence_rounds", {}))}


def _arrive(store, n: int):
    """A new evidence round: the tests of one of the rounds on file, asked for again."""
    _, _, tests = ROUNDS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXQ-{1901 + n}"
    store.data["ct_evidence_rounds"][rid] = round_record(store.settings.company_today, rid, 0, tests)
    return rid, f"An evidence round, {rid}, was opened for the controls due for testing. It awaits the control tester."


EVENTS = {"evidence-round": _arrive}
