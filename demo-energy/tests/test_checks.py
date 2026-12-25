"""Every check the company serves: the proposal the rules give for each case, a draft that is saved and listed and changes
nothing else, a save that is refused for a word that is not a mark, and an id the system does not hold.

Each agent adds its row to CHECKS in check_cases.py: the case read's path, each case with the proposal its rules give, and an id not held.
The rows of each case are proved, sentence by sentence, by the agent's step test.
"""
import pytest

from conftest import H

from check_cases import CHECKS  # noqa: E402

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


@pytest.mark.parametrize("name", list(CHECKS))
def test_a_blank_check_or_sentence_is_refused_and_a_blank_author_is_the_agent(client, name):
    path, cases, _ = CHECKS[name]
    ident = next(iter(cases))
    w = client.get(path % ident, headers=H).json()["added_by_the_company"]
    m = w["rule_measures"][0]
    row = {"check": m["item"], "what_the_records_show": m["sentence"], "mark": m["standing"]}
    body = {"proposal": w["proposal_the_rules_give"], "drafted_by": "   "}
    for field in ("check", "what_the_records_show"):
        sent = {**body, "rows": [{**row, field: "  "}]}
        assert client.post(path % ident + "/drafts", headers=H, json=sent).status_code == 422, field
    assert client.get(path % ident + "/drafts", headers=H).json()["count"] == 0
    saved = client.post(path % ident + "/drafts", headers=H, json={**body, "rows": [row]})
    assert saved.status_code == 200 and saved.json()["draft"]["drafted_by"] == "agent"


# signs nobody sees: spaces of other kinds, zero-width signs, a text-direction mark, empty letters, an accent on nothing
UNSEEN = [chr(n) for n in (0x20, 0x09, 0xA0, 0x3000, 0x200B, 0x200D, 0x2060, 0xFEFF, 0xAD, 0x202E, 0x115F, 0x2800, 0x3164, 0xFFA0, 0x034F)]


@pytest.mark.parametrize("sign", UNSEEN + ["".join(UNSEEN)], ids=ascii)
def test_a_text_of_signs_nobody_sees_is_blank(client, sign):
    path = CHECKS["permit_review"][0] % "PTW-4101" + "/drafts"
    row = {"check": "Task risk assessment", "what_the_records_show": "TRA-4101 is attached.", "mark": "met"}
    body = {"proposal": "for the area authority, ready for review", "drafted_by": sign}
    for field in ("check", "what_the_records_show"):
        assert client.post(path, headers=H, json={**body, "rows": [{**row, field: sign}]}).status_code == 422, field
    assert client.get(path, headers=H).json()["count"] == 0
    saved = client.post(path, headers=H, json={**body, "rows": [{**row, "source": "-"}]})
    assert saved.status_code == 200 and saved.json()["draft"]["drafted_by"] == "agent"
    kept = client.post(path, headers=H, json={**body, "drafted_by": " Zo\u00eb \u738b ", "rows": [{**row, "what_the_records_show": "-"}]})
    assert kept.status_code == 200 and kept.json()["draft"]["drafted_by"] == "Zo\u00eb \u738b"
