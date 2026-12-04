"""The engineering system, the part of Safety Occurrence Trend Report: each month's occurrences by event category
measured against the alert level of the twelve months before. The right answers of scenarios/engineering.md proved
against the service."""
from conftest import H


def read(client, month, status=200):
    r = client.get(f"/engineering/occurrence-months/{month}/trend-report", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, month):
    return read(client, month)["added_by_the_system"]["standing_by_item"]


def test_each_month_gives_the_standings_of_its_scenario(client):
    assert standings(client, "2026-10") == {"Bird strike": "above the alert level", "Unruly passenger": "within",
                                            "Unstable approach": "within", "Rejected take-off": "within"}
    assert set(standings(client, "2026-09").values()) == {"within"}
    assert standings(client, "2026-08")["Unstable approach"] == "cannot tell"


def test_last_is_the_month_before_the_company_month(client):
    assert read(client, "last")["id"] == "2026-10"


def test_exactly_on_the_alert_level_is_within(client):
    rows = {r["item"]: r for r in read(client, "2026-10")["added_by_the_system"]["rows"]}
    assert rows["Unruly passenger"]["facts"]["alert_level"] == 3
    assert "Exactly on the alert level, which is within it." in rows["Unruly passenger"]["sentence"]
    assert rows["Bird strike"]["facts"]["alert_level"] == 3.36


def test_above_the_alert_level_comes_first(client):
    rows = read(client, "2026-10")["added_by_the_system"]["rows"]
    assert rows[0]["item"] == "Bird strike"


def test_a_month_not_held_answers_404(client):
    assert read(client, "2026-05", 404)["detail"] == (
        "No month with id 2026-05. The engineering system holds no occurrence trend for May 2026. Nothing else was "
        "looked up and nothing was saved.")


def test_the_tally_is_listed(client):
    assert client.get("/engineering/occurrence-tally", headers=H).json()["count"] == 15


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-10")
    body = {"rows": [{"item": "Bird strike", "what_the_records_show": "x", "mark": "above the alert level"}],
            "proposal": "for the safety manager, categories above the alert level", "summary": "s"}
    r = client.post("/engineering/occurrence-months/2026-10/trend-reports", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-10")
    assert after["drafts_on_file"] == {"occurrence_trend_reports": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="open an investigation")
    assert client.post("/engineering/occurrence-months/2026-10/trend-reports", json=bad, headers=H).status_code == 422
