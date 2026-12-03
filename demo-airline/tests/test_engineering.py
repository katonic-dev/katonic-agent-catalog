"""The engineering system: deferred defects with their categories, and the part of Aircraft Defect Deferral Review. The
right answers of scenarios/engineering.md proved against the service."""
from conftest import H


def read(client, aid, status=200):
    r = client.get(f"/engineering/aircraft/{aid}/deferral-review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, aid):
    return list(read(client, aid)["added_by_the_system"]["standing_by_item"].values())


def test_each_aircraft_gives_the_standings_of_its_scenario(client):
    assert standings(client, "ACF-301") == ["within limit", "within limit"]
    assert standings(client, "ACF-302") == ["overdue", "within limit"]
    assert standings(client, "ACF-303") == ["due"]
    assert standings(client, "ACF-304") == ["cannot tell", "within limit"]
    assert standings(client, "ACF-305") == ["within limit"]


def test_a_closed_deferral_is_not_counted(client):
    case = read(client, "ACF-301")
    assert all(not r["item"].startswith("DFR-3103") for r in case["added_by_the_system"]["rows"])
    assert "Closed and not counted: DFR-3103." in case["added_by_the_system"]["headline"]


def test_the_last_day_is_due_and_an_extension_moves_it(client):
    assert read(client, "ACF-303")["added_by_the_system"]["rows"][0]["facts"]["days_left"] == 0
    row = read(client, "ACF-305")["added_by_the_system"]["rows"][0]
    assert row["facts"]["days_left"] == 3 and "EXT-3141-1" in row["source"]


def test_an_aircraft_not_held_answers_404(client):
    assert read(client, "ACF-399", 404)["detail"] == (
        "No aircraft with id ACF-399. The engineering system holds no aircraft with that id. Nothing else was looked up "
        "and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "ACF-302")
    body = {"rows": [{"item": "DFR-3111 x", "what_the_records_show": "x", "mark": "overdue"}],
            "proposal": "for the maintenance controller, a deferral overdue", "summary": "s"}
    r = client.post("/engineering/aircraft/ACF-302/deferral-reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "ACF-302")
    assert after["drafts_on_file"] == {"deferral_reviews": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    listed = client.get("/engineering/deferred-defects?aircraft_id=ACF-302", headers=H).json()
    assert {x["status"] for x in listed["items"]} == {"open"}
