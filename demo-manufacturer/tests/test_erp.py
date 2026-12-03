"""The ERP's master data: every read of scenarios/erp.md proved against the service, and the 404 of an id not held."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/erp{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_two_plants_their_lines_and_work_centres(client):
    body = get(client, "/lines")
    assert [p["id"] for p in body["plants"]] == ["PLT-1", "PLT-2"]
    assert [x["id"] for x in body["items"]] == ["LN-11", "LN-12", "LN-13", "LN-21", "LN-22"]
    assert len(body["work_centres"]) == 8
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
    assert get(client, "/production-orders?plant_id=PLT-2")["count"] == 1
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
