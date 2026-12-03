"""The student records system: the register, held to SCENARIOS.md."""
from conftest import H


def test_a_student_is_read_with_age_programme_and_tutor(client):
    body = client.get("/records/students/STU-24001", headers=H).json()
    assert body["name"] == "Aled Brightwater" and body["mode"] == "full-time" and body["fee_status"] == "home"
    added = body["added_by_the_university"]
    assert added["programme"]["name"] == "BEng Civil Engineering" and added["personal_tutor"]["name"] == "Dr Annika Sollis"


def test_an_age_is_in_whole_years_on_the_university_date(client):
    assert client.get("/records/students/STU-24015", headers=H).json()["added_by_the_university"]["age_in_whole_years"] == 17


def test_a_student_the_register_does_not_hold_is_404_with_the_id(client):
    r = client.get("/records/students/STU-29999", headers=H)
    assert r.status_code == 404
    assert r.json()["detail"] == "No student with id STU-29999. The register holds no student with that id. Nothing else was looked up."


def test_the_register_lists_and_filters(client):
    assert client.get("/records/students", params={"programme_id": "PRG-22"}, headers=H).json()["count"] == 5
    assert client.get("/records/students", params={"q": "Morrow"}, headers=H).json()["items"][0]["id"] == "STU-24015"
    nothing = client.get("/records/students", params={"q": "nobody"}, headers=H).json()
    assert nothing["count"] == 0 and "holds no student" in nothing["sentence"]
    assert client.get("/records/staff", params={"role": "safeguarding lead"}, headers=H).json()["items"][0]["id"] == "STF-412"
    progs = client.get("/records/programmes", headers=H).json()
    assert progs["count"] == 7 and len(progs["courses"]) == 12 and len(progs["schools"]) == 4
    assert client.get("/records/staff/STF-406", headers=H).json()["added_by_the_university"]["school"] == "a central office"
    assert client.get("/records/staff/STF-999", headers=H).status_code == 404


def month(client, period):
    return client.get(f"/records/attendance/{period}/review", headers=H).json()["added_by_the_university"]


def test_the_attendance_rules_and_the_months_held(client):
    body = client.get("/records/attendance/rules", headers=H).json()
    assert body["count"] == 5 and body["months"] == ["2026-09", "2026-10", "2026-11"]


def test_2026_09_exactly_80_is_clear(client):
    w = month(client, "2026-09")
    assert w["standing_by_item"]["STU-24002"] == "clear" and w["standing_by_item"]["STU-24012"] == "not monitored"
    assert "80.0%, exactly 80%" in w["measures"][1]["sentence"]
    assert set(w["standing_by_item"].values()) == {"clear", "not monitored"}


def test_2026_10_both_thresholds_and_exactly_60(client):
    w = month(client, "2026-10")["standing_by_item"]
    assert (w["STU-24001"], w["STU-24002"], w["STU-24003"], w["STU-24011"]) == (
        "first threshold", "second threshold", "first threshold", "clear")


def test_2026_11_registers_missing_and_exactly_a_quarter(client):
    w = month(client, "2026-11")
    assert w["standing_by_item"]["STU-24002"] == "cannot tell" and w["standing_by_item"]["STU-24011"] == "clear"
    assert "exactly a quarter, which can still be told" in [m for m in w["measures"] if m["item"] == "STU-24011"][0]["sentence"]
    assert "80.0%, exactly 80%" in [m for m in w["measures"] if m["item"] == "STU-24003"][0]["sentence"]


def test_a_month_not_held_is_a_404_that_names_the_months_held(client):
    r = client.get("/records/attendance/2026-12/review", headers=H)
    assert r.status_code == 404 and "2026-09, 2026-10, 2026-11" in r.json()["detail"]
