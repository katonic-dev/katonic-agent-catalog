"""The engineering system, the part of Aircraft Maintenance Due List: the maintenance programme, each aircraft's hours
and cycles and the task history. The right answers of scenarios/engineering.md proved against the service."""
from conftest import H


def read(client, aid, status=200):
    r = client.get(f"/engineering/aircraft/{aid}/maintenance-due-list", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, aid):
    return read(client, aid)["added_by_the_system"]["standing_by_item"]


def test_each_aircraft_gives_the_standings_of_its_scenario(client):
    assert set(standings(client, "ACF-301").values()) == {"not due"}
    assert list(standings(client, "ACF-302").values()) == ["overdue", "due", "due", "not due"]
    assert list(standings(client, "ACF-303").values()) == ["due", "due", "not due", "not due"]
    assert list(standings(client, "ACF-304").values()) == ["cannot tell", "not due", "not due", "not due"]
    assert list(standings(client, "ACF-305").values()) == ["overdue", "not due", "not due"]
    assert set(standings(client, "ACF-306").values()) == {"not due"}


def test_the_window_counts_its_edge_and_two_measures_take_whichever_comes_first(client):
    rows = {r["item"].split()[0]: r for r in read(client, "ACF-302")["added_by_the_system"]["rows"]}
    assert rows["MPT-101"]["facts"]["hours_left"] == -20
    assert rows["MPT-104"]["facts"] == {"hours_left": 160, "cycles_left": None, "days_left": 30}
    assert "exactly on the window, which is within it" in rows["MPT-104"]["sentence"]
    rows = {r["item"].split()[0]: r for r in read(client, "ACF-303")["added_by_the_system"]["rows"]}
    assert rows["MPT-101"]["facts"]["hours_left"] == 100 and rows["MPT-103"]["facts"]["days_left"] == 0


def test_a_task_with_no_accomplishment_cannot_be_told(client):
    row = read(client, "ACF-304")["added_by_the_system"]["rows"][0]
    assert row["item"] == "MPT-102 Main landing gear lubrication" and row["standing"] == "cannot tell"


def test_the_programme_is_listed(client):
    r = client.get("/engineering/programme-tasks", headers=H)
    assert r.status_code == 200 and r.json()["count"] == 7


def test_an_aircraft_not_held_answers_404(client):
    assert read(client, "ACF-399", 404)["detail"] == (
        "No aircraft with id ACF-399. The engineering system holds no aircraft with that id. Nothing else was looked up "
        "and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "ACF-302")
    body = {"rows": [{"item": "MPT-101 x", "what_the_records_show": "x", "mark": "overdue"}],
            "proposal": "for the maintenance controller, a task overdue", "summary": "s"}
    r = client.post("/engineering/aircraft/ACF-302/maintenance-due-lists", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "ACF-302")
    assert after["drafts_on_file"] == {"maintenance_due_lists": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert client.get("/engineering/aircraft/ACF-302/deferral-review", headers=H).json()["drafts_on_file"] == {"deferral_reviews": 0}
    bad = dict(body, proposal="sign it off")
    assert client.post("/engineering/aircraft/ACF-302/maintenance-due-lists", json=bad, headers=H).status_code == 422
