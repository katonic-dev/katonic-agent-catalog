"""The ERP's planning groups: every read of the planning group sections of scenarios/erp-3-shortage.md and after it,
proved against the service, and the 404 of an id not held."""
from conftest import H, client_on


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


# ---------------------------------------------------------------- Component Shortage Outlook

def outlook(client, gid):
    return get(client, f"/planning-groups/{gid}/check")["added_by_the_company"]


def marks(client, gid):
    return {r["item"]: r["standing"] for r in outlook(client, gid)["check_rows"]}


def test_the_outlook_holds_the_orders_starting_in_the_ten_working_days(client):
    o = outlook(client, "PLG-6101")
    assert o["window_starts"] == "30 Nov 2026" and o["window_ends"] == "14 Dec 2026"
    assert o["orders_in_the_outlook"] == ["PRO-7201"], "PRO-7208 starts on 21 Dec 2026, after the outlook"
    assert set(marks(client, "PLG-6101").values()) == {"covered"}
    assert o["proposal_the_rules_give"] == "for the production planner, no shortage in the ten working days"


def test_a_purchase_order_due_by_the_start_covers_an_order(client):
    assert marks(client, "PLG-6102") == {"component ITM-2453": "covered by a purchase order", "component ITM-2454": "covered"}
    row = outlook(client, "PLG-6102")["check_rows"][0]
    assert row["facts"]["purchase_orders"] == ["POR-6301"] and row["facts"]["available"] == 18 and row["facts"]["needed"] == 25


def test_a_purchase_order_due_after_the_start_leaves_the_order_short(client):
    row = outlook(client, "PLG-6103")["check_rows"][0]
    assert row["standing"] == "short" and row["facts"]["held_up"] == ["PRO-7204"] and row["facts"]["earliest_supply"] == "POR-6302"
    assert "short by 7" in row["sentence"]
    assert outlook(client, "PLG-6103")["proposal_the_rules_give"] == "for the production planner, shortages to act on"


def test_orders_take_what_they_need_in_start_order(client):
    row = outlook(client, "PLG-6104")["check_rows"][0]
    assert row["facts"]["held_up"] == ["PRO-7206"] and row["facts"]["earliest_supply"] is None
    assert "PRO-7206 short by 15" in row["sentence"] and "no purchase order is open for it" in row["sentence"]


def test_a_component_with_no_stock_record_cannot_be_told(client):
    assert marks(client, "PLG-6105")["component ITM-2460"] == "cannot tell"
    assert outlook(client, "PLG-6105")["proposal_the_rules_give"] == "for the production planner, cannot tell: records missing"


def test_the_rules_the_purchase_orders_and_a_group_not_held(client):
    assert [r["id"] for r in get(client, "/ks-rules")["items"]] == ["KS-1", "KS-2", "KS-3", "KS-4", "KS-5"]
    assert [p["id"] for p in get(client, "/purchase-orders")["items"] if p["item_id"] == "ITM-2453"] == ["POR-6301"]
    assert get(client, "/planning-groups/PLG-6101")["item_ids"] == ["ITM-2401"]
    missing = get(client, "/planning-groups/PLG-6199/check", 404)
    assert missing["detail"].startswith("No planning group with id PLG-6199.") and "nothing was saved" in missing["detail"]


def test_a_saved_outlook_is_a_draft_and_changes_nothing(client):
    before = get(client, "/planning-groups/PLG-6103/check")
    body = {"rows": [{"point": "component ITM-2455", "what_the_records_show": "short", "mark": "short"}],
            "proposal": "Proposal: for the production planner, shortages to act on."}
    saved = client.post("/erp/planning-groups/PLG-6103/shortage-outlooks", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    after = get(client, "/planning-groups/PLG-6103/check")
    assert after["added_by_the_company"] == before["added_by_the_company"] and after["drafts_on_file"] == {"shortage_outlooks": 1}
    refused = client.post("/erp/planning-groups/PLG-6103/shortage-outlooks", json={**body, "proposal": "expedite it"}, headers=H)
    assert refused.status_code == 422


def test_the_order_after_the_outlook_stays_after_it_when_holidays_fall_in_the_window():
    with client_on("2027-02-26") as c:
        o = outlook(c, "PLG-6101")
        assert o["window_ends"] == "15 Mar 2027" and o["orders_in_the_outlook"] == ["PRO-7201"]
        assert o["proposal_the_rules_give"] == "for the production planner, no shortage in the ten working days"
