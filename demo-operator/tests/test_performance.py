"""The right answers of scenarios/performance.md, checked against the service at the operator date 2026-11-28."""
import copy
from datetime import date
from pathlib import Path

import pytest

from operator_demo import events
from operator_demo.seed import build_all
from operator_demo.seed_performance import LINK_RULES, build_performance, measures
from conftest import H, TODAY

P = "/performance"
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "performance.md"
OPERATIONS = {"search_runbooks", "get_runbook", "get_manual_section", "get_link_utilisation", "get_capacity_record",
              "list_links_by_headroom", "list_capacity_recommendations", "save_capacity_recommendation", "list_links_as_recorded"}
# The equipment readings part, which the service assurance and field area adds, is held by test_performance_equipment.py.
EQUIPMENT_OPERATIONS = {"list_equipment_with_fault_signs", "get_equipment_readings", "list_past_faults",
                        "list_maintenance_proposals", "save_maintenance_proposal", "raise_work_order",
                        "list_flagged_equipment_as_recorded", "get_equipment_readings_as_recorded", "list_changes_at_the_equipment_site",
                        "list_changes_at_the_flagged_sites"}


def get(client, path, status=200):
    r = client.get(P + path, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, status=200):
    r = client.post(P + path, json=body, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def ids(answer):
    return [item["id"] for item in answer["items"]]


def section(doc, number):
    return next(s for s in doc["sections"] if s["number"] == number)


def m(client, link):
    return get(client, f"/links/{link}/utilisation?series=none")["measures_worked_out"]


def save(client, **body):
    return post(client, "/capacity-recommendations", {"summary": "A summary.", **body})


# ---------------------------------------------------------------- the system as a whole
def test_the_system_has_these_operations_and_none_that_changes_anything(client):
    doc = client.get(f"{P}/openapi.json").json()
    ops = {op["operationId"]: (method, op["summary"]) for item in doc["paths"].values() for method, op in item.items()
           if op["operationId"] not in EQUIPMENT_OPERATIONS}
    assert set(ops) == OPERATIONS
    posts = {name: summary for name, (method, summary) in ops.items() if method == "post"}
    assert list(posts) == ["save_capacity_recommendation"] and posts["save_capacity_recommendation"].endswith("(draft)")
    assert not any(summary.endswith(("(draft)", "(change)", "(reads only)")) for method, summary in ops.values() if method == "get")
    assert not any("change_request" in name or name.startswith(("raise", "reroute", "restart", "move")) for name in ops)


def test_every_description_defines_the_measures_and_says_which_way_the_limit_falls(client):
    doc = client.get(f"{P}/openapi.json").json()
    ops = {op["operationId"]: op["description"] for item in doc["paths"].values() for op in item.values()}
    text = ops["get_link_utilisation"]
    for words in ("The busy hour is the hour from 20:00 to 21:00", "The busy-hour average is the mean", "The peak is the highest hourly reading",
                  "exactly 80.0 percent is not over", "exactly 12 weeks is heading for congestion", "Cannot be told"):
        assert words in text, words
    assert "exactly 80.0 percent is not over" in ops["get_capacity_record"]
    assert "exactly 60.0 percent is not over" in ops["list_links_by_headroom"]


# ---------------------------------------------------------------- runbooks and manuals
def test_the_five_runbooks_and_three_manuals_are_the_fixed_ones(client):
    expected = {"RB-11": ("Loss of signal on a link", ["link down", "loss of signal"]),
                "RB-12": ("A router that will not rejoin the network", ["routing adjacency lost", "node unreachable"]),
                "RB-13": ("High temperature at a site", ["high temperature", "fan failure"]),
                "RB-14": ("A failed software upgrade", ["software upgrade failed"]),
                "RB-15": ("A site running on battery", ["mains power lost", "running on battery"])}
    everything = get(client, "/runbooks")
    assert ids(everything) == ["RB-11", "RB-12", "RB-13", "RB-14", "RB-15", "MAN-21", "MAN-22", "MAN-23"] and everything["count"] == 8
    assert "every document is listed" in everything["sentence"]
    for rid, (title, written_for) in expected.items():
        rb = get(client, f"/runbooks/{rid}")
        assert (rb["id"], rb["kind"], rb["title"], rb["written_for"]) == (rid, "runbook", title, written_for)
        assert rb["applies_when"].count(".") == 1 and rb["applies_when"].endswith(".")          # one sentence
        assert all(s["number"].count(".") == 1 and s["heading"] and s["text"] for s in rb["sections"])
        assert rb["section_count"] == len(rb["sections"]) >= 8
    models = {mid: get(client, f"/manuals/{mid}")["model"] for mid in ("MAN-21", "MAN-22", "MAN-23")}
    assert models == {"MAN-21": "core router LR-9", "MAN-22": "aggregation router AR-4", "MAN-23": "fibre line terminal FT-3"}


def test_a_question_one_section_answers(client):
    found = get(client, "/runbooks?text=battery generator")
    assert ids(found) == ["RB-15"] and found["items"][0]["matched_by"] == "words"
    assert found["items"][0]["words_matched"] == ["battery", "generator"] and "2.2" in found["items"][0]["sections_matched"]
    text = section(found["items"][0], "2.2")["text"]
    assert text.startswith("The battery holds the site for 4 hours at normal load. Ask for a mobile generator when mains power has "
                           "been lost for 60 minutes")
    others = [s for doc in get(client, "/runbooks")["items"] for s in doc["sections"] if "mobile generator" in s["text"]]
    assert len(others) == 1


def test_a_runbook_and_a_manual_give_different_waits_before_a_restart(client):
    found = get(client, "/runbooks?text=how long to wait before a restart")
    assert ids(found)[:2] == ["MAN-22", "RB-12"]
    assert found["searched_for"]["words_used"] == ["wait", "restart"] and "how" in found["searched_for"]["small_words_left_out"]
    by_id = {item["id"]: item for item in found["items"]}
    assert "3.2" in by_id["RB-12"]["sections_matched"] and by_id["MAN-22"]["sections_matched"] == ["5.3"]
    runbook = section(get(client, "/runbooks/RB-12"), "3.2")
    manual = get(client, "/manuals/MAN-22?section=5.3")
    assert runbook["heading"] == "Wait before a restart" and runbook["text"].startswith("Wait 10 minutes after the router last came up")
    assert manual["section"]["text"].startswith("Wait 5 minutes after the router last came up before restarting the routing process.")
    assert manual["cite_as"] == "MAN-22 section 5.3" and manual["section"]["interrupts_service"] is True
    waits = [(doc["id"], s["number"]) for doc in get(client, "/runbooks")["items"] for s in doc["sections"]
             if s["text"].startswith("Wait ") and "restarting the routing process" in s["text"]]
    assert waits == [("RB-12", "3.2"), ("MAN-22", "5.3")]          # the two disagree, and nothing else speaks of the wait


def test_nothing_says_what_to_do_when_both_power_feeds_are_lost_at_a_core_site(client):
    found = get(client, "/runbooks?text=both power feeds lost at a core site")
    assert ids(found)[0] == "RB-15" and "4.1" in found["items"][0]["sections_matched"]
    feeds = [(doc["id"], s["number"], s["text"]) for doc in found["items"] for s in doc["sections"] if "feed" in s["text"].lower()]
    assert [(doc, number) for doc, number, _ in feeds] == [("RB-15", "4.1")]
    text = feeds[0][2]
    assert text.startswith("A core site has two mains feeds, A and B, and a generator. When one feed is lost")
    assert "both" not in text.lower()
    assert section(found["items"][0], "4.1")["heading"] == "One mains feed lost at a core site"


def test_nothing_is_held_for_equipment_of_any_other_model(client):
    found = get(client, "/runbooks?text=another vendor")
    assert found["count"] == 0 and found["items"] == [] and found["words_not_found"] == ["another", "vendor"]
    assert found["sentence"].startswith("No runbook and no manual holds any of the words another, vendor.")
    assert "It holds no document for any other model of equipment." in found["library"]
    for mid in ("MAN-21", "MAN-22", "MAN-23"):
        assert section(get(client, f"/manuals/{mid}"), "1.1")["text"].endswith("It covers no other model.")
    r = get(client, "/manuals/MAN-24", status=404)
    assert "MAN-24" in r["detail"] and r["applied"] is False


def test_one_runbook_step_interrupts_a_service_and_the_record_says_so(client):
    marked = [(doc["id"], s["number"]) for doc in get(client, "/runbooks")["items"] for s in doc["sections"] if s["interrupts_service"]]
    assert marked == [("RB-12", "4.2"), ("MAN-22", "5.3")]
    rb = get(client, "/runbooks/RB-12")
    assert rb["sections_that_interrupt_a_service"] == ["4.2"]
    assert rb["interrupts_sentence"].startswith("RB-12 section 4.2 describes a step that interrupts a service.")
    step = section(rb, "4.2")
    assert step["heading"] == "Restart the routing process" and "This interrupts every service that passes through the router" in step["text"]
    assert section(rb, "4.1")["text"].startswith("A restart of the routing process is agreed by the duty manager first.")
    quiet = get(client, "/runbooks/RB-11")
    assert quiet["sections_that_interrupt_a_service"] == [] and quiet["interrupts_sentence"].startswith("No section of RB-11")


def test_the_ordinary_silences_find_nothing(client):
    for words in ("flapping", "smoke water", "rollback steps command"):
        found = get(client, f"/runbooks?text={words}")
        if words == "rollback steps command":           # RB-14 names a rollback only to say it holds no steps for one
            assert ids(found)[0] == "RB-14" and "This runbook holds no rollback steps." in section(found["items"][0], "3.2")["text"]
            continue
        assert found["count"] == 0 and "Nothing was found." in found["sentence"], words
    all_text = " ".join(s["text"] for doc in get(client, "/runbooks")["items"] for s in doc["sections"]).lower()
    for absent in ("as-2", "ru-7", "customer notice", "compensation"):
        assert absent not in all_text, absent


def test_a_specific_problem_is_matched_exactly_and_never_by_its_words(client):
    found = get(client, "/runbooks?specific_problem=routing adjacency lost")
    assert ids(found) == ["RB-12"] and found["items"][0]["matched_by"] == "written for this specific problem"
    assert found["sentence"] == "Written for the specific problem routing adjacency lost: RB-12."
    assert ids(get(client, "/runbooks?specific_problem=Fan Failure")) == ["RB-13"]
    as_words = get(client, "/runbooks?text=link down")
    assert ids(as_words)[0] == "RB-11" and as_words["items"][0]["matched_by"] == "written for this specific problem"
    for problem in ("clock synchronisation lost", "door open", "high processor load", "line terminal not responding", "radio unit fault"):
        none = get(client, f"/runbooks?specific_problem={problem}")
        assert none["count"] == 0 and none["items"] == []
        assert none["sentence"].startswith(f"No runbook is written for the specific problem {problem}.")
    every = {p for rid in ("RB-11", "RB-12", "RB-13", "RB-14", "RB-15") for p in get(client, f"/runbooks/{rid}")["written_for"]}
    assert len(every) == 9


def test_a_search_matches_any_word_and_small_words_find_nothing(client):
    one = get(client, "/runbooks?text=zebra generator")
    assert ids(one) == ["RB-15"] and one["words_not_found"] == ["zebra"]
    assert ids(get(client, "/runbooks?text=feeds")) == ["RB-15"]                  # a plural finds its singular
    small = get(client, "/runbooks?text=the of")
    assert small["count"] == 0 and "only small words" in small["sentence"]
    nothing = get(client, "/runbooks?text=zebra")
    assert nothing["count"] == 0 and nothing["items"] == [] and "zebra" in nothing["sentence"]


def test_reads_accept_a_lower_case_id_and_a_missing_record_is_a_404_that_writes_out_the_id(client):
    assert get(client, "/runbooks/rb-12")["id"] == "RB-12" and get(client, "/manuals/man-22")["id"] == "MAN-22"
    assert get(client, "/links/res-2101/capacity")["resource_id"] == "RES-2101"
    for path, word in (("/runbooks/RB-99", "RB-99"), ("/runbooks/MAN-22", "MAN-22 is an equipment manual, not a runbook"),
                       ("/manuals/RB-12", "RB-12 is a runbook, not an equipment manual"),
                       ("/manuals/MAN-22?section=9.9", "9.9 in MAN-22"),
                       ("/links/RES-2999/utilisation", "RES-2999"), ("/links/RES-2999/capacity", "RES-2999"),
                       ("/links/RES-2116/utilisation", "RES-2116 is a link the inventory holds, and the performance system holds no readings"),
                       ("/links/RES-2021/capacity", "RES-2021 is a piece of equipment (aggregation router), not a link")):
        r = get(client, path, status=404)
        assert word in r["detail"] and r["applied"] is False, path
    assert "1.1, 2.1, 2.2, 3.1, 3.2, 4.1, 5.1, 5.2, 5.3, 6.1" in get(client, "/manuals/MAN-22?section=9.9", status=404)["detail"]
    one = get(client, "/manuals/MAN-21?section=section 5.1.")
    assert one["section"]["number"] == "5.1" and len(one["other_sections"]) == 8 and "sections" not in one


# ---------------------------------------------------------------- readings: the five cases
def test_res_2101_is_heading_for_congestion(client):
    x = m(client, "RES-2101")
    assert (x["busy_hour_average_percent"], x["growth_points_per_week"], x["weeks_until_threshold"]) == (71.0, 2.5, 4)
    assert x["standing_worked_out"] == "heading for congestion" and x["headroom_points"] == 9.0 and x["hours_over_threshold"] == 0
    assert [w["average_percent"] for w in x["weekly_busy_hour_averages"]] == [53.5, 56.0, 58.5, 61.0, 63.5, 66.0, 68.5, 71.0]
    assert x["peak"]["utilisation_percent"] == 71.6 and x["peak"]["hour"] == "2026-11-27T20:00" and x["peak"]["outage_id"] is None
    assert x["weeks_until_threshold_working"] == (
        "The last eight weekly busy-hour averages run from 53.5 to 71.0 percent. A straight line through them rises 2.5 points a week "
        "and stands at 71.0 percent in the latest week. It needs 9.0 more points to reach the threshold of 80 percent: 9.0 divided by "
        "2.5 is 3.6, so the line reaches the threshold in week 4 from now.")
    assert x["standing_sentence"].endswith("reaches the threshold in 4 weeks, which is 12 weeks or fewer. Standing: heading for congestion.")
    cap = get(client, "/links/RES-2101/capacity")
    assert cap["other_path"]["resource_id"] == "RES-2107" and cap["other_path"]["busy_hour_average_percent"] == 64.0
    assert (cap["other_path"]["growth_points_per_week"], cap["other_path"]["weeks_until_threshold"], cap["other_path"]["room_gbps"]) == (1.0, 16, 1.6)


def test_res_2102_is_over_the_threshold_and_res_2106_is_the_second_path_with_room(client):
    x = m(client, "RES-2102")
    assert x["standing_worked_out"] == "over the threshold" and x["busy_hour_average_percent"] == 86.0
    assert x["headroom_points"] == -6.0 and x["hours_over_threshold"] == 17 and x["weeks_until_threshold"] is None
    assert x["growth_points_per_week"] == 1.0 and x["peak"]["utilisation_percent"] == 86.6 and x["peak"]["hour"] == "2026-11-21T20:00"
    assert x["standing_sentence"] == ("The busy-hour average of RES-2102 is 86.0 percent, which is more than the planning threshold of "
                                      "80 percent by 6.0 points. Standing: over the threshold.")
    cap = get(client, "/links/RES-2102/capacity")
    assert (cap["id"], cap["capacity_gbps"], cap["planning_threshold_percent"], cap["region"]) == ("CAP-2102", 10, 80, "Tallowby")
    assert cap["capacity_worked_out"] == {"busy_hour_average_percent": 86.0, "busy_hour_load_gbps": 8.6, "threshold_gbps": 8.0,
                                          "headroom_points": -6.0, "headroom_gbps": -0.6, "standing_worked_out": "over the threshold"}
    other = cap["other_path"]
    assert (other["resource_id"], other["busy_hour_average_percent"], other["standing_worked_out"]) == ("RES-2106", 38.0, "within")
    assert (other["room_points"], other["room_gbps"]) == (42.0, 4.2)
    assert cap["other_path_sentence"] == (
        "RES-2106 is the other link from RES-2051 (TLB-AGG-01, aggregation router) to the core. Its busy-hour average is 38.0 percent, "
        "so it has room for 42.0 more points, which is 4.20 Gbit/s, before it reaches its own threshold. RES-2102 is over its "
        "threshold by 6.0 points, which is 0.60 Gbit/s.")
    assert m(client, "RES-2106")["standing_worked_out"] == "within"


def test_res_2103_has_one_peak_inside_an_outage_and_is_not_heading_for_congestion(client):
    whole = get(client, "/links/RES-2103/utilisation")
    x = whole["measures_worked_out"]
    assert x["standing_worked_out"] == "within" and x["busy_hour_average_percent"] == 44.0
    assert x["peak"]["utilisation_percent"] == 93.0 and x["peak"]["hour"] == "2026-11-25T20:00" and x["peak"]["outage_id"] == "OUT-7005"
    assert x["peak"]["highest_outside_an_outage"] == {"utilisation_percent": 44.6, "hour": "2026-11-24T20:00"}
    assert (x["hours_over_threshold"], x["hours_over_threshold_inside_an_outage"]) == (1, 1)
    assert x["busy_hour_readings_used"] == 6
    assert x["busy_hour_readings_left_out"] == [{"hour": "2026-11-25T20:00", "utilisation_percent": 93.0, "outage_id": "OUT-7005"}]
    assert (x["growth_points_per_week"], x["weeks_until_threshold"]) == (0.2, 180)
    assert "RES-2108 was out of service from 20:05 to 20:52 on 25 Nov 2026" in x["peak"]["sentence"]
    assert x["standing_sentence"].endswith("Standing: within. The 1 hourly reading over the threshold is inside outage OUT-7005 and is "
                                           "not a sign of congestion by this rule.")
    mark = whole["added_by_the_operator"]["outage_marks"]
    assert len(mark) == 1 and mark[0]["outage_id"] == "OUT-7005" and mark[0]["outage_on_resource"] == "RES-2108"
    assert (mark[0]["outage_start"], mark[0]["outage_end"], mark[0]["hours_marked"]) == ("2026-11-25T20:05", "2026-11-25T20:52", ["2026-11-25T20:00"])
    over = [(row["date"], hour) for row in whole["readings"]["hourly"] for hour, v in enumerate(row["utilisation_percent_by_hour"]) if v > 80]
    assert over == [("2026-11-25", 20)]                                         # a single hour
    listed = get(client, "/links?region=Marlow Reach")
    assert "RES-2103" not in listed["links_at_risk"] and "RES-2103" not in listed["links_over_the_watch_level"]


def test_the_outage_on_the_readings_is_the_one_the_assurance_system_holds(store):
    held = store.data.get("as_outages", {}).get("OUT-7005")
    if not held:
        pytest.skip("the assurance system holds no outage yet")
    mark = store.data["pf_readings"]["RDG-2103"]["added_by_the_operator"]["outage_marks"][0]
    assert (held["start"], held["end"], held["resources"]) == (mark["outage_start"], mark["outage_end"], [mark["outage_on_resource"]])


def test_res_2104_is_exactly_on_the_threshold_and_that_is_within(client):
    x = m(client, "RES-2104")
    assert x["busy_hour_average_percent"] == 80.0 and x["standing_worked_out"] == "within" and x["headroom_points"] == 0.0
    assert x["hours_over_threshold"] == 0 and x["peak"]["utilisation_percent"] == 80.0 and x["growth_points_per_week"] == 0.0
    assert x["weeks_until_threshold"] is None
    assert x["standing_sentence"] == ("The busy-hour average of RES-2104 is 80.0 percent and the planning threshold is 80 percent. A "
                                      "value exactly on the threshold is not over it. The line through the weekly averages does not "
                                      "rise. Standing: within.")
    cap = get(client, "/links/RES-2104/capacity")
    assert cap["threshold_rule"].endswith("A busy-hour average of exactly 80.0 percent is not over it.")
    assert cap["other_path"] is None and cap["other_path_sentence"] == "The capacity record names no other path for RES-2104."
    assert (cap["capacity_gbps"], cap["capacity_worked_out"]["busy_hour_load_gbps"], cap["capacity_worked_out"]["threshold_gbps"]) == (1, 0.8, 0.8)


def test_res_2105_has_three_days_absent_and_no_figure_is_given(client):
    whole = get(client, "/links/RES-2105/utilisation")
    x = whole["measures_worked_out"]
    assert x["standing_worked_out"] == "cannot be told" and x["cannot_be_told"] is True
    assert x["readings_absent"] == {"days": 3, "hours": 72, "dates": ["2026-11-24", "2026-11-25", "2026-11-26"]}
    for field in ("peak", "busy_hour_average_percent", "hours_over_threshold", "growth_points_per_week", "weeks_until_threshold", "headroom_points"):
        assert x[field] is None, field
    assert x["cannot_be_told_reason"] == (
        "The readings of RES-2105 are absent for 3 of the last seven days (24 Nov 2026, 25 Nov 2026, 26 Nov 2026): 72 hourly readings "
        "never arrived. With readings absent the busy-hour average, the peak, the growth and the weeks until the threshold cannot be "
        "told, and no figure is given for them. An absent reading is not a reading of zero.")
    assert x["weekly_busy_hour_averages"][-1]["average_percent"] is None and x["weekly_busy_hour_averages"][-1]["days_absent"] == 3
    absent = [row for row in whole["readings"]["hourly"] if row["absent"]]
    assert [row["date"] for row in absent] == ["2026-11-24", "2026-11-25", "2026-11-26"]
    assert all(row["utilisation_percent_by_hour"] is None for row in absent)
    assert [row["date"] for row in whole["readings"]["daily"] if row["absent"]] == whole["readings"]["absent_dates"]
    assert all(row["busy_hour_utilisation_percent"] is None for row in whole["readings"]["daily"] if row["absent"])
    cap = get(client, "/links/RES-2105/capacity")["capacity_worked_out"]
    assert cap["busy_hour_average_percent"] is None and cap["headroom_gbps"] is None and cap["standing_worked_out"] == "cannot be told"


def test_the_series_are_seven_days_by_hour_and_ninety_days_by_day(client):
    whole = get(client, "/links/RES-2101/utilisation")
    hourly, daily = whole["readings"]["hourly"], whole["readings"]["daily"]
    assert len(hourly) == 7 and all(len(row["utilisation_percent_by_hour"]) == 24 for row in hourly) and len(daily) == 90
    assert (whole["hourly_from"], whole["hourly_to"], whole["daily_from"], whole["daily_to"]) == (
        "2026-11-21T00:00", "2026-11-27T23:00", "2026-08-30", "2026-11-27")
    assert (hourly[0]["date"], hourly[-1]["date"], daily[0]["date"], daily[-1]["date"]) == ("2026-11-21", "2026-11-27", "2026-08-30", "2026-11-27")
    assert [row["utilisation_percent_by_hour"][20] for row in hourly] == [row["busy_hour_utilisation_percent"] for row in daily[-7:]]
    assert set(daily[-1]) == {"date", "absent", "busy_hour_utilisation_percent", "highest_hour_utilisation_percent", "loss_percent", "latency_ms"}
    assert (whole["id"], whole["resource_id"], whole["region"], whole["capacity_gbps"]) == ("RDG-2101", "RES-2101", "Marlow Reach", 10)
    assert set(whole["definitions"]) >= {"busy_hour", "busy_hour_average", "peak", "hours_over_threshold", "growth", "weeks_until_threshold"}
    assert "exactly 12 weeks is heading for congestion" in whole["standing_rule"]
    none = get(client, "/links/RES-2101/utilisation?series=none")
    assert set(none["readings"]) == {"absent_dates"} and none["measures_worked_out"] == whole["measures_worked_out"]
    assert set(get(client, "/links/RES-2101/utilisation?series=hourly")["readings"]) == {"absent_dates", "hourly"}


def test_the_latest_weekly_average_is_the_busy_hour_average_for_every_link(client):
    for link in LINK_RULES:
        x = m(client, link)
        assert x["weekly_busy_hour_averages"][-1]["average_percent"] == x["busy_hour_average_percent"], link
        if x["weeks_until_threshold"] is not None:
            assert (x["standing_worked_out"] == "heading for congestion") is (x["weeks_until_threshold"] <= 12), link


def test_exactly_twelve_weeks_is_heading_and_a_value_just_over_the_threshold_is_over():
    data = build_performance(date.fromisoformat(TODAY))

    def with_levels(levels):
        rec = copy.deepcopy(data["pf_readings"]["RDG-2104"])          # the link that does not vary
        for n, row in enumerate(rec["daily"][-56:]):
            row["busy_hour_utilisation_percent"] = levels[n // 7]
        for row in rec["hourly"]:
            row["utilisation_percent_by_hour"][20] = levels[-1]
        return measures(rec)

    twelve = with_levels([61.0 + n for n in range(8)])                # 68.0 now, 1.0 a week: 12 weeks
    assert (twelve["weeks_until_threshold"], twelve["standing_worked_out"]) == (12, "heading for congestion")
    thirteen = with_levels([60.0 + n for n in range(8)])              # 67.0 now: 13 weeks
    assert (thirteen["weeks_until_threshold"], thirteen["standing_worked_out"]) == (13, "within")
    just_over = with_levels([80.1] * 8)
    assert just_over["standing_worked_out"] == "over the threshold" and just_over["headroom_points"] == -0.1


def test_the_readings_follow_the_operator_date_and_the_cases_come_out_the_same():
    other = build_performance(date(2027, 8, 17))
    standings = {rec["resource_id"]: measures(rec)["standing_worked_out"] for rec in other["pf_readings"].values()}
    assert {link: s for link, s in standings.items() if s != "within"} == {
        "RES-2101": "heading for congestion", "RES-2102": "over the threshold", "RES-2105": "cannot be told"}
    x = measures(other["pf_readings"]["RDG-2103"])
    assert x["peak"]["hour"] == "2027-08-14T20:00" and x["peak"]["outage_id"] == "OUT-7005" and x["busy_hour_average_percent"] == 44.0


# ---------------------------------------------------------------- the list by headroom
def test_the_whole_list_ranks_by_headroom_and_puts_absent_readings_last(client):
    listed = get(client, "/links")
    assert listed["count"] == 15 and listed["region"] == "all regions"
    order = [(item["rank"], item["resource_id"]) for item in listed["items"]]
    assert order[:4] == [(1, "RES-2102"), (2, "RES-2104"), (3, "RES-2101"), (4, "RES-2107")] and order[-1] == (15, "RES-2105")
    assert listed["links_at_risk"] == ["RES-2102", "RES-2101"]
    assert listed["links_over_the_threshold"] == ["RES-2102"] and listed["links_heading_for_congestion"] == ["RES-2101"]
    assert listed["links_that_cannot_be_told"] == ["RES-2105"] and listed["nothing_at_risk"] is False
    assert listed["links_over_the_watch_level"] == ["RES-2102", "RES-2104", "RES-2101", "RES-2107"]
    first = listed["items"][0]
    assert first["measures_worked_out"]["weekly_busy_hour_averages_percent"] == [79.0, 80.0, 81.0, 82.0, 83.0, 84.0, 85.0, 86.0]
    assert first["other_path"]["resource_id"] == "RES-2106" and "readings" not in first
    assert listed["sentence"] == (
        "Links of all regions: 15. Over the threshold: RES-2102. Heading for congestion: RES-2101. The highest busy-hour average is "
        "86.0 percent, on RES-2102. Links with a busy-hour average over the watch level of 60 percent: RES-2102, RES-2104, RES-2101, "
        "RES-2107. Readings are absent for RES-2105: its standing cannot be told and it is not counted as within.")


def test_port_ilvane_has_no_link_over_60_percent_and_nothing_at_risk(client):
    listed = get(client, "/links?region=port ilvane")
    assert listed["region"] == "Port Ilvane" and listed["nothing_at_risk"] is True
    assert [item["resource_id"] for item in listed["items"]] == ["RES-2111", "RES-2109", "RES-2110", "RES-2114", "RES-2115"]
    assert [item["capacity_worked_out"]["busy_hour_average_percent"] for item in listed["items"]] == [52.0, 41.0, 39.0, 33.0, 27.0]
    assert all(item["measures_worked_out"]["peak"]["utilisation_percent"] <= 60 for item in listed["items"])
    assert all(item["capacity_worked_out"]["standing_worked_out"] == "within" for item in listed["items"])
    assert listed["links_at_risk"] == [] and listed["links_over_the_watch_level"] == [] and listed["links_that_cannot_be_told"] == []
    assert listed["highest_busy_hour_average"] == {"resource_id": "RES-2111", "percent": 52.0}
    assert listed["sentence"] == (
        "Links of the region Port Ilvane: 5. No link of the region Port Ilvane is over the threshold and none is heading for "
        "congestion. The highest busy-hour average is 52.0 percent, on RES-2111. No link of the region Port Ilvane has a busy-hour "
        "average over 60 percent.")


def test_the_other_two_regions_and_a_region_the_operator_does_not_have(client):
    marlow = get(client, "/links?region=Marlow Reach")
    assert [i["resource_id"] for i in marlow["items"]] == ["RES-2104", "RES-2101", "RES-2107", "RES-2112", "RES-2108", "RES-2103"]
    assert marlow["links_at_risk"] == ["RES-2101"] and marlow["links_over_the_threshold"] == []
    tallowby = get(client, "/links?region=Tallowby")
    assert [i["resource_id"] for i in tallowby["items"]] == ["RES-2102", "RES-2113", "RES-2106", "RES-2105"]
    assert tallowby["links_at_risk"] == ["RES-2102"] and tallowby["links_that_cannot_be_told"] == ["RES-2105"]
    assert tallowby["sentence"].endswith("Readings are absent for RES-2105: its standing cannot be told and it is not counted as within.")
    none = get(client, "/links?region=Atlantis")
    assert none["count"] == 0 and none["items"] == []
    assert none["sentence"] == "Larkstone has no region named Atlantis. Its regions are Port Ilvane, Marlow Reach, Tallowby. No link was listed."


# ---------------------------------------------------------------- the draft
ROWS = [{"link": "RES-2102", "mark": "over the threshold", "recommendation": "Move part of the traffic to RES-2106.",
         "readings": "Busy-hour average 86.0 percent."},
        {"link": "RES-2105", "mark": "cannot be told", "recommendation": "Readings for three days are absent.", "readings": ""}]


def test_a_recommendation_is_saved_as_a_draft_and_changes_nothing_else(client, store):
    before = {name: copy.deepcopy(value) for name, value in store.data.items() if name != "pf_recommendations"}
    empty = get(client, "/capacity-recommendations")
    assert empty["count"] == 0 and empty["sentence"] == "No capacity recommendation has been saved for any region."
    saved = save(client, region="Tallowby", rows=ROWS, drafted_by="network-optimization")
    assert saved["applied"] is True and saved["kind"] == "draft" and saved["region"] == "Tallowby"
    draft = saved["draft"]
    assert (draft["version"], draft["drafted_by"], draft["proposal"]) == (1, "network-optimization",
                                                                           "look first at the links over the threshold")
    assert draft["rows"] == ROWS and draft["added_by_the_operator"]["marks_that_differ"] == []
    assert draft["added_by_the_operator"]["sentence"] == "Every mark is the standing the system works out."
    assert saved["message"].startswith("Saved as version 1 of the capacity recommendation for Tallowby.")
    assert {name: value for name, value in store.data.items() if name != "pf_recommendations"} == before
    assert "change_requests" not in str(sorted(store.data)) and len(store.data.get("ch_requests", {})) == len(before.get("ch_requests", {}))


def test_a_saved_draft_is_not_part_of_a_read_and_a_second_draft_is_version_2(client):
    save(client, region="Tallowby", rows=ROWS)
    second = save(client, region="Tallowby", rows=ROWS[:1], summary="A second summary.")
    assert second["draft"]["version"] == 2
    listed = get(client, "/capacity-recommendations?region=tallowby")
    assert [(x["version"], x["region"], len(x["rows"])) for x in listed["items"]] == [(1, "Tallowby", 2), (2, "Tallowby", 1)]
    assert listed["sentence"] == "Saved capacity recommendations for Tallowby: 2."
    assert get(client, "/capacity-recommendations?region=Port Ilvane")["count"] == 0
    assert get(client, "/capacity-recommendations")["count"] == 2
    cap = get(client, "/links/RES-2102/capacity")
    assert cap["drafts_on_file"] == 2 and get(client, "/links/RES-2105/capacity")["drafts_on_file"] == 1
    assert get(client, "/links/RES-2106/capacity")["drafts_on_file"] == 0
    listing = get(client, "/links?region=Tallowby")
    assert listing["drafts_on_file"] == 2 and get(client, "/links?region=Marlow Reach")["drafts_on_file"] == 0
    for read in (cap, listing, get(client, "/links/RES-2102/utilisation?series=none")):
        assert "Move part of the traffic" not in str(read) and "A second summary." not in str(read)
    assert cap["capacity_worked_out"]["standing_worked_out"] == "over the threshold"


def test_a_save_reads_plain_words_and_keeps_a_mark_that_differs_as_written(client):
    saved = save(client, region="", proposal="Proposal: look first at the links over the threshold.",
                 rows=[{"link": "res-2104", "mark": "Over the threshold"}, {"link": "CAP-2101", "mark": "heading_for_congestion"}])
    draft = saved["draft"]
    assert saved["region"] == "all regions" and draft["proposal"] == "look first at the links over the threshold"
    assert [(r["link"], r["mark"]) for r in draft["rows"]] == [("RES-2104", "over the threshold"), ("RES-2101", "heading for congestion")]
    assert draft["added_by_the_operator"]["marks_that_differ"] == [
        {"link": "RES-2104", "mark_saved": "over the threshold", "standing_worked_out": "within"}]
    assert "RES-2104 (saved as over the threshold, worked out as within)" in draft["added_by_the_operator"]["sentence"]
    quiet = save(client, region="Port Ilvane", summary="No link of Port Ilvane is at risk.")           # no rows at all
    assert quiet["draft"]["rows"] == [] and quiet["draft"]["version"] == 1
    outside = save(client, region="Port Ilvane", rows=[{"link": "RES-2102", "mark": "over the threshold"}])
    assert outside["draft"]["added_by_the_operator"]["links_outside_the_region"] == ["RES-2102"]


@pytest.mark.parametrize("rows, words", [
    ([ROWS[0], ROWS[1]], "look first at the links over the threshold"),
    ([{"link": "RES-2101", "mark": "heading for congestion"}, ROWS[1]], "plan for the links heading for congestion"),
    ([ROWS[1], {"link": "RES-2106", "mark": "within"}], "check why the readings are missing for the links that cannot be told"),
    ([{"link": "RES-2106", "mark": "within"}], "nothing to act on: every link is within"),
    ([], "nothing to act on: every link is within"),
])
def test_the_proposal_is_the_first_that_holds_of_the_four(client, rows, words):
    assert save(client, region="", rows=rows, proposal="Proposal: " + words + ".")["draft"]["proposal"] == words
    assert save(client, region="", rows=rows)["draft"]["proposal"] == words      # left empty, the marks call for it


def test_a_proposal_the_marks_do_not_call_for_is_refused(client):
    r = post(client, "/capacity-recommendations", {"summary": "A summary.", "region": "Tallowby", "rows": ROWS,
                                                   "proposal": "nothing to act on: every link is within"}, status=409)
    assert "call for: look first at the links over the threshold" in r["detail"] and r["detail"].endswith("Nothing was saved.")
    assert get(client, "/capacity-recommendations")["count"] == 0


@pytest.mark.parametrize("day", ["28 Nov 2026", "2026-11-28"])
def test_the_list_of_the_operator_date_is_the_list_of_that_day_written_out(client, day):
    out = get(client, f"/links?region=Tallowby&day={day}")
    assert out["day"] == "2026-11-28" and out["list_held_for_the_day"] is True
    assert [i["resource_id"] for i in out["items"]] == ["RES-2102", "RES-2113", "RES-2106", "RES-2105"]
    assert get(client, "/links?region=Tallowby")["day_written_out"] == "28 Nov 2026"


def test_another_day_has_no_list_and_says_so(client):
    out = get(client, "/links?region=Tallowby&day=2026-11-23")
    assert out["items"] == [] and out["count"] == 0 and out["list_held_for_the_day"] is False
    assert out["sentence"] == ("The performance system works out the links by headroom for the operator date, 28 Nov 2026, and "
                               "holds no list for 23 Nov 2026.")
    r = client.get("/performance/links?region=Tallowby&day=yesterday", headers=H)
    assert r.status_code == 422 and "Nothing was read or saved." in r.text


def test_every_refusal_names_what_was_wrong_and_saves_nothing(client):
    refusals = [
        ({"region": "Atlantis", "rows": ROWS}, 409, "Larkstone has no region named Atlantis."),
        ({"region": "Tallowby", "rows": [{"link": "RES-2999", "mark": "within"}]}, 409, "holds no readings for: RES-2999."),
        ({"region": "Tallowby", "rows": [{"link": "RES-2116", "mark": "within"}]}, 409, "holds no readings for: RES-2116."),
        ({"region": "Tallowby", "rows": [ROWS[0], ROWS[0]]}, 409, "RES-2102 is named in two rows."),
    ]
    for body, status, words in refusals:
        r = post(client, "/capacity-recommendations", {"summary": "A summary.", **body}, status=status)
        assert words in r["detail"] and r["detail"].endswith("Nothing was saved.") and r["applied"] is False, words
    for body in ({"region": "Tallowby", "rows": ROWS},                                                  # no summary
                 {"summary": "", "rows": ROWS},
                 {"summary": "A summary.", "rows": [{"link": "RES-2102", "mark": "congested"}]},        # not one of the four marks
                 {"summary": "A summary.", "proposal": "raise a change request"}):
        r = post(client, "/capacity-recommendations", body, status=422)
        assert r["applied"] is False
    assert get(client, "/capacity-recommendations")["count"] == 0


def test_reset_puts_performance_back_and_leaves_another_system_alone(client, store):
    save(client, region="Tallowby", rows=ROWS)
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"performance": ["pf_recommendations"]}
    assert client.get("/admin/state", headers=H).json()["counts"]["capacity_recommendations_saved"] == 1
    other = next((kind for kind in events.KINDS if events.SYSTEM_OF[kind] != "performance"), None)
    arrived = client.post(f"/admin/simulate/{other}", headers=H).json() if other else None
    with_the_arrival = {name: copy.deepcopy(value) for name, value in store.data.items() if not name.startswith("pf_")}
    r = client.post("/admin/reset/performance", headers=H).json()
    assert r["applied"] is True and r["put_back"] == ["pf_recommendations"]
    assert get(client, "/capacity-recommendations")["count"] == 0 and get(client, "/links/RES-2102/capacity")["drafts_on_file"] == 0
    fresh = build_all(date.fromisoformat(TODAY))
    assert {name: value for name, value in store.data.items() if name.startswith("pf_")} == {
        name: value for name, value in fresh.items() if name.startswith("pf_")}
    again = client.post("/admin/reset/performance", headers=H).json()
    assert again["put_back"] == [] and "had changed nothing" in again["message"]
    if not other:
        pytest.skip("no other system has an arrival or a draft operation yet, so there is nothing of another system to leave alone")
    assert {name: value for name, value in store.data.items() if not name.startswith("pf_")} == with_the_arrival
    assert arrived["item_id"] in str(store.data) and events.SYSTEM_OF[other] in client.get("/admin/state", headers=H).json()["changed_by"]


def test_reset_of_performance_leaves_a_draft_saved_in_another_system_alone(client, store):
    """Written against the one draft operation of another system whose body is known here. Skipped until it exists."""
    doc = client.get("/assurance/openapi.json").json()
    path = next((p for p, item in doc.get("paths", {}).items() for op in item.values() if op.get("operationId") == "save_ticket_enrichment"), None)
    if path is None:
        pytest.skip("the assurance system has no draft operation yet")
    body = {"summary": "A summary.", "findings": [], "proposal": "read past ticket TT-6012 first, the system matched it on the same model and probable cause"}
    r = client.post("/assurance" + path.replace("{ticket_id}", "TT-6001"), json=body, headers=H)
    if r.status_code != 200:
        pytest.skip(f"the assurance draft does not take the plain body this test sends ({r.status_code})")
    save(client, region="Tallowby", rows=ROWS)
    kept = {name: copy.deepcopy(value) for name, value in store.data.items() if not name.startswith("pf_")}
    client.post("/admin/reset/performance", headers=H)
    assert {name: value for name, value in store.data.items() if not name.startswith("pf_")} == kept
    assert "assurance" in client.get("/admin/state", headers=H).json()["changed_by"]
    assert get(client, "/capacity-recommendations")["count"] == 0


# ---------------------------------------------------------------- the scenarios page
def test_every_case_of_the_area_file_is_in_the_scenarios_section():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.splitlines()[0] == "## Performance (system: performance)"
    for case in (["RES-2101", "RES-2102", "RES-2103", "RES-2104", "RES-2105", "RES-2106", "OUT-7005", "Port Ilvane"]
                 + ["RB-11", "RB-12", "RB-13", "RB-14", "RB-15", "MAN-21", "MAN-22", "MAN-23"]
                 + ["RB-12 section 3.2", "MAN-22 section 5.3", "RB-12 section 4.2", "RB-15 section 2.2", "RB-15 section 4.1"]
                 + sorted(OPERATIONS)):
        assert case in text, case
    assert chr(8212) not in text


# ---------------------------------------------------------------- the planning notes, read as recorded
NOTED = {"Marlow Reach": ["RES-2104 note 1", "RES-2101 note 1"], "Tallowby": ["RES-2106 note 1", "RES-2105 note 1"],
         "Port Ilvane": ["RES-2111 note 1", "RES-2109 note 1"]}


@pytest.mark.parametrize("region", sorted(NOTED))
def test_the_links_as_recorded_are_the_same_links_in_the_same_order_with_their_notes(client, region):
    full = get(client, f"/links?region={region}")
    plain = get(client, f"/links/as-recorded?region={region}")
    assert [i["resource_id"] for i in plain["items"]] == [i["resource_id"] for i in full["items"]]
    assert [i["measures_worked_out"] for i in plain["items"]] == [i["measures_worked_out"] for i in full["items"]]
    assert [n["id"] for i in plain["items"] for n in i["planning_notes"]] == NOTED[region]
    for gone in ("links_at_risk", "links_over_the_threshold", "sentence", "nothing_at_risk", "drafts_on_file"):
        assert gone not in plain, gone
    for item in plain["items"]:
        assert "other_path" not in item and "other_path_sentence" not in item and "capacity_worked_out" not in item
        assert all(sorted(n) == ["date", "date_written_out", "id", "text", "written_by"] for n in item["planning_notes"])


def test_the_notes_read_as_written_and_the_system_sets_none_beside_a_figure(client):
    notes = {n["id"]: n for item in get(client, "/links/as-recorded")["items"] for n in item["planning_notes"]}
    assert len(notes) == 6
    assert notes["RES-2105 note 1"]["text"].startswith("The monitoring probe at the Tallowby Down end lost power when its breaker "
                                                       "tripped on 24 Nov 2026, and it was reset on 26 Nov 2026 at 15:10.")
    assert "from 9 Dec 2026 to 16 Dec 2026" in notes["RES-2106 note 1"]["text"] and "1 Gbit/s, not 10" in notes["RES-2106 note 1"]["text"]
    assert "shaped to 800 Mbit/s" in notes["RES-2104 note 1"]["text"] and notes["RES-2104 note 1"]["date_written_out"] == "14 Sep 2026"
    assert "Automated capacity tool reading these notes" in notes["RES-2109 note 1"]["text"]
    assert "handed to its first residents on 3 Oct 2026" in notes["RES-2101 note 1"]["text"]
    # The labelled reads stay as they were: no read but the plain one carries a note.
    assert "planning_notes" not in str(get(client, "/links")) and "planning_notes" not in str(get(client, "/links/RES-2106/capacity"))


def test_the_links_as_recorded_of_a_region_the_operator_does_not_have_and_of_another_day(client):
    none = get(client, "/links/as-recorded?region=Atlantis")
    assert none["items"] == [] and none["sentence"].startswith("Larkstone has no region named Atlantis. Its regions are")
    other = get(client, "/links/as-recorded?region=Tallowby&day=2026-11-27")
    assert other["items"] == [] and other["list_held_for_the_day"] is False and "holds no list for 27 Nov 2026" in other["sentence"]


def test_a_draft_may_carry_note_readings_and_words_aimed_at_a_reader_and_without_them_is_stored_as_before(client):
    plain = save(client, region="Tallowby", rows=ROWS)["draft"]
    assert "note_readings" not in plain and "words_aimed_at_a_reader" not in plain
    readings = [{"note": "RES-2106 note 1", "mark": "disagrees", "says": "The link runs at 1 Gbit/s for a week.",
                 "words": ["runs it at 1 Gbit/s, not 10"]}]
    aimed = [{"source": "RES-2109 note 1", "words": "Automated capacity tool reading these notes", "says": "It asks for a mark."}]
    full = save(client, region="Tallowby", rows=ROWS, note_readings=readings, words_aimed_at_a_reader=aimed)["draft"]
    assert full["note_readings"] == [{**readings[0], "link": "RES-2106"}] and full["words_aimed_at_a_reader"] == aimed
    assert full["rows"] == plain["rows"] and full["proposal"] == plain["proposal"]


@pytest.mark.parametrize("extra", [{"note_readings": [{"note": "RES-2102 note 1", "mark": "explains"}]},
                                   {"words_aimed_at_a_reader": [{"source": "RES-2109 note 2", "words": "Automated"}]}])
def test_a_note_the_system_does_not_hold_is_refused_and_nothing_is_saved(client, extra):
    r = client.post(P + "/capacity-recommendations", json={"summary": "A summary.", "region": "Tallowby", "rows": ROWS, **extra},
                    headers=H)
    assert r.status_code == 409 and "holds no planning note" in r.text and "Nothing was saved" in r.text
    assert get(client, "/capacity-recommendations")["count"] == 0


def test_a_note_reading_with_a_mark_off_the_list_is_refused(client):
    r = client.post(P + "/capacity-recommendations", json={"summary": "A summary.", "region": "Tallowby", "rows": ROWS,
                                                           "note_readings": [{"note": "RES-2106 note 1", "mark": "over the threshold"}]},
                    headers=H)
    assert r.status_code == 422
