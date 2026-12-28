"""The customer system, part 2: accounts proposed for disconnection and the protection rules. Every right answer of
scenarios/customer-disconnection.md proved against the service, and every refusal."""
from pathlib import Path

import pytest

from conftest import H

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios" / "customer-disconnection.md"
CASES = ["DCN-4101", "DCN-4102", "DCN-4103", "DCN-4104", "DCN-4105", "DCN-4199"]


def get(client, path, status=200):
    r = client.get(f"/customer{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/customer{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def body(mark="clear", proposal="for the credit manager, no protection found"):
    return {"rows": [{"rule": "DR-1", "what_the_records_show": "Shows.", "source": "DCN-4101", "mark": mark}], "proposal": proposal}


def test_the_list_of_proposals(client):
    every = get(client, "/disconnection-proposals")
    assert [p["id"] for p in every["items"]] == CASES[:5]
    assert all(p["drafts_on_file"] == {"disconnection_reviews": 0} and "added_by_the_utility" not in p for p in every["items"])


@pytest.mark.parametrize("pid, sentence", [
    ("DCN-4101", "Clear: DR-1, DR-2, DR-3 and DR-4. Protected: none. Notice short: none. Cannot be told: none."),
    ("DCN-4102", "Clear: DR-2, DR-3 and DR-4. Protected: DR-1. Notice short: none. Cannot be told: none."),
    ("DCN-4103", "Clear: DR-1, DR-2 and DR-4. Protected: DR-3. Notice short: none. Cannot be told: none."),
    ("DCN-4104", "Clear: DR-1, DR-2 and DR-3. Protected: none. Notice short: DR-4. Cannot be told: none."),
    ("DCN-4105", "Clear: DR-2, DR-3 and DR-4. Protected: none. Notice short: none. Cannot be told: DR-1.")])
def test_each_proposal_is_measured_as_the_scenarios_say(client, pid, sentence):
    assert get(client, f"/disconnection-proposals/{pid}")["added_by_the_utility"]["standings_sentence"] == sentence
    assert sentence in SCENARIOS.read_text(encoding="utf-8")


def test_the_sentences_that_turn_on_a_date(client):
    m = get(client, "/disconnection-proposals/DCN-4104")["added_by_the_utility"]["rule_measures"][3]
    assert m["sentence"] == ("The reminder went on 31 Oct 2026 and the final notice on 22 Nov 2026, 11 days before the proposed "
                             "date of 3 Dec 2026; DR-4 asks for at least 14 days.")
    m = get(client, "/disconnection-proposals/DCN-4101")["added_by_the_utility"]["rule_measures"][1]
    assert m["standing"] == "clear" and "2 of 4 instalments due were missed" in m["sentence"]


def test_a_proposal_not_held(client):
    assert "No disconnection proposal with id DCN-4199" in get(client, "/disconnection-proposals/DCN-4199", status=404)["detail"]
    post(client, "/disconnection-proposals/DCN-4199/reviews", body(), status=404)


def test_a_review_is_a_draft_with_versions_and_the_proposal_is_unchanged(client):
    before = get(client, "/disconnection-proposals/DCN-4101")
    first = post(client, "/disconnection-proposals/DCN-4101/reviews", body(proposal="Proposal: for the credit manager, no protection found."))
    second = post(client, "/disconnection-proposals/DCN-4101/reviews", body())
    assert first["draft"]["version"] == 1 and second["draft"]["version"] == 2
    assert first["draft"]["proposal"] == "for the credit manager, no protection found"
    after = get(client, "/disconnection-proposals/DCN-4101")
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bad", [body(mark="disconnect"), body(proposal="go ahead"), {"rows": [], "proposal": "for the credit manager, no protection found"}])
def test_a_review_that_does_not_fit_is_refused(client, bad):
    post(client, "/disconnection-proposals/DCN-4101/reviews", bad, status=422)
    assert get(client, "/disconnection-proposals/DCN-4101/reviews")["count"] == 0


def test_a_review_names_the_protection_rules(client):
    path = "/disconnection-proposals/DCN-4101/reviews"
    sent = body()
    sent["rows"][0]["rule"] = " dr-1 "
    assert post(client, path, sent)["draft"]["rows"][0]["rule"] == "DR-1"
    for rule in ("DR-5", "TS-12", "life support"):
        sent["rows"][0]["rule"] = rule
        assert post(client, path, sent, status=422)["detail"] == (
            f"The review names {rule.upper()}, which is not a protection rule. Use DR-1 to DR-4. Nothing was saved.")
    assert get(client, path)["count"] == 1


def test_every_case_is_on_the_scenarios_page():
    text = SCENARIOS.read_text(encoding="utf-8")
    assert all(c in text for c in CASES)
    for words in ("decide_disconnection_proposal", "register-answer", "STF-213", "(AU-5)", "The first working day after the proposed date that keeps DR-4 is 7 Dec 2026."):
        assert words in text, words


def test_the_page_says_what_of_the_service_terms_the_rules_do_not_check(client):
    terms = client.get("/customer/tariff-sections/TS-12", headers=H).json()["text"]
    assert "10 working days" in terms and "hardship register" in terms and "team leader" in terms
    proposal = get(client, "/disconnection-proposals/DCN-4101")
    assert "hardship" not in str(proposal) and "TS-12" not in str(proposal)
    line = next(x for x in SCENARIOS.read_text(encoding="utf-8").splitlines() if "TS-12" in x)
    for words in ("10 working days", "hardship register", "arrangement request", "team leader", "14 days", "credit manager"):
        assert words in line, words
