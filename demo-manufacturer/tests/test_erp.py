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
