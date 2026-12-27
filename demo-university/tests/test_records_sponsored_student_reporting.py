"""The records system, the part Sponsored Student Reporting Duty List reads: held to SCENARIOS.md."""
from datetime import date, timedelta

from conftest import H

from uni_demo.seed_common import MERIDIA_HOLIDAYS, add_working_days, month_name
from uni_demo.seed_sponsorship import build_sponsorship

EXPECTED = {
    "SPS-7001": {
        "SPE-7011": "report due",
        "SPE-7012": "overdue",
        "SPE-7013": "not reportable"
    },
    "SPS-7002": {
        "SPE-7021": "reported",
        "SPE-7022": "cannot tell"
    },
    "SPS-7003": {
        "SPE-7031": "report due"
    },
    "SPS-7004": {
        "SPE-7041": "reported late"
    },
    "SPS-7005": {
        "SPE-7051": "not reportable"
    }
}


def review(client, ident):
    return client.get("/records/sponsorship/reviews/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/sponsorship/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['SPD-1', 'SPD-2', 'SPD-3', 'SPD-4']


def test_a_reporting_review_not_held_is_a_404(client):
    r = client.get("/records/sponsorship/reviews/%s/review" % "SPS-7099", headers=H)
    assert r.status_code == 404 and "No reporting review with id SPS-7099." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/sponsorship/reviews/%s/review" % "SPS-7001", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'report due'}],
            "proposal": 'for the sponsor compliance officer, nothing to report', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/sponsorship/reviews/%s/lists" % "SPS-7001", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/sponsorship/reviews/%s/lists" % "SPS-7001", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/sponsorship/reviews/%s/review" % "SPS-7001", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/sponsorship/reviews/%s/lists" % "SPS-7001", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"


def test_the_deadline_on_the_day_itself_is_the_next_working_day_on_a_weekend_or_a_holiday():
    for n in range(738):
        today = date(2026, 12, 25) + timedelta(days=n)
        event = build_sponsorship(today)["rc_sponsor_events"]["SPE-7031"]
        due = today
        while due.weekday() > 4 or (due.month, due.day) in MERIDIA_HOLIDAYS:
            due += timedelta(days=1)
        assert add_working_days(event["takes_effect_on"], 10) == due.isoformat(), today
        assert event["takes_effect_on"] < event["recorded_on"] < today.isoformat(), today


def test_a_review_is_for_the_month_its_latest_event_was_recorded_in(client):
    assert client.get("/records/sponsorship/reviews/SPS-7005/review", headers=H).json()["month"] == "October 2026"
    for today in (date(2026, 11, 30), date(2027, 1, 2), date(2027, 2, 10)):
        data = build_sponsorship(today)
        for r in data["rc_sponsor_reviews"].values():
            latest = max(data["rc_sponsor_events"][i]["recorded_on"] for i in r["event_ids"])
            assert r["month"] == month_name(latest[:7]), (today, r["id"])
