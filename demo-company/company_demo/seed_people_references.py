"""People, part 10: reference checks for offers made subject to references, with the employment history the application
gives and the references received, for Reference Check Summary (RK-1 to RK-5).

Cases: RFC-5401 every condition met, a start date one month apart that still agrees; RFC-5402 one reference received,
not from the most recent employer, and the 36 months not covered; RFC-5403 a reference whose dates and title contradict
the application; RFC-5404 a reference with no dates given, and a note withheld. The candidate's name and protected
fields are not held here, and a referee's opinions are never held. Every date is written against 30 Nov 2026 and moves
with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_registry import written_to_date

RK_RULES = [
    ("RK-1", "At least two references are received in writing."),
    ("RK-2", "One reference comes from the most recent employer the application names."),
    ("RK-3", "Together the references confirm the 36 months before the offer, up to the end of the latest employment the "
             "application names, with no stretch of more than 92 days that no reference confirms. A reference with no "
             "dates leaves the rule cannot be told."),
    ("RK-4", "Each reference agrees with the application on the employer, the job title and the dates: a start or an end "
             "one calendar month apart, or less, agrees; more is a contradiction. Where the two disagree both are shown "
             "and neither is chosen."),
    ("RK-5", "Only the facts a reference confirms are read: a referee's opinions are never in the read, nor the "
             "candidate's name or protected fields. A note withheld as holding personal details is counted and never "
             "read. The HR business partner confirms the offer; the summary decides nothing."),
]

# check, offer (as written), position, grade, entity, the application's history [(employer, title, from, to)],
# the references [(employer, referee's role, title, from, to, received on, in writing)], notes withheld
CHECKS = [
    ("RFC-5401", "20 Nov 2026", "transport planner", "G3", "ENT-2",
     [("Harrowgate Logistics", "transport planner", "1 Mar 2022", "31 Oct 2026"),
      ("Kestle Freight", "planning clerk", "1 Jun 2019", "28 Feb 2022")],
     [("Harrowgate Logistics", "operations manager", "transport planner", "1 Mar 2022", "31 Oct 2026", "23 Nov 2026", True),
      ("Kestle Freight", "office manager", "planning clerk", "1 Jul 2019", "28 Feb 2022", "24 Nov 2026", True)], 0),
    ("RFC-5402", "18 Nov 2026", "warehouse supervisor", "G3", "ENT-2",
     [("Brennock Foods", "warehouse operative", "1 Apr 2024", "15 Nov 2026"),
      ("Tolver Stores", "stock assistant", "1 Jan 2020", "31 Mar 2024")],
     [("Tolver Stores", "store manager", "stock assistant", "1 Jan 2020", "31 Mar 2024", "25 Nov 2026", True)], 0),
    ("RFC-5403", "16 Nov 2026", "warehouse supervisor", "G3", "ENT-2",
     [("Corran Haulage", "warehouse supervisor", "1 Mar 2023", "31 Oct 2026"),
      ("Pellow Retail", "team leader", "1 Feb 2018", "28 Feb 2023")],
     [("Corran Haulage", "depot manager", "warehouse operative", "1 Sep 2023", "31 Oct 2026", "20 Nov 2026", True),
      ("Pellow Retail", "area manager", "team leader", "1 Feb 2018", "28 Feb 2023", "21 Nov 2026", True)], 0),
    ("RFC-5404", "24 Nov 2026", "maintenance engineer", "G3", "ENT-1",
     [("Lanyon Engineering", "maintenance technician", "1 May 2021", "30 Sep 2026"),
      ("Treva Plant Hire", "fitter", "1 Jan 2018", "30 Apr 2021")],
     [("Lanyon Engineering", "workshop manager", "maintenance technician", None, None, "26 Nov 2026", True),
      ("Treva Plant Hire", "site manager", "fitter", "1 Jan 2018", "30 Apr 2021", "26 Nov 2026", True)], 1),
]


def build_references(today: date) -> dict:
    w = lambda s: written_to_date(today, s) if s else None  # noqa: E731
    out = {}
    for cid, offered, title, grade, entity, history, refs, withheld in CHECKS:
        out[cid] = {
            "id": cid, "offer_made_on": w(offered), "position_title": title, "grade": grade, "entity_id": entity,
            "conditions": "Subject to references: two written references, one from the most recent employer, confirming "
                          "the last 36 months of employment.",
            "application_history": [{"employer": e, "title": t, "from": w(a), "to": w(b)} for e, t, a, b in history],
            "references": [{"id": f"{cid}-{n}", "employer": e, "referee_role": role, "title": t, "from": w(a), "to": w(b),
                            "received_on": w(rec), "in_writing": wr}
                           for n, (e, role, t, a, b, rec, wr) in enumerate(refs, start=1)],
            "notes": [{"personal_details": True}] * withheld}
    return {"pp_reference_checks": out,
            "pp_reference_rules": {rid: {"id": rid, "text": text} for rid, text in RK_RULES}}
