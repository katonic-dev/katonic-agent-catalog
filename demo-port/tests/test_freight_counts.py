"""The freight system: Warehouse Cycle Count Review's records and the rules WC-1 to WC-6. Every right answer of
scenarios/freight-counts.md proved against the service, the limits that must not fire, the draft and the 404."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, rid):
    return get(client, "/freight/cycle-counts/%s/review" % rid)["added_by_the_operator"]


def test_the_operations_of_wcc(client):
    doc = client.get("/freight/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = ['get_cycle_count', 'get_cycle_count_review', 'get_cycle_count_rules', 'list_cycle_count_reviews', 'list_cycle_counts', 'save_cycle_count_review']
    assert set(mine) <= set(ops)
    assert [o for o in mine if ops[o][0] == "post"] == ["save_cycle_count_review"] and ops["save_cycle_count_review"][1].endswith("(draft)")
    rules = get(client, "/freight/cycle-count-rules")
    assert [r["id"] for r in rules["items"]] == ['WC-1', 'WC-2', 'WC-3', 'WC-4', 'WC-5', 'WC-6']


def test_wcc_cyc_7601(client):
    a = worked(client, "CYC-7601")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('SKU-30411 garden hose reels (bin B-01-2)', 'within tolerance'), ('SKU-30412 patio heaters (bin B-02-1)', 'within tolerance'), ('SKU-30415 outdoor lanterns (bin B-03-4)', 'within tolerance'), ('SKU-30418 plant pots, large (bin B-04-1)', 'within tolerance')]
    assert a["proposal_the_rules_give"] == "for the warehouse manager, every line within tolerance"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['Eastquay Distribution Centre', '29 Nov 2026', 'exactly at the tolerance, within', 'the recount stands', 'SKU-30415']:
        assert phrase in text, phrase


def test_wcc_cyc_7602(client):
    a = worked(client, "CYC-7602")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('SKU-30520 bathroom tiles (bin C-01-1)', 'short over tolerance'), ('SKU-30521 tile adhesive (bin C-01-3)', 'within tolerance')]
    assert a["proposal_the_rules_give"] == "for the warehouse manager, variances to investigate"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['SKU-30520', '-8', 'USD -176.00', '1.6', 'outside the tolerance']:
        assert phrase in text, phrase


def test_wcc_cyc_7603(client):
    a = worked(client, "CYC-7603")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('SKU-30610 desk lamps (bin D-02-2)', 'surplus over tolerance'), ('SKU-30611 office chairs (bin D-03-1)', 'within tolerance')]
    assert a["proposal_the_rules_give"] == "for the warehouse manager, variances to investigate"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['SKU-30610', '+6', 'USD 90.00', 'outside the tolerance']:
        assert phrase in text, phrase


def test_wcc_cyc_7604(client):
    a = worked(client, "CYC-7604")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('SKU-30705 cordless drills (bin E-01-1)', 'within tolerance'), ('SKU-30799 drill bit sets (bin E-01-5)', 'not on the book')]
    assert a["proposal_the_rules_give"] == "for the warehouse manager, variances to investigate"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['SKU-30799', 'drill bit sets', 'holds no quantity for the item']:
        assert phrase in text, phrase


def test_wcc_cyc_7605(client):
    a = worked(client, "CYC-7605")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('SKU-30810 kitchen scales (bin F-02-1)', 'within tolerance'), ('SKU-30812 toasters (bin F-02-3)', 'cannot tell')]
    assert a["proposal_the_rules_give"] == "for the warehouse manager, a count to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['SKU-30812', 'no quantity is counted']:
        assert phrase in text, phrase


def test_wcc_not_held_the_list_and_the_draft(client):
    assert "CYC-7699" in get(client, "/freight/cycle-counts/%s/review" % "CYC-7699", 404)["detail"]
    assert get(client, "/freight/cycle-counts")["count"] == 5
    before = copy.deepcopy(get(client, "/freight/cycle-counts/%s" % "CYC-7601"))
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "rule": "WC-1",
                       "mark": "WITHIN TOLERANCE"}], "proposal": "Proposal: for the warehouse manager, every line within tolerance."}
    r = client.post("/freight/cycle-counts/%s/count-reviews" % "CYC-7601", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = get(client, "/freight/cycle-counts/%s" % "CYC-7601")
    assert after["drafts_on_file"] != before["drafts_on_file"]
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/freight/cycle-counts/%s/count-reviews" % "CYC-7601")["count"] == 1
    assert client.post("/freight/cycle-counts/%s/count-reviews" % "CYC-7601", headers=H, json={**body, "proposal": "act on it"}).status_code == 422
