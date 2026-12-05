"""The ERP's alternate component proposals: every read of the substitution sections of scenarios/erp-7-alternates.md,
proved against the service, the arrival, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Alternate Component Substitution Check

def check(client, aid):
    return get(client, f"/alternate-proposals/{aid}/check")["added_by_the_company"]


def marks(client, aid):
    return {r["item"]: r["standing"] for r in check(client, aid)["check_rows"]}


def test_an_approved_alternate_with_what_it_touches(client):
    m = marks(client, "ALT-8101")
    assert m["engineering approval"] == "approved" and m["part approval"] == "approved"
    assert m["assembly ITM-1001/C"] == "touched" and m["purchase order POR-6201"] == "touched"
    assert sum(1 for k in m if k.startswith("production order ")) == 4
    assert check(client, "ALT-8101")["proposal_the_rules_give"] == (
        "for the engineering change board, ready to decide, with what the substitution touches")


def test_approvals_not_given(client):
    assert marks(client, "ALT-8102")["part approval"] == "not approved"
    m = marks(client, "ALT-8103")
    assert m["engineering approval"] == "not approved" and "assembly ITM-1002/B" in m
    assert check(client, "ALT-8103")["proposal_the_rules_give"] == (
        "for the engineering change board, approvals missing before substitution")


def test_the_quantity_each_order_needs(client):
    rows = {r["item"]: r for r in check(client, "ALT-8103")["check_rows"]}
    assert rows["production order PRO-7101"]["facts"]["needed"] == 40


def test_an_alternate_not_in_the_item_master(client):
    m = marks(client, "ALT-8106")
    assert m["engineering approval"] == "cannot tell" and m["part approval"] == "cannot tell"
    assert check(client, "ALT-8106")["proposal_the_rules_give"] == "for the engineering change board, cannot tell: records missing"


def test_the_rules_the_approvals_and_a_proposal_not_held(client):
    assert [r["id"] for r in get(client, "/as-rules")["items"]] == ["AS-1", "AS-2", "AS-3", "AS-4", "AS-5"]
    assert get(client, "/item-approvals")["count"] == 5
    assert get(client, "/alternate-proposals/ALT-8101")["alternate_id"] == "ITM-2208"
    assert get(client, "/items/ITM-2471")["name"] == "Deep groove bearing, 6206, sealed"
    missing = get(client, "/alternate-proposals/ALT-8199/check", 404)
    assert missing["detail"].startswith("No alternate component proposal with id ALT-8199.")


def test_a_proposal_arrives_from_alt_8170(client):
    r = client.post("/admin/simulate/alternate-component-proposed", headers=H)
    assert r.status_code == 200, r.text
    assert r.json()["item_id"] == "ALT-8170"
    assert check(client, "ALT-8170")["proposal_the_rules_give"] == (
        "for the engineering change board, ready to decide, with what the substitution touches")


def test_a_saved_check_is_a_draft_and_changes_nothing(client):
    before = get(client, "/alternate-proposals/ALT-8101/check")
    body = {"rows": [{"point": "assembly ITM-1001/C", "what_the_records_show": "uses 1 each", "mark": "touched"}],
            "proposal": "Proposal: for the engineering change board, ready to decide, with what the substitution touches."}
    saved = client.post("/erp/alternate-proposals/ALT-8101/substitution-checks", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/alternate-proposals/ALT-8101/check")
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert after["drafts_on_file"] == {"substitution_checks": 1}
    assert get(client, "/alternate-proposals/ALT-8101")["status"] == "proposed"
    refused = client.post("/erp/alternate-proposals/ALT-8101/substitution-checks", json={**body, "proposal": "switch it"},
                          headers=H)
    assert refused.status_code == 422
