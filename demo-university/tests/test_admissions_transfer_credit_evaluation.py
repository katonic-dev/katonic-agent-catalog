"""The admissions system, the part Transfer Credit Evaluation Pack reads: held to SCENARIOS.md."""
import re
from pathlib import Path

from conftest import H

from uni_demo.systems.admissions_transfer import PROPOSALS

EXPECTED = {
    "TCR-6201": {
        "BWC 110": "proposed match",
        "BWC 120": "proposed match",
        "BWC 130": "proposed match",
        "TCE-5": "within the limit"
    },
    "TCR-6202": {
        "TIT 201": "proposed match",
        "TIT 205": "not met",
        "TIT 220": "not in the table",
        "TCE-5": "within the limit"
    },
    "TCR-6203": {
        "TIT 201": "proposed match",
        "TIT 210": "cannot tell",
        "TCE-5": "within the limit"
    },
    "TCR-6204": {
        "BWC 110": "proposed match",
        "BWC 120": "rules silent",
        "TCE-5": "within the limit"
    },
    "TCR-6205": {
        "CVC 101": "proposed match",
        "CVC 102": "proposed match",
        "CVC 103": "proposed match",
        "CVC 104": "proposed match",
        "CVC 105": "proposed match",
        "CVC 106": "proposed match",
        "TCE-5": "over the limit"
    }
}


def review(client, ident):
    return client.get("/admissions/transfer-credit/requests/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/admissions/transfer-credit/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['TCE-1', 'TCE-2', 'TCE-3', 'TCE-4', 'TCE-5', 'TCE-6']


def test_a_transfer_credit_request_not_held_is_a_404(client):
    r = client.get("/admissions/transfer-credit/requests/%s/review" % "TCR-6299", headers=H)
    assert r.status_code == 404 and "No transfer credit request with id TCR-6299." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/admissions/transfer-credit/requests/%s/review" % "TCR-6201", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'proposed match'}],
            "proposal": 'for the registrar, every course has a proposed match', "summary": "", "drafted_by": "test"}
    saved = client.post("/admissions/transfer-credit/requests/%s/evaluations" % "TCR-6201", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/admissions/transfer-credit/requests/%s/evaluations" % "TCR-6201", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/admissions/transfer-credit/requests/%s/review" % "TCR-6201", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/admissions/transfer-credit/requests/%s/evaluations" % "TCR-6201", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"


def test_the_scenarios_page_lists_each_proposal_once():
    page = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    line = next(x for x in page.splitlines() if x.startswith("Table heading `Draft transfer credit evaluation."))
    assert re.findall("`(for the registrar, [^`]*)`", line) == list(PROPOSALS)
