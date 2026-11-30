"""Payables, Invoice Three-Way Match: every right answer of the invoice section of scenarios/payables.md proved against the
service, the limits that must not fire, the refusals and the draft."""
import copy

from conftest import H


def get(client, path, status=200):
    r = client.get(f"/payables{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/payables{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def match(client, iid):
    return get(client, f"/invoices/{iid}/match")["added_by_the_company"]


def rows(client, iid):
    return {m["item"]: m for m in match(client, iid)["rule_measures"]}


def test_inv_7301_exactly_on_both_limits_and_matched(client):
    a = match(client, "INV-7301")
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, matched and ready to approve"
    r = rows(client, "INV-7301")
    l1, l2 = r["Line 1, pipe couplings 50 mm"], r["Line 2, flange plates"]
    assert l1["standing"] == "within tolerance" and l1["facts"]["price_difference_percent"] == 2.0
    assert l1["facts"]["price_difference_usd"] == 40.0 and "exactly the 2.0% limit" in l1["sentence"]
    q = l2["facts"]["readings"][0]
    assert l2["standing"] == "within tolerance" and (q["quantity"], q["tolerance"], q["allowed"], q["excess"]) == (200, 4, 204, 0)
    assert q["above_received_usd"] == 50.0 and "exactly the allowed figure" in l2["sentence"]
    assert r["Tax"]["standing"] == "met" and "USD 550.80" in r["Tax"]["sentence"]
    assert r["Duplicates"]["standing"] == "nothing found"
    assert r["The PO's approver"]["standing"] == "met" and "USD 20,000.00" in r["The PO's approver"]["sentence"]
    assert "not the requester" in r["The PO's approver"]["sentence"] and r["Entity"]["standing"] == "met"


def test_inv_7302_over_on_price_quantity_a_line_and_tax(client):
    a = match(client, "INV-7302")
    assert a["proposal_the_rules_give"] == "back to the vendor for a corrected invoice"
    r = rows(client, "INV-7302")
    l1, l2, l3 = r["Line 1, cartons"], r["Line 2, rolls of pallet wrap"], r["Line 3, delivery charge"]
    assert l1["standing"] == "not matched" and l1["facts"]["price_difference_percent"] == 2.5 and l1["facts"]["price_difference_usd"] == 48.0
    q = l2["facts"]["readings"][0]
    assert l2["standing"] == "not matched" and (q["tolerance"], q["allowed"], q["excess"], q["excess_usd"]) == (5, 255, 45, 405.0)
    assert l3["standing"] == "not matched" and l3["rule"] == "AP-1" and "USD 180.00" in l3["sentence"]
    assert a["tax_worked_out"] == 581.76 and a["tax_difference"] == 21.6 and r["Tax"]["standing"] == "not matched"
    assert r["The PO's approver"]["standing"] == "met" and "USD 4,620.00" in r["The PO's approver"]["sentence"]


def test_inv_7303_three_control_points(client):
    a = match(client, "INV-7303")
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, a control point first"
    r = rows(client, "INV-7303")
    assert r["Line 1, forged brackets"]["standing"] == "matched" and r["Tax"]["standing"] == "met"
    dup = r["Duplicate INV-7311"]
    assert dup["standing"] == "control point" and dup["rule"] == "AP-5" and "paid on 24 Nov 2026" in dup["sentence"]
    maybe = r["Possible duplicate INV-7312"]
    assert maybe["standing"] == "control point" and maybe["rule"] == "AP-6" and "on hold" in maybe["sentence"]
    app = r["The PO's approver"]
    assert app["standing"] == "control point" and app["facts"]["amount_over"] == 1200.0 and "AL-2, USD 5,000.00" in app["sentence"]
    assert r["Entity"]["standing"] == "met"
    for m in a["rule_measures"]:
        for word in ("fraud", "suspicious", "intent"):
            assert word not in m["sentence"].lower()


def test_inv_7304_no_po_and_not_on_the_list(client):
    a = match(client, "INV-7304")
    assert a["proposal_the_rules_give"] == "back to the requester for a purchase order"
    r = rows(client, "INV-7304")
    assert list(r) == ["AP-8, no purchase order", "Tax", "Duplicates"]
    assert r["AP-8, no purchase order"]["standing"] == "not matched" and "AP-7 and AP-9 do not apply" in r["AP-8, no purchase order"]["sentence"]
    assert r["Tax"]["standing"] == "met" and "USD 1,020.00" in r["Tax"]["sentence"]


def test_inv_7305_the_goods_receipt_and_the_delivery_note_disagree(client):
    a = match(client, "INV-7305")
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, the records disagree"
    line = rows(client, "INV-7305")["Line 1, pallets"]
    gr, dn = line["facts"]["readings"]
    assert line["standing"] == "disagree"
    assert (gr["quantity"], gr["tolerance"], gr["allowed"], gr["excess"], gr["excess_usd"]) == (480, 9, 489, 11, 121.0)
    assert (dn["quantity"], dn["excess"]) == (500, 0) and "DN-55812" in line["sentence"] and "neither is chosen" in line["sentence"]


def test_inv_7306_an_advance_invoice_the_rules_are_silent(client):
    a = match(client, "INV-7306")
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, the rules do not cover it"
    r = rows(client, "INV-7306")
    line = next(v for k, v in r.items() if k.startswith("Line 1"))
    assert line["standing"] == "rules silent" and "AP-2 and AP-3 cannot be applied" in line["sentence"]
    assert "USD 1,728.00" in r["Tax"]["sentence"] and "USD 250,000.00" in r["The PO's approver"]["sentence"]
    assert "advance" in a["rules_silent_sentence"]


def test_plain_invoices_and_the_one_not_held(client):
    assert match(client, "INV-7314")["proposal_the_rules_give"] == "for the accounts payable officer, matched and ready to approve"
    assert match(client, "INV-7313")["proposal_the_rules_give"] == "for the accounts payable officer, matched and ready to approve"
    inv = get(client, "/invoices/INV-7301")
    assert inv["id"] == "INV-7301" and inv["gross"] == 5140.8 and inv["drafts_on_file"] == {"invoice_matches": 0}
    assert "INV-7399" in get(client, "/invoices/INV-7399/match", 404)["detail"]
    assert {x["id"] for x in get(client, "/invoices?vendor_id=VEN-512")["items"]} == {"INV-7303", "INV-7311", "INV-7312",
                                                                              "INV-7354", "INV-7355", "INV-7359"}  # procurement group 2
    assert get(client, "/invoices?state=on hold")["items"][0]["id"] == "INV-7312"
    on = get(client, "/invoices?invoice_date=22 Nov 2026")
    assert [x["id"] for x in on["items"]] == ["INV-7301", "INV-7358"] and on["date_read"] == "2026-11-22"  # INV-7358: procurement group 2
    assert get(client, "/invoices?invoice_date=-")["date_read"] == "2026-11-30"
    assert get(client, "/invoices?invoice_date=someday", 422)
    po = get(client, "/purchase-orders/PO-7103")
    assert po["total"] == 6200.0 and {x["id"] for x in po["added_by_the_company"]["invoices"]} == {"INV-7303", "INV-7311"}
    assert "PO-7104" in get(client, "/purchase-orders/PO-7104", 404)["detail"]
    rules = get(client, "/rules")
    assert [x["id"] for x in rules["payables_rules"]] == [f"AP-{n}" for n in range(1, 10)]
    assert len(rules["vendor_rules"]) == 9 and len(rules["expense_policy"]) == 8 and len(rules["run_rules"]) == 7


def test_a_match_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["ap_invoices"]["INV-7301"])
    body = {"rows": [{"line_or_check": "Line 1, pipe couplings", "what_the_records_show": "2.0% above, USD 40.00",
                      "rule": "AP-3", "mark": "Within tolerance."}],
            "proposal": "Proposal: For the accounts payable officer, matched and ready to approve."}
    v1 = post(client, "/invoices/INV-7301/matches", body)
    assert v1["kind"] == "draft" and v1["draft"]["version"] == 1 and v1["draft"]["rows"][0]["mark"] == "within tolerance"
    assert post(client, "/invoices/INV-7301/matches", body)["draft"]["version"] == 2
    assert {k: v for k, v in store.data["ap_invoices"]["INV-7301"].items() if k != "match_drafts"} == before
    held = get(client, "/invoices/INV-7301")
    assert "match_drafts" not in held and held["drafts_on_file"] == {"invoice_matches": 2} and held["state"] == "received"
    assert "match_drafts" not in get(client, "/invoices/INV-7301/match")
    assert [x["version"] for x in get(client, "/invoices/INV-7301/matches")["items"]] == [1, 2]
    post(client, "/invoices/INV-7301/matches", {**body, "proposal": "approve for payment"}, 422)
    post(client, "/invoices/INV-7301/matches", {**body, "rows": []}, 422)
    post(client, "/invoices/INV-7399/matches", body, 404)
    assert get(client, "/invoices/INV-7302/matches")["count"] == 0
