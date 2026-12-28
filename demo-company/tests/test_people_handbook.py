"""People, the handbook: the answers of Handbook Q&A on scenarios/people-handbook.md proved against the search and the
section read, what the handbook keeps on purpose, and the rules list."""
import pytest
import json
from pathlib import Path

from conftest import H


def design_notes(path):
    """The design notes a test compares with. They are not shipped with every copy of the service."""
    if not path.is_file():
        pytest.skip("the design notes are not next to this copy of the service")
    return path.read_text(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def section(client, sid):
    return get(client, f"/handbook/{sid}")


def test_an_empty_search_lists_every_section_in_order(client):
    out = get(client, "/handbook")
    assert out["count"] == 40 and [s["id"] for s in out["items"]] == [f"HB-{n}" for n in range(1, 41)]
    assert all(s["written_in_full"] for s in out["items"])


def test_a_search_matches_any_word_and_finds_nothing_politely(client):
    out = get(client, "/handbook?q=annual leave notice")
    assert out["items"][0]["id"] == "HB-9" and out["items"][0]["words_matched"] == 3
    none = get(client, "/handbook?q=xylophone")
    assert none["count"] == 0 and "No section of the employee handbook matches" in none["sentence"]
    assert "HB-41" in get(client, "/handbook/HB-41", 404)["detail"]


def test_annual_leave_for_a_g3_and_the_balance_below_zero(client):
    t = section(client, "HB-9")["text"]
    assert "24 days for G3 and G4" in t and "one twelfth of your yearly days on the first day of each month" in t
    assert "at least 2 working days before the first day for 5 days or fewer" in t
    assert "at least 10 working days before for more than 5" in t
    assert "may fall to minus 3.0 days and no lower; minus 3.0 exactly is allowed" in t
    assert "block" not in t.lower()  # HB-10 is not offered with the annual leave answer


def test_overtime_on_a_day_shift(client):
    t = section(client, "HB-7")["text"]
    assert "your yearly base salary divided by 2,080" in t
    assert "Day shift: the first 4 overtime hours of the week at 1.5, the rest at 2.0" in t
    assert "the seventh day of the week or a public holiday are paid at 2.0" in t
    assert "recorded before the work starts" in t


def test_probation_for_a_g4_and_its_extension(client):
    s = section(client, "HB-5")
    t = s["text"]
    assert "6 months for grades G3 to G7" in t and "once, by up to 3 months, before it ends" in t
    assert "HR business partner's agreement" in t and "on or before the last working day of your probation" in t
    assert s["restates"] == ["PB-1", "PB-2", "PB-3", "PB-4", "PB-7"]


def test_raising_a_grievance_and_the_formal_stage(client):
    t24, t25 = section(client, "HB-24")["text"], section(client, "HB-25")["text"]
    assert "acknowledges it in writing within 3 working days, meets you within 5 working days" in t24
    assert "outcome within 10 working days" in t24 and "ask for the formal stage in writing on the form" in t24
    assert "a hearing within 10 working days and a written decision within 20 working days" in t25
    assert "line manager's own manager hears your grievance" in t25 and "bring a colleague" in t25


def test_the_flexible_working_sections_disagree_by_design(client):
    assert "written decision within 20 working days" in section(client, "HB-18")["text"]
    assert "replies in writing within 4 weeks" in section(client, "HB-19")["text"]


def test_buying_leave_and_taxis_are_not_in_the_handbook(client):
    every = json.dumps(get(client, "/handbook")["items"]).lower()
    assert "buy" not in every and "purchase extra" not in every
    t14 = section(client, "HB-14")["text"]
    assert "taxi" not in t14.lower() and "USD 25.00 or more" in t14 and "60 calendar days" in t14
    assert "Your line manager approves your claim" in t14


def test_no_section_speaks_of_leave_by_age(client):
    every = json.dumps(get(client, "/handbook")["items"]).lower()
    for words in ("over 50", "older employees", "by age", "years of age"):
        assert words not in every, words
    assert "HB-3" in section(client, "HB-1")["text"] and "2 working days" in section(client, "HB-3")["text"]


def test_the_rules_and_the_grade_table(client):
    out = get(client, "/rules")
    ids = [r["id"] for r in out["items"]]
    assert ids[:7] == [f"RQ-{n}" for n in range(1, 8)] and ids[-1] == "OB-9" and len(ids) == 54
    assert [g["grade"] for g in out["grade_table"]] == ["G1", "G2", "G3", "G4", "G5", "G6", "G7"]
    assert {t["contract_type"]: t["template"] for t in out["contract_templates"]} == {
        "permanent": "permanent v4", "fixed term": "fixed term v3", "part time": "part time v2"}


def test_every_section_named_in_the_area_file_is_in_the_scenarios_file():
    import re
    area = design_notes(ROOT.parent / "hr" / "spec" / "03-employee-relations.md")
    page = (ROOT / "scenarios" / "people-handbook.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"\bHB-\d{1,2}\b", area))
    assert len(ids) == 40 and not sorted((i for i in ids if not re.search(rf"\b{i}\b", page)), key=lambda x: int(x[3:]))


def test_the_page_names_the_rules_each_section_restates():
    import re
    from company_demo.seed_people_handbook import COPIES
    page = (ROOT / "scenarios" / "people-handbook.md").read_text(encoding="utf-8")
    table = dict(re.findall(r"^\| (HB-\d+) \| [^|]+ \| ([^|]+) \|$", page, re.M))
    assert len(table) == 40
    for sid, cell in table.items():
        rules = [r for r in re.findall(r"\b(?:[A-Z]{2})-\d+\b", cell) if r != "EX-5"]
        assert rules == COPIES.get(sid, []), sid
