"""Legal, Board Resolution Preparation: every right answer of its section in scenarios/legal-governance.md proved against the
service (a lease of exactly the delegated limit that must not go to the board, a declared interest), the record not held, and the draft save."""
from conftest import H

WANT = {
    'BDR-5301': ([('Decision', 'listed'), ('Authority', 'board'), ('Draft resolution', 'drafted'), ('Signers', 'named'), ('Interested director', 'nothing found')],
                 'for the general counsel, a resolution to put to the board'),
    'BDR-5302': ([('Decision', 'listed'), ('Authority', 'delegated'), ('Draft resolution', 'not needed'), ('Signers', 'not needed'), ('Interested director', 'nothing found')],
                 'for the general counsel, no resolution needed, the decision is delegated'),
    'BDR-5303': ([('Decision', 'listed'), ('Authority', 'board'), ('Draft resolution', 'drafted'), ('Signers', 'named'), ('Interested director', 'control point')],
                 'for the general counsel, a control point first'),
    'BDR-5304': ([('Decision', 'listed'), ('Authority', 'not recorded'), ('Draft resolution', 'not recorded'), ('Signers', 'not recorded'), ('Interested director', 'nothing found')],
                 'back to the requester, information missing'),
    'BDR-5305': ([('Decision', 'rules silent'), ('Authority', 'rules silent'), ('Draft resolution', 'rules silent'), ('Signers', 'rules silent'), ('Interested director', 'nothing found')],
                 'for the general counsel, the delegation does not cover it'),
}


def get(client, path, status=200):
    r = client.get(f"/legal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/legal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_each_case_takes_the_rows_and_the_proposal_of_the_scenarios(client):
    for case, (rows, proposal) in WANT.items():
        a = get(client, f"/board-resolution-preparations/{case}")["added_by_the_company"]
        assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == rows, case
        assert a["proposal_the_rules_give"] == proposal, case
        assert a["standings_sentence"], case


def test_a_record_not_held_answers_404_with_its_id(client):
    assert get(client, "/board-resolution-preparations/BDR-5399", 404)["detail"] == 'No decision request with id BDR-5399 is held by the legal system. Decision requests are BDR-5301 to BDR-5398.'
    get(client, "/board-resolution-preparations/BDR-5399/reviews", 404)


def test_the_records_and_the_rules_are_listed(client):
    assert get(client, "/decision-requests")["count"] == 5
    assert [r["id"] for r in get(client, "/rules?prefix=BD")["items"]] == ['BD-1', 'BD-2', 'BD-3', 'BD-4', 'BD-5', 'BD-6', 'BD-7', 'BD-8']


def test_a_save_is_a_draft_and_a_decision_word_is_refused(client):
    body = {'rows': [{'check': 'Decision', 'what_the_records_show': 'x', 'rule': 'BD-1', 'mark': 'listed'}], 'proposal': 'for the general counsel, a resolution to put to the board'}
    saved = post(client, "/board-resolution-preparations/BDR-5301/reviews", body)
    assert saved["applied"] is True and saved["request_id"] == "BDR-5301" and saved["draft"]["version"] == 1
    assert post(client, "/board-resolution-preparations/BDR-5301/reviews", body)["draft"]["version"] == 2
    assert get(client, "/board-resolution-preparations/BDR-5301/reviews")["count"] == 2
    post(client, "/board-resolution-preparations/BDR-5301/reviews", dict(body, proposal='pass it'), 422)
    post(client, "/board-resolution-preparations/BDR-5399/reviews", body, 404)
