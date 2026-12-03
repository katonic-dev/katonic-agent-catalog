"""The customs system: Customs Hold Summary's records and the rules HS-1 to HS-6. Every right answer of
scenarios/customs-holds.md proved against the service, the limits that must not fire, the draft and the 404."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, rid):
    return get(client, "/customs/hold-accounts/%s/summary" % rid)["added_by_the_operator"]


def test_the_operations_of_chs(client):
    doc = client.get("/customs/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = ['get_customs_hold_summary', 'get_hold_account', 'get_hold_rules', 'list_customs_hold_summaries', 'list_hold_accounts', 'save_customs_hold_summary']
    assert set(mine) <= set(ops)
    assert [o for o in mine if ops[o][0] == "post"] == ["save_customs_hold_summary"] and ops["save_customs_hold_summary"][1].endswith("(draft)")
    rules = get(client, "/customs/hold-rules")
    assert [r["id"] for r in rules["items"]] == ['HS-1', 'HS-2', 'HS-3', 'HS-4', 'HS-5', 'HS-6']


def test_chs_csa_6401(client):
    a = worked(client, "CSA-6401")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('ILVU 640101 1 entry E-2611-0411', 'released'), ('ILVU 640112 0 entry E-2611-0419', 'released')]
    assert a["proposal_the_rules_give"] == "for the customer service officer, nothing on hold to report"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['Quellmoor Seafoods', '30 Nov 2026', 'certificate of origin', 'Released: 2.']:
        assert phrase in text, phrase


def test_chs_csa_6402(client):
    a = worked(client, "CSA-6402")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('ILVU 640123 8 entry E-2611-0420', 'open'), ('ILVU 640134 6 entry E-2611-0433', 'open'), ('ILVU 640145 4 entry E-2611-0434', 'open'), ('ILVU 640156 2 entry E-2611-0402', 'released')]
    assert a["proposal_the_rules_give"] == "for the customer service officer, a summary of open holds ready to send"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['Pellbury Agri Supplies', 'exactly 10 days, which is not aged', 'documents missing 1 (oldest 10 days)', 'examination 2 (oldest 4 days)']:
        assert phrase in text, phrase


def test_chs_csa_6403(client):
    a = worked(client, "CSA-6403")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('ILVU 640167 0 entry E-2611-0398', 'aged over 10 days'), ('ILVU 640178 9 entry E-2611-0440', 'open')]
    assert a["proposal_the_rules_give"] == "for the customer service officer, holds aged over 10 days to raise first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['Brannock Tile Supply', 'open 14 days, more than 10 days', 'import permit for floor tiles', 'permit needed 1 (oldest 14 days)']:
        assert phrase in text, phrase


def test_chs_csa_6404(client):
    a = worked(client, "CSA-6404")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('ILVU 640189 7 entry E-2611-0444', 'cannot tell'), ('ILVU 640190 0 entry E-2611-0445', 'open')]
    assert a["proposal_the_rules_give"] == "for the customer service officer, hold records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['Fenwold Interiors', 'no reason is recorded']:
        assert phrase in text, phrase


def test_chs_csa_6405(client):
    a = worked(client, "CSA-6405")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('ILVU 640200 2 entry E-2611-0450', 'rules silent'), ('ILVU 640211 0 entry E-2611-0451', 'open')]
    assert a["proposal_the_rules_give"] == "for the customer service officer, hold records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['Corrow Cycles', 'the reason is not on the customs list', 'commercial invoice']:
        assert phrase in text, phrase


def test_chs_not_held_the_list_and_the_draft(client):
    assert "CSA-6499" in get(client, "/customs/hold-accounts/%s/summary" % "CSA-6499", 404)["detail"]
    assert get(client, "/customs/hold-accounts")["count"] == 5
    before = copy.deepcopy(get(client, "/customs/hold-accounts/%s" % "CSA-6401"))
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "rule": "HS-1",
                       "mark": "RELEASED"}], "proposal": "Proposal: for the customer service officer, nothing on hold to report."}
    r = client.post("/customs/hold-accounts/%s/hold-summaries" % "CSA-6401", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = get(client, "/customs/hold-accounts/%s" % "CSA-6401")
    assert after["drafts_on_file"] != before["drafts_on_file"]
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/customs/hold-accounts/%s/hold-summaries" % "CSA-6401")["count"] == 1
    assert client.post("/customs/hold-accounts/%s/hold-summaries" % "CSA-6401", headers=H, json={**body, "proposal": "act on it"}).status_code == 422
