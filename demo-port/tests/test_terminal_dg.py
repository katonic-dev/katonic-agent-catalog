"""The terminal, part 3: dangerous goods declarations and Dangerous Goods Declaration Check (SG-1 to SG-9). Every right
answer of scenarios/terminal-dg.md proved against the service, the limits that must not fire, the refusals and the draft."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/terminal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/terminal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def check(client, did):
    return get(client, f"/dangerous-goods-declarations/{did}/check")["added_by_the_operator"]


def sg(client, did):
    return {m["rule"]: m for m in check(client, did)["rule_measures"]}


def standing(client, did):
    return {k: m["standing"] for k, m in sg(client, did).items()}


def test_the_class_table_and_the_rules(client):
    r = get(client, "/class-table")
    assert [x["id"] for x in r["items"]] == [f"SG-{n}" for n in range(1, 10)]
    table = {x["class"]: x for x in r["class_table"]}
    assert list(table) == ["K1", "K2", "K3", "K4", "K5", "K6"] and table["K5"]["apart_from"] == {"K1": 12, "K2": 12, "K4": 6}


def test_dgd_5201_limited_quantity_takes_the_limits_out(client):
    a, s = check(client, "DGD-5201"), standing(client, "DGD-5201")
    assert a["proposal_the_rules_give"] == "for the dangerous goods officer, every rule met"
    assert a["rule_measures"][0]["standing"] == "safety point" and "21,000 kg" in a["rule_measures"][0]["sentence"]
    assert s == {"the dangerous goods": "safety point", "SG-1": "met", "SG-2": "met", "SG-3": "does not apply",
                 "SG-4": "does not apply", "SG-5": "does not apply", "SG-6": "met", "SG-7": "met", "SG-8": "met",
                 "SG-9": "does not apply"}
    m = sg(client, "DGD-5201")
    assert "3,000 kg over" in m["SG-3"]["sentence"] and "4.0 m from ILVU 420011 0 (K5)" in m["SG-5"]["sentence"]


def test_dgd_5202_short_in_the_yard_and_two_figures_exactly_on_the_limit(client):
    a, m = check(client, "DGD-5202"), sg(client, "DGD-5202")
    assert a["proposal_the_rules_give"] == "for the dangerous goods officer, a quantity or segregation rule not met"
    assert m["SG-4"]["standing"] == "not met" and "10.0 m from ILVU 400423 1 (K1) against the table's 12 m: short by 2.0 m" in m["SG-4"]["sentence"]
    assert "15.0 m from ILVU 400333 8 (K2)" in m["SG-4"]["sentence"]
    assert m["SG-3"]["standing"] == "met" and "exactly on the limit" in m["SG-3"]["sentence"]
    assert m["SG-5"]["standing"] == "met" and "12.0 m from ILVU 420033 7 (K2): exactly the table's 12 m" in m["SG-5"]["sentence"]
    assert "20.0 m from ILVU 420044 5 (K1)" in m["SG-5"]["sentence"] and "18.0 m from ILVU 420055 3 (K4)" in m["SG-5"]["sentence"]


def test_dgd_5203_no_contact_and_no_signature(client):
    a, m = check(client, "DGD-5203"), sg(client, "DGD-5203")
    assert a["proposal_the_rules_give"] == "back to the shipper for a corrected declaration"
    assert m["SG-2"]["standing"] == "not met" and m["SG-6"]["standing"] == "not met" and "29 Nov 2026" in m["SG-6"]["sentence"]
    assert "10,000 kg under" in m["SG-3"]["sentence"]
    assert m["SG-4"]["standing"] == "met" and "8.0 m from ILVU 400366 2 (K3)" in m["SG-4"]["sentence"]
    assert m["SG-5"]["standing"] == "met" and "9.0 m" in m["SG-5"]["sentence"] and "11.0 m" in m["SG-5"]["sentence"]


def test_dgd_5204_the_declaration_and_the_booking_disagree(client):
    a, m = check(client, "DGD-5204"), sg(client, "DGD-5204")
    assert a["proposal_the_rules_give"] == "for the dangerous goods officer, the records disagree"
    assert m["SG-8"]["standing"] == "disagree" and m["SG-4"]["standing"] == "disagree"
    each = a["figures_under_each_class"]
    assert each["K3"]["SG-3"]["standing"] == "met" and "2,000 kg under" in each["K3"]["SG-3"]["sentence"]
    assert each["K4"]["SG-3"]["standing"] == "met" and "8,000 kg under" in each["K4"]["SG-3"]["sentence"]
    assert each["K3"]["SG-4"]["standing"] == "met" and each["K3"]["SG-4"]["by_class"][0]["distance_m"] == 7.0
    k4 = {x["class"]: x for x in each["K4"]["SG-4"]["by_class"]}
    assert k4["K5"]["distance_m"] == 5.0 and k4["K5"]["standing"] == "not met" and k4["K3"]["distance_m"] == 9.0
    assert each["K3"]["SG-5"]["standing"] == "met" and each["K4"]["SG-5"]["standing"] == "met"
    assert m["SG-3"]["standing"] == "met" and m["SG-5"]["standing"] == "met"


def test_dgd_5205_a_class_the_table_does_not_hold(client):
    a, s = check(client, "DGD-5205"), standing(client, "DGD-5205")
    assert a["proposal_the_rules_give"] == "for the dangerous goods officer, the rules do not cover it"
    assert s["SG-3"] == s["SG-4"] == s["SG-5"] == s["SG-9"] == "rules silent"
    assert s["SG-1"] == s["SG-2"] == s["SG-6"] == s["SG-8"] == "met"
    assert "already in BLK-D2" in a["rule_measures"][0]["sentence"] and a["yard_slot"]["held_now"] is True


def test_the_plain_declarations(client, store):
    found = {x: check(client, x)["proposal_the_rules_give"] for x in store.data["tm_dg_declarations"]}
    plain = {k: v for k, v in found.items() if k >= "DGD-5210"}
    assert {k for k, v in plain.items() if v != "for the dangerous goods officer, every rule met"} == {"DGD-5222", "DGD-5223"}
    assert sg(client, "DGD-5223")["SG-4"]["standing"] == "not met" and "8.0 m" in sg(client, "DGD-5223")["SG-4"]["sentence"]
    assert sg(client, "DGD-5220")["SG-5"]["standing"] == "does not apply"
    assert sg(client, "DGD-5227")["SG-4"]["standing"] == "does not apply"


def test_lists_and_not_held(client):
    assert [x["id"] for x in get(client, "/dangerous-goods-declarations?call_id=VC-5124")["items"]] == [
        "DGD-5202", "DGD-5204", "DGD-5205"]
    assert get(client, "/dangerous-goods-declarations?container=ILVU4004123")["items"][0]["id"] == "DGD-5202"
    assert get(client, "/dangerous-goods-declarations?dangerous_goods_class=k8")["count"] == 1
    assert get(client, "/dangerous-goods-declarations?shipper_id=PTY-1199")["count"] == 0
    for path in ("/dangerous-goods-declarations/DGD-5299", "/dangerous-goods-declarations/DGD-5299/check"):
        assert "DGD-5299" in get(client, path, 404)["detail"]


def test_a_check_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["tm_dg_declarations"]["DGD-5202"])
    body = {"rows": [{"rule": "the dangerous goods", "what_the_declaration_shows": "K5, 14,000 kg", "mark": "safety point"}],
            "proposal": "for the dangerous goods officer, a quantity or segregation rule not met"}
    assert post(client, "/dangerous-goods-declarations/DGD-5202/checks", body)["draft"]["version"] == 1
    assert post(client, "/dangerous-goods-declarations/DGD-5202/checks", body)["draft"]["version"] == 2
    assert {k: v for k, v in store.data["tm_dg_declarations"]["DGD-5202"].items() if k != "check_drafts"} == before
    assert get(client, "/dangerous-goods-declarations/DGD-5202")["drafts_on_file"] == {"dangerous_goods_checks": 2}
    post(client, "/dangerous-goods-declarations/DGD-5202/checks", {**body, "proposal": "accept the goods"}, 422)
    post(client, "/dangerous-goods-declarations/DGD-5299/checks", body, 404)
