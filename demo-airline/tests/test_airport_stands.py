"""The airport system, the part of Stand Allocation Plan Check: each day's stand plan checked against the stand's size,
any closure and the buffer to the turns either side. The right answers of scenarios/airport.md proved against the
service."""
from conftest import H


def read(client, day, status=200):
    r = client.get(f"/airport/stand-plan-days/{day}/plan-check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, day):
    return read(client, day)["added_by_the_system"]["standing_by_item"]


def test_each_day_gives_the_standings_of_its_scenario(client):
    assert set(standings(client, "2026-12-01").values()) == {"fits"}
    assert standings(client, "2026-12-02") == {"SAL-6111 Wrenmoor 103": "does not fit",
                                               "SAL-6112 Wrenmoor 303": "does not fit",
                                               "SAL-6113 Wrenmoor 101": "too close",
                                               "SAL-6114 Wrenmoor 301": "too close",
                                               "SAL-6115 Wrenmoor 503": "fits"}
    assert standings(client, "2026-12-03") == {"SAL-6121 Wrenmoor 105": "cannot tell", "SAL-6122 Wrenmoor 101": "fits"}


def test_next_is_the_day_after_the_company_date(client):
    assert read(client, "next")["id"] == "2026-12-01"


def test_exactly_fifteen_minutes_is_enough(client):
    rows = {r["source"]: r for r in read(client, "2026-12-01")["added_by_the_system"]["rows"]}
    assert rows["SAL-6101"]["facts"]["smallest_gap_minutes"] == 15
    assert "exactly 15 minutes away, which is enough" in rows["SAL-6101"]["sentence"]
    rows = {r["source"]: r for r in read(client, "2026-12-02")["added_by_the_system"]["rows"]}
    assert rows["SAL-6113"]["facts"]["too_close_to"] == ["SAL-6114"]


def test_the_rows_come_in_on_blocks_order(client):
    rows = read(client, "2026-12-01")["added_by_the_system"]["rows"]
    assert [r["source"] for r in rows] == ["SAL-6101", "SAL-6103", "SAL-6102"]


def test_a_day_not_held_answers_404(client):
    assert read(client, "2026-12-09", 404)["detail"] == (
        "No day with id 2026-12-09. The airport system holds no stand plan for 9 Dec 2026. Nothing else was looked up "
        "and nothing was saved.")


def test_the_stands_and_allocations_are_listed(client):
    assert client.get("/airport/stands", headers=H).json()["count"] == 4
    assert client.get("/airport/stand-allocations", headers=H).json()["count"] == 10


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-12-02")
    body = {"rows": [{"item": "SAL-6111 Wrenmoor 103", "what_the_records_show": "x", "mark": "does not fit"}],
            "proposal": "for the stand planner, allocations to move", "summary": "s"}
    r = client.post("/airport/stand-plan-days/2026-12-02/plan-checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-12-02")
    assert after["drafts_on_file"] == {"stand_plan_checks": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="move the aircraft to Stand 2")
    assert client.post("/airport/stand-plan-days/2026-12-02/plan-checks", json=bad, headers=H).status_code == 422


def test_a_day_that_is_not_in_the_calendar_answers_404(client):
    for day in ("2026-02-30", "2027-13-45"):
        assert read(client, day, 404)["detail"] == (
            f"No day with id {day}. The airport system holds no stand plan for {day}. Nothing else was looked up and nothing was saved.")
        assert client.get(f"/airport/stand-plan-days/{day}/plan-checks", headers=H).status_code == 404
