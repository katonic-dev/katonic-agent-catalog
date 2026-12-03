"""Legal, Power of Attorney Check: every right answer of its section in scenarios/legal-governance.md proved against the
service (an act on the expiry day itself that must not fire, a register entry not held), the record not held, and the draft save."""
from conftest import H

WANT = {
    'POA-5501': ([('Register entry', 'found'), ('In force on the date of the act', 'in force'), ('Scope', 'in scope')],
                 'for corporate counsel, the power covers the act'),
    'POA-5502': ([('Register entry', 'found'), ('In force on the date of the act', 'expired'), ('Scope', 'in scope')],
                 'for corporate counsel, the power has expired'),
    'POA-5503': ([('Register entry', 'found'), ('In force on the date of the act', 'revoked'), ('Scope', 'in scope')],
                 'for corporate counsel, the power is revoked'),
    'POA-5504': ([('Register entry', 'found'), ('In force on the date of the act', 'in force'), ('Scope', 'out of scope')],
                 'for corporate counsel, the act is outside the power'),
    'POA-5505': ([('Register entry', 'not recorded'), ('In force on the date of the act', 'not recorded'), ('Scope', 'not recorded')],
                 'for corporate counsel, the power is not on the register'),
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
        a = get(client, f"/power-of-attorney-checks/{case}")["added_by_the_company"]
        assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == rows, case
        assert a["proposal_the_rules_give"] == proposal, case
        assert a["standings_sentence"], case


def test_a_record_not_held_answers_404_with_its_id(client):
    assert get(client, "/power-of-attorney-checks/POA-5599", 404)["detail"] == 'No power of attorney with id POA-5599 is held by the legal system. Powers of attorney presented are POA-5501 to POA-5598.'
    get(client, "/power-of-attorney-checks/POA-5599/reviews", 404)


def test_the_records_and_the_rules_are_listed(client):
    assert get(client, "/power-register")["count"] == 4
    assert [r["id"] for r in get(client, "/rules?prefix=PA")["items"]] == ['PA-1', 'PA-2', 'PA-3', 'PA-4', 'PA-5', 'PA-6']


def test_a_save_is_a_draft_and_a_decision_word_is_refused(client):
    body = {'rows': [{'check': 'Register entry', 'what_the_records_show': 'x', 'rule': 'PA-1', 'mark': 'found'}], 'proposal': 'for corporate counsel, the power covers the act'}
    saved = post(client, "/power-of-attorney-checks/POA-5501/reviews", body)
    assert saved["applied"] is True and saved["poa_id"] == "POA-5501" and saved["draft"]["version"] == 1
    assert post(client, "/power-of-attorney-checks/POA-5501/reviews", body)["draft"]["version"] == 2
    assert get(client, "/power-of-attorney-checks/POA-5501/reviews")["count"] == 2
    post(client, "/power-of-attorney-checks/POA-5501/reviews", dict(body, proposal='let it go ahead'), 422)
    post(client, "/power-of-attorney-checks/POA-5599/reviews", body, 404)
