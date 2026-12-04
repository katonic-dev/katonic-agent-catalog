"""The hydrocarbons system's monthly production returns to the licensing authority: for each closed month of the Tolland
Deep field, the licence the return is made under and the day it is due; the field's licences with the months each
covers; and the production return rules FPR-1 to FPR-4.

Every date is built from the company date. The right answers in scenarios/hydrocarbons.*.md are written for 2026-11-30,
when the last closed month is October 2026.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_hydrocarbons_deferment import month
from .seed_integrity import add_months

DUE_DAY = 15
METER_TOLERANCE_PERCENT = 0.5

RETURN_RULES = [
    ("FPR-1", "Well lines", "The return gives one line for each well: its allocated oil for the month and its producing days, "
                            "from the closed allocation."),
    ("FPR-2", "Field total", "The field's oil is the fiscal export meter's total for the month. The well lines add up to it "
                             "within 0.5%."),
    ("FPR-3", "Flared gas", "The return gives the month's flared gas from the flare meter, every day of the month read."),
    ("FPR-4", "Licence", "The return is made in the format of the licence in force for the month, and is due on the 15th day "
                         "of the month after. A month before the licence was granted is not returned in its format."),
]


def licences(today: date) -> dict:
    granted = add_months(today.replace(day=1), -3)
    return {"TDL-0412": {"id": "TDL-0412", "field": "Tolland Deep", "granted_from": granted.isoformat(),
                         "expires_on": add_months(granted, 240).isoformat(), "format": "monthly production return, form P1"}}


def returns(today: date) -> dict:
    out = {}
    for back in (1, 2, 3, 4):
        pid, words, first, days = month(today, back)
        due = (add_months(first, 1) + timedelta(days=DUE_DAY - 1)).isoformat()
        out[pid] = {"id": pid, "period": words, "field": "Tolland Deep", "licence": "TDL-0412", "due_on": due}
    return out


def build(today: date) -> dict:
    return {
        "hc_licences": licences(today),
        "hc_returns": returns(today),
        "hc_licence_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in RETURN_RULES},
    }
