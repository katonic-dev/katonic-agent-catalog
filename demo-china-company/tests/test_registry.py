"""The registry (组织与往来单位): the entities, departments, staff and counterparties every system reads."""
from conftest import H


def test_the_register_holds_the_three_entities_and_the_legal_department(client):
    assert [e["id"] for e in client.get("/registry/entities", headers=H).json()["items"]] == ["LCG-1", "LCG-2", "LCG-3"]
    legal = client.get("/registry/employees", params={"department_id": "LCD-2"}, headers=H).json()["items"]
    assert [(e["id"], e["title"]) for e in legal] == [("LCE-1001", "法务部负责人"), ("LCE-1002", "法务专员"),
                                                      ("LCE-1003", "法务专员")]


def test_every_manager_and_every_head_is_a_person_of_the_register(client):
    people = {e["id"] for e in client.get("/registry/employees", headers=H).json()["items"]}
    for e in client.get("/registry/employees", headers=H).json()["items"]:
        assert e["manager_id"] is None or e["manager_id"] in people
    departments = client.get("/registry/departments", headers=H).json()["items"]
    entities = {e["id"] for e in client.get("/registry/entities", headers=H).json()["items"]}
    for d in departments:
        assert d["head_id"] in people and d["entity_id"] in entities
    ids = {d["id"] for d in departments}
    assert all(e["department_id"] in ids for e in client.get("/registry/employees", headers=H).json()["items"])


def test_an_employee_is_read_with_the_name_of_the_department(client):
    e = client.get("/registry/employees/LCE-1002", headers=H).json()
    assert (e["name"], e["title"], e["department_name"]) == ("林思远", "法务专员", "法务部")


def test_the_counterparties_filter_by_role(client):
    roles = {c["id"]: c["role"] for c in client.get("/registry/counterparties", headers=H).json()["items"]}
    assert roles["LCP-202"] == "客户" and roles["LCP-201"] == "供应商"
    customers = client.get("/registry/counterparties", params={"role": "客户"}, headers=H).json()
    assert {c["id"] for c in customers["items"]} == {"LCP-202", "LCP-205"}
