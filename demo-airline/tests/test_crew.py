"""The crew system: crew members, the duty limits and the duty records, and the part of Crew Duty Time Check. The right
answers of scenarios/crew.md proved against the service."""
from datetime import date

from fastapi.testclient import TestClient

from airline_demo.app import create_app
from airline_demo.seed_crew import duty_records
from conftest import H, make_env


def read(client, month, status=200):
    r = client.get(f"/crew/duty-months/{month}/check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, month):
    return read(client, month)["added_by_the_system"]["standing_by_item"]


def test_the_crew_and_the_limits(client):
    crew = client.get("/crew/crew-members", headers=H).json()["items"]
    assert [c["id"] for c in crew] == ["CRM-2101", "CRM-2102", "CRM-2103", "CRM-2104", "CRM-2105"]
    limits = client.get("/crew/duty-limits", headers=H).json()["items"]
    assert [(x["id"], x["limit_minutes"]) for x in limits] == [("DL-1", 780), ("DL-2", 720), ("DL-3", 6000)]
    member = client.get("/crew/crew-members/crm-2101", headers=H).json()
    assert member["role"] == "captain" and member["duties"]


def test_each_month_gives_the_standings_of_its_scenario(client):
    assert list(standings(client, "2026-11").values()) == ["over a limit", "within limits", "at the limit", "within limits",
                                                             "within limits"]
    assert set(standings(client, "2026-10").values()) == {"within limits"}
    assert list(standings(client, "2026-09").values())[3] == "at the limit"
    assert list(standings(client, "2026-08").values())[1] == "cannot tell"


def test_exactly_on_a_limit_is_at_the_limit(client):
    rows = read(client, "2026-11")["added_by_the_system"]["rows"]
    assert rows[2]["facts"]["longest_duty_minutes"] == 780 and "exactly the limit of 13:00" in rows[2]["sentence"]
    rest = read(client, "2026-09")["added_by_the_system"]["rows"][3]
    assert rest["facts"]["shortest_rest_minutes"] == 720


def test_last_is_the_month_before_the_company_month(client):
    assert read(client, "last")["id"] == "2026-10"


def test_a_month_not_held_answers_404_with_the_month_written_out(client):
    assert read(client, "2026-05", 404)["detail"] == (
        "No month with id 2026-05. The crew system holds no duty records for May 2026. Nothing else was looked up and "
        "nothing was saved.")


def test_a_draft_is_saved_on_the_month_and_changes_nothing(client):
    before = read(client, "2026-11")
    body = {"rows": [{"item": "CRM-2101 Captain Idris Fallowfield", "what_the_records_show": "x", "mark": "over a limit"}],
            "proposal": "for the crew control manager, crew over a limit", "summary": "s"}
    r = client.post("/crew/duty-months/2026-11/checks", json=body, headers=H)
    assert r.status_code == 200 and r.json()["id"] == "2026-11", r.text
    after = read(client, "2026-11")
    assert after["drafts_on_file"] == {"duty_checks": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]


def test_no_duty_of_the_company_date_or_a_later_day_is_recorded():
    for day in range(1, 29):
        today = date(2027, 2, day)
        duties = duty_records(today)
        assert all(x["day"] < today.isoformat() for x in duties), today
        over = [x for x in duties if x["day"] == "2027-02-13" and x["flight_minutes"] == 600]
        assert len(over) == (1 if day > 13 else 0), today


def test_on_the_first_of_a_month_the_company_month_holds_no_duties():
    client = TestClient(create_app(make_env(AIRLINE_TODAY="2027-02-01")))
    assert "holds no duty records for February 2027" in read(client, "2027-02", 404)["detail"]
    assert set(standings(client, "last").values()) == {"within limits"}
