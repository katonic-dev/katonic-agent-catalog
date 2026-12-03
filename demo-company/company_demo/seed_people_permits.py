"""People, part 7: work permits and visas with their kinds' renewal lead times, for Visa and Work Permit Expiry Watch
(WP-1 to WP-5).

Cases, from the company date 30 Nov 2026 (the 90 days run to 28 Feb 2027): WPM-5801 late (EMP-3044); WPM-5802 due, with a
note withheld (EMP-3029); WPM-5803 expiring on the 90th day, listed (EMP-3038); WPM-5804 expiring on the 91st day, not
listed (EMP-3042); WPM-5805 expired (EMP-3053); WPM-5806 renewal applied for (EMP-3022); WPM-5807 a kind with no lead time
held (EMP-3209); WPM-5808 no expiry date held (EMP-3049); WPM-5809 expiring in 2028 (EMP-3027, the clean employee).
EMP-3060 holds no permit. A permit's number and the holder's nationality are not held here at all. Every date is
written against 30 Nov 2026 and moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

WP_RULES = [
    ("WP-1", "The watch lists every work permit and visa that expires within 90 days after the date of the watch: an "
             "expiry on the 90th day is listed, one on the 91st is not."),
    ("WP-2", "A renewal is applied for no later than the kind's renewal lead time before the expiry: the latest date to "
             "apply is the expiry date less the lead time in days. A renewal applied for, with the date recorded, is in "
             "hand; the watch does not judge its outcome."),
    ("WP-3", "A permit whose latest date to apply is before the date of the watch, with no renewal applied for, is late."),
    ("WP-4", "A permit that expired before the date of the watch, with no renewal applied for, has expired: the HR officer "
             "settles the employee's right to work at once."),
    ("WP-5", "A permit with no expiry date held, or of a kind with no lead time held, cannot be told. The permit's number "
             "and the holder's nationality are never read."),
]

# kind, renewal lead time in days (None: none held)
KINDS = [("work permit", 60), ("residence visa", 45), ("seasonal work permit", None)]

# permit, employee, kind, expires on as written (None: not held), renewal applied for on as written (None), notes withheld
PERMITS = [
    ("WPM-5801", "EMP-3044", "work permit", "20 Jan 2027", None, 0),
    ("WPM-5802", "EMP-3029", "residence visa", "10 Feb 2027", None, 1),
    ("WPM-5803", "EMP-3038", "work permit", "28 Feb 2027", None, 0),
    ("WPM-5804", "EMP-3042", "work permit", "1 Mar 2027", None, 0),
    ("WPM-5805", "EMP-3053", "work permit", "25 Nov 2026", None, 0),
    ("WPM-5806", "EMP-3022", "work permit", "15 Jan 2027", "2 Nov 2026", 0),
    ("WPM-5807", "EMP-3209", "seasonal work permit", "5 Jan 2027", None, 0),
    ("WPM-5808", "EMP-3049", "work permit", None, None, 0),
    ("WPM-5809", "EMP-3027", "residence visa", "12 Aug 2028", None, 0),
]


def build_permits(today: date) -> dict:
    w = lambda s: written_to_date(today, s) if s else None  # noqa: E731
    return {
        "pp_permit_kinds": {k: {"kind": k, "renewal_lead_time_days": days} for k, days in KINDS},
        "pp_work_permits": {
            pid: {"id": pid, "employee_id": emp, "kind": kind, "expires_on": w(exp), "renewal_applied_on": w(applied),
                  "notes": [{"personal_details": True}] * withheld}
            for pid, emp, kind, exp, applied, withheld in PERMITS},
        "pp_permit_rules": {rid: {"id": rid, "text": text} for rid, text in WP_RULES},
    }
