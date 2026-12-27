"""The crew system, the part of Crew Roster Rule Check: each month's draft roster measured against the duty limits DL-1
to DL-3. The right answers of scenarios/crew.md proved against the service."""
from datetime import date

from airline_demo.seed_cr_roster import month_ahead, planned_duties
from conftest import H


def read(client, month, status=200):
    r = client.get(f"/crew/roster-months/{month}/rule-check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, month):
    return read(client, month)["added_by_the_system"]["standing_by_item"]


def test_each_month_gives_the_standings_of_its_scenario(client):
    assert standings(client, "2026-12") == {
        "CRM-2101 Captain Idris Fallowfield": "within limits", "CRM-2102 Captain Maren Oakhurst": "over a limit",
        "CRM-2103 First Officer Tobiah Crane": "within limits", "CRM-2104 First Officer Lisbet Varga": "at the limit",
        "CRM-2105 Senior Cabin Crew Member Ottilie Brand": "within limits"}
    assert set(standings(client, "2027-01").values()) == {"within limits"}
    feb = standings(client, "2027-02")
    assert feb["CRM-2101 Captain Idris Fallowfield"] == "cannot tell"
    assert feb["CRM-2103 First Officer Tobiah Crane"] == "at the limit"


def test_next_is_the_month_after_the_company_month(client):
    assert read(client, "next")["id"] == "2026-12"


def test_the_edges_of_the_limits(client):
    rows = {r["source"]: r for r in read(client, "2026-12")["added_by_the_system"]["rows"]}
    assert rows["CRM-2102"]["facts"]["shortest_rest_minutes"] == 660
    assert "over the limit of 12:00 by 1:00" in rows["CRM-2102"]["sentence"]
    assert rows["CRM-2104"]["facts"]["longest_duty_minutes"] == 780
    assert "exactly the limit of 13:00, which is at the limit and within it" in rows["CRM-2104"]["sentence"]
    jan = {r["source"]: r for r in read(client, "2027-01")["added_by_the_system"]["rows"]}
    assert jan["CRM-2101"]["facts"]["longest_duty_minutes"] == 779
    feb = {r["source"]: r for r in read(client, "2027-02")["added_by_the_system"]["rows"]}
    assert feb["CRM-2103"]["facts"]["flight_minutes"] == 6000
    assert feb["CRM-2101"]["facts"]["duties_without_end"] == 1


def test_a_month_without_a_draft_roster_answers_404(client):
    assert read(client, "2027-06", 404)["detail"] == (
        "No month with id 2027-06. The crew system holds no draft roster for June 2027. Nothing else was looked up and "
        "nothing was saved.")


def test_the_planned_duties_are_listed(client):
    r = client.get("/crew/planned-duties?month=2027-01", headers=H)
    assert r.status_code == 200 and r.json()["count"] == 50


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-12")
    body = {"rows": [{"item": "CRM-2102 Captain Maren Oakhurst", "what_the_records_show": "x", "mark": "over a limit"}],
            "proposal": "for the crew planning manager, planned duties over a limit to change", "summary": "s"}
    r = client.post("/crew/roster-months/2026-12/rule-checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-12")
    assert after["drafts_on_file"] == {"roster_rule_checks": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="publish the roster")
    assert client.post("/crew/roster-months/2026-12/rule-checks", json=bad, headers=H).status_code == 422


def test_the_third_month_ahead_holds_exactly_a_hundred_hours_whatever_its_length():
    for month in range(1, 13):
        today = date(2027, month, 3)
        third = planned_duties(today)[month_ahead(today, 3)]
        assert sum(x["flight_minutes"] for x in third if x["crew_id"] == "CRM-2103") == 6000, month
