"""External data services: a vehicle register, a weather record, a watchlist and an address and property register."""

from __future__ import annotations

from ..company import C

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query

from ..common import Ctx, make_subapp, not_found, paged, reg
from ..seed_data_services import FROST_AT_OR_BELOW_C, HEAVY_RAIN_MM, STORM_GUST_KMH, TOWNS, WEATHER_DAYS
from ..seed_policy import long_date

KEY = "data"
TITLE = "External data services"
LINE = ("Four outside services the insurer looks things up in: a vehicle register, a weather record by town and day, a watchlist "
        "to screen names against, and an address and property register.")

LIMIT = Query(50, ge=1, le=200, description="How many rows to return in one page, from 1 to 200.")
OFFSET = Query(0, ge=0, description="How many rows to skip. Use next_offset of the last answer.")


def words_of(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def name_match(asked: str, held: str) -> tuple[int, str]:
    """How close two names are: 100 the same words, 85 one letter apart in one word, 70 all words of the shorter in the longer."""
    a, b = words_of(asked), words_of(held)
    if not a or not b:
        return 0, "none"
    if a == b:
        return 100, "exact"
    if len(a) == len(b):
        apart = [(x, y) for x, y in zip(a, b) if x != y]
        if len(apart) == 1:
            x, y = apart[0]
            if abs(len(x) - len(y)) <= 1 and (x.startswith(y[:-1]) or y.startswith(x[:-1]) or
                                               (len(x) == len(y) and sum(p != q for p, q in zip(x, y)) == 1)):
                return 85, "close"
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    if len(short) >= 2 and all(w in long_ for w in short):
        return 70, "partial"
    return 0, "none"


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description="Simulated. Four outside services that a real insurer buys or reads: a vehicle register, a "
                                  "weather record, a watchlist of sanctioned and other listed names, and an address and property "
                                  "register. None of them knows a policy or a claim: a reader sets what they say beside the "
                                  "insurer's own records. A difference is a point to raise with a person, never a finding "
                                  "against anybody. Every operation only reads.")
    d = lambda: ctx.store.data
    today = lambda: ctx.settings.insurer_today

    def iso_or_422(value: str, name: str) -> date:
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise HTTPException(422, f"The {name} {value} is not valid. Send it as YYYY-MM-DD, for example 2026-11-17.")

    @reg(app, "get", "/vehicles/{registration}", "get_vehicle_record", "Get what the vehicle register holds for a registration",
         "Read what the national vehicle register holds for one registration: make, model, year of manufacture, colour, fuel, "
         "the date the present keeper took it, the count of keepers before, the date its roadworthiness test runs to, a stolen "
         "marker when the police have recorded the vehicle as stolen (with the date recorded), and a write-off marker when an "
         "insurer has recorded one (with the category and the date). The register knows nothing of policies or claims. Set its "
         "answer beside the policy schedule and the claim yourself, and report a difference as a point for a person to check. "
         "404 when the register holds no vehicle with that registration: that is a fact to report, not an error to retry.")
    def get_vehicle_record(registration: str = Path(..., description="The registration as written on the policy schedule, for example MR-4417-K.")):
        v = d()["xd_vehicles"].get(registration.strip().upper())
        if not v:
            raise not_found("vehicle", registration, "The register holds no vehicle with that registration. Check the registration "
                                                     "on the policy schedule; if it is right, report that the register holds none.")
        test_until = date.fromisoformat(v["roadworthiness_test_valid_until"])
        return {**v, "roadworthiness_test_valid_on_the_insurer_date": test_until >= today(),
                "source": f"{C.country} vehicle register (simulated)", "read_on": today().isoformat()}

    def weather_view(w: dict) -> dict:
        frost = w["lowest_temperature_c"] <= FROST_AT_OR_BELOW_C
        storm = w["strongest_gust_kmh"] >= STORM_GUST_KMH
        heavy = w["rain_mm"] >= HEAVY_RAIN_MM
        said = [f"lowest temperature {w['lowest_temperature_c']:.1f} C ({'frost' if frost else 'no frost'})",
                f"strongest gust {w['strongest_gust_kmh']:.0f} km/h ({'storm force' if storm else 'not storm force'})",
                f"rain {w['rain_mm']:.1f} mm ({'heavy' if heavy else 'not heavy'})"]
        return {**w, "frost": frost, "storm": storm, "heavy_rain": heavy,
                "sentence": f"{w['town']}, {long_date(w['date'])}: " + "; ".join(said) + "."}

    def town_or_422(town: str) -> str:
        found = next((t for t in TOWNS if t.lower() == town.strip().lower()), None)
        if not found:
            raise HTTPException(422, f"The weather record holds no town named {town}. The towns are: {', '.join(TOWNS)}.")
        return found

    @reg(app, "get", "/weather", "get_weather_on_date", "Get the recorded weather in a town on a day",
         "Read what the weather record holds for one town on one day: the lowest and highest temperature, the rain, the strongest "
         "gust, and any warning that was in force. The record also says, worked out by the same test every time, whether there "
         f"was frost (lowest temperature at or below {FROST_AT_OR_BELOW_C:.0f} C), a storm (a gust of {STORM_GUST_KMH:.0f} km/h or "
         f"more) and heavy rain ({HEAVY_RAIN_MM:.0f} mm or more), with one sentence. Use those and judge no figure yourself. With "
         "days_before it also gives the days before, oldest first: use it for a loss that builds over nights, such as a frozen "
         f"pipe. The record covers the three towns of {C.country} for the {WEATHER_DAYS} days up to the insurer date. 404 for a day "
         "outside it. The weather on a day is a fact beside a claim, not a decision on it.")
    def get_weather_on_date(town: str = Query(..., description="The town: Marlow Reach, Tallowby or Port Ilvane."),
                            on: str = Query(..., description="The day, as YYYY-MM-DD."),
                            days_before: int = Query(0, ge=0, le=7, description="How many days before the day to give as well, from 0 to 7.")):
        town = town_or_422(town)
        day = iso_or_422(on, "date")
        rows = [w for w in d()["xd_weather"].values() if w["town"] == town and
                0 <= (day - date.fromisoformat(w["date"])).days <= days_before]
        if not any(w["date"] == on for w in rows):
            raise not_found("weather record", f"{town} on {on}", f"The record covers the {WEATHER_DAYS} days up to {today().isoformat()}.")
        rows.sort(key=lambda w: w["date"])
        view = [weather_view(w) for w in rows]
        return {"town": town, "on": on, "day": view[-1], "days_before": view[:-1],
                "frost_on_any_of_these_days": any(v["frost"] for v in view),
                "source": f"{C.country} weather record (simulated)", "read_on": today().isoformat()}

    @reg(app, "get", "/weather/warnings", "list_weather_warnings", "List the weather warnings that were in force",
         "List the days on which a weather warning was in force, newest first, for one town or for all three: the town, the day, "
         "the kind (storm or frost), the level and the text. Use it to find whether several claims of the same days share one "
         "cause. The list is paged: the answer gives count, total, limit, offset and next_offset, which is empty on the last page.")
    def list_weather_warnings(town: str | None = Query(None, description="Only this town. Leave out for all three."),
                              limit: int = LIMIT, offset: int = OFFSET):
        town = town_or_422(town) if town else None
        rows = [{"town": w["town"], "date": w["date"], **w["warning"]} for w in d()["xd_weather"].values()
                if w["warning"] and (town is None or w["town"] == town)]
        rows.sort(key=lambda r: (r["date"], r["town"]), reverse=True)
        return paged(rows, limit, offset)

    @reg(app, "get", "/screening", "screen_name", "Screen a name against the watchlist",
         "Screen the name of a person or an organisation against the watchlist of sanctioned persons, politically exposed persons "
         "and other listed names. Do this before a payment to a payee. The answer gives the result (no_match, or "
         "possible_match when one entry or more is close), and each entry found with a match score: 100 when every word of the "
         "name is the same, 85 when one word is one letter apart, 70 when all the words of the shorter name are in the longer. "
         "For each entry it sets beside the name what else was sent, the year of birth and the town, and says whether each "
         "agrees, differs or was not sent. A name alone is weak: two people share a name. The answer never says that the person "
         "is the listed person. A possible_match goes to the compliance officer, who decides; no payment is made on it meanwhile. "
         "Always HTTP 200: no_match is an answer, not an error.")
    def screen_name(name: str = Query(..., min_length=2, description="The full name to screen, as the insurer's record holds it."),
                    kind: Literal["person", "organisation"] = Query("person", description="person or organisation."),
                    year_of_birth: int | None = Query(None, ge=1900, le=2026, description="The person's year of birth, when the insurer holds it."),
                    town: str | None = Query(None, description="The town of the person or organisation, when the insurer holds it.")):
        found = []
        for e in d()["xd_watchlist"].values():
            if e["kind"] != kind:
                continue
            score, how = max((name_match(name, held) for held in [e["name"], *e["also_known_as"]]), key=lambda m: m[0])
            if not score:
                continue

            def beside(sent, held):
                if sent is None:
                    return "not_sent"
                if held is None:
                    return "not_held_on_the_entry"
                return "agrees" if str(sent).strip().lower() == str(held).strip().lower() else "differs"

            found.append({"entry_id": e["entry_id"], "name_on_the_list": e["name"], "list": e["list"], "category": e["category"],
                          "match_score": score, "name_match": how,
                          "year_of_birth": {"sent": year_of_birth, "on_the_entry": e["year_of_birth"], "result": beside(year_of_birth, e["year_of_birth"])},
                          "town": {"sent": town, "on_the_entry": e["town"], "result": beside(town, e["town"])}})
        found.sort(key=lambda m: (-m["match_score"], m["entry_id"]))
        result = "possible_match" if found else "no_match"
        return {"screened": {"name": name, "kind": kind, "year_of_birth": year_of_birth, "town": town}, "result": result,
                "matches": found, "entries_screened": sum(1 for e in d()["xd_watchlist"].values() if e["kind"] == kind),
                "what_to_do": ("Refer to the compliance officer, who decides. Make no payment to this payee meanwhile."
                               if found else "No entry is close to this name."),
                "source": "Watchlist screening service (simulated)", "screened_on": today().isoformat()}

    @reg(app, "get", "/screening/entries/{entry_id}", "get_watchlist_entry", "Get one entry of the watchlist",
         "Read one entry of the watchlist in full: the kind (person or organisation), the name and the other names it is known "
         "by, the year of birth, the town and country, the list it is on, the category (sanctions, politically_exposed_person or "
         "adverse_record), the date it was listed and the reason given. Use it to set an entry beside the insurer's record of a "
         "person, field by field.")
    def get_watchlist_entry(entry_id: str = Path(..., description="Entry id, for example WLE-9701.")):
        e = d()["xd_watchlist"].get(entry_id)
        if not e:
            raise not_found("watchlist entry", entry_id, "Use screen_name to find entries.")
        return {**e, "read_on": today().isoformat()}

    @reg(app, "get", "/addresses", "find_address", "Find an address in the address register",
         "Find addresses in the address and property register from free text: a street, a house number and street, or a town. "
         "This is the first of two steps: it gives candidates, each with a property id, the address in its standard form and "
         "the match (exact when the text is the whole street line, partial otherwise). get_property_record then reads one. No "
         "candidate means the register holds no such address, which is a fact to report. The list is paged.")
    def find_address(text: str = Query(..., min_length=3, description="A street line or part of an address, for example 3 Chandlers Quay."),
                     limit: int = LIMIT, offset: int = OFFSET):
        asked = words_of(text.split(",")[0])
        rows = []
        for p in sorted(d()["xd_properties"].values(), key=lambda p: p["property_id"]):
            held = words_of(p["address"])
            if all(w in held for w in asked):
                rows.append({"property_id": p["property_id"], "address": p["address"],
                             "match": "exact" if asked == words_of(p["street"]) else "partial"})
        rows.sort(key=lambda r: (r["match"] != "exact", r["property_id"]))
        return paged(rows, limit, offset, text=text)

    @reg(app, "get", "/properties/{property_id}", "get_property_record", "Get what the property register holds for one property",
         "Read what the address and property register holds for one property: the address, the kind (house or flat), the "
         "recorded use (owner_occupied, second_home or short_term_let), the year built, the walls and the roof, the flood band "
         "(very_low, low, medium or high) and the date it was last sold. The register knows nothing of policies. A recorded use "
         "other than owner_occupied on a home insured as the policyholder's own home is a point to raise with an underwriter, "
         "with the record's id: the register may be out of date, and a person decides.")
    def get_property_record(property_id: str = Path(..., description="Property id from find_address, for example PRP-9801.")):
        p = d()["xd_properties"].get(property_id)
        if not p:
            raise not_found("property", property_id, "Use find_address with the street line to find property ids.")
        return {**p, "source": f"{C.country} address and property register (simulated)", "read_on": today().isoformat()}

    return app
