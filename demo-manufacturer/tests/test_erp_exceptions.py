"""The ERP's planning run exceptions: every read of the exception sections of scenarios/erp-5-exceptions.md, proved
against the service, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Material Planning Exception Review

def review(client, rid):
    return get(client, f"/planning-runs/{rid}/check")["added_by_the_company"]


def marks(client, rid):
    return {r["item"]: r["standing"] for r in review(client, rid)["check_rows"]}


def test_reschedule_messages_that_still_stand(client):
    assert marks(client, "MPR-7701") == {"message PEX-7711": "pull in", "message PEX-7712": "push out"}
    row = review(client, "MPR-7701")["check_rows"][0]
    assert "6 on hand, 2 allocated" in row["sentence"] and "POR-6315" in row["sentence"]
    assert review(client, "MPR-7701")["proposal_the_rules_give"] == "for the production planner, actions to confirm"


def test_a_cancel_and_a_past_due(client):
    assert marks(client, "MPR-7702") == {"message PEX-7721": "cancel", "message PEX-7722": "past due"}


def test_messages_the_records_settle(client):
    assert set(marks(client, "MPR-7703").values()) == {"settled"}
    assert review(client, "MPR-7703")["proposal_the_rules_give"] == "for the production planner, nothing left to act on"


def test_an_order_or_stock_record_not_held_cannot_be_told(client):
    assert set(marks(client, "MPR-7704").values()) == {"cannot tell"}
    assert review(client, "MPR-7704")["proposal_the_rules_give"] == "for the production planner, cannot tell: records missing"


def test_due_on_the_company_date_is_not_past_due(client):
    assert marks(client, "MPR-7705") == {"message PEX-7751": "settled", "message PEX-7752": "pull in"}
    assert marks(client, "MPR-7706") == {"messages": "none"}


def test_the_rules_the_messages_and_a_run_not_held(client):
    assert [r["id"] for r in get(client, "/sy-rules")["items"]] == ["SY-1", "SY-2", "SY-3", "SY-4", "SY-5"]
    assert get(client, "/exception-messages")["count"] == 10
    assert get(client, "/planning-runs/MPR-7701")["message_ids"] == ["PEX-7711", "PEX-7712"]
    missing = get(client, "/planning-runs/MPR-7799/check", 404)
    assert missing["detail"].startswith("No planning run with id MPR-7799.") and "nothing was saved" in missing["detail"]


def test_a_saved_review_is_a_draft_and_changes_nothing(client):
    before = get(client, "/planning-runs/MPR-7701/check")
    orders = get(client, "/purchase-orders")
    body = {"rows": [{"point": "message PEX-7711", "what_the_records_show": "stands", "mark": "pull in"}],
            "proposal": "Proposal: for the production planner, actions to confirm."}
    saved = client.post("/erp/planning-runs/MPR-7701/exception-reviews", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/planning-runs/MPR-7701/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"exception_reviews": 1}
    assert get(client, "/purchase-orders") == orders
    refused = client.post("/erp/planning-runs/MPR-7701/exception-reviews", json={**body, "proposal": "move it"}, headers=H)
    assert refused.status_code == 422
