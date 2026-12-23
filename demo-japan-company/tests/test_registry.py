"""The registry (組織・取引先): the group companies, departments, staff and counterparties every system reads, the rule
that names an approver by level, and the way the company writes a date, a time and a sum."""
from datetime import date

import pytest

from conftest import H, TODAY
from japan_company.seed_common import era_date, fiscal_year, jp_date, jp_fiscal_year, jp_month_day, jp_time, yen
from japan_company.seed_registry import approver_at, build, named

DATA = build(date.fromisoformat(TODAY))


def items(client, path, **params):
    return client.get(f"/registry/{path}", params=params, headers=H).json()["items"]


def test_the_register_holds_the_three_group_companies_and_the_legal_department(client):
    assert [e["id"] for e in items(client, "entities")] == ["MNG-1", "MNG-2", "MNG-3"]
    legal = items(client, "employees", department_id="MND-2")
    assert [(e["id"], e["title"]) for e in legal] == [("MNE-1101", "法務部長"), ("MNE-1102", "法務部 主任"),
                                                      ("MNE-1103", "法務部 担当")]
    assert len(items(client, "employees")) == 31 and len(items(client, "departments")) == 10


def test_every_manager_and_every_head_is_a_person_of_the_register(client):
    people = {e["id"]: e for e in items(client, "employees")}
    for e in people.values():
        assert e["manager_id"] is None or e["manager_id"] in people
        assert e["rank"] in ("役員", "部長", "課長", "一般"), e["id"]
    entities = {e["id"] for e in items(client, "entities")}
    departments = items(client, "departments")
    for d in departments:
        assert d["head_id"] in people and d["entity_id"] in entities
        assert people[d["head_id"]]["department_id"] == d["id"], d["id"]
    ids = {d["id"] for d in departments}
    assert all(e["department_id"] in ids for e in people.values())
    assert [e["id"] for e in people.values() if e["manager_id"] is None] == ["MNE-1000"]


def test_a_name_is_written_without_a_space_and_its_reading_with_one(client):
    for e in items(client, "employees"):
        assert " " not in e["name"] and "\u3000" not in e["name"], e["id"]
        assert len(e["reading"].split(" ")) == 2, e["id"]


def test_an_employee_is_read_with_the_name_of_the_department(client):
    e = client.get("/registry/employees/MNE-1102", headers=H).json()
    assert (e["name"], e["title"], e["department_name"], e["rank"]) == ("小野寺拓海", "法務部 主任", "法務部", "一般")
    assert named(DATA, "MNE-1102") == "小野寺拓海（MNE-1102、法務部 主任）"


def test_the_counterparties_filter_by_role(client):
    roles = {c["id"]: c["role"] for c in items(client, "counterparties")}
    assert roles["MNP-202"] == "得意先" and roles["MNP-201"] == "仕入先" and len(roles) == 12
    customers = items(client, "counterparties", role="得意先")
    assert {c["id"] for c in customers} == {"MNP-202", "MNP-205", "MNP-210", "MNP-211", "MNP-212"}
    none = client.get("/registry/counterparties", params={"role": "外注先"}, headers=H).json()
    assert none["items"] == [] and none["sentence"] == "条件に合う取引先はありません。"


def test_an_id_the_register_does_not_hold_is_answered_in_japanese(client):
    r = client.get("/registry/counterparties/mnp-299", headers=H)
    assert r.status_code == 404
    assert r.json()["detail"] == "MNP-299 という番号の取引先はありません。取引先の番号は MNP- で始まります。何も保存していません。"


@pytest.mark.parametrize("person, level, approver", [
    ("MNE-1103", "課長", "MNE-1101"),      # 法務部 has no 課長: the 部長 approves in its place
    ("MNE-1502", "課長", "MNE-1501"),      # 人事部 the same
    ("MNE-1203", "課長", "MNE-1202"),
    ("MNE-1203", "部長", "MNE-1201"),
    ("MNE-1203", "担当役員", "MNE-1010"),
    ("MNE-1203", "社長", "MNE-1000"),
    ("MNE-1902", "課長", "MNE-1901"),      # a 課長 is not their own approver: the route starts one level higher
    ("MNE-1902", "部長", "MNE-1901"),
    ("MNE-1901", "部長", "MNE-1020"),
    ("MNE-1402", "担当役員", "MNE-1010"),
    ("MNE-1805", "担当役員", "MNE-1020"),
    ("MNE-1010", "担当役員", "MNE-1000"),  # an officer's own approval at that level goes to the president
])
def test_the_approver_of_a_level_is_found_up_the_line(person, level, approver):
    assert approver_at(DATA, person, level)["id"] == approver


def test_a_date_a_time_and_a_sum_are_written_as_the_company_writes_them():
    assert jp_date("2026-11-27") == "2026年11月27日" and jp_date("2027-01-05T09:30") == "2027年1月5日"
    assert jp_time("2026-11-27T14:05") == "2026年11月27日 14:05"
    assert jp_month_day("2026-11-27") == "11月27日"
    assert era_date("2026-11-27") == "令和8年11月27日" and era_date("2019-05-01") == "令和元年5月1日"
    assert fiscal_year("2027-03-31") == 2026 and fiscal_year("2027-04-01") == 2027
    assert jp_fiscal_year("2026-11-27") == "2026年度"
    assert yen(1280000) == "1,280,000円" and yen("3299.5") == "3,300円" and yen(0) == "0円"
