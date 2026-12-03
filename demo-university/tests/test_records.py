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
