"""The access system's outpatient weeks: the rules NS-1 to NS-4, the review read of each week, the saved reviews and the
refusals. Every right answer of scenarios/access-noshow.md proved against the service."""
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/access{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/access{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, day):
    return [(r["item"].split(":")[0], r["standing"])
            for r in get(client, f"/outpatient-weeks/{day}/no-show-review")["added_by_the_organisation"]["rows"]]


def test_the_rules_the_weeks_and_the_appointments(client):
    assert [r["id"] for r in get(client, "/no-show-rules")["items"]] == ["NS-1", "NS-2", "NS-3", "NS-4"]
    assert [w["id"] for w in get(client, "/outpatient-weeks")["items"]] == ["2026-10-19", "2026-11-02", "2026-11-09",
                                                                           "2026-11-16", "2026-11-23"]
    assert get(client, "/outpatient-appointments")["count"] == 13
    assert [a["id"] for a in get(client, "/outpatient-appointments?patient_id=PAT-1103")["items"]] == ["OPA-7301", "OPA-7309"]


def test_each_week_measured_as_the_scenarios_say(client):
    assert standings(client, "2026-11-02") == [("OPA-7304", "not counted"), ("OPA-7305", "not counted")]
    assert standings(client, "2026-11-09") == [("OPA-7306", "rebook"), ("OPA-7307", "rebook")]
    assert standings(client, "2026-11-16") == [("OPA-7309", "discharge threshold"), ("OPA-7310", "rebook")]
    assert standings(client, "2026-11-23") == [("OPA-7312", "cannot tell"), ("OPA-7313", "not counted")]
    assert standings(client, "2026-10-19") == [("OPA-7301", "rebook"), ("OPA-7302", "rebook")]


def test_any_day_of_a_week_reads_its_monday(client):
    for day in ("2026-11-16", "2026-11-22", "16 Nov 2026", "19 November 2026"):
        b = get(client, f"/outpatient-weeks/{day}/no-show-review")
        assert b["id"] == "2026-11-16" and b["added_by_the_organisation"]["week_written_out"] == "16 Nov 2026 to 22 Nov 2026"


def test_the_child_and_the_threshold_on_their_facts(client):
    rows = get(client, "/outpatient-weeks/2026-11-16/no-show-review")["added_by_the_organisation"]["rows"]
    assert rows[0]["facts"]["previous_missed_id"] == "OPA-7301" and rows[0]["facts"]["age"] >= 16
    assert rows[1]["facts"]["age"] == 11 and rows[1]["source"] == "OPA-7310; OPA-7302"
    assert "The patient is 11, under 16, so never at the discharge threshold" in rows[1]["sentence"]


def test_the_last_week_of_the_calendar_is_a_404(client):
    for path in ("no-show-review", "no-show-reviews"):
        b = get(client, f"/outpatient-weeks/9999-12-31/{path}", 404)
        assert "holds no outpatient clinic in the week of 27 Dec 9999 to 31 Dec 9999." in b["detail"]


def test_a_week_with_no_clinic_or_no_date_is_a_404(client):
    b = get(client, "/outpatient-weeks/2027-01-06/no-show-review", 404)
    assert b["detail"] == ("No outpatient week with id 2027-01-04. The access system holds no outpatient clinic in the week of "
                           "4 Jan 2027 to 10 Jan 2027. Nothing else was looked up and nothing was saved.")
    assert "That is not a date." in get(client, "/outpatient-weeks/last week/no-show-review", 404)["detail"]


def test_a_save_is_a_draft_with_versions_and_refuses_a_word_it_does_not_hold(client, store):
    body = {"rows": [{"item": "OPA-7306", "what_the_records_show": "Missed.", "mark": "rebook"}],
            "proposal": "for the outpatient manager, patients to rebook"}
    first = post(client, "/outpatient-weeks/10 Nov 2026/no-show-reviews", body)
    assert first["week"] == "2026-11-09" and first["draft"]["version"] == 1
    post(client, "/outpatient-weeks/2026-11-09/no-show-reviews", {**body, "proposal": "discharge them all"}, 422)
    assert get(client, "/outpatient-weeks/2026-11-09/no-show-reviews")["count"] == 1
    client.post("/admin/reset/access", headers=H)
    assert store.data == build_all(TODAY_D)


def test_the_scenarios_section_holds_every_case():
    text = (ROOT / "scenarios" / "access-noshow.md").read_text(encoding="utf-8")
    for case in ["OPA-73%02d" % n for n in range(1, 14)] + ["NS-1", "NS-4", "4 Jan 2027", "16 Nov 2026"]:
        assert case in text, case
