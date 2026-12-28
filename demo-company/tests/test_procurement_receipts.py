"""Procurement group 4, Goods Receipt Discrepancy Review: every right answer of scenarios/procurement-checks.md proved
against the service, the rule that must not fire, a save that is a draft and changes nothing, and the records the cases
sit on."""
from datetime import date, timedelta

from company_demo.seed import build_all
from conftest import H, TODAY

P = "/procurement/receipt-discrepancy-reviews/"


def get(client, path, status=200):
    r = client.get(path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(read):
    return [(m["item"], m["standing"]) for m in read["added_by_the_company"]["rule_measures"]]


def test_the_rules_gd_are_listed_with_the_other_procurement_rules(client):
    rules = get(client, "/procurement/rules?prefix=GD")["items"]
    assert [r["id"] for r in rules] == ["GD-1", "GD-2", "GD-3", "GD-4", "GD-5", "GD-6"]
    assert "exactly 2.0% is within" in rules[2]["text"]


def test_each_receipt_names_a_payables_order_that_no_payables_receipt_names():
    d = build_all(date.fromisoformat(TODAY))
    named_by_payables = {g["po_id"] for g in d["ap_goods_receipts"].values()}
    for grn in d["pc_goods_receipt_notes"].values():
        assert grn["po_id"] in d["ap_purchase_orders"] and grn["po_id"] not in named_by_payables, grn["id"]
        assert grn["review_drafts"] == []


def test_a_clean_receipt_matches_and_exactly_two_percent_over_is_within(client):
    r = get(client, P + "GRN-8901")
    assert marks(r) == [("PO-7146 line 1, copier paper A4, box", "matched"), ("PO-7146 line 2, toner cartridge, black", "matched"),
                        ("PO-7146 line 3, ring binders", "within")]
    within = r["added_by_the_company"]["rule_measures"][2]["sentence"]
    assert "51 counted on GRN-8901, 1 over, 2.0% of the quantity ordered, exactly the limit of 2.0%, within (GD-3)" in within
    assert r["added_by_the_company"]["proposal_the_rules_give"] == "for the buyer, the receipt matches the order"
    assert r["supplier_name"] == "Harrowgate Office Supplies" and r["buyer_name"] == "Ottilie Varden (EMP-3021)"
    assert r["received_on_written_out"] == "24 Nov 2026" and r["drafts_on_file"] == {"receipt_discrepancy_reviews": 0}


def test_short_over_wrong_item_and_cannot_tell_each_with_the_systems_sentence(client):
    short = get(client, P + "GRN-8902")
    assert [s for _, s in marks(short)] == ["matched", "short", "matched"]
    assert "1 counted on GRN-8902, 1 short, USD 95.00 at the order's price (GD-2)" in short["added_by_the_company"]["rule_measures"][1]["sentence"]
    over = get(client, P + "GRN-8903")
    assert [s for _, s in marks(over)] == ["over", "matched"]
    assert "20 over, 10.0% of the quantity ordered, more than 2.0%, USD 77.00" in over["added_by_the_company"]["rule_measures"][0]["sentence"]
    wrong = get(client, P + "GRN-8904")
    assert marks(wrong) == [("PO-7150 line 1, forklift hire, counterbalance 2.5 t, per week", "wrong item")]
    assert '4 of "forklift hire, reach truck 1.6 t, per week", which is not the item ordered' in wrong["added_by_the_company"]["rule_measures"][0]["sentence"]
    unknown = get(client, P + "GRN-8905")
    assert marks(unknown) == [("PO-7106 line 1, progressive press die", "cannot tell")]
    assert "Crate left sealed for the toolroom to open" in unknown["added_by_the_company"]["rule_measures"][0]["sentence"]
    assert [x["added_by_the_company"]["proposal_the_rules_give"] for x in (short, over, wrong, unknown)] == [
        "for the buyer, quantities to settle with the supplier", "for the buyer, quantities to settle with the supplier",
        "for the buyer, a wrong item to settle with the supplier", "for the buyer, the receipt cannot tell"]


def test_a_receipt_not_held_answers_404_with_its_id(client):
    said = get(client, P + "GRN-8999", 404)["detail"]
    assert said.startswith("No goods receipt note with id GRN-8999.")
    assert get(client, P + "GRN-8999/reviews", 404)


def test_a_save_is_a_draft_kept_in_versions_and_changes_neither_the_receipt_nor_its_order(client):
    before = get(client, P + "GRN-8902")
    body = {"rows": [{"order_line": "PO-7148 line 2, thread gauge set", "ordered_and_counted": "1 short", "rule": "GD-2",
                      "mark": "Short"}], "proposal": "Proposal: for the buyer, quantities to settle with the supplier.",
            "summary": "s", "drafted_by": "test"}
    for n in (1, 2):
        saved = client.post(P + "GRN-8902/reviews", headers=H, json=body).json()
        assert saved["applied"] is True and saved["draft"]["version"] == n and saved["draft"]["rows"][0]["mark"] == "short"
    listed = get(client, P + "GRN-8902/reviews")
    assert [x["version"] for x in listed["items"]] == [1, 2] and listed["items"][-1]["proposal"] == body["proposal"][10:-1]
    after = get(client, P + "GRN-8902")
    assert after["drafts_on_file"] == {"receipt_discrepancy_reviews": 2}
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert get(client, "/payables/purchase-orders/PO-7148", 200)["id"] == "PO-7148"


def test_a_save_with_a_mark_or_proposal_not_in_the_list_is_refused_and_nothing_is_saved(client):
    row = {"order_line": "x", "ordered_and_counted": "y", "rule": "GD-2", "mark": "fine"}
    assert client.post(P + "GRN-8901/reviews", headers=H, json={"rows": [row], "proposal": "for the buyer, the receipt matches the order"}).status_code == 422
    row["mark"] = "matched"
    assert client.post(P + "GRN-8901/reviews", headers=H, json={"rows": [row], "proposal": "approve it"}).status_code == 422
    assert client.post(P + "GRN-8901/reviews", headers=H, json={"rows": [], "proposal": "for the buyer, the receipt matches the order"}).status_code == 422
    assert get(client, P + "GRN-8901/reviews")["items"] == []


def test_the_read_stays_short_and_the_dates_move_with_the_company_date():
    # received on the 24th of the company's month, or on the company date before it, and never before the order is approved
    for day, received in ((date(2027, 8, 17), "2027-08-17"), (date(2027, 8, 31), "2027-08-24")):
        later = build_all(day)
        note = later["pc_goods_receipt_notes"]["GRN-8901"]
        assert note["received_on"] == received >= later["ap_purchase_orders"][note["po_id"]]["approved_on"]
        assert later["pc_goods_receipt_notes"]["GRN-8905"]["received_on"] == (day - timedelta(days=3)).isoformat()
