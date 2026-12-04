"""Seed of the operations system, the part of Fuel Uplift Reconciliation: the fuel uplifts of the three days before the
company date, each with the litres the flight plan asked for, the litres the fuel receipt shows uplifted and the litres
the into-plane supplier invoiced.

A figure not on file is left empty: an uplift with no receipt has no uplifted litres, one not yet invoiced no invoiced
litres. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# The invoice may differ from the receipt by this share of the uplifted litres, and the receipt from the plan by this
# share of the planned litres. A difference of exactly the share is within it.
INVOICE_TOLERANCE_PCT = 1
PLAN_TOLERANCE_PCT = 5


def _ful(today: date, fid: str, days_ago: int, number: int, aircraft: str, station: str, planned: int | None,
         uplifted: int | None, invoiced: int | None) -> dict:
    return {"id": fid, "day": d_ago(today, days_ago), "flight_number": f"Wrenmoor {number}", "aircraft_id": aircraft,
            "station_id": station, "planned_litres": planned, "uplifted_litres": uplifted, "invoiced_litres": invoiced}


def fuel_uplifts(today: date) -> list[dict]:
    t = today
    return [
        # The day before the company date: every uplift reconciled, one invoice exactly 1% over the receipt
        _ful(t, "FUL-5101", 1, 101, "ACF-301", "STN-11", 6200, 6200, 6200),
        _ful(t, "FUL-5102", 1, 301, "ACF-302", "STN-11", 14500, 14800, 14800),
        _ful(t, "FUL-5103", 1, 302, "ACF-302", "STN-14", 8000, 8000, 8080),
        # Two days before: an invoice 1.5% over the receipt, an uplift 6% over the plan, one exactly 5% under it
        _ful(t, "FUL-5111", 2, 101, "ACF-303", "STN-11", 6000, 6000, 6090),
        _ful(t, "FUL-5112", 2, 501, "ACF-305", "STN-11", 2500, 2650, 2650),
        _ful(t, "FUL-5113", 2, 102, "ACF-303", "STN-12", 6000, 5700, 5700),
        # Three days before: an uplift not yet invoiced, a receipt not on file
        _ful(t, "FUL-5121", 3, 301, "ACF-304", "STN-11", 14000, 14000, None),
        _ful(t, "FUL-5122", 3, 302, "ACF-304", "STN-14", 8200, None, 8150),
        _ful(t, "FUL-5123", 3, 503, "ACF-306", "STN-13", 2400, 2400, 2400),
    ]


def build_fuel(today: date) -> dict:
    ups = fuel_uplifts(today)
    return {"op_fuel_uplifts": {x["id"]: x for x in ups},
            "op_fuel_days": [{"id": day} for day in sorted({x["day"] for x in ups})]}
