"""The registry (組織與往來單位): the entities, departments, staff and counterparties every system reads."""
from conftest import H


def test_the_register_holds_the_three_entities_and_the_legal_department(client):
    assert [e["id"] for e in client.get("/registry/entities", headers=H).json()["items"]] == ["RNB-1", "RNB-2", "RNB-3"]
    legal = client.get("/registry/employees", params={"department_id": "RND-2"}, headers=H).json()["items"]
    assert [(e["id"], e["title"]) for e in legal] == [("RNE-1001", "法務部主管"), ("RNE-1002", "法務專員"),
                                                      ("RNE-1003", "法務專員")]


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
    e = client.get("/registry/employees/RNE-1002", headers=H).json()
    assert (e["name"], e["title"], e["department_name"]) == ("林冠廷", "法務專員", "法務部")


def test_the_counterparties_filter_by_role(client):
    roles = {c["id"]: c["role"] for c in client.get("/registry/counterparties", headers=H).json()["items"]}
    assert roles["RNP-202"] == "客戶" and roles["RNP-201"] == "供應商"
    customers = client.get("/registry/counterparties", params={"role": "客戶"}, headers=H).json()
    assert {c["id"] for c in customers["items"]} == {"RNP-202", "RNP-205"}


def test_the_descriptions_write_purchasing_as_the_company_does(client):
    text = client.get("/registry/openapi.json").text
    assert "采購" not in text and text.count("採購或銷售往來的單位") == 2
