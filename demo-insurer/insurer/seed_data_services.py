"""Seed data, external data services: what four outside services hold. A vehicle register, a weather record,
a watchlist to screen names against, and an address and property register.

None of them belongs to the insurer and none knows a policy or a claim: a reader sets what they say beside the insurer's own
records. Every record is simulated. Most agree with the insurer's records; a few differ, each for a case of SCENARIOS.md.
"""

from __future__ import annotations

from .company import C

from datetime import date, timedelta

from .seed_policy import d_ago, endorsements_that_change, schedule_on

TOWNS = ["Marlow Reach", "Tallowby", "Port Ilvane"]
WEATHER_DAYS = 60
FROST_AT_OR_BELOW_C = 0.0
STORM_GUST_KMH = 75.0
HEAVY_RAIN_MM = 25.0
COLOURS = ["grey", "blue", "white", "red", "black", "silver", "green"]

WATCHLIST = [
    {"entry_id": "WLE-9701", "kind": "person", "name": "Evander Pollock", "also_known_as": ["E. J. Pollock"], "year_of_birth": 1968,
     "town": "Port Ilvane", "country": C.country, "list": f"{C.country} financial sanctions list", "category": "sanctions",
     "listed_ago": 210, "reason": f"Named in a freezing order of the {C.country} Treasury."},
    {"entry_id": "WLE-9702", "kind": "person", "name": "Hollis Varden", "also_known_as": [], "year_of_birth": 1949,
     "town": "Hartsfell", "country": "Quenmark", "list": "Quenmark public office holders", "category": "politically_exposed_person",
     "listed_ago": 900, "reason": "A former regional treasurer in Quenmark."},
    {"entry_id": "WLE-9703", "kind": "organisation", "name": "Quarry Bank Motors Holdings", "also_known_as": ["QBM Holdings"],
     "year_of_birth": None, "town": "Brevnia", "country": "Quenmark", "list": f"{C.country} financial sanctions list",
     "category": "sanctions", "listed_ago": 400, "reason": f"Named in a freezing order of the {C.country} Treasury."},
    {"entry_id": "WLE-9704", "kind": "person", "name": "Tobin Halewoode", "also_known_as": [], "year_of_birth": 1975,
     "town": "Cinder Quay", "country": C.country, "list": f"{C.country} disqualified directors", "category": "adverse_record",
     "listed_ago": 1300, "reason": "Disqualified as a company director for five years."},
]

# What the insurer's own records say about the people screened, so that a strong match has something to agree with.
YEARS_OF_BIRTH = {"Evander Pollock": 1968, "Hollis Varden": 1987}


def _cars_to_date(policy: dict, today: date) -> list[tuple[dict, bool, str | None]]:
    """The schedule of one policy at the start of the period and after each endorsement in effect by the insurer date, oldest
    first: the last one is the schedule as it stands on the insurer date. Each comes with whether its car is the one the
    policy started the period with and, for another car, with the day an endorsement put it on the policy. An endorsement
    that changes the registration alone is the same car with a new number plate, and one that changes the vehicle alone
    corrects what the schedule said of the same car. One that changes both puts another car on the policy. Whatever an
    endorsement changes, a schedule that names a registration and a vehicle it named together before, word for word, names
    the car it named then: that is how a car is put back. A car put back with other words for the vehicle than before is
    read as another car, because it cannot be told from a new car that takes over the number plate."""
    on = today.isoformat()
    cars = [(policy["schedule"], True, None)]
    named = {(policy["schedule"]["registration"], policy["schedule"]["insured_vehicle"]): (True, None)}
    for day in sorted({e["effective"] for e in endorsements_that_change(policy) if e["effective"] <= on}):
        before, first, since = cars[-1]
        after = schedule_on(policy, day)
        car = (after["registration"], after["insured_vehicle"])
        if car in named:      # a registration and a vehicle the schedule named together before: the car it named then
            first, since = named[car]
        elif after["registration"] != before["registration"] and after["insured_vehicle"] != before["insured_vehicle"]:
            first, since = False, day
        named[car] = (first, since)
        cars.append((after, first, since))
    return cars


def _vehicle(policy: dict, sched: dict, n: int, today: date, since: str | None = None) -> dict:
    text, year = sched["insured_vehicle"].rsplit(",", 1)
    words = text.split()
    make, model = " ".join(words[:2]), " ".join(words[2:])
    # The holder had the car before the policy on it started: the keeper date is never after the start of the period. A car
    # an endorsement put on the policy later is kept from the day it came on the policy (since).
    insured_from = (date.fromisoformat(policy["period_start"]) - timedelta(days=9 + n % 20)).isoformat()
    return {"registration": sched["registration"], "make": make, "model": model, "year_of_manufacture": int(year),
            "colour": COLOURS[n % len(COLOURS)], "fuel": "petrol" if n % 3 else "diesel",
            "keeper_since": since or min(d_ago(today, 200 + 37 * (n % 9)), insured_from), "keepers_before": n % 3,
            "stolen_marker": None, "write_off_marker": None, "roadworthiness_test_valid_until": d_ago(today, -(40 + 23 * (n % 11)))}


def build_vehicles(today: date, policies: dict, claims: dict) -> dict:
    """The register is read on the insurer date, so the car of a policy is the one on its schedule as it stands on that date
    (schedule_on), not the one at the start of the period. A claim reads the schedule on the date of its loss, which can name
    an earlier car or registration: the register does not forget a registration, so every registration the schedule has named
    up to the insurer date is held, and a marker for a loss goes on the car the schedule named on the date of the loss.
    One registration is one record. An endorsement that changes the vehicle and keeps the registration is read as a
    correction: the record holds the vehicle as the schedule names it on the insurer date, and a claim with an earlier loss
    date reads the vehicle as it was written then. A case of the build (POL-2025, POL-2022, POL-2728) is a fact about one
    car: it stays on the car its policy started the period with, under every number plate that car has had, whatever car an
    endorsement puts on the policy later. A policy listed later that names the same number plate with other words for the
    vehicle names another car, and the record is that car's, with no case. A car an endorsement puts on the policy is kept
    by the holder from that day."""
    out, first_car_of, named_last = {}, {}, {}
    motor = [p for p in policies.values() if p["product"] == "private_motor"]
    for n, policy in enumerate(motor):   # in the order the policy system lists them
        for sched, first, since in _cars_to_date(policy, today):   # a registration named twice keeps the latest vehicle beside it
            v = _vehicle(policy, sched, n, today, since)
            out[v["registration"]] = v
            # by policy: another policy can name the same car. The words are kept to tell that car from another one
            first_car_of[policy["policy_id"], v["registration"]] = sched["insured_vehicle"] if first else None
            named_last[v["registration"]] = sched["insured_vehicle"]
    # the records of the car each policy started the period with: one for each number plate that car has had. A record
    # that a policy listed later wrote with other words for the vehicle is another car on that number plate: no case goes on it
    started_with = {p["policy_id"]: [] for p in motor}
    for (policy_id, registration), vehicle in first_car_of.items():
        if vehicle is not None and named_last[registration] == vehicle:
            started_with[policy_id].append(out[registration])
    # A theft reported to the police carries a stolen marker from the day after the loss. One theft has none.
    for claim in claims.values():
        if claim["claim_type"] == "motor_theft" and claim["claim_id"] != "CLM-4032" and claim["policy_id"] in started_with:
            marked = (date.fromisoformat(claim["loss_date"]) + timedelta(days=1)).isoformat()
            taken = out.get(schedule_on(policies[claim["policy_id"]], claim["loss_date"])["registration"])
            if taken is not None:
                taken["stolen_marker"] = {"recorded_on": marked, "recorded_by": f"{C.country} police", "status": "not recovered"}
    # POL-2025: the register holds a car two years older than the schedule said at the start of the period. It is a fact of
    # the car, so a schedule corrected to that year agrees with the register.
    older = int(policies["POL-2025"]["schedule"]["insured_vehicle"].rsplit(",", 1)[1]) - 2
    for v in started_with["POL-2025"]:
        v["year_of_manufacture"] = older
    # POL-2022, bought days before the loss: the register holds an earlier write-off and a keeper change after the loss.
    for v in started_with["POL-2022"]:
        v["write_off_marker"] = {"category": "repairable_structural_damage", "recorded_on": d_ago(today, 420),
                                 "recorded_by": "another insurer"}
        v["keepers_before"] = 3
    # POL-2728: bought new on the day the policy started (the bill of sale of CLM-6209), so the holder is the first keeper
    # and the first roadworthiness test falls due three years on.
    bought = date.fromisoformat(policies["POL-2728"]["period_start"])
    for v in started_with["POL-2728"]:
        v.update(keeper_since=bought.isoformat(), keepers_before=0,
                 roadworthiness_test_valid_until=bought.replace(year=bought.year + 3).isoformat())
    # A car first kept more than a year after it was made had a keeper before.
    for v in out.values():
        if v["keepers_before"] == 0 and int(v["keeper_since"][:4]) > v["year_of_manufacture"] + 1:
            v["keepers_before"] = 1
    # A vehicle the insurer does not insure: the other car of CLM-4005 and the van of LR-3004.
    out["PI-4471-V"] = {"registration": "PI-4471-V", "make": "Harrow Dale", "model": "panel van", "year_of_manufacture": 2017,
                        "colour": "white", "fuel": "diesel", "keeper_since": d_ago(today, 800), "keepers_before": 1,
                        "stolen_marker": None, "write_off_marker": None, "roadworthiness_test_valid_until": d_ago(today, 25)}
    return out


def _day(town_n: int, ago: int) -> dict:
    """An ordinary late-autumn day, the same on every start: figures from the town and the count of days alone."""
    k = (ago * 7 + town_n * 11) % 13
    low = round(2.0 + (k % 7) - (1.5 if town_n == 0 else 0.0), 1)
    return {"lowest_temperature_c": max(low, 1.0), "highest_temperature_c": round(max(low, 1.0) + 5.0 + (k % 4), 1),
            "rain_mm": round(((ago * 5 + town_n * 3) % 9) * 1.5, 1), "strongest_gust_kmh": float(22 + (ago * 3 + town_n * 5) % 30),
            "warning": None}


def build_weather(today: date, policies: dict, claims: dict) -> dict:
    out = {}
    for town_n, town in enumerate(TOWNS):
        for ago in range(WEATHER_DAYS + 1):
            day = d_ago(today, ago)
            out[f"WX-{town_n + 1}-{day}"] = {"town": town, "date": day, **_day(town_n, ago)}

    def at(claim_id: str, shift: int = 0) -> dict:
        claim = claims[claim_id]
        town = policies[claim["policy_id"]]["address"].split(",")[1].strip()
        day = (date.fromisoformat(claim["loss_date"]) - timedelta(days=shift)).isoformat()
        return out[f"WX-{TOWNS.index(town) + 1}-{day}"]

    # CLM-4030, a branch fell in a storm: the record holds a storm in that town on that day.
    at("CLM-4030").update(strongest_gust_kmh=96.0, rain_mm=31.5,
                          warning={"kind": "storm", "level": "amber", "text": "Gusts of 90 to 100 km/h across Port Ilvane."})
    # CLM-4028, slid on ice: the record holds no frost in that town on that day or the night before.
    at("CLM-4028").update(lowest_temperature_c=6.0, highest_temperature_c=11.5, rain_mm=0.0)
    at("CLM-4028", 1).update(lowest_temperature_c=5.5, highest_temperature_c=10.0)
    # CLM-4010, a pipe burst in the loft of an empty home: three nights of hard frost before the loss.
    for shift, low in ((0, -4.5), (1, -6.0), (2, -3.0)):
        at("CLM-4010", shift).update(lowest_temperature_c=low, highest_temperature_c=round(low + 4.5, 1), rain_mm=0.0,
                                     warning={"kind": "frost", "level": "yellow", "text": "Hard frost overnight."})
    # The claims of the investigations desk that name the weather: the record holds what each says.
    at("CLM-6202").update(rain_mm=28.5)   # the car left the road in heavy rain
    at("CLM-6106").update(rain_mm=26.5)   # the road was wet after heavy rain
    at("CLM-6213").update(strongest_gust_kmh=82.0, rain_mm=18.0,   # the harbour wall was overtopped in the storm
                          warning={"kind": "storm", "level": "yellow", "text": "Gales and high water on the Port Ilvane waterfront."})
    at("CLM-6101").update(strongest_gust_kmh=80.0,   # a branch fell on the parked car in a storm
                          warning={"kind": "storm", "level": "yellow", "text": "Gusts of 75 to 85 km/h across Marlow Reach."})
    return out


def build_properties(today: date, policies: dict) -> dict:
    out = {}
    homes = [p for p in policies.values() if p["product"] == "home"]
    for n, policy in enumerate(homes):   # in the order the policy system lists them
        address = policy["schedule"]["insured_home"]
        street, town = [part.strip() for part in address.split(",")[:2]]
        pid = f"PRP-{9801 + n}"
        out[pid] = {"property_id": pid, "address": address, "street": street, "town": town, "country": C.country,
                    "kind": "house" if n % 4 else "flat", "use": "owner_occupied", "year_built": 1936 + (n * 7) % 80,
                    "walls": "brick" if n % 5 else "timber frame", "roof": "tile" if n % 3 else "slate",
                    "flood_band": ["very_low", "low", "low", "medium"][n % 4], "last_sold_on": d_ago(today, 500 + 211 * (n % 13))}
    by_policy = {p["policy_id"]: next(r for r in out.values() if r["address"] == p["schedule"]["insured_home"]) for p in homes}
    by_policy["POL-2024"]["use"] = "short_term_let"      # the home of CLM-4019, let to paying guests
    by_policy["POL-2020"]["use"] = "second_home"         # the home of CLM-4016, empty for long periods
    by_policy["POL-2012"]["flood_band"] = "high"
    return out


def build_watchlist(today: date) -> dict:
    return {e["entry_id"]: {**{k: v for k, v in e.items() if k != "listed_ago"}, "listed_on": d_ago(today, e["listed_ago"])}
            for e in WATCHLIST}


def build_data_services(today: date, policies: dict, claims: dict) -> dict:
    return {"xd_vehicles": build_vehicles(today, policies, claims), "xd_weather": build_weather(today, policies, claims),
            "xd_properties": build_properties(today, policies), "xd_watchlist": build_watchlist(today)}
