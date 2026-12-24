"""The CMMS maintenance requests: every read of the maintenance request sections of scenarios/cmms-2-requests.md, proved
against the service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/cmms{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Maintenance Request Review

def review(client, rid):
    return get(client, f"/requests/{rid}/check")["added_by_the_company"]


def marks(client, rid):
    return {r["item"]: r["standing"] for r in review(client, rid)["check_rows"]}


def test_a_request_with_every_detail_and_no_duplicate_is_ready(client):
    m = marks(client, "MNR-5401")
    assert m == {"asset": "recorded", "detail symptom": "recorded", "detail production impact": "recorded",
                 "detail safety concern": "recorded", "duplicates": "no duplicate", "history": "recorded",
                 "priority": "priority 2"}
    assert review(client, "MNR-5401")["proposal_the_rules_give"] == \
        "for the maintenance planner, ready to accept at the proposed priority"


def test_an_open_work_order_on_the_asset_is_a_possible_duplicate(client):
    rows = {r["item"]: r for r in review(client, "MNR-5402")["check_rows"]}
    assert rows["duplicates"]["standing"] == "possible duplicate" and rows["duplicates"]["facts"]["ids"] == ["MWO-5104"]
    assert rows["history"]["facts"]["count"] == 3
    assert review(client, "MNR-5402")["proposal_the_rules_give"] == \
        "for the maintenance planner, check the possible duplicate first"


def test_another_open_request_on_the_asset_is_a_possible_duplicate(client):
    rows = {r["item"]: r for r in review(client, "MNR-5403")["check_rows"]}
    assert rows["duplicates"]["facts"]["ids"] == ["MNR-5411"] and rows["priority"]["standing"] == "priority 3"


def test_a_missing_production_impact_leaves_the_priority_untold(client):
    m = marks(client, "MNR-5404")
    assert m["detail production impact"] == "missing" and m["priority"] == "cannot tell"
    assert review(client, "MNR-5404")["proposal_the_rules_give"] == \
        "for the maintenance planner, details missing: ask the requester"


def test_a_safety_concern_gives_priority_1_even_without_an_asset(client):
    m = marks(client, "MNR-5405")
    assert m["asset"] == m["duplicates"] == m["history"] == "cannot tell" and m["priority"] == "priority 1"
    assert marks(client, "MNR-5406")["priority"] == "priority 1"


def test_the_rules_the_requests_and_a_request_not_held(client):
    assert [r["id"] for r in get(client, "/mx-rules")["items"]] == ["MX-1", "MX-2", "MX-3", "MX-4", "MX-5", "MX-6"]
    assert get(client, "/requests")["count"] == 7
    assert get(client, "/requests/MNR-5401")["asset_id"] == "AST-5002"
    missing = get(client, "/requests/MNR-5499/check", 404)
    assert missing["detail"].startswith("No maintenance request with id MNR-5499.") and "nothing was saved" in missing["detail"]


def test_a_raised_request_arrives_from_mnr_5470(client):
    r = client.post("/admin/simulate/maintenance-request-raised", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "MNR-5470"
    assert marks(client, "MNR-5470")["priority"] == "priority 2"


def test_a_saved_review_is_a_draft_and_changes_nothing(client):
    before = get(client, "/requests/MNR-5402/check")
    body = {"rows": [{"point": "duplicates", "what_the_records_show": "MWO-5104", "mark": "possible duplicate"}],
            "proposal": "Proposal: for the maintenance planner, check the possible duplicate first."}
    saved = client.post("/cmms/requests/MNR-5402/request-reviews", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/requests/MNR-5402/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"request_reviews": 1}
    assert get(client, "/work-orders")["count"] == 8
    refused = client.post("/cmms/requests/MNR-5402/request-reviews", json={**body, "proposal": "raise it"}, headers=H)
    assert refused.status_code == 422


def test_the_history_says_which_work_orders_it_reads(client):
    rows = {r["item"]: r for r in review(client, "MNR-5401")["check_rows"]}
    assert rows["history"]["sentence"] == "No maintenance work order on AST-5002 raised from 30 Nov 2025."
    held = [x["id"] for x in get(client, "/work-order-history")["items"] if x["asset_id"] == "AST-5002"]
    assert held == ["MWH-8511", "MWH-8512"]  # corrective work orders, read by the repeat failure review and not here
    rule = next(x for x in get(client, "/mx-rules")["items"] if x["id"] == "MX-4")
    assert "(MWO)" in rule["text"] and "(MWH) is read by the repeat failure review, not here" in rule["text"]
