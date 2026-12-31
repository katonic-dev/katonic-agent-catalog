"""The registry (السجل الموحد للمجموعة): the group companies, departments, staff and counterparties every system reads,
the rule that names an approver by level, and the way the company writes a date, a time, a sum and a count, and counts
working days and months."""
import re
from datetime import date

import pytest

from conftest import H, TODAY
from saudi_company.seed_common import (add_months, ar_date, ar_time, counted, d_ago, d_ahead, days_between, is_working_day,
                                       riyals, w_ago)
from saudi_company.seed_registry import approver_of, build, level_of, named
from saudi_company.systems.text_shared import clean_choice, joined

TODAY_D = date.fromisoformat(TODAY)
DATA = build(TODAY_D)


def items(client, path, **params):
    return client.get(f"/registry/{path}", params=params, headers=H).json()["items"]


def test_the_register_holds_the_four_companies_with_their_staff_and_the_legal_department(client):
    entities = items(client, "entities")
    assert [e["id"] for e in entities] == ["GMC-1", "GMC-2", "GMC-3", "GMC-4"]
    assert [e["staff_count"] for e in entities] == [130, 620, 820, 230]
    assert entities[1]["name"] == "مصنع غيمران لأجهزة التكييف" and entities[1]["city"] == "الدمام"
    legal = items(client, "employees", department_id="GMD-2")
    assert [(e["id"], e["title"]) for e in legal] == [("GME-1101", "مديرة الإدارة القانونية"), ("GME-1102", "أخصائي عقود"),
                                                      ("GME-1103", "أخصائية عقود")]
    assert len(items(client, "employees")) == 39 and len(items(client, "departments")) == 12


def test_every_manager_and_every_head_is_a_person_of_the_register(client):
    people = {e["id"]: e for e in items(client, "employees")}
    levels = ("موظف", "رئيس قسم", "مدير إدارة", "تنفيذي")
    for e in people.values():
        assert e["manager_id"] is None or e["manager_id"] in people
        assert e["level"] in levels, e["id"]
        if e["manager_id"] and e["level"] != "تنفيذي":
            assert levels.index(people[e["manager_id"]]["level"]) > levels.index(e["level"]), e["id"]
    entities = {e["id"] for e in items(client, "entities")}
    departments = items(client, "departments")
    for d in departments:
        assert d["head_id"] in people and d["entity_id"] in entities
        assert people[d["head_id"]]["department_id"] == d["id"], d["id"]
    ids = {d["id"] for d in departments}
    assert all(e["department_id"] in ids for e in people.values())
    assert [e["id"] for e in people.values() if e["manager_id"] is None] == ["GME-1000"]


def test_the_names_of_the_register_carry_no_diacritic(client):
    for path in ("entities", "departments", "employees", "counterparties"):
        for item in items(client, path):
            assert not re.search("[\u064b-\u0652\u0640]", item["name"]), item["id"]


def test_an_employee_is_read_with_the_name_of_the_department(client):
    e = client.get("/registry/employees/GME-1102", headers=H).json()
    assert (e["name"], e["title"], e["department_name"], e["level"]) == ("عبدالرحمن السدراوي", "أخصائي عقود", "الإدارة القانونية", "موظف")
    assert e["joined_on"] == d_ago(TODAY_D, 1500) and level_of(DATA, "GME-1102") == "موظف"
    assert named(DATA, "GME-1102") == "عبدالرحمن السدراوي (GME-1102، أخصائي عقود)"


def test_the_counterparties_filter_by_role(client):
    roles = {c["id"]: c["role"] for c in items(client, "counterparties")}
    assert roles["GMP-201"] == "مورد" and roles["GMP-205"] == "عميل" and roles["GMP-221"] == "جهة طارحة" and len(roles) == 16
    assert {c["id"] for c in items(client, "counterparties", role="عميل")} == {"GMP-205", "GMP-206", "GMP-210", "GMP-211", "GMP-213"}
    buyers = items(client, "counterparties", role="جهة طارحة")
    assert len(buyers) == 3 and all(c["name"].endswith("(جهة حكومية، محاكاة)") for c in buyers)
    none = client.get("/registry/counterparties", params={"role": "وسيط"}, headers=H).json()
    assert none["items"] == [] and none["sentence"] == "لا توجد جهة مطابقة."


@pytest.mark.parametrize("path, detail", [
    ("counterparties/gmp-299", "لا توجد جهة متعاملة برقم GMP-299. الجهة المتعاملة غير مسجلة في السجل الموحد للمجموعة. "
                               "لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء."),
    ("employees/GME-9999", "لا يوجد موظف برقم GME-9999. الموظف غير مسجل في السجل الموحد للمجموعة. "
                           "لم تجر قراءة أي سجل آخر، ولم يجر حفظ أي شيء."),
])
def test_an_id_the_register_does_not_hold_is_answered_in_arabic(client, path, detail):
    r = client.get(f"/registry/{path}", headers=H)
    assert r.status_code == 404 and r.json()["detail"] == detail


@pytest.mark.parametrize("person, level, approver", [
    ("GME-1203", "رئيس القسم", "GME-1202"),
    ("GME-1203", "مدير الإدارة", "GME-1201"),
    ("GME-1502", "رئيس القسم", "GME-1501"),   # تقنية المعلومات has no رئيس قسم: the next person above approves
    ("GME-1403", "رئيس قسم", "GME-1401"),     # المنافسات the same
    ("GME-1602", "رئيس قسم", "GME-1601"),     # الموارد البشرية the same
    ("GME-1702", "رئيس القسم", "GME-1701"),   # nobody approves their own: the walk starts at the manager
    ("GME-1801", "مدير الإدارة", "GME-1020"),
    ("GME-1801", "رئيس القسم", "GME-1020"),
    ("GME-2004", "تنفيذي", "GME-1020"),
    ("GME-1203", "المدير المالي", "GME-1201"),
    ("GME-1201", "المدير المالي", "GME-1000"),
    ("GME-1804", "الرئيس التنفيذي", "GME-1000"),
])
def test_the_approver_of_a_level_is_found_up_the_line(person, level, approver):
    assert approver_of(DATA, person, level)["id"] == approver


def test_no_one_approves_for_the_chief_executive_or_for_a_person_the_register_does_not_hold():
    assert approver_of(DATA, "GME-1000", "تنفيذي") is None and approver_of(DATA, "GME-9999", "مدير إدارة") is None


# ---------------------------------------------------------------- how the company writes and counts

# Every row of the company's own table of number and noun.
@pytest.mark.parametrize("n, day, month, year", [
    (1, "يوم واحد", "شهر واحد", "سنة واحدة"),
    (2, "يومان", "شهران", "سنتان"),
    (3, "3 أيام", "3 أشهر", "3 سنوات"),
    (10, "10 أيام", "10 أشهر", "10 سنوات"),
    (11, "11 يومًا", "11 شهرًا", "11 سنة"),
    (99, "99 يومًا", "99 شهرًا", "99 سنة"),
    (100, "100 يوم", "100 شهر", "100 سنة"),
    (200, "200 يوم", "200 شهر", "200 سنة"),
    (300, "300 يوم", "300 شهر", "300 سنة"),
    (101, "101 يوم", "101 شهر", "101 سنة"),
    (102, "102 يوم", "102 شهر", "102 سنة"),
    (105, "105 أيام", "105 أشهر", "105 سنوات"),
    (113, "113 يومًا", "113 شهرًا", "113 سنة"),
])
def test_a_number_and_its_noun_agree(n, day, month, year):
    assert (counted(n, "يوم"), counted(n, "شهر"), counted(n, "سنة")) == (day, month, year)


def test_two_after_a_preposition_and_working_days():
    assert [counted(2, noun, after_preposition=True) for noun in ("يوم", "شهر", "سنة")] == ["يومين", "شهرين", "سنتين"]
    assert counted(3, "يوم", after_preposition=True) == "3 أيام"
    assert [counted(n, "يوم عمل") for n in (1, 2, 3, 11)] == ["يوم عمل واحد", "يوما عمل", "3 أيام عمل", "11 يوم عمل"]
    assert counted(2, "يوم عمل", after_preposition=True) == "يومي عمل"


def test_a_date_a_time_and_a_sum_are_written_as_the_company_writes_them():
    assert ar_date("2026-11-27") == "27 نوفمبر 2026" and ar_date("2027-01-05T09:30") == "5 يناير 2027"
    assert ar_time("2026-11-29T10:20") == "29 نوفمبر 2026 الساعة 10:20"
    assert riyals(12500) == "12,500 ريال" and riyals("1196.5") == "1,196.50 ريال" and riyals(0) == "0 ريال"
    assert riyals(1196, halalas=True) == "1,196.00 ريال" and riyals("0.005") == "0.01 ريال"
    assert joined([]) == "لا يوجد" and joined(["أ"]) == "أ" and joined(["أ", "ب"]) == "أ وب" and joined("أبج") == "أ، وب، وج"
    assert clean_choice("الاقتراح: رفع  إلى المدير.", ("رفع إلى المدير",)) == "رفع إلى المدير"


# The days of the company's calendar at the company date 30 November 2026, a Monday.
@pytest.mark.parametrize("n, day", [(1, "2026-11-29"), (2, "2026-11-26"), (3, "2026-11-25"), (4, "2026-11-24"),
                                    (6, "2026-11-22"), (7, "2026-11-19")])
def test_a_working_day_back_leaves_out_friday_and_saturday(n, day):
    assert w_ago(TODAY_D, n) == day and is_working_day(day)


def test_the_working_day_before_a_day_off_and_a_count_from_zero():
    assert w_ago(date(2026, 11, 28), 1) == "2026-11-26" and w_ago(date(2026, 11, 29), 1) == "2026-11-26"
    assert not is_working_day("2026-11-27") and not is_working_day("2026-11-28T09:00")
    with pytest.raises(ValueError):
        w_ago(TODAY_D, 0)


def test_dates_and_months_are_counted():
    assert d_ago(TODAY_D, 12) == "2026-11-18" and d_ahead(TODAY_D, 30) == "2026-12-30"
    assert days_between("2026-11-18", "2026-11-30") == 12
    assert add_months("2026-11-30", 3) == "2027-02-28" and add_months("2024-02-29", 12) == "2025-02-28"
    assert add_months("2026-11-30", -24) == "2024-11-30" and add_months("2026-12-15", 1) == "2027-01-15"
