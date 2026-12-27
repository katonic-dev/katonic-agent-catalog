"""A monitoring alert closed without a case: on a saved investigation that recommends no_case, by the person MTB-AUTH-07
names for the alert's priority (SCENARIOS.md, Transaction monitoring)."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from bank.seed_scen1 import alert_priority
from conftest import H, TODAY, make_env

CHANGES = {"close_monitoring_alert"}

ANALYST, OTHER, HEAD = "R. Teague", "M. Okonjo-Vale", "Clemency Arkwright-Moss"
NOTE = "19 seasonal staff were hired, as the owner said."
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-08-31", "2028-12-31")


def get(client, path, expect=200):
    r = client.get(path, headers=H)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/aml" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def save(client, aid, recommendation="no_case", by="AML Investigation"):
    return post(client, f"/alerts/{aid}/investigation", {
        "findings": [{"finding": "The payments were read.", "evidence_ids": [aid]}], "narrative": "The payments and the contacts were read.",
        "recommendation": recommendation, "drafted_by": by})["draft"]["version"]


def close(by=ANALYST, version=1, note=NOTE):
    return {"draft_version": version, "decided_by": by, "note": note}


def refused(client, store, aid, body, *said, status=409):
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    answer = post(client, f"/alerts/{aid}/close", body, expect=status)
    assert answer["applied"] is False
    for words in said:
        assert words in answer["detail"], answer["detail"]
    assert answer["detail"].endswith("Nothing was changed.") or status == 404, answer["detail"]
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters


def test_the_payroll_alert_is_closed_once_and_the_reads_show_it(client, store):
    save(client, "TMA-3004")
    r = post(client, "/alerts/TMA-3004/close", close())
    assert r["kind"] == "change" and r["filed"] == "nothing" and r["alert"]["status"] == "closed" and r["alert"]["case_id"] is None
    c = r["alert"]["closure"]
    assert (c["disposition"], c["decided_by"], c["note"], c["closed_at"]) == ("no_further_action", ANALYST, NOTE, TODAY)
    assert (c["draft_version"], c["role"], c["authority"]) == (1, "Monitoring analyst", "MTB-AUTH-07")
    assert get(client, "/aml/alerts/TMA-3004")["closure"] == c
    history = {a["alert_id"]: a for a in get(client, "/aml/customers/CUS-1023/alerts")["alerts"]}
    assert history["TMA-3004"]["closure"] == c and set(history["TMA-2902"]["closure"]) <= set(c), "the closure keeps the form of the older ones"
    assert "TMA-3004" in {a["alert_id"] for a in get(client, "/aml/alerts?status=closed")["items"]}
    assert set(get(client, "/admin/changes")["record_sets"]) == {"monitoring_alerts"}
    refused(client, store, "TMA-3004", close(OTHER), "Alert TMA-3004 is closed, not open")
    post(client, "/alerts/TMA-3004/investigation", {"findings": [{"finding": "x", "evidence_ids": ["TMA-3004"]}], "narrative": "x",
                                                    "recommendation": "no_case"}, expect=409)
    post(client, "/cases", {"customer_id": "CUS-1023", "alert_ids": ["TMA-3004"], "summary": "x"}, expect=409)
    client.post("/admin/reset/aml", headers=H)
    assert get(client, "/aml/alerts/TMA-3004")["status"] == "open"


def test_a_high_alert_is_closed_by_the_head_only(client, store):
    save(client, "TMA-3001")
    refused(client, store, "TMA-3001", close(), "high priority alert without a case needs the Head of Financial Crime under MTB-AUTH-07")
    assert post(client, "/alerts/TMA-3001/close", close(HEAD))["alert"]["closure"]["role"] == "Head of Financial Crime"
    save(client, "TMA-3004")
    post(client, "/alerts/TMA-3004/close", close(HEAD))


def test_the_authority_changes_at_a_score_of_80(client, store):
    a = store.data["monitoring_alerts"]["TMA-3003"]
    save(client, "TMA-3003")
    a.update(risk_score=80, priority=alert_priority(80))
    refused(client, store, "TMA-3003", close(), "Head of Financial Crime")
    a.update(risk_score=79, priority=alert_priority(79))
    post(client, "/alerts/TMA-3003/close", close())


def test_an_investigation_that_recommends_a_case_closes_nothing(client, store):
    save(client, "TMA-3001", "open_case")
    for by in (ANALYST, HEAD):
        refused(client, store, "TMA-3001", close(by), "Version 1", "recommends open_case", "Use open_case")
    save(client, "TMA-3004")
    save(client, "TMA-3004", "open_case")
    refused(client, store, "TMA-3004", close(), "Version 2")
    save(client, "TMA-3004")
    refused(client, store, "TMA-3004", close(), "Version 2")
    post(client, "/alerts/TMA-3004/close", close(version=3))


def test_an_alert_that_is_not_open_or_has_no_such_version(client, store):
    refused(client, store, "TMA-2901", close(), "Alert TMA-2901 is closed, not open")
    refused(client, store, "TMA-3004", close(), "No version is on file")
    save(client, "TMA-3004")
    refused(client, store, "TMA-3004", close(version=2), "The versions on file: 1")
    refused(client, store, "TMA-3004", close(version=10 ** 30), "The versions on file: 1")
    refused(client, store, "TMA-9999", close(), "No monitoring alert with id TMA-9999", status=404)
    post(client, "/cases", {"customer_id": "CUS-1023", "alert_ids": ["TMA-3004"], "summary": "Asked for."})
    refused(client, store, "TMA-3004", close(), "is case_opened, not open")


def test_the_person_is_on_the_register_and_did_not_write_it(client, store):
    save(client, "TMA-3004", by="Analyst R. Teague")
    refused(client, store, "TMA-3004", close("stf-115"), "R. Teague wrote the draft", "MTB-AUTH-10")
    refused(client, store, "TMA-3004", close("Monitoring analyst"), "not on the bank's register")
    refused(client, store, "TMA-3004", close("Thaddeus Grindleford"), "Head of Compliance")
    before = json.dumps(store.data, default=str)
    for blank in ("", " ", "\t", "\u00a0", "\u200b", "\u3164"):
        post(client, "/alerts/TMA-3004/close", close(blank), expect=422)
        post(client, "/alerts/TMA-3004/close", close(OTHER, note=blank), expect=422)
    assert json.dumps(store.data, default=str) == before
    post(client, "/alerts/TMA-3004/close", close(OTHER))


def test_odd_input_is_refused_and_never_an_error(client, store):
    save(client, "TMA-3004")
    before, good = json.dumps(store.data, default=str), close()
    for body in ([], "text", None, 7, {}, *({k: v for k, v in good.items() if k != f} for f in good),
                 *({**good, f: odd} for f in good for odd in (None, [], {"a": 1})), *({**good, "draft_version": v} for v in (0, -1, 1.5, "x", 1e300))):
        assert client.post("/aml/alerts/TMA-3004/close", headers=H, json=body).status_code == 422, body
    assert json.dumps(store.data, default=str) == before


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_hold_on_every_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        save(client, "TMA-3001")
        refused(client, store, "TMA-3001", close(), "Head of Financial Crime")
        save(client, "TMA-3001", "open_case")
        refused(client, store, "TMA-3001", close(HEAD), "recommends open_case")
        refused(client, store, "TMA-2901", close(), "is closed")
        save(client, "TMA-3004")
        assert post(client, "/alerts/TMA-3004/close", close())["alert"]["closure"]["closed_at"] == day
