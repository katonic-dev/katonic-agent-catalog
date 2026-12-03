"""People, mandatory training: every right answer of Training Compliance Check on scenarios/people-training.md proved
against the service, the rules that must not fire, the reads by month and by employee, the stops and the drafts."""
from conftest import H


def get(client, path, params=None, status=200):
    r = client.get(f"/people{path}", headers=H, params=params or {})
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def rows(out):
    return [(r["item"].split()[0], r["rule"], r["standing"]) for r in out["added_by_the_company"]["rows"]]


def test_an_empty_month_reads_the_month_after_the_companys_month(client):
    out = get(client, "/training-compliance")
    assert out["month"] == "2026-12" and out["month_first_day"] == "2026-12-01" and out["month_last_day"] == "2026-12-31"
    assert "the month after the company's month" in out["month_read"] and out["count"] == 11
    assert get(client, "/training-compliance", {"month": "Dec 2026"})["added_by_the_company"] == out["added_by_the_company"]
    assert get(client, "/training-compliance", {"month": "2026-12-14"})["month"] == "2026-12"


def test_dec_2026_every_kind_of_row(client):
    a = get(client, "/training-compliance", {"month": "Dec 2026"})["added_by_the_company"]
    assert rows({"added_by_the_company": a}) == [
        ("TRR-5701", "TC-2", "overdue"), ("TRR-5702", "TC-3", "due this month"), ("TRR-5703", "TC-3", "due this month"),
        ("TRR-5705", "TC-2", "overdue"), ("TRR-5705", "personal data", "personal data point"),
        ("TRR-5708", "TC-4", "cannot tell"), ("TRR-5709", "TC-4", "cannot tell")]
    assert a["summary"] == ("2 overdue, 2 due this month, 2 that cannot be told and 1 note withheld, across 11 records of 6 "
                            "employees; taking no row: TRR-5704, TRR-5706, TRR-5707, TRR-5710 and TRR-5711.")
    assert a["records_taking_no_row"] == ["TRR-5704", "TRR-5706", "TRR-5707", "TRR-5710", "TRR-5711"]
    assert a["proposal_the_rules_give"] == "for the line managers, overdue training to book now"
    by = {r["item"].split()[0] + r["rule"]: r for r in a["rows"]}
    assert by["TRR-5701TC-2"]["facts"]["due_date"] == "2026-11-15" and "booked for 8 Dec 2026, not yet completed" in by["TRR-5701TC-2"]["sentence"]
    # must not fire: due on the month's first day is due, not overdue
    assert by["TRR-5702TC-3"]["facts"]["due_date"] == "2026-12-01" and "not overdue" in by["TRR-5702TC-3"]["sentence"]
    # must not fire: due on the company date itself is before the month's first day, so overdue
    assert by["TRR-5705TC-2"]["facts"]["due_date"] == "2026-11-30"


def test_a_course_renewed_before_its_due_date_takes_no_row(client):
    out = get(client, "/training-compliance", {"employee_id": "EMP-3037"})
    assert [r["id"] for r in out["records"]] == ["TRR-5705", "TRR-5706"]
    assert out["records"][1]["completions"] == ["2025-10-10", "2026-11-25"]
    assert out["added_by_the_company"]["records_taking_no_row"] == ["TRR-5706"]


def test_one_employee_at_a_time(client):
    clean = get(client, "/training-compliance", {"employee_id": "EMP-3019"})["added_by_the_company"]
    assert rows({"added_by_the_company": clean}) == [("TRR-5710", "-", "none due")]
    assert clean["rows"][0]["item"] == "TRR-5710 and TRR-5711 Rhian Polgrean (EMP-3019)"
    assert clean["proposal_the_rules_give"] == "for the line managers, nothing overdue or due this month"
    due = get(client, "/training-compliance", {"employee_id": "EMP-3035"})["added_by_the_company"]
    assert rows({"added_by_the_company": due}) == [("TRR-5703", "TC-3", "due this month")]
    assert due["proposal_the_rules_give"] == "for the line managers, training falling due this month to book"
    silent = get(client, "/training-compliance", {"employee_id": "EMP-3047"})["added_by_the_company"]
    assert rows({"added_by_the_company": silent}) == [("TRR-5708", "TC-4", "cannot tell")]
    assert silent["proposal_the_rules_give"] == "for the HR officer, training records to complete"


def test_nov_2026_is_read_as_at_its_own_first_day(client):
    a = get(client, "/training-compliance", {"month": "Nov 2026"})["added_by_the_company"]
    assert ("TRR-5701", "TC-3", "due this month") in rows({"added_by_the_company": a})
    assert a["proposal_the_rules_give"] == "for the HR officer, training records to complete"


def test_the_stops(client):
    ahead = get(client, "/training-compliance", {"month": "Mar 2027"})
    assert ahead["records"] == [] and ahead["sentence"] == ("The people system checks a month up to the month after the "
                                                            "company's month, Dec 2026; Mar 2027 is further ahead. Nothing "
                                                            "was checked or saved.")
    none = get(client, "/training-compliance", {"employee_id": "EMP-3060"})
    assert none["records"] == [] and "no mandatory training record for Aurelio Banfield (EMP-3060)" in none["sentence"]
    gone = get(client, "/training-compliance", {"employee_id": "EMP-4299"}, status=404)
    assert "EMP-4299" in gone["detail"] and "nothing was saved" in gone["detail"]
    assert "cannot be read as a month" in get(client, "/training-compliance", {"month": "soon"}, status=422)["detail"]


def test_notes_never_leave_the_system(client):
    out = get(client, "/training-compliance")
    assert all("notes" not in r for r in out["records"])
    assert [r["notes_withheld"] for r in out["records"] if r["id"] == "TRR-5705"] == [1]


def test_a_draft_is_saved_with_a_version_and_listed_for_its_month_and_scope(client):
    body = {"month": "Dec 2026", "employee_id": "EMP-3035",
            "rows": [{"record": "TRR-5703 Hamish Corrigall (EMP-3035)", "what_the_records_show": "Due 20 Dec 2026.",
                      "rule": "TC-3", "mark": "due this month"}],
            "proposal": "Proposal: for the line managers, training falling due this month to book.", "drafted_by": "a test"}
    first = post(client, "/training-compliance/reviews", body)
    assert first["applied"] is True and first["draft"]["version"] == 1 and first["month"] == "2026-12"
    assert first["draft"]["proposal"] == "for the line managers, training falling due this month to book"
    assert post(client, "/training-compliance/reviews", body)["draft"]["version"] == 2
    listed = get(client, "/training-compliance/reviews", {"employee_id": "EMP-3035"})
    assert listed["count"] == 2 and get(client, "/training-compliance/reviews")["count"] == 0
    assert get(client, "/training-compliance")["drafts_on_file"] == {"training_compliance_reviews": 0}
    assert get(client, "/training-compliance", {"employee_id": "EMP-3035"})["drafts_on_file"] == {"training_compliance_reviews": 2}


def test_a_save_is_refused_for_a_month_too_far_ahead_a_wrong_mark_or_no_row(client):
    row = {"record": "TRR-5703", "what_the_records_show": "x", "rule": "TC-3", "mark": "due this month"}
    said = post(client, "/training-compliance/reviews", {"month": "Mar 2027", "rows": [row],
                                                        "proposal": "for the line managers, training falling due this month to book"}, 409)
    assert "further ahead" in said["detail"]
    post(client, "/training-compliance/reviews", {"rows": [{**row, "mark": "booked"}],
                                                 "proposal": "for the line managers, training falling due this month to book"}, 422)
    post(client, "/training-compliance/reviews", {"rows": [], "proposal": "for the line managers, training falling due this month to book"}, 422)
    post(client, "/training-compliance/reviews", {"employee_id": "EMP-4299", "rows": [row],
                                                 "proposal": "for the line managers, training falling due this month to book"}, 404)
    assert get(client, "/training-compliance/reviews")["count"] == 0
