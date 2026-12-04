"""The crew system, the part of Crew Qualification Expiry List: each crew member's qualifications against the window of
60 days, with the planned duties after the day each lapses. The right answers of scenarios/crew.md proved against the
service."""
from conftest import H


def read(client, cid, status=200):
    r = client.get(f"/crew/crew-members/{cid}/qualification-expiry", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, cid):
    return read(client, cid)["added_by_the_system"]["standing_by_item"]


def test_each_crew_member_gives_the_standings_of_the_scenario(client):
    assert standings(client, "CRM-2101")["Medical certificate"] == "lapses in 60 days"
    assert set(standings(client, "CRM-2102").values()) == {"current"}
    assert standings(client, "CRM-2103")["Recency"] == "lapses in 60 days"
    assert standings(client, "CRM-2104")["Recurrent training"] == "lapsed"
    assert standings(client, "CRM-2105") == {"Cabin crew attestation": "current", "Medical certificate": "cannot tell",
                                             "Recurrent training": "current"}


def test_the_edges_of_the_window(client):
    rows = {r["item"]: r for r in read(client, "CRM-2103")["added_by_the_system"]["rows"]}
    assert rows["Recency"]["facts"]["days_left"] == 60
    assert "exactly on the window, which is within it" in rows["Recency"]["sentence"]
    rows = {r["item"]: r for r in read(client, "CRM-2102")["added_by_the_system"]["rows"]}
    assert rows["Recency"]["facts"]["days_left"] == 61 and rows["Recency"]["standing"] == "current"


def test_the_planned_duties_after_the_day_it_lapses(client):
    rows = {r["item"]: r for r in read(client, "CRM-2101")["added_by_the_system"]["rows"]}
    assert rows["Medical certificate"]["facts"]["duties_after"] == 25
    assert "the first on 22 Dec 2026" in rows["Medical certificate"]["sentence"]


def test_a_crew_member_not_held_answers_404(client):
    assert read(client, "CRM-2199", 404)["detail"] == (
        "No crew member with id CRM-2199. The crew system holds no crew member with that id. Nothing else was looked up "
        "and nothing was saved.")


def test_the_qualifications_are_listed(client):
    assert client.get("/crew/qualifications", headers=H).json()["count"] == 19


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "CRM-2104")
    body = {"rows": [{"item": "Recurrent training", "what_the_records_show": "x", "mark": "lapsed"}],
            "proposal": "for the crew training manager, a qualification lapsed", "summary": "s"}
    r = client.post("/crew/crew-members/CRM-2104/qualification-expiry-lists", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "CRM-2104")
    assert after["drafts_on_file"] == {"qualification_expiry_lists": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert "expiry_list_drafts" not in client.get("/crew/crew-members/CRM-2104", headers=H).json()
    bad = dict(body, proposal="stand the crew member down")
    assert client.post("/crew/crew-members/CRM-2104/qualification-expiry-lists", json=bad, headers=H).status_code == 422
