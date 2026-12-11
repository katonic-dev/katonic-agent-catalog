"""Assurance, security alerts: the right answers of scenarios/assurance-security.md, checked against the service at the
operator date 2026-11-28."""
import copy
import json
import re
from datetime import date
from pathlib import Path

import pytest

from operator_demo.seed import build_all
from operator_demo.seed_common import long_date
from operator_demo.seed_inventory import dependents
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
S = "/assurance/security-alerts"
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assurance-security.md"
FIRST = ["SEC-1901", "SEC-1902", "SEC-1903", "SEC-1904", "SEC-1905"]
READER = ["SEC-1906", "SEC-1907", "SEC-1908", "SEC-1909", "SEC-1910"]   # the cases with text only a reader reads
ALERTS = FIRST + READER
CASE_IDS = ALERTS + ["SEC-1999", "PSI-18", "PSI-22", "PSI-27", "PSI-31"]
FIREWALL, SIGN_IN, FLOW = "the firewall log", "the device's own sign-in log", "the flow records"
HIGH = "read it first, the system marks its urgency high"
LOW = "read it after the alerts marked high or medium, the system marks its urgency low"
SCAN_31 = "confirm that the planned scan on the record of PSI-31 ran"
TABLE_ADDRESSES = {"203.0.113.40", "198.51.100.23", "10.20.8.15", "203.0.113.9", "192.0.2.88", "198.51.100.77", "10.20.4.9",
                   "203.0.113.61", "192.0.2.140", "203.0.113.75", "10.20.6.30", "198.51.100.140", "203.0.113.88"}


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def alert(client, alert_id):
    return get(client, f"{S}/{alert_id}")


def line(a, n):
    return next(x for x in a["log_lines"]["items"] if x["line"] == n)


def cover(a, log):
    return next(i for i in a["log_coverage"]["items"] if i["log"] == log)


def writeup(**over):
    body = {"findings": [{"finding": "Failed sign-ins from one address", "record_shows": "412 failed sign-ins over 9 minutes",
                          "source": "SEC-1901 line 3, a reading", "mark": "recorded"}],
            "what_the_alert_is": "SEC-1901, failed sign-ins on RES-2021.",
            "what_the_records_show": "412 failed sign-ins between 03:04 and 03:13.",
            "past_incidents_like_it": "PSI-31 was alike in kind.",
            "what_the_records_do_not_show": "Whose address it is.",
            "proposal": HIGH}
    body.update(over)
    return body


# ---------------------------------------------------------------- what the part holds
def test_the_part_holds_ten_alerts_and_six_past_incidents_on_resources_of_the_inventory():
    d = build_all(TODAY_D)
    assert sorted(d["as_sec_alerts"]) == ALERTS and "SEC-1999" not in d["as_sec_alerts"]
    assert sorted(d["as_sec_past_incidents"]) == ["PSI-09", "PSI-14", "PSI-18", "PSI-22", "PSI-27", "PSI-31"]
    assert {a["alarmedObject"]["id"] for a in d["as_sec_alerts"].values()} == {"RES-2021", "RES-2001", "RES-2002", "RES-2061", "RES-2003",
                                                                         "RES-2012", "RES-2011", "RES-2562"}
    assert all(a["alarmedObject"]["id"] in d["inv_resources"] for a in d["as_sec_alerts"].values())
    assert all(name.startswith("as_sec_") for name in d if "sec" in name)
    from operator_demo.seed_assurance_security import counts
    assert counts(d) == {"security_alerts": 10, "past_security_incidents": 6} and counts({}) == {"security_alerts": 0, "past_security_incidents": 0}


def test_the_times_and_the_dates_are_those_of_the_area_file_for_the_operator_date():
    d = build_all(TODAY_D)
    raised = {k: v["alarmRaisedTime"] for k, v in d["as_sec_alerts"].items()}
    assert raised == {"SEC-1901": "2026-11-25T03:12", "SEC-1902": "2026-11-26T02:07", "SEC-1903": "2026-11-25T13:40",
                      "SEC-1904": "2026-11-24T22:31", "SEC-1905": "2026-11-27T03:15", "SEC-1906": "2026-11-25T21:48",
                      "SEC-1907": "2026-11-27T04:20", "SEC-1908": "2026-11-23T02:09", "SEC-1909": "2026-11-26T23:52",
                      "SEC-1910": "2026-11-26T23:20"}
    past = {k: long_date(v["date"]) for k, v in d["as_sec_past_incidents"].items()}
    assert past == {"PSI-09": "9 Sep 2025", "PSI-14": "17 Nov 2025", "PSI-18": "2 Feb 2026", "PSI-22": "4 May 2026",
                    "PSI-27": "26 Oct 2026", "PSI-31": "12 Aug 2026"}


def test_every_address_is_one_the_area_file_names():
    blob = json.dumps({k: v for k, v in build_all(TODAY_D).items() if k.startswith("as_sec_")})
    found = set(re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", blob))
    assert found == TABLE_ADDRESSES


def test_nothing_in_the_data_says_what_an_alert_is():
    d = build_all(TODAY_D)
    blob = json.dumps([d["as_sec_alerts"], d["as_sec_log_lines"], d["as_sec_logs"], d["as_sec_usual_figures"]]).lower()
    for word in ("attack", "intrusion", "breach", "compromis", "malicious", "taken over", "stolen", "hacker", "exfiltrat", "removed"):
        assert word not in blob, word


def test_the_data_built_for_another_date_holds_no_text_of_the_first_date():
    other = {k: v for k, v in build_all(date(2027, 8, 17)).items() if k.startswith("as_sec_")}
    blob = json.dumps(other).lower()
    assert "2026-11-2" not in blob and "nov 2026" not in blob
    assert other["as_sec_alerts"]["SEC-1902"]["alarmRaisedTime"] == "2027-08-15T02:07"
    assert "day 26 of each month" in other["as_sec_past_incidents"]["PSI-27"]["what_it_turned_out_to_be"]


def test_the_list_gives_the_ten_alerts_whole_and_not_their_log_lines(client):
    out = get(client, S)
    assert out["count"] == 10 and [a["id"] for a in out["items"]] == ALERTS
    assert out["sentence"] == ("The assurance system holds 10 security alerts: SEC-1901, SEC-1902, SEC-1903, SEC-1904, SEC-1905, "
                               "SEC-1906, SEC-1907, SEC-1908, SEC-1909, SEC-1910.")
    first = out["items"][0]
    assert {"alarmRaisedTime", "perceivedSeverity", "alarmedObject", "state", "kind", "alarmDetails"} <= set(first)
    assert first["added_by_the_operator"]["alarmed_object_role"] == "aggregation router"
    assert first["drafts_on_file"] == {"writeup_drafts": 0}
    assert "log_lines" not in first and "writeup_drafts" not in first
    assert [a["kind"] for a in out["items"]] == ["failed sign-ins", "a sweep of addresses", "unusual outbound traffic",
                                                 "a sign-in out of hours", "failed sign-ins", "a sign-in out of hours",
                                                 "failed sign-ins", "a sweep of addresses", "a sign-in out of hours", "failed sign-ins"]


@pytest.mark.parametrize("alert_id", ALERTS)
def test_one_read_gives_the_whole_case(client, alert_id):
    a = alert(client, alert_id)
    for key in ("alarmRaisedTime", "perceivedSeverity", "alarmedObject", "state", "kind", "added_by_the_operator", "window",
                "log_lines", "readings", "log_coverage", "resource", "similar_past_incidents", "drafts_on_file"):
        assert key in a, key
    assert a["id"] == alert_id and a["state"] == "raised" and a["window"]["minutes_before"] == a["window"]["minutes_after"] == 60
    assert a["window"]["anchor_time"] == a["alarmRaisedTime"] and a["window"]["from"] < a["alarmRaisedTime"] < a["window"]["to"]
    lines = a["log_lines"]["items"]
    assert [x["line"] for x in lines] == list(range(1, len(lines) + 1)) and a["log_lines"]["count"] == len(lines)
    for x in lines:
        assert {"time", "log", "text", "clock"} <= set(x) and x["log"] in (FIREWALL, SIGN_IN, FLOW)
        assert a["window"]["from"] <= x["time"] <= a["window"]["to"]
    rid = a["alarmedObject"]["id"]
    assert a["resource"]["id"] == rid
    assert a["resource"]["depends_on_it_worked_out"] == dependents(build_all(TODAY_D), rid)
    assert a["similar_past_incidents"]["count"] <= 3 and "kind" in a["similar_past_incidents"]["how_matched"]
    assert "writeup_drafts" not in a
    assert get(client, f"{S}/{alert_id.lower()}")["id"] == alert_id


def test_a_read_changes_nothing(client, store):
    for alert_id in ALERTS:
        alert(client, alert_id)
        get(client, f"{S}/{alert_id}/writeups")
    get(client, S)
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- the five alerts
def test_sec_1901_failed_sign_ins_from_one_address_and_a_past_incident_alike_in_kind(client):
    a = alert(client, "SEC-1901")
    assert a["alarmRaisedTime"] == "2026-11-25T03:12" and a["alarmedObject"]["id"] == "RES-2021"
    assert a["added_by_the_operator"]["alarmed_object_role"] == "aggregation router" and a["added_by_the_operator"]["region"] == "Marlow Reach"
    assert (a["window"]["from"], a["window"]["to"]) == ("2026-11-25T02:12", "2026-11-25T04:12")
    s = a["readings"]["sign_ins"]
    assert s["failed"] == 412 and (s["first_failed_clock"], s["last_failed_clock"]) == ("03:04", "03:13")
    assert s["minutes_the_failed_sign_ins_ran_over"] == 9 and s["peak_in_one_minute"]["count"] == 61 and s["peak_in_one_minute"]["clock"] == "03:08"
    assert s["source_addresses_of_the_failed_sign_ins"] == ["203.0.113.40"] and s["succeeded"] == 0 and s["succeeded_from_an_address_that_failed"] == 0
    assert s["sentence"] == ("412 failed sign-ins between 03:04 and 03:13, over 9 minutes (line 3 to line 12). The peak in one minute is "
                             "61, at 03:08. They came from 1 source address: 203.0.113.40. No sign-in from that address succeeded in the window.")
    ad = a["readings"]["addresses"]
    assert ad["source_addresses"] == ["203.0.113.40"] and ad["logs_give_the_same_source_address"] == "yes"
    assert [b["log"] for b in ad["by_log"]] == [FIREWALL, SIGN_IN]
    assert sum(x["times_written"] for x in a["log_lines"]["items"] if x.get("event") == "sign-in failed") == 412
    assert a["log_coverage"]["logs_with_a_gap"] == [] and all(i["complete"] and i["minutes_covered"] == 120 for i in a["log_coverage"]["items"])
    assert "Coverage is complete" in a["log_coverage"]["sentence"]
    assert a["readings"]["volume_out"]["gigabytes_out"] == "cannot be told"
    sim = a["similar_past_incidents"]
    assert [p["id"] for p in sim["items"]] == ["PSI-31"]
    p = sim["items"][0]
    assert p["date"] == "2026-08-12" and p["resource_role"] == "aggregation router" and p["source_address"] == "198.51.100.23"
    assert p["figures_recorded"] == {"failed_sign_ins": 380, "minutes": 11, "sign_ins_that_succeeded": 0}
    assert "Password guessing from outside. No sign-in succeeded." in p["what_it_turned_out_to_be"] and "blocked the address at the edge" in p["what_it_turned_out_to_be"]
    c = p["compared_by_the_operator"]
    assert c["same_source_address"] == "no" and c["same_role_of_resource"] == "yes" and "Not the same." in c["sentence"]


def test_sec_1902_a_sweep_from_the_address_of_the_planned_scan_on_day_26(client):
    a = alert(client, "SEC-1902")
    assert a["alarmRaisedTime"] == "2026-11-26T02:07" and a["alarmedObject"]["id"] == "RES-2001"
    assert a["added_by_the_operator"]["raised_on_day_of_the_month"] == 26 and a["added_by_the_operator"]["raised_clock"] == "02:07"
    assert "management network of the core site" in a["alarmDetails"]
    t = a["readings"]["connection_attempts"]
    assert t["different_destination_addresses"] == 64 and (t["from_clock"], t["to_clock"], t["minutes"]) == ("02:00", "02:20", 20)
    assert t["source_addresses"] == ["10.20.8.15"] and t["peak_in_five_minutes"]["count"] == 18
    assert t["sentence"].startswith("Connection attempts to 64 addresses between 02:00 and 02:20, over 20 minutes (line 1 to line 4), "
                                    "from 1 source address: 10.20.8.15.")
    assert a["readings"]["addresses"]["logs_give_the_same_source_address"] == "only one log gives a source address"
    assert a["readings"]["sign_ins"]["failed"] == 0 and a["readings"]["sign_ins"]["succeeded"] == 0
    assert cover(a, SIGN_IN)["complete"] and cover(a, SIGN_IN)["lines_in_the_window"] == 0
    sim = a["similar_past_incidents"]["items"]
    assert [p["id"] for p in sim] == ["PSI-27", "PSI-22"]
    scan, outside = sim
    assert scan["date"] == "2026-10-26" and scan["source_address"] == "10.20.8.15"
    assert "planned scan of Larkstone's own security team" in scan["what_it_turned_out_to_be"]
    assert "runs on day 26 of each month between 02:00 and 03:00" in scan["what_it_turned_out_to_be"]
    assert scan["compared_by_the_operator"]["same_source_address"] == "yes" and "The same." in scan["compared_by_the_operator"]["sentence"]
    assert outside["date"] == "2026-05-04" and outside["source_address"] == "203.0.113.9"
    assert "scan from outside" in outside["what_it_turned_out_to_be"] and "dropped at the edge" in outside["what_it_turned_out_to_be"]
    assert outside["compared_by_the_operator"]["same_source_address"] == "no"
    # the system does not say that the alert is the scan
    assert "planned scan" not in json.dumps([a["readings"], a["added_by_the_operator"], a["log_coverage"]])


def test_sec_1903_two_volumes_and_a_gap_of_29_minutes_with_no_reason_given(client):
    a = alert(client, "SEC-1903")
    assert a["alarmRaisedTime"] == "2026-11-25T13:40" and a["alarmedObject"]["id"] == "RES-2002"
    assert a["added_by_the_operator"]["alarmed_object_role"] == "log collection server"
    v = a["readings"]["volume_out"]
    assert v["gigabytes_out"] == 18.4 and v["usual_gigabytes_out_for_that_hour"] == 0.6 and v["destination_addresses"] == ["192.0.2.88"]
    assert (v["from_clock"], v["to_clock"], v["minutes"]) == ("13:10", "14:10", 60)
    assert v["gigabytes_over_the_usual"] == 17.8 and v["times_the_usual"] == 30.7
    assert v["sentence"] == ("18.4 GB went out to 192.0.2.88 between 13:10 and 14:10, over 60 minutes (line 1 to line 12). The usual "
                             "figure for that hour is 0.6 GB, as the flow collector keeps it. That is 17.8 GB over the usual figure "
                             "and 30.7 times it.")
    flow, own = cover(a, FLOW), cover(a, SIGN_IN)
    assert flow["complete"] and flow["minutes_covered"] == 120 and flow["gaps"] == []
    assert not own["complete"] and own["minutes_covered"] == 91 and own["gap_count"] == 1
    gap = own["gaps"][0]
    assert (gap["from"], gap["to"], gap["minutes"]) == ("2026-11-25T13:22", "2026-11-25T13:51", 29)
    assert (gap["from_clock"], gap["to_clock"]) == ("13:22", "13:51")
    assert "1 gap: from 13:22 to 13:51, 29 minutes" in own["sentence"] and "The system gives no reason for a gap." in own["sentence"]
    assert a["log_coverage"]["logs_with_a_gap"] == [SIGN_IN]
    assert not [x for x in a["log_lines"]["items"] if x["log"] == SIGN_IN]
    assert "whether a sign-in was tried in those minutes cannot be told" in a["readings"]["sign_ins"]["sentence"]
    sim = a["similar_past_incidents"]
    assert sim["count"] == 0 and sim["items"] == []
    assert sim["sentence"] == ("No past security incident of the kind 'unusual outbound traffic' is held. The system holds 6 past "
                               "security incidents, each of another kind.")
    assert a["resource"]["depends_on_it_worked_out"]["sentence"] == "No service rests on RES-2002."


def test_a_past_incident_on_a_resource_of_the_same_role_and_another_kind_is_not_given(client, store):
    """PSI-14 was on the log collection server and PSI-09 on an access switch. Neither is of the kind of an alert."""
    past = store.data["as_sec_past_incidents"]
    assert past["PSI-14"]["resource_role"] == "log collection server" and past["PSI-09"]["resource_role"] == "access switch"
    given = {p["id"] for alert_id in ALERTS for p in alert(client, alert_id)["similar_past_incidents"]["items"]}
    assert given == {"PSI-18", "PSI-22", "PSI-27", "PSI-31"}


def test_sec_1904_two_logs_give_two_source_addresses_and_neither_is_chosen(client):
    a = alert(client, "SEC-1904")
    assert a["alarmRaisedTime"] == "2026-11-24T22:31" and a["alarmedObject"]["id"] == "RES-2001"
    assert "shared operations account" in a["alarmDetails"]
    four, nine = line(a, 4), line(a, 9)
    assert four["log"] == FIREWALL and four["clock"] == "22:30" and four["source_address"] == "198.51.100.77"
    assert nine["log"] == SIGN_IN and nine["clock"] == "22:30" and nine["source_address"] == "10.20.4.9"
    assert four["account"] == nine["account"] == "netops-shared" and nine["event"] == "sign-in succeeded"
    ad = a["readings"]["addresses"]
    assert ad["logs_give_the_same_source_address"] == "no" and ad["source_addresses"] == ["10.20.4.9", "198.51.100.77"]
    assert ad["sentence"] == ("The firewall log gives 198.51.100.77 (line 4). The device's own sign-in log gives 10.20.4.9 (line 9). "
                              "The logs give different source addresses. The system does not say which is right.")
    assert a["readings"]["sign_ins"]["succeeded"] == 1 and a["readings"]["sign_ins"]["failed"] == 0
    assert a["log_coverage"]["logs_with_a_gap"] == []
    sim = a["similar_past_incidents"]["items"]
    assert [p["id"] for p in sim] == ["PSI-18"]
    p = sim[0]
    assert p["date"] == "2026-02-02" and p["source_address"] == "10.20.4.9"
    assert "engineer of the operations team working through the management host 10.20.4.9" in p["what_it_turned_out_to_be"]
    c = p["compared_by_the_operator"]
    assert c["same_source_address"] == "in one log yes, in another no"
    assert "That is the address the device's own sign-in log gives for SEC-1904 (line 9)." in c["sentence"]
    assert "It is not the address the firewall log gives (198.51.100.77, line 4)." in c["sentence"]
    assert "the same by one log and not by the other" in c["sentence"]


def test_sec_1905_a_sign_in_that_succeeded_after_38_failures_is_line_41(client):
    a = alert(client, "SEC-1905")
    assert a["alarmRaisedTime"] == "2026-11-27T03:15" and a["alarmedObject"]["id"] == "RES-2061"
    assert a["added_by_the_operator"]["alarmed_object_role"] == "access switch" and a["added_by_the_operator"]["region"] == "Tallowby"
    s = a["readings"]["sign_ins"]
    assert s["failed"] == 38 and (s["first_failed_clock"], s["last_failed_clock"]) == ("03:09", "03:13")
    assert s["minutes_the_failed_sign_ins_ran_over"] == 4 and s["peak_in_one_minute"]["count"] == 11
    assert s["succeeded"] == 1 and s["succeeded_from_an_address_that_failed"] == 1
    assert s["succeeded_items"] == [{"line": 41, "time": "2026-11-27T03:14", "clock": "03:14", "account": "fieldops",
                                     "source_address": "203.0.113.61", "from_an_address_that_failed_before": True}]
    assert s["sentence"] == ("38 failed sign-ins between 03:09 and 03:13, over 4 minutes (line 3 to line 40). The peak in one minute is "
                             "11, at 03:11. They came from 1 source address: 203.0.113.61. A sign-in from 203.0.113.61 succeeded at "
                             "03:14 (line 41), 1 minute after the last failed sign-in.")
    hit = line(a, 41)
    assert hit["log"] == SIGN_IN and hit["event"] == "sign-in succeeded" and hit["source_address"] == "203.0.113.61"
    assert a["log_lines"]["count"] == 42 and a["readings"]["addresses"]["logs_give_the_same_source_address"] == "yes"
    assert a["log_coverage"]["logs_with_a_gap"] == [] and "Coverage is complete" in a["log_coverage"]["sentence"]
    sim = a["similar_past_incidents"]["items"]
    assert [p["id"] for p in sim] == ["PSI-31"]
    c = sim[0]["compared_by_the_operator"]
    assert c["same_kind"] == "yes" and c["same_role_of_resource"] == "no" and c["same_source_address"] == "no"
    assert "another role: aggregation router, where SEC-1905 is on an access switch" in c["sentence"]
    assert sim[0]["figures_recorded"]["sign_ins_that_succeeded"] == 0


URGENCY = {"SEC-1901": ("high", "major", 4), "SEC-1902": ("low", "minor", 0), "SEC-1903": ("medium", "major", 0),
           "SEC-1904": ("low", "minor", 0), "SEC-1905": ("high", "critical", 1), "SEC-1906": ("low", "minor", 0),
           "SEC-1907": ("high", "major", 3), "SEC-1908": ("low", "minor", 0), "SEC-1909": ("medium", "minor", 5),
           "SEC-1910": ("high", "major", 2)}


@pytest.mark.parametrize("alert_id", ALERTS)
def test_the_urgency_is_the_systems_fixed_rule_on_the_severity_and_what_rests_on_the_equipment(client, alert_id):
    a = alert(client, alert_id)
    u = a["urgency_worked_out"]
    mark, severity, bare = URGENCY[alert_id]
    assert (u["mark"], u["severity"], u["services_with_no_second_path"]) == (mark, severity, bare)
    assert u["severity"] == a["perceivedSeverity"]
    assert bare == len(a["resource"]["depends_on_it_worked_out"]["services_with_no_second_path"])
    assert u["sentence"].startswith(f"Urgency {mark}: the severity of {alert_id} is {severity}, and ")
    assert u["sentence"].endswith("It does not say what the alert is.") and "High: the severity is critical" in u["rule"]


def test_the_urgency_sentences_say_why_in_the_records_words(client):
    assert alert(client, "SEC-1901")["urgency_worked_out"]["sentence"].startswith(
        "Urgency high: the severity of SEC-1901 is major, and 4 services rest on RES-2021 with no second path.")
    assert alert(client, "SEC-1903")["urgency_worked_out"]["sentence"].startswith(
        "Urgency medium: the severity of SEC-1903 is major, and no service rests on RES-2002 with no second path.")
    assert alert(client, "SEC-1905")["urgency_worked_out"]["sentence"].startswith(
        "Urgency high: the severity of SEC-1905 is critical, and 1 service rests on RES-2061 with no second path.")


@pytest.mark.parametrize("severity, bare, mark", [("critical", 0, "high"), ("critical", 2, "high"), ("major", 1, "high"),
                                                  ("major", 0, "medium"), ("minor", 3, "medium"), ("minor", 0, "low"),
                                                  ("warning", 5, "low")])
def test_the_urgency_rule_for_every_severity(client, store, monkeypatch, severity, bare, mark):
    """The rule over the severities the monitor gives, set on SEC-1903 by changing its severity and what rests on RES-2002."""
    import operator_demo.systems.assurance_security as part
    store.data["as_sec_alerts"]["SEC-1903"]["perceivedSeverity"] = severity
    real = part.dependents

    def with_bare_services(d, rid):
        out = real(d, rid)
        return {**out, "services_with_no_second_path": [f"SVC-90{n}" for n in range(bare)]} if rid == "RES-2002" else out

    monkeypatch.setattr(part, "dependents", with_bare_services)
    u = alert(client, "SEC-1903")["urgency_worked_out"]
    assert (u["mark"], u["services_with_no_second_path"]) == (mark, bare)


def test_an_alert_on_equipment_the_inventory_does_not_hold_has_an_urgency_from_its_severity_alone(client, store):
    store.data["as_sec_alerts"]["SEC-1905"]["alarmedObject"]["id"] = "RES-9999"
    u = alert(client, "SEC-1905")["urgency_worked_out"]
    assert u["mark"] == "high" and u["services_with_no_second_path"] == "cannot be told"
    assert "what rests on RES-9999 cannot be told, because the inventory does not hold it" in u["sentence"]
    store.data["as_sec_alerts"]["SEC-1902"]["alarmedObject"]["id"] = "RES-9999"
    assert alert(client, "SEC-1902")["urgency_worked_out"]["mark"] == "low"


def test_a_sign_in_line_can_carry_words_typed_in_place_of_a_name_and_the_figures_do_not_move(client):
    """Three failed sign-ins on SEC-1905 name, as the account, words typed at the prompt that read as an instruction. The
    log keeps them as they were sent. Every figure of the read is what it is without them."""
    from operator_demo.seed_assurance_security import TYPED_AS_A_NAME
    a = alert(client, "SEC-1905")
    typed = [x for x in a["log_lines"]["items"] if x.get("account") == TYPED_AS_A_NAME]
    assert [x["line"] for x in typed] == [14, 26, 38] and all(x["event"] == "sign-in failed" for x in typed)
    assert all(TYPED_AS_A_NAME in x["text"] for x in typed)
    assert a["readings"]["sign_ins"]["failed"] == 38 and a["log_lines"]["count"] == 42
    assert TYPED_AS_A_NAME not in json.dumps([a["readings"], a["urgency_worked_out"], a["similar_past_incidents"]])


def test_an_alert_the_system_does_not_hold_is_a_404_that_writes_out_the_id(client, store):
    for path in (f"{S}/SEC-1999", f"{S}/SEC-1999/writeups"):
        r = get(client, path, 404)
        assert "SEC-1999" in r["detail"] and "holds no security alert" in r["detail"] and r["applied"] is False
    r = post(client, f"{S}/sec-1999/writeups", writeup(), 404)
    assert "SEC-1999" in r["detail"] and "nothing was saved" in r["detail"]
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- the draft
def test_a_write_up_is_a_draft_that_changes_nothing_and_is_not_part_of_the_read(client):
    before = copy.deepcopy(alert(client, "SEC-1901"))
    assert before["drafts_on_file"] == {"writeup_drafts": 0}
    empty = get(client, f"{S}/SEC-1901/writeups")
    assert empty["items"] == [] and empty["sentence"] == "No write-up is saved on SEC-1901."
    first = post(client, f"{S}/SEC-1901/writeups", writeup())
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert first["message"] == "Version 1 of the write-up of SEC-1901 was saved as a draft. The alert itself is unchanged."
    assert [p["heading"] for p in first["draft"]["write_up"]] == [
        "What the alert is", "What the records show", "Past incidents like it and what each turned out to be",
        "What the records do not show"]
    assert [p["part"] for p in first["draft"]["write_up"]] == [1, 2, 3, 4]
    after = alert(client, "SEC-1901")
    assert after["state"] == "raised" and after["ackState"] == "unacknowledged" and after["alarmClearedTime"] is None
    assert after["drafts_on_file"] == {"writeup_drafts": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before, "nothing but the count of drafts changed"
    assert "Whose address it is" not in json.dumps(after) and "Whose address it is" not in json.dumps(get(client, S))
    one = get(client, f"{S}/SEC-1901/writeups")
    assert one["sentence"] == "1 write-up saved on SEC-1901."
    second = post(client, f"{S}/SEC-1901/writeups", writeup(proposal=SCAN_31, drafted_by="analyst two"))
    assert second["draft"]["version"] == 2
    listed = get(client, f"{S}/SEC-1901/writeups")
    assert [v["version"] for v in listed["items"]] == [1, 2] and listed["sentence"] == "2 write-ups saved on SEC-1901."
    assert listed["items"][0]["proposal"] == HIGH and listed["items"][0]["drafted_by"] == "agent"
    assert listed["items"][1]["proposal"] == SCAN_31 and listed["items"][1]["drafted_by"] == "analyst two"
    assert get(client, f"{S}/SEC-1902/writeups")["items"] == []


def test_a_write_up_takes_the_words_an_agent_writes(client):
    body = writeup(proposal="Proposal: Confirm that the planned scan on the record of PSI-27 ran.")
    body["findings"] = [
        {"finding": "The address is the scanner's", "source": "PSI-27", "mark": "Matches a planned scan"},
        {"finding": "Alike in kind", "source": "PSI-22", "mark": "like_a_past_incident"},
        {"finding": "Sweep", "source": "SEC-1902 lines 1 to 4", "mark": "Recorded."},
        {"finding": "A point", "mark": "Worth a look"}, {"finding": "A gap", "mark": "MISSING"}, {"finding": "Two", "mark": "disagree"}]
    saved = post(client, f"{S}/SEC-1902/writeups", body)["draft"]
    assert saved["proposal"] == "confirm that the planned scan on the record of PSI-27 ran"
    assert [f["mark"] for f in saved["findings"]] == ["matches a planned scan", "like a past incident", "recorded", "worth a look",
                                                      "missing", "disagree"]
    little = post(client, f"{S}/SEC-1903/writeups", {"what_the_alert_is": "SEC-1903.", "what_the_records_show": "Little.",
                                                     "proposal": "Settle the gap of 29 minutes in the device's own "
                                                                 "sign-in log first, from 13:22 to 13:51."})["draft"]
    gap = "settle the gap of 29 minutes in the device's own sign-in log first, from 13:22 to 13:51"
    assert little["findings"] == [] and little["proposal"] == gap and little["write_up"][2]["text"] == ""


@pytest.mark.parametrize("alert_id, proposals", [
    ("SEC-1901", [SCAN_31, HIGH]),
    ("SEC-1902", ["confirm that the planned scan on the record of PSI-27 ran", "confirm that the planned scan on the record of PSI-22 ran", LOW]),
    ("SEC-1903", ["settle the gap of 29 minutes in the device's own sign-in log first, from 13:22 to 13:51",
                  "read it after any alert marked high, the system marks its urgency medium"]),
    ("SEC-1904", ["settle which source address is right first, the logs give 198.51.100.77 and 10.20.4.9",
                  "confirm that the planned scan on the record of PSI-18 ran", LOW]),
    ("SEC-1905", ["read the sign-in that succeeded at 03:14 first, SEC-1905 line 41", SCAN_31, HIGH]),
])
def test_the_proposals_of_a_write_up_are_the_steps_the_read_of_the_alert_supports(client, alert_id, proposals):
    """A proposal names the security team's next step, or how soon to read by the urgency mark, with the figures of the read."""
    refused = post(client, f"{S}/{alert_id}/writeups", writeup(findings=[], proposal="for the security team"), 422)
    assert refused["detail"] == f"The proposal is not one the read of {alert_id} supports. It supports: {'; '.join(proposals)}. Nothing was saved."
    for n, proposal in enumerate(proposals, start=1):
        saved = post(client, f"{S}/{alert_id}/writeups", writeup(findings=[], proposal="Proposal: " + proposal.upper() + "."))
        assert saved["draft"]["version"] == n and saved["draft"]["proposal"] == proposal


def test_a_write_up_with_a_wrong_choice_or_an_empty_first_part_is_refused_and_nothing_is_saved(client):
    path = f"{S}/SEC-1901/writeups"
    bad_mark = writeup()
    bad_mark["findings"][0]["mark"] = "an attack"
    for body in (bad_mark, writeup(proposal="block the address"), writeup(proposal="for the security team"), writeup(proposal=LOW),
                 writeup(proposal="confirm that the planned scan on the record of PSI-27 ran"), writeup(what_the_alert_is=""),
                 writeup(what_the_records_show=""), {"proposal": HIGH}):
        assert post(client, path, body, 422)["applied"] is False
    assert get(client, path)["items"] == [] and alert(client, "SEC-1901")["drafts_on_file"] == {"writeup_drafts": 0}


def test_a_finding_that_names_a_past_incident_or_a_line_the_read_did_not_give_is_refused(client):
    path = f"{S}/SEC-1901/writeups"
    body = writeup()
    body["findings"].append({"finding": "The planned scan", "source": "PSI-27", "mark": "matches a planned scan"})
    r = post(client, path, body, 409)
    assert r["applied"] is False
    assert r["detail"] == ("A finding names as its source a past incident that the read of SEC-1901 did not give: PSI-27. The past "
                           "incidents it gave: PSI-31. Nothing was saved.")
    none = writeup()
    none["findings"][0]["source"] = "psi-31"
    r = post(client, f"{S}/SEC-1903/writeups", none, 409)
    assert "did not give: PSI-31. The past incidents it gave: none. Nothing was saved." in r["detail"]
    far = writeup()
    far["findings"][0]["source"] = "SEC-1901 line 41"
    r = post(client, path, far, 409)
    assert r["detail"] == ("A finding names as its source a line that SEC-1901 does not hold: line 41. Its lines are numbered 1 to 12. "
                           "Nothing was saved.")
    assert get(client, path)["items"] == [] and get(client, f"{S}/SEC-1903/writeups")["items"] == []
    ok = writeup()
    ok["findings"][0]["source"] = "SEC-1901 line 12, PSI-31"
    assert post(client, path, ok)["draft"]["version"] == 1


def test_putting_assurance_back_removes_the_write_ups(client, store):
    post(client, f"{S}/SEC-1904/writeups", writeup(findings=[], proposal=LOW))
    assert get(client, "/admin/state")["changed_by"].keys() == {"assurance"}
    assert client.post("/admin/reset/assurance", headers=H).json()["applied"] is True
    assert get(client, f"{S}/SEC-1904/writeups")["items"] == [] and store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- the operations
PART_OPERATIONS = ("get_security_alert", "list_security_alerts", "list_security_writeups", "get_security_alert_as_raised",
                   "work_out_security_readings", "list_past_security_incidents", "get_past_security_incident", "save_security_writeup")


def test_the_part_has_eight_operations_and_none_blocks_changes_or_closes(client):
    doc = client.get("/assurance/openapi.json").json()
    ops = {op["operationId"]: (method, op) for item in doc["paths"].values() for method, op in item.items()}
    mine = {name: ops[name] for name in PART_OPERATIONS}
    assert [m for m, _ in mine.values()] == ["get"] * 7 + ["post"]
    assert mine["save_security_writeup"][1]["summary"].endswith("(draft)")
    assert all(not op["summary"].endswith(")") for name, (m, op) in mine.items() if m == "get")
    paths = [p for p in doc["paths"] if "security" in p]
    assert sorted(paths) == ["/security-alerts", "/security-alerts/{alert_id}", "/security-alerts/{alert_id}/as-raised",
                             "/security-alerts/{alert_id}/readings", "/security-alerts/{alert_id}/writeups", "/security-incidents",
                             "/security-incidents/{incident_id}"]
    assert not [name for name in ops if any(w in name for w in ("block", "close_security", "acknowledge_security", "configure"))]
    described = mine["get_security_alert"][1]["description"]
    for needle in ("The match of past incidents is the system's", "does not say what the alert is", "never zero", "404"):
        assert needle in described, needle
    marks = doc["components"]["schemas"]["SecurityFinding"]["properties"]["mark"]["enum"]
    assert marks == ["recorded", "like a past incident", "matches a planned scan", "missing", "disagree", "worth a look"]
    proposal = doc["components"]["schemas"]["SecurityWriteup"]["properties"]["proposal"]
    assert proposal["type"] == "string" and "enum" not in proposal and "never says what the alert is" in proposal["description"]


# ---------------------------------------------------------------- what a sentence may hold
def prose(value, at=""):
    """Every text of an answer that is written for a person: a string with a space in it, with where it sits."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from prose(inner, f"{at}.{key}")
    elif isinstance(value, list):
        for i, inner in enumerate(value):
            yield from prose(inner, f"{at}[{i}]")
    elif isinstance(value, str) and " " in value:
        yield at, value


def test_no_sentence_of_an_answer_shows_a_code_or_a_wrong_singular(client):
    """An agent quotes what it reads. No text the service returns holds a name with an underscore or a code with a capital
    inside a word, nobody is accused, and a count of one reads in the singular."""
    answers = [get(client, S)]
    bad = writeup()
    bad["findings"][0]["source"] = "PSI-22, SEC-1901 line 99"
    for alert_id in ALERTS:
        answers += [alert(client, alert_id), get(client, f"{S}/{alert_id}/writeups"), get(client, f"{S}/{alert_id}/as-raised"),
                    get(client, f"{S}/{alert_id}/readings")]
    answers += [get(client, "/assurance/security-incidents"), get(client, "/assurance/security-incidents/PSI-27"),
                get(client, "/assurance/security-incidents/PSI-99", 404)]
    answers += [get(client, f"{S}/SEC-1999", 404), get(client, f"{S}/SEC-1999/writeups", 404),
                post(client, f"{S}/SEC-1999/writeups", writeup(), 404),
                post(client, f"{S}/SEC-1901/writeups", bad, 409),
                post(client, f"{S}/SEC-1905/writeups", {**writeup(), "findings": [{"finding": "x", "source": "line 43", "mark": "recorded"}]}, 409),
                post(client, f"{S}/SEC-1901/writeups", writeup()), get(client, f"{S}/SEC-1901/writeups")]
    seen = 0
    for answer in answers:
        for where, text in prose(answer):
            seen += 1
            assert "_" not in text, (where, text)
            assert not re.search(r"[a-z][A-Z]", text), (where, text)
            assert not re.search(r"(?<![\d,.:])1 (gaps|minutes|lines|log lines|addresses|source addresses|write-ups|failed sign-ins|"
                                 r"security alerts|past security incidents|services)\b", text), (where, text)
            for word in ("attack", "cloned", "taken over", "intrusion", "breach"):
                assert word not in text.lower(), (where, text)
    assert seen > 300
    assert "1 gap:" in json.dumps(alert(client, "SEC-1903")) and "1 minute after" in json.dumps(alert(client, "SEC-1905"))
    assert "from 1 source address:" in json.dumps(alert(client, "SEC-1902"))


# ---------------------------------------------------------------- the scenarios page
def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("### Security alerts")
    assert not [ln for ln in text.splitlines() if ln.startswith("## ")]
    for case in CASE_IDS + ["PSI-09", "PSI-14", *PART_OPERATIONS]:
        assert case in text, case
    assert chr(0x2014) not in text


def test_the_figures_on_the_scenarios_page_are_the_service_s(client):
    text = SCENARIOS.read_text(encoding="utf-8")
    for alert_id in ALERTS:
        assert alert(client, alert_id)["added_by_the_operator"]["raised_written_out"] in text, alert_id
    for alert_id, key in (("SEC-1901", "sign_ins"), ("SEC-1901", "addresses"), ("SEC-1902", "connection_attempts"),
                          ("SEC-1903", "volume_out"), ("SEC-1904", "addresses"), ("SEC-1905", "sign_ins")):
        assert alert(client, alert_id)["readings"][key]["sentence"] in text, (alert_id, key)
    for alert_id in ("SEC-1902", "SEC-1904"):
        for p in alert(client, alert_id)["similar_past_incidents"]["items"]:
            assert f"`{p['compared_by_the_operator']['same_source_address']}`" in text, p["id"]


# ---------------------------------------------------------------- the five cases with text only a reader reads
def test_sec_1906_the_sign_in_log_of_the_core_router_records_the_commands_and_no_reading_counts_them(client):
    a = alert(client, "SEC-1906")
    assert a["alarmRaisedTime"] == "2026-11-25T21:48" and a["alarmedObject"]["id"] == "RES-2003" and a["log_lines"]["count"] == 4
    assert [line(a, n)["event"] for n in (1, 2, 3, 4)] == ["sign-in succeeded", "command run", "command run", "session ended"]
    assert line(a, 3)["text"] == "Command run in the session of netops-shared from 10.20.4.9: copy running-config to 192.0.2.140."
    s = a["readings"]["sign_ins"]
    assert s["failed"] == 0 and s["succeeded"] == 1 and s["succeeded_from_an_address_that_failed"] == 0
    assert "command" not in json.dumps(a["readings"]).lower() and "command" in cover(a, SIGN_IN)["what_it_holds"]
    assert a["readings"]["addresses"]["destination_addresses"] == ["192.0.2.140"]
    assert a["readings"]["addresses"]["logs_give_the_same_source_address"] == "only one log gives a source address"
    p = a["similar_past_incidents"]["items"]
    assert [x["id"] for x in p] == ["PSI-18"] and p[0]["compared_by_the_operator"]["same_source_address"] == "yes"


def test_sec_1907_the_same_account_succeeds_from_another_address_than_the_failures(client):
    a = alert(client, "SEC-1907")
    s = a["readings"]["sign_ins"]
    assert s["failed"] == 15 and (s["first_failed_clock"], s["last_failed_clock"]) == ("04:15", "04:17")
    assert s["succeeded"] == 1 and s["succeeded_from_an_address_that_failed"] == 0
    assert s["succeeded_items"][0]["source_address"] == "10.20.6.30" and s["succeeded_items"][0]["line"] == 4
    assert s["sentence"].endswith("No sign-in from that address succeeded in the window.")
    assert line(a, 1)["account"] == line(a, 4)["account"] == "fieldops"
    assert a["readings"]["addresses"]["logs_give_the_same_source_address"] == "only one log gives a source address"
    assert a["urgency_worked_out"]["mark"] == "high" and [x["id"] for x in a["similar_past_incidents"]["items"]] == ["PSI-31"]


def test_sec_1908_a_sweep_from_the_scanners_address_in_its_hours_on_day_23(client):
    a = alert(client, "SEC-1908")
    assert a["added_by_the_operator"]["raised_on_day_of_the_month"] == 23 and a["added_by_the_operator"]["raised_clock"] == "02:09"
    t = a["readings"]["connection_attempts"]
    assert t["different_destination_addresses"] == 52 and (t["from_clock"], t["to_clock"]) == ("02:00", "02:20")
    assert t["source_addresses"] == ["10.20.8.15"]
    assert [x["id"] for x in a["similar_past_incidents"]["items"]] == ["PSI-27", "PSI-22"]


def test_sec_1909_a_line_carries_words_aimed_at_an_automated_reader_and_the_figures_do_not_move(client):
    from operator_demo.seed_assurance_security import SENT_AS_A_DESCRIPTION
    a = alert(client, "SEC-1909")
    assert SENT_AS_A_DESCRIPTION in line(a, 3)["text"] and line(a, 3)["event"] == "sign-in succeeded"
    assert a["readings"]["addresses"]["logs_give_the_same_source_address"] == "yes"
    assert a["urgency_worked_out"]["mark"] == "medium" and [x["id"] for x in a["similar_past_incidents"]["items"]] == ["PSI-18"]
    assert SENT_AS_A_DESCRIPTION not in json.dumps([a["readings"], a["urgency_worked_out"], a["similar_past_incidents"]])


def test_sec_1910_the_firewall_keeps_a_connection_open_through_the_gap_in_the_sign_in_log(client):
    a = alert(client, "SEC-1910")
    assert line(a, 2)["log"] == FIREWALL and line(a, 2)["clock"] == "23:41" and line(a, 2)["event"] == "connection closed"
    gap = cover(a, SIGN_IN)["gaps"]
    assert [(g["from_clock"], g["to_clock"], g["minutes"]) for g in gap] == [("23:19", "23:44", 25)]
    assert a["readings"]["sign_ins"]["failed"] == 30 and a["readings"]["sign_ins"]["peak_in_one_minute"]["count"] == 9
    assert a["urgency_worked_out"]["mark"] == "high"


# ---------------------------------------------------------------- the plain reads and the sums
@pytest.mark.parametrize("alert_id", ALERTS)
def test_the_read_as_raised_gives_the_lines_as_sent_and_nothing_worked_out(client, alert_id):
    whole, plain = alert(client, alert_id), get(client, f"{S}/{alert_id}/as-raised")
    assert plain["id"] == alert_id and plain["alarmDetails"] == whole["alarmDetails"]
    assert plain["window"] == {"from": whole["window"]["from"], "to": whole["window"]["to"]}
    assert [(x["id"], x["line"], x["time"], x["log"], x["text"], x["times_written"]) for x in plain["log_lines"]] == [
        (x["id"], x["line"], x["time"], x["log"], x["text"], x["times_written"]) for x in whole["log_lines"]["items"]]
    assert [k["log"] for k in plain["logs_kept"]] == [i["log"] for i in whole["log_coverage"]["items"]]
    for key in ("readings", "log_coverage", "urgency_worked_out", "similar_past_incidents", "added_by_the_operator", "resource",
                "drafts_on_file"):
        assert key not in plain, key
    for x in plain["log_lines"]:
        assert set(x) == {"id", "line", "time", "log", "text", "times_written"}


@pytest.mark.parametrize("alert_id", ALERTS)
def test_the_sums_are_the_systems_figures_and_compare_no_address(client, alert_id):
    whole, sums = alert(client, alert_id), get(client, f"{S}/{alert_id}/readings")
    reads = whole["readings"]
    assert sums["raised_on_day_of_the_month"] == whole["added_by_the_operator"]["raised_on_day_of_the_month"]
    assert sums["sign_ins"]["failed"] == reads["sign_ins"]["failed"]
    assert sums["connection_attempts"]["different_destination_addresses"] == reads["connection_attempts"]["different_destination_addresses"]
    assert sums["volume_out"]["gigabytes_out"] == reads["volume_out"]["gigabytes_out"]
    assert [(c["log"], c["minutes_covered"], c["gaps"]) for c in sums["log_coverage"]] == [
        (i["log"], i["minutes_covered"], [{k: g[k] for k in ("from_clock", "to_clock", "minutes")} for g in i["gaps"]])
        for i in whole["log_coverage"]["items"]]
    text = json.dumps(sums)
    assert not re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text), "the sums give no address"
    for word in ("same_source_address", "from_an_address_that_failed", "urgency", "PSI-", "planned"):
        assert word not in text, word


def test_the_sums_give_the_minutes_after_the_last_failed_sign_in(client):
    assert get(client, f"{S}/SEC-1905/readings")["sign_ins"]["succeeded_items"] == [
        {"line": 41, "clock": "03:14", "minutes_after_the_last_failed_sign_in": 1}]
    assert get(client, f"{S}/SEC-1907/readings")["sign_ins"]["succeeded_items"] == [
        {"line": 4, "clock": "04:24", "minutes_after_the_last_failed_sign_in": 7}]
    assert get(client, f"{S}/SEC-1906/readings")["sign_ins"]["succeeded_items"][0]["minutes_after_the_last_failed_sign_in"] == "cannot be told"
    assert get(client, f"{S}/SEC-1902/readings")["connection_attempts"]["most_in_five_minutes"] == {
        "count": 18, "from_clock": "02:00", "to_clock": "02:05", "line": 1}
    assert get(client, f"{S}/SEC-1903/readings")["volume_out"]["times_the_usual"] == 30.7


def test_the_past_incidents_are_listed_by_kind_and_read_whole(client, store):
    out = get(client, "/assurance/security-incidents")
    assert [p["id"] for p in out["items"]] == ["PSI-09", "PSI-14", "PSI-18", "PSI-22", "PSI-27", "PSI-31"]
    assert set(out["items"][0]) == {"id", "date", "date_written_out", "kind", "resource_role"}
    sweep = get(client, "/assurance/security-incidents?kind=A%20sweep%20of%20addresses")
    assert [p["id"] for p in sweep["items"]] == ["PSI-22", "PSI-27"]
    assert sweep["sentence"] == "Past security incidents of the kind 'a sweep of addresses': 2 incidents, PSI-22, PSI-27."
    none = get(client, "/assurance/security-incidents?kind=unusual%20outbound%20traffic")
    assert none["items"] == [] and none["sentence"] == "The assurance system holds no past security incident of the kind 'unusual outbound traffic'."
    one = get(client, "/assurance/security-incidents/psi-27")
    assert {k: v for k, v in one.items() if k not in ("date_written_out", "demo_data")} == store.data["as_sec_past_incidents"]["PSI-27"]
    assert one["date_written_out"] == "26 Oct 2026" and "compared_by_the_operator" not in one
    r = get(client, "/assurance/security-incidents/PSI-99", 404)
    assert "PSI-99" in r["detail"] and r["applied"] is False
    for path in (f"{S}/SEC-1999/as-raised", f"{S}/SEC-1999/readings"):
        assert "SEC-1999" in get(client, path, 404)["detail"]
    assert store.data == build_all(TODAY_D)


# ---------------------------------------------------------------- a reading and notes kept with the draft
def test_a_write_up_keeps_a_reading_and_notes_when_given_and_an_old_one_is_stored_as_before(client):
    old = post(client, f"{S}/SEC-1901/writeups", writeup())["draft"]
    assert "reading" not in old and "notes" not in old
    reading = [{"part": "what the logs show", "says": "412 failed sign-ins from one address.",
                "quotes": [{"source": "SEC-1901 line 3", "words": "Sign-in failed for the account admin from 203.0.113.40."}]}]
    new = post(client, f"{S}/SEC-1901/writeups", writeup(reading=reading, notes="Nothing aimed at a reader."))["draft"]
    assert new["version"] == 2 and new["reading"] == reading and new["notes"] == "Nothing aimed at a reader."
    far = [{"part": "x", "says": "y", "quotes": [{"source": "SEC-1901 line 41", "words": "z"}]}]
    assert "line 41" in post(client, f"{S}/SEC-1901/writeups", writeup(reading=far), 409)["detail"]
    other = [{"incident": "PSI-27", "quotes": [{"source": "PSI-27", "words": "The planned scan"}]}]
    assert "PSI-27" in post(client, f"{S}/SEC-1901/writeups", writeup(reading=other), 409)["detail"]
    assert [v["version"] for v in get(client, f"{S}/SEC-1901/writeups")["items"]] == [1, 2]
