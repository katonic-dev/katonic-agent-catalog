"""The grants system, the monitoring part: a progress report read against its grant agreement. What
scenarios/grants-monitoring.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/grants{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/grants{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, report):
    return {p["part"]: p for p in get(client, f"/progress-reports/{report}")["added_by_the_authority"]["parts"]}


def test_a_report_in_line_gives_the_payments_and_every_milestone_and_line(client):
    p = parts(client, "GPR-8401")
    assert p["Payments"]["sentence"].startswith("2 instalments paid, USD 16,000.00 of USD 20,000.00")
    assert [p[m]["standing"] for m in ("M1 boardwalk route surveyed", "M2 boardwalk built", "M3 opening walk held")] == \
        ["met", "met", "not yet due"]
    assert {v["standing"] for k, v in p.items() if k.startswith("Budget line")} == {"on plan"}


def test_a_milestone_due_in_the_period_and_not_mentioned_is_not_reported(client):
    m2 = parts(client, "GPR-8402")["M2 planting done"]
    assert m2["standing"] == "not reported" and "within the period" in m2["sentence"]


def test_a_line_spent_over_what_was_agreed_is_off_plan_and_under_is_on_plan(client):
    p = parts(client, "GPR-8402")
    assert p["Budget line: site clearance"]["sentence"] == ("USD 4,200.00 spent of USD 3,500.00 agreed: USD 700.00 over the "
                                                            "line.")
    assert p["Budget line: site clearance"]["standing"] == "off plan"
    assert p["Budget line: planting"]["standing"] == "on plan"


def test_a_milestone_done_after_its_due_date_is_late_with_the_days(client):
    m1 = parts(client, "GPR-8403")["M1 tool bank fitted out"]
    assert m1["standing"] == "late" and m1["sentence"].endswith("12 days late.")


def test_a_milestone_done_after_the_report_was_received_is_records_disagree(client):
    m2 = parts(client, "GPR-8404")["M2 trail published"]
    assert m2["standing"] == "records disagree" and "Neither date is chosen" in m2["sentence"]


def test_a_report_not_held_answers_404(client):
    r = client.get("/grants/progress-reports/GPR-8499", headers=H)
    assert r.status_code == 404 and "GPR-8499" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_report_is_unchanged(client):
    before = get(client, "/progress-reports/GPR-8401")
    body = {"rows": [{"part": "The grant", "what_the_records_show": "x", "source": "GAG-8301", "standing": "on file"}],
            "proposal": ("Proposal: for the grants officer, the report is in line with the agreement: the next payment can "
                         "be considered."),
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/progress-reports/GPR-8401/drafts", body)
    second = post(client, "/progress-reports/GPR-8401/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/progress-reports/GPR-8401")
    assert after["drafts_on_file"] == {"review drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the grants officer, the report is in line with the agreement: the next payment can be considered"
    row = {"part": "The grant", "what_the_records_show": "x", "source": "-", "standing": "paid"}
    post(client, "/progress-reports/GPR-8402/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/progress-reports/GPR-8402/drafts", {"rows": [row], "proposal": "hold back the next payment"}, 422)
    post(client, "/progress-reports/GPR-8402/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/progress-reports/GPR-8499/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/progress-reports/GPR-8402/drafts")["count"] == 0
