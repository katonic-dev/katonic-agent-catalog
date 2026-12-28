"""The ERP's master data: every read of scenarios/erp.md proved against the service, and the 404 of an id not held."""
from conftest import H

from manufacturer_demo.events import simulate


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_two_plants_their_lines_and_work_centres(client):
    body = get(client, "/lines")
    assert [p["id"] for p in body["plants"]] == ["PLT-1", "PLT-2"]
    assert [x["id"] for x in body["items"]] == ["LN-11", "LN-12", "LN-13", "LN-21", "LN-22"]
    assert len(body["work_centres"]) == 8
    assert body["sentence"] == "2 plants, 5 lines and 8 work centres."
    assert get(client, "/lines?plant_id=PLT-1")["sentence"] == "1 plant, 3 lines and 5 work centres."
    one = get(client, "/lines?plant_id=PLT-2")
    assert [x["id"] for x in one["items"]] == ["LN-21", "LN-22"] and {w["line_id"] for w in one["work_centres"]} == {"LN-21", "LN-22"}


def test_people_by_role_plant_and_skill(client):
    assert [p["id"] for p in get(client, "/people?role=shift supervisor")["items"]] == ["EMP-403", "EMP-404", "EMP-405"]
    assert [p["id"] for p in get(client, "/people?skill=moulding")["items"]] == ["EMP-428", "EMP-429"]
    assert get(client, "/people/EMP-403")["added_by_the_company"]["plant_name"] == "Ostler Lane Works"
    assert get(client, "/people?role=astronaut")["items"] == []


def test_items_suppliers_and_ids_not_held(client):
    assert get(client, "/items/ITM-2201")["name"] == "CP-40 pump housing"
    assert [x["id"] for x in get(client, "/items?kind=finished")["items"]] == ["ITM-1001", "ITM-1002", "ITM-1003"]
    assert get(client, "/suppliers")["count"] == 6 and get(client, "/suppliers/SUP-3103")["name"] == "Harrowgate Seal Works"
    missing = get(client, "/items/ITM-9999", 404)
    assert missing["detail"] == "No item with id ITM-9999. The item master holds no item with that id." and missing["applied"] is False
    get(client, "/people/EMP-999", 404)
    get(client, "/suppliers/SUP-9999", 404)


# ---------------------------------------------------------------- Production Order Readiness Check

def readiness(client, oid):
    return get(client, f"/production-orders/{oid}/check")["added_by_the_company"]


def marks(client, oid):
    return {r["item"]: r["standing"] for r in readiness(client, oid)["check_rows"]}


def test_a_ready_order_with_one_component_exactly_enough(client):
    r = readiness(client, "PRO-7101")
    assert set(marks(client, "PRO-7101").values()) == {"ready"} and len(r["check_rows"]) == 13
    row = next(x for x in r["check_rows"] if x["item"] == "material ITM-2207")
    assert row["facts"] == {"needed": 20, "available": 20} and "exactly the quantity needed" in row["sentence"]
    assert r["proposal_the_rules_give"] == "for the production planner, ready to release" and r["roster_id"] == "ROS-8102"


def test_each_kind_of_not_ready_and_what_cannot_be_told(client):
    assert marks(client, "PRO-7102")["material ITM-2214"] == "short"
    assert marks(client, "PRO-7103")["tooling TL-605"] == "not ready"
    assert marks(client, "PRO-7104")["routing"] == "not ready"
    assert marks(client, "PRO-7105")["labour OP-20"] == "not ready" and marks(client, "PRO-7105")["labour OP-10"] == "ready"
    assert {marks(client, "PRO-7106")[f"labour OP-{n}"] for n in (10, 20, 30)} == {"cannot tell"}
    for oid in ("PRO-7102", "PRO-7103", "PRO-7104", "PRO-7105"):
        assert readiness(client, oid)["proposal_the_rules_give"] == "for the production planner, hold: not ready"
    assert readiness(client, "PRO-7106")["proposal_the_rules_give"] == "for the production planner, cannot tell: records missing"


def test_the_rules_the_orders_and_an_order_not_held(client):
    assert [x["id"] for x in get(client, "/readiness-rules")["items"]] == ["RD-1", "RD-2", "RD-3", "RD-4", "RD-5"]
    assert get(client, "/production-orders?plant_id=PLT-2")["count"] == 9
    assert get(client, "/production-orders/PRO-7101")["drafts_on_file"] == {"readiness_checks": 0}
    detail = get(client, "/production-orders/PRO-7199/check", 404)["detail"]
    assert detail == ("No production order with id PRO-7199. The ERP holds no production order with that id. Nothing else "
                      "was looked up and nothing was saved.")


def test_a_save_is_a_draft_that_changes_nothing_else(client):
    before = get(client, "/production-orders/PRO-7102")
    body = {"rows": [{"point": "material ITM-2214", "what_the_records_show": "short by 4", "rule": "RD-1", "source": "STK-2214",
                      "mark": "Short"}], "proposal": "Proposal: for the production planner, hold: not ready.", "drafted_by": "t"}
    r = client.post("/erp/production-orders/PRO-7102/readiness-checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1 and r.json()["draft"]["rows"][0]["mark"] == "short"
    after = get(client, "/production-orders/PRO-7102")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/production-orders/PRO-7102/readiness-checks")["count"] == 1
    bad = client.post("/erp/production-orders/PRO-7102/readiness-checks", json={**body, "proposal": "release it"}, headers=H)
    assert bad.status_code == 422 and get(client, "/production-orders/PRO-7102/readiness-checks")["count"] == 1


def test_an_order_that_arrives(client):
    made = client.post("/admin/simulate/order-planned", headers=H).json()
    assert made["item_id"] == "PRO-7170" and "PRO-7170" in made["message"]
    assert readiness(client, "PRO-7170")["proposal_the_rules_give"] == "for the production planner, ready to release"


# ---------------------------------------------------------------- Bill of Materials Change Review

def change(client, eid):
    return get(client, f"/engineering-changes/{eid}/check")["added_by_the_company"]


def test_a_change_read_against_the_orders_the_stock_and_the_purchase_orders(client):
    m = {r["item"]: r["standing"] for r in change(client, "ECN-6101")["check_rows"]}
    assert m == {"change line 1": "recorded", "order PRO-7110": "in progress", "order PRO-7105": "not affected",
                 "order PRO-7101": "not affected", "order PRO-7106": "affected", "stock ITM-2207": "stock left",
                 "purchase order POR-6201": "affected"}
    assert [change(client, e)["proposal_the_rules_give"] for e in ("ECN-6101", "ECN-6102", "ECN-6103", "ECN-6104", "ECN-6105")] == [
        "for the change board, orders and stock affected to decide", "for the change board, no open order or stock affected",
        "for the change board, orders and stock affected to decide", "for the change board, orders and stock affected to decide",
        "for the change board, cannot tell: effectivity missing"]
    assert {r["standing"] for r in change(client, "ECN-6105")["check_rows"] if r["item"].startswith("order ")} == {"cannot tell"}
    assert change(client, "ECN-6102")["check_rows"][1]["sentence"] == "No open production order of ITM-2203."


def test_a_change_not_held_and_a_review_that_touches_nothing(client):
    assert get(client, "/engineering-changes/ECN-6199/check", 404)["detail"].startswith("No engineering change with id ECN-6199.")
    assert [x["id"] for x in get(client, "/bc-rules")["items"]] == [f"BC-{n}" for n in range(1, 7)]
    before = (get(client, "/engineering-changes/ECN-6101")["status"], get(client, "/purchase-orders"))
    r = client.post("/erp/engineering-changes/ECN-6101/reviews", headers=H, json={
        "rows": [{"point": "change line 1", "what_the_records_show": "x", "mark": "recorded"}],
        "proposal": "for the change board, orders and stock affected to decide"})
    assert r.status_code == 200 and (get(client, "/engineering-changes/ECN-6101")["status"], get(client, "/purchase-orders")) == before
    made = client.post("/admin/simulate/engineering-change-raised", headers=H).json()
    assert made["item_id"] == "ECN-6170" and change(client, "ECN-6170")["check_rows"][0]["standing"] == "recorded"


# ---------------------------------------------------------------- Arrivals and lists

def test_an_arriving_order_never_replaces_a_held_one(client, store):
    held = {x["id"]: x for x in get(client, "/production-orders")["items"]}
    made = [simulate(store, "order-planned")["item_id"] for _ in range(120)]
    made += [simulate(store, "production-order-completed")["item_id"] for _ in range(3)]
    assert made[:2] == ["PRO-7170", "PRO-7171"] and len(set(made)) == 123
    assert not set(made) & (set(held) | {"PRO-7199", "PRO-7299"})
    after = {x["id"]: x for x in get(client, "/production-orders")["items"]}
    assert {k: after[k] for k in held} == held


def test_the_list_of_orders_holds_no_saved_draft_and_takes_the_status_the_records_use(client):
    body = {"rows": [{"point": "labour", "what_the_records_show": "within", "mark": "within"}],
            "proposal": "for the production manager, ready to close within tolerance"}
    before = get(client, "/production-orders")
    r = client.post("/erp/completed-orders/PRO-7231/completion-variances", headers=H, json=body)
    assert r.status_code == 200, r.text
    assert get(client, "/production-orders") == before
    assert "PRO-7231" in [x["id"] for x in get(client, "/production-orders?status=completed")["items"]]
    described = client.get("/erp/openapi.json").json()["paths"]["/production-orders"]["get"]["description"]
    for status in {x["status"] for x in before["items"]}:
        assert status in described.split("status (")[1].split(")")[0].split(", "), status
