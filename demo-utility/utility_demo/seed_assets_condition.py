"""Assets, part 2: inspection rounds, the condition record of each asset inspected, and the condition rules AC-1 to AC-6.

An inspection round lists the assets due in it, what the inspector found on each (each finding with a grade from 1, good,
to 5, poor) or why an asset was not inspected. The condition record of an asset holds what lasts between rounds: the year
installed where no other record holds it, the inspection interval and due date, the test results (oil tests of a
transformer, outlet pressure tests of a gas governor) and the failures recorded on it. Bursts that the outage system
holds as outages are read from there; earlier failures are held here, each with its date.

The system works out the health index and the rule that applies; nothing here raises a work order or changes an asset.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_date

# ------------------------------------------------------------------ the condition rules and the health index method
RULES = [  # id, order the system applies it in, mark, title, the rule, how the system judges it
    ("AC-4", 1, "replace", "Water main with repeated bursts",
     "A water main with three or more bursts in the last 36 months is to be replaced, whatever its health index.",
     "The system counts the bursts on the main from the date 36 months before the utility date up to the utility date, the "
     "outages of the outage system on the main and the failures held on its condition record. Three or more: replace."),
    ("AC-5", 2, "inspection overdue", "Inspection overdue",
     "An asset past its inspection date and not inspected is marked inspection overdue, with the days.",
     "An asset the round did not inspect whose inspection due date is before the utility date is overdue, by the days from "
     "the due date to the utility date. Due exactly on the utility date is not overdue."),
    ("AC-6", 3, "cannot be told", "No test result held",
     "Where an asset's class needs a test and no test result is held, the health index cannot be told.",
     "Distribution transformers need an oil test and gas governors an outlet pressure test. With no result of that test held, "
     "the index is not worked out and the asset is marked cannot be told."),
    ("AC-1", 4, "replace", "Poor condition, or index 4 and getting worse",
     "An asset with health index 5, or health index 4 with a rising test result, is to be replaced.",
     "Index 5: replace. Index 4 and the test series is rising (at least three results of the same test in date order, each "
     "higher than the one before; an equal result is not rising): replace."),
    ("AC-2", 5, "refurbish", "Index 4",
     "An asset with health index 4 and no rising test result is to be refurbished.",
     "Index 4 and AC-1 does not apply: refurbish."),
    ("AC-3", 6, "monitor", "Index 1 to 3",
     "An asset with health index 1, 2 or 3 is monitored at its next inspection.",
     "Index 1, 2 or 3 and no rule before it applies: monitor. A rising test series does not change this: AC-1 asks for index 4 "
     "or 5."),
]
RULE_ORDER = [r[0] for r in sorted(RULES, key=lambda r: r[1])]

TEST_NEEDED = {"distribution transformer": "oil test", "gas governor": "outlet pressure test", "pole": None, "water main": None}

# Grade bands of a test: (grade, lower bound). A value exactly on a lower bound takes that band's grade.
TEST_BANDS = {
    "oil test": {"measure": "acetylene", "unit": "ppm", "bands": [(1, 0), (2, 1), (3, 3), (4, 10), (5, 35)]},
    "outlet pressure test": {"measure": "deviation from the set pressure", "unit": "percent",
                             "bands": [(1, 0), (2, 2), (3, 5), (4, 10), (5, 20)]},
}

HEALTH_INDEX_METHOD = {
    "scale": "1 (good) to 5 (poor)",
    "how_it_is_worked_out": (
        "The health index is the highest grade among the inspector's findings at the latest inspection and, for a class that "
        "needs a test, the grade of the latest result of that test. The grade of a test result comes from its band."),
    "test_needed_by_class": {k: (v or "none") for k, v in TEST_NEEDED.items()},
    "test_bands": [
        {"test": name, "measure": spec["measure"], "unit": spec["unit"],
         "bands": [{"grade": g, "from": low, "below": (spec["bands"][i + 1][1] if i + 1 < len(spec["bands"]) else None)}
                   for i, (g, low) in enumerate(spec["bands"])]}
        for name, spec in TEST_BANDS.items()],
    "exactly_on_a_band_edge": "A value exactly on the lower bound of a band takes that band's grade (10 ppm of acetylene is grade 4).",
    "rising": "At least three results of the same test in date order, each higher than the one before. An equal result is not rising.",
    "failure_window": "Failures count from the date 36 months before the utility date, that date included, up to the utility date.",
    "order_the_rules_are_applied_in": RULE_ORDER,
    "order_sentence": ("Each asset gets one rule, the first that applies in this order: AC-4, AC-5, AC-6, AC-1, AC-2, AC-3. "
                       "The rules after it that would also apply are listed as set aside."),
}


def add_months(iso: str, months: int) -> str:
    """The same day of the month, months later (earlier when negative); the last day of a shorter month when the day is not there."""
    day = date.fromisoformat(iso[:10])
    m = day.month - 1 + months
    year, month = day.year + m // 12, m % 12 + 1
    last = [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    return date(year, month, min(day.day, last)).isoformat()


def _test(today, test, days_ago, value, sample_ref) -> dict:
    spec = TEST_BANDS[test]
    return {"test": test, "taken_on": d_ago(today, days_ago), "measure": spec["measure"], "unit": spec["unit"], "value": value,
            "sample_ref": sample_ref, "tested_by": "the utility's oil and gas laboratory"}


def _failure(today, days_ago, what, back_at) -> dict:
    when = at(today, days_ago, back_at)
    return {"kind": "burst", "on": when[:10], "what": what, "supply_restored_at": when,
            "recorded_by": "the water network controller"}


def _finding(text, grade) -> dict:
    return {"finding": text, "grade": grade}


def _condition_record(asset_id, asset_class, *, interval, last_inspected_on, year_installed=None, tests=(), failures=(),
                      last_inspection=None) -> dict:
    return {"id": f"CR-{asset_id}", "asset_id": asset_id, "asset_class": asset_class, "year_installed": year_installed,
            "inspection_interval_months": interval, "last_inspected_on": last_inspected_on,
            "next_inspection_due_on": add_months(last_inspected_on, interval), "last_inspection": last_inspection,
            "tests": list(tests), "failures": list(failures)}


def _entry(asset_id, inspected_on, findings=(), note="", reason=None) -> dict:
    return {"asset_id": asset_id, "inspected": inspected_on is not None, "inspected_on": inspected_on,
            "inspected_by": "the asset inspector" if inspected_on else None, "findings": list(findings), "note": note,
            "not_inspected_because": reason}


def _round(rid, title, regions, started, closed, entries) -> dict:
    return {"id": rid, "title": title, "regions": list(regions), "status": "closed", "started_on": started[:10],
            "closed_at": closed, "inspector": "the asset inspector", "assets": entries}


def build_assets_condition(today: date) -> dict:
    def day(n: int) -> str:
        return d_ago(today, n)

    records, rounds = {}, {}

    def keep(rec):
        records[rec["id"]] = rec

    # ---------------------------------------------------------------- INS-311
    gov_due = day(47)
    gov_last = add_months(gov_due, -12)
    ins311 = [
        _entry("TX-622", day(10), [_finding("Light oil weeping at the drain valve", 2),
                                   _finding("Breather silica gel two thirds spent", 2)],
               note="Oil sample taken for the laboratory."),
        _entry("PL-3307", day(4), [_finding("Cross-arm split at the east end, with decay around the split", 3),
                                   _finding("Boundary tree regrown to within 1.5 m of the conductors", 3)]),
        _entry("WM-804", day(6), [_finding("Repair clamps from earlier bursts found at three points", 3),
                                  _finding("Heavy tuberculation seen at the hydrant tapping", 3)],
               note="Surface and valve survey; the main was not cut into."),
        _entry("GOV-902", None, reason=(f"The governor kiosk at Beacon Hill could not be opened on {long_date(day(12))}, because "
                                        "the lock had been changed and no key was held.")),
        _entry("TX-624", day(8), [_finding("Tank paint weathered, no corrosion through", 2),
                                  _finding("Sampling valve seized, so no oil sample was taken", 2)]),
        _entry("TX-621", day(9), [_finding("Minor oil staining on the tank base", 2), _finding("Earth connection sound", 1)],
               note="Oil sample taken for the laboratory."),
    ]
    rounds["INS-311"] = _round("INS-311", "Marlow Reach condition round, with the Beacon Hill gas governor",
                               ["Marlow Reach", "Port Ilvane"], at(today, 26, "08:00"), at(today, 3, "16:00"), ins311)

    keep(_condition_record("TX-622", "distribution transformer", interval=12, last_inspected_on=day(10), year_installed=1979,
                           tests=[_test(today, "oil test", 730, 2.4, "OS-2201"), _test(today, "oil test", 370, 6.8, "OS-2477"),
                                  _test(today, "oil test", 10, 14.2, "OS-2915")]))
    keep(_condition_record("PL-3307", "pole", interval=12, last_inspected_on=day(4)))
    keep(_condition_record("WM-804", "water main", interval=24, last_inspected_on=day(6), failures=[
        _failure(today, 190, "Burst on the main under Kiln Street; water supply off to the street while a clamp was fitted.", "15:20"),
        _failure(today, 455, "Burst on the main at the hydrant tapping, Kiln Street; a clamp was fitted.", "13:05"),
        _failure(today, 820, "Burst on the main under the Kiln Street crossing; a clamp was fitted.", "18:40"),
        _failure(today, 1240, "Burst on the main at Kiln Street; a length of the main was relined.", "16:10"),
    ]))
    keep(_condition_record("GOV-902", "gas governor", interval=12, last_inspected_on=gov_last, year_installed=1998,
                           tests=[_test(today, "outlet pressure test", (today - date.fromisoformat(gov_last)).days, 1.5, "GP-0912")],
                           last_inspection={"on": gov_last, "findings": [_finding("Regulator diaphragm in good order", 1),
                                                                         _finding("Kiosk door hinge corroded", 2)]}))
    keep(_condition_record("TX-624", "distribution transformer", interval=12, last_inspected_on=day(8), year_installed=2009))
    keep(_condition_record("TX-621", "distribution transformer", interval=12, last_inspected_on=day(9), year_installed=1995,
                           tests=[_test(today, "oil test", 740, 0.3, "OS-2188"), _test(today, "oil test", 375, 0.5, "OS-2469"),
                                  _test(today, "oil test", 9, 0.8, "OS-2917")]))

    # ---------------------------------------------------------------- INS-312, a plain round
    ins312 = [
        _entry("TX-651", day(30), [_finding("Tank and fins clean", 1), _finding("Low voltage cable box sealing worn", 2)]),
        _entry("PL-3312", day(28), [_finding("Pole top weathered, sound when tested with the hammer", 3)]),
        _entry("WM-805", day(25), [_finding("Valve chambers dry", 2), _finding("Surface settlement over the earlier repair", 3)]),
    ]
    rounds["INS-312"] = _round("INS-312", "Tallowby condition round", ["Tallowby"], at(today, 34, "08:00"), at(today, 20, "15:30"),
                               ins312)
    keep(_condition_record("TX-651", "distribution transformer", interval=12, last_inspected_on=day(30), year_installed=2001,
                           tests=[_test(today, "oil test", 400, 0.5, "OS-2402"), _test(today, "oil test", 31, 0.4, "OS-2860")]))
    keep(_condition_record("PL-3312", "pole", interval=12, last_inspected_on=day(28)))
    keep(_condition_record("WM-805", "water main", interval=24, last_inspected_on=day(25)))

    # ---------------------------------------------------------------- the assets of the arrivals, held between rounds
    keep(_condition_record("TX-652", "distribution transformer", interval=12, last_inspected_on=day(350), year_installed=2004,
                           tests=[_test(today, "oil test", 350, 0.7, "OS-2511")]))
    keep(_condition_record("PL-3302", "pole", interval=12, last_inspected_on=day(340)))
    keep(_condition_record("WM-801", "water main", interval=24, last_inspected_on=day(700)))

    rules = {}
    for rid, order, mark, title, text, how in RULES:
        rules[rid] = {"id": rid, "order": order, "title": title, "text": text, "mark": mark, "how_it_is_judged": how}
    rules = {rid: rules[rid] for rid in ("AC-1", "AC-2", "AC-3", "AC-4", "AC-5", "AC-6")}
    return {"am_inspection_rounds": rounds, "am_condition_records": records, "am_condition_rules": rules}


def counts(d: dict) -> dict:
    return {"inspection rounds closed": sum(1 for r in d.get("am_inspection_rounds", {}).values() if r.get("status") == "closed")}


# ------------------------------------------------------------------ arrivals: a round closes
_TEMPLATES = [  # title, region, asset, findings
    ("Tallowby Down transformer round", "Tallowby", "TX-652",
     [("Tank and fins clean", 1), ("Breather silica gel half spent", 2)]),
    ("Chandlers Walk pole round", "Port Ilvane", "PL-3302", [("Pole sound; cross-arm weathered", 2)]),
    ("Mill Cross Road mains round", "Marlow Reach", "WM-801", [("Valve chambers dry; no surface signs of leaks", 2)]),
]


def _round_closed(store, n: int) -> tuple[str, str]:
    today = store.settings.utility_today
    title, region, asset, findings = _TEMPLATES[n % len(_TEMPLATES)]
    rounds = store.data.setdefault("am_inspection_rounds", {})
    rid = store.next_free("inspection_round", 351, rounds, lambda k: f"INS-{k}")
    entry = _entry(asset, d_ago(today, 0), [_finding(t, g) for t, g in findings])
    rounds[rid] = _round(rid, title, [region], at(today, 1, "08:00"), at(today, 0, "15:00"), [entry])
    return rid, (f"Inspection round {rid} closed on {long_date(rounds[rid]['closed_at'])} at 15:00: {title}, one asset ({asset}). "
                 "Review its condition.")


EVENTS = {"inspection-round-closed": _round_closed}
