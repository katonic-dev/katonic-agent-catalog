"""The records system, the part Advising Appointment Brief reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "ADA-7901": {
        "ADB-1": "on track",
        "ADB-2": "deadlines due",
        "ADB-3": "no hold",
        "ADB-4": "requests open"
    },
    "ADA-7902": {
        "ADB-1": "credits short",
        "ADB-2": "deadlines due",
        "ADB-3": "hold",
        "ADB-4": "requests open"
    },
    "ADA-7903": {
        "ADB-1": "on track",
        "ADB-2": "none due",
        "ADB-3": "no hold",
        "ADB-4": "none open"
    },
    "ADA-7904": {
        "ADB-1": "cannot tell",
        "ADB-2": "deadlines due",
        "ADB-3": "hold",
        "ADB-4": "requests open"
    },
    "ADA-7905": {
        "ADB-1": "on track",
        "ADB-2": "deadlines due",
        "ADB-3": "no hold",
        "ADB-4": "requests open"
    }
}


def review(client, ident):
    return client.get("/records/advising/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/advising/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['ADB-1', 'ADB-2', 'ADB-3', 'ADB-4', 'ADB-5']


def test_a_advising_appointment_not_held_is_a_404(client):
    r = client.get("/records/advising/%s/review" % "ADA-7999", headers=H)
    assert r.status_code == 404 and "No advising appointment with id ADA-7999." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/advising/%s/review" % "ADA-7901", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'on track'}],
            "proposal": 'for the advisor, the brief ready', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/advising/%s/briefs" % "ADA-7901", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/advising/%s/briefs" % "ADA-7901", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/advising/%s/review" % "ADA-7901", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/advising/%s/briefs" % "ADA-7901", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
