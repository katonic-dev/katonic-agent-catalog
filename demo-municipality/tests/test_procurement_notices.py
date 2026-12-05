"""The procurement system, the notices part: an awarded and signed contract read as the fields of its contract details
notice. What scenarios/procurement-notices.md says the system gives, proved against the service, and every refusal."""
from conftest import H


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def fields(client, award):
    return get(client, f"/awards/{award}")["added_by_the_authority"]["parts"]


def by_rule(client, award):
    return {p["part"].split(" ")[0]: p for p in fields(client, award)}


def test_every_notice_rule_is_a_field_in_order(client):
    assert [p["part"].split(" ")[0] for p in fields(client, "AWD-9401")] == [f"CN-{n}" for n in range(1, 10)]
    f = by_rule(client, "AWD-9401")
    assert {p["standing"] for k, p in f.items() if k != "CN-9"} == {"given"}
    assert f["CN-3"]["sentence"] == "BUS-2154 Coldharbour Paving, Unit 4, Northgate Trading Estate, Northgate."
    assert f["CN-9"]["standing"] == "due" and f["CN-9"]["sentence"].startswith("Due by 24 Dec 2026")


def test_a_field_not_recorded_is_missing(client):
    f = by_rule(client, "AWD-9402")
    assert (f["CN-4"]["standing"], f["CN-8"]["standing"]) == ("missing", "missing")
    assert f["CN-8"]["sentence"] == "Not recorded."


def test_a_value_as_signed_not_as_awarded_is_records_disagree(client):
    f = by_rule(client, "AWD-9403")["CN-5"]
    assert f["standing"] == "records disagree"
    assert f["sentence"] == "USD 98,000.00 as awarded, USD 104,500.00 as signed. Neither value is chosen."


def test_a_notice_past_its_day_is_overdue_with_the_days(client):
    f = by_rule(client, "AWD-9404")["CN-9"]
    assert f["standing"] == "overdue" and "11 days overdue at 30 Nov 2026" in f["sentence"]


def test_an_award_not_held_answers_404(client):
    r = client.get("/procurement/awards/AWD-9499", headers=H)
    assert r.status_code == 404 and "AWD-9499" in r.text and "nothing was saved" in r.text


def test_a_save_is_a_draft_with_versions_and_the_award_is_unchanged(client):
    before = get(client, "/awards/AWD-9401")
    body = {"rows": [{"part": "CN-1 Title", "what_the_records_show": "x", "source": "AWD-9401", "standing": "given"}],
            "proposal": "Proposal: for the procurement officer, the notice is ready to check before it is published.",
            "summary": "s", "drafted_by": "test"}
    first = post(client, "/awards/AWD-9401/drafts", body)
    second = post(client, "/awards/AWD-9401/drafts", body)
    assert first["applied"] is True and first["kind"] == "draft" and first["draft"]["version"] == 1
    assert second["draft"]["version"] == 2 and first["draft"]["proposal"] == body["proposal"][10:-1]
    after = get(client, "/awards/AWD-9401")
    assert after["drafts_on_file"] == {"notice drafts": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_a_save_with_a_standing_or_proposal_off_the_list_is_refused(client):
    ok = "for the procurement officer, the notice is ready to check before it is published"
    row = {"part": "CN-1 Title", "what_the_records_show": "x", "source": "-", "standing": "published"}
    post(client, "/awards/AWD-9402/drafts", {"rows": [row], "proposal": ok}, 422)
    row["standing"] = "given"
    post(client, "/awards/AWD-9402/drafts", {"rows": [row], "proposal": "publish the notice"}, 422)
    post(client, "/awards/AWD-9402/drafts", {"rows": [], "proposal": ok}, 422)
    post(client, "/awards/AWD-9499/drafts", {"rows": [row], "proposal": ok}, 404)
    assert get(client, "/awards/AWD-9402/drafts")["count"] == 0
