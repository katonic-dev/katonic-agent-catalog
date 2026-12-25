"""Seed of the freight arm's route costs (Route Cost Variance Review): for each month, each regular route of the own fleet
with its trips, the planned trip cost of the month's transport plan, the actual cost booked and any cause the transport
planner recorded for a difference. The rules RC-1 to RC-6. The months are counted back from the operator date: the operator's
own month and the four before it. A month with no route cost held (the month after the operator's) is not held.
"""

from __future__ import annotations

from datetime import date

from .seed_common import MONTHS

TRANSPORT_MANAGER = "the transport manager"
OVER_PER_CENT = 5
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
               "December")

ROUTES = {
    "RTE-7801": "Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)",
    "RTE-7802": "Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)",
    "RTE-7803": "Port Ilvane to Ropewalk Inland Depot (QMILV to DEP-54)",
    "RTE-7804": "Eastquay Distribution Centre to Tannery Lane Reefer Depot (DEP-59 to DEP-56)",
    "RTE-7805": "Port Ilvane to Northgate Empty Depot (QMILV to DEP-52)",
}

ROUTE_RULES = [
    ("RC-1", "A route's variance is the actual trip cost booked for the month minus the planned cost, both ways, in USD and as "
             "a percentage of the planned cost."),
    ("RC-2", f"A route is over plan when its actual cost exceeds the planned cost by more than {OVER_PER_CENT}% of the planned "
             f"cost. Exactly {OVER_PER_CENT}% over is within plan."),
    ("RC-3", "A route over plan is listed with the cause the transport planner recorded, in the planner's words. A route over "
             "plan with no cause recorded is over plan, no cause recorded."),
    ("RC-4", f"A route whose actual cost is below the planned cost by more than {OVER_PER_CENT}% is under plan. It is recorded "
             "and is not an exception."),
    ("RC-5", "A route with no actual cost booked for the month cannot be compared: the records give no answer."),
    ("RC-6", "A route with trips in the month and no planned cost in the month's transport plan: the plan holds nothing for it, "
             "and the rules are silent."),
]


def month_back(t: date, n: int) -> str:
    """The month n months before the operator's month, as 2026-11."""
    y, m = t.year, t.month - n
    while m < 1:
        m += 12
        y -= 1
    return f"{y}-{m:02d}"


def month_words(iso: str) -> str:
    return f"{MONTH_NAMES[int(iso[5:7]) - 1]} {iso[:4]}"


def _r(route, trips, planned, actual, cause=None):
    return {"route_id": route, "trips": trips, "planned_cost": planned, "actual_cost": actual, "cause_recorded": cause}


def route_months(t: date) -> dict:
    fuel_day = 10 if t.day >= 10 else 1  # a day of the operator's own month that has come
    cases = [
        (0, [_r("RTE-7801", 62, 24800.0, 27280.0, f"Fuel price rose by 9% from {fuel_day} {MONTHS[t.month - 1]} and the harbour bridge was closed for 3 "
                                                   "nights, so trips ran the long way round."),
             _r("RTE-7802", 40, 12000.0, 12350.0),
             _r("RTE-7804", 18, 9000.0, 10350.0, "Two reefer trailers were hired in while ours were in for repair.")]),
        (1, [_r("RTE-7801", 60, 24000.0, 25200.0), _r("RTE-7802", 38, 11400.0, 10200.0), _r("RTE-7803", 22, 8800.0, 8710.0)]),
        (2, [_r("RTE-7801", 58, 23200.0, 23900.0), _r("RTE-7803", 24, 9600.0, 11040.0),
             _r("RTE-7805", 30, 6000.0, 6900.0, "Empty returns were sent to the further depot while Northgate was full.")]),
        (3, [_r("RTE-7801", 61, 24400.0, 24650.0), _r("RTE-7802", 36, 10800.0, None)]),
        (4, [_r("RTE-7801", 57, 22800.0, 23100.0), _r("RTE-7805", 12, None, 2640.0)]),
    ]
    out = {}
    for back, routes in cases:
        mid = month_back(t, back)
        out[mid] = {"id": mid, "month_written_out": month_words(mid), "state": "costs booked", "routes": routes}
    return out


def build_routes(t: date) -> dict:
    return {"fr_route_months": route_months(t),
            "fr_routes": {rid: {"id": rid, "route": name} for rid, name in ROUTES.items()},
            "fr_route_rules": {rid: {"id": rid, "text": text} for rid, text in ROUTE_RULES}}
