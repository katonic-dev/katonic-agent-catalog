"""The terminal system: Equipment Maintenance Due Check's records and the rules EM-1 to EM-6. Every right answer of
scenarios/terminal-equipment.md proved against the service, the limits that must not fire, the draft and the 404."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, rid):
    return get(client, "/terminal/equipment-groups/%s/maintenance-check" % rid)["added_by_the_operator"]


def test_the_operations_of_emd(client):
    doc = client.get("/terminal/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = ['get_equipment_group', 'get_equipment_maintenance_check', 'get_maintenance_rules', 'list_equipment_groups', 'list_equipment_maintenance_checks', 'save_equipment_maintenance_check']
    assert set(mine) <= set(ops)
    assert [o for o in mine if ops[o][0] == "post"] == ["save_equipment_maintenance_check"] and ops["save_equipment_maintenance_check"][1].endswith("(draft)")
    rules = get(client, "/terminal/maintenance-rules")
    assert [r["id"] for r in rules["items"]] == ['EM-1', 'EM-2', 'EM-3', 'EM-4', 'EM-5', 'EM-6']


def test_emd_eqg_5501(client):
    a = worked(client, "EQG-5501")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('QC-01 quay crane', 'not due'), ('QC-02 quay crane', 'not due'), ('QC-03 quay crane', 'not due')]
    assert a["proposal_the_rules_give"] == "for the maintenance planner, nothing due"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['quay cranes of berths BER-31 and BER-32', 'QC-02', '449 hours', '51 hours left']:
        assert phrase in text, phrase


def test_emd_eqg_5502(client):
    a = worked(client, "EQG-5502")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('SC-11 straddle carrier', 'due'), ('SC-12 straddle carrier', 'due'), ('SC-13 straddle carrier', 'not due')]
    assert a["proposal_the_rules_give"] == "for the maintenance planner, equipment to book for service"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['SC-11', 'exactly on the interval, due, not overdue', 'SC-12', '35 hours left']:
        assert phrase in text, phrase


def test_emd_eqg_5503(client):
    a = worked(client, "EQG-5503")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('TR-21 terminal tractor', 'overdue'), ('TR-22 terminal tractor', 'not due')]
    assert a["proposal_the_rules_give"] == "for the maintenance planner, overdue equipment first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['TR-21', '280 hours', '30 hours past it']:
        assert phrase in text, phrase


def test_emd_eqg_5504(client):
    a = worked(client, "EQG-5504")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RS-31 reach stacker', 'not due'), ('RS-32 reach stacker', 'cannot tell')]
    assert a["proposal_the_rules_give"] == "for the maintenance planner, records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['RS-32', '9 days old', 'cannot be told']:
        assert phrase in text, phrase


def test_emd_eqg_5505(client):
    a = worked(client, "EQG-5505")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RG-41 rail-mounted gantry', 'rules silent'), ('TR-23 terminal tractor', 'not due')]
    assert a["proposal_the_rules_give"] == "for the maintenance planner, records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['RG-41', 'holds no interval for a rail-mounted gantry']:
        assert phrase in text, phrase


def test_emd_not_held_the_list_and_the_draft(client):
    assert "EQG-5599" in get(client, "/terminal/equipment-groups/%s/maintenance-check" % "EQG-5599", 404)["detail"]
    assert get(client, "/terminal/equipment-groups")["count"] == 5
    before = copy.deepcopy(get(client, "/terminal/equipment-groups/%s" % "EQG-5501"))
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "rule": "EM-1",
                       "mark": "NOT DUE"}], "proposal": "Proposal: for the maintenance planner, nothing due."}
    r = client.post("/terminal/equipment-groups/%s/maintenance-checks" % "EQG-5501", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = get(client, "/terminal/equipment-groups/%s" % "EQG-5501")
    assert after["drafts_on_file"] != before["drafts_on_file"]
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/terminal/equipment-groups/%s/maintenance-checks" % "EQG-5501")["count"] == 1
    assert client.post("/terminal/equipment-groups/%s/maintenance-checks" % "EQG-5501", headers=H, json={**body, "proposal": "act on it"}).status_code == 422
