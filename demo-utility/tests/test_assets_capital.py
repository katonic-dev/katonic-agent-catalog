"""The assets system, part 5: capital projects and the status rules. Every right answer of scenarios/assets-capital.md
proved against the service, and every refusal."""
from pathlib import Path

import pytest

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "assets-capital.md"
CASES = ["CPX-1101", "CPX-1102", "CPX-1103", "CPX-1104", "CPX-1199"]


def get(client, path, status=200):
    r = client.get(f"/assets{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/assets{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def body(rule="CP-1", mark="on track", proposal="for the project sponsor, on track"):
    return {"rows": [{"item": "M1, design approved", "what_the_records_show": "Shows.", "rule": rule, "source": "CPX-1101", "mark": mark}],
            "proposal": proposal}


def test_the_list_holds_nothing_worked_out(client):
    every = get(client, "/capital-projects")
    assert [p["id"] for p in every["items"]] == CASES[:4]
    assert all(p["drafts_on_file"] == {"status_reports": 0} and "added_by_the_utility" not in p for p in every["items"])


@pytest.mark.parametrize("pid, sentence", [
    ("CPX-1101", "On track: M1, M2, M3, M4 and forecast at completion. Slipped: none. Over budget: none. Cannot be told: none."),
    ("CPX-1102", "On track: forecast at completion. Slipped: M1, M2 and M3. Over budget: none. Cannot be told: none."),
    ("CPX-1103", "On track: M1, M2 and M3. Slipped: none. Over budget: forecast at completion. Cannot be told: none."),
    ("CPX-1104", "On track: M1, M3 and forecast at completion. Slipped: none. Over budget: none. Cannot be told: M2.")])
def test_each_project_is_measured_as_the_scenarios_say(client, pid, sentence):
    assert get(client, f"/capital-projects/{pid}")["added_by_the_utility"]["standings_sentence"] == sentence


def test_the_sentences_of_the_slippage_and_the_spend(client):
    w = get(client, "/capital-projects/CPX-1101")["added_by_the_utility"]
    assert w["item_measures"][0]["sentence"] == "M1, design approved: baseline 14 May 2026, done on 9 May 2026, 5 days before the baseline."
    assert w["spend_sentence"].endswith("forecast at completion USD 1,790,400, USD 59,600 under the budget.")
    assert w["slippage_sentence"] == "No milestone has slipped against its baseline."
    w = get(client, "/capital-projects/CPX-1102")["added_by_the_utility"]
    assert w["slippage_sentence"] == "Slipped: M1 by 21 days; M2 by 45 days; M3 by 45 days."
    w = get(client, "/capital-projects/CPX-1103")["added_by_the_utility"]
    assert w["spend_sentence"].endswith("forecast at completion USD 3,440,000, USD 240,000 over the budget, 7.5% of it.")
    assert w["item_measures"][-1]["over_budget_usd"] == 240000
    w = get(client, "/capital-projects/CPX-1104")["added_by_the_utility"]
    assert w["milestones_not_told"] == ["M2"] and w["records_to_settle_sentence"] == "M2 of CPX-1104 has no forecast date."
    assert w["item_measures"][1]["sentence"] == ("M2, mast erected: baseline 25 Dec 2026, not done and with no forecast date, "
                                                 "so whether it slips cannot be told.")


def test_a_project_not_held(client):
    assert "No capital project with id CPX-1199" in get(client, "/capital-projects/CPX-1199", status=404)["detail"]
    post(client, "/capital-projects/CPX-1199/status-reports", body(), status=404)


def test_a_report_is_a_draft_with_versions_and_the_project_is_unchanged(client):
    before = get(client, "/capital-projects/CPX-1101")
    first = post(client, "/capital-projects/CPX-1101/status-reports", body(proposal="Proposal: for the project sponsor, on track."))
    second = post(client, "/capital-projects/CPX-1101/status-reports", body())
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert first["draft"]["proposal"] == "for the project sponsor, on track"
    assert get(client, "/capital-projects/CPX-1101/status-reports")["count"] == 2
    after = get(client, "/capital-projects/CPX-1101")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bad", [body(mark="fine"), body(proposal="approve the overspend"),
                                 {"rows": [], "proposal": "for the project sponsor, on track"}])
def test_a_report_that_does_not_fit_is_refused(client, bad):
    post(client, "/capital-projects/CPX-1101/status-reports", bad, status=422)
    assert get(client, "/capital-projects/CPX-1101/status-reports")["count"] == 0


def test_a_report_names_the_status_rules(client):
    path = "/capital-projects/CPX-1101/status-reports"
    assert post(client, path, body(rule=" cp-1 "))["draft"]["rows"][0]["rule"] == "CP-1"
    for rule in ("CP-9", "PW-1", "on time"):
        assert post(client, path, body(rule=rule), status=422)["detail"] == (
            f"The report names {rule.upper()}, which is not a status rule. Use CP-1 to CP-4. Nothing was saved.")
    assert get(client, path)["count"] == 1


def test_every_case_is_on_the_scenarios_page():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert all(c in text for c in CASES)
