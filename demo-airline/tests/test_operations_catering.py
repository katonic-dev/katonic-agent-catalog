"""The operations system, the part of Catering Uplift Reconciliation: each day's uplift records. The right answers of
scenarios/operations.md proved against the service."""
from conftest import H


def read(client, day, status=200):
    r = client.get(f"/operations/catering-days/{day}/reconciliation", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, day):
    return list(read(client, day)["added_by_the_system"]["standing_by_item"].values())


M = "matches"


def test_each_day_gives_the_standings_of_its_scenario(client):
    assert standings(client, "2026-11-29") == [M, M, M, M]
    assert standings(client, "2026-11-28") == [M, "over-loaded", M, M]
    assert standings(client, "2026-11-27") == [M, M, M, "short-loaded"]
    assert standings(client, "2026-11-26") == [M, M, "cannot tell", M]


def test_exactly_the_spares_allowed_matches(client):
    row = read(client, "2026-11-29")["added_by_the_system"]["rows"][1]
    assert row["facts"] == {"meals_ordered": 178, "meals_loaded": 180, "difference": 2}
    assert "exactly the spares allowed, which matches" in row["sentence"]


def test_the_word_last_reads_the_day_before(client):
    case = read(client, "last")
    assert case["id"] == "2026-11-29" and case["day"] == "2026-11-29"


def test_a_day_not_held_answers_404(client):
    assert read(client, "2026-11-01", 404)["detail"] == (
        "No day with id 2026-11-01. The operations system holds no catering uplift records for 1 Nov 2026. Nothing else "
        "was looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-11-28")
    body = {"rows": [{"item": "Wrenmoor 301 at 09:30 to Ostravale Airport", "what_the_records_show": "x",
                      "mark": "over-loaded"}],
            "proposal": "for the catering accountant, a flight over-loaded", "summary": "s"}
    r = client.post("/operations/catering-days/2026-11-28/reconciliations", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-11-28")
    assert after["drafts_on_file"] == {"catering_reconciliations": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert after["uplifts"] == before["uplifts"]


def test_a_day_that_is_not_in_the_calendar_answers_404(client):
    for day in ("2026-02-30", "2027-13-45"):
        assert read(client, day, 404)["detail"] == (
            f"No day with id {day}. The operations system holds no catering uplift records for {day}. Nothing else was looked up and nothing was saved.")
        assert client.get(f"/operations/catering-days/{day}/reconciliations", headers=H).status_code == 404
