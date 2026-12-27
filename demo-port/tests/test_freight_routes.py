"""The freight system: Route Cost Variance Review's records and the rules RC-1 to RC-6. Every right answer of
scenarios/freight-routes.md proved against the service, the limits that must not fire, the draft and the 404."""
import copy
from datetime import date

from port_demo.seed_freight_routes import route_months
from conftest import H


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def worked(client, rid):
    return get(client, "/freight/route-costs/%s/review" % rid)["added_by_the_operator"]


def test_the_operations_of_rcv(client):
    doc = client.get("/freight/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    mine = ['get_route_cost_month', 'get_route_cost_review', 'get_route_cost_rules', 'list_route_cost_months', 'list_route_cost_reviews', 'save_route_cost_review']
    assert set(mine) <= set(ops)
    assert [o for o in mine if ops[o][0] == "post"] == ["save_route_cost_review"] and ops["save_route_cost_review"][1].endswith("(draft)")
    rules = get(client, "/freight/route-cost-rules")
    assert [r["id"] for r in rules["items"]] == ['RC-1', 'RC-2', 'RC-3', 'RC-4', 'RC-5', 'RC-6']


def test_rcv_2026_10(client):
    a = worked(client, "2026-10")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7802 Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)', 'under plan'), ('RTE-7803 Port Ilvane to Ropewalk Inland Depot (QMILV to DEP-54)', 'within plan')]
    assert a["proposal_the_rules_give"] == "for the transport manager, every route within plan"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['October 2026', 'USD 25,200.00', '+5.0%', 'exactly 5% over, within plan', '-10.5%']:
        assert phrase in text, phrase


def test_rcv_2026_11(client):
    a = worked(client, "2026-11")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'over plan'), ('RTE-7802 Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)', 'within plan'), ('RTE-7804 Eastquay Distribution Centre to Tannery Lane Reefer Depot (DEP-59 to DEP-56)', 'over plan')]
    assert a["proposal_the_rules_give"] == "for the transport manager, routes over plan to review"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['RTE-7801', '+10.0%', 'harbour bridge was closed for 3 nights', 'RTE-7804', '+15.0%', 'reefer trailers were hired in']:
        assert phrase in text, phrase


def test_rcv_2026_09(client):
    a = worked(client, "2026-09")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7803 Port Ilvane to Ropewalk Inland Depot (QMILV to DEP-54)', 'over plan, no cause recorded'), ('RTE-7805 Port Ilvane to Northgate Empty Depot (QMILV to DEP-52)', 'over plan')]
    assert a["proposal_the_rules_give"] == "for the transport manager, a cause to record first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['RTE-7803', 'has recorded no cause', '+1,440.00', 'RTE-7805', 'Northgate was full']:
        assert phrase in text, phrase


def test_rcv_2026_08(client):
    a = worked(client, "2026-08")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7802 Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)', 'cannot tell')]
    assert a["proposal_the_rules_give"] == "for the transport manager, records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['RTE-7802', 'no actual cost is booked']:
        assert phrase in text, phrase


def test_rcv_2026_07(client):
    a = worked(client, "2026-07")
    assert [(m["item"], m["standing"]) for m in a["rule_measures"]] == [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7805 Port Ilvane to Northgate Empty Depot (QMILV to DEP-52)', 'rules silent')]
    assert a["proposal_the_rules_give"] == "for the transport manager, records to complete first"
    text = " ".join([a["headline"], a["totals_sentence"]] + [m["item"] + " " + m["sentence"] for m in a["rule_measures"]])
    for phrase in ['RTE-7805', 'holds no planned cost for the route']:
        assert phrase in text, phrase


def test_rcv_not_held_the_list_and_the_draft(client):
    assert "December 2026" in get(client, "/freight/route-costs/%s/review" % "2026-12", 404)["detail"]
    assert get(client, "/freight/route-costs")["count"] == 5
    before = copy.deepcopy(get(client, "/freight/route-costs/%s" % "2026-10"))
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "rule": "RC-1",
                       "mark": "WITHIN PLAN"}], "proposal": "Proposal: for the transport manager, every route within plan."}
    r = client.post("/freight/route-costs/%s/route-cost-reviews" % "2026-10", headers=H, json=body)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = get(client, "/freight/route-costs/%s" % "2026-10")
    assert after["drafts_on_file"] != before["drafts_on_file"]
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/freight/route-costs/%s/route-cost-reviews" % "2026-10")["count"] == 1
    assert client.post("/freight/route-costs/%s/route-cost-reviews" % "2026-10", headers=H, json={**body, "proposal": "act on it"}).status_code == 422


def test_the_cause_names_a_day_of_the_month_reviewed_that_has_come():
    for today, words in ((date(2026, 11, 30), "from 10 Nov and"), (date(2027, 1, 4), "from 1 Jan and"),
                         (date(2027, 2, 15), "from 10 Feb and"), (date(2026, 11, 1), "from 1 Nov and")):
        month = route_months(today)[today.isoformat()[:7]]
        assert words in month["routes"][0]["cause_recorded"], today
