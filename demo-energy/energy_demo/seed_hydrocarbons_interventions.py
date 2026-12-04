"""The hydrocarbons system's well intervention records: the past interventions on the Tolland Alpha wells, each with its
kind, day, cost and the oil it added; the monthly candidate screens, each with every well's oil rate on the day of the
screen and six months before and its expected decline; and the intervention candidate rules WIR-1 to WIR-4.

Every date is built from the company date. The right answers in scenarios/hydrocarbons.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

EXCESS_POINTS = 10
RECENT_DAYS = 180
TEST_DAYS = 90

CANDIDATE_RULES = [
    ("WIR-1", "Decline", "A well's decline is the fall in its oil rate over the 6 months to the screen, as a share of the rate "
                         "6 months before. A well is a candidate when its decline exceeds its expected decline by more than "
                         "10 percentage points. Exactly 10 points is not more."),
    ("WIR-2", "Recent intervention", "A well intervened on in the 180 days before the screen is not proposed again."),
    ("WIR-3", "Test", "A candidate's rate is confirmed by an accepted well test taken in the 90 days up to the screen. A "
                      "candidate without one needs a test first."),
    ("WIR-4", "Rate history", "A well with no oil rate 6 months before the screen has no decline, and the rules give no way to "
                              "screen it."),
]


def interventions(today: date) -> dict:
    def win(wid, well, days_ago, kind, cost, gain):
        return {"id": wid, "well": well, "done_on": d_ago(today, days_ago), "kind": kind, "cost_usd": cost,
                "gain_bbl_per_day": gain}

    return {w["id"]: w for w in [
        win("WIN-1701", "AST-2202", 60, "acid stimulation", 1200000, 400),
        win("WIN-1702", "AST-2202", 291, "gas lift valve change", 450000, 250),
    ]}


def screens(today: date) -> dict:
    def well(asset, now, before, expected, note=None):
        return {"well": asset, "oil_bbl_per_day": now, "oil_bbl_per_day_six_months_before": before,
                "expected_decline_percent": expected, "note": note}

    def screen(sid, days_ago, wells):
        return {"id": sid, "field": "Tolland Deep", "screen_on": d_ago(today, days_ago), "wells": wells}

    return {s["id"]: s for s in [
        screen("WIS-1601", 0, [well("AST-2201", 4900, 5450, 8), well("AST-2208", 2900, 4000, 10),
                               well("AST-2202", 1980, 2600, 12), well("AST-2209", 1250, 1900, 15)]),
        screen("WIS-1602", 30, [well("AST-2201", 4000, 5000, 10), well("AST-2208", 3200, 3500, 10),
                                well("AST-2202", 2100, 2200, 12)]),
        screen("WIS-1603", 61, [well("AST-2201", 5100, 5300, 8),
                                well("AST-2209", 1500, None, 15, "Well TA-09 began producing 4 months before the screen.")]),
        screen("WIS-1604", 91, [well("AST-2208", 3300, 3500, 10), well("AST-2202", 2200, 3000, 12)]),
    ]}


def build(today: date) -> dict:
    return {
        "hc_interventions": interventions(today),
        "hc_intervention_screens": screens(today),
        "hc_candidate_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in CANDIDATE_RULES},
    }
