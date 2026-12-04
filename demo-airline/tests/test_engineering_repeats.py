"""The engineering system, the part of Repetitive Defect Report: an aircraft's defects of the last 60 days grouped by
system chapter and measured against the repeat rule. The right answers of scenarios/engineering.md proved against the
service."""
from conftest import H


def read(client, aircraft, status=200):
    r = client.get(f"/engineering/aircraft/{aircraft}/repetitive-defects", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, aircraft):
    return read(client, aircraft)["added_by_the_system"]["standing_by_item"]


def test_each_aircraft_gives_the_standings_of_its_scenario(client):
    assert standings(client, "ACF-301") == {"Chapter 33 lights": "not repetitive", "Chapter 38 water": "not repetitive"}
    assert standings(client, "ACF-302") == {"Chapter 21 air conditioning": "repetitive",
                                            "Chapter 32 landing gear": "not repetitive"}
    assert standings(client, "ACF-303") == {"Chapter 33 lights": "repetitive", "Chapter 25 equipment": "not repetitive"}
    assert standings(client, "ACF-304") == {"No chapter recorded": "cannot tell", "Chapter 25 equipment": "not repetitive"}


def test_exactly_fifteen_days_is_within_and_sixteen_is_not(client):
    rows = {r["item"]: r for r in read(client, "ACF-303")["added_by_the_system"]["rows"]}
    assert rows["Chapter 33 lights"]["facts"]["tightest_days"] == 15
    assert "exactly the limit, which is within it" in rows["Chapter 33 lights"]["sentence"]
    assert rows["Chapter 25 equipment"]["facts"]["tightest_days"] == 16


def test_repetitive_rows_come_first(client):
    rows = read(client, "ACF-303")["added_by_the_system"]["rows"]
    assert [r["standing"] for r in rows] == ["repetitive", "not repetitive"]


def test_an_aircraft_not_held_answers_404(client):
    assert read(client, "ACF-399", 404)["detail"].startswith("No aircraft with id ACF-399.")


def test_the_defects_are_listed(client):
    assert client.get("/engineering/defect-history", headers=H).json()["count"] == 17


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "ACF-302")
    body = {"rows": [{"item": "Chapter 21 air conditioning", "what_the_records_show": "x", "mark": "repetitive"}],
            "proposal": "for the reliability engineer, repetitive defects to review", "summary": "s"}
    r = client.post("/engineering/aircraft/ACF-302/repetitive-defect-reports", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "ACF-302")
    assert after["drafts_on_file"] == {"repetitive_defect_reports": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="ground the aircraft")
    assert client.post("/engineering/aircraft/ACF-302/repetitive-defect-reports", json=bad, headers=H).status_code == 422
