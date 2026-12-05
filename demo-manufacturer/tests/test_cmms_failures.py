"""The CMMS's repeat failures: every read of the repeat failure sections of scenarios/cmms-4-failures.md, proved against the
service, the first day of the 12 months, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cmms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Repeat Failure Asset Review

def review(client, sid):
    return get(client, f"/reliability-scopes/{sid}/check")["added_by_the_company"]


def marks(client, sid):
    return {r["item"]: r["standing"] for r in review(client, sid)["check_rows"]}


def test_a_repeat_failure_with_time_between_and_cost(client):
    m = marks(client, "RFR-8601")
    assert m["asset AST-5001 BELT-WORN"] == "repeat" and m["asset AST-5002 COOL-BLOCK"] == "below the count"
    f = {r["item"]: r for r in review(client, "RFR-8601")["check_rows"]}["asset AST-5001 BELT-WORN"]["facts"]
    assert f["count"] == 4 and f["mean_days_between"] == 80.7 and f["cost"] == "1760.00" and f["downtime_hours"] == 13.5
    assert review(client, "RFR-8601")["proposal_the_rules_give"] == (
        "for the maintenance planner, assets with repeat failures to review")


def test_a_failure_before_the_12_months_is_not_counted(client):
    r = review(client, "RFR-8602")
    assert r["window_from"] == "2025-11-30" and "not counted, before 30 Nov 2025: MWH-8523" in r["headline"]
    assert marks(client, "RFR-8602")["asset AST-5003 PRV-LEAK"] == "below the count"
    assert r["proposal_the_rules_give"] == "for the maintenance planner, no repeat failure in the 12 months"


def test_a_work_order_with_no_failure_code_cannot_be_told(client):
    assert marks(client, "RFR-8603")["asset AST-5009 uncoded"] == "cannot tell"
    assert review(client, "RFR-8603")["proposal_the_rules_give"] == "for the maintenance planner, cannot tell: records missing"


def test_the_rules_the_history_and_a_scope_not_held(client):
    assert [r["id"] for r in get(client, "/rf-rules")["items"]] == ["RF-1", "RF-2", "RF-3", "RF-4", "RF-5"]
    assert get(client, "/work-order-history")["count"] == 14
    assert get(client, "/reliability-scopes/RFR-8603")["line_ids"] == ["LN-21", "LN-22"]
    missing = get(client, "/reliability-scopes/RFR-8699/check", 404)
    assert missing["detail"].startswith("No reliability review scope with id RFR-8699.") and "nothing was saved" in missing["detail"]


def test_a_saved_review_is_a_draft_and_changes_nothing(client):
    before = get(client, "/reliability-scopes/RFR-8601/check")
    body = {"rows": [{"point": "asset AST-5001 BELT-WORN", "what_the_records_show": "4 failures", "mark": "repeat"}],
            "proposal": "Proposal: for the maintenance planner, assets with repeat failures to review."}
    saved = client.post("/cmms/reliability-scopes/RFR-8601/repeat-failure-reviews", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/reliability-scopes/RFR-8601/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"repeat_failure_reviews": 1}
    assert get(client, "/work-orders")["count"] == 8
    refused = client.post("/cmms/reliability-scopes/RFR-8601/repeat-failure-reviews", json={**body, "proposal": "fix it"},
                          headers=H)
    assert refused.status_code == 422
