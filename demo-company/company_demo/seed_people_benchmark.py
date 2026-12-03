"""People, part 11: the pay zones of the company's locations and the salary proposals, for Salary Benchmark Check (SB-1 to
SB-5). The grade bands are the grade table's.

Cases: SBP-5501 a new hire exactly at the top of the band, inside; SBP-5502 a new hire above the band; SBP-5503 a
part-time pay review whose salary as paid is under the band and whose full-time equivalent is inside it; SBP-5504 a
location with no pay zone held; SBP-5505 a promotion whose proposed grade disagrees with the register. Every date is
written against 30 Nov 2026 and moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

SB_RULES = [
    ("SB-1", "The band for a grade and a location is the grade table's band for the grade times the location's pay "
             "factor, each end rounded to the nearest 100."),
    ("SB-2", "A part-time salary is compared as its full-time equivalent: the salary proposed divided by the contract's "
             "share of full time. A contract with no share recorded cannot be told."),
    ("SB-3", "A full-time salary at or above the band's bottom and at or below its top is inside the band; exactly on "
             "either end is inside. A salary outside the band is out of band, with the amount over the top or under the "
             "bottom."),
    ("SB-4", "For a pay review the grade proposed is the employee's grade on the register; for a promotion it is the grade "
             "one above. Where the two differ both are shown and neither is chosen. A new hire has no grade on the "
             "register, and the rule does not apply."),
    ("SB-5", "A location with no pay factor held leaves the band, and the check against it, cannot be told. The reward "
             "manager decides on any salary; the check decides nothing."),
]

# location, pay factor
ZONES = [("Northgate", 1.00), ("Ferry Row", 0.95), ("Port Ilvane", 1.05)]

# proposal, kind, employee (None for a new hire), position title, grade proposed, location, yearly salary proposed,
# contract share of full time (None: not recorded), proposed by, proposed on as written
PROPOSALS = [
    ("SBP-5501", "new hire", None, "installation engineer", "G3", "Port Ilvane", 52500.0, 1.0, "EMP-3046", "24 Nov 2026"),
    ("SBP-5502", "new hire", None, "account manager", "G4", "Ferry Row", 61000.0, 1.0, "EMP-3039", "25 Nov 2026"),
    ("SBP-5503", "pay review", "EMP-3207", "customer service adviser, part time", "G1", "Ferry Row", 13200.0, 0.6,
     "EMP-3043", "23 Nov 2026"),
    ("SBP-5504", "pay review", "EMP-3040", "account manager", "G4", "Riverside office", 55000.0, 1.0, "EMP-3039", "26 Nov 2026"),
    ("SBP-5505", "promotion", "EMP-3010", "senior treasury analyst", "G6", "Northgate", 76000.0, 1.0, "EMP-3002", "27 Nov 2026"),
]


def build_benchmark(today: date) -> dict:
    return {
        "pp_pay_zones": {loc: {"location": loc, "pay_factor": f} for loc, f in ZONES},
        "pp_salary_proposals": {
            pid: {"id": pid, "kind": kind, "employee_id": emp, "position_title": title, "grade_proposed": grade,
                  "location": loc, "salary_proposed": salary, "contract_share": share, "proposed_by": by,
                  "proposed_on": written_to_date(today, on)}
            for pid, kind, emp, title, grade, loc, salary, share, by, on in PROPOSALS},
        "pp_benchmark_rules": {rid: {"id": rid, "text": text} for rid, text in SB_RULES},
    }
