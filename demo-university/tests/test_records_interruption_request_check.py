"""The records system, the part Interruption of Studies Request Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "IRQ-7101": {
        "ISR-1": "met",
        "ISR-2": "met",
        "ISR-3": "met",
        "ISR-4": "fee effect",
        "ISR-5": "no visa effect"
    },
    "IRQ-7102": {
        "ISR-1": "met",
        "ISR-2": "met",
        "ISR-3": "met",
        "ISR-4": "fee effect",
        "ISR-5": "visa effect"
    },
    "IRQ-7103": {
        "ISR-1": "not met",
        "ISR-2": "met",
        "ISR-3": "met",
        "ISR-4": "fee effect",
        "ISR-5": "no visa effect"
    },
    "IRQ-7104": {
        "ISR-1": "met",
        "ISR-2": "not met",
        "ISR-3": "met",
        "ISR-4": "fee effect",
        "ISR-5": "no visa effect"
    },
    "IRQ-7105": {
        "ISR-1": "met",
        "ISR-2": "met",
        "ISR-3": "cannot tell",
        "ISR-4": "fee effect",
        "ISR-5": "visa effect"
    }
}


def review(client, ident):
    return client.get("/records/interruptions/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/interruptions/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['ISR-1', 'ISR-2', 'ISR-3', 'ISR-4', 'ISR-5']


def test_a_interruption_request_not_held_is_a_404(client):
    r = client.get("/records/interruptions/%s/review" % "IRQ-7199", headers=H)
    assert r.status_code == 404 and "No interruption request with id IRQ-7199." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/interruptions/%s/review" % "IRQ-7101", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'met'}],
            "proposal": 'for the registry officer, every rule met, with the effects listed', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/interruptions/%s/checks" % "IRQ-7101", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/interruptions/%s/checks" % "IRQ-7101", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/interruptions/%s/review" % "IRQ-7101", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/interruptions/%s/checks" % "IRQ-7101", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"


def test_every_interruption_starts_in_the_term_the_finance_system_holds(client, store):
    for r in store.data["rc_interruption_requests"].values():
        term = [t["term"] for t in store.data["fn_terms"] if t["first_day"] <= r["starts_on"] <= t["last_day"]]
        assert term, r["id"]
        assert f"starts in the {term[0]}," in review(client, r["id"])["measures"][3]["sentence"], r["id"]
