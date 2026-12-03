"""Legal, Regulatory Change Impact Note: every right answer of its section in scenarios/legal-governance.md proved against the
service (the 90-day edge, a section no policy covers, a topic off the list), the record not held, and the draft save."""
from conftest import H

WANT = {
    'RGC-5401': ([('In force date', 'later'), ('PLR-5451, Data protection policy', 'touched'), ('PLR-5452, Records retention policy', 'touched')],
                 'for the general counsel, policies to review'),
    'RGC-5402': ([('In force date', 'within 90 days'), ('PLR-5453, Anti-bribery policy', 'touched'), ('PLR-5454, Gifts and hospitality procedure', 'touched')],
                 'for the general counsel, in force within 90 days'),
    'RGC-5403': ([('In force date', 'later'), ('PLR-5458, Employment handbook', 'touched'), ('No policy, section 4', 'no policy')],
                 'for the general counsel, a topic no policy covers'),
    'RGC-5404': ([('In force date', 'not recorded'), ('PLR-5455, Health and safety policy', 'touched')],
                 'for the general counsel, a record is incomplete'),
    'RGC-5405': ([('In force date', 'later'), ('Outside the topic list, section 2', 'rules silent')],
                 'for the general counsel, the rules do not cover it'),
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
        a = get(client, f"/regulatory-change-impacts/{case}")["added_by_the_company"]
        assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == rows, case
        assert a["proposal_the_rules_give"] == proposal, case
        assert a["standings_sentence"], case


def test_a_record_not_held_answers_404_with_its_id(client):
    assert get(client, "/regulatory-change-impacts/RGC-5499", 404)["detail"] == 'No rule change with id RGC-5499 is held by the legal system. Rule changes are RGC-5401 to RGC-5498.'
    get(client, "/regulatory-change-impacts/RGC-5499/reviews", 404)


def test_the_records_and_the_rules_are_listed(client):
    assert get(client, "/rule-changes")["count"] == 5
    assert [r["id"] for r in get(client, "/rules?prefix=RG")["items"]] == ['RG-1', 'RG-2', 'RG-3', 'RG-4', 'RG-5', 'RG-6', 'RG-7']


def test_a_save_is_a_draft_and_a_decision_word_is_refused(client):
    body = {'rows': [{'check': 'In force date', 'what_the_records_show': 'x', 'rule': 'RG-1', 'mark': 'later'}], 'proposal': 'for the general counsel, policies to review'}
    saved = post(client, "/regulatory-change-impacts/RGC-5401/reviews", body)
    assert saved["applied"] is True and saved["change_id"] == "RGC-5401" and saved["draft"]["version"] == 1
    assert post(client, "/regulatory-change-impacts/RGC-5401/reviews", body)["draft"]["version"] == 2
    assert get(client, "/regulatory-change-impacts/RGC-5401/reviews")["count"] == 2
    post(client, "/regulatory-change-impacts/RGC-5401/reviews", dict(body, proposal='change the policy'), 422)
    post(client, "/regulatory-change-impacts/RGC-5499/reviews", body, 404)
