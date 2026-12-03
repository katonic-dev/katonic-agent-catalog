"""The airport system: the ground handling service levels with the handler's monthly records, and the part of Ground
Handling Service Level Report. The right answers of scenarios/airport.md proved against the service."""
from conftest import H


def read(client, month, status=200):
    r = client.get(f"/airport/handling-months/{month}/service-levels", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, month):
    return list(read(client, month)["added_by_the_system"]["standing_by_item"].values())


def test_each_month_gives_the_standings_of_its_scenario(client):
    assert standings(client, "2026-11") == ["below target"] + ["met target"] * 4
    assert standings(client, "2026-10") == ["met target"] * 5
    assert standings(client, "2026-09") == ["met target", "cannot tell", "met target", "met target", "met target"]
    assert standings(client, "2026-08") == ["met target"] * 5


def test_a_figure_exactly_on_its_target_meets_it(client):
    row = read(client, "2026-10")["added_by_the_system"]["rows"][2]
    assert row["item"] == "SLA-3 Turnaround on time" and row["facts"] == {"measured": 400, "met": 380, "percent": 95.0}
    assert "exactly the target, which meets it" in row["sentence"]


def test_the_word_last_reads_the_month_before(client):
    case = read(client, "last")
    assert case["id"] == "2026-10" and case["period"] == "2026-10"


def test_a_month_not_held_answers_404(client):
    assert read(client, "2026-05", 404)["detail"] == (
        "No month with id 2026-05. The airport system holds no ground handling records for May 2026. Nothing else was "
        "looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-11")
    body = {"rows": [{"item": "SLA-1 First bag on the belt", "what_the_records_show": "x", "mark": "below target"}],
            "proposal": "for the ground operations manager, a service level below target", "summary": "s"}
    r = client.post("/airport/handling-months/2026-11/service-level-reports", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-11")
    assert after["drafts_on_file"] == {"service_level_reports": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert after["reported"] == before["reported"]
