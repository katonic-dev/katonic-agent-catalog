"""Legal, Vendor Data Processing Agreement Check: every right answer of its section in scenarios/legal-governance.md proved against the
service (clauses matched by heading in another order, terms received with no clause), the record not held, and the draft save."""
from conftest import H

WANT = {
    'DPA-5601': ([('RDC-1 Processing on instructions', 'as required'), ('RDC-2 Confidentiality', 'as required'), ('RDC-3 Security', 'as required'), ('RDC-4 Sub-processors', 'as required'), ('RDC-5 Breach notice', 'as required'), ('RDC-6 Audit', 'as required'), ('RDC-7 Return and deletion', 'as required')],
                 'for privacy counsel, the terms hold every required clause'),
    'DPA-5602': ([('RDC-1 Processing on instructions', 'as required'), ('RDC-2 Confidentiality', 'as required'), ('RDC-3 Security', 'as required'), ('RDC-4 Sub-processors', 'as required'), ('RDC-5 Breach notice', 'as required'), ('RDC-6 Audit', 'missing'), ('RDC-7 Return and deletion', 'as required')],
                 'for privacy counsel, required clauses missing'),
    'DPA-5603': ([('RDC-1 Processing on instructions', 'as required'), ('RDC-2 Confidentiality', 'as required'), ('RDC-3 Security', 'as required'), ('RDC-4 Sub-processors', 'altered'), ('RDC-5 Breach notice', 'altered'), ('RDC-6 Audit', 'as required'), ('RDC-7 Return and deletion', 'as required')],
                 'for privacy counsel, clauses altered'),
    'DPA-5604': ([('Terms received', 'not recorded')],
                 'for privacy counsel, the terms are not on record'),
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
        a = get(client, f"/vendor-dpa-checks/{case}")["added_by_the_company"]
        assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == rows, case
        assert a["proposal_the_rules_give"] == proposal, case
        assert a["standings_sentence"], case


def test_a_record_not_held_answers_404_with_its_id(client):
    assert get(client, "/vendor-dpa-checks/DPA-5699", 404)["detail"] == 'No set of vendor data terms with id DPA-5699 is held by the legal system. Vendor data terms are DPA-5601 to DPA-5698.'
    get(client, "/vendor-dpa-checks/DPA-5699/reviews", 404)


def test_the_records_and_the_rules_are_listed(client):
    assert get(client, "/vendor-data-terms")["count"] == 4
    assert [r["id"] for r in get(client, "/rules?prefix=DP")["items"]] == ['DP-1', 'DP-2', 'DP-3', 'DP-4', 'DP-5', 'DP-6']


def test_a_save_is_a_draft_and_a_decision_word_is_refused(client):
    body = {'rows': [{'check': 'RDC-1 Processing on instructions', 'what_the_records_show': 'x', 'rule': 'DP-1', 'mark': 'as required'}], 'proposal': 'for privacy counsel, required clauses missing'}
    saved = post(client, "/vendor-dpa-checks/DPA-5602/reviews", body)
    assert saved["applied"] is True and saved["terms_id"] == "DPA-5602" and saved["draft"]["version"] == 1
    assert post(client, "/vendor-dpa-checks/DPA-5602/reviews", body)["draft"]["version"] == 2
    assert get(client, "/vendor-dpa-checks/DPA-5602/reviews")["count"] == 2
    post(client, "/vendor-dpa-checks/DPA-5602/reviews", dict(body, proposal='agree the terms'), 422)
    post(client, "/vendor-dpa-checks/DPA-5699/reviews", body, 404)
