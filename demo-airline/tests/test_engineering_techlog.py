"""The engineering system, the part of Technical Log Completeness Check: each day's technical log entries checked for the
fields each needs. The right answers of scenarios/engineering.md proved against the service."""
from conftest import H


def read(client, day, status=200):
    r = client.get(f"/engineering/tech-log-days/{day}/completeness-check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, day):
    return read(client, day)["added_by_the_system"]["standing_by_item"]


def test_each_day_gives_the_standings_of_its_scenario(client):
    assert set(standings(client, "2026-11-29").values()) == {"complete"}
    assert standings(client, "2026-11-28") == {"TLG-9111 ACF-302": "incomplete", "TLG-9112 ACF-305": "incomplete",
                                               "TLG-9113 ACF-301": "complete"}
    assert set(standings(client, "2026-11-27").values()) == {"incomplete"}
    assert standings(client, "2026-11-26") == {"TLG-9131 ACF-303": "cannot tell", "TLG-9132 ACF-306": "complete"}


def test_last_is_the_day_before_the_company_date(client):
    assert read(client, "last")["id"] == "2026-11-29"


def test_each_missing_field_is_named(client):
    rows = {r["source"]: r for r in read(client, "2026-11-27")["added_by_the_system"]["rows"]}
    assert rows["TLG-9121"]["facts"]["missing"] == ["a deferral reference the system holds (DFR-3199 is not one)"]
    assert rows["TLG-9122"]["facts"]["missing"] == ["the rectification"]
    rows = {r["source"]: r for r in read(client, "2026-11-28")["added_by_the_system"]["rows"]}
    assert rows["TLG-9111"]["facts"]["missing"] == ["the certifying signature"]
    assert rows["TLG-9112"]["facts"]["missing"] == ["the part number of the part replaced"]


def test_a_day_not_held_answers_404(client):
    assert read(client, "2026-11-01", 404)["detail"] == (
        "No day with id 2026-11-01. The engineering system holds no technical log entries for 1 Nov 2026. Nothing else "
        "was looked up and nothing was saved.")


def test_the_entries_are_listed(client):
    assert client.get("/engineering/tech-log-entries", headers=H).json()["count"] == 10


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-11-28")
    body = {"rows": [{"item": "TLG-9111 ACF-302", "what_the_records_show": "x", "mark": "incomplete"}],
            "proposal": "for the technical records supervisor, entries to complete", "summary": "s"}
    r = client.post("/engineering/tech-log-days/2026-11-28/completeness-checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-11-28")
    assert after["drafts_on_file"] == {"tech_log_checks": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="certify the entry")
    assert client.post("/engineering/tech-log-days/2026-11-28/completeness-checks", json=bad, headers=H).status_code == 422


def test_a_day_that_is_not_in_the_calendar_answers_404(client):
    for day in ("2026-02-30", "2027-13-45"):
        assert read(client, day, 404)["detail"] == (
            f"No day with id {day}. The engineering system holds no technical log entries for {day}. Nothing else was looked up and nothing was saved.")
        assert client.get(f"/engineering/tech-log-days/{day}/completeness-checks", headers=H).status_code == 404
