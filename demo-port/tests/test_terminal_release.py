"""The terminal system: Container Release Check's records and the rules CR-1 to CR-7. Every right answer of
scenarios/terminal-release.md proved against the service, the limits that must not fire, the draft and the 404."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, rid):
    return get(client, "/terminal/release-requests/%s/check" % rid)["added_by_the_operator"]


def test_the_operations_of_crc(client):
    doc = client.get("/terminal/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = ['get_container_release_check', 'get_release_request', 'get_release_rules', 'list_container_release_checks', 'list_release_requests', 'save_container_release_check']
    assert set(mine) <= set(ops)
    assert [o for o in mine if ops[o][0] == "post"] == ["save_container_release_check"] and ops["save_container_release_check"][1].endswith("(draft)")
    rules = get(client, "/terminal/release-rules")
    assert [r["id"] for r in rules["items"]] == ['CR-1', 'CR-2', 'CR-3', 'CR-4', 'CR-5', 'CR-6', 'CR-7']


def test_crc_rrq_5401(client):
    a = worked(client, "RRQ-5401")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Delivery order CVL-DO-44101', 'clear'), ('Customs hold HLD-5401', 'clear'), ('Storage charge', 'clear'), ('Terminal handling charge', 'clear')]
    assert a["proposal_the_rules_give"] == "for the release desk officer, nothing blocks release"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['ILVU 540101 7', 'Greyfell Transport', 'Larkfield Furniture Imports', 'CVL-DO-44101', 'which is included', 'HLD-5401', 'USD 180.00', 'USD 275.00']:
        assert phrase in text, phrase


def test_crc_rrq_5402(client):
    a = worked(client, "RRQ-5402")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Delivery order CVL-DO-44102', 'clear'), ('Customs hold HLD-5402', 'clear'), ('Line hold HLD-5403', 'blocks release'), ('Terminal handling charge', 'clear')]
    assert a["proposal_the_rules_give"] == "for the release desk officer, release blocked: items to clear first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['HLD-5403', 'freight unpaid to the line', 'still in place', 'HLD-5402', 'CVL-DO-44102']:
        assert phrase in text, phrase


def test_crc_rrq_5403(client):
    a = worked(client, "RRQ-5403")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Delivery order TSK-DO-20931', 'clear'), ('Storage charge', 'blocks release'), ('Terminal handling charge', 'clear'), ('Demurrage charge', 'clear')]
    assert a["proposal_the_rules_give"] == "for the release desk officer, release blocked: items to clear first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['USD 240.00 outstanding', 'USD 485.00', 'USD 245.00', 'TSK-DO-20931', 'Ferry Row Textiles']:
        assert phrase in text, phrase


def test_crc_rrq_5404(client):
    a = worked(client, "RRQ-5404")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Delivery order SRS-DO-77310', 'blocks release'), ('Terminal hold HLD-5404', 'clear'), ('Terminal handling charge', 'clear')]
    assert a["proposal_the_rules_give"] == "for the release desk officer, release blocked: items to clear first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['SRS-DO-77310', 'valid until 28 Nov 2026', 'after it', 'HLD-5404', 'Saltreach Shipping']:
        assert phrase in text, phrase


def test_crc_rrq_5405(client):
    a = worked(client, "RRQ-5405")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Delivery order CVL-DO-44105', 'clear'), ('Terminal handling charge', 'clear'), ('Reefer power charge', 'cannot tell')]
    assert a["proposal_the_rules_give"] == "for the release desk officer, records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['reefer power', 'cannot be told', 'no amount recorded for the reefer power charge']:
        assert phrase in text, phrase


def test_crc_rrq_5406(client):
    a = worked(client, "RRQ-5406")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Delivery order BSL-DO-61002', 'clear'), ('Port health hold HLD-5406', 'rules silent'), ('Terminal handling charge', 'clear')]
    assert a["proposal_the_rules_give"] == "for the release desk officer, records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['HLD-5406', 'plant health check', 'not a kind the release rules name', 'BSL-DO-61002']:
        assert phrase in text, phrase


def test_crc_not_held_the_list_and_the_draft(client):
    assert "RRQ-5499" in get(client, "/terminal/release-requests/%s/check" % "RRQ-5499", 404)["detail"]
    assert get(client, "/terminal/release-requests")["count"] == 6
    before = copy.deepcopy(get(client, "/terminal/release-requests/%s" % "RRQ-5401"))
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "rule": "CR-1",
                       "mark": "CLEAR"}], "proposal": "Proposal: for the release desk officer, nothing blocks release."}
    r = client.post("/terminal/release-requests/%s/release-checks" % "RRQ-5401", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = get(client, "/terminal/release-requests/%s" % "RRQ-5401")
    assert after["drafts_on_file"] != before["drafts_on_file"]
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/terminal/release-requests/%s/release-checks" % "RRQ-5401")["count"] == 1
    assert client.post("/terminal/release-requests/%s/release-checks" % "RRQ-5401", headers=H, json={**body, "proposal": "act on it"}).status_code == 422
