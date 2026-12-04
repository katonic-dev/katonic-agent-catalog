"""The retail system's pump price checks: for an approved price file, the time it takes effect and the price of each grade,
and for each service station the price each grade's pumps and price sign show, with the time each was set; with the
price rules PPR-1 to PPR-4.

Every date is built from the company date. The right answers in scenarios/retail.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

PRICE_RULES = [
    ("PPR-1", "Pumps", "From the time the approved price file takes effect, each grade's pumps at each station show the "
                       "file's price for that grade."),
    ("PPR-2", "Price sign", "From the same time, each station's price sign shows the file's price for each grade."),
    ("PPR-3", "Since when", "A price that differs is dated from the time it was set at the station, or from the time the file "
                            "took effect when it was set before then."),
    ("PPR-4", "Grades covered", "The rules cover the grades the price file prices. A grade a station sells that the file "
                                "does not price is not judged by them."),
]


def checks(today: date) -> dict:
    def grade(name, pump, pump_set, sign, sign_set):
        return {"grade": name, "pump_price": pump, "pump_set_at": pump_set, "sign_price": sign, "sign_set_at": sign_set}

    def check(cid, file_id, eff, checked, prices, stations):
        return {"id": cid, "price_file": file_id, "effective_at": eff, "checked_at": checked, "currency": "USD",
                "prices": prices, "stations": [{"site_id": s, "grades": g} for s, g in stations]}

    e1, c1 = at(today, 2, "06:00"), at(today, 2, "09:00")
    p1 = {"unleaded": "1.689", "super unleaded": "1.799", "diesel": "1.729"}
    s1 = at(today, 2, "05:40")
    e2, c2 = at(today, 1, "06:00"), at(today, 1, "10:30")
    p2 = {"unleaded": "1.659", "super unleaded": "1.769", "diesel": "1.709"}
    s2 = at(today, 1, "05:45")
    e3, c3 = at(today, 0, "06:00"), at(today, 0, "08:15")
    p3 = {"unleaded": "1.649", "super unleaded": "1.759", "diesel": "1.699"}
    s3 = at(today, 0, "05:50")
    return {c["id"]: c for c in [
        check("PCK-2501", "APF-3101", e1, c1, p1, [
            ("SIT-8001", [grade("unleaded", "1.689", s1, "1.689", s1), grade("super unleaded", "1.799", s1, "1.799", s1),
                          grade("diesel", "1.729", s1, "1.729", s1)]),
            ("SIT-8002", [grade("unleaded", "1.689", e1, "1.689", e1), grade("diesel", "1.729", e1, "1.729", e1)]),
        ]),
        check("PCK-2502", "APF-3102", e2, c2, p2, [
            ("SIT-8001", [grade("unleaded", "1.659", s2, "1.659", s2), grade("super unleaded", "1.769", s2, "1.769", s2),
                          grade("diesel", "1.709", s2, "1.709", s2)]),
            ("SIT-8003", [grade("unleaded", "1.659", s2, "1.689", at(today, 2, "05:40")),
                          grade("diesel", "1.729", at(today, 2, "05:40"), "1.709", s2)]),
            ("SIT-8004", [grade("unleaded", "1.669", at(today, 1, "07:20"), "1.659", s2),
                          grade("diesel", "1.709", s2, "1.709", s2)]),
        ]),
        check("PCK-2503", "APF-3103", e3, c3, p3, [
            ("SIT-8003", [grade("unleaded", "1.649", s3, "1.649", s3), grade("diesel", "1.699", s3, "1.699", s3),
                          grade("autogas", "0.899", at(today, 6, "06:00"), "0.899", at(today, 6, "06:00"))]),
        ]),
    ]}


def build(today: date) -> dict:
    return {
        "rt_price_checks": checks(today),
        "rt_price_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in PRICE_RULES},
    }
