"""Seed of the licensing system, part 5: code enforcement. Violation reports, the enforcement steps taken on each and the
enforcement policy EP-1 to EP-6. The words of each report, letter and policy section are in seed_licensing_enforcement_file.

A violation report names the premises, the business the reporter names, who reported it and when, the kind of violation
and what was seen. Each enforcement step gives its date, what it was and who took it. The policy lists, for a kind it
covers, the options for the next step. Nothing here serves a notice, fines anyone or closes a case.
"""

from __future__ import annotations

from datetime import date

from . import seed_licensing_enforcement_file
from .seed_common import d_ago, long_date

KINDS_COVERED = ("goods on the pavement", "trading after the licensed hours", "trade waste on the highway")

ENFORCEMENT_POLICY = [
    ("EP-1", "First breach",
     "A breach of a kind the policy covers, with no earlier violation of the same kind at the premises in the 24 months "
     "before the report and no step yet taken on it. Options: advice to the business; a warning letter.",
     ["advice to the business", "a warning letter"]),
    ("EP-2", "Repeat breach",
     "An earlier violation of the same kind at the premises in the 24 months before the report, or a warning letter "
     "already sent on this case. Options: a final warning letter; a formal notice, for the licensing manager to consider.",
     ["a final warning letter", "a formal notice, for the licensing manager to consider"]),
    ("EP-3", "Notice not complied with",
     "A formal notice served on this case whose date to comply has passed, with a visit after that date that found it not "
     "complied with. Options: works in default, for the licensing manager to consider; a referral to the legal adviser for "
     "a prosecution, for the licensing manager to consider.",
     ["works in default, for the licensing manager to consider",
      "a referral to the legal adviser for a prosecution, for the licensing manager to consider"]),
    ("EP-4", "The 24 months",
     "An earlier violation counts when it was reported on or after the same date 24 months before this report.", []),
    ("EP-5", "Money owed",
     "Money the business or its owner owes the authority is set out in the case file and recovered apart. It does not "
     "change the step.", []),
    ("EP-6", "Kinds covered",
     "The policy covers goods on the pavement, trading after the licensed hours and trade waste on the highway. A kind it "
     "does not cover is for the licensing manager.", []),
]


def _step(today, days, what, by, comply_by=None, complied=None) -> dict:
    return {"on": d_ago(today, days), "step": what, "by": by,
            "comply_by": d_ago(today, comply_by) if comply_by is not None else None, "found_complied": complied}


def _report(today, vid, *, premises, business, reported, by, kind, seen, steps=(), status="open") -> dict:
    return {"id": vid, "premises_id": premises, "business_id": business, "reported_on": d_ago(today, reported),
            "reported_by": by, "kind": kind, "what_was_seen": seen, "status": status, "steps": list(steps)}


def violation_records(today: date) -> list[dict]:
    v = lambda vid, **kw: _report(today, vid, **kw)  # noqa: E731
    s = lambda *a, **kw: _step(today, *a, **kw)  # noqa: E731
    return [
        v("ENF-5601", premises="PRM-1145", business="BUS-2145", reported=6, by="STF-401", kind="goods on the pavement",
          seen="Eleven bicycles on stands on the pavement outside 48 Ferry Row, leaving less than a metre to pass."),
        v("ENF-5602", premises="PRM-1111", business="BUS-2123", reported=5, by="STF-405",
          kind="trading after the licensed hours",
          seen="The takeaway served customers at 23:40; its licence allows trading until 23:00.",
          steps=[s(3, "a warning letter", "STF-401")]),
        v("ENF-5603", premises="PRM-1137", business="BUS-2137", reported=70, by="STF-406", kind="trade waste on the highway",
          seen="Some forty used tyres stacked on the verge of the estate road outside Unit 9.",
          steps=[s(62, "a warning letter", "STF-401"), s(40, "a formal notice to remove the tyres", "STF-402", comply_by=12),
                 s(5, "a visit after the date to comply, which found the tyres still on the verge", "STF-406", complied=False)]),
        v("ENF-5604", premises="PRM-1107", business="BUS-2136", reported=4, by="STF-406", kind="goods on the pavement",
          seen="Rolls of paper on pallets on the pavement outside 3 Rope Walk."),
        v("ENF-5605", premises="PRM-1118", business="BUS-2115", reported=3, by="STF-405",
          kind="amplified music in the street",
          seen="A speaker on the shop step playing music into Ferry Row at 18:30."),
        # earlier violations the repeats are measured against
        v("ENF-5581", premises="PRM-1111", business="BUS-2123", reported=420, by="STF-405",
          kind="trading after the licensed hours", seen="Customers served at 23:25.", status="closed",
          steps=[s(415, "advice to the business", "STF-401")]),
        v("ENF-5582", premises="PRM-1145", business="BUS-2145", reported=737, by="STF-401", kind="goods on the pavement",
          seen="Bicycles on the pavement outside 48 Ferry Row.", status="closed",
          steps=[s(735, "advice to the business", "STF-401")]),
        # The cases a reader of the reports' own words is needed for (seed_licensing_enforcement_file holds their words).
        v("ENF-5583", premises="PRM-1139", business="BUS-2139", reported=300, by="STF-401", kind="goods on the pavement",
          seen="Sacks of coffee beans and crates stacked across the footway outside 17 Furnace Row.", status="closed",
          steps=[s(295, "a warning letter", "STF-401")]),
        v("ENF-5584", premises="PRM-1139", business="BUS-2139", reported=200, by="STF-405", kind="trade waste on the highway",
          seen="Sacks of spent coffee grounds left on the pavement a day before the collection.", status="closed",
          steps=[s(198, "advice to the business", "STF-405")]),
        v("ENF-5606", premises="PRM-1139", business="BUS-2139", reported=8, by="STF-401", kind="goods on the pavement",
          seen="A trestle table, two sandwich boards and crates of coffee for sale on the footway outside 17 Furnace Row."),
        v("ENF-5607", premises="PRM-1146", business="BUS-2146", reported=20, by="STF-406", kind="trade waste on the highway",
          seen="Flattened boxes and sacks of pet bedding on the footway outside 4 Marsh Road.",
          steps=[s(18, "a warning letter", "STF-401")]),
        v("ENF-5608", premises="PRM-1130", business="BUS-2130", reported=7, by="STF-405",
          kind="trading after the licensed hours",
          seen="Hot food served through the hatch of Unit 2 after the hours of the licence."),
        v("ENF-5609", premises="PRM-1143", business="BUS-2143", reported=2, by="STF-401", kind="trade waste on the highway",
          seen="A resident's complaint: buckets of stems and sacks of green waste left on the pavement by the shop door."),
        v("ENF-5610", premises="PRM-1142", business="BUS-2142", reported=1, by="STF-401", kind="goods on the pavement",
          seen="A resident's complaint: trolleys of books and a postcard stand on the pavement outside 5 Quay Street."),
    ]


def build_enforcement(today: date) -> dict:
    return {"lc_violation_reports": {r["id"]: r for r in violation_records(today)},
            "lc_enforcement_policy": {i: {"id": i, "title": t, "rule": text, "options": opts}
                                      for i, t, text, opts in ENFORCEMENT_POLICY},
            **seed_licensing_enforcement_file.build_file(today)}  # the reports, letters and policy as written


def counts(d: dict) -> dict:
    return {"violation reports open": sum(1 for r in d.get("lc_violation_reports", {}).values() if r.get("status") == "open")}


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # premises, business, reported by, kind, what was seen
    ("PRM-1145", "BUS-2145", "STF-401", "goods on the pavement",
     "Two display racks on the pavement outside 48 Ferry Row, leaving a narrow way to pass."),
    ("PRM-1111", "BUS-2123", "STF-405", "trading after the licensed hours",
     "Customers were served at 23:20; the licence allows trading until 23:00."),
    ("PRM-1137", "BUS-2137", "STF-406", "trade waste on the highway",
     "Six sacks of trade waste left on the verge of the estate road outside Unit 9."),
]


def _new_report(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    premises, business, by, kind, seen = _TEMPLATES[n % len(_TEMPLATES)]
    reports = store.data.setdefault("lc_violation_reports", {})
    vid = store.next_free("violation_report", 5651, reports, lambda k: f"ENF-{k}")
    reports[vid] = _report(today, vid, premises=premises, business=business, reported=0, by=by, kind=kind, seen=seen)
    store.data.setdefault("lc_enforcement_words", {}).setdefault("reports", {})[vid] = seed_licensing_enforcement_file.arrival_text(today, vid, n)
    return vid, (f"A violation was reported: {vid}, {kind} at {premises}, reported on "
                 f"{long_date(reports[vid]['reported_on'])}. Prepare its case file.")


EVENTS = {"violation-report": _new_report}
