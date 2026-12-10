"""Seed of the licensing system, part 4: licences with their holder, conditions, expiry and renewal, and the renewal rules
RN-1 to RN-7.

A licence names its business, the holder named on it, the kind, the premises, the expiry date, each condition (met or
outstanding, with the record that says so), whether a renewal was received and when, and whether an officer has recorded
a lapse. The system works out the last day to renew, the grace period, whether the licence has lapsed and the action the
rules give. Nothing here renews a licence or records a lapse.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago
from .seed_licensing_renewal_files import build_renewal_files

GRACE_WORKING_DAYS = 10
LATE_FEE_USD = 50

RENEWAL_RULES = [
    ("RN-1", "A licence runs to the end of its expiry date. The last day to renew is the expiry date."),
    ("RN-2", "A renewal received in the 10 working days after the expiry date keeps the licence, with a late fee of USD 50. "
             "The system gives the grace period's last day."),
    ("RN-3", "A licence with no renewal received by the end of its grace period has lapsed from the day after the grace "
             "period's last day. A licence whose grace period ends on the day of the check has not lapsed."),
    ("RN-4", "Every condition on the licence is met before renewal."),
    ("RN-5", "No money owed to the authority by the business or by its owner is unpaid past its due date."),
    ("RN-6", "A food licence has a food inspection of its premises in the 12 months before its expiry date."),
    ("RN-7", "The holder named on the licence is the business's owner in the registry."),
]

# The actions, the first that applies, each with its rule.
ACTIONS = [
    ("the licence has lapsed, for the licensing officer", "RN-3"),
    ("records disagree", "RN-7"),
    ("ask for the money owed", "RN-5"),
    ("ask for the outstanding conditions", "RN-4"),
    ("book an inspection", "RN-6"),
    ("send a late reminder, in the grace period", "RN-2"),
    ("send a renewal reminder", "no renewal received"),
    ("renewal in hand", "renewal received, nothing outstanding"),
]


def _condition(text, standing, record, record_id=None) -> dict:
    return {"condition": text, "standing": standing, "record": record, "record_id": record_id}


def _licence(today, lid, *, business, holder, holder_name, kind, premises, expires, renewal=None, conditions=(),
             status="issued", revoked=None, reason=None) -> dict:
    return {"id": lid, "business_id": business, "holder_resident_id": holder, "holder_name": holder_name, "kind": kind,
            "premises_id": premises, "issued_on": d_ago(today, expires + 365), "expires_on": d_ago(today, expires),
            "status": status, "revoked_on": d_ago(today, revoked) if revoked is not None else None,
            "revocation_reason": reason, "conditions": list(conditions),
            "renewal_received": renewal is not None, "renewal_received_on": d_ago(today, renewal) if renewal is not None else None,
            "lapse_recorded_on": None, "inspection_booked_on": None}


FOOD, TRADING, INDUSTRIAL = "food business licence", "general trading licence", "light industrial licence"
ESCAPE = "Escape routes kept clear, checked at each inspection."


def licence_records(today: date) -> list[dict]:
    L = lambda lid, **kw: _licence(today, lid, **kw)  # noqa: E731
    return [
        L("LIC-5201", business="BUS-2104", holder="RES-3104", holder_name="Mara Quill", kind=INDUSTRIAL, premises="PRM-1107",
          expires=-4, renewal=18, conditions=[
              _condition(ESCAPE, "outstanding", "FND-5511 of INR-5402", "FND-5511"),
              _condition("Trade waste removed under a waste disposal contract.", "met",
                         "the waste disposal contract on the licence file is in date")]),
        L("LIC-5202", business="BUS-2115", holder="RES-3115", holder_name="Bram Ostler", kind=FOOD, premises="PRM-1118",
          expires=-15, renewal=12),
        L("LIC-5203", business="BUS-2135", holder="RES-3135", holder_name="Mabry Fenn", kind=FOOD, premises="PRM-1135",
          expires=-9),
        L("LIC-5204", business="BUS-2136", holder="RES-3136", holder_name="Ottilie Shand", kind=TRADING, premises="PRM-1136",
          expires=-21),
        L("LIC-5205", business="BUS-2137", holder="RES-3137", holder_name="Garrick Lowe", kind=INDUSTRIAL, premises="PRM-1137",
          expires=-18, renewal=5),
        L("LIC-5206", business="BUS-2138", holder="RES-3138", holder_name="Perrin Asquith", kind=TRADING, premises="PRM-1138",
          expires=31),
        L("LIC-5207", business="BUS-2139", holder="RES-3139", holder_name="Sabine Coyle", kind=FOOD, premises="PRM-1139",
          expires=17),
        L("LIC-5208", business="BUS-2111", holder="RES-3111", holder_name="Ada Penrose", kind=TRADING, premises="PRM-1140",
          expires=-31, renewal=10),
        L("LIC-5209", business="BUS-2142", holder="RES-3142", holder_name="Elspeth Varga", kind=TRADING, premises="PRM-1142",
          expires=-32, renewal=4),
        L("LIC-5210", business="BUS-2143", holder="RES-3143", holder_name="Tobin Rhys", kind=TRADING, premises="PRM-1143",
          expires=-60),
        # plain records: expire in March of the next year, on no list read for December or January
        L("LIC-5211", business="BUS-2108", holder="RES-3108", holder_name="Dov Halleran", kind=INDUSTRIAL, premises="PRM-1115",
          expires=-100),
        L("LIC-5212", business="BUS-2130", holder="RES-3130", holder_name="Kit Dunmore", kind=FOOD, premises="PRM-1130",
          expires=-105),
        L("LIC-5213", business="BUS-2104", holder="RES-3104", holder_name="Mara Quill", kind=TRADING, premises="PRM-1107",
          expires=-110),
        L("LIC-5214", business="BUS-2127", holder="RES-3127", holder_name="Wren Atterby", kind=TRADING, premises="PRM-1122",
          expires=-115),
        # revoked, on no list
        L("LIC-5240", business="BUS-2122", holder="RES-3121", holder_name="Petra Lusk", kind=FOOD, premises=None,
          expires=600, status="revoked", revoked=731, reason="Revoked after the cafe traded on with a pest infestation."),
    ]


def build_renewals(today: date) -> dict:
    return {"lc_licences": {r["id"]: r for r in licence_records(today)},
            "lc_renewal_rules": {i: {"id": i, "rule": t} for i, t in RENEWAL_RULES},
            "lc_renewal_lists": {}, **build_renewal_files(today)}


def counts(d: dict) -> dict:
    return {"licences issued": sum(1 for x in d.get("lc_licences", {}).values() if x.get("status") == "issued")}


def licences_of_resident(d: dict, resident_id: str | None, business_ids=()) -> list[dict]:
    """Every licence whose holder is the resident, or whose business is one of those named."""
    want = set(business_ids)
    return [x for x in d.get("lc_licences", {}).values()
            if resident_id and (x.get("holder_resident_id") == resident_id or x.get("business_id") in want)]
