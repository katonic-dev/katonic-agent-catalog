"""Seed of the QMS warranty records (Warranty Claim Assessment): the units shipped with their serial numbers, shipping
day, commissioning and component lots, and the warranty claims WCL-9101 to WCL-9105 (WCL-9199 is not held), with the
warranty rules WC-1 to WC-5. The arrival warranty-claim-received adds a claim from WCL-9170.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago, days_between, first_free, long_date

WC_RULES = [
    ("WC-1", "The warranty",
     "A unit is under warranty for two years from the day it shipped, to and including the same day two years later. A "
     "failure on that last day is in warranty; a failure after it is out of warranty."),
    ("WC-2", "The claim in time",
     "A claim is made within 30 days of the failure; exactly 30 days is in time. Later is late."),
    ("WC-3", "Commissioning",
     "The unit's commissioning is recorded, with the day and who commissioned it. Without it, whether the unit was "
     "installed to the manual cannot be told."),
    ("WC-4", "Non-conformances on the build",
     "A non-conformance report on a component lot the unit was built from is linked to the claim. None, and the build has "
     "none."),
    ("WC-5", "The proposal",
     "Out of warranty: out of warranty. Otherwise a late claim: claim made late. Otherwise commissioning that cannot be "
     "told: cannot tell. Otherwise a linked non-conformance: in warranty, with a non-conformance on the build. Otherwise in "
     "warranty. The warranty administrator decides whether the claim is accepted; the assessment accepts or rejects "
     "nothing."),
]
WARRANTY_YEARS = 2
CLAIM_DAYS = 30


def last_day(today: date, ago: int) -> date:
    """The last day of a warranty that ends this many days before the company date. No unit ships on a day whose
    warranty ends on 29 February, so the day before stands in for it."""
    day = today - timedelta(days=ago)
    return day - timedelta(days=1) if (day.month, day.day) == (2, 29) else day


def units(today: date) -> list[dict]:
    def shipped_for(ago):  # shipped the same day the warranty's years before its last day
        end = last_day(today, ago)
        return days_between(end.replace(year=end.year - WARRANTY_YEARS).isoformat(), today.isoformat())

    def u(serial, item, customer, shipped_ago, commissioned_ago, by, lots):
        return {"id": serial, "item_id": item, "customer_id": customer, "shipped_on": d_ago(today, shipped_ago),
                "commissioned_on": d_ago(today, commissioned_ago) if commissioned_ago is not None else None,
                "commissioned_by": by, "component_lots": list(lots)}
    return [
        u("SN-40-25061", "ITM-1001", "CUS-5101", 538, 520, "Marlow Reach Water site team", ["LOT-24990"]),
        u("SN-65-24112", "ITM-1002", "CUS-5102", shipped_for(5), 720, "Tessmoor field service", ["LOT-24760"]),
        u("SN-50-25033", "ITM-1003", "CUS-5104", 600, 590, "Northgate Building Services", []),
        u("SN-40-24111", "ITM-1001", "CUS-5103", shipped_for(12), 735, "Tessmoor field service", ["LOT-24110"]),
        u("SN-40-25092", "ITM-1001", "CUS-5102", 400, None, None, ["LOT-24502"]),
    ]


def claims(today: date) -> list[dict]:
    def ago(day):
        return days_between(day.isoformat(), today.isoformat())

    def c(cid, serial, failed_ago, claimed_ago, words, by="EMP-412"):
        return {"id": cid, "serial": serial, "failed_on": d_ago(today, failed_ago), "claimed_on": d_ago(today, claimed_ago),
                "failure_words": words, "logged_by": by, "status": "open"}
    return [
        c("WCL-9101", "SN-40-25061", 36, 6, "Mechanical seal leaking at the drive end after a dry run alarm."),
        c("WCL-9102", "SN-65-24112", ago(last_day(today, 5)) - 1, 3, "Bearing noise, then the pump seized."),
        c("WCL-9103", "SN-50-25033", 41, 5, "Gate does not close fully; water passing."),
        c("WCL-9104", "SN-40-24111", ago(last_day(today, 12)), 3,
          "Crack found in the pump housing near the discharge flange."),
        c("WCL-9105", "SN-40-25092", 10, 2, "Impeller rubbing; motor tripping on overload."),
    ]


def build_warranty(today: date) -> dict:
    return {
        "qms_wc_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in WC_RULES},
        "qms_units": {x["id"]: x for x in units(today)},
        "qms_warranty_claims": {x["id"]: x for x in claims(today)},
    }


CLAIM_TEMPLATES = [
    ("SN-40-25061", "Seal weeping again at the drive end."),
    ("SN-50-25033", "Handwheel turns but the gate does not move."),
]


def warranty_claim_received(store, n: int):
    """A warranty claim is received: WCL-9170 onward, from the two templates in turn, the failure two days before."""
    today = store.settings.plant_today
    serial, words = CLAIM_TEMPLATES[n % len(CLAIM_TEMPLATES)]
    cid = f"WCL-{first_free(store.data['qms_warranty_claims'], 'WCL-', 9170, passed_over=(9199,))}"
    store.data["qms_warranty_claims"][cid] = {"id": cid, "serial": serial, "failed_on": d_ago(today, 2),
                                              "claimed_on": d_ago(today, 0), "failure_words": words, "logged_by": "EMP-412",
                                              "status": "open"}
    return cid, f"Warranty claim {cid} is received on {long_date(d_ago(today, 0))} for unit {serial}."
