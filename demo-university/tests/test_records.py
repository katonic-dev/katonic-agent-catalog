"""The student records system: the register, held to SCENARIOS.md."""
from pathlib import Path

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


def test_reading_a_month_or_its_drafts_changes_nothing(client):
    assert month(client, "2026-11")
    assert client.get("/records/attendance/2026-10/reviews", headers=H).status_code == 200
    assert client.get("/admin/changes", headers=H).json()["changed"] is False


def test_a_month_not_held_is_a_404_that_names_the_months_held(client):
    r = client.get("/records/attendance/2026-12/review", headers=H)
    assert r.status_code == 404 and "2026-09, 2026-10, 2026-11" in r.json()["detail"]


def exr(client, ident):
    return client.get(f"/records/extensions/requests/{ident}/review", headers=H).json()["added_by_the_university"]


def test_the_extension_rules_and_the_assessments(client):
    body = client.get("/records/extensions/rules", headers=H).json()
    assert body["count"] == 6 and len(body["assessments"]) == 5 and body["evidence"]["illness"] == "a medical note"


def test_exr_5401_the_deadline_day_and_exactly_seven_days(client):
    w = exr(client, "EXR-5401")
    assert set(w["standing_by_item"].values()) == {"met"}
    assert "the deadline day of ASM-71 itself" in w["measures"][0]["sentence"]
    assert "exactly the most of 7 days" in w["measures"][2]["sentence"]


def test_exr_5402_to_5405_one_exception_each(client):
    assert exr(client, "EXR-5402")["standing_by_item"]["EX-3"] == "not met"
    assert exr(client, "EXR-5403")["standing_by_item"]["EX-5"] == "missing"
    assert exr(client, "EXR-5404")["standing_by_item"]["EX-2"] == "not met"
    w = exr(client, "EXR-5405")["standing_by_item"]
    assert w["EX-4"] == "rules silent" and w["EX-5"] == "does not apply"


def test_a_request_made_the_day_after_the_deadline_is_late(client, store):
    from datetime import date, timedelta
    r = store.data["rc_extension_requests"]["EXR-5401"]
    r["made_at"] = (date(2026, 11, 30) + timedelta(days=1)).isoformat() + "T09:40:00"
    w = exr(client, "EXR-5401")
    assert w["standing_by_item"]["EX-1"] == "not met" and "1 day after the deadline" in w["measures"][0]["sentence"]


def test_an_extension_request_not_held_is_a_404(client):
    r = client.get("/records/extensions/requests/EXR-5499/review", headers=H)
    assert r.status_code == 404 and "No extension request with id EXR-5499." in r.json()["detail"]


def aic(client, ident):
    return client.get(f"/records/integrity/cases/{ident}/file", headers=H).json()["added_by_the_university"]


def test_the_integrity_procedure(client):
    assert client.get("/records/integrity/steps", headers=H).json()["count"] == 7


def test_aic_5501_every_step_in_order_with_two_on_the_limit(client):
    w = aic(client, "AIC-5501")
    assert set(w["standing_by_item"].values()) == {"in order", "does not apply"}
    assert "the 10th working day" in w["measures"][0]["sentence"] and "the last day" in w["measures"][3]["sentence"]


def test_aic_5502_to_5505_one_exception_each(client):
    assert aic(client, "AIC-5502")["standing_by_item"]["AI-1"] == "not in order"
    assert aic(client, "AIC-5503")["standing_by_item"]["AI-4"] == "outstanding"
    assert aic(client, "AIC-5504")["standing_by_item"]["AI-5"] == "not in order"
    assert aic(client, "AIC-5505")["standing_by_item"]["AI-7"] == "rules silent"


def test_no_integrity_sentence_says_what_a_student_did(client):
    for ident in ("AIC-5501", "AIC-5502", "AIC-5503", "AIC-5504", "AIC-5505"):
        text = str(aic(client, ident)).lower()
        assert not any(w in text for w in ("cheat", "plagiari", "guilty", "penalty"))


def test_an_integrity_case_not_held_is_a_404(client):
    r = client.get("/records/integrity/cases/AIC-5599/file", headers=H)
    assert r.status_code == 404 and "No academic integrity case with id AIC-5599." in r.json()["detail"]


def cev(client, ident):
    return client.get(f"/records/evaluations/{ident}/review", headers=H).json()


def test_cev_5801_reported_with_five_comments_to_theme(client):
    w = cev(client, "CEV-5801")["added_by_the_university"]
    assert set(w["standing_by_item"].values()) == {"reported", "does not apply"}
    assert [c["id"] for c in w["comments_to_theme"]] == ["CMT-58011", "CMT-58012", "CMT-58013", "CMT-58014", "CMT-58015"]
    assert [t["id"] for t in w["themes"]] == ["ET-1", "ET-2", "ET-3", "ET-4", "ET-5", "ET-6"]


def test_a_share_of_exactly_a_half_per_cent_is_rounded_up(client):
    said = cev(client, "CEV-5801")["added_by_the_university"]["measures"][2]["sentence"]
    assert "mean 3.9 of 5 and 63% agree" in said and "62%" not in said and "69% agree" in said


def test_a_mean_of_exactly_a_half_is_rounded_up(client, store):
    e = store.data["rc_evaluations"]["CEV-5801"]
    on_time = [r for r in e["responses"] if r["received_on"] <= e["survey_closed_on"]]
    e["responses"] = on_time[:8]
    for r, score in zip(e["responses"], (3, 3, 3, 3, 3, 3, 4, 4)):  # 26 over 8 is 3.25
        r["scores"] = [score] * 4
    ce3 = cev(client, "CEV-5801")["added_by_the_university"]["measures"][2]
    assert "mean 3.3 of 5 and 25% agree" in ce3["sentence"] and "3.2" not in ce3["sentence"]
    assert set(ce3["facts"]["means"].values()) == {3.3}


def test_cev_5803_gives_out_no_score_and_cev_5801_does(client):
    held = cev(client, "CEV-5803")["responses"]
    assert len(held) == 4 and all(r["received_on"] and r["scores"] == "(not shown: see CE-1)" for r in held)
    assert all(len(r["scores"]) == 4 for r in cev(client, "CEV-5801")["responses"])


def test_cev_5802_to_5805_one_exception_each(client):
    assert cev(client, "CEV-5802")["added_by_the_university"]["standing_by_item"]["CE-2"] == "read with care"
    w = cev(client, "CEV-5803")["added_by_the_university"]
    assert w["standing_by_item"]["CE-1"] == "withheld" and w["comments_to_theme"] == []
    body = cev(client, "CEV-5804")
    w = body["added_by_the_university"]
    assert w["standing_by_item"]["CE-4"] == "to the quality officer" and w["comments_to_the_quality_officer"] == ["CMT-58042"]
    assert "CMT-58042" not in [c["id"] for c in w["comments_to_theme"]] and "emails" not in str(body)
    assert cev(client, "CEV-5805")["added_by_the_university"]["standing_by_item"]["CE-5"] == "rules silent"


def test_cev_exactly_5_responses_and_exactly_20_percent_are_reported(client, store):
    e = store.data["rc_evaluations"]["CEV-5803"]
    e["responses"].append(dict(e["responses"][0]))
    e["enrolled"] = 25
    w = cev(client, "CEV-5803")["added_by_the_university"]
    assert w["standing_by_item"]["CE-1"] == "reported" and w["standing_by_item"]["CE-2"] == "reported"
    assert "exactly 20%" in w["measures"][1]["sentence"]


def test_a_course_evaluation_not_held_is_a_404(client):
    r = client.get("/records/evaluations/CEV-5899/review", headers=H)
    assert r.status_code == 404 and "No course evaluation with id CEV-5899." in r.json()["detail"]


def test_a_blank_author_is_agent_and_a_blank_row_is_refused(client):
    path = "/records/attendance/2026-09/reviews"
    row = {"item": " STU-24001 ", "what_the_records_show": "clear", "source": "-", "mark": "clear"}
    body = {"rows": [row], "proposal": "for the student attendance officer, no threshold reached", "drafted_by": "  "}
    draft = client.post(path, json=body, headers=H).json()["draft"]
    assert draft["drafted_by"] == "agent" and draft["rows"][0]["item"] == "STU-24001"
    for field in ("item", "what_the_records_show"):
        assert client.post(path, json={**body, "rows": [{**row, field: "  "}]}, headers=H).status_code == 422, field
    assert client.get(path, headers=H).json()["count"] == 1


def test_the_scenarios_page_gives_the_number_of_students_held(client):
    page = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    assert client.get("/records/students", headers=H).json()["count"] == 26 and "the twenty-six students" in page
