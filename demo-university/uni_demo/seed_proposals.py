"""Seed of the research proposals part of the finance system: the costing rules RPR-1 to RPR-4, the staff hourly rates
and the grant proposals RPP-7701 to RPP-7705, each with its budget lines as the applicant costed them.

A proposal holds the lines as entered. The system costs every line to the rules and gives the difference; nothing here
is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

OVERHEAD = 0.46  # indirect costs, as a share of the staff costs
ELIGIBLE = ("staff", "equipment", "travel", "consumables", "indirect costs")
EXCLUDED = ("hospitality",)

RULES = [
    ("RPR-1", "Staff costs", "A staff line is the member of staff's hourly rate in the rates the finance system holds, "
     "times the hours, to the cent."),
    ("RPR-2", "Indirect costs", "The indirect costs line is 46% of the staff costs as costed under RPR-1, to the cent."),
    ("RPR-3", "Eligible costs", "Every line is of a category the funder allows: staff, equipment, travel, consumables "
     "and indirect costs. Hospitality is excluded."),
    ("RPR-4", "Rates held", "A staff line whose member of staff has no rate held cannot be costed, and nor can the "
     "indirect costs that rest on it."),
]

RATES = {"STF-431": 52.00, "STF-433": 61.40, "STF-436": 48.50, "STF-437": 47.25, "STF-438": 55.10}

# id, title, funder, principal investigator, lines (id, category, staff, hours, amount entered, words)
PROPOSALS = [
    ("RPP-7701", "Corrosion sensing in reinforced concrete", "Meridia Research Council", "STF-431", [
        ("L1", "staff", "STF-431", 500, 26000.00, "principal investigator"),
        ("L2", "consumables", None, None, 3000.00, "sensor parts"),
        ("L3", "indirect costs", None, None, 11960.00, "overhead"),
    ]),
    ("RPP-7702", "Rainfall records of upland farms", "Halden Foundation", "STF-436", [
        ("L1", "staff", "STF-436", 300, 14000.00, "principal investigator"),
        ("L2", "travel", None, None, 2400.00, "site visits"),
        ("L3", "indirect costs", None, None, 6440.00, "overhead"),
    ]),
    ("RPP-7703", "Bridge bearings under freeze and thaw", "Meridia Research Council", "STF-433", [
        ("L1", "staff", "STF-433", 200, 12280.00, "principal investigator"),
        ("L2", "hospitality", None, None, 1200.00, "workshop dinner"),
        ("L3", "travel", None, None, 1800.00, "conference"),
        ("L4", "indirect costs", None, None, 5648.80, "overhead"),
    ]),
    ("RPP-7704", "Traffic noise near schools", "Halden Foundation", "STF-437", [
        ("L1", "staff", "STF-437", 400, 18900.00, "principal investigator"),
        ("L2", "staff", None, 600, 24000.00, "research assistant, a new post"),
        ("L3", "indirect costs", None, None, 19734.00, "overhead"),
    ]),
    ("RPP-7705", "Tunnel lining cracks by sound", "Meridia Research Council", "STF-438", [
        ("L1", "staff", "STF-438", 333, 18348.30, "principal investigator"),
        ("L2", "equipment", None, None, 9500.00, "acoustic logger"),
        ("L3", "indirect costs", None, None, 8440.22, "overhead"),
    ]),
]


def build_proposals(today: date) -> dict:
    return {"fn_costing_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "fn_staff_rates": {f"rate of {s}": {"staff_id": s, "hourly_rate": r} for s, r in RATES.items()},
            "fn_grant_proposals": {i: {"id": i, "title": t, "funder": f, "principal_investigator_id": pi,
                                       "status": "draft, not submitted",
                                       "lines": [{"line": f"{i} {ln}", "category": c, "staff_id": s, "hours": h,
                                                  "amount": a, "words": w} for ln, c, s, h, a, w in lines]}
                                   for i, t, f, pi, lines in PROPOSALS}}
