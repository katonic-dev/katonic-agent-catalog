"""Every check the company serves: the proposal the rules give for each case, a draft that is saved and listed and changes
nothing else, a save that is refused for a word that is not a mark, and an id the system does not hold.

Each agent adds its row to CHECKS: the case read's path, each case with the proposal its rules give, and an id not held.
The rows of each case are proved, sentence by sentence, by the agent's step test.
"""
import pytest

from conftest import H

CHECKS = {
    "permit_review": ("/operations/permits/%s/review", {
        "PTW-4101": "for the area authority, ready for review",
        "PTW-4102": "for the area authority, items missing before review",
        "PTW-4103": "for the area authority, items missing before review",
        "PTW-4104": "for the area authority, conflicting work to resolve",
        "PTW-4105": "for the area authority, items missing before review",
        "PTW-4106": "for the area authority, the rules are silent",
        "PTW-4110": "for the area authority, conflicting work to resolve",
    }, "PTW-4199"),
}
CASES = [(name, ident, proposal) for name, (_, cases, _) in CHECKS.items() for ident, proposal in cases.items()]


@pytest.mark.parametrize("name, ident, proposal", CASES, ids=[c[1] for c in CASES])
def test_each_case_gives_the_proposal_of_its_rules(client, name, ident, proposal):
    case = client.get(CHECKS[name][0] % ident, headers=H).json()
    worked = case["added_by_the_company"]
    assert worked["proposal_the_rules_give"] == proposal
    assert worked["headline"].startswith(ident) and worked["rule_measures"]
    for m in worked["rule_measures"]:
        assert set(m) == {"item", "rule", "standing", "sentence", "source", "facts"} and m["sentence"].strip()


@pytest.mark.parametrize("name", list(CHECKS))
def test_a_draft_is_saved_listed_and_changes_nothing_else(client, name):
    path, cases, _ = CHECKS[name]
    ident = next(iter(cases))
    before = client.get(path % ident, headers=H).json()
    w = before["added_by_the_company"]
    rows = [{"check": m["item"], "what_the_records_show": m["sentence"], "rule": m["rule"], "source": m["source"],
             "mark": m["standing"].upper()} for m in w["rule_measures"]]
    saved = client.post(path % ident + "/drafts", headers=H, json={"rows": rows, "proposal": "Proposal: " +
                                                                  w["proposal_the_rules_give"] + ".", "drafted_by": "test"})
    assert saved.status_code == 200 and saved.json()["applied"] is True and saved.json()["draft"]["version"] == 1
    assert saved.json()["draft"]["proposal"] == w["proposal_the_rules_give"]
    listed = client.get(path % ident + "/drafts", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["rows"][0]["mark"] == w["rule_measures"][0]["standing"]
    after = client.get(path % ident, headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert list(after["drafts_on_file"].values()) == [1]


@pytest.mark.parametrize("name", list(CHECKS))
def test_a_save_with_a_word_that_is_not_a_mark_is_refused(client, name):
    path, cases, _ = CHECKS[name]
    ident = next(iter(cases))
    w = client.get(path % ident, headers=H).json()["added_by_the_company"]
    bad = [{"check": "x", "what_the_records_show": "x", "mark": "approved"}]
    assert client.post(path % ident + "/drafts", headers=H, json={"rows": bad, "proposal": w["proposal_the_rules_give"]}).status_code == 422
    assert client.post(path % ident + "/drafts", headers=H, json={"rows": [], "proposal": w["proposal_the_rules_give"]}).status_code == 422
    assert client.get(path % ident + "/drafts", headers=H).json()["count"] == 0


@pytest.mark.parametrize("name", list(CHECKS))
def test_an_id_the_system_does_not_hold_is_named_and_nothing_is_saved(client, name):
    path, _, missing = CHECKS[name]
    r = client.get(path % missing, headers=H)
    assert r.status_code == 404 and missing in r.json()["detail"] and "nothing was saved" in r.json()["detail"]
    assert client.post(path % missing + "/drafts", headers=H, json={"rows": [], "proposal": "x"}).status_code in (404, 422)
