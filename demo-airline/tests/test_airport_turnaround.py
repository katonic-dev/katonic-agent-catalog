"""The airport system, the part of Turnaround Delay Review: the turnaround milestones of each departure from the home
base against the standard times. The right answers of scenarios/airport.md proved against the service."""
from conftest import H


def read(client, day, status=200):
    r = client.get(f"/airport/turnaround-days/{day}/delay-review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, day):
    return read(client, day)["added_by_the_system"]["standing_by_item"]


def test_each_day_gives_the_standings_of_its_scenario(client):
    assert set(standings(client, "2026-11-29").values()) == {"on time"}
    assert standings(client, "2026-11-28") == {"TNA-6111 Wrenmoor 101": "late", "TNA-6112 Wrenmoor 123": "on time"}
    assert list(standings(client, "2026-11-27").values()) == ["late", "late", "on time"]
    assert standings(client, "2026-11-26") == {"TNA-6132 Wrenmoor 151": "on time", "TNA-6131 Wrenmoor 305": "cannot tell"}


def test_last_is_the_day_before_the_company_date(client):
    assert read(client, "last")["id"] == "2026-11-29"


def test_the_first_late_milestone_and_the_edge_of_the_scheduled_time(client):
    rows = {r["item"]: r for r in read(client, "2026-11-27")["added_by_the_system"]["rows"]}
    assert rows["TNA-6121 Wrenmoor 301"]["facts"] == {"off_blocks_late": 14, "first_late": "on blocks"}
    assert rows["TNA-6122 Wrenmoor 131"]["facts"] == {"off_blocks_late": 3, "first_late": "boarding done"}
    assert rows["TNA-6123 Wrenmoor 125"]["facts"] == {"off_blocks_late": 0, "first_late": None}
    assert "exactly the scheduled time, which is on time" in rows["TNA-6123 Wrenmoor 125"]["sentence"]


def test_a_day_not_held_answers_404(client):
    assert read(client, "2026-11-01", 404)["detail"] == (
        "No day with id 2026-11-01. The airport system holds no turnaround records for 1 Nov 2026. Nothing else was "
        "looked up and nothing was saved.")


def test_the_turnarounds_are_listed(client):
    r = client.get("/airport/turnarounds?day=2026-11-27", headers=H)
    assert r.status_code == 200 and r.json()["count"] == 3


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-11-28")
    body = {"rows": [{"item": "TNA-6111 Wrenmoor 101", "what_the_records_show": "x", "mark": "late"}],
            "proposal": "for the ground operations manager, late departures to review", "summary": "s"}
    r = client.post("/airport/turnaround-days/2026-11-28/delay-reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-11-28")
    assert after["drafts_on_file"] == {"turnaround_delay_reviews": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="charge the handler")
    assert client.post("/airport/turnaround-days/2026-11-28/delay-reviews", json=bad, headers=H).status_code == 422


def test_a_day_that_is_not_in_the_calendar_answers_404(client):
    for day in ("2026-02-30", "2027-13-45"):
        assert read(client, day, 404)["detail"] == (
            f"No day with id {day}. The airport system holds no turnaround records for {day}. Nothing else was looked up and nothing was saved.")
        assert client.get(f"/airport/turnaround-days/{day}/delay-reviews", headers=H).status_code == 404
