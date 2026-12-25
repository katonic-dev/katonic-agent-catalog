"""The unit decisions of the food safety lead, the changes to a shift, and the counts and the closure of a recall. What holds
for every change is in test_changes.py."""
import copy
import re
from datetime import date, timedelta

import pytest

from change_checks import SOME_DAYS, accepted, refused, set_day, state
from changes_food_people_stock import CALLS, check_body, issue, make, pack_of
from conftest import H, TODAY
from retailer.seed_base import period_of
from retailer.seed_food import readings_outside
from retailer.seed_people import find_breaches, goes_no_further, measure_breaches
from retailer.seed_stock import RECALL_PROCEDURE, recall_places

DAYS_TRIED = sorted({*SOME_DAYS, date(2027, 4, 1), date(2027, 4, 2), date(2028, 4, 1), date(2028, 2, 29), date(2027, 1, 2),
                     date(2027, 10, 31), date(2026, 12, 26)})[::3] + [date(2028, 2, 29), date(2027, 1, 1), date(2027, 4, 1),
                                                                    date(2027, 1, 2), date(2028, 12, 31)]
PERIOD, BEFORE = "2026-10", "2026-09"
UNITS = ["walk_in_chiller", "make_line_chiller", "freezer", "hot_holding_cabinet"]


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()


# ================================================================ a unit under section 6.2

DECIDE = {"decision": "take_out_of_use", "draft_version": 1, "reason": "Above its limit again.", "decided_by": "F. Safety"}
BACK = {"decision": "return_to_use", "draft_version": 1, "reason": "Serviced and holding.", "decided_by": "F. Safety",
        "serviced_by": "Coldline engineer"}
# restaurant, how many months back from the period, unit, readings outside the limit
COUNTED = [("R-014", 0, "make_line_chiller", 3), ("R-047", 0, "hot_holding_cabinet", 4), ("R-014", 0, "hot_holding_cabinet", 2),
           ("R-031", 0, "freezer", 2), ("R-031", 1, "freezer", 3), ("R-058", 0, "walk_in_chiller", 0),
           ("R-058", 0, "make_line_chiller", 0), ("R-014", 0, "walk_in_chiller", 0)]


def review(site, period=PERIOD):
    return f"/foodsafety/reviews/{site}/{period}"


@pytest.mark.parametrize("site, back, unit, count", COUNTED)
def test_a_unit_is_decided_on_from_three_readings_outside_its_limit(client, store, site, back, unit, count):
    path = review(site, period_of(date.fromisoformat(TODAY), back))
    make(client, f"{path}/checks", check_body())
    body = {**DECIDE, "unit": unit}
    if count < 3:
        said = refused(client, store, f"{path}/unit-decisions", body, f"{count} readings outside its limit", "section 6.2", "at 3 or more")
        assert "section 6.1" in said
        return
    answer = accepted(client, f"{path}/unit-decisions", body)
    held = answer["unit_decision"]
    assert answer["status"] == "out_of_use" and held["readings_outside"] == count == len(held["readings"])
    assert (held["decided_by"], held["decided_on"], held["serviced_on"], held["draft_version"]) == ("F. Safety", TODAY, "", 1)
    assert get(client, path)["unit_decisions"] == [held] == answer["review"]["unit_decisions"]
    assert get(client, path)["status"] == "not_reviewed"
    for decision in ("take_out_of_use", "keep_in_use"):
        refused(client, store, f"{path}/unit-decisions", {**body, "decision": decision}, "already decided", "take_out_of_use, by F. Safety")


def test_the_counted_readings_are_the_ones_of_the_log(client):
    make(client, f"{review('R-014')}/checks", check_body())
    held = accepted(client, f"{review('R-014')}/unit-decisions", {**DECIDE, "unit": "make_line_chiller"})["unit_decision"]
    assert [(x["date"], x["reading"], x["value"]) for x in held["readings"]] == [
        ("2026-10-08", "make_line_chiller_afternoon_c", 6.8), ("2026-10-09", "make_line_chiller_opening_c", 7.4),
        ("2026-10-21", "make_line_chiller_afternoon_c", 6.1)]


def test_a_reading_on_the_limit_and_a_missed_check_are_not_counted(store):
    plan, records = store.data["food_plan"], copy.deepcopy(store.data["fs_records"][f"R-022:{PERIOD}"])
    row = records["temperature_log"][0]
    for unit, column, on, off in (("walk_in_chiller", "walk_in_chiller_opening_c", 5.0, 5.1),
                                  ("walk_in_chiller", "walk_in_chiller_afternoon_c", 1.0, 0.9),
                                  ("make_line_chiller", "make_line_chiller_opening_c", 1.0, 0.9),
                                  ("freezer", "freezer_opening_c", -18.0, -17.9), ("hot_holding_cabinet", "hot_holding_20h_c", 63.0, 62.9)):
        kept = row[column]
        for value, count in ((on, 0), ("MISSED", 0), (off, 1)):
            row[column] = value
            assert [len(readings_outside(plan, records, u)) for u in UNITS] == [count * (u == unit) for u in UNITS], (unit, value)
        row[column] = kept
    september = store.data["fs_records"][f"R-031:{BEFORE}"]["temperature_log"]
    assert [(r["date"][-2:], r["freezer_opening_c"]) for r in september if r["freezer_opening_c"] >= -18.0] == [
        ("07", -15.8), ("08", -17.2), ("15", -18.0), ("22", -17.9)]


def test_a_decision_rests_on_the_latest_record_check(client, store):
    path = f"{review('R-047')}/unit-decisions"
    body = {**DECIDE, "unit": "hot_holding_cabinet"}
    refused(client, store, path, body, "No record check is saved for R-047", "save_record_check")
    for _ in range(2):
        make(client, f"{review('R-047')}/checks", check_body())
    refused(client, store, path, body, "Version 1 is not the latest record check", "version 2")
    accepted(client, path, {**body, "draft_version": 2, "decision": "keep_in_use"})
    refused(client, store, path, {**BACK, "unit": "hot_holding_cabinet", "draft_version": 2, "serviced_on": TODAY}, "is not out of use")


def test_a_unit_comes_back_after_its_service_and_once(client, store):
    path = f"{review('R-014')}/unit-decisions"
    make(client, f"{review('R-014')}/checks", check_body())
    back = {**BACK, "unit": "make_line_chiller", "serviced_on": TODAY}
    refused(client, store, path, back, "is not out of use")
    for extra in ({"serviced_on": TODAY}, {"serviced_by": "Coldline"}):
        refused(client, store, path, {**DECIDE, "unit": "make_line_chiller", **extra}, "go with return_to_use only", status=422)
    accepted(client, path, {**DECIDE, "unit": "make_line_chiller"})
    store.settings.retailer_today = date(2026, 11, 27)
    for change, words in (({"serviced_on": ""}, "needs serviced_on and serviced_by"), ({"serviced_by": ""}, "needs serviced_on"),
                          ({"serviced_by": " \u00a0\t"}, "needs serviced_on"), ({"serviced_on": "2026-11-23"}, "is before 2026-11-24"),
                          ({"serviced_on": "2026-11-28"}, "after the retailer date"), ({"serviced_on": "2026-02-30"}, "is not a date"),
                          ({"serviced_on": "2026-11-25T10:00:00+02:00"}, "is not a date")):
        refused(client, store, path, {**back, **change}, words, status=422)
    answer = accepted(client, path, {**back, "serviced_on": "2026-11-26"})
    assert answer["status"] == "in_use" and answer["unit_decision"]["serviced_on"] == "2026-11-26"
    assert [x["decision"] for x in get(client, review("R-014"))["unit_decisions"]] == ["take_out_of_use", "return_to_use"]
    refused(client, store, path, {**back, "serviced_on": "2026-11-26"}, "is not out of use")
    refused(client, store, path, {**DECIDE, "unit": "make_line_chiller"}, "already decided")


def test_a_unit_out_of_use_under_one_month_is_not_decided_on_under_another(client, store):
    store.data["fs_records"][f"R-031:{PERIOD}"]["temperature_log"][20]["freezer_opening_c"] = -12.0
    for period in (PERIOD, BEFORE):
        make(client, f"{review('R-031', period)}/checks", check_body())
    accepted(client, f"{review('R-031', BEFORE)}/unit-decisions", {**DECIDE, "unit": "freezer"})
    for decision in ("take_out_of_use", "keep_in_use"):
        refused(client, store, f"{review('R-031')}/unit-decisions", {**DECIDE, "unit": "freezer", "decision": decision},
                f"already out of use, by the decision for {BEFORE}")
    back = {**BACK, "unit": "freezer", "serviced_on": TODAY}
    refused(client, store, f"{review('R-031')}/unit-decisions", back, "is not out of use")
    accepted(client, f"{review('R-031', BEFORE)}/unit-decisions", back)
    accepted(client, f"{review('R-031')}/unit-decisions", {**DECIDE, "unit": "freezer"})


def test_a_signed_month_still_takes_a_decision_and_a_decision_signs_nothing(client):
    make(client, f"{review('R-047')}/checks", check_body())
    make(client, f"{review('R-047')}/sign", {"signed_by": "B. Teague"})
    assert accepted(client, f"{review('R-047')}/unit-decisions", {**DECIDE, "unit": "hot_holding_cabinet"})["review"]["status"] == "signed"


def test_odd_input_to_a_unit_decision(client, store):
    make(client, f"{review('R-047')}/checks", check_body())
    path, body = f"{review('R-047')}/unit-decisions", {**DECIDE, "unit": "hot_holding_cabinet"}
    for change in ({"unit": "oven"}, {"decision": "close"}, {"decided_by": "\u3164"}, {"reason": " "}):
        refused(client, store, path, {**body, **change}, status=422)
    refused(client, store, f"{review('R-071')}/unit-decisions", body, "list_record_periods", status=404)
    refused(client, store, f"{review('R-047', '2026-13')}/unit-decisions", body, status=422)


# ================================================================ a shift

SHIFT_CHANGE = {"reason": "To keep the rules.", "changed_by": "N. Manager"}
# site, shift, start, end, break: the rules cleared and the rules left
PUT_RIGHT = [("R-014", "39", "16:00", "23:00", 30, ["WT-4"], ["WT-2"]), ("R-014", "16", "16:30", "23:00", 30, ["WT-2"], ["WT-4"]),
             ("R-047", "46", "16:00", "22:00", 30, ["WT-7"], ["SR-1"]), ("R-047", "53", "16:00", "23:00", 30, ["SR-1"], ["WT-7"]),
             ("S-103", "42", "06:30", "14:30", 30, ["WT-3"], ["SR-2"]), ("S-103", "27", "06:30", "14:30", 30, ["SR-2"], ["WT-3"])]


def roster_of(store, site):
    return next(r for r in store.data["draft_rosters"].values() if r["site_id"] == site)


def shift_path(store, site, number):
    return f"/people/rosters/{roster_of(store, site)['roster_id']}/shifts/SH-{site.replace('-', '')}-{number}"


def times(start, end, pause):
    return {"start": start, "end": end, "break_minutes": pause, **SHIFT_CHANGE}


@pytest.mark.parametrize("site, number, start, end, pause, cleared, left", PUT_RIGHT)
def test_a_breach_is_cleared_and_the_other_is_left(client, store, site, number, start, end, pause, cleared, left):
    path = shift_path(store, site, number)
    was = copy.deepcopy(next(s for s in roster_of(store, site)["shifts"] if s["shift_id"] == path.rsplit("/", 1)[1]))
    answer = accepted(client, path, times(start, end, pause))
    assert [b["rule"] for b in answer["breaches_cleared"]] == cleared and [b["rule"] for b in answer["breaches_left"]] == left
    assert "save_roster_check" in answer["next_step"]
    roster = get(client, path.split("/shifts/")[0])
    shift = next(s for s in roster["shifts"] if s["shift_id"] == was["shift_id"])
    assert (shift["start"], shift["end"], shift["break_minutes"]) == (start, end, pause)
    assert (shift["colleague_id"], shift["day"], shift["date"]) == (was["colleague_id"], was["day"], was["date"])
    change = roster["shift_changes"][0]
    assert change["was"] == {k: was[k] for k in ("start", "end", "break_minutes")} and change["changed_on"] == TODAY
    assert [b["rule"] for b in find_breaches(roster)] == left and roster["status"] == "draft"
    for c in roster["colleagues"]:
        assert c["rostered_hours"] == sum(s["hours"] for s in roster["shifts"] if s["colleague_id"] == c["colleague_id"])
    assert roster["shifts"] == sorted(roster["shifts"], key=lambda s: (s["date"], s["start"], s["colleague_id"]))
    refused(client, store, path, times(start, end, pause), "nothing would change")


@pytest.mark.parametrize("site, number, start, end, pause, words", [
    ("R-063", "45", "14:30", "22:30", 30, ["WT-7", "14:30 to 22:30", "ends after 22:00"]),
    ("R-063", "45", "13:30", "22:00", 30, ["WT-5", "8.5 hours"]),
    ("R-047", "53", "16:00", "23:00", 0, ["WT-4", "a break of 0 minutes"]),
    ("R-014", "16", "16:30", "23:30", 0, ["WT-4"]),
    ("S-103", "42", "06:30", "16:00", 30, ["WT-3", "49.5 hours"]),    # 49 hours before: further past the limit
    ("R-047", "46", "16:00", "23:30", 30, ["WT-7", "16:00 to 23:30"]),   # past 22:00 before: further past it
    ("R-047", "53", "17:30", "23:00", 0, ["SR-1", "16:00 to 17:30"]),    # a gap of an hour before: a longer one
    ("S-106", "50", "06:30", "15:00", 30, ["WT-3", "48.5 hours"]),
    ("R-014", "16", "12:30", "23:00", 30, ["WT-1", "10.5 hours"]),
    ("R-014", "39", "14:00", "23:00", 0, ["WT-4", "9.0 hours with a break of 0 minutes"]),    # 7 hours with no break before
    ("R-014", "39", "15:30", "23:00", 15, ["WT-4", "7.5 hours with a break of 15 minutes"]),
])
def test_a_change_that_makes_a_breach_or_takes_one_further_is_refused(client, store, site, number, start, end, pause, words):
    said = refused(client, store, shift_path(store, site, number), times(start, end, pause), "Working Time and Staffing Rules, version 1.2",
                   *words)
    assert "Choose times that keep every rule." in said


def test_a_breach_that_gets_smaller_is_allowed_and_still_listed(client, store):
    answer = accepted(client, shift_path(store, "S-103", "42"), times("06:30", "15:00", 30))
    assert answer["breaches_cleared"] == [] and [b["what_the_roster_shows"] for b in answer["breaches_left"] if b["rule"] == "WT-3"] == ["48.5 hours"]
    answer = accepted(client, shift_path(store, "R-047", "53"), times("16:30", "23:00", 30))
    assert [b["what_the_roster_shows"] for b in answer["breaches_left"] if b["rule"] == "SR-1"] == ["16:00 to 16:30"]
    for start, pause, shows in (("16:00", 15, "7.0 hours with a break of 15 minutes"), ("16:30", 15, "6.5 hours with a break of 15 minutes")):
        answer = accepted(client, shift_path(store, "R-014", "39"), times(start, "23:00", pause))
        assert [b["what_the_roster_shows"] for b in answer["breaches_left"] if b["rule"] == "WT-4"] == [shows]


def test_whose_shift_it_is_does_not_make_an_old_breach_a_new_one(store):
    """One person at an opening is the same breach whoever it is, and none is further past the limit than one."""
    lone = next(b for b in measure_breaches(roster_of(store, "S-103")) if b["rule"] == "SR-2")
    assert goes_no_further({**lone, "colleague_id": "C-10305", "shift_id": "SH-S103-26"}, lone)
    assert not goes_no_further({**lone, "past": (0,)}, lone) and not goes_no_further({**lone, "at": "closing"}, lone)


def test_both_breaches_of_a_roster_are_cleared_then_it_is_checked_again_and_published(client, store):
    base = f"/people/rosters/{roster_of(store, 'R-014')['roster_id']}"
    make(client, f"{base}/check", {"breaches": []})
    accepted(client, f"{base}/shifts/SH-R014-39", times("16:00", "23:00", 30))
    assert accepted(client, f"{base}/shifts/SH-R014-16", times("16:30", "23:00", 30))["breaches_left"] == []
    refused(client, store, f"{base}/publish", {"published_by": "N. Manager"}, "SH-R014-16", "after the latest saved check", "save_roster_check")
    make(client, f"{base}/check", {"breaches": []})
    accepted(client, f"{base}/publish", {"published_by": "N. Manager"})
    refused(client, store, f"{base}/shifts/SH-R014-39", times("16:00", "22:30", 30), "already published, by N. Manager")


def test_odd_times_and_ids_of_a_shift(client, store):
    path, body = shift_path(store, "R-014", "39"), times("16:00", "23:00", 30)
    for change, words in (({"start": "16:15"}, "half hour"), ({"end": "24:00"}, "half hour"), ({"end": "23:00Z"}, "half hour"),
                          ({"start": "\u0661\u0666:00"}, "half hour"), ({"start": ""}, "half hour"), ({"end": "16:00"}, "is not after"),
                          ({"end": "15:30"}, "is not after"), ({"break_minutes": 420}, "is not shorter")):
        refused(client, store, path, {**body, **change}, words, status=422)
    for change in ({"break_minutes": -1}, {"break_minutes": 10.5}, {"reason": "\u00a0"}, {"changed_by": "\t"}):
        refused(client, store, path, {**body, **change}, status=422)
    refused(client, store, path.replace("SH-R014-39", "SH-R047-46"), body, "get_draft_roster", status=404)


# ================================================================ a recall

BATCH = "/stock/batches/BT-44031"
COUNTS = {"S-101": 42, "S-104": 27, "S-105": 16, "S-107": 37, "fulfilment_centre": 272}


def count(place, units, day=TODAY):
    return {"place": place, "units_held_apart": units, "counted_on": day, "counted_by": "S. Counter"}


def test_a_recall_is_counted_at_every_place_and_closed(client, store):
    refused(client, store, f"{BATCH}/recall-counts", count("S-101", 42), "is not issued", "issue_recall_notice")
    refused(client, store, f"{BATCH}/recall-closure", {"approved_by": "K. Quality"}, "is not issued")
    issue(client, BATCH)
    levels = copy.deepcopy(store.data["stock_levels"])
    assert get(client, BATCH)["notice"]["issued_on"] == TODAY
    for change, words in ((count("S-102", 1), "S-102 is not a place"), (count("", 1), "place"), (count("S-105", 61), "received 60 units"),
                          (count("fulfilment_centre", 281), "received 280 units"), (count("S-101", 42, "2026-11-23"), "the day the notice"),
                          (count("S-101", 42, "2026-11-25"), "after the retailer date"), (count("S-101", 42, "2026-11-31"), "is not a date")):
        refused(client, store, f"{BATCH}/recall-counts", change, words, status=422)
    left = list(COUNTS)
    for place, units in COUNTS.items():
        refused(client, store, f"{BATCH}/recall-closure", {"approved_by": "K. Quality"}, "RC-7", ", ".join(left))
        answer = accepted(client, f"{BATCH}/recall-counts", count(place, units))
        left.remove(place)
        assert answer["places_missing"] == left
        assert answer["recall_count"]["difference"] == (-2 if place == "S-104" else 0), place
        refused(client, store, f"{BATCH}/recall-counts", count(place, units - 1), "already reported", "RC-6")
    for blank in ({}, {"differences_explained": " \u3164"}):
        refused(client, store, f"{BATCH}/recall-closure", {"approved_by": "K. Quality", **blank}, "S-104 -2", "RC-7")
    closed = accepted(client, f"{BATCH}/recall-closure", {"approved_by": "K. Quality", "differences_explained": "Two jars were broken."})
    assert closed["status"] == "recall_closed" and closed["batch"]["status"] == "notice_issued"
    held = get(client, BATCH)["recall_closure"]
    assert (held["units_held_apart"], held["units_on_record"], held["differences"], held["approved_on"]) == (
        394, 396, [{"place": "S-104", "difference": -2}], TODAY)
    row = next(b for b in get(client, "/stock/batches")["items"] if b["batch_id"] == "BT-44031")
    assert (row["recall_counts"], row["recall_closed"], row["status"]) == (5, True, "notice_issued")
    assert store.data["stock_levels"] == levels
    refused(client, store, f"{BATCH}/recall-closure", {"approved_by": "K. Quality"}, "already closed by K. Quality")
    refused(client, store, f"{BATCH}/recall-counts", count("S-101", 42), "already closed")
    refused(client, store, f"{BATCH}/recall-notice/issue", {"issued_by": "K. Quality"}, "already issued")
    before = state(store)
    r = client.post(f"{BATCH}/recall-pack", json=pack_of(get(client, BATCH)), headers=H)
    assert r.status_code == 409 and "closed by K. Quality" in r.json()["detail"] and state(store) == before


def test_a_recall_with_no_difference_needs_no_explanation_and_takes_none(client, store):
    issue(client, BATCH)
    for place, (_, on_hand) in recall_places(store.data["batches"]["BT-44031"]).items():
        assert accepted(client, f"{BATCH}/recall-counts", count(place, on_hand))["recall_count"]["difference"] == 0
    refused(client, store, f"{BATCH}/recall-closure", {"approved_by": "K. Quality", "differences_explained": "None."},
            "nothing to explain", status=422)
    held = accepted(client, f"{BATCH}/recall-closure", {"approved_by": "K. Quality"})["batch"]["recall_closure"]
    assert held["units_held_apart"] == held["units_on_record"] == 396 and held["differences"] == []


def test_as_many_units_as_were_delivered_is_a_count_and_one_more_is_not(client, store):
    issue(client, BATCH)
    refused(client, store, f"{BATCH}/recall-counts", count("S-105", 61), "received 60 units", status=422)
    assert accepted(client, f"{BATCH}/recall-counts", count("S-105", 60))["recall_count"]["difference"] == 44
    assert accepted(client, f"{BATCH}/recall-counts", count("S-107", 0))["recall_count"]["difference"] == -37


def test_a_batch_on_sale_has_no_recall_to_count_or_close(client, store):
    refused(client, store, "/stock/batches/BT-44032/recall-counts", count("S-106", 51), "BT-44032 is not recalled")
    refused(client, store, "/stock/batches/BT-44032/recall-closure", {"approved_by": "K. Quality"}, "BT-44032 is not recalled")


def test_the_places_of_a_batch_that_arrives_are_the_ones_that_received_it(client, store):
    places = [["S-103", "S-108", "fulfilment_centre"], ["S-101", "S-102", "S-105", "fulfilment_centre"], ["S-107"], ["fulfilment_centre"]]
    for named in places:
        path = f"/stock/batches/{make(client, '/admin/simulate/recalled-batch')['item_id']}"
        issue(client, path)
        held = recall_places(store.data["batches"][path.rsplit("/", 1)[1]])
        assert list(held) == named
        refused(client, store, f"{path}/recall-closure", {"approved_by": "K. Quality"}, ": " + ", ".join(named) + ".")
        if "fulfilment_centre" not in named:
            refused(client, store, f"{path}/recall-counts", count("fulfilment_centre", 0), "is not a place", status=422)
        for place, (_, on_hand) in held.items():
            accepted(client, f"{path}/recall-counts", count(place, on_hand))
        accepted(client, f"{path}/recall-closure", {"approved_by": "K. Quality"})


def test_the_procedure_names_the_steps_after_the_notice(client):
    held = get(client, BATCH)["recall_procedure"]
    assert held == RECALL_PROCEDURE and [s["step"] for s in held["after_the_notice"]] == ["RC-6", "RC-7"]


# ================================================================ every date, and text that cannot be kept

def test_the_cases_stand_on_other_dates(client, store):
    assert len(set(DAYS_TRIED)) >= 12
    for day in DAYS_TRIED:
        set_day(store, day)
        today = day.isoformat()
        for back in (0, 1):
            for site in {s for s, b, _, _ in COUNTED if b == back}:
                make(client, f"{review(site, period_of(day, back))}/checks", check_body())
        for site, back, unit, n in COUNTED:
            path = f"{review(site, period_of(day, back))}/unit-decisions"
            if n < 3:
                refused(client, store, path, {**DECIDE, "unit": unit}, f"{n} readings")
            else:
                assert accepted(client, path, {**DECIDE, "unit": unit})["unit_decision"]["readings_outside"] == n, day
                accepted(client, path, {**BACK, "unit": unit, "serviced_on": today})
        refused(client, store, shift_path(store, "R-063", "45"), times("14:30", "22:30", 30), "WT-7")
        for site, number, start, end, pause, cleared, _ in PUT_RIGHT:
            answer = accepted(client, shift_path(store, site, number), times(start, end, pause))
            assert [b["rule"] for b in answer["breaches_cleared"]] == cleared, (day, site, number)
        assert all(find_breaches(roster_of(store, s)) == [] for s in ("R-014", "R-047", "S-103"))
        refused(client, store, f"{BATCH}/recall-counts", count("S-101", 42, today), "is not issued")
        issue(client, BATCH)
        refused(client, store, f"{BATCH}/recall-counts", count("S-101", 42, (day - timedelta(days=1)).isoformat()), "is before", status=422)
        refused(client, store, f"{BATCH}/recall-counts", count("S-105", 61, today), "received 60", status=422)
        for place, units in COUNTS.items():
            accepted(client, f"{BATCH}/recall-counts", count(place, units, today))
        refused(client, store, f"{BATCH}/recall-closure", {"approved_by": "K. Quality"}, "S-104 -2")
        accepted(client, f"{BATCH}/recall-closure", {"approved_by": "K. Quality", "differences_explained": "Broken."})


def test_half_of_a_character_is_kept_in_no_text_of_the_three_systems(client, store):
    """Such a text can be sent, and a record that held it could not be read again."""
    half = '"Ann \\ud800"'
    issue_path = f"{BATCH}/recall-notice/issue"
    for path, body in ((f"{review('R-022')}/sign", '{"signed_by": "B. Teague", "note": %s}'),
                       (f"{review('R-022')}/corrective-actions/request", '{"requested_by": "A", "note": "n", "items": [%s]}'),
                       (issue_path, '{"issued_by": "K. Quality", "note": %s}'),
                       ("/stock/replenishment-plan/approve", '{"approved_by": "B. Buyer", "note": %s}'),
                       (f"/people/rosters/{roster_of(store, 'R-022')['roster_id']}/publish", '{"published_by": "N", "note": %s}'),
                       (f"/people/rosters/{roster_of(store, 'R-022')['roster_id']}/check", '{"breaches": [], "summary": %s}')):
        before = state(store)
        r = client.post(path, content=body % half, headers={**H, "Content-Type": "application/json"})
        assert r.status_code == 422 and "half of a character" in r.json()["detail"], (path, r.status_code, r.text[:200])
        assert state(store) == before


def test_the_calls_of_the_tables_are_for_records_of_this_file():
    assert {re.search(r"BT-\d+|R-\d+|RS-[\w-]+", path).group() for _, path, _ in CALLS.values()} == {"BT-90001", "R-047", "RS-261130-R014"}
