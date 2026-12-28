"""Seed data, reserving: claim development triangles by accident year for the two personal lines, and the reserve carried.

The triangles hold the history of the whole book. The claims system holds only the claims on a handler's desk today, so the
two are not the same figures. Three cells are planted, each for a case of SCENARIOS.md. Every record is simulated.
"""

from __future__ import annotations

from .company import C

from datetime import date, timedelta

AGES = [12, 24, 36, 48, 60, 72]
# The ultimate cost of each accident year, oldest first, and how much of it is paid or reported at each age.
BOOK = {
    "motor": {"ultimates": [412000, 436000, 458000, 471000, 495000, 520000],
              "paid": [0.46, 0.73, 0.87, 0.95, 0.985, 1.0], "incurred": [0.80, 0.93, 0.975, 0.995, 1.0, 1.0]},
    "home": {"ultimates": [268000, 301000, 287000, 322000, 340000, 355000],
             "paid": [0.38, 0.66, 0.83, 0.93, 0.98, 1.0], "incurred": [0.74, 0.90, 0.965, 0.99, 1.0, 1.0]},
}
WOBBLE = [0.0, 0.012, -0.009, 0.006, -0.011, 0.004]   # so that no two years develop alike
CARRIED_IBNR = {"motor": 150000.0, "home": 160000.0}


def build_reserving(today: date) -> dict:
    years = [today.year - 5 + n for n in range(6)]
    triangles = {}
    for n, (line, measure) in enumerate([("motor", "paid"), ("motor", "incurred"), ("home", "paid"), ("home", "incurred")], 1):
        book, rows = BOOK[line], {}
        for y, (year, ultimate) in enumerate(zip(years, book["ultimates"])):
            share = [min(1.0, s * (1 + WOBBLE[(y + a) % 6])) for a, s in enumerate(book[measure])]
            cells = [float(round(ultimate * s / 100) * 100) for s in share][: 6 - y]
            rows[str(year)] = [max(cells[: k + 1]) for k in range(len(cells))]   # cumulative, so it never falls
        tid = f"TRI-660{n}"
        # An accident year here is the 12 months that end on the valuation day of the year named, not a calendar year: so
        # the latest year is a complete year at 12 months on the day the triangle is valued, and every age is a whole one.
        # Valued on 29 February, a day most years do not have, the years end on the last day of February and begin on 1 March.
        leap_day = (today.month, today.day) == (2, 29)
        day_before = date(today.year - 1, 2, 28) if leap_day else date(today.year - 1, today.month, today.day)
        ends_on = "the last day of February" if leap_day else f"{today.day} {today:%B}"
        triangles[tid] = {"triangle_id": tid, "line": line, "measure": measure, "basis": "cumulative, by accident year",
                          "accident_year_is": (f"The 12 months that end on {ends_on} of the year named. Accident year "
                                               f"{today.year} runs from {day_before + timedelta(days=1):%d %B %Y} to {today:%d %B %Y}"
                                               ", so it is a complete year at 12 months on the valuation day."),
                          "valued_on": today.isoformat(), "ages_in_months": AGES, "rows": rows, "currency": C.currency}
    y = [str(v) for v in years]
    triangles["TRI-6603"]["rows"][y[1]][3] = triangles["TRI-6603"]["rows"][y[1]][2] - 6200.0     # home paid falls from 36 to 48 months
    triangles["TRI-6601"]["rows"][y[3]][2] = triangles["TRI-6602"]["rows"][y[3]][2] + 4800.0     # motor paid above incurred at 36 months
    triangles["TRI-6602"]["rows"][y[4]][1] = round(triangles["TRI-6602"]["rows"][y[4]][0] * 1.62, -2)   # one large motor loss reported late
    position = {"position_id": "RSV-6600", "what": "The reserve for claims incurred but not reported that the insurer carries, by line.",
                "carried_ibnr": dict(CARRIED_IBNR), "selection_drafts": [], "currency": C.currency}
    return {"rv_triangles": triangles, "rv_position": {"RSV-6600": position}}
