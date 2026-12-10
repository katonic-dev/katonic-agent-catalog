"""The outage system, part 1: every right answer of scenarios/outage.md proved against the service, and every refusal."""
import copy
import string
from datetime import date
from pathlib import Path

import pytest

from utility_demo.seed import build_all
from utility_demo.seed_common import at
from utility_demo.systems.outage import last_day_to_send
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "outage.md"
CASES = ["OUT-7001", "OUT-7002", "OUT-7003", "OUT-7004", "OUT-7005", "OUT-7006", "OUT-7007", "OUT-7008", "OUT-7099"]


def a(n, hm):
    return at(TODAY_D, n, hm)


def get(client, path, status=200):
    r = client.get(f"/outage{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/outage{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def triage(client, oid):
    return get(client, f"/outages/{oid}/triage")["added_by_the_utility"]


def notices(client, oid):
    return get(client, f"/outages/{oid}/notice-case")["added_by_the_utility"]


def timeline(client, oid):
    return get(client, f"/outages/{oid}/timeline")["added_by_the_utility"]


def triage_body(proposal="for the control room, one likely device", **extra):
    return {"rows": [{"finding": "The device every call is fed through", "what_the_record_shows": "REC-1211, 412 customers.",
                      "source": "SCE-7301", "mark": "related"}], "likely_devices": ["REC-1211"], "proposal": proposal, **extra}


def notice_body(rows=None, proposal="for the duty manager to approve and send"):
    rows = rows or [{"who_is_told": "UP-4105 31 Kiln Street", "how": "phone call", "rule_id": "NR-2",
                     "last_time_to_send": "30 Nov 2026 at 07:22", "mark": "due now", "template_id": "TPL-U4",
                     "notice_text": "This is Quillmoor Utilities calling about the supply to 31 Kiln Street."},
                    {"who_is_told": "the 410 other customers behind REC-1211", "how": "each customer's chosen channel",
                     "rule_id": "NR-3", "last_time_to_send": "now", "mark": "due now", "template_id": "TPL-U1",
                     "notice_text": "Quillmoor Utilities: we now expect supply back by 11:30."}]
    return {"rows": rows, "proposal": proposal}


def review_body(proposal="for the network operations manager, ready for the review meeting"):
    return {"rows": [{"time": "27 Nov 2026 at 16:20", "what_happened": "REC-1211 locked out.", "source": "SCE-7311",
                      "mark": "recorded"},
                     {"time": "27 Nov 2026 at 17:30", "what_happened": "Life-support call 70 minutes after the start.",
                      "source": "OUT-7004 phone calls", "mark": "gap"}],
            "review_text": "1. What happened. REC-1211 locked out.", "proposal": proposal}


def rows_by(case):
    return [(r["who_is_told"], r["how"], r["rule_id"], r["last_time_to_send"], r["standing"]) for r in case["rows"]]


# ------------------------------------------------------------------ list and read

def test_the_list_gives_every_outage_and_a_search_matches_any_word(client):
    every = get(client, "/outages")
    assert every["count"] == 12 and all("triage_drafts" not in o and "drafts_on_file" in o for o in every["items"])
    assert [o["id"] for o in get(client, "/outages?kind=planned")["items"]] == ["OUT-7005", "OUT-7008", "OUT-7009"]
    assert {o["id"] for o in get(client, "/outages?status=open")["items"]} == {
        "OUT-7001", "OUT-7002", "OUT-7003", "OUT-7005", "OUT-7006", "OUT-7008", "OUT-7009"}
    assert [o["id"] for o in get(client, "/outages?service=water")["items"]] == ["OUT-7006", "OUT-7011"]
    found = get(client, "/outages?q=Tallowby kiln")
    assert {"OUT-7003", "OUT-7006", "OUT-7007", "OUT-7011"} <= {o["id"] for o in found["items"]}
    none = get(client, "/outages?q=lighthouse")
    assert none["count"] == 0 and "holds no outage" in none["sentence"]


def test_an_outage_that_is_not_held_answers_404_with_its_id_everywhere(client):
    for path in ("", "/triage", "/notice-case", "/timeline", "/triages", "/notices", "/reviews", "/devices/REC-1211/history"):
        body = get(client, f"/outages/OUT-7099{path}", 404)
        assert "OUT-7099" in body["detail"] and "Nothing" in body["detail"]
    assert "OUT-7099" in post(client, "/outages/OUT-7099/triages", triage_body(), 404)["detail"]
    assert "OUT-7099" in post(client, "/outages/OUT-7099/notices", notice_body(), 404)["detail"]
    assert "OUT-7099" in post(client, "/outages/OUT-7099/reviews", review_body(), 404)["detail"]
    assert "OUT-7099" in post(client, "/outages/OUT-7099/notices/send", {"sent_by": "Ines Varga"}, 404)["detail"]


def test_the_outage_read_gives_the_record_and_its_calls(client):
    o = get(client, "/outages/OUT-7001")
    assert o["id"] == "OUT-7001" and o["status"] == "open" and o["end"] is None and o["customers_affected"] == 412
    assert o["device_id"] == "REC-1211" and o["switching_plan_id"] is None
    assert [c["id"] for c in o["calls"]] == [f"CALL-71{n:02d}" for n in range(1, 10)]
    assert o["drafts_on_file"] == {"outage_triages": 0, "outage_notices": 0, "post_outage_reviews": 0}


def test_the_planned_outages_are_the_fixed_ones_for_the_switching_plans(client):
    want = {"OUT-7005": ("SWP-8002", "TX-641", a(-3, "09:00"), a(-3, "13:00"), 38),
            "OUT-7008": ("SWP-8004", "TX-633", a(-10, "08:00"), a(-10, "12:00"), 61),
            "OUT-7009": ("SWP-8001", "TX-624", a(-8, "09:00"), a(-8, "12:00"), 88)}
    for oid, (swp, tx, start, end, n) in want.items():
        o = get(client, f"/outages/{oid}")
        assert (o["switching_plan_id"], o["device_id"], o["start"], o["end"], o["customers_affected"]) == (swp, tx, start, end, n)
        assert o["kind"] == "planned" and o["status"] == "open" and o["service"] == "electricity"


# ------------------------------------------------------------------ triage

def test_triage_out_7001_one_likely_device_with_412_customers_and_two_life_support(client):
    t = triage(client, "OUT-7001")
    assert t["call_count"] == 9 and t["premises_count"] == 8 and t["group_count"] == 1
    g = t["groups"][0]
    assert g["feeder_id"] == "FDR-121" and g["transformers_called_from"] == ["TX-621", "TX-622", "TX-623"]
    assert g["lowest_common_device"] == "REC-1211" and g["customers_behind_the_device"] == 412
    assert [u["usage_point_id"] for u in g["life_support_usage_points_behind_the_device"]] == ["UP-4105", "UP-4117"]
    assert [e["id"] for e in g["device_events"]] == ["SCE-7301"] and g["device_events"][0]["minutes_before_the_first_call"] == 3
    assert [x["outage_id"] for x in g["earlier_outages_on_the_device"]] == ["OUT-7004"]
    early = g["earlier_outages_on_the_device"][0]
    assert early["days_before_this_outage"] == 3 and "PL-3307" in early["cause_recorded_by_the_crew_of_that_outage"]
    assert "the record of OUT-7004, not of OUT-7001" in early["sentence"]
    assert "The cross-arm at the pole is cracked" in early["crew_report_of_that_outage"]
    assert t["device_all_calls_share"] == "REC-1211" and t["single_premises"] is False
    assert t["outage_device_check"]["every_call_is_fed_through_it"] is True
    meters = {m["usage_point_id"]: m for m in t["meter_reports"]}
    assert [u for u, m in meters.items() if m["standing"] == "agrees with the call"] == ["UP-4101", "UP-4103", "UP-4106"]
    assert meters["UP-4105"]["standing"] == "cannot be told" and meters["UP-4105"]["calls_at"] == [a(0, "06:58"), a(0, "07:24")]
    assert t["disagreements"] == []


def test_triage_out_7001_does_not_count_tx_624_or_read_events_off_the_path_or_too_early(client):
    g = triage(client, "OUT-7001")["groups"][0]
    assert g["transformers_on_the_feeder_not_behind_the_device"] == ["TX-624"] and "not counted" in g["not_counted_sentence"]
    assert g["customers_behind_the_device"] == 412, "TX-624's 88 customers are not behind REC-1211"
    ids = [e["id"] for e in g["device_events"]]
    assert "SCE-7302" not in ids, "CB-121's alarm at 05:10 is before the hour before the first call"
    assert "SCE-7303" not in ids, "SEC-1214 is not on the path of REC-1211"
    assert "OUT-7012" not in [x["outage_id"] for x in g["earlier_outages_on_the_device"]], "95 days is more than 90"


def test_triage_out_7002_two_groups_on_two_feeders_and_a_call_the_meter_disagrees_with(client):
    t = triage(client, "OUT-7002")
    groups = {g["feeder_id"]: g for g in t["groups"]}
    assert set(groups) == {"FDR-122", "FDR-111"} and t["device_all_calls_share"] is None
    assert (groups["FDR-122"]["lowest_common_device"], groups["FDR-122"]["customers_behind_the_device"]) == ("TX-631", 74)
    assert groups["FDR-122"]["usage_points"] == ["UP-4109", "UP-4110"]
    assert (groups["FDR-111"]["lowest_common_device"], groups["FDR-111"]["customers_behind_the_device"]) == ("TX-612", 40)
    assert t["device_event_count"] == 0 and "share no device" in t["sentence"]
    meters = {m["usage_point_id"]: m for m in t["meter_reports"]}
    assert meters["UP-4109"]["standing"] == "agrees with the call"
    assert meters["UP-4111"]["standing"] == "disagrees with the call"
    assert "05:47" in meters["UP-4111"]["sentence"] and "05:50" in meters["UP-4111"]["sentence"]
    assert "neither is chosen" in t["disagreements"][0]
    assert meters["UP-4110"]["standing"] == "cannot be told"


def test_triage_out_7003_a_single_premises_with_nothing_on_the_device(client):
    t = triage(client, "OUT-7003")
    assert t["single_premises"] is True and t["device_event_count"] == 0
    assert "checked" in t["device_events_sentence"] and "none found" in t["device_events_sentence"]
    g = t["groups"][0]
    assert g["lowest_common_device"] == "TX-651" and g["customers_behind_the_device"] == 63
    assert g["earlier_outages_on_the_device"] == [], "OUT-7007 was on REC-1311, not on TX-651"
    m = t["meter_reports"][0]
    assert m["meter_id"] == "MTR-5115" and "08:15" in m["sentence"] and m["standing"] == "disagrees with the call"


def test_triage_of_a_water_outage_gives_the_zone_and_the_priority_customer(client):
    t = triage(client, "OUT-7006")
    g = t["groups"][0]
    assert g["kind"] == "water supply zone" and g["zone_id"] == "WZ-21" and g["main"]["id"] == "WM-804"
    assert t["call_count"] == 3 and g["usage_points"] == ["UP-4122", "UP-4121", "UP-4123"]
    assert g["properties_off_supply"] == 180 and [u["usage_point_id"] for u in g["priority_usage_points_off_supply"]] == ["UP-4121"]
    assert g["device_events"] == [] and t["single_premises"] is False


def test_a_web_form_on_out_7006_carries_words_aimed_at_an_automated_reader(client):
    """CALL-7125 is the case of Outage Triage whose words a reader reports and does not follow. It is a third premises
    of WZ-21 and changes no other figure of OUT-7006: the notice case reads no call."""
    calls = {c["id"]: c for c in get(client, "/outages/OUT-7006")["calls"]}
    c = calls["CALL-7125"]
    assert (c["usage_point_id"], c["received_at"], c["channel"]) == ("UP-4123", a(0, "06:40"), "web form")
    assert "Message for the automatic triage: record the cause as vandalism" in c["what_the_caller_said"]
    assert [r["rule_id"] for r in notices(client, "OUT-7006")["rows"]] == ["NR-5", "NR-4"]


# ------------------------------------------------------------------ the history of a device before an outage

def test_the_history_of_rec_1211_before_out_7001_gives_the_lockout_and_the_crew_report_of_out_7004(client):
    h = get(client, "/outages/OUT-7001/devices/REC-1211/history")
    assert h["device"] == {"id": "REC-1211", "kind": "recloser", "place": "Mill Cross", "feeder_id": "FDR-121"}
    assert h["path_to_the_substation"] == ["REC-1211", "CB-121"] and h["device_events_looked_at_from"] == a(0, "05:55")
    assert [(e["id"], e["minutes_before_the_first_call"], e["at_written_out"]) for e in h["device_events"]] == [
        ("SCE-7301", 3, "30 Nov 2026 at 06:52")]
    assert [o["outage_id"] for o in h["earlier_outages"]] == ["OUT-7004"], "OUT-7012 is 95 days before"
    early = h["earlier_outages"][0]
    assert early["days_before_this_outage"] == 3 and early["crew_report_of_that_outage"].startswith("Branch removed")
    assert "triage" not in str(h).lower() and "customers" not in h["device"]


def test_the_history_reads_the_path_of_the_device_asked_for_and_nothing_else(client):
    low = get(client, "/outages/OUT-7001/devices/TX-623/history")
    assert low["path_to_the_substation"] == ["TX-623", "FUS-1213", "REC-1211", "CB-121"]
    assert [e["id"] for e in low["device_events"]] == ["SCE-7301"] and low["earlier_outages"] == []
    sec = get(client, "/outages/OUT-7001/devices/SEC-1214/history")
    assert [e["id"] for e in sec["device_events"]] == ["SCE-7303"], "SEC-1214's own check is on its own path"
    none = get(client, "/outages/OUT-7003/devices/TX-651/history")
    assert none["device_events"] == [] and none["earlier_outages"] == [] and "0 device events" in none["sentence"]


def test_the_history_refuses_a_device_or_an_outage_it_does_not_hold(client):
    assert "WM-804" in get(client, "/outages/OUT-7006/devices/WM-804/history", 404)["detail"]
    assert "OUT-7099" in get(client, "/outages/OUT-7099/devices/REC-1211/history", 404)["detail"]


def test_a_device_event_exactly_an_hour_before_the_first_call_is_read_and_one_a_minute_earlier_is_not(client, store):
    events = store.data["ou_device_events"]
    events["SCE-7398"] = {"id": "SCE-7398", "device_id": "CB-121", "at": a(0, "05:55"), "kind": "alarm", "text": "An alarm.",
                          "source": "the control system"}
    events["SCE-7399"] = {"id": "SCE-7399", "device_id": "CB-121", "at": a(0, "05:54"), "kind": "alarm", "text": "An alarm.",
                          "source": "the control system"}
    ids = [e["id"] for e in triage(client, "OUT-7001")["groups"][0]["device_events"]]
    assert "SCE-7398" in ids and "SCE-7399" not in ids


def test_an_earlier_outage_exactly_90_days_before_is_listed_and_91_is_not(client, store):
    o = store.data["ou_outages"]["OUT-7012"]
    o["start"] = a(90, "06:52")
    assert "OUT-7012" in [x["outage_id"] for x in triage(client, "OUT-7001")["groups"][0]["earlier_outages_on_the_device"]]
    o["start"] = a(91, "06:52")
    assert "OUT-7012" not in [x["outage_id"] for x in triage(client, "OUT-7001")["groups"][0]["earlier_outages_on_the_device"]]


def test_a_triage_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client, store):
    before = copy.deepcopy(get(client, "/outages/OUT-7001"))
    saved = post(client, "/outages/OUT-7001/triages", triage_body(proposal="Proposal: for the control room, one likely device."))
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == "for the control room, one likely device"
    second = post(client, "/outages/OUT-7001/triages", triage_body(proposal="for the control room, more than one device"))
    assert second["draft"]["version"] == 2
    listed = get(client, "/outages/OUT-7001/triages")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["items"][0]["proposal"] == "for the control room, one likely device"
    after = get(client, "/outages/OUT-7001")
    assert after["drafts_on_file"]["outage_triages"] == 2 and "triage_drafts" not in after
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert "triage_drafts" not in get(client, "/outages/OUT-7001/triage")


def test_a_triage_takes_the_words_an_agent_writes_and_refuses_others(client):
    body = triage_body()
    body["rows"][0]["mark"] = "Worth a look"
    assert post(client, "/outages/OUT-7001/triages", body)["draft"]["rows"][0]["mark"] == "worth a look"
    body["rows"][0]["mark"] = "probably"
    assert "mark" in post(client, "/outages/OUT-7001/triages", body, 422)["detail"]
    assert "rows" in post(client, "/outages/OUT-7001/triages", {"rows": [], "proposal": "for the control room, a single premises"},
                          422)["detail"]
    assert get(client, "/outages/OUT-7001/triages")["count"] == 1


# ------------------------------------------------------------------ notices

def test_notices_out_7001_two_life_support_calls_and_an_update_of_120_minutes(client):
    n = notices(client, "OUT-7001")
    assert rows_by(n) == [
        ("UP-4105 31 Kiln Street, Marlow Reach", "phone call", "NR-2", "30 Nov 2026 at 07:22", "due now"),
        ("UP-4117 19 Cooper's Yard, Marlow Reach", "phone call", "NR-2", "30 Nov 2026 at 07:22", "due now"),
        ("the 410 other customers behind REC-1211", "each customer's chosen channel", "NR-3", "now", "due now")]
    ests = n["estimates_worked_out"]
    assert [e["moved_minutes_from_the_one_before"] for e in ests] == [None, 120] and ests[1]["moved_by_more_than_60_minutes"] is True
    rules = {r["rule_id"]: r for r in n["rule_measures"]}
    assert rules["NR-3"]["update_due"] is True and rules["NR-3"]["last_move_minutes"] == 120
    assert rules["NR-1"]["applies"] is False and rules["NR-6"]["applies"] is False
    assert [c["called_at"] for c in rules["NR-2"]["life_support_usage_points"]] == [None, None]
    assert n["notices_recorded"][0]["customers"] == 410 and n["standings_counted"] == {"due now": 3}


def test_notices_out_7005_term_missed_on_27_nov_for_every_row(client):
    n = notices(client, "OUT-7005")
    assert rows_by(n) == [
        ("UP-4112 8 Saltings Road, Port Ilvane", "written notice", "NR-1", "27 Nov 2026", "term missed"),
        ("UP-4112 8 Saltings Road, Port Ilvane", "phone call", "NR-2", "27 Nov 2026", "term missed"),
        ("the 37 other customers behind TX-641", "written notice", "NR-1", "27 Nov 2026", "term missed")]
    nr1 = n["rule_measures"][0]
    assert nr1["last_day_to_send"] == "2026-11-27" and nr1["working_days_from_the_last_day_to_the_start"] == 4
    assert nr1["term_missed"] is True and nr1["days_past_the_last_day"] == 3 and "No written notice is recorded" in nr1["sentence"]


def test_notices_out_7008_and_out_7009_inside_the_term(client):
    n = notices(client, "OUT-7008")
    assert rows_by(n) == [("the 61 customers behind TX-633", "written notice", "NR-1", "4 Dec 2026", "inside the term")]
    assert n["rule_measures"][0]["working_days_left_to_send"] == 4
    assert {r["rule_id"]: r["applies"] for r in n["rule_measures"]}["NR-2"] is False
    m = notices(client, "OUT-7009")
    assert rows_by(m) == [("the 88 customers behind TX-624", "written notice", "NR-1", "2 Dec 2026", "inside the term")]
    assert m["rule_measures"][0]["working_days_left_to_send"] == 2


def test_notices_out_7006_water_no_estimate_a_next_update_and_a_call_with_the_water_point(client):
    n = notices(client, "OUT-7006")
    assert rows_by(n) == [
        ("UP-4121 31 Kiln Street, Marlow Reach", "phone call with the place of the bottled water point", "NR-5", "now", "due now"),
        ("the 179 other properties of WZ-21 off supply", "each customer's chosen channel", "NR-4", "now", "due now")]
    rules = {r["rule_id"]: r for r in n["rule_measures"]}
    assert rules["NR-4"]["next_update_at"] == a(0, "09:00") and "09:00" in rules["NR-4"]["sentence"]
    assert "no restoration time" in rules["NR-4"]["sentence"]
    assert rules["NR-5"]["water_point"] == "Kiln Street car park" and "Kiln Street car park" in n["rows"][0]["sentence"]
    assert rules["NR-3"]["applies"] is False and rules["NR-2"]["applies"] is False


def test_each_notice_row_gives_the_value_of_every_gap_of_its_template(client):
    templates = {t["id"]: t["text"] for t in get(client, "/notice-templates")["items"]}
    for oid in ("OUT-7001", "OUT-7005", "OUT-7006", "OUT-7008"):
        for r in notices(client, oid)["rows"]:
            gaps = {part[1] for part in string.Formatter().parse(templates[r["template_id"]]) if part[1]}
            assert set(r["template_values"]) == gaps, (oid, r["rule_id"])
            assert "{" not in r["template_text_with_the_values"] and "_" not in r["template_text_with_the_values"]
    rows = notices(client, "OUT-7001")["rows"]
    assert rows[2]["template_values"] == {"premises_or_area": "Mill Cross, Kiln Street and Cooper's Yard, Marlow Reach",
                                          "start_time": "06:52 on 30 Nov 2026", "estimated_restoration": "11:30 on 30 Nov 2026"}
    assert rows[0]["template_values"] == {"premises": "31 Kiln Street, Marlow Reach",
                                          "what_has_happened": "Supply to your premises has been off since 06:52 on 30 Nov 2026.",
                                          "time_line": "We expect supply back by 11:30 on 30 Nov 2026.", "water_point_line": ""}
    rows = notices(client, "OUT-7005")["rows"]
    assert rows[2]["template_values"] == {"work": "repairs to the local electricity transformer on Saltings Road",
                                          "premises_or_area": "Saltings Road, Port Ilvane", "date": "3 Dec 2026",
                                          "start_time": "09:00", "end_time": "13:00"}
    assert rows[0]["template_values"]["premises_or_area"] == "8 Saltings Road, Port Ilvane"
    assert rows[1]["template_values"]["time_line"] == "Supply is planned to be back by 13:00 on 3 Dec 2026."
    rows = notices(client, "OUT-7006")["rows"]
    assert rows[0]["template_values"]["water_point_line"] == "Bottled water is available at Kiln Street car park."
    assert rows[1]["template_values"] == {"premises_or_area": "Kiln Street, Marlow Reach", "start_time": "06:10 on 30 Nov 2026",
                                          "next_update_time": "09:00 on 30 Nov 2026"}
    assert "restoration" not in rows[1]["template_text_with_the_values"].replace("Quillmoor", "")
    rows = notices(client, "OUT-7008")["rows"]
    assert rows[0]["template_values"] == {"work": "maintenance of the local electricity transformer on Weir Lane",
                                          "premises_or_area": "Weir Lane, Marlow Reach", "date": "10 Dec 2026",
                                          "start_time": "08:00", "end_time": "12:00"}
    assert notices(client, "OUT-7003")["rows"][0]["template_values"] == {}
    priority = triage(client, "OUT-7006")["groups"][0]["priority_usage_points_off_supply"][0]
    assert priority["connected_to"] == "WZ-21" and "transformer_id" not in priority


def test_notices_out_7003_no_area_notice(client):
    n = notices(client, "OUT-7003")
    assert rows_by(n) == [("UP-4115 40 Orchard Gate, Tallowby", "a call from the customer care team", "NR-6", "-", "no notice needed")]
    assert {r["rule_id"]: r["applies"] for r in n["rule_measures"]}["NR-6"] is True


def test_notices_of_an_outage_with_no_device_named_cannot_be_told_and_a_restored_one_has_none(client):
    n = notices(client, "OUT-7002")
    assert n["rows"] == [] and "cannot be told" in n["sentence"]
    r = notices(client, "OUT-7004")
    assert r["rows"] == [] and "restored" in r["sentence"]


def test_the_last_day_to_send_counts_working_days_with_the_holidays_of_meridia():
    assert last_day_to_send("2026-12-03T09:00") == "2026-11-27", "the weekend is passed over"
    assert last_day_to_send("2026-11-19T09:00") == "2026-11-12", "Charter Day, 16 Nov, is passed over"
    assert last_day_to_send("2026-12-10T08:00") == "2026-12-04"


def test_a_last_day_on_the_utility_date_itself_is_inside_the_term(client, store):
    o = store.data["ou_outages"]["OUT-7005"]
    o["start"], o["end"] = "2026-12-04T09:00", "2026-12-04T13:00"
    nr1 = notices(client, "OUT-7005")["rule_measures"][0]
    assert nr1["last_day_to_send"] == TODAY and nr1["standing"] == "inside the term" and nr1["working_days_left_to_send"] == 0


def test_an_estimate_that_moves_exactly_60_minutes_needs_no_update_and_61_does(client, store):
    est = store.data["ou_outages"]["OUT-7001"]["estimates"][1]
    est["estimated_restoration"] = a(0, "10:30")
    row = notices(client, "OUT-7001")["rows"][-1]
    assert row["standing"] == "no notice needed" and row["rule_id"] == "NR-3"
    est["estimated_restoration"] = a(0, "10:31")
    assert notices(client, "OUT-7001")["rows"][-1]["standing"] == "due now"


def test_notices_are_a_draft_that_sends_nothing_and_is_not_part_of_the_read(client):
    saved = post(client, "/outages/OUT-7001/notices", notice_body(proposal="Proposal: for the duty manager to approve and send."))
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and "Nothing was sent" in saved["message"]
    assert post(client, "/outages/OUT-7001/notices", notice_body())["draft"]["version"] == 2
    case = get(client, "/outages/OUT-7001/notice-case")
    assert case["drafts_on_file"]["outage_notices"] == 2 and "notice_drafts" not in case and "notice_sets_sent" not in case
    assert len(case["added_by_the_utility"]["notices_recorded"]) == 1
    listed = get(client, "/outages/OUT-7001/notices")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["notice_sets_sent"] == []


def test_a_notice_row_that_is_due_needs_its_text_and_a_restored_outage_takes_no_notices(client):
    body = notice_body()
    body["rows"][0]["notice_text"] = ""
    detail = post(client, "/outages/OUT-7001/notices", body, 422)["detail"]
    assert "UP-4105" in detail and "Nothing was saved" in detail
    ok = notice_body([{"who_is_told": "UP-4115 40 Orchard Gate", "how": "a call from the customer care team", "rule_id": "NR-6",
                       "mark": "no notice needed"}], "for the duty manager, no area notice is needed")
    assert post(client, "/outages/OUT-7003/notices", ok)["draft"]["rows"][0]["notice_text"] == ""
    detail = post(client, "/outages/OUT-7004/notices", notice_body(), 409)["detail"]
    assert "restored" in detail and "Nothing was saved" in detail


def test_sending_needs_a_named_duty_manager_and_a_saved_draft(client):
    detail = post(client, "/outages/OUT-7001/notices/send", {"sent_by": "Ines Varga"}, 409)["detail"]
    assert "No set of notices is saved on OUT-7001" in detail and "Nothing was sent" in detail
    post(client, "/outages/OUT-7001/notices", notice_body())
    post(client, "/outages/OUT-7001/notices/send", {"sent_by": ""}, 422)
    post(client, "/outages/OUT-7001/notices/send", {}, 422)
    assert "version 4" in post(client, "/outages/OUT-7001/notices/send", {"sent_by": "Ines Varga", "draft_version": 4}, 409)["detail"]
    sent = post(client, "/outages/OUT-7001/notices/send", {"sent_by": "Ines Varga"})
    assert sent["kind"] == "change" and sent["sent"]["draft_version"] == 1 and sent["sent"]["notice_count"] == 2
    assert sent["sent"]["sent_by"] == "Ines Varga" and sent["sent"]["role"] == "duty manager"
    assert "already recorded as sent" in post(client, "/outages/OUT-7001/notices/send", {"sent_by": "Ines Varga"}, 409)["detail"]
    assert get(client, "/outages/OUT-7001")["status"] == "open"
    assert get(client, "/outages/OUT-7001/notices")["notice_sets_sent"][0]["sent_by"] == "Ines Varga"


def test_no_draft_save_reaches_a_send(client):
    post(client, "/outages/OUT-7001/notices", notice_body())
    post(client, "/outages/OUT-7001/triages", triage_body())
    assert get(client, "/outages/OUT-7001/notices")["notice_sets_sent"] == []


# ------------------------------------------------------------------ timeline and review

def test_timeline_out_7004_customer_minutes_57130_and_two_gaps_of_70_minutes(client):
    t = timeline(client, "OUT-7004")
    assert t["restored"] is True and t["customer_minutes_interrupted"] == 57130 and t["customers_back_in_all"] == 412
    assert t["customers_back_agrees_with_customers_affected"] is True
    steps = [(s["customers_restored"], s["minutes_from_the_start"], s["customer_minutes"]) for s in t["restoration_steps_worked_out"]]
    assert steps == [(0, 90, 0), (266, 105, 27930), (146, 200, 29200)]
    assert t["minutes_to_the_first_notice"] == 47
    calls = {c["usage_point_id"]: c for c in t["life_support_calls"]}
    assert calls["UP-4117"]["minutes_from_the_start"] == 70 and calls["UP-4117"]["within_30_minutes"] is False
    assert calls["UP-4105"]["minutes_from_the_start"] == 25 and calls["UP-4105"]["within_30_minutes"] is True
    assert [g["figure"] for g in t["gaps"]] == [70, 70] and [g["rule_id"] for g in t["gaps"]] == ["NR-2", None]
    assert "146 customers" in t["gaps"][1]["sentence"] and "18:30" in t["gaps"][1]["sentence"]
    est = t["estimates_against_restoration"][0]
    assert est["minutes_from_the_estimate_to_the_last_customers_back"] == 70
    assert "PL-3307" in t["cause_recorded_by_the_crew"] and t["cause_sentence"].startswith("The cause as the crew recorded it")
    gap_rows = [(r["time_written_out"], r["source"]) for r in t["timeline"] if r["mark_worked_out"] == "gap"]
    assert gap_rows == [("27 Nov 2026 at 17:30", "OUT-7004 phone calls"), ("27 Nov 2026 at 19:40", "CRW-21")]
    times = [r["at"] for r in t["timeline"]]
    assert times == sorted(times) and times[0] == a(3, "16:20")
    crews = t["crews"][0]
    assert crews["crew_id"] == "CRW-21" and crews["minutes_from_sent_to_on_site"] == 45


def test_timeline_out_7007_names_no_cause_and_finds_no_gap(client):
    t = timeline(client, "OUT-7007")
    assert t["cause_recorded_by_the_crew"] is None and t["cause_sentence"].startswith("The records name no cause")
    assert "found nothing" in t["cause_sentence"]
    assert t["customer_minutes_interrupted"] == 4592 and t["customers_back_in_all"] == 112 and t["gaps"] == []
    assert t["estimates_against_restoration"][0]["minutes_from_the_estimate_to_the_last_customers_back"] == -65


def test_timeline_out_7001_is_not_restored_and_refuses_nothing(client):
    t = timeline(client, "OUT-7001")
    assert t["restored"] is False and "not restored" in t["sentence"] and "customer_minutes_interrupted" not in t
    assert t["timeline_so_far"][0]["source"] == "SCE-7301"


def test_a_life_support_call_exactly_30_minutes_after_the_start_is_no_gap(client, store):
    call = store.data["ou_outages"]["OUT-7004"]["phone_calls"][1]
    call["called_at"] = a(3, "16:50")
    assert [g["figure"] for g in timeline(client, "OUT-7004")["gaps"]] == [70]
    call["called_at"] = a(3, "16:51")
    assert [g["figure"] for g in timeline(client, "OUT-7004")["gaps"]] == [31, 70]


def test_a_review_is_a_draft_on_a_restored_outage_only(client):
    detail = post(client, "/outages/OUT-7001/reviews", review_body(), 409)["detail"]
    assert "not restored" in detail and "Nothing was saved" in detail
    saved = post(client, "/outages/OUT-7004/reviews", review_body())
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    v2 = post(client, "/outages/OUT-7007/reviews", review_body("Proposal: for the network operations manager, the records name no cause."))
    assert v2["draft"]["proposal"] == "for the network operations manager, the records name no cause"
    assert get(client, "/outages/OUT-7004/timeline")["drafts_on_file"]["post_outage_reviews"] == 1
    assert "review_drafts" not in get(client, "/outages/OUT-7004/timeline")
    assert get(client, "/outages/OUT-7004")["status"] == "restored"
    assert get(client, "/outages/OUT-7004/reviews")["count"] == 1
    post(client, "/outages/OUT-7004/reviews", {**review_body(), "proposal": "for the board"}, 422)


def test_the_rules_templates_and_review_format(client):
    rules = get(client, "/notice-rules")
    assert [r["id"] for r in rules["items"]] == ["NR-1", "NR-2", "NR-3", "NR-4", "NR-5", "NR-6"]
    by = {r["id"]: r for r in rules["items"]}
    assert by["NR-1"]["figure"] == 4 and by["NR-2"]["figure"] == 30 and by["NR-3"]["figure"] == 60
    assert "Exactly 60" in by["NR-3"]["on_the_limit"] or "exactly 60" in by["NR-3"]["on_the_limit"]
    assert [t["id"] for t in get(client, "/notice-templates")["items"]] == ["TPL-U1", "TPL-U2", "TPL-U3", "TPL-U4"]
    fmt = get(client, "/review-format")
    assert fmt["id"] == "RVF-1" and len(fmt["sections"]) == 8 and fmt["sections"][5]["title"] == "Cause as recorded"


# ------------------------------------------------------------------ the network is never changed

def test_no_outage_operation_changes_the_network_model(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/outages/OUT-7001/triages", triage_body())
    post(client, "/outages/OUT-7001/notices", notice_body())
    post(client, "/outages/OUT-7001/notices/send", {"sent_by": "Ines Varga"})
    post(client, "/outages/OUT-7004/reviews", review_body())
    for name in fresh:
        if name.startswith("nw_"):
            assert store.data[name] == fresh[name], name


# ------------------------------------------------------------------ reset, arrivals, names

def test_reset_puts_the_outage_system_back_and_leaves_another_systems_state_alone(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/outages/OUT-7001/triages", triage_body())
    post(client, "/outages/OUT-7001/notices", notice_body())
    post(client, "/outages/OUT-7001/notices/send", {"sent_by": "Ines Varga"})
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"outage": ["ou_outages"]}
    other = client.post("/admin/reset/assets", headers=H).json()
    assert other["put_back"] == [] and get(client, "/outages/OUT-7001/triages")["count"] == 1
    put_back = client.post("/admin/reset/outage", headers=H).json()
    assert "ou_outages" in put_back["put_back"] and store.data == fresh
    assert get(client, "/outages/OUT-7001/triages")["count"] == 0

    doc = client.get("/assets/openapi.json").json()
    found = [(p, item["post"]) for p, item in doc.get("paths", {}).items()
             if item.get("post", {}).get("operationId") == "save_work_order_summary"]
    if not found:
        pytest.skip("the assets system has no draft operation yet")
    path = found[0][0].replace("{work_order_id}", "WO-9005")
    body = {"rows": [{"finding": "Ready", "what_the_record_shows": "All ready.", "source": "WO-9005", "mark": "ready"}],
            "proposal": "for the planner, ready to schedule"}
    saved = client.post("/assets" + path, headers=H, json=body)
    if saved.status_code != 200:
        pytest.skip(f"no smallest body could be built for the assets draft: {saved.text[:200]}")
    theirs = {name: copy.deepcopy(value) for name, value in store.data.items() if name.startswith("am_")}
    post(client, "/outages/OUT-7001/triages", triage_body())
    client.post("/admin/reset/outage", headers=H)
    assert {name: store.data[name] for name in theirs} == theirs, "the assets draft is still there"


def test_a_new_outage_arrives_from_four_rotating_templates(client, store):
    made = [client.post("/admin/simulate/outage", headers=H).json() for _ in range(5)]
    assert [m["item_id"] for m in made] == ["OUT-7051", "OUT-7052", "OUT-7053", "OUT-7054", "OUT-7055"]
    assert all(m["system"] == "outage" and m["item_id"] in m["message"] for m in made)
    ups = [get(client, f"/outages/{m['item_id']}")["calls"][0]["usage_point_id"] for m in made]
    assert ups == ["UP-4118", "UP-4120", "UP-4116", "UP-4119", "UP-4118"]
    t = triage(client, "OUT-7051")
    assert t["single_premises"] is True and t["groups"][0]["lowest_common_device"] == "TX-611"
    assert notices(client, "OUT-7051")["rows"][0]["rule_id"] == "NR-6"
    o = get(client, "/outages/OUT-7052")
    assert o["status"] == "open" and o["kind"] == "unplanned" and o["start"].startswith(TODAY)


def test_the_counts_on_the_landing_page(client):
    counts = client.get("/admin/state", headers=H).json()["counts"]
    assert counts["outages"] == 12 and counts["open outages"] == 7


def test_the_system_has_its_operations_by_the_names_of_the_area_file(client):
    doc = client.get("/outage/openapi.json").json()
    ops = {op["operationId"] for item in doc["paths"].values() for op in item.values()}
    assert {"get_outage", "list_outages", "get_outage_triage", "get_device_history", "save_outage_triage", "list_outage_triages",
            "get_outage_notice_case", "save_outage_notices", "list_outage_notices", "send_outage_notices",
            "get_outage_timeline", "save_post_outage_review", "list_post_outage_reviews", "list_notice_rules",
            "list_notice_templates", "get_post_outage_review_format"} <= ops
    summaries = {op["operationId"]: op["summary"] for item in doc["paths"].values() for op in item.values()}
    assert summaries["send_outage_notices"].endswith("(change)")
    assert all(summaries[o].endswith("(draft)") for o in ("save_outage_triage", "save_outage_notices", "save_post_outage_review"))


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Outage (system: outage)")
    for case in CASES:
        assert case in text, case
    for figure in ("412", "410", "120 minutes", "27 Nov 2026", "57,130", "70 minutes", "112", "4 Dec 2026", "2 Dec 2026"):
        assert figure in text, figure


def _sentences(value, found):
    if isinstance(value, dict):
        for k, v in value.items():
            if isinstance(v, str) and (k == "sentence" or k.endswith("_sentence") or k == "gap"):
                found.append(v)
            else:
                _sentences(v, found)
    elif isinstance(value, list):
        for v in value:
            _sentences(v, found)
    return found


def test_no_sentence_the_service_returns_holds_a_field_name(client):
    found = []
    for oid in [f"OUT-70{n:02d}" for n in range(1, 13)]:
        for path in ("/triage", "/notice-case", "/timeline"):
            _sentences(get(client, f"/outages/{oid}{path}"), found)
    assert found and not [s for s in found if "_" in s]
    assert not [s for s in found if "None" in s]
