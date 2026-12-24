"""The operations system, the part of Flight Delay Code Review: each week's late departures with their delay codes
measured. The right answers of scenarios/operations.md proved against the service."""
from datetime import date, timedelta

from airline_demo.seed_ops_delay import build_delay
from conftest import H


def read(client, week, status=200):
    r = client.get(f"/operations/delay-weeks/{week}/code-review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, week):
    return read(client, week)["added_by_the_system"]["standing_by_item"]


def test_each_week_gives_the_standings_of_its_scenario(client):
    assert standings(client, "2026-W48") == {"DLY-7101 Wrenmoor 101": "coded", "DLY-7102 Wrenmoor 301": "no code",
                                             "DLY-7103 Wrenmoor 302": "miscellaneous code"}
    assert standings(client, "2026-W47") == {"DLY-7111 Wrenmoor 131": "disagrees", "DLY-7112 Wrenmoor 102": "coded",
                                             "DLY-7113 Wrenmoor 314": "disagrees"}
    assert set(standings(client, "2026-W46").values()) == {"coded"}


def test_last_is_the_week_before_the_company_week(client):
    assert read(client, "last")["id"] == "2026-W48"


def test_the_threshold_and_the_minutes_by_cause(client):
    w46 = read(client, "2026-W46")["added_by_the_system"]
    assert "DLY-7121 Wrenmoor 101" in w46["standing_by_item"] and "DLY-7123 Wrenmoor 123" not in w46["standing_by_item"]
    assert w46["minutes_by_cause"] == {"passengers and baggage": 5, "air traffic": 40}
    w48 = read(client, "2026-W48")["added_by_the_system"]
    assert w48["minutes_by_cause"] == {"late inbound": 22, "not coded": 35, "miscellaneous": 18}
    assert w48["minutes_by_station"] == {"STN-11": 57, "STN-14": 18}


def test_a_week_not_held_answers_404(client):
    assert read(client, "2026-W40", 404)["detail"] == (
        "No week with id 2026-W40. The operations system holds no delay records for the week of 28 Sep 2026 to 4 Oct "
        "2026. Nothing else was looked up and nothing was saved.")


def test_the_delay_codes_are_listed(client):
    assert client.get("/operations/delay-codes", headers=H).json()["count"] == 8


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "2026-W47")
    body = {"rows": [{"item": "DLY-7111 Wrenmoor 131", "what_the_records_show": "x", "mark": "disagrees"}],
            "proposal": "for the operations control manager, delay codes to review", "summary": "s"}
    r = client.post("/operations/delay-weeks/2026-W47/code-reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "2026-W47")
    assert after["drafts_on_file"] == {"delay_code_reviews": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="recode the delay")
    assert client.post("/operations/delay-weeks/2026-W47/code-reviews", json=bad, headers=H).status_code == 422


def test_a_week_that_is_not_in_the_calendar_answers_404(client):
    assert read(client, "2027-W53", 404)["detail"] == (
        "No week with id 2027-W53. The operations system holds no delay records for 2027-W53. Nothing else was looked up "
        "and nothing was saved.")
    assert client.get("/operations/delay-weeks/2027-W53/code-reviews", headers=H).status_code == 404


def test_the_weeks_hold_the_same_departures_on_every_day_of_the_week():
    for n in range(7):
        today = date(2027, 2, 1) + timedelta(days=n)
        weeks: dict = {}
        for x in build_delay(today)["op_delayed_departures"].values():
            weeks.setdefault(x["week"], []).append(x["id"])
        assert weeks == {"2027-W04": ["DLY-7101", "DLY-7102", "DLY-7103", "DLY-7104"],
                         "2027-W03": ["DLY-7111", "DLY-7112", "DLY-7113"],
                         "2027-W02": ["DLY-7121", "DLY-7122", "DLY-7123"]}, today


def test_a_week_with_nothing_to_count_says_so(client, store):
    held = store.data["op_delayed_departures"]
    for did in ("DLY-7121", "DLY-7122"):
        held.pop(did)
    worked = read(client, "2026-W46")["added_by_the_system"]
    assert worked["rows"] == [] and worked["standings_sentence"] == "No delay to code."
    assert worked["detail"] == "No delay to count by cause or by station."
