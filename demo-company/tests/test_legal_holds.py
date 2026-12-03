"""Legal, Litigation Hold Check: every right answer of its section in scenarios/legal-governance.md proved against the
service (an acknowledgement awaited exactly 7 days that must not be chased, a custodian list not on record), the record not held, and the draft save."""
from conftest import H

WANT = {
    'LHN-5201': ([('EMP-3033 Fergus Wainhouse, warehouse manager', 'acknowledged'), ('EMP-3034 Linnea Torbett, warehouse supervisor', 'acknowledged'), ('EMP-3035 Hamish Corrigall, warehouse operative', 'acknowledged')],
                 'for disputes counsel, every custodian has acknowledged'),
    'LHN-5202': ([('EMP-3024 Leopold Harnett, production manager', 'acknowledged'), ('EMP-3028 Sorrel Haverly, quality manager', 'not notified'), ('EMP-3030 Beatrix Mowbray, engineering manager', 'acknowledged')],
                 'for disputes counsel, custodians not notified'),
    'LHN-5203': ([('EMP-3046 Ronan Gilchrest, installation manager', 'acknowledged'), ('EMP-3047 Elodie Sparrowe, installation engineer', 'not acknowledged'), ('EMP-3050 Cormick Bale, field maintenance manager', 'acknowledged')],
                 'for disputes counsel, acknowledgements to chase'),
    'LHN-5204': ([('EMP-3036 Viggo Larkspur, transport manager', 'acknowledged'), ('EMP-3037 Della Moorcroft, driver', 'awaiting')],
                 'for disputes counsel, acknowledgements awaited'),
    'LHN-5205': ([('Custodian list', 'not recorded')],
                 'for disputes counsel, the custodian list is not on record'),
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
        a = get(client, f"/litigation-hold-checks/{case}")["added_by_the_company"]
        assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == rows, case
        assert a["proposal_the_rules_give"] == proposal, case
        assert a["standings_sentence"], case


def test_a_record_not_held_answers_404_with_its_id(client):
    assert get(client, "/litigation-hold-checks/LHN-5299", 404)["detail"] == 'No hold notice with id LHN-5299 is held by the legal system. Hold notices are LHN-5201 to LHN-5298.'
    get(client, "/litigation-hold-checks/LHN-5299/reviews", 404)


def test_the_records_and_the_rules_are_listed(client):
    assert get(client, "/hold-notices")["count"] == 5
    assert [r["id"] for r in get(client, "/rules?prefix=LH")["items"]] == ['LH-1', 'LH-2', 'LH-3', 'LH-4', 'LH-5']


def test_a_save_is_a_draft_and_a_decision_word_is_refused(client):
    body = {'rows': [{'check': 'EMP-3024 Leopold Harnett, production manager', 'what_the_records_show': 'x', 'rule': 'LH-1', 'mark': 'acknowledged'}], 'proposal': 'for disputes counsel, custodians not notified'}
    saved = post(client, "/litigation-hold-checks/LHN-5202/reviews", body)
    assert saved["applied"] is True and saved["hold_id"] == "LHN-5202" and saved["draft"]["version"] == 1
    assert post(client, "/litigation-hold-checks/LHN-5202/reviews", body)["draft"]["version"] == 2
    assert get(client, "/litigation-hold-checks/LHN-5202/reviews")["count"] == 2
    post(client, "/litigation-hold-checks/LHN-5202/reviews", dict(body, proposal='chase them'), 422)
    post(client, "/litigation-hold-checks/LHN-5299/reviews", body, 404)
