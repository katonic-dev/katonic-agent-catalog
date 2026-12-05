"""The ERP's completed production orders: every read of the completion variance sections of scenarios/erp-6-variance.md,
proved against the service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Production Order Completion Variance

def variance(client, oid):
    return get(client, f"/completed-orders/{oid}/check")["added_by_the_company"]


def marks(client, oid):
    return {r["item"]: r["standing"] for r in variance(client, oid)["check_rows"]}


def test_an_order_on_its_standards_is_ready_to_close(client):
    assert set(marks(client, "PRO-7231").values()) == {"within"}
    assert variance(client, "PRO-7231")["proposal_the_rules_give"] == "for the production manager, ready to close within tolerance"


def test_a_component_and_the_scrap_outside_tolerance(client):
    m = marks(client, "PRO-7232")
    assert m["material ITM-2453"] == "outside tolerance" and m["yield"] == "outside tolerance"
    assert variance(client, "PRO-7232")["proposal_the_rules_give"] == "for the production manager, variances to explain before closing"


def test_an_operation_with_no_hours_is_missing(client):
    assert marks(client, "PRO-7233")["operation OP-20"] == "missing"
    assert variance(client, "PRO-7233")["proposal_the_rules_give"] == "for the production manager, confirmations missing before closing"


def test_exactly_on_the_tolerance_is_within(client):
    rows = {r["item"]: r for r in variance(client, "PRO-7234")["check_rows"]}
    assert rows["material ITM-2457"]["facts"]["variance"] == 5.0 and rows["material ITM-2457"]["standing"] == "within"
    assert rows["operation OP-10"]["facts"]["variance"] == 10.0 and rows["operation OP-10"]["standing"] == "within"


def test_nothing_issued_and_quantity_not_accounted_for(client):
    m = marks(client, "PRO-7235")
    assert m["material ITM-2460"] == "missing" and m["yield"] == "missing"
    assert marks(client, "PRO-7236")["labour"] == "cannot tell"


def test_the_rules_the_records_and_an_order_not_held(client):
    assert [r["id"] for r in get(client, "/fv-rules")["items"]] == ["FV-1", "FV-2", "FV-3", "FV-4", "FV-5"]
    assert get(client, "/material-issues")["count"] == 11 and get(client, "/labour-bookings")["count"] == 7
    assert get(client, "/completed-orders/PRO-7231")["quantity_completed"] == 20
    get(client, "/completed-orders/PRO-7101/check", 404)
    missing = get(client, "/completed-orders/PRO-7299/check", 404)
    assert missing["detail"].startswith("No completed production order with id PRO-7299.") and "nothing was saved" in missing["detail"]


def test_a_completed_order_arrives_from_pro_7270(client):
    r = client.post("/admin/simulate/production-order-completed", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "PRO-7270"
    assert set(marks(client, "PRO-7270").values()) == {"within"}


def test_a_saved_check_is_a_draft_and_changes_nothing(client):
    before = get(client, "/completed-orders/PRO-7232/check")
    body = {"rows": [{"point": "material ITM-2453", "what_the_records_show": "10 per cent", "mark": "outside tolerance"}],
            "proposal": "Proposal: for the production manager, variances to explain before closing."}
    saved = client.post("/erp/completed-orders/PRO-7232/completion-variances", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/completed-orders/PRO-7232/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"completion_variances": 1}
    assert "variance_drafts" not in get(client, "/production-orders/PRO-7232")
    refused = client.post("/erp/completed-orders/PRO-7232/completion-variances", json={**body, "proposal": "close it"}, headers=H)
    assert refused.status_code == 422
