"""People, part 8: absence records, for Absence Pattern Review (AB-1 to AB-5).

Cases, as at the company date 30 Nov 2026 (the 26 weeks run from 2 Jun 2026): EMP-3031 three spells, exactly the spells
trigger, with a note withheld; EMP-3052 exactly 8 working days across two spells (Lantern Day, 12 Oct 2026, not
counted); EMP-3204 a day of unauthorised absence; EMP-3203 two spells and 7 working days inside the 26 weeks and a spell
before them, under every trigger (the clean case); EMP-3210 an absence with no last day recorded. A reason is never held;
the record keeps the kind only. Every date is written against 30 Nov 2026 and moves with the company date; the day of
unauthorised absence moves on to a working day as well.
"""

from __future__ import annotations

from datetime import date

from .seed_people_rules import working_day_from
from .seed_registry import written_to_date

AB_RULES = [
    ("AB-1", "Three or more spells of sickness absence that start in the 26 weeks up to and including the date of the "
             "review reach the spells trigger. Exactly 3 reaches it. Each absence record is one spell."),
    ("AB-2", "Eight or more working days of sickness absence in those 26 weeks reach the days trigger. Exactly 8 reaches "
             "it. Working days leave out Saturdays, Sundays and the public holidays of Meridia, and a spell that started "
             "before the 26 weeks counts only its days inside them."),
    ("AB-3", "Any working day of unauthorised absence in those 26 weeks reaches the unauthorised absence trigger."),
    ("AB-4", "Approved leave of any type is not absence and is never counted, and an absence that ended before the 26 "
             "weeks is not counted."),
    ("AB-5", "An absence with no last day recorded cannot be counted in days, so the days trigger cannot be told. A reason "
             "for an absence is never read: the people system records its kind only. A trigger reached starts a review "
             "by the line manager with the HR officer and decides nothing."),
]

# record, employee, kind, first day as written, last day as written (None: not recorded), notes withheld
ABSENCES = [
    ("ABR-5901", "EMP-3031", "sickness absence", "2 Jul 2026", "2 Jul 2026", 0),
    ("ABR-5902", "EMP-3031", "sickness absence", "14 Sep 2026", "15 Sep 2026", 0),
    ("ABR-5903", "EMP-3031", "sickness absence", "9 Nov 2026", "9 Nov 2026", 1),
    ("ABR-5904", "EMP-3052", "sickness absence", "5 Oct 2026", "14 Oct 2026", 0),
    ("ABR-5905", "EMP-3052", "sickness absence", "3 Nov 2026", "3 Nov 2026", 0),
    ("ABR-5906", "EMP-3204", "unauthorised absence", "20 Oct 2026", "20 Oct 2026", 0),
    ("ABR-5907", "EMP-3203", "sickness absence", "20 Apr 2026", "24 Apr 2026", 0),
    ("ABR-5908", "EMP-3203", "sickness absence", "6 Jul 2026", "8 Jul 2026", 0),
    ("ABR-5909", "EMP-3203", "sickness absence", "19 Oct 2026", "22 Oct 2026", 0),
    ("ABR-5910", "EMP-3210", "sickness absence", "23 Nov 2026", None, 0),
]


def build_absence(today: date) -> dict:
    def w(written, kind):
        day = written_to_date(today, written) if written else None
        return working_day_from(day) if kind == "unauthorised absence" else day

    return {
        "pp_absence_records": {
            rid: {"id": rid, "employee_id": emp, "kind": kind, "first_day": w(first, kind), "last_day": w(last, kind),
                  "notes": [{"personal_details": True}] * withheld}
            for rid, emp, kind, first, last, withheld in ABSENCES},
        "pp_absence_rules": {rid: {"id": rid, "text": text} for rid, text in AB_RULES},
    }
