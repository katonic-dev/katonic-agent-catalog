"""The engineering system, the part of Ground Damage Event Review: each month's ground damage events checked for the
steps that follow damage. The right answers of scenarios/engineering.md proved against the service."""
from conftest import H


def read(client, month, status=200):
    r = client.get(f"/engineering/damage-months/{month}/ground-damage-review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, month):
    return read(client, month)["added_by_the_system"]["standing_by_item"]


def test_each_month_gives_the_standings_of_its_scenario(client):
    assert standings(client, "2026-10") == {"GDM-4101 ACF-301": "in order", "GDM-4102 ACF-302": "released before inspection",
                                            "GDM-4103 ACF-305": "steps missing", "GDM-4104 ACF-303": "in order"}
    assert set(standings(client, "2026-09").values()) == {"in order"}
    assert standings(client, "2026-08") == {"GDM-4121 ACF-301": "cannot tell", "GDM-4122 ACF-302": "steps missing",
                                            "GDM-4123 ACF-304": "steps missing"}


def test_last_is_the_month_before_the_company_month(client):
    assert read(client, "last")["id"] == "2026-10"


def test_the_third_day_is_in_time_and_the_fourth_is_not(client):
    rows = {r["source"]: r for r in read(client, "2026-10")["added_by_the_system"]["rows"]}
    assert "exactly the last day, which is in time" in rows["GDM-4104"]["sentence"]
    assert rows["GDM-4103"]["facts"]["missing"] == ["a safety report by day 3 (it was filed on day 4)"]


def test_each_missing_step_is_named(client):
    rows = {r["source"]: r for r in read(client, "2026-08")["added_by_the_system"]["rows"]}
    assert rows["GDM-4122"]["facts"]["missing"] == ["a repair reference for the structural damage"]
    assert rows["GDM-4123"]["facts"]["missing"] == ["an inspection by a certifying engineer"]


def test_a_month_not_held_answers_404(client):
    assert read(client, "2026-05", 404)["detail"] == (
        "No month with id 2026-05. The engineering system holds no ground damage events for May 2026. Nothing else was "
        "looked up and nothing was saved.")


def test_the_events_are_listed(client):
    assert client.get("/engineering/ground-damage-events", headers=H).json()["count"] == 9


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-10")
    body = {"rows": [{"item": "GDM-4102 ACF-302", "what_the_records_show": "x", "mark": "released before inspection"}],
            "proposal": "for the safety manager, releases before inspection to look into", "summary": "s"}
    r = client.post("/engineering/damage-months/2026-10/ground-damage-reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-10")
    assert after["drafts_on_file"] == {"ground_damage_reviews": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="ground the aircraft")
    assert client.post("/engineering/damage-months/2026-10/ground-damage-reviews", json=bad, headers=H).status_code == 422
