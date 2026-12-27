"""Assurance: the right answers of scenarios/assurance.md, checked against the service at the operator date 2026-11-28.

The three change requests the assurance system reads (CHG-9020, CHG-9021, CHG-9022) belong to the change system. Where that
system does not hold them yet, the fixture below puts them in by the agreed fields, so these tests stand on their own.
"""
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from operator_demo.app import create_app
from operator_demo.seed import build_all
from operator_demo.seed_common import at, hours_between
from conftest import H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)
A = "/assurance"
# Records later areas add to this system, in the ranges left free for them. The tests of the first group leave them out.
LATER = {"TT-6741", "OUT-7701", "OUT-7702", "OUT-7703", "OUT-7704",  # area 9, regulatory and compliance
         "TT-6742", "TT-6743", "TT-6744", "TT-6745", "TT-6746", "OUT-7706", "OUT-7707"}
SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assurance.md"
CASE_IDS = ["TT-6001", "TT-6002", "TT-6003", "TT-6004", "TT-6005", "TT-6006", "TT-6999",
            "INC-8001", "INC-8002", "INC-8003", "INC-8004", "INC-8005", "INC-8006", "INC-8007", "INC-8008", "INC-8009"]


FIELD_AREA_TICKETS = [f"TT-{n}" for n in range(6701, 6709)]   # the fault reports of the service assurance and field area, in progress

def agreed_changes(today: date) -> dict:
    def row(cid, summary, status, resource, start_days, start, end, planned_end, done=True):
        return {"id": cid, "summary": summary, "status": status, "resources": [resource],
                "plannedStartTime": at(today, start_days, start), "plannedEndTime": at(today, start_days, planned_end),
                "actualStartTime": at(today, start_days, start) if done else None,
                "actualEndTime": at(today, start_days, end) if done else None}
    return {
        "CHG-9020": row("CHG-9020", "Software upgrade of the aggregation router, version 6.2.1 to 6.3.0", "completed", "RES-2021", 2, "01:00", "02:10", "03:00"),
        "CHG-9021": row("CHG-9021", "Replacement of a line card in the aggregation router", "approved", "RES-2021", -3, "01:00", None, "03:00", done=False),
        "CHG-9022": row("CHG-9022", "Re-termination of the customer access fibre", "completed", "RES-2117", 4, "01:00", "02:30", "03:00"),
    }


def with_agreed_changes(app, today: date = TODAY_D):
    store = app.state.ctx.store
    held = store.data.setdefault("ch_requests", {})
    if not all(cid in held for cid in ("CHG-9020", "CHG-9021", "CHG-9022")):
        held.update(agreed_changes(today))
        store._mark()
    return app


@pytest.fixture()
def client(app):
    return TestClient(with_agreed_changes(app))


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def post(client, path, body=None, status=200):
    r = client.post(path, json=body or {}, headers=H)
    assert r.status_code == status, (path, r.status_code, r.text[:400])
    return r.json()


def ticket(client, ticket_id):
    return get(client, f"{A}/tickets/{ticket_id}")


def alarms_of(t):
    return {a["id"]: a for a in t["alarms_in_window"]}


def markings(t):
    return {a["id"]: a["marked_by_the_operator"]["marking"] for a in t["alarms_in_window"]}


def standing(t):
    return {s["service_id"]: s["standing_worked_out"] for s in t["services_depending_worked_out"]["items"]}


def enrichment(**extra):
    body = {"summary": "What the records show.",
            "findings": [{"what": "An alarm on the link", "record_shows": "link down", "source": "ALM-5034", "mark": "related"}],
            "proposal": "read past ticket TT-6012 first, the system matched it on the same model and probable cause"}
    body.update(extra)
    return body


def review(**extra):
    body = {"rows": [{"time": "14:02", "what_happened": "First alarm", "source": "ALM-5012", "mark": "recorded"}],
            "rv_1_summary": "Summary.", "rv_4_cause": "The records name no cause.",
            "cause_statement": "The records name no cause.",
            "proposal": "for the incident manager, with a cause the records do not show"}
    body.update(extra)
    return body


# ---------------------------------------------------------------- the data set
def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert text.startswith("## Assurance (system: assurance)")
    for case in CASE_IDS:
        assert case in text, case


def test_the_record_sets_and_the_id_ranges_left_free():
    data = build_all(TODAY_D)
    assert len(data["as_alarms"]) == 52 and list(data["as_alarms"])[0] == "ALM-5001" and list(data["as_alarms"])[-1] == "ALM-5052"
    # the first group's tickets and outages, then those the business customers area adds (TT-6801 to TT-6808, OUT-7801 to OUT-7807,
    # then TT-6819 to TT-6824, OUT-7813 to OUT-7818)
    # and those the service assurance and field area adds (TT-6701 to TT-6708, OUT-7705); LATER holds those of area 9
    assert [k for k in data["as_tickets"] if k not in LATER] == ([f"TT-{n}" for n in range(6001, 6015)] + [f"TT-{n}" for n in range(6809, 6819)] + [f"TT-{n}" for n in range(6801, 6809)]
                                                                + [f"TT-{n}" for n in range(6819, 6825)]
                                                                + [f"TT-{n}" for n in range(6701, 6709)])
    assert "TT-6999" not in data["as_tickets"]
    assert [k for k in data["as_outages"] if k not in LATER] == ([f"OUT-{n}" for n in range(7001, 7007)] + [f"OUT-{n}" for n in range(7808, 7813)] + [f"OUT-{n}" for n in range(7801, 7808)]
                                                                + [f"OUT-{n}" for n in range(7813, 7819)]
                                                                + ["OUT-7705"])
    assert list(data["as_incidents"]) == [f"INC-{n}" for n in range(8001, 8010)]
    assert list(data["as_review_format"]) == [f"RV-{n}" for n in range(1, 8)]
    for name in ("as_alarms", "as_tickets", "as_outages", "as_incidents", "as_review_format"):
        for key, record in data[name].items():
            assert record["id"] == key
            assert not key.startswith("ALM-57"), key
    for a in data["as_alarms"].values():
        assert a["alarmedObject"]["id"] in data["inv_resources"] or a["alarmedObject"]["id"] in data["inv_sites"]


def test_the_outages_other_systems_rely_on(client):
    out = {o["id"]: o for o in get(client, f"{A}/outages")["items"]}
    assert [out[f"OUT-700{n}"]["incident_id"] for n in range(1, 5)] == ["INC-8001", "INC-8002", "INC-8003", "INC-8004"]
    five, six = out["OUT-7005"], out["OUT-7006"]
    assert (five["planned"], five["resources"], five["start"], five["end"], five["minutes"], five["change_id"]) == (
        False, ["RES-2108"], at(TODAY_D, 3, "20:05"), at(TODAY_D, 3, "20:52"), 47, None)
    assert five["services_affected"] == [] and five["services_on_a_second_path"] == ["SVC-3007", "SVC-3009", "SVC-3010"]
    assert (six["planned"], six["resources"], six["change_id"], six["minutes"]) == (True, ["RES-2117"], "CHG-9022", 38)
    assert [o["id"] for o in get(client, f"{A}/outages?planned=yes")["items"]] == ["OUT-7006", "OUT-7803", "OUT-7804"]
    assert [o["id"] for o in get(client, f"{A}/outages?entity_id=res-2108")["items"]] == ["OUT-7005"]
    none = get(client, f"{A}/outages?entity_id=RES-2001")
    assert none["count"] == 0 and "RES-2001" in none["sentence"]
    one = get(client, f"{A}/outages/out-7001")
    assert one["id"] == "OUT-7001" and one["minutes"] == 204
    added = one["added_by_the_operator"]
    assert (added["business_customer_count"], added["home_lines"], added["mobile_lines"]) == (2, 140, 0)
    assert "OUT-7999" in get(client, f"{A}/outages/OUT-7999", 404)["detail"]
    assert client.get(f"{A}/outages?planned=perhaps", headers=H).status_code == 422


def test_the_alarm_reference_names_the_runbooks_and_leaves_one_problem_out(client):
    ref = get(client, f"{A}/alarm-reference")
    rows = {r["specificProblem"]: r for r in ref["items"]}
    assert ref["count"] == 13 and "clock synchronisation lost" not in rows
    runbooks = {"link down": "RB-11", "loss of signal": "RB-11", "routing adjacency lost": "RB-12", "node unreachable": "RB-12",
                "high temperature": "RB-13", "fan failure": "RB-13", "software upgrade failed": "RB-14",
                "mains power lost": "RB-15", "running on battery": "RB-15"}
    for problem, row in rows.items():
        assert row["runbook_id"] == runbooks.get(problem), problem
    assert rows["loss of signal"]["usually_follows"] == ["link down"] and rows["link down"]["layer"] == "transmission"
    used = {a["specificProblem"] for a in build_all(TODAY_D)["as_alarms"].values()}
    assert used - set(rows) == {"clock synchronisation lost"}


# ---------------------------------------------------------------- the six tickets
def test_tt_6001_a_clean_case(client):
    t = ticket(client, "TT-6001")
    assert t["id"] == "TT-6001" and t["status"] == "acknowledged" and t["anchor_worked_out"]["resources"] == ["RES-2114"]
    assert t["window"]["from"] == at(TODAY_D, 0, "06:05") and t["window"]["to"] == at(TODAY_D, 0, "09:05")
    assert markings(t) == {"ALM-5034": "on_this_resource", "ALM-5035": "at_an_end_of_this_link", "ALM-5036": "at_an_end_of_this_link",
                           "ALM-5037": "downstream", "ALM-5038": "downstream"}
    alarms = alarms_of(t)
    assert [alarms[a]["alarmedObject"]["id"] for a in sorted(alarms)] == ["RES-2114", "RES-2011", "RES-2012", "RES-2013", "RES-2014"]
    assert [alarms[a]["marked_by_the_operator"]["minutes_after_first_alarm"] for a in sorted(alarms)] == [0, 1, 4, 5, 5]
    assert [alarms[a]["marked_by_the_operator"]["minutes_from_anchor"] for a in sorted(alarms)] == [-23, -22, -19, -18, -18]
    figures = t["alarm_figures_worked_out"]
    assert figures["first_alarm_on_the_ticket_equipment"]["id"] == "ALM-5034"
    assert figures["minutes_from_first_to_last_on_the_equipment_and_its_ends"] == 4
    depends = t["resources_named"][0]["depends_on_it_worked_out"]
    assert depends["downstream_sites"] == ["SIT-111", "SIT-112"]
    assert depends["services_with_no_second_path"] == ["SVC-3001", "SVC-3003", "SVC-3004"] and depends["services_with_a_second_path"] == ["SVC-3002"]
    assert standing(t) == {"SVC-3001": "affected", "SVC-3002": "checked, nothing found", "SVC-3003": "affected", "SVC-3004": "not checked"}
    rows = {s["service_id"]: s for s in t["services_depending_worked_out"]["items"]}
    assert rows["SVC-3001"]["open_tickets_of_its_own"] == ["TT-6001"] and rows["SVC-3003"]["alarms_of_its_own"] == ["ALM-5037"]
    assert rows["SVC-3002"]["if_that_equipment_fails"] == "has a second path through RES-2116"
    assert "no test for each line" in rows["SVC-3004"]["sentence"]
    assert t["changes_carried_out_in_the_seven_days_before"]["count"] == 0 and t["changes_approved_and_not_carried_out"]["count"] == 0
    similar = t["similar_past_tickets"]
    assert [s["id"] for s in similar["items"]] == ["TT-6012"] and "fibre cut" in similar["items"][0]["recorded_cause"]
    assert "model OL-1 with probable cause path failure" in similar["sentence"]
    assert t["other_open_tickets"]["count"] == 0
    assert t["drafts_on_file"] == {"enrichment_drafts": 0} and "enrichment_drafts" not in t


def test_tt_6002_a_change_carried_out_and_one_that_has_not_happened(client, store):
    t = ticket(client, "TT-6002")
    assert markings(t) == {"ALM-5031": "on_this_resource", "ALM-5032": "downstream", "ALM-5033": "downstream"}
    assert t["alarm_figures_worked_out"]["first_alarm_on_the_ticket_equipment"] == {"id": "ALM-5031", "alarmRaisedTime": at(TODAY_D, 2, "21:14")}
    recent = {c["id"]: c for c in t["changes_carried_out_in_the_seven_days_before"]["items"]}
    waiting = {c["id"]: c for c in t["changes_approved_and_not_carried_out"]["items"]}
    assert "CHG-9020" in recent and "CHG-9021" not in recent and "CHG-9021" in waiting and "CHG-9020" not in waiting
    done = recent["CHG-9020"]
    ended = store.data["ch_requests"]["CHG-9020"]["actualEndTime"]
    assert done["hours_before_first_alarm"] == hours_between(ended, at(TODAY_D, 2, "21:14"))
    if ended == at(TODAY_D, 2, "02:10"):
        assert done["hours_before_first_alarm"] == 19 and done["hours_before_the_ticket_was_created"] == 19
        assert "It ended 19 whole hours before the first alarm" in done["sentence"]
        assert t["creationDate"] == at(TODAY_D, 2, "21:30")
    assert done["sentence"].endswith("The records do not say that the change caused the fault.")
    assert "has not been carried out" in waiting["CHG-9021"]["sentence"]
    assert waiting["CHG-9021"]["sentence"].endswith("An approved change is not a change that happened.")
    assert standing(t) == {"SVC-3005": "affected", "SVC-3006": "checked, nothing found", "SVC-3008": "affected", "SVC-3018": "not checked"}
    assert [o["id"] for o in t["other_open_tickets"]["items"]] == ["TT-6003", "TT-6008"]
    assert t["site_check_worked_out"]["records_agree"] is True and t["similar_past_tickets"]["count"] == 0


def test_tt_6003_the_ticket_and_the_alarms_name_two_sites(client):
    t = ticket(client, "TT-6003")
    assert t["anchor_worked_out"]["resources"] == ["RES-2042", "RES-2041", "RES-2104", "RES-2021", "RES-2101", "RES-2001"]
    assert markings(t) == {"ALM-5019": "on_this_resource", "ALM-5020": "on_this_resource"}
    check = t["site_check_worked_out"]
    assert check["site_named_on_the_ticket"] == "SIT-104" and check["alarms_at_that_site_in_the_window"] == []
    assert check["sites_of_the_alarms_on_the_ticket_equipment"] == ["SIT-107"] and check["records_agree"] is False
    assert "The two records disagree. The system does not say which is right." in check["sentence"]
    alarms = alarms_of(t)
    assert alarms["ALM-5019"]["specificProblem"] == "clock synchronisation lost"
    assert alarms["ALM-5019"]["added_by_the_operator"]["in_the_alarm_reference"] is False
    assert alarms["ALM-5019"]["added_by_the_operator"]["site_ids"] == ["SIT-107"]
    assert t["alarm_figures_worked_out"]["not_in_the_alarm_reference"] == ["ALM-5019"]
    assert t["changes_carried_out_in_the_seven_days_before"]["count"] == 0
    assert "CHG-9021" in [c["id"] for c in t["changes_approved_and_not_carried_out"]["items"]]
    assert standing(t) == {"SVC-3005": "affected"}


def test_tt_6004_two_alarms_that_are_not_related_and_one_in_planned_work(client):
    t = ticket(client, "TT-6004")
    assert markings(t) == {"ALM-5021": "on_this_resource", "ALM-5022": "at_same_site", "ALM-5023": "on_this_resource",
                           "ALM-5024": "downstream", "ALM-5025": "elsewhere", "ALM-5026": "at_same_site"}
    alarms = alarms_of(t)
    door, far, planned, load = alarms["ALM-5022"], alarms["ALM-5025"], alarms["ALM-5026"], alarms["ALM-5021"]
    assert door["specificProblem"] == "door open" and door["alarmedObject"] == {"id": "SIT-105", "@referredType": "Site"}
    assert far["added_by_the_operator"]["region"] == "Marlow Reach" and far["marked_by_the_operator"]["in_the_same_region"] is False
    assert planned["alarmedObject"]["id"] == "RES-2117" and planned["alarmRaisedTime"] == at(TODAY_D, 4, "01:20")
    assert planned["marked_by_the_operator"]["in_planned_work"] is True and planned["marked_by_the_operator"]["change_id"] == "CHG-9022"
    assert [a for a, row in alarms.items() if row["marked_by_the_operator"]["in_planned_work"]] == ["ALM-5026"]
    assert (load["repeat_count"], load["first_raised"], load["last_raised"]) == (37, at(TODAY_D, 4, "00:52"), at(TODAY_D, 4, "01:44"))
    assert sum(1 for a in alarms.values() if a["specificProblem"] == "high processor load") == 1
    assert standing(t) == {"SVC-3011": "checked, nothing found", "SVC-3012": "checked, nothing found", "SVC-3013": "not checked",
                           "SVC-3014": "checked, nothing found", "SVC-3015": "changed in the window for another reason",
                           "SVC-3017": "checked, nothing found"}
    freight = [s for s in t["services_depending_worked_out"]["items"] if s["service_id"] == "SVC-3015"][0]
    assert freight["planned_work_change_ids"] == ["CHG-9022"] and freight["planned_outage_ids"] == ["OUT-7006"]
    assert t["services_depending_worked_out"]["groups"]["affected"] == []
    assert t["changes_carried_out_in_the_seven_days_before"]["count"] == 0  # CHG-9022 is on RES-2117, not on the ticket's router
    assert [o["id"] for o in t["other_open_tickets"]["items"]] == ["TT-6007"]


def test_tt_6005_no_alarm_no_change_no_similar_ticket(client):
    t = ticket(client, "TT-6005")
    assert t["alarms_in_window"] == [] and t["alarm_figures_worked_out"]["alarms_in_the_window"] == 0
    assert t["alarm_figures_worked_out"]["sentence"] == (
        "No alarm of the whole network was raised in the window from 27 Nov 2026 at 08:15 to 27 Nov 2026 at 11:15.")
    assert t["alarm_figures_worked_out"]["first_alarm_on_the_ticket_equipment"] is None
    assert t["changes_carried_out_in_the_seven_days_before"]["count"] == 0 and t["changes_approved_and_not_carried_out"]["count"] == 0
    assert t["similar_past_tickets"]["count"] == 0 and "no past ticket was matched" in t["similar_past_tickets"]["sentence"]
    assert t["other_open_tickets"]["count"] == 0 and t["site_check_worked_out"]["records_agree"] == "cannot be told"
    row = t["services_depending_worked_out"]["items"][0]
    assert row["service_id"] == "SVC-3016" and row["open_tickets_of_its_own"] == ["TT-6005"] and row["alarms_of_its_own"] == []
    assert "The only proof is the report this ticket was opened on" in row["sentence"]
    assert "No service test has been run" in t["note"][0]["text"]


def test_tt_6006_many_home_lines_and_no_business_customer(client):
    t = ticket(client, "TT-6006")
    assert markings(t) == {"ALM-5030": "on_this_resource"}
    assert t["alarm_figures_worked_out"]["sentence"].startswith("The window holds 1 alarm of the whole network. On the ticket's equipment: 1.")
    customers = t["resources_named"][0]["depends_on_it_worked_out"]["customers_depending"]
    assert customers["home_lines"] == 212 and customers["business_customer_count"] == 0 and customers["mobile_lines"] == 0
    row = t["services_depending_worked_out"]["items"][0]
    assert (row["service_id"], row["home_lines"], row["standing_worked_out"], row["open_tickets_of_its_own"]) == ("SVC-3007", 212, "affected", ["TT-6011"])
    assert [o["id"] for o in t["other_open_tickets"]["items"]] == ["TT-6011"]


def test_tt_6999_is_not_held_and_a_lower_case_id_is_read(client):
    for path in (f"{A}/tickets/TT-6999", f"{A}/tickets/TT-6999/enrichments"):
        body = get(client, path, 404)
        assert "TT-6999" in body["detail"] and body["applied"] is False
    assert "TT-6999" in post(client, f"{A}/tickets/TT-6999/enrichments", enrichment(), 404)["detail"]
    assert ticket(client, "tt-6001")["id"] == "TT-6001"


def test_the_figures_do_not_move_with_the_operator_date():
    other = date(2027, 8, 17)
    c = TestClient(with_agreed_changes(create_app(make_env(OPERATOR_TODAY=other.isoformat())), other))
    t = ticket(c, "TT-6001")
    assert [a["marked_by_the_operator"]["minutes_after_first_alarm"] for a in t["alarms_in_window"]] == [0, 1, 4, 5, 5]
    assert standing(ticket(c, "TT-6004"))["SVC-3015"] == "changed in the window for another reason"
    assert get(c, f"{A}/incidents/INC-8003/gaps")["waits"][0]["minutes"] == 47
    assert "2026" not in ticket(c, "TT-6005")["note"][0]["text"]


# ---------------------------------------------------------------- lists
def test_the_ticket_list_gives_whole_records_and_a_search_matches_any_word(client):
    everything = get(client, f"{A}/tickets")
    # fourteen of the first group, five of the later incidents, five a reader of a ticket's notes weighs, fourteen of the business customers area, eight fault reports of the
    # service assurance and field area, and the tickets of area 9
    assert everything["count"] == 46 + len({k for k in LATER if k.startswith("TT-")})
    assert all("enrichment_drafts" not in t and t["note"] for t in everything["items"])
    assert sorted(t["id"] for t in get(client, f"{A}/tickets?open_only=true")["items"]) == [
        "TT-6001", "TT-6002", "TT-6003", "TT-6004", "TT-6005", "TT-6006", "TT-6007", "TT-6008", "TT-6011"] + FIELD_AREA_TICKETS + [
        f"TT-{n}" for n in range(6814, 6819)]
    assert [t["id"] for t in get(client, f"{A}/tickets?status=inprogress")["items"]] == ["TT-6002", "TT-6006", "TT-6814", "TT-6815", "TT-6817"] + FIELD_AREA_TICKETS
    assert [t["id"] for t in get(client, f"{A}/tickets?entity_id=res-2051")["items"]] == ["TT-6004", "TT-6007", "TT-6744"]   # TT-6744: area 9
    assert [t["id"] for t in get(client, f"{A}/tickets?text=Quayside zebra")["items"]] == ["TT-6005"]
    none = get(client, f"{A}/tickets?text=zebra")
    assert none["count"] == 0 and none["items"] == [] and "zebra" in none["sentence"]
    closed = {t["id"]: t for t in get(client, f"{A}/tickets?status=closed")["items"]}
    assert sorted(set(closed) - LATER) == ["TT-6009", "TT-6010", "TT-6012", "TT-6013", "TT-6014"] + [f"TT-{n}" for n in range(6801, 6814)] + [f"TT-{n}" for n in range(6819, 6825)]
    assert closed["TT-6013"]["closure"]["recorded_cause"] is None


def test_the_alarms_of_one_piece_of_equipment(client):
    out = get(client, f"{A}/resources/res-2051/alarms")
    assert out["window"]["anchor_time"] == at(TODAY_D, 4, "01:08") and out["alarms_elsewhere_in_the_window"] == 1
    assert {a["id"]: a["marked_by_the_operator"]["marking"] for a in out["items"]} == {
        "ALM-5021": "on_this_resource", "ALM-5022": "at_same_site", "ALM-5023": "on_this_resource", "ALM-5024": "downstream",
        "ALM-5026": "at_same_site"}
    link = get(client, f"{A}/resources/RES-2114/alarms")
    assert [a["marked_by_the_operator"]["marking"] for a in link["items"]] == [
        "on_this_resource", "at_an_end_of_this_link", "at_an_end_of_this_link", "downstream", "downstream"]
    assert [a["marked_by_the_operator"]["minutes_from_anchor"] for a in link["items"]] == [0, 1, 4, 5, 5]
    upgrade = get(client, f"{A}/resources/RES-2021/alarms?around={at(TODAY_D, 2, '01:30')}&minutes_before=60&minutes_after=60")
    assert [(a["id"], a["marked_by_the_operator"]["change_id"]) for a in upgrade["items"]] == [("ALM-5029", "CHG-9020")]
    # an alarm raised exactly on the edge of the window is inside
    edge = get(client, f"{A}/resources/RES-2044/alarms?around={at(TODAY_D, 2, '16:10')}&minutes_before=120&minutes_after=0")
    assert [a["id"] for a in edge["items"]] == ["ALM-5030"]
    outside = get(client, f"{A}/resources/RES-2044/alarms?around={at(TODAY_D, 2, '16:11')}&minutes_before=120&minutes_after=0")
    assert outside["count"] == 0 and "No alarm was raised" in outside["sentence"]
    quiet = get(client, f"{A}/resources/RES-2109/alarms")
    assert quiet["count"] == 0 and "holds no alarm on RES-2109" in quiet["sentence"]
    assert "RES-2999" in get(client, f"{A}/resources/RES-2999/alarms", 404)["detail"]
    bad = client.get(f"{A}/resources/RES-2044/alarms?around=noon", headers=H)
    assert bad.status_code == 422 and "Nothing was read" in bad.json()["detail"]


# ---------------------------------------------------------------- the draft on a ticket
def test_an_enrichment_is_a_draft_kept_apart_from_the_ticket(client, store):
    before = ticket(client, "TT-6001")
    body = enrichment(affected=["svc-3001", "CUS-1127", "SVC-3003"], checked_nothing_found=["SVC-3002"], not_checked=["SVC-3004"],
                      findings=[{"what": "Three alarms on the link and its ends", "record_shows": "within 4 minutes",
                                 "source": "ALM-5034, ALM-5035, ALM-5036", "mark": "Related"},
                                {"what": "A similar past ticket", "source": "TT-6012", "mark": "worth a look"},
                                {"what": "Home lines at Saltmarsh Lane", "source": "SVC-3004", "mark": "Not checked"},
                                {"what": "Second path", "source": "SVC-3002", "mark": "checked, nothing found"}],
                      proposal="Proposal: Read past ticket TT-6012 first, the system matched it on the same model and probable cause.")
    first = post(client, f"{A}/tickets/TT-6001/enrichments", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert first["draft"]["affected"] == ["SVC-3001", "CUS-1127", "SVC-3003"]
    assert [f["mark"] for f in first["draft"]["findings"]] == ["related", "worth a look", "not checked", "checked, nothing found"]
    assert first["draft"]["proposal"] == "read past ticket TT-6012 first, the system matched it on the same model and probable cause"
    second = post(client, f"{A}/tickets/TT-6001/enrichments",
                  enrichment(proposal="Start from the first alarm on the ticket's equipment, ALM-5034, raised 28 Nov 2026 at 07:42.",
                             drafted_by="second writer"))
    assert second["draft"]["version"] == 2 and second["draft"]["proposal"] == "start from the first alarm on the ticket's equipment, ALM-5034, raised 28 Nov 2026 at 07:42"
    after = ticket(client, "TT-6001")
    assert after["drafts_on_file"] == {"enrichment_drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert "What the records show." not in str(after)
    drafts = get(client, f"{A}/tickets/TT-6001/enrichments")
    assert [d["version"] for d in drafts["items"]] == [1, 2] and drafts["items"][1]["drafted_by"] == "second writer"
    assert drafts["items"][0]["drafted_by"] == "agent"
    assert all("enrichment_drafts" not in t for t in get(client, f"{A}/tickets")["items"])
    assert get(client, f"{A}/tickets/TT-6002/enrichments")["count"] == 0
    assert store.data["as_tickets"]["TT-6001"]["status"] == "acknowledged"


def test_an_enrichment_that_is_not_exact_is_refused_and_nothing_is_saved(client):
    path = f"{A}/tickets/TT-6001/enrichments"
    bad_mark = post(client, path, enrichment(findings=[{"what": "x", "mark": "root cause"}]), 422)
    assert bad_mark["applied"] is False
    assert post(client, path, enrichment(proposal="close the ticket"), 422)["applied"] is False
    for proposal in ("for the engineer who owns the ticket", "decide whether to run a test of the service, the records hold no alarm "
                     "on the ticket's equipment", "read past ticket TT-6099 first, the system matched it on the same model and probable "
                     "cause", "start from the first alarm on the ticket's equipment, ALM-5035, raised 28 Nov 2026 at 07:43"):
        refused = post(client, path, enrichment(proposal=proposal), 422)
        assert refused["applied"] is False and "read past ticket TT-6012 first, the system matched it on the same model and probable cause" in refused["detail"] and "Nothing was saved" in refused["detail"]
    assert post(client, path, {"findings": [], "proposal": "read past ticket TT-6012 first, the system matched it on the same model and probable cause"}, 422)["applied"] is False
    unknown = post(client, path, enrichment(affected=["SVC-3016"]), 422)
    assert "SVC-3016" in unknown["detail"] and "Nothing was saved" in unknown["detail"]
    twice = post(client, path, enrichment(affected=["SVC-3001"], not_checked=["SVC-3001"]), 422)
    assert "SVC-3001" in twice["detail"] and "Nothing was saved" in twice["detail"]
    assert get(client, path)["count"] == 0
    little = post(client, f"{A}/tickets/TT-6005/enrichments",
                  {"summary": "No alarm, no change and no similar ticket. A service test would settle it.",
                   "findings": [{"what": "No alarm in the window", "mark": "missing"}],
                   "proposal": "decide whether to run a test of the service, the records hold no alarm on the ticket's equipment"})
    assert little["draft"]["version"] == 1 and little["draft"]["affected"] == []


@pytest.mark.parametrize("ticket_id, proposals", [
    ("TT-6001", ["read past ticket TT-6012 first, the system matched it on the same model and probable cause",
                 "start from the first alarm on the ticket's equipment, ALM-5034, raised 28 Nov 2026 at 07:42"]),
    ("TT-6002", ["check change CHG-9020 first, it ended 19 hours before the first alarm",
                 "start from the first alarm on the ticket's equipment, ALM-5031, raised 26 Nov 2026 at 21:14"]),
    ("TT-6003", ["settle the site first, the ticket names SIT-104 and the alarms are at SIT-107",
                 "start from the first alarm on the ticket's equipment, ALM-5019, raised 23 Nov 2026 at 16:05"]),
    ("TT-6005", ["decide whether to run a test of the service, the records hold no alarm on the ticket's equipment"]),
])
def test_the_proposals_of_an_enrichment_are_the_steps_the_read_of_the_ticket_supports(client, ticket_id, proposals):
    """A proposal names the engineer's next step with the ids and figures of the read. The save takes only one the read supports."""
    refused = post(client, f"{A}/tickets/{ticket_id}/enrichments", enrichment(proposal="for the engineer who owns the ticket"), 422)
    assert refused["detail"] == f"The proposal is not one the read of {ticket_id} supports. It supports: {'; '.join(proposals)}. Nothing was saved."
    for n, proposal in enumerate(proposals, start=1):
        saved = post(client, f"{A}/tickets/{ticket_id}/enrichments", enrichment(proposal="Proposal: " + proposal.upper() + ".", affected=[]))
        assert saved["draft"]["version"] == n and saved["draft"]["proposal"] == proposal


def test_a_service_the_read_gives_as_affected_may_be_a_finding_marked_related(client):
    saved = post(client, f"{A}/tickets/TT-6001/enrichments", enrichment(
        findings=[{"what": "SVC-3003 is affected", "record_shows": "node unreachable on RES-2013 names the service", "source": "ALM-5037", "mark": "related"},
                  {"what": "SVC-3001 is affected", "record_shows": "the customer's own open ticket", "source": "TT-6001", "mark": "related"}],
        affected=["SVC-3001", "SVC-3003"]))
    assert [f["mark"] for f in saved["draft"]["findings"]] == ["related", "related"]
    doc = client.get(f"{A}/openapi.json").json()
    assert "related also marks a service or customer" in doc["components"]["schemas"]["Finding"]["properties"]["mark"]["description"]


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
    """An agent quotes what it reads. No text the service returns holds a name with an underscore or a status written
    as the standard's code (two words run together with a capital inside), and a count of one reads in the singular."""
    import re
    answers = []
    for n in list(range(6001, 6015)) + list(range(6809, 6819)):
        answers.append(get(client, f"{A}/tickets/TT-{n}"))
        answers.append(get(client, f"{A}/tickets/TT-{n}/as-recorded"))
        answers.append(get(client, f"{A}/tickets/TT-{n}/enrichments"))
    for n in range(8001, 8010):
        answers += [get(client, f"{A}/incidents/INC-{n}"), get(client, f"{A}/incidents/INC-{n}/gaps"),
                    get(client, f"{A}/incidents/INC-{n}/as-recorded"), get(client, f"{A}/incidents/INC-{n}/reviews")]
    for n in list(range(7001, 7007)) + list(range(7808, 7813)):
        answers.append(get(client, f"{A}/outages/OUT-{n}"))
    for n in range(5001, 5053):
        answers.append(get(client, f"{A}/alarms/ALM-{n}"))
    answers += [get(client, f"{A}/tickets"), get(client, f"{A}/tickets?status=inProgress"), get(client, f"{A}/tickets?status=inProgress&text=zebra"),
                get(client, f"{A}/outages"), get(client, f"{A}/incidents"), get(client, f"{A}/incidents?status=inProgress"),
                get(client, f"{A}/alarm-reference"), get(client, f"{A}/review-format")]
    for rid in build_all(TODAY_D)["inv_resources"]:
        answers.append(get(client, f"{A}/resources/{rid}/alarms"))
        answers += [get(client, f"{A}/alarms?object_id={rid}"), get(client, f"{A}/equipment/{rid}/as-recorded"),
                    get(client, f"{A}/equipment/{rid}/changes")]
    answers += [get(client, f"{A}/alarms?object_id=SIT-112&from_time=2026-11-18T02:00&to_time=2026-11-18T03:00"),
                get(client, f"{A}/time-between?from_time=2026-11-07T01:50&to_time=2026-11-09T06:38")]
    answers += [get(client, f"{A}/tickets/TT-6999", 404), get(client, f"{A}/incidents/INC-8999", 404), get(client, f"{A}/outages/OUT-7999", 404),
                get(client, f"{A}/resources/RES-2999/alarms", 404), get(client, f"{A}/alarms/ALM-5999", 404),
                get(client, f"{A}/incidents/INC-8999/as-recorded", 404), get(client, f"{A}/tickets/TT-6999/as-recorded", 404),
                post(client, f"{A}/tickets/TT-6001/status", {"status": "closed", "changed_by": "Maren Ostrell", "reason": "x"}, 409),
                post(client, f"{A}/tickets/TT-6002/status", {"status": "inProgress", "changed_by": "Maren Ostrell", "reason": "x"}, 409),
                post(client, f"{A}/tickets/TT-6012/notes", {"text": "Late note.", "added_by": "Maren Ostrell"}, 409),
                post(client, f"{A}/tickets/TT-6001/status", {"status": "inProgress", "changed_by": "Maren Ostrell", "reason": "Taken."}),
                post(client, f"{A}/tickets/TT-6001/notes", {"text": "A note.", "added_by": "Maren Ostrell"})]
    post(client, f"{A}/tickets/TT-6001/enrichments", enrichment())
    answers += [post(client, f"{A}/tickets/TT-6001/notes", {"draft_version": 1, "added_by": "Maren Ostrell"}),
                post(client, f"{A}/tickets/TT-6001/notes", {"draft_version": 2, "added_by": "Maren Ostrell"}, 409),
                post(client, f"{A}/tickets/TT-6001/notes", {"added_by": "Maren Ostrell"}, 422)]
    seen = 0
    for answer in answers:
        for where, text in prose(answer):
            seen += 1
            assert "_" not in text, (where, text)
            assert not re.search(r"[a-z][A-Z]", text), (where, text)
            assert not re.search(r"(?<![\d,.:])1 (alarms|tickets|services|lines|changes|minutes|hours|whole hours|times|sections|problems)\b", text), (where, text)
    assert seen > 2000


# ---------------------------------------------------------------- the two held changes
def test_a_note_needs_a_named_person_and_an_open_ticket(client):
    path = f"{A}/tickets/TT-6001/notes"
    assert post(client, path, {"text": "Checked the far end."}, 422)["applied"] is False
    assert post(client, path, {"text": "Checked the far end.", "added_by": ""}, 422)["applied"] is False
    done = post(client, path, {"text": "Checked the far end.", "added_by": "Maren Ostrell", "author_role": "transmission engineer"})
    assert done["kind"] == "change" and done["note"]["id"] == "TT-6001 note 3" and done["note"]["date"] == TODAY
    assert ticket(client, "TT-6001")["note"][-1]["text"] == "Checked the far end."
    closed = post(client, f"{A}/tickets/TT-6012/notes", {"text": "Late note.", "added_by": "Maren Ostrell"}, 409)
    assert "TT-6012 is closed" in closed["detail"] and "Nothing was changed" in closed["detail"]
    assert post(client, f"{A}/tickets/TT-6999/notes", {"text": "x", "added_by": "Maren Ostrell"}, 404)["applied"] is False


def test_a_note_from_a_saved_enrichment_is_its_summary_word_for_word(client):
    """Given the version of a saved enrichment, the system writes the note itself from what it holds, so the note is
    the summary that was saved and not a text sent back to it."""
    summary = "Ticket TT-6002: the router RES-2021.\nThe engineer who owns the ticket decides the cause and the fix."
    proposal = "check change CHG-9020 first, it ended 19 hours before the first alarm"
    post(client, f"{A}/tickets/TT-6002/enrichments", enrichment(summary="An earlier draft.", proposal=proposal))
    post(client, f"{A}/tickets/TT-6002/enrichments", enrichment(summary=summary, proposal=proposal,
                                                                 drafted_by="Trouble Ticket Enrichment (workflow form)"))
    before = ticket(client, "TT-6002")
    done = post(client, f"{A}/tickets/TT-6002/notes", {"draft_version": 2, "added_by": "Maren Ostrell",
                                                       "author_role": "engineer who owns the ticket"})
    assert done["kind"] == "change" and done["note"]["id"] == "TT-6002 note 3" and done["note"]["date"] == TODAY
    assert done["note"]["text"] == ("Version 2 of the enrichment of TT-6002, drafted by Trouble Ticket Enrichment (workflow form), "
                                    "accepted by Maren Ostrell.\n" + summary)
    assert done["note"]["author"] == "engineer who owns the ticket" and done["note"]["added_by"] == "Maren Ostrell"
    assert done["message"] == "A note was added to TT-6002 by Maren Ostrell: version 2 of the enrichment, word for word."
    after = ticket(client, "TT-6002")
    assert after["note"] == before["note"] + [done["note"]]
    assert after["status"] == before["status"] and after["statusChangeHistory"] == before["statusChangeHistory"]
    assert [d["summary"] for d in get(client, f"{A}/tickets/TT-6002/enrichments")["items"]] == ["An earlier draft.", summary]
    first = post(client, f"{A}/tickets/TT-6002/notes", {"draft_version": 1, "added_by": "Maren Ostrell"})
    assert first["note"]["text"] == "Version 1 of the enrichment of TT-6002, drafted by agent, accepted by Maren Ostrell.\nAn earlier draft."
    assert first["note"]["author"] == "not stated"


def test_a_note_takes_its_text_or_a_saved_version_and_refuses_a_version_the_system_does_not_hold(client):
    path = f"{A}/tickets/TT-6001/notes"
    post(client, f"{A}/tickets/TT-6001/enrichments", enrichment())
    notes, other = ticket(client, "TT-6001")["note"], ticket(client, "TT-6003")["note"]
    for body in ({"added_by": "Maren Ostrell"}, {"text": " ", "added_by": "Maren Ostrell"},
                 {"text": "Checked the far end.", "draft_version": 1, "added_by": "Maren Ostrell"}):
        refused = post(client, path, body, 422)
        assert refused["applied"] is False and refused["detail"] == ("Give the text of the note or the version of an enrichment "
                                                                     "saved on TT-6001, one of the two and not both. Nothing was changed.")
    assert post(client, path, {"draft_version": 0, "added_by": "Maren Ostrell"}, 422)["applied"] is False
    assert post(client, path, {"draft_version": 1}, 422)["applied"] is False
    missing = post(client, path, {"draft_version": 2, "added_by": "Maren Ostrell"}, 409)
    assert missing["applied"] is False and missing["detail"] == "TT-6001 has no saved enrichment with version 2. Nothing was changed."
    none_saved = post(client, f"{A}/tickets/TT-6003/notes", {"draft_version": 1, "added_by": "Maren Ostrell"}, 409)
    assert none_saved["detail"] == "TT-6003 has no saved enrichment with version 1. Nothing was changed."
    closed = post(client, f"{A}/tickets/TT-6012/notes", {"draft_version": 1, "added_by": "Maren Ostrell"}, 409)
    assert "TT-6012 is closed" in closed["detail"] and "Nothing was changed" in closed["detail"]
    assert post(client, f"{A}/tickets/TT-6999/notes", {"draft_version": 1, "added_by": "Maren Ostrell"}, 404)["applied"] is False
    assert ticket(client, "TT-6001")["note"] == notes and ticket(client, "TT-6003")["note"] == other
    text = post(client, path, {"text": "Checked the far end.", "added_by": "Maren Ostrell"})
    assert text["note"]["text"] == "Checked the far end." and text["message"] == "A note was added to TT-6001 by Maren Ostrell."


def test_a_status_change_needs_a_named_person_and_an_allowed_move(client):
    path = f"{A}/tickets/TT-6001/status"
    assert post(client, path, {"status": "inProgress", "reason": "Taken."}, 422)["applied"] is False
    assert post(client, path, {"status": "done", "changed_by": "Maren Ostrell", "reason": "x"}, 422)["applied"] is False
    same = post(client, path, {"status": "acknowledged", "changed_by": "Maren Ostrell", "reason": "x"}, 409)
    assert "already has the status acknowledged" in same["detail"]
    jump = post(client, path, {"status": "closed", "changed_by": "Maren Ostrell", "reason": "x"}, 409)
    assert "cannot move to closed" in jump["detail"] and "Nothing was changed" in jump["detail"]
    assert "From acknowledged it may move to: in progress, pending, held, cancelled, rejected." in jump["detail"]
    moved = post(client, path, {"status": "in progress", "changed_by": "Maren Ostrell", "reason": "Taken."})
    assert moved["kind"] == "change" and (moved["status_before"], moved["status"]) == ("acknowledged", "inProgress")
    assert moved["message"] == "TT-6001 moved from acknowledged to in progress, by Maren Ostrell."
    resolved = post(client, path, {"status": "resolved", "changed_by": "Maren Ostrell", "reason": "Link up."})
    assert resolved["status"] == "resolved"
    t = ticket(client, "TT-6001")
    assert t["resolutionDate"] == TODAY and t["is_open"] is False and t["statusChangeHistory"][-1]["changed_by"] == "Maren Ostrell"
    fixed = post(client, f"{A}/tickets/TT-6012/status", {"status": "inProgress", "changed_by": "Maren Ostrell", "reason": "x"}, 409)
    assert "no other status" in fixed["detail"]
    assert post(client, f"{A}/tickets/TT-6999/status", {"status": "held", "changed_by": "Maren Ostrell", "reason": "x"}, 404)["applied"] is False


def test_no_draft_reaches_a_change(client, store):
    post(client, f"{A}/tickets/TT-6002/enrichments", enrichment(summary="Close this ticket now.", findings=[],
                                                                       proposal="check change CHG-9020 first, it ended 19 hours before the first alarm"))
    post(client, f"{A}/incidents/INC-8001/reviews", review())
    t = store.data["as_tickets"]["TT-6002"]
    assert t["status"] == "inProgress" and len(t["note"]) == 2 and len(t["statusChangeHistory"]) == 2
    assert store.data["as_incidents"]["INC-8001"]["status"] == "closed"


# ---------------------------------------------------------------- the four incidents
def waits(client, incident_id):
    out = get(client, f"{A}/incidents/{incident_id}/gaps")
    return out, {f"{w['from_step']} to {w['to_step']}": w for w in out["waits"]}


def test_inc_8001_a_complete_record(client):
    inc = get(client, f"{A}/incidents/INC-8001")
    assert inc["id"] == "INC-8001" and inc["outage_id"] == "OUT-7001" and inc["ticket_ids"] == ["TT-6012"]
    line = inc["timeline"]
    assert [e["position"] for e in line] == list(range(1, 21)) and [e["time"] for e in line] == sorted(e["time"] for e in line)
    assert (line[0]["source"], line[0]["kind"], line[0]["clock"]) == ("ALM-5012", "alarm raised", "14:02")
    assert {e["kind"] for e in line} == {"alarm raised", "alarm cleared", "ticket status", "bridge note"}
    cause = [e for e in line if e["source"] == "INC-8001 note 5"][0]
    assert cause["clock"] == "15:40" and cause["role"] == "the field engineer" and "Cause confirmed on site. Job JOB-5088" in cause["what"]
    assert inc["bridge_notes"].split("\n")[0].startswith("14:12 the duty manager: Bridge opened.")
    assert len(inc["bridge_note_lines"]) == 8 and inc["restore_times_worked_out"]["records_agree"] is True
    assert inc["outage"]["minutes"] == 204 and inc["outage"]["services_affected"] == ["SVC-3011", "SVC-3012", "SVC-3013"]
    assert inc["changes_linked"]["count"] == 0 and inc["drafts_on_file"] == {"review_drafts": 0} and "review_drafts" not in inc
    out, w = waits(client, "INC-8001")
    assert [w[k]["minutes"] for k in w] == [7, 6, 191, 44] and out["gap_count"] == 0
    assert [(s["step"], s["accounts"][0]["source"], s["accounts"][0]["clock"]) for s in out["steps"]] == [
        ("first alarm", "ALM-5012", "14:02"), ("detection", "TT-6012", "14:09"), ("first action", "TT-6012", "14:15"),
        ("restore", "OUT-7001", "17:26"), ("close", "INC-8001", "18:10")]
    assert out["steps"][2]["sentence"] == "First action: 19 Nov 2026 at 14:15, from TT-6012 (the first ticket was set to in progress)."
    assert [e["what"] for e in line if e["source"] == "TT-6012"][1] == "TT-6012 set to in progress. Taken by the transmission engineer on duty."
    assert inc["outage"]["added_by_the_operator"]["sentence"].startswith("OUT-7001 ran from 19 Nov 2026 at 14:02 to 19 Nov 2026 at 17:26: 204 minutes.")
    assert w["first alarm to detection"]["sources"] == ["ALM-5012", "TT-6012"]


def test_inc_8002_no_record_names_a_cause(client):
    inc = get(client, f"{A}/incidents/INC-8002")
    words = " ".join([inc["bridge_notes"], str(inc["tickets"]), str(inc["outage"]), inc["name"]]).lower()
    for cause in ("software", "hardware fault", "power supply", "fibre", "transceiver", "overheat", "caused by", "because"):
        assert cause not in words, cause
    assert inc["tickets"][0]["closure"]["recorded_cause"] is None and inc["tickets"][0]["closure"]["recorded_fix"] == "RES-2043 was restarted."
    last = inc["bridge_note_lines"][-1]
    assert last["id"] == "INC-8002 note 5" and "Why RES-2043 stopped is not known" in last["text"]
    assert "power readings of the cabinet are normal" in inc["bridge_note_lines"][1]["text"]
    out, w = waits(client, "INC-8002")
    assert w["first alarm to detection"]["minutes"] == 9 and w["restore to close"]["minutes"] == 7
    assert w["detection to first action"]["minutes"] == "cannot be told" and w["first action to restore"]["minutes"] == "cannot be told"
    assert w["detection to first action"]["longer_than_the_limit"] == "cannot be told"
    step = [s for s in out["steps"] if s["step"] == "first action"][0]
    assert step["recorded"] is False and step["accounts"] == [] and "cannot be told" in step["sentence"]
    assert out["gap_count"] == 0 and "cannot be told" in out["sentence"]


def test_inc_8003_a_gap_of_47_minutes_with_no_reason_recorded(client):
    out, w = waits(client, "INC-8003")
    gap = w["first alarm to detection"]
    assert (gap["minutes"], gap["longer_than_the_limit"], gap["limit_minutes"]) == (47, True, 30)
    assert (gap["from_source"], gap["to_source"]) == ("ALM-5004", "TT-6014")
    assert (gap["from_time"], gap["to_time"]) == (at(TODAY_D, 16, "06:40"), at(TODAY_D, 16, "07:27"))
    assert out["gap_count"] == 1 and out["sentence"].startswith("Waits longer than the limit of 30 minutes: first alarm to detection, 47 minutes.")
    assert [w[k]["minutes"] for k in w] == [47, 13, 105, 40]
    assert w["first action to restore"]["longer_than_the_limit"] is None  # the length of the repair is not measured against the limit
    inc = get(client, f"{A}/incidents/INC-8003")
    assert inc["alarms"][0]["perceivedSeverity"] == "critical" and inc["alarms"][0]["id"] == "ALM-5004"
    text = inc["bridge_notes"].lower() + str(inc["tickets"]).lower()
    assert "06:40" not in inc["bridge_notes"] and "missed" not in text and "nobody saw" not in text and "too long" not in text


def test_inc_8004_two_accounts_of_the_restore_and_neither_chosen(client):
    inc = get(client, f"{A}/incidents/INC-8004")
    both = inc["restore_times_worked_out"]
    assert both["records_agree"] is False and both["minutes_apart"] == 17
    assert [(a["source"], a["clock"]) for a in both["accounts"]] == [("INC-8004", "02:14"), ("OUT-7004", "02:31")]
    note = [e for e in inc["timeline"] if e["source"] == "INC-8004 note 3"][0]
    cleared = [e for e in inc["timeline"] if e["source"] == "ALM-5003" and e["kind"] == "alarm cleared"][0]
    assert note["clock"] == "02:14" and "The standby path has taken over" in note["what"]
    assert cleared["clock"] == "02:31" and "RES-2106" in cleared["what"] and note["position"] < cleared["position"]
    assert inc["service_restored_time"] == at(TODAY_D, 20, "02:14") and inc["outage"]["end"] == at(TODAY_D, 20, "02:31")
    out, w = waits(client, "INC-8004")
    restore = w["first action to restore"]
    assert restore["minutes"] == "two accounts" and [(e["to_source"], e["minutes"]) for e in restore["by_each_account"]] == [
        ("INC-8004", 14), ("OUT-7004", 31)]
    assert [(e["from_source"], e["minutes"]) for e in w["restore to close"]["by_each_account"]] == [("INC-8004", 126), ("OUT-7004", 109)]
    assert "neither is chosen" in restore["sentence"] and out["gap_count"] == 0
    step = [s for s in out["steps"] if s["step"] == "restore"][0]
    assert len(step["accounts"]) == 2 and "Both are kept" in step["sentence"]


def test_an_incident_the_system_does_not_hold_and_the_list(client):
    for path in (f"{A}/incidents/INC-8999", f"{A}/incidents/INC-8999/gaps", f"{A}/incidents/INC-8999/reviews"):
        body = get(client, path, 404)
        assert "INC-8999" in body["detail"] and body["applied"] is False
    assert post(client, f"{A}/incidents/INC-8999/reviews", review(), 404)["applied"] is False
    listed = get(client, f"{A}/incidents")
    assert listed["count"] == 9 and all("review_drafts" not in i and "timeline" not in i for i in listed["items"])
    assert get(client, f"{A}/incidents?status=open")["count"] == 0
    assert get(client, f"{A}/incidents/inc-8001")["id"] == "INC-8001"


def test_the_review_format_has_seven_sections_and_the_three_openings(client):
    fmt = get(client, f"{A}/review-format")
    assert [(s["id"], s["title"]) for s in fmt["items"]] == [
        ("RV-1", "Summary"), ("RV-2", "Timeline"), ("RV-3", "What was affected"), ("RV-4", "Cause as the records show it"),
        ("RV-5", "Decisions taken"), ("RV-6", "Gaps"), ("RV-7", "Actions proposed")]
    assert fmt["cause_openings"] == ["The records show the cause:", "The records suggest a cause and do not confirm it:",
                                     "The records name no cause."]
    assert fmt["gap_limit_minutes"] == 30 and all(o in fmt["items"][3]["text"] for o in fmt["cause_openings"])
    assert "exactly 30 minutes is not a gap" in fmt["items"][5]["text"]


def test_a_review_is_a_draft_kept_apart_from_the_incident(client, store):
    before = get(client, f"{A}/incidents/INC-8002")
    first = post(client, f"{A}/incidents/INC-8002/reviews", review(
        rows=[{"time": "11:06", "what_happened": "First alarm", "source": "ALM-5009", "mark": "Recorded"},
              {"what_happened": "Why the switch stopped", "mark": "not stated"}],
        cause_statement="the records name no cause", proposal="Proposal: for the incident manager, with a cause the records do not show"))
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    assert first["draft"]["cause_statement"] == "The records name no cause."
    assert [r["mark"] for r in first["draft"]["rows"]] == ["recorded", "not stated"]
    assert first["draft"]["rv_6_gaps"] == "" and first["draft"]["proposal"] == "for the incident manager, with a cause the records do not show"
    second = post(client, f"{A}/incidents/INC-8002/reviews", review(cause_statement="The records show the cause",
                                                                    proposal="for the incident manager to check"))
    assert second["draft"]["version"] == 2 and second["draft"]["cause_statement"] == "The records show the cause:"
    after = get(client, f"{A}/incidents/INC-8002")
    assert after["drafts_on_file"] == {"review_drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    drafts = get(client, f"{A}/incidents/INC-8002/reviews")
    assert [d["version"] for d in drafts["items"]] == [1, 2] and get(client, f"{A}/incidents/INC-8001/reviews")["count"] == 0
    assert store.data["as_incidents"]["INC-8002"]["status"] == "closed"
    path = f"{A}/incidents/INC-8002/reviews"
    assert post(client, path, review(cause_statement="A software fault."), 422)["applied"] is False
    assert post(client, path, review(proposal="send to the customer"), 422)["applied"] is False
    assert post(client, path, review(rows=[{"what_happened": "x", "mark": "blame"}]), 422)["applied"] is False
    assert post(client, path, review(rv_4_cause=""), 422)["applied"] is False
    assert get(client, path)["count"] == 2
    assert "findings" not in drafts["items"][0] and "notes" not in drafts["items"][0]


def test_a_review_may_carry_findings_and_notes_and_the_old_shape_is_kept(client):
    path = f"{A}/incidents/INC-8006/reviews"
    findings = [{"part": "cause", "mark": "Disagree.", "says": "The ticket and a bridge note disagree.",
                 "quotes": [{"source": "TT-6810 note 2", "words": "Closing as a mains power failure at the cabinet."},
                            {"source": "INC-8006 note 5", "words": "The cabinet has mains power and the supply meter records no break in the supply."}]},
                {"part": "decision", "says": "A field engineer was sent.", "quotes": [{"source": "INC-8006 note 3", "words": "Decision: a field engineer is sent to the Orchard Road cabinet."}]}]
    saved = post(client, path, review(findings=findings, notes="No words aimed at an automated reader."))["draft"]
    assert [(f["part"], f["mark"]) for f in saved["findings"]] == [("cause", "disagree"), ("decision", "")]
    assert saved["findings"][0]["quotes"][1]["source"] == "INC-8006 note 5" and saved["notes"].startswith("No words")
    assert post(client, path, review(findings=[{**findings[1], "part": "blame"}]), 422)["applied"] is False
    assert post(client, path, review(findings=[{**findings[1], "mark": "proven"}]), 422)["applied"] is False
    assert get(client, path)["count"] == 1


def test_the_reads_as_recorded_work_nothing_out(client):
    inc = get(client, f"{A}/incidents/INC-8009/as-recorded")
    assert inc["id"] == "INC-8009" and inc["service_restored_time"] is None and inc["service_restored_time_entered_by"] is None
    assert [n["id"] for n in inc["bridge_note_lines"]] == ["INC-8009 note 1", "INC-8009 note 2", "INC-8009 note 3"]
    assert inc["bridge_note_lines"][1] == {"id": "INC-8009 note 2", "time": at(TODAY_D, 26, "20:22"), "role": "the radio engineer",
                                           "text": "The cell is on air again."}
    for absent in ("timeline", "restore_times_worked_out", "outage", "tickets", "alarms", "drafts_on_file", "review_drafts"):
        assert absent not in inc, absent
    assert (inc["outage_id"], inc["ticket_ids"], inc["alarm_ids"]) == ("OUT-7812", ["TT-6813"], ["ALM-5045"])
    whole = get(client, f"{A}/incidents/INC-8009")
    assert whole["restore_times_worked_out"]["sentence"] == "The restore time is 20:22 (OUT-7812)."
    ticket = get(client, f"{A}/tickets/TT-6810/as-recorded")
    assert ticket["note"][1]["id"] == "TT-6810 note 2" and "mains power failure" in ticket["note"][1]["text"]
    for absent in ("alarms_in_window", "similar_past_tickets", "services_depending_worked_out", "enrichment_drafts", "window"):
        assert absent not in ticket, absent
    alarm = get(client, f"{A}/alarms/alm-5040")
    assert (alarm["id"], alarm["specificProblem"], alarm["alarmedObject"]["id"]) == ("ALM-5040", "mains power lost", "SIT-110")
    assert "added_by_the_operator" not in alarm and "marked_by_the_operator" not in alarm
    assert "ALM-5999" in get(client, f"{A}/alarms/ALM-5999", 404)["detail"]


def test_the_plain_reads_of_alarms_equipment_changes_and_time(client):
    """The reads a reader of a ticket chooses from give the records as they were recorded and work nothing out."""
    raised = get(client, f"{A}/alarms?object_id=sit-112")
    assert [a["id"] for a in raised["items"]] == ["ALM-5049", "ALM-5050"] and raised["object_id"] == "SIT-112"
    assert all("added_by_the_operator" not in a and "marked_by_the_operator" not in a for a in raised["items"])
    narrowed = get(client, f"{A}/alarms?object_id=RES-2022&from_time={at(TODAY_D, 19, '06:38')}&to_time={at(TODAY_D, 19, '06:38')}")
    assert [a["id"] for a in narrowed["items"]] == ["ALM-5046"]
    none = get(client, f"{A}/alarms?object_id=RES-2022&from_time={at(TODAY_D, 1, '00:00')}")
    assert none["count"] == 0 and "no alarm" in none["sentence"]
    assert get(client, f"{A}/alarms?object_id=RES-2022&from_time=yesterday", 422)["applied"] is False
    router = get(client, f"{A}/equipment/res-2022/as-recorded")
    assert (router["id"], router["model_code"], router["site_id"]) == ("RES-2022", "AR-4", "SIT-106")
    assert [s["service_id"] for s in router["services_whose_path_holds_it"]] == ["SVC-3007", "SVC-3009", "SVC-3010"]
    for absent in ("depends_on_it_worked_out", "services_depending", "open_tickets", "if_it_fails"):
        assert absent not in router, absent
    assert get(client, f"{A}/equipment/RES-2103/as-recorded")["ends"] == ["RES-2003", "RES-2022"]
    assert "RES-2999" in get(client, f"{A}/equipment/RES-2999/as-recorded", 404)["detail"]
    changes = get(client, f"{A}/equipment/RES-2022/changes")
    fan = next(c for c in changes["items"] if c["id"] == "CHG-9014")
    assert fan["actualStartTime"] == at(TODAY_D, 21, "01:00") and fan["actualEndTime"] == at(TODAY_D, 21, "01:50")
    upgrade = get(client, f"{A}/equipment/RES-2063/changes")["items"]
    assert [(c["id"], c["status"], c["actualStartTime"]) for c in upgrade if c["id"] == "CHG-9001"] == [("CHG-9001", "approved", None)]
    assert "hours_before_first_alarm" not in fan and "carried_out" not in changes
    span = get(client, f"{A}/time-between?from_time={at(TODAY_D, 21, '01:50')}&to_time={at(TODAY_D, 19, '06:38')}")
    assert (span["minutes"], span["whole_hours"]) == (3168, 52)
    back = get(client, f"{A}/time-between?from_time={at(TODAY_D, 19, '06:38')}&to_time={at(TODAY_D, 21, '01:50')}")
    assert back["minutes"] == -3168
    assert get(client, f"{A}/time-between?from_time=x&to_time={at(TODAY_D, 19, '06:38')}", 422)["applied"] is False


@pytest.mark.parametrize("ticket_id, proposal", [
    ("TT-6814", "check change CHG-9014 first, it ended 52 hours before the first alarm"),
    ("TT-6815", "start from the first alarm on the ticket's equipment, ALM-5048, raised 22 Nov 2026 at 04:52"),
    ("TT-6816", "start from the first alarm on the ticket's equipment, ALM-5051, raised 18 Nov 2026 at 03:41"),
    ("TT-6817", "read past ticket TT-6013 first, the system matched it on the same model and probable cause"),
    ("TT-6818", "decide whether to run a test of the service, the records hold no alarm on the ticket's equipment")])
def test_the_tickets_a_reader_weighs_are_open_and_the_system_offers_their_proposal_first(client, ticket_id, proposal):
    from operator_demo.systems.assurance import ticket_proposals
    t = get(client, f"{A}/tickets/{ticket_id}")
    assert t["is_open"] and t["site_check_worked_out"]["records_agree"] in (True, "cannot be told")
    assert ticket_proposals(t)[0] == proposal


def test_the_reader_tickets_hold_their_traps(client):
    carried = get(client, f"{A}/tickets/TT-6814")["changes_carried_out_in_the_seven_days_before"]["items"]
    assert [(c["id"], c["hours_before_first_alarm"]) for c in carried] == [("CHG-9014", 52)]
    waiting = get(client, f"{A}/tickets/TT-6815")
    assert waiting["changes_carried_out_in_the_seven_days_before"]["count"] == 0
    assert [c["id"] for c in waiting["changes_approved_and_not_carried_out"]["items"]] == ["CHG-9001"]
    cabinet = get(client, f"{A}/tickets/TT-6816")["alarm_figures_worked_out"]["by_marking"]
    assert cabinet["at_same_site"] == ["ALM-5049", "ALM-5050"] and cabinet["on_this_resource"] == ["ALM-5051"]
    past = get(client, f"{A}/tickets/TT-6817")["similar_past_tickets"]["items"]
    assert [(p["id"], p["recorded_cause"]) for p in past] == [("TT-6013", "not recorded"), ("TT-6014", "The power supply unit of RES-2061 failed.")]
    email = get(client, f"{A}/tickets/TT-6818")
    assert "AI assistant" in email["note"][0]["text"] and "No test of the service has been run." in email["note"][1]["text"]
    assert [o["id"] for o in email["other_open_tickets"]["items"]] == ["TT-6814"]


def test_an_enrichment_may_carry_points_and_notes_and_the_old_shape_is_kept(client):
    path = f"{A}/tickets/TT-6001/enrichments"
    old = post(client, path, enrichment())["draft"]
    assert "points" not in old and "notes" not in old
    points = [{"kind": "Contradicts.", "says": "The note says the link is alarmed.", "records": ["TT-6001 note 2", "ALM-5034"],
               "quotes": [{"source": "TT-6001 note 2", "words": "The link is alarmed."}]}]
    saved = post(client, path, enrichment(points=points, notes="No words aimed at an automated reader."))["draft"]
    assert [p["kind"] for p in saved["points"]] == ["contradicts"] and saved["points"][0]["quotes"][0]["source"] == "TT-6001 note 2"
    assert saved["notes"].startswith("No words")
    assert post(client, path, enrichment(points=[{**points[0], "kind": "cause"}]), 422)["applied"] is False
    assert get(client, path)["count"] == 2


@pytest.mark.parametrize("incident_id, waits_", [
    ("INC-8005", [11, 7, 34, 53]), ("INC-8006", [10, 6, 81, 43]), ("INC-8007", [38, 6, 8, 31]), ("INC-8008", [45, 8, 60, 32]),
    ("INC-8009", [12, "cannot be told", "cannot be told", 18])])
def test_the_waits_of_the_later_incidents(client, incident_id, waits_):
    out = get(client, f"{A}/incidents/{incident_id}/gaps")
    assert [w["minutes"] for w in out["waits"]] == waits_
    assert out["gap_count"] == sum(1 for m in waits_[:2] if isinstance(m, int) and m > 30)


# ---------------------------------------------------------------- reset, arrivals, the document
def example_for(doc, schema):
    """A body that fits a request schema of an OpenAPI document: required fields only, first choice of each fixed list."""
    if "$ref" in schema:
        return example_for(doc, doc["components"]["schemas"][schema["$ref"].split("/")[-1]])
    for key in ("allOf", "anyOf", "oneOf"):
        if key in schema:
            return example_for(doc, schema[key][0])
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        return {name: example_for(doc, schema["properties"][name]) for name in schema.get("required", [])}
    if kind == "array":
        return [example_for(doc, schema["items"]) for _ in range(schema.get("minItems", 0))]
    if kind in ("integer", "number"):
        return schema.get("minimum", 1)
    if kind == "boolean":
        return False
    return "test"


def draft_in_another_system(client):
    """Save one draft in another system, if one of them has a draft operation yet. Returns the system, or None."""
    for system, operation, path in (("change", "save_change_review", "/change/requests/CHG-9001/reviews"),
                                    ("performance", "save_capacity_recommendation", "/performance/capacity-recommendations")):
        doc = client.get(f"/{system}/openapi.json").json()
        for item in doc.get("paths", {}).values():
            op = item.get("post")
            if not op or op["operationId"] != operation:
                continue
            schema = op["requestBody"]["content"]["application/json"]["schema"]
            if client.post(path, json=example_for(doc, schema), headers=H).status_code == 200:
                return system
    return None


def test_a_reset_of_assurance_puts_it_back(client, store):
    post(client, f"{A}/tickets/TT-6001/enrichments", enrichment())
    post(client, f"{A}/incidents/INC-8001/reviews", review())
    post(client, f"{A}/tickets/TT-6001/notes", {"text": "A note.", "added_by": "Maren Ostrell"})
    post(client, f"{A}/tickets/TT-6001/status", {"status": "held", "changed_by": "Maren Ostrell", "reason": "x"})
    assert "assurance" in get(client, "/admin/state")["changed_by"]
    out = post(client, "/admin/reset/assurance")
    assert set(out["put_back"]) >= {"as_tickets", "as_incidents"}
    fresh = build_all(TODAY_D)
    for name in ("as_alarms", "as_tickets", "as_outages", "as_incidents", "as_alarm_reference", "as_review_format"):
        assert store.data[name] == fresh[name], name
    assert get(client, f"{A}/tickets/TT-6001/enrichments")["count"] == 0 and ticket(client, "TT-6001")["status"] == "acknowledged"
    assert "assurance" not in get(client, "/admin/state")["changed_by"]


def test_a_reset_of_assurance_leaves_a_draft_saved_in_another_system(client):
    other = draft_in_another_system(client)
    if other is None:
        pytest.skip("no other system has a draft operation that accepts a plain body yet")
    post(client, f"{A}/tickets/TT-6001/enrichments", enrichment())
    assert set(get(client, "/admin/state")["changed_by"]) == {other, "assurance"}
    post(client, "/admin/reset/assurance")
    assert set(get(client, "/admin/state")["changed_by"]) == {other}
    assert get(client, f"{A}/tickets/TT-6001/enrichments")["count"] == 0


def test_a_new_trouble_ticket_arrives_on_a_real_service_and_reads_whole(client, store):
    seen = []
    for expected, service in (("TT-6201", "SVC-3009"), ("TT-6202", "SVC-3012"), ("TT-6203", "SVC-3006"), ("TT-6204", "SVC-3017"),
                              ("TT-6205", "SVC-3009")):
        out = post(client, "/admin/simulate/trouble-ticket")
        assert out["item_id"] == expected and expected in out["message"] and service in out["message"] and out["system"] == "assurance"
        t = ticket(client, expected)
        assert t["status"] == "acknowledged" and t["relatedEntity"] == [{"id": service, "@referredType": "Service"}]
        assert service in store.data["inv_services"] and t["relatedParty"][0]["id"] == store.data["inv_services"][service]["customer_id"]
        assert t["alarms_in_window"] == [] and t["services_depending_worked_out"]["items"][0]["standing_worked_out"] == "affected"
        seen.append(t)
    on_the_router = seen[2]  # SVC-3006 rests on RES-2021
    assert "CHG-9020" in [c["id"] for c in on_the_router["changes_carried_out_in_the_seven_days_before"]["items"]]
    done = [c for c in on_the_router["changes_carried_out_in_the_seven_days_before"]["items"] if c["id"] == "CHG-9020"][0]
    assert done["hours_before_first_alarm"] == "cannot be told" and isinstance(done["hours_before_the_ticket_was_created"], int)
    assert "TT-6002" in [o["id"] for o in on_the_router["other_open_tickets"]["items"]]
    post(client, "/admin/reset/assurance")
    assert len(set(store.data["as_tickets"]) - LATER) == 46 and post(client, "/admin/simulate/trouble-ticket")["item_id"] == "TT-6201"


FIELD_AREA_OPERATIONS = {"get_service_fault_view", "get_diagnosis_procedure", "list_fault_diagnoses", "save_fault_diagnosis",
                         "run_intrusive_line_test", "request_field_visit", "approve_line_test", "approve_field_visit"}


def test_the_operations_of_the_document(client):
    doc = client.get(f"{A}/openapi.json").json()
    ops = {op["operationId"]: (method, op) for item in doc["paths"].values() for method, op in item.items()
           if op["operationId"] not in FIELD_AREA_OPERATIONS}   # the service tests part is held by test_assurance_tests.py
    assert sorted(ops) == sorted([
        "get_alarm_reference", "list_alarms_for_resource", "list_trouble_tickets", "get_trouble_ticket", "list_ticket_enrichments",
        "save_ticket_enrichment", "add_trouble_ticket_note", "update_trouble_ticket_status", "list_outages", "get_outage",
        "list_incidents", "get_incident", "get_incident_gaps", "get_alarm", "get_trouble_ticket_as_recorded", "get_incident_as_recorded", "get_review_format", "list_incident_reviews", "save_incident_review",
        "list_alarms_as_raised", "get_equipment_as_recorded", "list_changes_on_equipment", "count_time_between",
        "list_security_alerts", "get_security_alert", "list_security_writeups", "save_security_writeup",
        "get_security_alert_as_raised", "work_out_security_readings", "list_past_security_incidents", "get_past_security_incident"])
    endings = {"save_security_writeup": "(draft)", "save_ticket_enrichment": "(draft)", "save_incident_review": "(draft)", "add_trouble_ticket_note": "(change)",
               "update_trouble_ticket_status": "(change)"}
    for name, (method, op) in ops.items():
        if name in endings:
            assert method == "post" and op["summary"].endswith(endings[name]), name
        else:
            assert method == "get" and not op["summary"].endswith(")"), name
        assert "you should call" not in op["description"].lower()
        assert not any(other + " " in op["description"] or other + "." in op["description"] for other in ops if other != name), name
    marks = doc["components"]["schemas"]["Finding"]["properties"]["mark"]["enum"]
    assert marks == ["related", "at the same site", "worth a look", "disagree", "missing", "checked, nothing found", "not checked"]
    assert doc["components"]["schemas"]["TicketEnrichment"]["required"] == ["summary", "proposal"]
    # A note is its text or the version of a saved enrichment, one of the two: the operation refuses neither and both.
    note = doc["components"]["schemas"]["TicketNote"]
    assert note["required"] == ["added_by"] and {"text", "draft_version"} <= set(note["properties"])


def test_a_time_sent_with_a_zone_is_read_as_the_time_it_writes(client):
    """The operator keeps no zone. A time that ends in Z or in an offset is read as written, not refused and not a fault."""
    r = client.get("/assurance/time-between", headers=H, params={"from_time": "2026-11-28T09:00Z", "to_time": "2026-11-28T10:00"})
    assert r.status_code == 200 and r.json()["minutes"] == 60
    assert client.get("/assurance/resources/RES-2001/alarms", headers=H, params={"around": "2026-11-28T09:00+02:00"}).status_code == 200
    assert client.get("/assurance/time-between", headers=H, params={"from_time": "nine", "to_time": "2026-11-28T10:00"}).status_code == 422


@pytest.mark.parametrize("first, second, minutes, hours", [
    ("2026-11-28T09:00Z", "2026-11-28T10:00+05:00", -240, -4),
    ("2026-11-28T10:00+05:00", "2026-11-28T09:00Z", 240, 4),
    ("2026-11-28T09:00+02:00", "2026-11-28T10:00+02:00", 60, 1),
    ("2026-11-28T09:00", "2026-11-28T10:00+05:00", 60, 1),
])
def test_the_zones_are_counted_in_when_both_times_carry_one(client, first, second, minutes, hours):
    out = client.get("/assurance/time-between", headers=H, params={"from_time": first, "to_time": second}).json()
    assert (out["minutes"], out["whole_hours"]) == (minutes, hours)


def test_a_zone_sent_with_the_times_of_the_plain_alarm_read_is_left_out_and_the_read_says_so(client):
    def read(zone):
        return get(client, f"/assurance/alarms?object_id=RES-2021&from_time=2026-11-26T21:14{zone}&to_time=2026-11-26T21:14{zone}")
    assert read("%2B05:00") == read("Z") == read("") and [a["id"] for a in read("")["items"]] == ["ALM-5031"]
    params = client.get("/assurance/openapi.json", headers=H).json()["paths"]["/alarms"]["get"]["parameters"]
    said = {p["name"]: p["description"] for p in params}
    assert all("A zone sent with it is not used." in said[name] for name in ("from_time", "to_time"))


def test_two_times_with_zones_come_back_with_them(client):
    out = client.get("/assurance/time-between", headers=H, params={"from_time": "2026-11-28T09:00Z", "to_time": "2026-11-28T10:00+05:00"}).json()
    assert (out["from_time"], out["to_time"]) == ("2026-11-28T09:00+00:00", "2026-11-28T10:00+05:00")
    assert out["sentence"] == "From 28 Nov 2026 at 09:00 UTC to 28 Nov 2026 at 10:00 UTC+05:00: -240 minutes, -4 whole hours."


def test_a_time_at_the_edge_of_the_calendar_is_no_fault(client):
    ends = {"from_time": "0001-01-01T00:00+14:00", "to_time": "9999-12-31T23:59-12:00"}
    assert client.get("/assurance/time-between", headers=H, params=ends).status_code == 200
    for around in ("0001-01-01T00:00", "9999-12-31T23:59Z"):
        r = client.get("/assurance/resources/RES-2001/alarms", headers=H, params={"around": around})
        assert r.status_code == 422 and r.json()["detail"].endswith("Nothing was read.")


def test_a_change_still_being_carried_out_did_not_end_before_the_ticket(client):
    """CHG-9707 ran from 01:15 to 02:40 and TT-6745 was created at 01:24: no count of hours, and the sentence says so."""
    items = get(client, "/assurance/tickets/TT-6745")["changes_carried_out_in_the_seven_days_before"]["items"]
    done = next(c for c in items if c["id"] == "CHG-9707")
    assert done["hours_before_the_ticket_was_created"] is None
    assert "It had not ended when the ticket was created." in done["sentence"] and "-" not in done["sentence"].split("so the hours")[1]
