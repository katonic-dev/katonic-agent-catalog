"""The change of the operations system: the ticket opened for a group of alerts. What every change must refuse is in
test_decisions.py."""
import copy
import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

from company_it.app import create_app
from company_it.seed import build_all
from company_it.seed_servicedesk import MATRIX
from conftest import H, TODAY, make_env

REPORTS = "/operations/alert-reports"
LEAD, END = "EMP-3603", "Nothing was opened."
IMPACT, URGENCY = "a team or a site", "work is slowed"
# a month end, 1 January, a weekend day, 29 February, the first days of April, and days spread to the end of 2028
DAYS = ["2026-12-25", "2027-01-01", "2027-01-31", "2027-02-28", "2027-04-01", "2027-04-02", "2027-06-19", "2027-10-12",
        "2028-01-01", "2028-02-29", "2028-04-03", "2028-07-09", "2028-10-31", "2028-12-31"]


def start(day: str = TODAY) -> dict:
    return build_all(date.fromisoformat(day))


def review(client, rid: str) -> dict:
    r = client.get(f"{REPORTS}/{rid}/review", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def standing(client, rid: str) -> dict:
    return review(client, rid)["added_by_the_company"]["standing_by_item"]


def digest(client, rid: str, **marks) -> int:
    """Save the digest an agent saves, one row for each group; `marks` sends another mark for a group."""
    rows = [{"item": f"{m['item']} {m['title']}", "what_the_records_show": m["sentence"], "source": m["source"],
             "mark": marks.get(m["item"].replace("-", "_"), m["standing"])}
            for m in review(client, rid)["added_by_the_company"]["measures"]]
    r = client.post(f"{REPORTS}/{rid}/digests", headers=H, json={
        "rows": [r for r in rows if r["mark"] != "left out"], "proposal": "for the infrastructure lead, open the tickets suggested"})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def open_ticket(client, rid, alert, by=LEAD, version=1, **more) -> tuple:
    body = {"decided_by": by, "draft_version": version, "alert_id": alert, "impact": IMPACT, "urgency": URGENCY, **more}
    r = client.post(f"{REPORTS}/{rid}/tickets", headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    answer = r.json()
    assert answer["applied"] is (r.status_code == 200), r.text
    return r.status_code, answer if answer["applied"] else answer["detail"]


def refused(client, store, rid, alert, status=409, **more) -> str:
    """The reason of a refusal, which ends with the closing sentence and leaves every record as it was."""
    before = copy.deepcopy(store.data)
    code, said = open_ticket(client, rid, alert, **more)
    assert code == status and said.endswith(END), (code, said)
    assert store.data == before
    return said


def test_the_ticket_suggested_is_opened_once_and_the_reset_takes_it_out(client, store):
    assert standing(client, "ALR-8507") == {"ALM-9320": "ticket suggested", "ALM-9321": "no ticket"}
    suggested = review(client, "ALR-8507")["added_by_the_company"]["suggested_tickets"][0]
    digest(client, "ALR-8507")
    code, answer = open_ticket(client, "ALR-8507", "ALM-9320")
    assert code == 200 and answer["kind"] == "change" and answer["alert_report_id"] == "ALR-8507"
    ticket = answer["ticket"]
    tid = ticket["id"]
    assert tid.startswith("SDT-") and tid not in {i for v in start().values() if isinstance(v, dict) for i in v}
    assert {k: ticket[k] for k in ("title", "configuration_item_id", "support_group_id", "category_id", "alert_ids")} == {
        k: suggested[k] for k in ("title", "configuration_item_id", "support_group_id", "category_id", "alert_ids")}
    assert (ticket["priority"], ticket["status"], ticket["opened_by"], ticket["opened_at"]) == ("P3", "open", LEAD, TODAY + "T08:00")
    assert ticket["description"].startswith("ALM-9320, critical, health check not answered") and "Suggested" not in ticket["description"]
    assert store.data["sd_tickets_alerts"][tid] == ticket and f"{tid}, a P3 incident for SDG-6" in answer["message"]
    after = review(client, "ALR-8507")
    assert after["tickets_opened"] == [answer["decision"]] and answer["decision"]["ticket_id"] == tid
    assert answer["decision"]["item"] == "ALM-9320" and answer["decision"]["rule_ids"] == ["IT-AU-41"]
    assert after["added_by_the_company"]["standing_by_item"]["ALM-9320"] == "ticket suggested"
    digest(client, "ALR-8507")
    for version in (1, 2):
        assert f"{tid} is open from the group of ALM-9320 already, by Hal Kernick (EMP-3603) on 30 Nov 2026." in refused(
            client, store, "ALR-8507", "ALM-9320", version=version)
    assert client.post("/admin/reset/operations", headers=H).status_code == 200
    assert store.data == start()


def test_a_ticket_is_refused(client, store):
    assert "ALR-8507 has no saved alert digest with version 1. None is saved." in refused(client, store, "ALR-8507", "ALM-9320")
    digest(client, "ALR-8507")
    for by in ("EMP-3018", "EMP-3604"):
        assert "By IT-AU-41 it is held by the infrastructure lead, Hal Kernick (EMP-3603)." in refused(
            client, store, "ALR-8507", "ALM-9320", by=by)
    said = refused(client, store, "ALR-8507", "ALM-9321")
    assert "The group of ALM-9321 is marked no ticket: " in said and "the longest after 29 minutes, fewer than 30: no ticket" in said
    digest(client, "ALR-8507", ALM_9320="no ticket", ALM_9321="ticket suggested")
    assert "Version 2 marks ALM-9320 no ticket, and the records now show ticket suggested" in refused(
        client, store, "ALR-8507", "ALM-9320", version=2)
    assert "Version 2 marks ALM-9321 ticket suggested, and the records now show no ticket" in refused(
        client, store, "ALR-8507", "ALM-9321", version=2)
    digest(client, "ALR-8507", ALM_9320="left out")
    assert "Version 3 has no row on ALM-9320" in refused(client, store, "ALR-8507", "ALM-9320", version=3)
    for alert in ("ALM-9317", "ALM-9999", "x", "ALM-932"):
        assert "ALR-8507 holds no alert with that id." in refused(client, store, "ALR-8507", alert, status=404)


@pytest.mark.parametrize("rid, alert, words", [
    ("ALR-8506", "ALM-9317", "is marked add to the incident: "), ("ALR-8506", "ALM-9318", "is marked set aside: "),
    ("ALR-8504", "ALM-9311", "is marked rules silent: "), ("ALR-8506", "ALM-9319", "is marked no ticket: "),
    ("ALR-8503", "ALM-9308", "ALM-9308 is not the first alert of its group. The groups of ALR-8503 begin with ALM-9307, ")])
def test_a_group_the_rules_give_no_ticket_is_refused(client, store, rid, alert, words):
    digest(client, rid)
    said = refused(client, store, rid, alert)
    assert words in said and (alert != "ALM-9317" or "SDT-4601 Northgate file server slow" in said)


def test_a_warning_of_exactly_30_minutes_has_its_ticket_and_one_of_29_none(client, store):
    digest(client, "ALR-8502")
    assert open_ticket(client, "ALR-8502", "ALM-9305")[0] == 200
    assert "fewer than 30" in refused(client, store, "ALR-8502", "ALM-9306")


def test_two_groups_of_one_report_have_a_ticket_each(client, store):
    digest(client, "ALR-8502")
    first, second = open_ticket(client, "ALR-8502", "alm-9304")[1], open_ticket(client, "ALR-8502", "ALM-9305")[1]
    assert first["ticket"]["id"] != second["ticket"]["id"]
    assert [x["item"] for x in review(client, "ALR-8502")["tickets_opened"]] == ["ALM-9304", "ALM-9305"]


def test_the_priority_is_the_one_of_the_matrix_and_the_caller_gives_none(client, store):
    for (impact, urgency), priority in MATRIX.items():
        digest(client, "ALR-8507")
        code, answer = open_ticket(client, "ALR-8507", "ALM-9320", impact=impact, urgency=urgency)
        assert code == 200 and answer["ticket"]["priority"] == priority
        client.post("/admin/reset/operations", headers=H)
    assert store.data == start()
    code, said = open_ticket(client, "ALR-8507", "ALM-9320", priority="P1")
    assert code == 422 and "priority" in said and store.data == start()


def test_a_ticket_of_an_arrived_report_is_opened_after_its_period(client, store):
    rid = client.post("/admin/simulate/alert-report", headers=H).json()["item_id"]
    alert = store.data["op_alert_reports"][rid]["alert_ids"][0]
    digest(client, rid)
    code, answer = open_ticket(client, rid, alert)
    assert code == 200 and answer["ticket"]["opened_at"] == TODAY + "T12:00"
    ids = [i for name, held in store.data.items() if name.startswith("sd_tickets") for i in held]
    assert len(ids) == len(set(ids))


def test_the_change_over_mcp_does_what_it_does_over_http(app):
    body = {"decided_by": LEAD, "draft_version": 1, "alert_id": "ALM-9320", "impact": IMPACT, "urgency": URGENCY}
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "open_alert_ticket", "arguments": {"alert_report_id": "ALR-8507", **body}}}
    with TestClient(create_app(make_env())) as other, TestClient(app) as client:
        digest(client, "ALR-8507"), digest(other, "ALR-8507")
        said = client.post("/operations/mcp", headers=H, json=call).json()["result"]
        assert not said.get("isError") and json.loads(said["content"][0]["text"]) == open_ticket(other, "ALR-8507", "ALM-9320")[1]
        again = client.post("/operations/mcp", headers=H, json=call).json()["result"]
        assert again["isError"] and again["content"][0]["text"].startswith("HTTP 409") and "is open from the group" in again["content"][0]["text"]


def test_odd_input_is_refused_and_changes_nothing(app, store):
    with TestClient(app, raise_server_exceptions=False) as client:
        for more in ({"alert_id": x} for x in ("", " ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f", "ALM-9320\ud800", None, 9320, [])):
            code, said = open_ticket(client, "ALR-8507", "ALM-9320", **more)
            assert code == 422 and "body.alert_id" in said and said.endswith("Nothing was changed.") is isinstance(more["alert_id"], str), said
        for more in ({"impact": "everyone"}, {"urgency": ""}, {"impact": "x\ud800"}, {"urgency": None}, {"draft_version": 0},
                     {"draft_version": 1.5}, {"draft_version": True}, {"draft_version": float("nan")}, {"decided_by": "Hal Kernick"}):
            assert open_ticket(client, "ALR-8507", "ALM-9320", **more)[0] == 422, more
        for rid in ("ALR-9999", "x", "%00"):
            assert open_ticket(client, rid, "ALM-9320")[0] == 404, rid
        assert open_ticket(client, "ALR-8507", "\U0001f600" * 5000)[0] == 404
        assert open_ticket(client, "ALR-8507", "ALM-9320", version=10 ** 30)[0] == 409
    assert store.data == start()


def test_every_case_of_the_agents_reads_the_same_without_the_records_of_the_change(client, store):
    from scenario_cases import CASES  # read from the agents' folders

    if not CASES:
        pytest.skip("the agents' folders are not next to this copy of the company's IT systems")
    cases = [i for i in CASES if i in store.data["op_alert_reports"]]
    assert len(cases) == 6
    there = [review(client, i) for i in cases]
    del store.data["op_alert_reports"]["ALR-8507"], store.data["op_alerts"]["ALM-9320"], store.data["op_alerts"]["ALM-9321"]
    assert [review(client, i) for i in cases] == there


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_stand_on_every_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        store = client.app.state.ctx.store
        digest(client, "ALR-8507"), digest(client, "ALR-8506")
        assert "fewer than 30: no ticket is called for." in refused(client, store, "ALR-8507", "ALM-9321")
        assert "SDT-4601" in refused(client, store, "ALR-8506", "ALM-9317")
        assert "Hal Kernick (EMP-3603)" in refused(client, store, "ALR-8507", "ALM-9320", by="EMP-3604")
        code, answer = open_ticket(client, "ALR-8507", "ALM-9320")
        assert code == 200 and answer["ticket"]["opened_at"] == day + "T08:00"
        assert answer["ticket"]["id"] in refused(client, store, "ALR-8507", "ALM-9320")
        assert client.post("/admin/reset/operations", headers=H).status_code == 200 and store.data == start(day)
