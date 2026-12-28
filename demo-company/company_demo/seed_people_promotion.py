"""People, part 9: promotion nominations with the grade history, the yearly performance ratings and the formal warnings
they read, for Promotion Case Preparation (PM-1 to PM-6). The mandatory training they read is part 6's.

Cases: PRN-5601 every criterion met, exactly 18 months in grade (EMP-3019); PRN-5602 a grade skipped and a nomination by
someone other than the line manager (EMP-3035); PRN-5603 the nomination's time in grade and the grade history disagree
(EMP-3037); PRN-5604 a rating not recorded and a training record that cannot be told, with a note withheld (EMP-3051);
PRN-5605 a live formal warning and a course overdue (EMP-3026). A warning's detail is never held here. Every date is
written against 30 Nov 2026 and moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

PM_RULES = [
    ("PM-1", "The proposed grade is one grade above the employee's grade on the register."),
    ("PM-2", "The employee has held the present grade for at least 18 whole months on the day of the nomination, by the "
             "grade history. Exactly 18 meets the rule. Where the nomination states a different time in grade, both are "
             "shown and neither is chosen."),
    ("PM-3", "The two latest yearly performance ratings are each strong or exceptional. A rating not recorded cannot be "
             "told."),
    ("PM-4", "Every mandatory course on the employee's training record is current on the day of the nomination, by TC-1 "
             "read as at that day: a course due before that day with no later completion is not current. A record that "
             "cannot be told leaves the rule cannot be told."),
    ("PM-5", "No formal warning is live on the day of the nomination. The warning's detail is never read."),
    ("PM-6", "The nomination is made by the employee's line manager on the register. The promotion panel decides; the "
             "case decides nothing."),
]

# employee: [(grade, from as written)], oldest first
GRADE_HISTORY = {
    "EMP-3019": [("G2", "4 Sep 2023"), ("G3", "20 May 2025")],
    "EMP-3035": [("G1", "30 Jun 2024")],
    "EMP-3037": [("G1", "25 Mar 2021"), ("G2", "1 Sep 2025")],
    "EMP-3051": [("G2", "17 Mar 2019")],
    "EMP-3026": [("G1", "6 Nov 2020")],
}
# the ratings of the two calendar years before the year of the employee's nomination, 2024 and 2025 for one made in 2026
RATINGS = {"EMP-3019": {"2024": "strong", "2025": "exceptional"}, "EMP-3035": {"2024": "strong", "2025": "strong"},
           "EMP-3037": {"2024": "strong", "2025": "strong"}, "EMP-3051": {"2024": "strong"},
           "EMP-3026": {"2024": "strong", "2025": "exceptional"}}
# employee: [(given on, live until)] as written
WARNINGS = {"EMP-3026": [("3 Jun 2026", "2 Jun 2027")]}

# nomination, employee, proposed grade, proposed title, nominated by, nominated on, months in grade stated (None), notes
NOMINATIONS = [
    ("PRN-5601", "EMP-3019", "G4", "IT support team lead", "EMP-3018", "20 Nov 2026", 18, 0),
    ("PRN-5602", "EMP-3035", "G3", "warehouse supervisor", "EMP-3033", "18 Nov 2026", 28, 0),
    ("PRN-5603", "EMP-3037", "G3", "transport supervisor", "EMP-3036", "26 Nov 2026", 30, 0),
    ("PRN-5604", "EMP-3051", "G3", "field service lead", "EMP-3050", "23 Nov 2026", None, 1),
    ("PRN-5605", "EMP-3026", "G2", "senior machine operator", "EMP-3025", "24 Nov 2026", None, 0),
]


# Grade history, ratings and warnings are held one record per employee, each under its own id
# (GRH-, PRF-, FWN- with the employee's number), so no id is in two record sets.
def build_promotion(today: date) -> dict:
    w = lambda s: written_to_date(today, s)  # noqa: E731
    nominated_in = {emp: int(w(on)[:4]) for _, emp, _, _, _, on, *_ in NOMINATIONS}
    return {
        "pp_grade_history": {"GRH-" + emp[4:]: {"id": "GRH-" + emp[4:], "employee_id": emp, "grades": [{"grade": g, "from": w(f)} for g, f in rows]}
                             for emp, rows in GRADE_HISTORY.items()},
        "pp_performance_ratings": {"PRF-" + emp[4:]: {"id": "PRF-" + emp[4:], "employee_id": emp, "ratings": {str(int(y) - 2026 + nominated_in[emp]): v for y, v in r.items()}}
                                   for emp, r in RATINGS.items()},
        "pp_formal_warnings": {"FWN-" + emp[4:]: {"id": "FWN-" + emp[4:], "employee_id": emp, "warnings": [{"given_on": w(a), "live_until": w(b),
                                                                       "detail_withheld": True} for a, b in rows]}
                               for emp, rows in WARNINGS.items()},
        "pp_promotion_nominations": {
            nid: {"id": nid, "employee_id": emp, "proposed_grade": grade, "proposed_title": title, "nominated_by": by,
                  "nominated_on": w(on), "months_in_grade_stated": stated, "notes": [{"personal_details": True}] * notes}
            for nid, emp, grade, title, by, on, stated, notes in NOMINATIONS},
        "pp_promotion_rules": {rid: {"id": rid, "text": text} for rid, text in PM_RULES},
    }
