"""The licensing system, part 8: the food inspections due in a month of the inspection plan. What
scenarios/licensing-due.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/licensing{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/licensing{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def parts(client, month):
    return get(client, f"/inspection-due/{month}")["added_by_the_authority"]["parts"]


def test_the_system_plans_the_authoritys_month_and_the_three_after_it(client):
    for month in ("2026-11", "2026-12", "2027-01", "2027-02"):
        assert get(client, f"/inspection-due/{month}")["id"] == month
    for month in ("2026-10", "2027-03", "2027-06"):
        r = client.get(f"/licensing/inspection-due/{month}", headers=H)
        assert r.status_code == 404 and month in r.text and "nothing was saved" in r.text


def test_a_due_date_is_the_frequency_after_the_last_food_inspection(client):
    december = parts(client, "2026-12")
    fish = next(p for p in december if "PRM-1135" in p["part"])
    assert fish["standing"] == "due this month" and "INR-5460 on 2 Dec 2025, next due on 2 Dec 2026" in fish["sentence"]
    assert fish["source"] == "FRC-5804, INR-5460"


def test_a_due_date_on_the_first_or_last_day_is_in_its_month_and_no_other(client):
    december, january = parts(client, "2026-12"), parts(client, "2027-01")
    assert any("PRM-1151" in p["part"] and "31 Dec 2026, the last day of the month" in p["sentence"] for p in december)
    assert not any("PRM-1150" in p["part"] for p in december)
    assert any("PRM-1150" in p["part"] and "1 Jan 2027, the first day of the month" in p["sentence"] for p in january)
    assert not any("PRM-1151" in p["part"] for p in january)


def test_the_authoritys_month_carries_the_overdue_and_the_premises_with_no_category(client):
    november = {p["standing"]: p for p in parts(client, "2026-11")}
    assert "overdue by 112 days at 30 Nov 2026" in november["overdue"]["sentence"]
    assert "PRM-1139" in november["overdue"]["part"]
    assert "PRM-1130" in november["no category"]["part"] and "no due date" in november["no category"]["sentence"]
    assert not any(p["standing"] in ("overdue", "no category") for p in parts(client, "2026-12"))


def test_a_category_that_names_another_business_than_the_registrys_disagrees(client):
    p = next(x for x in parts(client, "2026-12") if x["standing"] == "records disagree")
    assert "BUS-2122" in p["sentence"] and "BUS-2123" in p["sentence"] and "neither is chosen" in p["sentence"]


def test_a_month_with_nothing_due_has_only_its_own_row(client):
    assert [p["part"] for p in parts(client, "2027-02")] == ["The month"]


def test_a_save_is_a_draft_with_versions_and_nothing_else_changes(client):
    before = get(client, "/inspection-due/2027-01")
    body = {"rows": [{"part": "The month", "what_the_records_show": "x", "source": "IF-1 to IF-5", "standing": "on file"}],
            "proposal": "Proposal: for the environmental health manager, the inspections due in the month are listed: book them.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/inspection-due/2027-01/drafts", body)
    second = post(client, "/inspection-due/2027-01/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/inspection-due/2027-01")
    assert after["drafts_on_file"] == {"due lists": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the environmental health manager, no inspection falls due in the month"
    row = {"part": "The month", "what_the_records_show": "x", "source": "-", "standing": "booked"}
    post(client, "/inspection-due/2027-02/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "on file"
    post(client, "/inspection-due/2027-02/drafts", {"rows": [row], "proposal": "book every visit"}, 422)
    post(client, "/inspection-due/2027-02/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/inspection-due/2027-06/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/inspection-due/2027-02/drafts")["count"] == 0
