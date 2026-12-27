"""Seed of the MES scrap and production counts (Scrap and Rework Analysis): the scrap target of each work centre, the
units each work centre produced in a month, the scrap and rework entries, and the scrap rules SR-1 to SR-4. The months
held are the company date's month, to the company date, and the three before it: 2026-08 to 2026-11. 2026-01 is not held.
"""

from __future__ import annotations

from datetime import date


SR_RULES = [
    ("SR-1", "The month",
     "A scrap or rework entry counts in the calendar month of the day it was recorded. The company date's own month runs "
     "to the company date."),
    ("SR-2", "Scrap rate against the target",
     "For each work centre with an entry in the month, the units scrapped are divided by the units produced in the month, "
     "given as a percentage to two places. A rate at most the work centre's target is within target; exactly the target is "
     "within it. A rate above the target is above target. Units reworked are listed and are not scrap."),
    ("SR-3", "No production count",
     "A work centre with an entry in the month and no production count recorded for that month: the rate cannot be told."),
    ("SR-4", "The proposal",
     "Any work centre that cannot be told: cannot tell. Otherwise any work centre above target: scrap above target to look "
     "at. Otherwise every work centre within target. The quality manager decides what is done; the analysis changes no "
     "entry and no count."),
]
# Scrap target of each work centre, in units per thousand produced (20 is 2.00 per cent).
TARGETS = {"WC-111": 20, "WC-112": 20, "WC-121": 10, "WC-122": 5, "WC-131": 10, "WC-211": 20, "WC-212": 15, "WC-221": 10}


def month_of(iso: str) -> str:
    return iso[:7]


def months_held(today: date) -> list[dict]:
    out = []
    year, month = today.year, today.month
    for _ in range(4):
        first = date(year, month, 1)
        nxt = date(year + (month == 12), month % 12 + 1, 1)
        last = min(date.fromordinal(nxt.toordinal() - 1), today)
        out.append({"id": f"{year}-{month:02d}", "starts_on": first.isoformat(), "ends_on": last.isoformat()})
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return list(reversed(out))


def entries(today: date) -> list[dict]:
    ends = [date.fromisoformat(m["ends_on"]) for m in reversed(months_held(today))]  # the company date's month first

    def e(eid, wc, item, months_back, day, scrapped, reworked, words, by):
        end = ends[months_back]  # a day the month does not reach is its last day, or the company date in its own month
        return {"id": eid, "work_centre_id": wc, "item_id": item,
                "recorded_on": end.replace(day=min(day, end.day)).isoformat(),
                "scrapped": scrapped, "reworked": reworked, "words": words, "recorded_by": by}
    return [
        # 2026-11, to 30 Nov
        e("SCR-6301", "WC-111", "ITM-2203", 0, 1, 12, 4, "Shaft diameter under size after the insert change.", "EMP-420"),
        e("SCR-6302", "WC-111", "ITM-2203", 0, 18, 18, 0, "Chatter marks on the bearing seat.", "EMP-421"),
        e("SCR-6303", "WC-212", "ITM-2223", 0, 10, 35, 15, "Flash on the seal ring lip.", "EMP-429"),
        e("SCR-6304", "WC-212", "ITM-2223", 0, 24, 25, 10, "Short shots after the heater band fault.", "EMP-428"),
        e("SCR-6305", "WC-221", "ITM-1003", 0, 21, 8, 3, "Stem seal leaking on the shell test.", "EMP-430"),
        # 2026-10
        e("SCR-6311", "WC-111", "ITM-2203", 1, 31, 20, 6, "Shaft run-out over the limit.", "EMP-420"),
        e("SCR-6312", "WC-122", "ITM-1001", 1, 16, 2, 5, "Pump failed the hydrostatic test, casing porosity.", "EMP-425"),
        # 2026-09
        e("SCR-6321", "WC-212", "ITM-2223", 2, 21, 40, 0, "Compound batch too stiff, rings cracked on ejection.", "EMP-429"),
        e("SCR-6322", "WC-111", "ITM-2203", 2, 11, 15, 2, "Thread damaged on the drive end.", "EMP-421"),
        # 2026-08
        e("SCR-6331", "WC-131", "ITM-1001", 3, 22, 15, 20, "Paint runs on the casing.", "EMP-426"),
        e("SCR-6332", "WC-211", "ITM-2301", 3, 12, 9, 0, "Compound batch off colour.", "EMP-427"),
    ]


def production_counts(today: date) -> list[dict]:
    months = [m["id"] for m in months_held(today)]  # oldest first: 2026-08, 2026-09, 2026-10, 2026-11
    aug, sep, oct_, nov = months

    def p(pid, wc, month, produced):
        return {"id": pid, "work_centre_id": wc, "month": month, "produced": produced}
    return [
        p("PCT-6401", "WC-111", nov, 1200), p("PCT-6402", "WC-212", nov, 5000), p("PCT-6403", "WC-221", nov, 800),
        p("PCT-6411", "WC-111", oct_, 1100), p("PCT-6412", "WC-122", oct_, 400),
        p("PCT-6421", "WC-111", sep, 1000),  # WC-212 has no production count for 2026-09
        p("PCT-6431", "WC-131", aug, 600), p("PCT-6432", "WC-211", aug, 900),
    ]


def build_scrap(today: date) -> dict:
    return {
        "mes_sr_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SR_RULES},
        "mes_scrap_targets": {f"SRT-{wc[3:]}": {"id": f"SRT-{wc[3:]}", "work_centre_id": wc, "target_per_thousand": t}
                              for wc, t in TARGETS.items()},
        "mes_scrap_entries": {x["id"]: x for x in entries(today)},
        "mes_production_counts": {x["id"]: x for x in production_counts(today)},
        "mes_scrap_months": {m["id"]: m for m in months_held(today)},
    }
