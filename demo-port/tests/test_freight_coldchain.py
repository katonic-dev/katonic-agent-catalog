"""The freight system: Cold Chain Excursion Review's records and the rules CC-1 to CC-6. Every right answer of
scenarios/freight-coldchain.md proved against the service, the limits that must not fire, the draft and the 404."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, rid):
    return get(client, "/freight/reefer-shipments/%s/excursion-review" % rid)["added_by_the_operator"]


def test_the_operations_of_cce(client):
    doc = client.get("/freight/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = ['get_cold_chain_excursion_review', 'get_cold_chain_rules', 'get_reefer_shipment', 'list_cold_chain_excursion_reviews', 'list_reefer_shipments', 'save_cold_chain_excursion_review']
    assert set(mine) <= set(ops)
    assert [o for o in mine if ops[o][0] == "post"] == ["save_cold_chain_excursion_review"] and ops["save_cold_chain_excursion_review"][1].endswith("(draft)")
    rules = get(client, "/freight/cold-chain-rules")
    assert [r["id"] for r in rules["items"]] == ['CC-1', 'CC-2', 'CC-3', 'CC-4', 'CC-5', 'CC-6']


def test_cce_rfs_7701(client):
    a = worked(client, "RFS-7701")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Temperature log', 'within the limit')]
    assert a["proposal_the_rules_give"] == "for the quality manager, no excursion beyond the allowance"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['vaccines for animal health', 'Mossgrove Pharmacy Wholesale', '8.0 °C', '2.0 °C', 'exactly on the limit, within it']:
        assert phrase in text, phrase


def test_cce_rfs_7702(client):
    a = worked(client, "RFS-7702")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Temperature log', 'recorded'), ('Excursion above the limit from 28 Nov 2026 23:00', 'excursion')]
    assert a["proposal_the_rules_give"] == "for the quality manager, excursions to assess"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['dairy desserts', '75 minutes', '10.8 °C', 'beyond the allowance of 30 minutes']:
        assert phrase in text, phrase


def test_cce_rfs_7703(client):
    a = worked(client, "RFS-7703")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Temperature log', 'recorded'), ('Excursion above the limit from 28 Nov 2026 21:30', 'brief excursion'), ('Excursion below the limit from 29 Nov 2026 03:00', 'excursion')]
    assert a["proposal_the_rules_give"] == "for the quality manager, excursions to assess"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['fresh fish', '30 minutes', 'exactly the allowance', '45 minutes', '-1.5 °C']:
        assert phrase in text, phrase


def test_cce_rfs_7704(client):
    a = worked(client, "RFS-7704")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Temperature log', 'within the limit'), ('Gap in the log from 28 Nov 2026 22:45', 'cannot tell')]
    assert a["proposal_the_rules_give"] == "for the quality manager, a log or a limit to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['insulin pens', '75 minutes', 'cannot be told']:
        assert phrase in text, phrase


def test_cce_rfs_7705(client):
    a = worked(client, "RFS-7705")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('Temperature log', 'rules silent')]
    assert a["proposal_the_rules_give"] == "for the quality manager, a log or a limit to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['cut flowers, mixed', 'holds no limit']:
        assert phrase in text, phrase


def test_cce_not_held_the_list_and_the_draft(client):
    assert "RFS-7799" in get(client, "/freight/reefer-shipments/%s/excursion-review" % "RFS-7799", 404)["detail"]
    assert get(client, "/freight/reefer-shipments")["count"] == 5
    before = copy.deepcopy(get(client, "/freight/reefer-shipments/%s" % "RFS-7701"))
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "rule": "CC-1",
                       "mark": "WITHIN THE LIMIT"}], "proposal": "Proposal: for the quality manager, no excursion beyond the allowance."}
    r = client.post("/freight/reefer-shipments/%s/excursion-reviews" % "RFS-7701", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = get(client, "/freight/reefer-shipments/%s" % "RFS-7701")
    assert after["drafts_on_file"] != before["drafts_on_file"]
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/freight/reefer-shipments/%s/excursion-reviews" % "RFS-7701")["count"] == 1
    assert client.post("/freight/reefer-shipments/%s/excursion-reviews" % "RFS-7701", headers=H, json={**body, "proposal": "act on it"}).status_code == 422
