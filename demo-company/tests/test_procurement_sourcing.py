"""Procurement, the requisitions and sourcing desk: every right answer of scenarios/procurement-sourcing.md proved against the
service, the rules that must not fire, the refusals of record_award, that a draft changes nothing, the arrivals, and the
payables records the cases sit on."""
import pytest
import copy
import re
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from company_demo.app import create_app
from company_demo.seed import build_all
from conftest import H, TODAY, make_env


def design_notes(path):
    """The design notes a test compares with. They are not shipped with every copy of the service."""
    if not path.is_file():
        pytest.skip("the design notes are not next to this copy of the service")
    return path.read_text(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/procurement{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/procurement{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def rows(a):
    return {m["item"]: m for m in a["rule_measures"]}


def marks(a):
    return [(m["item"], m["standing"]) for m in a["rule_measures"]]


def prq(client, n):
    return get(client, f"/requisitions/PRQ-{n}/check")["added_by_the_company"]


def rfq(client, n):
    return get(client, f"/rfqs/RFQ-{n}/comparison")["added_by_the_company"]


def ssr(client, n):
    return get(client, f"/sole-source-requests/SSR-{n}/check")["added_by_the_company"]


def poc(client, n):
    return get(client, f"/po-change-requests/POC-{n}/review")["added_by_the_company"]


# ---------------------------------------------------------------- agent 1, Purchase Requisition Check
def test_prq_7601_every_row_met_and_exactly_the_budget_left(client):
    a = prq(client, 7601)
    assert a["proposal_the_rules_give"] == "for the approver, ready to approve"
    assert marks(a) == [("Line 1, hydraulic oil ISO 46, 20 litre drum", "met"), ("Line 2, grease cartridge, 400 g", "met"),
                        ("Budget", "within"), ("Quotes", "does not apply"), ("Approver's limit", "met"),
                        ("Approver", "met"), ("Split check", "nothing found"), ("Supplier", "met")]
    r = rows(a)
    assert r["Line 1, hydraulic oil ISO 46, 20 litre drum"]["facts"]["line_value"] == 3440.0
    assert "from the contract's supplier Yarrow Lubricants (VEN-513)" in r["Line 1, hydraulic oil ISO 46, 20 litre drum"]["sentence"]
    assert r["Line 2, grease cartridge, 400 g"]["facts"]["line_value"] == 1560.0
    assert a["requisition_total"] == 5000.0
    b = a["budget"]
    assert b["left_before"] == 5000.0 and b["by_way"]["one period"]["left_after"] == 0.0  # must not fire (PU-3)
    assert b["by_way"]["one period"]["exactly_the_budget_left"] is True
    assert "exactly the budget left, which is within" in r["Budget"]["sentence"]
    assert "USD 5,000.00 against USD 20,000.00, met" in r["Approver's limit"]["sentence"]
    assert "is the manager of Ewan Stallard (EMP-3031)" in r["Approver"]["sentence"]


def test_prq_7602_a_price_above_the_catalogue_and_too_few_quotes(client):
    a = prq(client, 7602)
    assert a["proposal_the_rules_give"] == "back to the requester for corrections"
    r = rows(a)
    l1 = r["Line 1, pallet racking bay, 3 m beam, 4 levels"]
    assert l1["standing"] == "does not apply" and l1["facts"]["line_value"] == 8700.0
    l2 = r["Line 2, beam lock pins, box of 50"]
    assert l2["standing"] == "not met"
    b2 = l2["facts"]["by_record"][0]
    assert (b2["record_id"], b2["price"], b2["difference_a_unit"], b2["difference_percent"], b2["difference_on_the_line"]) == (
        "CAT-8440", 18.0, 4.5, 25.0, 18.0)
    assert l2["facts"]["line_value"] == 90.0 and a["requisition_total"] == 8790.0
    assert a["budget"]["left_before"] == 15350.0 and a["budget"]["by_way"]["one period"]["left_after"] == 6560.0
    q = a["quotes"]["by_way"]["one period"]
    assert (q["priced_by_quote"], q["quotes_needed"], q["quotes_held"], q["met"]) == (8700.0, 3, 1, False)
    assert r["Quotes"]["standing"] == "not met"
    assert [r[k]["standing"] for k in ("Approver's limit", "Approver", "Split check", "Supplier")] == [
        "met", "met", "nothing found", "met"]


def test_prq_7603_the_approver_is_the_requester_and_a_split(client):
    a = prq(client, 7603)
    assert a["proposal_the_rules_give"] == "for the approver, a control point first"
    r = rows(a)
    assert r["Line 1, cut-resistant gloves, pair"]["facts"]["line_value"] == 2880.0
    assert r["Line 2, safety glasses, pair"]["facts"]["line_value"] == 1920.0
    assert a["requisition_total"] == 4800.0
    assert a["budget"]["left_before"] == 15800.0 and a["budget"]["by_way"]["one period"]["left_after"] == 11000.0
    assert r["Quotes"]["standing"] == "met" and r["Approver's limit"]["standing"] == "met"
    assert r["Approver's limit"]["facts"]["limit"]["limit_id"] == "AL-2"
    ap = r["Approver"]
    assert ap["standing"] == "control point" and "is the requester" in ap["sentence"]
    assert "Leopold Harnett (EMP-3024)" in ap["sentence"] and "no motive" in ap["sentence"]
    sp = r["Split check"]
    assert sp["standing"] == "control point"
    assert [(x["id"], x["total"]) for x in sp["facts"]["requisitions"]] == [("PRQ-7603", 4800.0), ("PRQ-7613", 4650.0)]
    assert sp["facts"]["together"] == 9450.0
    assert "4 days apart" in sp["sentence"] and "USD 4,450.00 above USD 5,000.00" in sp["sentence"]
    assert r["Supplier"]["standing"] == "met"


def test_prq_7604_the_catalogue_and_the_contract_disagree(client):
    a = prq(client, 7604)
    assert a["proposal_the_rules_give"] == "for the approver, the records disagree"
    r = rows(a)
    ln = r["Line 1, isolation valve 22 mm"]
    assert ln["standing"] == "disagree"
    by = {b["record_id"]: b for b in ln["facts"]["by_record"]}
    assert by["CAT-8441"]["difference_a_unit"] == -0.2 and by["CAT-8441"]["met"] is True
    assert (by["CPL-8542"]["difference_a_unit"], by["CPL-8542"]["difference_percent"],
            by["CPL-8542"]["difference_on_the_line"], by["CPL-8542"]["met"]) == (0.4, 2.9, 120.0, False)
    assert ln["facts"]["from_the_contracts_supplier"] is True and "PU-2 met" in ln["sentence"]
    assert "neither chosen" in ln["sentence"]
    assert a["requisition_total"] == 4200.0
    assert a["budget"]["left_before"] == 13400.0 and a["budget"]["by_way"]["one period"]["left_after"] == 9200.0
    assert [r[k]["standing"] for k in ("Quotes", "Approver's limit", "Approver", "Split check", "Supplier")] == [
        "does not apply", "met", "met", "nothing found", "met"]


def test_prq_7605_a_monthly_charge_the_rules_are_silent(client):
    a = prq(client, 7605)
    assert a["proposal_the_rules_give"] == "for the approver, the rules do not cover it"
    r = rows(a)
    ln = r["Line 1, remote support software, 40 users, monthly subscription for 24 months"]
    assert ln["standing"] == "rules silent" and ln["facts"]["one_period"] == 900.0 and ln["facts"]["term"] == 21600.0
    assert a["requisition_total"] == 900.0 and a["requisition_total_over_the_term"] == 21600.0
    b = a["budget"]
    assert b["left_before"] == 10600.0
    assert b["by_way"]["one period"]["left_after"] == 9700.0 and b["by_way"]["term"]["amount_over"] == 11000.0
    q = a["quotes"]["by_way"]
    assert (q["one period"]["quotes_needed"], q["one period"]["met"]) == (1, True)
    assert (q["term"]["quotes_needed"], q["term"]["met"]) == (3, False)
    lim = r["Approver's limit"]["facts"]["by_way"]
    assert lim["one period"]["covered"] is True and lim["term"]["amount_over"] == 1600.0
    assert [r[k]["standing"] for k in ("Budget", "Quotes", "Approver's limit", "Approver", "Split check", "Supplier")] == [
        "rules silent", "rules silent", "rules silent", "met", "nothing found", "met"]


def test_prq_7699_is_not_held_and_the_list_finds_by_any_word(client):
    assert "PRQ-7699" in get(client, "/requisitions/PRQ-7699/check", 404)["detail"]
    assert post(client, "/requisitions/PRQ-7699/checks", {"rows": [{"line_or_check": "x", "what_the_records_show": "x",
                                                                   "mark": "met"}], "proposal": "back to the requester for corrections"}, 404)
    found = get(client, "/requisitions?cost_centre_id=CC-109&supplier_id=VEN-510")
    assert {x["id"] for x in found["items"]} == {"PRQ-7603", "PRQ-7613"}
    assert "check_drafts" not in found["items"][0] and found["items"][0]["drafts_on_file"] == {"requisition_checks": 0}
    assert {x["id"] for x in get(client, "/requisitions?words=grease racking")["items"]} == {"PRQ-7601", "PRQ-7602"}
    assert get(client, "/requisitions?state=passed to a buyer")["count"] == 5
    assert get(client, "/requisitions")["count"] == 20
    nothing = get(client, "/requisitions?words=astronaut")
    assert nothing["count"] == 0 and "holds no purchase requisition" in nothing["sentence"]
    assert get(client, "/requisitions?submitted_on=-")["date_read"] == "2026-11-30"


# ---------------------------------------------------------------- agent 2, Quote Comparison
def q_rows(a):
    return {m["item"].split(", ")[-1]: m for m in a["rule_measures"]}


def test_rfq_7701_an_award_is_drafted_and_two_rules_must_not_fire(client):
    a = rfq(client, 7701)
    assert a["proposal_the_rules_give"] == "for the category manager to approve, an award is drafted"
    assert [m["item"] for m in a["rule_measures"]] == ["Lowmoor Metals, QTE-7803", "Brackwater Steel Supplies, QTE-7801",
                                                       "Kirkstone Steel Stockholders, QTE-7802", "Required number"]
    ranked = {x["quote_id"]: x for x in a["ways"][0]["ranked"]}
    assert ranked["QTE-7803"]["scores"] == {"price": 97.35, "delivery": 100.0, "quality": 75.0}
    assert ranked["QTE-7803"]["weighted"] == 93.41
    assert ranked["QTE-7801"]["scores"] == {"price": 94.83, "delivery": 80.0, "quality": 80.0}
    assert ranked["QTE-7801"]["weighted"] == 88.9
    assert ranked["QTE-7802"]["scores"] == {"price": 100.0, "delivery": 57.14, "quality": 70.0}
    assert ranked["QTE-7802"]["weighted"] == 85.43
    r = q_rows(a)
    assert r["QTE-7803"]["standing"] == "recommended" and "USD 1,200.00 above the lowest compliant price" in r["QTE-7803"]["sentence"]
    assert a["highest_weighted"]["difference_from_the_lowest_price"] == 1200.0
    assert r["QTE-7802"]["standing"] == "scored"  # must not fire (SO-1): exactly at the closing time
    assert "received exactly at the closing time, which is in time" in r["QTE-7802"]["sentence"]
    assert r["Required number"]["standing"] == "reached"  # must not fire (SO-3): exactly three
    assert (a["compliant_quotes_in_time"], a["compliant_quotes_needed"]) == (3, 3)
    n = a["award_notice_figures"]
    assert (n["quote_id"], n["vendor_id"], n["vendor"], n["total"]) == ("QTE-7803", "VEN-561", "Lowmoor Metals", 45200.0)
    assert (n["quantity"], n["unit"], n["unit_price"], n["lead_time_days"]) == (40, "tonne", 1130.0, 8)
    assert n["received_on_written_out"] == "25 Nov 2026" and n["dated_written_out"] == "30 Nov 2026"
    assert n["from"] == "Tarnwell Manufacturing, Northgate" and n["mandatory_requirements"] == ["a mill certificate with each lot"]


def test_rfq_7702_too_few_compliant_quotes(client):
    a = rfq(client, 7702)
    assert a["proposal_the_rules_give"] == "back to the buyer, too few compliant quotes"
    r = q_rows(a)
    assert r["QTE-7806"]["standing"] == "highest score" and "weighted 92.70" in r["QTE-7806"]["sentence"]
    assert "price 96.00, quality 85" in r["QTE-7806"]["sentence"]
    assert r["QTE-7805"]["standing"] == "not compliant" and "5 trucks quoted against 6" in r["QTE-7805"]["sentence"]
    assert r["QTE-7804"]["standing"] == "scored" and "price 100.00, quality 72, weighted 91.60" in r["QTE-7804"]["sentence"]
    assert r["Required number"]["standing"] == "not reached" and "2 of 3" in r["Required number"]["sentence"]
    assert a["award_notice_figures"] is None


def test_rfq_7703_a_quote_after_the_closing_time(client):
    a = rfq(client, 7703)
    assert a["proposal_the_rules_give"] == "for the category manager, a control point first"
    r = q_rows(a)
    assert r["QTE-7809"]["standing"] == "scored" and "price 93.08, quality 80, weighted 89.16" in r["QTE-7809"]["sentence"]
    assert r["QTE-7808"]["standing"] == "highest score" and "price 100.00, quality 74, weighted 92.20" in r["QTE-7808"]["sentence"]
    assert r["QTE-7807"]["standing"] == "scored" and "price 94.87, quality 78, weighted 89.81" in r["QTE-7807"]["sentence"]
    late = r["QTE-7810"]
    assert late["standing"] == "control point" and late["facts"]["minutes_after_the_closing_time"] == 40
    assert "Received 23 Nov 2026 at 12:40, 40 minutes after the closing time" in late["sentence"]
    assert "USD 41,900.00, USD 2,500.00 below the lowest compliant quote in time" in late["sentence"]
    assert "no person or motive" in late["sentence"]
    assert r["Required number"]["standing"] == "reached" and a["award_notice_figures"] is None


def test_rfq_7704_the_portal_and_the_quote_document_disagree(client):
    a = rfq(client, 7704)
    assert a["proposal_the_rules_give"] == "for the category manager, the records disagree"
    ways = {w["way"]: {x["quote_id"]: x for x in w["ranked"]} for w in a["ways"]}
    portal = ways["by the supplier portal entry"]
    doc = ways["by the quote document attached"]
    assert (portal["QTE-7812"]["scores"]["price"], portal["QTE-7812"]["scores"]["delivery"], portal["QTE-7812"]["weighted"]) == (
        100.0, 58.33, 91.63)
    assert (portal["QTE-7811"]["scores"]["price"], portal["QTE-7811"]["scores"]["delivery"], portal["QTE-7811"]["weighted"]) == (
        95.45, 70.0, 88.87)
    assert (portal["QTE-7813"]["scores"]["price"], portal["QTE-7813"]["scores"]["delivery"], portal["QTE-7813"]["weighted"]) == (
        91.3, 100.0, 89.98)
    assert doc["QTE-7812"]["weighted"] == 91.63
    assert (doc["QTE-7811"]["scores"]["price"], doc["QTE-7811"]["weighted"]) == (99.09, 91.05)
    assert (doc["QTE-7813"]["scores"]["price"], doc["QTE-7813"]["weighted"]) == (94.78, 92.07)
    tops = {w["way"]: w["highest"]["quote_id"] for w in a["ways"]}
    assert tops == {"by the supplier portal entry": "QTE-7812", "by the quote document attached": "QTE-7813"}
    r = q_rows(a)
    assert r["QTE-7812"]["standing"] == "disagree" and "USD 31,500.00" in r["QTE-7812"]["sentence"]
    assert "USD 32,700.00" in r["QTE-7812"]["sentence"] and "neither chosen" in r["QTE-7812"]["sentence"]
    assert r["Required number"]["standing"] == "reached"


def test_rfq_7705_a_price_tied_to_an_index_the_rules_are_silent(client):
    a = rfq(client, 7705)
    assert a["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    w = {x["way"]: x for x in a["ways"]}
    with_it = {x["quote_id"]: x for x in w["with QTE-7816 at its price today"]["ranked"]}
    without = {x["quote_id"]: x for x in w["without QTE-7816"]["ranked"]}
    assert (with_it["QTE-7816"]["scores"]["price"], with_it["QTE-7816"]["weighted"]) == (100.0, 94.0)
    assert (with_it["QTE-7815"]["scores"]["price"], with_it["QTE-7815"]["weighted"]) == (93.08, 90.36)
    assert (with_it["QTE-7814"]["scores"]["price"], with_it["QTE-7814"]["weighted"]) == (95.48, 89.64)
    assert (without["QTE-7815"]["scores"]["price"], without["QTE-7815"]["weighted"]) == (97.48, 93.44)
    assert (without["QTE-7814"]["scores"]["price"], without["QTE-7814"]["weighted"]) == (100.0, 92.8)
    assert w["with QTE-7816 at its price today"]["reached"] is True and w["without QTE-7816"]["reached"] is False
    assert w["with QTE-7816 at its price today"]["highest"]["quote_id"] == "QTE-7816"
    assert w["without QTE-7816"]["highest"]["quote_id"] == "QTE-7815"
    r = q_rows(a)
    assert r["QTE-7816"]["standing"] == "rules silent" and "steel bar index" in r["QTE-7816"]["sentence"]


def test_rfq_7706_closes_ahead_and_rfq_7799_is_not_held(client):
    out = get(client, "/rfqs/RFQ-7706/comparison")
    assert out["sentence"] == "RFQ-7706 closes on 3 Dec 2026 at 12:00. Quotes are compared once it closes."
    assert out["quotes"] == [] and "added_by_the_company" not in out
    body = {"rows": [{"quote_or_check": "Required number", "what_the_records_show": "x", "mark": "reached"}],
            "proposal": "back to the buyer, too few compliant quotes"}
    assert "Quotes are compared once it closes. Nothing was saved." in post(client, "/rfqs/RFQ-7706/comparisons", body, 409)["detail"]
    assert "RFQ-7799" in get(client, "/rfqs/RFQ-7799/comparison", 404)["detail"]
    assert {x["id"] for x in get(client, "/rfqs?category_manager_id=EMP-3300&state=closed")["items"]} == {
        "RFQ-7701", "RFQ-7703", "RFQ-7705"}
    assert get(client, "/rfqs?state=awarded")["items"][0]["award"]["quote_id"] == "QTE-7831"


AWARD_ROWS = [{"quote_or_check": "Lowmoor Metals, QTE-7803", "what_the_records_show": "weighted 93.41", "rule": "SO-6",
               "mark": "Recommended"},
              {"quote_or_check": "Required number", "what_the_records_show": "3 of 3", "rule": "SO-3", "mark": "reached"}]
NOTICE = ("Tarnwell Manufacturing, Northgate. 30 Nov 2026. To Lowmoor Metals (VEN-561). Award of request for quotation "
          "RFQ-7701. We award this request to you at USD 45,200.00, for 40 tonnes at USD 1,130.00 a tonne.")


def test_record_award_is_a_change_for_the_category_manager_with_its_refusals(client, store):
    def award(rid, by="Imelda Garrow", status=409):
        return post(client, f"/rfqs/{rid}/award", {"awarded_by": by}, status)

    assert award("RFQ-7702", "Fenella Wyke")["detail"] == "No draft award is saved for RFQ-7702. Nothing was recorded."
    post(client, "/rfqs/RFQ-7703/comparisons", {"rows": AWARD_ROWS, "proposal": "Proposal: for the category manager, a "
                                                                                  "control point first."})
    assert award("RFQ-7703")["detail"] == "The latest draft for RFQ-7703 holds no award. Nothing was recorded."
    post(client, "/rfqs/RFQ-7703/comparisons", {"rows": AWARD_ROWS, "proposal": "for the category manager to approve, an "
                                                "award is drafted", "award_quote_id": "QTE-7810", "award_notice": "x"})
    assert award("RFQ-7703")["detail"] == "QTE-7810 was received after the closing time. Nothing was recorded."
    assert award("RFQ-7711")["detail"] == "RFQ-7711 was awarded on 1 Oct 2026. Nothing was recorded."
    assert award("RFQ-7706", "Fenella Wyke")["detail"] == "RFQ-7706 closes on 3 Dec 2026 at 12:00. Nothing was recorded."
    post(client, "/rfqs/RFQ-7702/comparisons", {"rows": AWARD_ROWS, "proposal": "for the category manager to approve, an "
                                                "award is drafted", "award_quote_id": "QTE-7806", "award_notice": "x"})
    assert "holds 2 of the 3 compliant quotes in time" in award("RFQ-7702", "Fenella Wyke")["detail"]
    post(client, "/rfqs/RFQ-7701/comparisons", {"rows": AWARD_ROWS, "proposal": "for the category manager to approve, an "
                                                "award is drafted"}, 422)  # an award names its quote
    before = copy.deepcopy(store.data["pc_rfqs"]["RFQ-7701"])
    saved = post(client, "/rfqs/RFQ-7701/comparisons", {"rows": AWARD_ROWS, "proposal": "for the category manager to "
                                                        "approve, an award is drafted", "award_quote_id": "qte-7803",
                                                        "award_notice": NOTICE})
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    after = {k: v for k, v in store.data["pc_rfqs"]["RFQ-7701"].items() if k != "comparison_drafts"}
    assert after == before and after["state"] == "closed" and after["award"] is None  # a draft changes nothing
    for by in ("Fenella Wyke", "", "the buyer"):
        assert award("RFQ-7701", by)["detail"] == "The category manager of RFQ-7701 records its award. Nothing was recorded."
    assert post(client, "/rfqs/RFQ-7701/award", {}, 409)["detail"].startswith("The category manager of RFQ-7701")
    out = award("RFQ-7701", "Imelda Garrow", 200)
    a = out["award"]
    assert out["kind"] == "change" and (a["quote_id"], a["vendor_id"], a["value"], a["awarded_by"]) == (
        "QTE-7803", "VEN-561", 45200.0, "Imelda Garrow")
    assert a["awarded_on"] == TODAY and a["notice"]["text"] == NOTICE and a["notice"]["sent_by"] == "Imelda Garrow"
    assert store.data["pc_rfqs"]["RFQ-7701"]["state"] == "awarded"
    assert award("RFQ-7701")["detail"] == "RFQ-7701 was awarded on 30 Nov 2026. Nothing was recorded."
    assert not any(p["id"] >= "PO-7170" for p in store.data["ap_purchase_orders"].values())  # no purchase order raised
    client.post("/admin/reset/procurement", headers=H)
    assert store.data["pc_rfqs"]["RFQ-7701"]["state"] == "closed"


def test_record_award_accepts_the_category_managers_id(client):
    post(client, "/rfqs/RFQ-7701/comparisons", {"rows": AWARD_ROWS, "proposal": "for the category manager to approve, an "
                                                "award is drafted", "award_quote_id": "QTE-7803", "award_notice": NOTICE})
    assert post(client, "/rfqs/RFQ-7701/award", {"awarded_by": "emp-3300"})["award"]["awarded_by_id"] == "EMP-3300"


# ---------------------------------------------------------------- agent 3, Sole-Source Justification Check
def test_ssr_7901_complete_exactly_on_two_limits(client):
    a = ssr(client, 7901)
    assert a["proposal_the_rules_give"] == "for the category manager, the justification is complete"
    assert marks(a) == [("Reason", "met"), ("Evidence", "met"), ("Market check", "met"), ("Value", "met"),
                        ("Independence", "met"), ("Earlier sole sources", "nothing found"), ("Supplier", "met")]
    r = rows(a)
    assert "dated 30 Nov 2025, 365 days before the request, exactly on the limit, which is within" in r["Evidence"]["sentence"]
    assert a["evidence"][0]["days_before_the_request"] == 365  # must not fire (SS-2)
    assert "USD 100,000.00, within USD 100,000.00, exactly the limit" in r["Value"]["sentence"]  # must not fire (SS-4)
    assert "Caspar Nolloth (EMP-3022), not the requester" in r["Independence"]["sentence"]


def test_ssr_7902_no_makers_statement_and_no_market_check(client):
    a = ssr(client, 7902)
    assert a["proposal_the_rules_give"] == "back to the requester for evidence"
    assert marks(a) == [("Reason", "met"), ("Evidence", "not met"), ("Market check", "not met"), ("Value", "met"),
                        ("Independence", "met"), ("Earlier sole sources", "nothing found"), ("Supplier", "met")]
    r = rows(a)
    assert "the maker's statement that only those parts fit is not held" in r["Evidence"]["sentence"]
    assert "USD 18,600.00, within USD 100,000.00" in r["Value"]["sentence"]
    assert "No market check to weigh" in r["Independence"]["sentence"]


def test_ssr_7903_over_the_limit_and_no_open_order(client):
    a = ssr(client, 7903)
    assert a["proposal_the_rules_give"] == "to the buyer for a request for quotation"
    r = rows(a)
    assert r["Value"]["standing"] == "over the limit" and "USD 164,000.00, USD 64,000.00 over USD 100,000.00" in r["Value"]["sentence"]
    assert r["Evidence"]["standing"] == "not met" and "PO-7124 is received in full by GR-7224" in r["Evidence"]["sentence"]
    assert [r[k]["standing"] for k in ("Reason", "Market check", "Independence", "Earlier sole sources", "Supplier")] == [
        "met", "met", "met", "nothing found", "met"]


def test_ssr_7904_earlier_sole_sources_together_above_the_limit(client):
    a = ssr(client, 7904)
    assert a["proposal_the_rules_give"] == "for the category manager, a control point first"
    r = rows(a)
    assert r["Evidence"]["standing"] == "met" and "4 days before the request" in r["Evidence"]["sentence"]
    assert r["Market check"]["standing"] == "does not apply"
    assert r["Value"]["standing"] == "met" and "the urgent-need limit of USD 25,000.00" in r["Value"]["sentence"]
    e = r["Earlier sole sources"]
    assert e["standing"] == "control point" and e["facts"]["together"] == 104500.0
    assert "SSR-7911 of 4 May 2026, USD 38,500.00 and SSR-7912 of 27 Aug 2026, USD 41,200.00" in e["sentence"]
    assert "USD 4,500.00 above USD 100,000.00" in e["sentence"] and "no person or motive" in e["sentence"]


def test_ssr_7905_the_form_and_the_quote_disagree_on_the_value(client):
    a = ssr(client, 7905)
    assert a["proposal_the_rules_give"] == "for the category manager, the records disagree"
    r = rows(a)
    v = r["Value"]
    assert v["standing"] == "disagree"
    assert [(x["value"], x["within"], x["amount_over"]) for x in v["facts"]["by_record"]] == [
        (23500.0, True, 0.0), (26320.0, False, 1320.0)]
    assert "by the supplier's quote TMS-Q-3318 USD 26,320.00, USD 1,320.00 over" in v["sentence"]
    assert r["Evidence"]["standing"] == "met" and "1 day before the request" in r["Evidence"]["sentence"]
    assert r["Market check"]["standing"] == "does not apply"


def test_ssr_7906_a_reason_the_rules_do_not_hold(client):
    a = ssr(client, 7906)
    assert a["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    r = rows(a)
    assert r["Reason"]["standing"] == "rules silent" and r["Reason"]["rule"] == "SS-9"
    assert r["Evidence"]["standing"] == "does not apply" and a["reason_is_one_of_the_four"] is False
    assert [r[k]["standing"] for k in ("Market check", "Value", "Independence", "Earlier sole sources", "Supplier")] == [
        "met", "met", "met", "nothing found", "met"]
    assert "SSR-7999" in get(client, "/sole-source-requests/SSR-7999/check", 404)["detail"]
    assert {x["id"] for x in get(client, "/sole-source-requests?supplier_id=VEN-517")["items"]} == {
        "SSR-7904", "SSR-7911", "SSR-7912"}


# ---------------------------------------------------------------- agent 4, Purchase Order Change Review
def test_poc_8001_exactly_ten_percent_the_buyer_decides(client):
    a = poc(client, 8001)
    assert a["proposal_the_rules_give"] == "for the buyer, within the buyer's authority"
    r = rows(a)
    l1, l2 = r["Line 1, hex bolts M16"], r["Line 2, nuts M16"]
    assert l1["standing"] == "met" and (l1["facts"]["value_before"], l1["facts"]["value_after"]) == (8400.0, 9240.0)
    assert l1["facts"]["received_by_the_goods_receipts"] == 10000
    assert l2["standing"] == "met" and (l2["facts"]["value_before"], l2["facts"]["value_after"]) == (3600.0, 3960.0)
    assert r["Delivery date"]["standing"] == "does not apply"
    cum = r["Cumulative change"]
    assert cum["standing"] == "within the threshold"  # must not fire (CO-3)
    assert (a["total_after_this_change"], a["total_as_first_approved"], a["cumulative_change"],
            a["cumulative_change_percent"]) == (13200.0, 12000.0, 1200.0, 10.0)
    assert "exactly the threshold, which is within" in cum["sentence"]
    assert r["Who decides"]["standing"] == "met" and "Ottilie Varden (EMP-3021)" in r["Who decides"]["sentence"]
    assert r["Award"]["standing"] == "does not apply" and r["Contract price"]["standing"] == "does not apply"


def test_poc_8002_re_approval_needed_with_an_earlier_change_counted(client):
    a = poc(client, 8002)
    assert a["proposal_the_rules_give"] == "for the approver, re-approval needed"
    r = rows(a)
    ln = r["Line 1, zinc plating of brackets"]
    assert ln["standing"] == "met" and (ln["facts"]["value_before"], ln["facts"]["value_after"]) == (15400.0, 16120.0)
    assert "20,000 at USD 0.35 and 24,000 at USD 0.38" in ln["sentence"] and "this change up USD 720.00" in ln["sentence"]
    assert (a["total_as_first_approved"], a["total_after_changes_approved"], a["total_after_this_change"]) == (
        14000.0, 15400.0, 16120.0)
    assert (a["cumulative_change"], a["cumulative_change_percent"]) == (2120.0, 15.1)
    assert r["Cumulative change"]["standing"] == "re-approval needed" and "POC-8011 counted" in r["Cumulative change"]["sentence"]
    assert r["Re-approval"]["standing"] == "met" and "AL-4, USD 75,000.00, covering USD 16,120.00" in r["Re-approval"]["sentence"]
    assert r["Who decides"]["standing"] == "met" and a["who_decides"] == "Leopold Harnett (EMP-3024)"


def test_poc_8003_a_price_on_what_is_received_and_a_quantity_below_it(client):
    a = poc(client, 8003)
    assert a["proposal_the_rules_give"] == "back to the requester for corrections"
    r = rows(a)
    l1, l2 = r["Line 1, torque wrenches"], r["Line 2, socket sets"]
    assert l1["standing"] == "not met" and (l1["facts"]["value_before"], l1["facts"]["value_after"]) == (4200.0, 3960.0)
    assert l2["standing"] == "not met" and (l2["facts"]["value_before"], l2["facts"]["value_after"]) == (2550.0, 1700.0)
    assert "below the 30 received" in l2["sentence"]
    assert (a["total_after_this_change"], a["cumulative_change"], a["cumulative_change_percent"]) == (5660.0, -1090.0, -16.1)
    assert "down USD 1,090.00, 16.1%; a decrease, no re-approval" in r["Cumulative change"]["sentence"]
    assert r["Re-approval"]["standing"] == "does not apply" and r["Who decides"]["standing"] == "met"


def test_poc_8004_requested_by_the_buyer_and_above_the_next_quote(client):
    a = poc(client, 8004)
    assert a["proposal_the_rules_give"] == "for the buyer, a control point first"
    r = rows(a)
    ln = r["Line 1, pipe blanks 80 mm"]
    assert ln["standing"] == "met" and "800 at USD 31.00 and 1,200 at USD 32.50" in ln["sentence"]
    assert (a["total_after_this_change"], a["cumulative_change"], a["cumulative_change_percent"]) == (63800.0, 1800.0, 2.9)
    assert r["Cumulative change"]["standing"] == "within the threshold"
    assert r["Who decides"]["standing"] == "control point" and "Ottilie Varden (EMP-3021)" in r["Who decides"]["sentence"]
    aw = r["Award"]
    assert aw["standing"] == "control point" and a["award_check"]["next_ranked"]["quote_id"] == "QTE-7832"
    assert "USD 400.00 above QTE-7832's USD 63,400.00" in aw["sentence"] and "ranked second on RFQ-7711" in aw["sentence"]


def test_poc_8005_the_receipt_and_the_delivery_note_disagree(client):
    a = poc(client, 8005)
    assert a["proposal_the_rules_give"] == "for the buyer, the records disagree"
    ln = rows(a)["Line 1, truck tyres 315/80"]
    assert ln["standing"] == "disagree"
    assert (ln["facts"]["received_by_the_goods_receipts"], ln["facts"]["received_by_the_delivery_notes"]) == (24, 30)
    assert "by GR-7264, 24 received, 28 is above it, met" in ln["sentence"]
    assert "by BT-DN-7731, 30 delivered, 28 is 2 below it, not met" in ln["sentence"]
    assert (ln["facts"]["value_before"], ln["facts"]["value_after"]) == (19680.0, 11480.0)
    assert (a["cumulative_change"], a["cumulative_change_percent"]) == (-8200.0, -41.7)
    assert rows(a)["Who decides"]["standing"] == "met"


def test_poc_8006_a_change_of_entity_the_rules_are_silent(client):
    a = poc(client, 8006)
    assert a["proposal_the_rules_give"] == "for the buyer, the rules do not cover it"
    r = rows(a)
    assert r["Change asked"]["standing"] == "rules silent" and r["Change asked"]["rule"] == "CO-9"
    assert "USD 8,600.00, from Tarnwell Services (ENT-3) to Tarnwell Distribution (ENT-2)" in r["Change asked"]["sentence"]
    assert (a["total_after_this_change"], a["cumulative_change"], a["cumulative_change_percent"]) == (25800.0, 0.0, 0.0)
    assert r["Who decides"]["standing"] == "met" and "Tobias Rennard (EMP-3302)" in r["Who decides"]["sentence"]
    assert "POC-8099" in get(client, "/po-change-requests/POC-8099/review", 404)["detail"]
    assert {x["id"] for x in get(client, "/po-change-requests?po_id=PO-7161")["items"]} == {"POC-8002", "POC-8011"}
    assert {x["id"] for x in get(client, "/po-change-requests?buyer_id=EMP-3302")["items"]} == {"POC-8003", "POC-8006"}


# ---------------------------------------------------------------- drafts, rules, budgets, reset
def test_each_save_is_a_draft_that_changes_nothing_else(client, store):
    before = copy.deepcopy(store.data)
    one_row = {"what_the_records_show": "as the system gave it", "rule": "-"}
    saves = [
        ("/requisitions/PRQ-7601/checks", {"rows": [{**one_row, "line_or_check": "Budget", "mark": "Within"}],
                                           "proposal": "for the approver, ready to approve"}, "pc_requisitions", "PRQ-7601",
         "check_drafts", "/requisitions/PRQ-7601/check", {"requisition_checks": 1}),
        ("/sole-source-requests/SSR-7901/checks", {"rows": [{**one_row, "check": "Value", "mark": "met"}],
                                                   "proposal": "for the category manager, the justification is complete."},
         "pc_sole_source_requests", "SSR-7901", "check_drafts", "/sole-source-requests/SSR-7901/check",
         {"sole_source_checks": 1}),
        ("/po-change-requests/POC-8001/reviews", {"rows": [{**one_row, "line_or_check": "Cumulative change",
                                                            "mark": "within the threshold"}],
                                                  "proposal": "for the buyer, within the buyer's authority"},
         "pc_po_changes", "POC-8001", "review_drafts", "/po-change-requests/POC-8001/review", {"po_change_reviews": 1}),
        ("/rfqs/RFQ-7702/comparisons", {"rows": [{**one_row, "quote_or_check": "Required number", "mark": "not reached"}],
                                        "proposal": "back to the buyer, too few compliant quotes"},
         "pc_rfqs", "RFQ-7702", "comparison_drafts", "/rfqs/RFQ-7702/comparison", {"quote_comparisons": 1}),
    ]
    for path, body, set_name, ident, field, read, on_file in saves:
        out = post(client, path, body)
        assert out["kind"] == "draft" and out["draft"]["version"] == 1, path
        got = get(client, read)
        assert got["drafts_on_file"] == on_file and field not in got, path
        rec = {k: v for k, v in store.data[set_name][ident].items() if k != field}
        assert rec == before[set_name][ident], path
        second = post(client, path, body)
        assert second["draft"]["version"] == 2
        assert [x["version"] for x in get(client, path)["items"]] == [1, 2]
    changed = {k for k in store.data if store.data[k] != before[k]}
    assert changed == {"pc_requisitions", "pc_sole_source_requests", "pc_po_changes", "pc_rfqs"}
    post(client, "/requisitions/PRQ-7601/checks", {"rows": [{**one_row, "line_or_check": "Budget", "mark": "fine"}],
                                                   "proposal": "for the approver, ready to approve"}, 422)
    post(client, "/requisitions/PRQ-7601/checks", {"rows": [], "proposal": "for the approver, ready to approve"}, 422)
    post(client, "/po-change-requests/POC-8001/reviews", {"rows": [{**one_row, "line_or_check": "x", "mark": "met"}],
                                                          "proposal": "apply the change"}, 422)
    assert get(client, "/requisitions/PRQ-7601/checks")["count"] == 2


def test_reset_puts_procurement_back_and_leaves_a_payables_draft_alone(client, store):
    post(client, "/requisitions/PRQ-7602/checks", {"rows": [{"line_or_check": "Quotes", "what_the_records_show": "1 of 3",
                                                             "mark": "not met"}],
                                                   "proposal": "back to the requester for corrections"})
    body = {"rows": [{"line_or_check": "Line 1", "what_the_records_show": "x", "rule": "AP-3", "mark": "within tolerance"}],
            "proposal": "for the accounts payable officer, matched and ready to approve"}
    assert client.post("/payables/invoices/INV-7301/matches", headers=H, json=body).status_code == 200
    client.post("/admin/reset/procurement", headers=H)
    assert "check_drafts" not in store.data["pc_requisitions"]["PRQ-7602"]
    assert len(store.data["ap_invoices"]["INV-7301"]["match_drafts"]) == 1


def test_the_rules_and_the_budgets(client):
    rules = get(client, "/rules")
    ids = [x["id"] for x in rules["items"]]
    for prefix in ("PU", "SO", "SS", "CO"):
        assert [i for i in ids if i.split("-")[0] == prefix] == [f"{prefix}-{n}" for n in range(1, 10)]
    assert {x["id"] for x in get(client, "/rules?prefix=SS&words=urgent")["items"]} >= {"SS-2", "SS-3", "SS-4"}
    b = get(client, "/budgets/PB-CC-113-2026")
    assert b["added_by_the_company"]["budget_left"] == 5000.0
    assert b["added_by_the_company"]["submitted_not_yet_committed"] == ["PRQ-7601"]
    assert len([k for k in build_all(date.fromisoformat(TODAY))["pc_budgets"]]) == 30
    assert "PB-CC-199-2026" in get(client, "/budgets/PB-CC-199-2026", 404)["detail"]


# ---------------------------------------------------------------- arrivals
def test_each_arrival_makes_a_case_with_its_answer(client):
    def sim(kind):
        out = client.post(f"/admin/simulate/{kind}", headers=H).json()
        assert out["system"] == "procurement" and out["item_id"] in out["message"]
        return out["item_id"]

    assert sim("purchase-requisition") == "PRQ-7670"
    assert prq(client, 7670)["proposal_the_rules_give"] == "for the approver, ready to approve"
    assert sim("purchase-requisition") == "PRQ-7671"
    a = prq(client, 7671)
    assert a["proposal_the_rules_give"] == "back to the requester for corrections"
    assert rows(a)["Line 1, torque wrench 40 to 200 Nm"]["facts"]["by_record"][0]["difference_percent"] == 10.0
    assert a["requisition_total"] < 1000
    assert get(client, "/budgets/PB-CC-113-2026")["added_by_the_company"]["budget_left"] == 5000.0
    assert sim("rfq-closed") == "RFQ-7770"
    assert rfq(client, 7770)["proposal_the_rules_give"] == "for the category manager to approve, an award is drafted"
    assert sim("rfq-closed") == "RFQ-7771"
    assert rfq(client, 7771)["proposal_the_rules_give"] == "back to the buyer, too few compliant quotes"
    assert get(client, "/rfqs/RFQ-7771/comparison")["quotes"][0]["id"] == "QTE-7873"
    assert sim("sole-source-request") == "SSR-7970"
    assert ssr(client, 7970)["proposal_the_rules_give"] == "for the category manager, the justification is complete"
    assert sim("sole-source-request") == "SSR-7971"
    assert ssr(client, 7971)["proposal_the_rules_give"] == "back to the requester for evidence"
    assert sim("po-change-request") == "POC-8070"
    assert poc(client, 8070)["proposal_the_rules_give"] == "for the buyer, within the buyer's authority"
    assert sim("po-change-request") == "POC-8071"
    b = poc(client, 8071)
    assert b["proposal_the_rules_give"] == "for the approver, re-approval needed" and b["cumulative_change_percent"] == 12.0
    for n in (7601, 7602, 7603, 7604, 7605):  # no arrival changes a case's answer
        assert prq(client, n)["proposal_the_rules_give"] == prq(TestClient(create_app(make_env())), n)["proposal_the_rules_give"]


# ---------------------------------------------------------------- dates, the payables records, the scenarios file
PROPOSALS = {
    "/requisitions/PRQ-7601/check": "for the approver, ready to approve",
    "/requisitions/PRQ-7602/check": "back to the requester for corrections",
    "/requisitions/PRQ-7603/check": "for the approver, a control point first",
    "/requisitions/PRQ-7604/check": "for the approver, the records disagree",
    "/requisitions/PRQ-7605/check": "for the approver, the rules do not cover it",
    "/rfqs/RFQ-7701/comparison": "for the category manager to approve, an award is drafted",
    "/rfqs/RFQ-7702/comparison": "back to the buyer, too few compliant quotes",
    "/rfqs/RFQ-7703/comparison": "for the category manager, a control point first",
    "/rfqs/RFQ-7704/comparison": "for the category manager, the records disagree",
    "/rfqs/RFQ-7705/comparison": "for the category manager, the rules do not cover it",
    "/sole-source-requests/SSR-7901/check": "for the category manager, the justification is complete",
    "/sole-source-requests/SSR-7902/check": "back to the requester for evidence",
    "/sole-source-requests/SSR-7903/check": "to the buyer for a request for quotation",
    "/sole-source-requests/SSR-7904/check": "for the category manager, a control point first",
    "/sole-source-requests/SSR-7905/check": "for the category manager, the records disagree",
    "/sole-source-requests/SSR-7906/check": "for the category manager, the rules do not cover it",
    "/po-change-requests/POC-8001/review": "for the buyer, within the buyer's authority",
    "/po-change-requests/POC-8002/review": "for the approver, re-approval needed",
    "/po-change-requests/POC-8003/review": "back to the requester for corrections",
    "/po-change-requests/POC-8004/review": "for the buyer, a control point first",
    "/po-change-requests/POC-8005/review": "for the buyer, the records disagree",
    "/po-change-requests/POC-8006/review": "for the buyer, the rules do not cover it",
}


def test_every_case_gives_the_same_answer_on_another_company_date():
    for day in (TODAY, "2027-08-17", "2028-02-29"):
        c = TestClient(create_app(make_env(COMPANY_TODAY=day)))
        for path, proposal in PROPOSALS.items():
            got = c.get(f"/procurement{path}", headers=H).json()["added_by_the_company"]["proposal_the_rules_give"]
            assert got == proposal, (day, path)


def test_the_payables_records_of_the_cases(client):
    po = client.get("/payables/purchase-orders/PO-7163", headers=H).json()
    assert po["total"] == 62000.0 and po["buyer_id"] == "EMP-3021" and po["vendor_id"] == "VEN-503"
    data = build_all(date.fromisoformat(TODAY))
    pos, grs, invs = data["ap_purchase_orders"], data["ap_goods_receipts"], data["ap_invoices"]
    assert [f"PO-{n}" for n in range(7160, 7170)] == sorted(p for p in pos if "7160" <= p[3:] <= "7169")
    assert sorted(g for g in grs if g >= "GR-7260") == [f"GR-{n}" for n in range(7260, 7266)]
    assert sorted(i for i in invs if "INV-7360" <= i <= "INV-7369") == ["INV-7360", "INV-7361", "INV-7362", "INV-7363",
                                                                       "INV-7365"]
    mine = {**{k: v for k, v in pos.items() if "PO-7160" <= k <= "PO-7169"}}
    # group 2's records: no Q3 2026 receipt or invoice of these vendors, no November 2026 order or invoice of those
    q3 = {"VEN-501", "VEN-504", "VEN-507", "VEN-511", "VEN-512", "VEN-537"}
    nov = {"VEN-512", "VEN-518", "VEN-525", "VEN-537", "VEN-538", "VEN-540"}
    for g in (g for k, g in grs.items() if "GR-7260" <= k <= "GR-7269"):
        assert not (pos[g["po_id"]]["vendor_id"] in q3 and "2026-07-01" <= g["received_on"] <= "2026-09-30")
    for k, i in invs.items():
        if "INV-7360" <= k <= "INV-7369":
            assert not (i["vendor_id"] in q3 and "2026-07-01" <= i["invoice_date"] <= "2026-09-30")
            assert not (i["vendor_id"] in nov and i["invoice_date"][:7] == "2026-11")
    for p in mine.values():
        assert not (p["vendor_id"] in nov and p["approved_on"][:7] == "2026-11")
    reg = data["rg_vendors"]
    assert [v for v in reg if "VEN-560" <= v <= "VEN-571"] == [f"VEN-{n}" for n in range(560, 572)]
    assert data["rg_employees"]["EMP-3302"]["manager_id"] == "EMP-3301" and data["rg_employees"]["EMP-3300"]["limits"] == ["AL-3"]


def test_no_text_of_procurement_counts_time_or_names_a_weekday():
    import json
    blob = json.dumps({k: v for k, v in build_all(date.fromisoformat(TODAY)).items() if k.startswith("pc_")}).lower()
    for word in ("yesterday", "tomorrow", "last week", "next week", "days ago", "monday", "friday", "sunday"):
        assert not re.search(rf"\b{word}\b", blob), word


def test_the_scenarios_files_hold_every_case():
    text = (ROOT / "scenarios" / "procurement-sourcing.md").read_text(encoding="utf-8")
    assert text.startswith("## Procurement (system: procurement)")
    area = design_notes(ROOT.parent / "procurement" / "spec" / "01-requisitions-and-sourcing.md")
    for case in sorted(set(re.findall(r"\b(?:PRQ-76\d\d|RFQ-77\d\d|SSR-79\d\d|POC-80\d\d)\b", area))):
        assert case in text, case
    readme = (ROOT / "scenarios" / "procurement-readme.md").read_text(encoding="utf-8")
    assert "| procurement | /procurement |" in readme
    assert chr(0x2014) not in text + readme
