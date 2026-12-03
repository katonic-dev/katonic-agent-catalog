"""The engineering system, the part of Safety Report Triage: the safety reports and the criteria SRT-1 to SRT-3. The
right answers of scenarios/engineering.md proved against the service."""
from conftest import H


def read(client, rid, status=200):
    r = client.get(f"/engineering/safety-reports/{rid}/triage", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, rid):
    return list(read(client, rid)["added_by_the_system"]["standing_by_item"].values())


NO = "does not apply"


def test_each_report_gives_the_standings_of_its_scenario(client):
    assert standings(client, "ASR-8101") == [NO, NO, NO]
    assert standings(client, "ASR-8102") == [NO, NO, "applies"]
    assert standings(client, "ASR-8103") == [NO, "applies", "applies"]
    assert standings(client, "ASR-8104") == ["applies", NO, "applies"]
    assert standings(client, "ASR-8105") == ["cannot tell", NO, "cannot tell"]
    assert standings(client, "ASR-8106") == [NO, NO, NO]


def test_the_last_day_to_report_is_due_not_late(client):
    row = read(client, "ASR-8102")["added_by_the_system"]["rows"][2]
    assert row["facts"] == {"last_day": "2026-11-30", "days_left": 0}
    assert "It is due today and not yet late." in row["sentence"]


def test_the_narrative_is_read_by_no_criterion(client):
    case = read(client, "ASR-8106")
    assert "could have killed" in case["narrative"]
    assert all("killed" not in r["sentence"] and "terrifying" not in r["sentence"] for r in case["added_by_the_system"]["rows"])


def test_a_report_that_arrives_is_triaged(client):
    made = client.post("/admin/simulate/safety-report", headers=H).json()
    rid = made["item_id"]
    assert rid == "ASR-8170"
    assert standings(client, rid) == [NO, NO, "applies"]


def test_a_report_not_held_answers_404(client):
    assert read(client, "ASR-8199", 404)["detail"] == (
        "No safety report with id ASR-8199. The engineering system holds no safety report with that id. Nothing else was "
        "looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "ASR-8104")
    body = {"rows": [{"item": "SRT-1 Accident", "what_the_records_show": "x", "mark": "applies"}],
            "proposal": "for the safety manager, an accident to notify", "summary": "s"}
    r = client.post("/engineering/safety-reports/ASR-8104/triages", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "ASR-8104")
    assert after["drafts_on_file"] == {"safety_triages": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
