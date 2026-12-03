"""Seed of the customs system's hold accounts (Customs Hold Summary): for a customer, each shipment customs held, the reason
customs recorded, the day it was placed and the day it was released, if it was. The rules HS-1 to HS-6 and the customs list of
reasons. CSA-6401 to CSA-6405 are the cases; CSA-6499 is never held.

Every date is counted back from the operator date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago
from .seed_registry import container_number

CUSTOMER_SERVICE = "the customer service officer"
AGED_DAYS = 10
REASONS = ("documents missing", "examination", "duty and tax unpaid", "permit needed")

HOLD_RULES = [
    ("HS-1", "The summary lists the holds open on the operator date. A hold released is shown as released and is not open."),
    ("HS-2", "A hold's age is the days from the day it was placed to the operator date."),
    ("HS-3", "Holds are grouped by the reason customs recorded, among the reasons on the customs list: " + ", ".join(REASONS)
             + "."),
    ("HS-4", f"A hold open more than {AGED_DAYS} days is aged and is raised with the customer first. Exactly {AGED_DAYS} days "
             "is not aged."),
    ("HS-5", "A hold with no reason recorded cannot be grouped: the records give no answer."),
    ("HS-6", "A reason not on the customs list: the rules hold nothing for it."),
]


def _hold(t, serial, entry, reason, placed_ago, released_ago=None, detail=None):
    return {"container": container_number("ILVU", serial), "entry": entry, "reason": reason, "detail": detail,
            "placed_on": d_ago(t, placed_ago), "released_on": d_ago(t, released_ago) if released_ago is not None else None}


def hold_accounts(t: date) -> dict:
    out = [
        ("CSA-6401", "PTY-1150", [_hold(t, "640101", "E-2611-0411", "documents missing", 9, 6, "the certificate of origin"),
                                  _hold(t, "640112", "E-2611-0419", "examination", 5, 3)]),
        ("CSA-6402", "PTY-1151", [_hold(t, "640123", "E-2611-0420", "documents missing", 10, None, "the packing list"),
                                  _hold(t, "640134", "E-2611-0433", "examination", 4),
                                  _hold(t, "640145", "E-2611-0434", "examination", 2),
                                  _hold(t, "640156", "E-2611-0402", "duty and tax unpaid", 8, 7)]),
        ("CSA-6403", "PTY-1152", [_hold(t, "640167", "E-2611-0398", "permit needed", 14, None, "the import permit for floor tiles"),
                                  _hold(t, "640178", "E-2611-0440", "duty and tax unpaid", 3)]),
        ("CSA-6404", "PTY-1153", [_hold(t, "640189", "E-2611-0444", None, 6),
                                  _hold(t, "640190", "E-2611-0445", "examination", 2)]),
        ("CSA-6405", "PTY-1154", [_hold(t, "640200", "E-2611-0450", "held for the port health office", 5),
                                  _hold(t, "640211", "E-2611-0451", "documents missing", 1, None, "the commercial invoice")]),
    ]
    return {sid: {"id": sid, "customer_id": party, "state": "open", "holds": holds} for sid, party, holds in out}


def build_holds(t: date) -> dict:
    return {"cu_hold_accounts": hold_accounts(t),
            "cu_hold_rules": {rid: {"id": rid, "text": text} for rid, text in HOLD_RULES}}
