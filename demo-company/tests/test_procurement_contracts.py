"""Procurement, the contracts desk: every right answer of scenarios/procurement-contracts.md proved against the service, the
rules that must not fire, the control points, that a draft changes nothing, the arrivals, other company dates, and the
records the cases sit on."""
import pytest
import copy
import json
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


def rnw(client, contract="today"):
    return get(client, f"/renewal-watch?contract={contract}")["added_by_the_company"]


def ocr(client, cc, month="October 2026"):
    return get(client, f"/off-contract-reviews/{cc}?month={month}")["added_by_the_company"]


def cck(client, ctr):
    return get(client, f"/clause-checks/{ctr}")["added_by_the_company"]


def way(a, cid):
    return next(x for x in a["contracts_worked_out"] if x["contract_id"] == cid)


# ---------------------------------------------------------------- agent 1, Contract Renewal Watch
def test_ctr_8601_renew_exactly_60_days_and_exactly_the_last_day(client):
    a = rnw(client, "CTR-8601")
    assert marks(a) == [("CTR-8601", "renew")] and a["proposal_the_rules_give"] == "for the category manager, a renewal to decide"
    w = way(a, "CTR-8601")["ways"][0]
    assert (w["notice_date"], w["days_ahead"], w["in_window"]) == ("2027-01-29", 60, True)  # the window's last day: in
    assert w["holidays_left_out"] == ["Founding Day (9 Mar 2027)"]
    assert (w["notice_date_with_holidays_counted_as_working_days"], w["days_ahead_with_holidays_counted"]) == ("2027-02-01", 63)
    t = w["next_term"]
    assert (t["next_term_ends"], t["last_allowed_day"], t["standing"], t["exactly_the_last_day"]) == \
        ("2028-03-29", "2028-03-29", "within", True)
    s = way(a, "CTR-8601")["spend"]
    assert (s["spend"], s["percent"], s["control_point"]) == (61200.0, 102.0, False)
    text = rows(a)["CTR-8601"]["sentence"]
    assert "Notice date 29 Jan 2027, 40 working days before 29 Mar 2027 with Founding Day (9 Mar 2027) left out" in text
    assert "the window's last day, in the window" in text and "exactly the last allowed day (the day before 30 Mar 2028)" in text
    assert "No price review" in text and "Imelda Garrow (EMP-3300)" in text


def test_ctr_8602_give_notice_and_exactly_ten_percent_is_not_a_control_point(client):
    a = rnw(client, "CTR-8602")
    assert marks(a) == [("CTR-8602", "give notice")] and a["proposal_the_rules_give"] == "for the category manager, give notice"
    w = way(a, "CTR-8602")["ways"][0]
    assert (w["notice_date"], w["days_ahead"]) == ("2027-01-01", 32)
    t = w["next_term"]
    assert (t["last_allowed_day"], t["next_term_ends"], t["standing"]) == ("2027-01-31", "2028-01-31", "past")
    s = way(a, "CTR-8602")["spend"]
    assert (s["spend"], s["percent"], s["above"], s["exactly_ten_percent_above"], s["control_point"]) == \
        (39600.0, 110.0, 3600.0, True, False)
    assert "exactly 10.0%, not a control point (CT-7)" in rows(a)["CTR-8602"]["sentence"]


def test_ctr_8603_review_terms_with_a_control_point_row(client):
    a = rnw(client, "CTR-8603")
    assert marks(a) == [("CTR-8603", "review terms"), ("Spend above the yearly value, CTR-8603", "control point")]
    assert a["proposal_the_rules_give"] == "for the category manager, review terms"
    c = way(a, "CTR-8603")
    w = c["ways"][0]
    assert (w["notice_date"], w["days_ahead"]) == ("2027-01-14", 45)
    assert (w["next_term"]["next_term_ends"], w["next_term"]["last_allowed_day"]) == ("2028-02-29", "2029-02-28")
    pr = c["price_review"]
    assert (pr["on"], pr["days_ahead"], pr["basis"], pr["cap_percent"], pr["in_window"]) == \
        ("2027-01-01", 32, "the published road fuel index", 4.0, True)
    assert (c["spend"]["spend"], c["spend"]["percent"], c["spend"]["above"]) == (198000.0, 113.1, 23000.0)
    control = rows(a)["Spend above the yearly value, CTR-8603"]["sentence"]
    assert "USD 198,000.00 against USD 175,000.00 a year, 113.1%, USD 23,000.00 above" in control
    assert "no person or motive" in control


def test_ctr_8604_nothing_due_61_days_is_one_past_the_window(client):
    a = rnw(client, "CTR-8604")
    assert marks(a) == [("CTR-8604", "nothing due")] and a["proposal_the_rules_give"] == "for the category manager, nothing due"
    w = way(a, "CTR-8604")["ways"][0]
    assert (w["notice_date"], w["days_ahead"], w["in_window"]) == ("2027-01-30", 61, False)
    assert w["next_term"]["standing"] == "does not apply"
    assert way(a, "CTR-8604")["spend"]["percent"] == 96.0
    assert "the end date less 90 calendar days" in rows(a)["CTR-8604"]["sentence"]


def test_ctr_8605_the_record_and_its_signed_clause_disagree(client):
    a = rnw(client, "CTR-8605")
    assert marks(a) == [("CTR-8605", "disagree")]
    assert a["proposal_the_rules_give"] == "for the category manager, the records disagree"
    c = way(a, "CTR-8605")
    rec, cl = c["ways"]
    assert (rec["notice_date"], rec["days_ahead"], rec["in_window"], rec["mark"]) == ("2026-12-31", 31, True, "renew")
    assert (cl["clause_id"], cl["notice_date"], cl["days_ahead"], cl["in_window"], cl["mark"]) == \
        ("CLS-8605-9", "2027-01-30", 61, False, "nothing due")
    assert c["next_term"]["next_term_ends"] == "2028-03-31" and c["next_term"]["last_allowed_day"] == "2029-03-31"
    assert c["spend"]["percent"] == 93.8
    assert "neither is chosen" in rows(a)["CTR-8605"]["sentence"]
    assert get(client, "/renewal-watch?contract=CTR-8605")["contracts"][0]["signed_text_clauses_on_term"][0]["id"] == "CLS-8605-9"


def test_ctr_8606_month_to_month_the_rules_are_silent(client):
    a = rnw(client, "CTR-8606")
    assert marks(a) == [("CTR-8606", "rules silent")]
    assert a["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    w = way(a, "CTR-8606")["ways"][0]
    assert (w["notice_date"], w["days_ahead"]) == ("2026-12-01", 1)
    assert w["next_term"]["standing"] == "cannot be told"
    assert way(a, "CTR-8606")["spend"]["percent"] == 90.0
    assert "the rules hold nothing on it (CT-9)" in a["rules_silent_sentence"]


def test_the_clocks_run_of_day_0(client):
    out = get(client, "/renewal-watch")
    assert out["id"] == "RNW-2026-11-30" and out["run_for"] == "today"
    a = out["added_by_the_company"]
    assert marks(a) == [("CTR-8606", "rules silent"), ("CTR-8605", "disagree"), ("CTR-8602", "give notice"),
                        ("CTR-8603", "review terms"), ("Spend above the yearly value, CTR-8603", "control point"),
                        ("CTR-8601", "renew")]
    assert (a["window_from"], a["window_to"]) == ("2026-11-30", "2027-01-29")
    assert a["summary_names"] == ["CTR-8606", "CTR-8605"]
    assert [(w["category_manager_id"], w["contracts"]) for w in a["waits_for"]] == [
        ("EMP-3300", ["CTR-8601"]), ("EMP-3301", ["CTR-8606", "CTR-8605", "CTR-8602", "CTR-8603"])]
    assert a["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    for blank in ("today", "-", "", "2026-11-30", "30 Nov 2026"):
        assert get(client, f"/renewal-watch?contract={blank}")["id"] == "RNW-2026-11-30"


def test_plain_contracts_are_out_of_the_window_and_nothing_due(client):
    expect = {"CTR-8607": ("2027-03-02", 92), "CTR-8608": ("2027-10-02", 306), "CTR-8640": ("2027-03-30", 120),
              "CTR-8641": ("2027-09-11", 285)}
    for cid, (nd, days) in expect.items():
        a = rnw(client, cid)
        assert marks(a) == [(cid, "nothing due")] and a["proposal_the_rules_give"] == "for the category manager, nothing due"
        w = way(a, cid)["ways"][0]
        assert (w["notice_date"], w["days_ahead"]) == (nd, days), cid
    a = rnw(client, "CTR-8641")
    assert way(a, "CTR-8641")["spend"]["spend"] is None and "Spend cannot be told" in rows(a)["CTR-8641"]["sentence"]
    listed = get(client, "/contracts?state=active")
    assert listed["count"] == 10 and {x["id"] for x in listed["items"]} >= {"CTR-8607", "CTR-8608", "CTR-8640", "CTR-8641"}
    assert get(client, "/contracts?state=draft")["count"] == 6
    assert [x["id"] for x in get(client, "/contracts?category_manager_id=EMP-3300&state=active")["items"]] == [
        "CTR-8601", "CTR-8604", "CTR-8640", "CTR-8641"]
    assert [x["id"] for x in get(client, "/contracts?supplier=Fenwick")["items"]] == ["CTR-8603"]
    assert get(client, "/contracts?category=zeppelin")["items"] == []


def test_the_watch_refusals(client):
    assert "CTR-8699" in get(client, "/renewal-watch?contract=CTR-8699", 404)["detail"]
    assert "CTR-8650 is a draft. The renewal watch covers active contracts." in \
        get(client, "/renewal-watch?contract=CTR-8650", 409)["detail"]
    assert "The renewal watch is worked out for today, 30 Nov 2026." in \
        get(client, "/renewal-watch?contract=2026-12-01", 422)["detail"]
    one = {"contract": "CTR-8699 Saltby", "notice_date_and_renewal": "x", "mark": "renew"}
    post(client, "/renewal-watch", {"contract": "CTR-8699", "rows": [one], "proposal": "for the category manager, nothing due"}, 404)
    post(client, "/renewal-watch", {"contract": "CTR-8650", "rows": [one], "proposal": "for the category manager, nothing due"}, 409)
    assert get(client, "/renewal-watches")["items"] == []


# ---------------------------------------------------------------- agent 2, Off-Contract Spend Review
def test_cc_113_exactly_ten_percent_is_within(client):
    a = ocr(client, "CC-113")
    assert marks(a) == [("SPL-8801", "on contract"), ("SPL-8802", "no contract"), ("SPL-8803", "off contract"),
                        ("Cost centre's month", "within")]
    assert a["proposal_the_rules_give"] == "for the procurement lead, nothing to follow up"
    off = next(x for x in a["lines_worked_out"] if x["spend_line_id"] == "SPL-8803")
    assert (off["contract_id"], off["price_line_id"], off["contract_price"], off["at_contract_price"], off["above"],
            off["percent_a_unit"]) == ("CTR-8640", "CPL-8541", 6.5, 780.0, 90.0, 11.5)
    assert "CTR-8640's Yarrow Lubricants is available" in rows(a)["SPL-8803"]["sentence"]
    m = a["month_figures"]
    assert (m["spend"], m["off_contract"], m["no_contract"], m["share"], m["mark"]) == (8700.0, 870.0, 6110.0, 10.0, "within")
    assert "exactly the limit, within" in rows(a)["Cost centre's month"]["sentence"]
    assert a["split_purchases"] == []
    assert "machine maintenance" in rows(a)["SPL-8802"]["sentence"]


def test_cc_115_off_contract_to_follow_up(client):
    a = ocr(client, "CC-115")
    assert marks(a) == [("SPL-8804", "on contract"), ("SPL-8805", "on contract"), ("SPL-8806", "off contract"),
                        ("SPL-8807", "no contract"), ("Cost centre's month", "follow up")]
    assert a["proposal_the_rules_give"] == "for the procurement lead, off-contract spend to follow up"
    off = next(x for x in a["lines_worked_out"] if x["spend_line_id"] == "SPL-8806")
    assert (off["contract_id"], off["contract_supplier_id"], off["price_line_id"], off["at_contract_price"], off["above"],
            off["percent_a_unit"]) == ("CTR-8601", "VEN-508", "CPL-8552", 2520.0, 330.0, 13.1)
    m = a["month_figures"]
    assert (m["spend"], m["off_contract"], m["no_contract"], m["share"]) == (9500.0, 2850.0, 1180.0, 30.0)


def test_cc_114_a_split_purchase_on_one_card(client):
    a = ocr(client, "CC-114")
    assert marks(a) == [("SPL-8808", "on contract"), ("SPL-8809", "no contract"), ("SPL-8810", "no contract"),
                        ("SPL-8811", "no contract"), ("Split purchase, card held by EMP-3030", "control point"),
                        ("SPL-8812", "no contract"), ("Cost centre's month", "within")]
    assert a["proposal_the_rules_give"] == "for the procurement lead, a control point first"
    (s,) = a["split_purchases"]
    assert [(x["spend_line_id"], x["date"], x["amount"]) for x in s["lines"]] == [
        ("SPL-8809", "2026-10-14", 2450.0), ("SPL-8810", "2026-10-16", 2380.0), ("SPL-8811", "2026-10-19", 1960.0)]
    assert (s["days_first_to_last"], s["total"], s["above_the_limit"], s["limit"]) == (5, 6790.0, 4290.0, 2500.0)
    text = rows(a)["Split purchase, card held by EMP-3030"]["sentence"]
    assert "USD 2,450.00 on 14 Oct 2026" in text and "no motive" in text
    m = a["month_figures"]
    assert (m["spend"], m["off_contract"], m["no_contract"], m["share"]) == (8260.0, 0.0, 7400.0, 0.0)


def test_cc_125_the_record_and_the_clause_disagree_and_one_day_is_no_split(client):
    a = ocr(client, "CC-125")
    assert marks(a) == [("SPL-8813", "on contract"), ("SPL-8814", "on contract"), ("SPL-8815", "disagree"),
                        ("SPL-8816", "disagree"), ("Cost centre's month", "disagree")]
    assert a["proposal_the_rules_give"] == "for the procurement lead, the records disagree"
    lines = {x["spend_line_id"]: x for x in a["lines_worked_out"]}
    rec, cl = lines["SPL-8815"]["ways"]["record"], lines["SPL-8815"]["ways"]["CLS-8607-2"]
    assert (rec["status"], rec["contract_id"], rec["at_contract_price"], rec["above"], rec["percent_a_unit"]) == \
        ("off contract", "CTR-8607", 480.0, 70.0, 14.6)
    assert cl["status"] == "no contract"
    rec = lines["SPL-8816"]["ways"]["record"]
    assert (rec["price_line_id"], rec["at_contract_price"], rec["above"], rec["percent_a_unit"]) == \
        ("CPL-8551", 580.0, 60.0, 10.3)
    ways = a["month_figures_each_way"]
    assert [(w["off_contract"], w["share"], w["mark"]) for w in ways] == [(1190.0, 42.5, "follow up"), (0.0, 0.0, "within")]
    assert all(w["spend"] == 2800.0 for w in ways)
    assert a["split_purchases"] == []  # one day, together USD 1,190.00


def test_cc_126_a_line_of_two_categories_the_rules_are_silent(client):
    a = ocr(client, "CC-126")
    assert marks(a) == [("SPL-8819", "no contract"), ("SPL-8818", "rules silent"), ("SPL-8817", "on contract"),
                        ("Cost centre's month", "rules silent")]
    assert a["proposal_the_rules_give"] == "for the procurement lead, the rules do not cover it"
    assert "van hire, with no contract; fuel, under CTR-8608 with Cleeve Fuel Cards" in rows(a)["SPL-8818"]["sentence"]
    ways = a["month_figures_each_way"]
    assert [(w["spend"], w["off_contract"], w["share"], w["mark"]) for w in ways] == [
        (31000.0, 4350.0, 14.0, "follow up"), (31000.0, 0.0, 0.0, "within")]


def test_the_review_refusals_and_a_month_with_no_line(client):
    assert "CC-199" in get(client, "/off-contract-reviews/CC-199?month=October 2026", 404)["detail"]
    assert ("Off-contract spend for November 2026 is reviewed once the month has ended; the run is on 4 Dec 2026." in
            get(client, "/off-contract-reviews/CC-115?month=November 2026", 409)["detail"])
    out = get(client, "/off-contract-reviews/CC-101?month=September 2026")
    assert out["added_by_the_company"]["sentence"] == "No spend line is held for CC-101 in September 2026."
    assert get(client, "/off-contract-reviews/CC-115?month=-")["month"] == "October 2026"  # the month before
    one = {"spend_line": "Cost centre's month", "amount_and_contract_price": "x", "mark": "within"}
    post(client, "/off-contract-reviews/CC-115", {"month": "November 2026", "rows": [one],
                                                  "proposal": "for the procurement lead, nothing to follow up"}, 409)
    post(client, "/off-contract-reviews/CC-199", {"rows": [one], "proposal": "for the procurement lead, nothing to follow up"}, 404)
    assert get(client, "/off-contract-reviews")["items"] == []


def test_plain_cost_centres_have_no_off_contract_line_and_no_split(client):
    for cc in ("CC-105", "CC-110", "CC-116", "CC-118", "CC-127"):
        a = ocr(client, cc)
        assert a["proposal_the_rules_give"] == "for the procurement lead, nothing to follow up", cc
        assert not {m["standing"] for m in a["rule_measures"]} & {"off contract", "control point", "disagree"}, cc
    lines = get(client, "/spend-lines?month=October 2026")
    assert lines["count"] == 34
    ccs = {x["cost_centre_id"] for x in lines["items"]}
    assert len(ccs) == 10  # the clock of 5 Nov 2026 started ten runs
    assert [x["id"] for x in get(client, "/spend-lines?card_holder_id=EMP-3030")["items"]] == ["SPL-8809", "SPL-8810", "SPL-8811"]
    assert get(client, "/spend-lines?month=September 2026")["items"] == []
    cards = build_all(date.fromisoformat(TODAY))["pc_purchasing_cards"]
    assert {x["transaction_limit"] for x in cards.values()} == {2500.0}
    assert {x["holder_id"]: x["cost_centre_id"] for x in cards.values() if x["holder_id"] in
            ("EMP-3030", "EMP-3031", "EMP-3034", "EMP-3051")} == {"EMP-3030": "CC-114", "EMP-3031": "CC-113",
                                                                  "EMP-3034": "CC-115", "EMP-3051": "CC-125"}


# ---------------------------------------------------------------- agent 3, Contract Clause Check
def test_ctr_8650_follows_the_library_with_two_limits_that_must_not_fire(client):
    a = cck(client, "CTR-8650")
    assert marks(a) == [("Required clauses present", "present"), ("Liability cap", "within"), ("Payment terms", "met"),
                        ("Renewal", "met"), ("Price adjustment", "met"), ("Clauses outside the library", "nothing found"),
                        ("Signatory", "met")]
    assert a["proposal_the_rules_give"] == "for the procurement lead, the clauses follow the library"
    assert (len(a["present"]), len(a["required_for_the_kind"])) == (20, 20)
    assert (a["liability"]["cap"], a["liability"]["percent"], a["liability"]["over"]) == (48000.0, 100.0, 0.0)
    r = rows(a)
    assert "exactly the limit, within" in r["Liability cap"]["sentence"]
    assert "30 days, exactly the standard, met" in r["Payment terms"]["sentence"]
    assert "3.0% a year" in r["Price adjustment"]["sentence"]


def test_ctr_8651_two_required_clauses_missing(client):
    a = cck(client, "CTR-8651")
    assert marks(a) == [("Required clauses present", "present"), ("Missing, STD-20 Health and safety on site", "missing"),
                        ("Missing, STD-27 Exit and handover", "missing"), ("Liability cap", "within"),
                        ("Payment terms", "met"), ("Renewal", "does not apply"), ("Price adjustment", "does not apply"),
                        ("Clauses outside the library", "nothing found"), ("Signatory", "met")]
    assert a["proposal_the_rules_give"] == "back to the category manager, required clauses missing"
    assert (len(a["present"]), len(a["required_for_the_kind"]), a["missing"]) == (19, 21, ["STD-20", "STD-27"])
    assert a["liability"]["percent"] == 50.0


def test_ctr_8652_three_deviations(client):
    a = cck(client, "CTR-8652")
    assert [s for _, s in marks(a)] == ["present", "deviation", "deviation", "deviation", "does not apply",
                                        "nothing found", "met"]
    assert a["proposal_the_rules_give"] == "for the procurement lead, deviations to decide"
    assert (a["liability"]["cap"], a["liability"]["percent"], a["liability"]["over"]) == (54000.0, 150.0, 18000.0)
    assert (a["payment"][0]["days"], a["payment"][0]["short"]) == (14, 16)
    r = rows(a)
    assert "24 months a term, 12 months over the 12 allowed" in r["Renewal"]["sentence"]
    assert "14 days, 16 days short of 30" in r["Payment terms"]["sentence"]


def test_ctr_8653_the_submitter_is_the_signatory(client):
    a = cck(client, "CTR-8653")
    assert rows(a)["Signatory"]["standing"] == "control point"
    assert a["proposal_the_rules_give"] == "for the procurement lead, a control point first"
    text = rows(a)["Signatory"]["sentence"]
    assert "EMP-3024" in text and "submitted it for review" in text and "no motive" in text
    assert [s for _, s in marks(a)][:5] == ["present", "within", "met", "met", "does not apply"]


def test_ctr_8654_the_clause_and_the_schedule_disagree(client):
    a = cck(client, "CTR-8654")
    r = rows(a)
    assert r["Payment terms"]["standing"] == "disagree" and r["Renewal"]["standing"] == "does not apply"
    assert [(p["record"], p["days"], p["short"], p["met"]) for p in a["payment"]] == [
        ("CLS-8654-5", 21, 9, False), ("schedule 1", 30, 0, True)]
    assert "an option, not an automatic renewal" in r["Renewal"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the procurement lead, the records disagree"
    assert a["liability"]["percent"] == 50.0


def test_ctr_8655_a_publicity_clause_the_library_does_not_hold(client):
    a = cck(client, "CTR-8655")
    r = rows(a)
    assert r["Outside the library, CLS-8655-22"]["standing"] == "rules silent"
    assert "Publicity is a subject the library does not hold" in r["Outside the library, CLS-8655-22"]["sentence"]
    assert r["Liability cap"]["facts"]["percent"] == 100.0 and r["Renewal"]["standing"] == "met"
    assert a["proposal_the_rules_give"] == "for the procurement lead, the rules do not cover it"


def test_the_clause_check_refusals_and_the_library(client):
    assert "CTR-8699" in get(client, "/clause-checks/CTR-8699", 404)["detail"]
    assert "CTR-8601 is active, not a draft. A clause check runs on a draft contract." in \
        get(client, "/clause-checks/CTR-8601", 409)["detail"]
    lib = get(client, "/standard-clauses")
    assert [x["id"] for x in lib["items"]] == [f"STD-{n}" for n in range(1, 31)]
    assert get(client, "/standard-clauses?kind=goods")["count"] == 20
    assert get(client, "/standard-clauses?kind=services")["count"] == 21
    assert get(client, "/standard-clauses?kind=goods and services")["count"] == 24
    assert sum(1 for x in lib["items"] if x["required_for"] == "every") == 17
    one = {"clause_or_check": "Signatory", "what_the_draft_shows": "x", "mark": "met"}
    post(client, "/clause-checks/CTR-8601/reviews", {"rows": [one], "proposal": "for the procurement lead, the clauses "
                                                                                   "follow the library"}, 409)


# ---------------------------------------------------------------- the lists of saved drafts
def test_rnw_the_list_gives_each_version_with_its_proposal_and_finds_the_run_for_today(client):
    one = {"contract": "CTR-8606, Pryor and Vane Advisory, EMP-3301", "notice_date_and_renewal": "1 Dec 2026",
           "mark": "rules silent"}
    for proposal in ("for the category manager, nothing due", "for the category manager, the rules do not cover it"):
        post(client, "/renewal-watch", {"contract": "today", "rows": [one], "proposal": proposal, "summary": "the summary"})
    post(client, "/renewal-watch", {"contract": "CTR-8602", "rows": [
        {"contract": "CTR-8602", "notice_date_and_renewal": "1 Jan 2027", "mark": "give notice"}],
        "proposal": "for the category manager, give notice", "summary": "one contract"})
    for word in ("today", "-", "", "Today", "2026-11-30", "30 Nov 2026"):
        got = get(client, f"/renewal-watches?contract={word}")
        assert got["count"] == 2 and [x["version"] for x in got["items"]] == [1, 2], word
        assert "the run for 30 Nov 2026" in got["sentence"], word
    newest = got["items"][-1]
    assert (newest["id"], newest["contract_id"], newest["run_for"]) == ("RNW-2026-11-30", None, "today")
    assert newest["proposal"] == "for the category manager, the rules do not cover it" and newest["rows"] and newest["summary"]
    assert newest["waits_for"] == ["EMP-3300", "EMP-3301"] and "watch_drafts" not in newest
    one_contract = get(client, "/renewal-watches?contract=ctr-8602")["items"]
    assert [(x["id"], x["contract_id"], x["version"], x["proposal"]) for x in one_contract] == [
        ("RNW-CTR-8602", "CTR-8602", 1, "for the category manager, give notice")]
    assert get(client, "/renewal-watches?contract_id=CTR-8602")["items"] == one_contract  # the older name still reads
    every = get(client, "/renewal-watches")["items"]
    assert [(x["id"], x["version"]) for x in every] == [("RNW-2026-11-30", 1), ("RNW-2026-11-30", 2), ("RNW-CTR-8602", 1)]
    assert get(client, "/renewal-watches?contract=CTR-8601")["items"] == []
    assert get(client, "/renewal-watches?contract=2026-11-29")["items"] == []
    get(client, "/renewal-watches?contract=someday", 422)


def test_ocr_the_list_gives_each_version_with_its_proposal(client):
    one = {"spend_line": "Cost centre's month", "amount_and_contract_price": "share 30.0%", "mark": "follow up"}
    for proposal in ("for the procurement lead, nothing to follow up",
                     "for the procurement lead, off-contract spend to follow up"):
        post(client, "/off-contract-reviews/CC-115", {"month": "October 2026", "rows": [one], "proposal": proposal,
                                                      "summary": "the summary"})
    post(client, "/off-contract-reviews/CC-113", {"month": "October 2026", "rows": [{**one, "mark": "within"}],
                                                  "proposal": "for the procurement lead, nothing to follow up"})
    got = get(client, "/off-contract-reviews?cost_centre_id=CC-115&month=October 2026")
    assert got["count"] == 2 and [x["version"] for x in got["items"]] == [1, 2]
    newest = got["items"][-1]
    assert (newest["id"], newest["cost_centre_id"], newest["month"]) == ("OCR-CC-115-2026-10", "CC-115", "2026-10")
    assert newest["proposal"] == "for the procurement lead, off-contract spend to follow up" and newest["rows"] and newest["summary"]
    assert "review_drafts" not in newest
    for month in ("2026-10", "-", "today"):  # a hyphen or today is the month before, as the review read takes it
        assert get(client, f"/off-contract-reviews?cost_centre_id=cc-115&month={month}")["items"] == got["items"], month
    every = get(client, "/off-contract-reviews")["items"]
    assert [(x["id"], x["version"]) for x in every] == [("OCR-CC-113-2026-10", 1), ("OCR-CC-115-2026-10", 1),
                                                         ("OCR-CC-115-2026-10", 2)]
    assert [x["id"] for x in get(client, "/off-contract-reviews?month=October 2026")["items"]] == [x["id"] for x in every]
    assert get(client, "/off-contract-reviews?cost_centre_id=CC-114")["items"] == []
    assert get(client, "/off-contract-reviews?month=September 2026")["items"] == []
    get(client, "/off-contract-reviews?month=someday", 422)


# ---------------------------------------------------------------- drafts change nothing
def test_each_save_is_a_draft_that_changes_nothing_else(client, store):
    before = copy.deepcopy(store.data)
    w = post(client, "/renewal-watch", {"contract": "today", "rows": [
        {"contract": "CTR-8606, Pryor and Vane Advisory, EMP-3301", "notice_date_and_renewal": "1 Dec 2026",
         "mark": "Rules silent"}], "proposal": "Proposal: for the category manager, the rules do not cover it."})
    assert w["watch_id"] == "RNW-2026-11-30" and w["waits_for"] == ["EMP-3300", "EMP-3301"]
    assert post(client, "/renewal-watch", {"rows": [{"contract": "CTR-8601", "notice_date_and_renewal": "29 Jan 2027",
                                                     "mark": "renew"}],
                                           "proposal": "for the category manager, a renewal to decide"})["draft"]["version"] == 2
    post(client, "/renewal-watch", {"contract": "CTR-8602", "rows": [
        {"contract": "CTR-8602", "notice_date_and_renewal": "1 Jan 2027", "mark": "give notice"}],
        "proposal": "for the category manager, give notice"})
    assert get(client, "/renewal-watch")["drafts_on_file"] == {"renewal_watches": 2}
    assert get(client, "/renewal-watches?contract_id=CTR-8602")["items"][0]["id"] == "RNW-CTR-8602"
    o = post(client, "/off-contract-reviews/CC-115", {"month": "October 2026", "rows": [
        {"spend_line": "Cost centre's month", "amount_and_contract_price": "share 30.0%", "mark": "follow up"}],
        "proposal": "for the procurement lead, off-contract spend to follow up"})
    assert o["review_id"] == "OCR-CC-115-2026-10"
    assert get(client, "/off-contract-reviews/CC-115?month=2026-10")["drafts_on_file"] == {"off_contract_reviews": 1}
    post(client, "/clause-checks/CTR-8652/reviews", {"rows": [
        {"clause_or_check": "Liability cap", "what_the_draft_shows": "150.0%", "rule": "CS-3", "mark": "deviation"}],
        "proposal": "for the procurement lead, deviations to decide"})
    got = get(client, "/clause-checks/CTR-8652")
    assert got["drafts_on_file"] == {"clause_checks": 1} and "check_drafts" not in got and got["state"] == "draft"
    assert get(client, "/clause-checks/CTR-8652/reviews")["count"] == 1
    changed = {k for k in store.data if store.data[k] != before[k]}
    assert changed == {"pc_renewal_watches", "pc_off_contract_reviews", "pc_contracts"}
    assert {k: v for k, v in store.data["pc_contracts"]["CTR-8652"].items() if k != "check_drafts"} == \
        before["pc_contracts"]["CTR-8652"]
    for key in ("pc_spend_lines", "pc_contract_clauses", "pc_purchasing_cards", "pc_category_spend", "rg_vendors"):
        assert store.data[key] == before[key]
    # the answers stand after a draft
    assert rnw(client)["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    assert cck(client, "CTR-8652")["proposal_the_rules_give"] == "for the procurement lead, deviations to decide"
    # refusals: nothing saved
    bad = {"contract": "CTR-8601", "notice_date_and_renewal": "x", "mark": "fine"}
    post(client, "/renewal-watch", {"rows": [bad], "proposal": "for the category manager, nothing due"}, 422)
    post(client, "/renewal-watch", {"rows": [], "proposal": "for the category manager, nothing due"}, 422)
    post(client, "/renewal-watch", {"contract": "2026-12-01", "rows": [{**bad, "mark": "renew"}],
                                    "proposal": "for the category manager, nothing due"}, 422)
    post(client, "/off-contract-reviews/CC-115", {"rows": [{"spend_line": "x", "amount_and_contract_price": "x",
                                                            "mark": "within"}], "proposal": "block the card"}, 422)
    post(client, "/clause-checks/CTR-8652/reviews", {"rows": [{"clause_or_check": "x", "what_the_draft_shows": "x",
                                                               "mark": "signed"}],
                                                     "proposal": "for the procurement lead, deviations to decide"}, 422)
    assert get(client, "/renewal-watch")["drafts_on_file"] == {"renewal_watches": 2}
    assert get(client, "/clause-checks/CTR-8652/reviews")["count"] == 1


def test_reset_puts_procurement_back(client, store):
    post(client, "/renewal-watch", {"rows": [{"contract": "CTR-8601", "notice_date_and_renewal": "x", "mark": "renew"}],
                                    "proposal": "for the category manager, a renewal to decide"})
    post(client, "/clause-checks/CTR-8650/reviews", {"rows": [{"clause_or_check": "Signatory", "what_the_draft_shows": "x",
                                                               "mark": "met"}],
                                                     "proposal": "for the procurement lead, the clauses follow the library"})
    client.post("/admin/reset/procurement", headers=H)
    assert store.data["pc_renewal_watches"] == {} and "check_drafts" not in store.data["pc_contracts"]["CTR-8650"]
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_the_rules_of_the_contracts_desk(client):
    ids = [x["id"] for x in get(client, "/rules")["items"]]
    for prefix in ("CT", "OC", "CS"):
        assert [i for i in ids if i.split("-")[0] == prefix] == [f"{prefix}-{n}" for n in range(1, 10)]
    assert [x["id"] for x in get(client, "/rules?prefix=CT&words=month")["items"]] == ["CT-4", "CT-9"]


# ---------------------------------------------------------------- arrivals
def test_the_contract_draft_arrival_makes_a_case_with_its_answer(client):
    def sim():
        out = client.post("/admin/simulate/contract-draft", headers=H).json()
        assert out["system"] == "procurement" and out["item_id"] in out["message"]
        return out["item_id"]

    assert sim() == "CTR-8670"
    a = cck(client, "CTR-8670")
    assert a["proposal_the_rules_give"] == "for the procurement lead, the clauses follow the library"
    assert (len(a["present"]), len(a["required_for_the_kind"])) == (20, 20) and a["liability"]["percent"] == 100.0
    first = get(client, "/clause-checks/CTR-8670")
    assert first["submitted_by"] == "EMP-3300" and first["signature_block"]["company_signatory_id"] == "EMP-3020"
    assert first["vendor_id"] == "VEN-534"
    assert sim() == "CTR-8671"
    b = cck(client, "CTR-8671")
    assert b["proposal_the_rules_give"] == "back to the category manager, required clauses missing"
    assert b["missing"] == ["STD-27"]
    assert get(client, "/clause-checks/CTR-8671")["vendor_id"] == "VEN-535"
    assert sim() == "CTR-8672" and get(client, "/clause-checks/CTR-8672")["vendor_id"] == "VEN-536"
    # a draft is never active: no arrival enters the watch or covers a spend line
    fresh = TestClient(create_app(make_env()))
    assert marks(rnw(client)) == marks(rnw(fresh))
    for cc in ("CC-113", "CC-115", "CC-114", "CC-125", "CC-126"):
        assert marks(ocr(client, cc)) == marks(ocr(fresh, cc))
    assert "CTR-8670 is a draft" in get(client, "/renewal-watch?contract=CTR-8670", 409)["detail"]


# ---------------------------------------------------------------- other company dates
PROPOSALS = {
    "/renewal-watch?contract=today": "for the category manager, the rules do not cover it",
    "/renewal-watch?contract=CTR-8601": "for the category manager, a renewal to decide",
    "/renewal-watch?contract=CTR-8602": "for the category manager, give notice",
    "/renewal-watch?contract=CTR-8603": "for the category manager, review terms",
    "/renewal-watch?contract=CTR-8604": "for the category manager, nothing due",
    "/renewal-watch?contract=CTR-8605": "for the category manager, the records disagree",
    "/renewal-watch?contract=CTR-8606": "for the category manager, the rules do not cover it",
    "/off-contract-reviews/CC-113?month=-": "for the procurement lead, nothing to follow up",
    "/off-contract-reviews/CC-115?month=-": "for the procurement lead, off-contract spend to follow up",
    "/off-contract-reviews/CC-114?month=-": "for the procurement lead, a control point first",
    "/off-contract-reviews/CC-125?month=-": "for the procurement lead, the records disagree",
    "/off-contract-reviews/CC-126?month=-": "for the procurement lead, the rules do not cover it",
    "/clause-checks/CTR-8650": "for the procurement lead, the clauses follow the library",
    "/clause-checks/CTR-8651": "back to the category manager, required clauses missing",
    "/clause-checks/CTR-8652": "for the procurement lead, deviations to decide",
    "/clause-checks/CTR-8653": "for the procurement lead, a control point first",
    "/clause-checks/CTR-8654": "for the procurement lead, the records disagree",
    "/clause-checks/CTR-8655": "for the procurement lead, the rules do not cover it",
}


def test_every_case_gives_the_same_answer_on_another_company_date():
    # 29 Nov 2027 is 52 weeks on: every weekday and the October days of the spend lines fall the same way, and the
    # 40 working days of CTR-8601 cross Founding Day again
    for day in (TODAY, "2027-11-29"):
        c = TestClient(create_app(make_env(COMPANY_TODAY=day)))
        for path, proposal in PROPOSALS.items():
            got = c.get(f"/procurement{path}", headers=H).json()["added_by_the_company"]["proposal_the_rules_give"]
            assert got == proposal, (day, path)
    c = TestClient(create_app(make_env(COMPANY_TODAY="2027-11-29")))
    a = rnw(c)
    assert [m["item"] for m in a["rule_measures"]] == ["CTR-8606", "CTR-8605", "CTR-8602", "CTR-8603",
                                                      "Spend above the yearly value, CTR-8603", "CTR-8601"]
    w = way(a, "CTR-8601")["ways"][0]
    assert w["days_ahead"] == 60 and w["next_term"]["exactly_the_last_day"] is True
    assert ocr(c, "CC-113", "October 2027")["month_figures"]["share"] == 10.0
    assert get(c, "/renewal-watch")["id"] == "RNW-2027-11-29"


# ---------------------------------------------------------------- the records
def test_the_records_of_the_desk(client):
    data = build_all(date.fromisoformat(TODAY))
    ctr = data["pc_contracts"]
    assert sorted(k for k, v in ctr.items() if v.get("state") == "active") == [
        "CTR-8601", "CTR-8602", "CTR-8603", "CTR-8604", "CTR-8605", "CTR-8606", "CTR-8607", "CTR-8608", "CTR-8640",
        "CTR-8641"]
    assert sorted(k for k, v in ctr.items() if v.get("state") == "draft") == [f"CTR-{n}" for n in range(8650, 8656)]
    assert "CTR-8699" not in ctr
    # group 1's figures stand; this desk adds its fields beside them
    g1 = ctr["CTR-8640"]
    assert (g1["starts_on"], g1["ends_on"], g1["owner_id"], g1["vendor_id"]) == ("2026-06-28", "2027-06-28", "EMP-3300", "VEN-513")
    assert (g1["first_start"], g1["term_end"], g1["yearly_value"], g1["category_manager_id"]) == \
        ("2024-06-29", "2027-06-28", 30000.0, "EMP-3300")
    g2 = ctr["CTR-8641"]
    assert (g2["starts_on"], g2["renewed_on"], g2["ends_on"], g2["owner_id"]) == ("2025-11-10", "2026-11-10", "2027-11-10", "EMP-3301")
    assert (g2["first_start"], g2["term_start"], g2["notice"]) == ("2024-11-10", "2026-11-10", {"days": 60, "counted_in": "calendar days"})
    assert data["pc_contract_price_lines"]["CPL-8541"]["price"] == 6.5
    assert {k: (v["price"], v["contract_id"]) for k, v in data["pc_contract_price_lines"].items() if k >= "CPL-8550"} == {
        "CPL-8550": (24.0, "CTR-8607"), "CPL-8551": (58.0, "CTR-8607"), "CPL-8552": (42.0, "CTR-8601")}
    assert sorted(k for k in data["pc_catalogue_items"] if k >= "CAT-8450") == ["CAT-8450", "CAT-8451", "CAT-8452"]
    spend = sorted(data["pc_spend_lines"])
    assert spend == [f"SPL-{n}" for n in range(8801, 8820)] + [f"SPL-{n}" for n in range(8831, 8846)] + \
        [f"SPL-{n}" for b in (8851, 8861, 8871) for n in range(b, b + 5)]
    # the maverick buyer report's lines (SPL-8851 on) fall in June to August; this desk's lines are October's
    assert {x["date"][:7] for k, x in data["pc_spend_lines"].items() if k < "SPL-8851"} == {"2026-10"}
    totals = {}
    for x in data["pc_category_spend"].values():
        totals[x["vendor_id"]] = round(totals.get(x["vendor_id"], 0) + x["paid_net"], 2)
    assert {v: totals[v] for v in ("VEN-508", "VEN-528", "VEN-519", "VEN-526", "VEN-532", "VEN-539", "VEN-516", "VEN-513",
                                   "VEN-520")} == {
        "VEN-508": 61200.0, "VEN-528": 39600.0, "VEN-519": 198000.0, "VEN-526": 90000.0, "VEN-532": 36000.0,
        "VEN-539": 18000.0, "VEN-516": 300000.0, "VEN-513": 24000.0, "VEN-520": 96000.0}
    assert "VEN-537" not in totals
    clauses = data["pc_contract_clauses"]
    assert clauses["CLS-8605-9"]["text"] == ("Either party may end this contract at the end of a term by giving 60 days' "
                                             "written notice.")
    assert clauses["CLS-8607-2"]["text"] == ("This contract covers purchases by Tarnwell Manufacturing and Tarnwell "
                                             "Distribution.")
    assert [clauses[f"CLS-8650-{n}"]["follows"] for n in (7, 9, 21)] == ["STD-9", "STD-14", "STD-5"]
    assert "renews automatically for successive terms of 24 months" in clauses["CLS-8652-3"]["text"]
    assert "payment within 14 days of invoice" in clauses["CLS-8652-5"]["text"]
    assert clauses["CLS-8655-22"]["follows"] is None
    assert sorted(data["pc_standard_clauses"], key=lambda s: int(s[4:])) == [f"STD-{n}" for n in range(1, 31)]


def test_no_text_of_the_desk_counts_time_or_names_a_weekday():
    data = build_all(date.fromisoformat(TODAY))
    blob = json.dumps({k: v for k, v in data.items() if k.startswith("pc_")}).lower()
    for word in ("yesterday", "tomorrow", "last week", "next week", "days ago", "monday", "friday", "sunday"):
        assert not re.search(rf"\b{word}\b", blob), word


def test_the_scenarios_file_holds_every_case():
    text = (ROOT / "scenarios" / "procurement-contracts.md").read_text(encoding="utf-8")
    assert text.startswith("### ")
    area = design_notes(ROOT.parent / "procurement" / "spec" / "03-contracts.md")
    for case in sorted(set(re.findall(r"\b(?:CTR-86\d\d|SPL-88\d\d|CLS-86\d\d-\d+|CC-1\d\d|CPL-85\d\d|CAT-84\d\d|PP-\d+)\b",
                                      area))):
        assert case in text, case
    readme = (ROOT / "scenarios" / "procurement-readme.md").read_text(encoding="utf-8")
    assert "contracts desk" in readme
    assert chr(0x2014) not in text + readme
