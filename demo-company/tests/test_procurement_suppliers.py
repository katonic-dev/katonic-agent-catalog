"""Procurement, the supplier desk: every right answer of scenarios/procurement-suppliers.md proved against the service, the
rules that must not fire, the control points, that a draft changes nothing, the arrivals, other company dates, and the
payables records the cases sit on."""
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


def sob(client, n):
    return get(client, f"/onboarding-checks/SOB-{n}")["added_by_the_company"]


def sco(client, vendor, quarter="2026-Q3"):
    return get(client, f"/supplier-scorecards/{vendor}?quarter={quarter}")["added_by_the_company"]


def srr(client, vendor):
    return get(client, f"/supplier-risk/{vendor}")["added_by_the_company"]


def cpc(client, vendor, month="November 2026"):
    return get(client, f"/catalogue-price-checks/{vendor}?month={month}")["added_by_the_company"]


# ---------------------------------------------------------------- agent 1, Supplier Onboarding Check
def test_sob_8201_ready_to_decide_with_four_limits_that_must_not_fire(client):
    a = sob(client, 8201)
    assert a["proposal_the_rules_give"] == "for the procurement lead, ready to decide"
    assert marks(a) == [("Documents held", "met"), ("Expiry, tax registration certificate", "met"),
                        ("Expiry, public liability insurance certificate", "met"), ("Insurance cover", "met"),
                        ("Screening record", "met"), ("Bank's letter", "met"), ("Account held elsewhere", "nothing found"),
                        ("Declarations of interest", "nothing found"), ("Country", "met")]
    r = rows(a)
    assert "28 Jun 2027, 210 days" in r["Expiry, tax registration certificate"]["sentence"]
    ins = r["Expiry, public liability insurance certificate"]
    assert ins["facts"]["days_from_today"] == 30 and "30 Dec 2026" in ins["sentence"]  # exactly the 30th day
    assert "exactly the 30th day, which meets the rule" in ins["sentence"]
    assert a["cover"] == 1000000.0 and a["cover_shortfall"] == 0.0  # exactly the limit
    assert "exactly the limit" in r["Insurance cover"]["sentence"]
    assert a["screening_age_days"] == 30 and "31 Oct 2026, 30 days ago" in r["Screening record"]["sentence"]
    assert a["declarations_found"] == []  # DOI-8702 names Corwen Ashby, not Corwen Ashbury
    assert "Corwen Ashbury" in r["Declarations of interest"]["sentence"]
    assert a["country_on_the_registers_list"] is True


def test_sob_8202_back_to_the_officer(client):
    a = sob(client, 8202)
    assert a["proposal_the_rules_give"] == "back to the supplier onboarding officer to complete the record"
    r = rows(a)
    assert r["Documents held"]["standing"] == "not met" and a["documents"]["missing"] == ["code of conduct acceptance"]
    tax = r["Expiry, tax registration certificate"]
    assert tax["standing"] == "not met" and "12 Dec 2026, 12 days after today, before the 30th day" in tax["sentence"]
    assert r["Expiry, public liability insurance certificate"]["standing"] == "met"
    assert "26 Sep 2027" in r["Expiry, public liability insurance certificate"]["sentence"]
    assert r["Insurance cover"]["standing"] == "not met" and a["cover_shortfall"] == 250000.0
    assert "USD 750,000.00, short of USD 1,000,000.00 by USD 250,000.00" in r["Insurance cover"]["sentence"]
    assert r["Screening record"]["standing"] == "not met" and a["screening_age_days"] == 31
    assert "30 Oct 2026, 31 days ago, 1 day over the limit" in r["Screening record"]["sentence"]
    assert [r[k]["standing"] for k in ("Bank's letter", "Account held elsewhere", "Declarations of interest", "Country")] == [
        "met", "nothing found", "nothing found", "met"]


def test_sob_8203_two_control_points_named_by_their_records(client):
    a = sob(client, 8203)
    assert a["proposal_the_rules_give"] == "for the procurement lead, a control point first"
    r = rows(a)
    acct = r["Account held elsewhere, VEN-529"]
    assert acct["standing"] == "control point" and acct["rule"] == "OB-6"
    assert ("The account ending 9151 at Marrowgate Bank is the account on file for Marston Cleaning Services (VEN-529)"
            in acct["sentence"])
    doi = r["Declaration of interest, DOI-8701"]
    assert doi["standing"] == "control point" and doi["rule"] == "OB-7"
    assert "DOI-8701, declared by Fergus Wainhouse (EMP-3033) on 2 Aug 2026, names Edric Fairholme, the supplier's owner" in doi["sentence"]
    for word in ("fraud", "motive of", "conflict of interest"):
        assert word not in doi["sentence"].lower()
    assert all(r[k]["standing"] == "met" for k in ("Documents held", "Insurance cover", "Screening record", "Bank's letter"))


def test_sob_8204_the_form_and_the_bank_letter_disagree(client):
    a = sob(client, 8204)
    assert a["proposal_the_rules_give"] == "for the procurement lead, the records disagree"
    r = rows(a)
    b = r["Bank's letter"]
    assert b["standing"] == "disagree" and "OB-8" in b["rule"]
    assert "the account ending 3370" in b["sentence"] and "the account ending 3307" in b["sentence"]
    assert a["bank_letter"]["account_is_the_forms"] is False and a["bank_letter"]["holder_is_the_legal_name"] is True
    assert r["Account held elsewhere"]["standing"] == "nothing found"
    assert "3307" in r["Account held elsewhere"]["sentence"] and "3370" in r["Account held elsewhere"]["sentence"]


def test_sob_8205_a_country_the_rules_do_not_cover_and_a_possible_match(client):
    a = sob(client, 8205)
    assert a["proposal_the_rules_give"] == "for the procurement lead, the rules do not cover it"
    r = rows(a)
    assert r["Country"]["standing"] == "rules silent" and "Duvessa is not Meridia, Ostrenia or Calvaro" in a["rules_silent_sentence"]
    s = r["Screening record"]
    assert s["standing"] == "control point" and s["facts"]["result"].startswith("possible match: the company's name is close")
    assert "not weighed" in s["sentence"]
    assert [r[k]["standing"] for k in ("Documents held", "Insurance cover", "Bank's letter", "Account held elsewhere",
                                       "Declarations of interest")] == ["met", "met", "met", "nothing found", "nothing found"]


def test_sob_8299_not_held_and_the_list_and_only_four_digits(client):
    assert "SOB-8299" in get(client, "/onboarding-checks/SOB-8299", 404)["detail"]
    assert get(client, "/onboarding-checks")["count"] == 5
    assert [x["id"] for x in get(client, "/onboarding-checks?supplier=SUP-8103")["items"]] == ["SOB-8203"]
    assert [x["id"] for x in get(client, "/onboarding-checks?words=bearings cleaning")["items"]] == ["SOB-8203", "SOB-8205"]
    assert get(client, "/onboarding-checks?words=helicopters")["count"] == 0
    data = build_all(date.fromisoformat(TODAY))
    full = data["pc_prospective_suppliers"]["SUP-8103"]["bank_account_on_form"]["account_number"]
    text = client.get("/procurement/onboarding-checks/SOB-8203", headers=H).text + \
        client.get("/procurement/onboarding-checks", headers=H).text
    assert full not in text and "account_number" not in text
    assert full == data["ap_vendor_bank_details"]["VBD-529"]["account_on_file"]["account_number"]
    decl = get(client, "/interest-declarations?words=Fairholme")
    assert [x["id"] for x in decl["items"]] == ["DOI-8701"]


# ---------------------------------------------------------------- agent 2, Supplier Performance Scorecard
def test_sco_ven_504_keep_as_approved_two_limits_must_not_fire(client):
    a = sco(client, "VEN-504")
    assert a["proposal_the_rules_give"] == "for the category manager, keep as approved"
    f = a["figures"]
    assert (f["lines_on_time"], f["lines_counted"], f["rates"]["on_time"]) == (4, 4, 100.0)
    assert (f["quantity_accepted"], f["quantity_received"], f["rates"]["accepted"]) == (1470, 1500, 98.0)
    assert f["rates"]["invoice_accuracy"] == 100.0
    assert (f["score"], f["score_parts"]) == (99.4, {"on_time": 40.0, "accepted": 29.4, "invoice_accuracy": 30.0})
    assert f["band"] == "keep as approved"
    r = rows(a)
    assert r["Quality"]["standing"] == "on target" and "exactly the target, which meets it" in r["Quality"]["sentence"]
    assert "Received on the promised date, so on time: PO-7140 line 3 and PO-7140 line 4" in r["On-time delivery"]["sentence"]
    assert r["Receipt check"]["standing"] == "nothing found"
    out = get(client, "/supplier-scorecards/VEN-504?quarter=2026-Q3")
    assert out["id"] == "SCO-VEN-504-2026-Q3" and out["drafts_on_file"] == {"supplier_scorecards": 0}


def test_sco_ven_507_exactly_75_stays_in_review(client):
    a = sco(client, "VEN-507")
    assert a["proposal_the_rules_give"] == "for the category manager, review with the supplier"
    f = a["figures"]
    assert f["rates"] == {"on_time": 75.0, "accepted": 100.0, "invoice_accuracy": 50.0}
    assert f["late_lines"] == [{"po_id": "PO-7141", "po_line": 4, "gr_id": "GR-7243", "days_late": 2}]
    assert (f["score"], f["band"]) == (75.0, "review with the supplier")
    r = rows(a)
    assert r["Weighted score"]["standing"] == "review" and "exactly 75.0, which falls in the higher band" in r["Weighted score"]["sentence"]
    assert "INV-7349 returned to the vendor on 1 Sep 2026" in r["Invoice accuracy"]["sentence"]
    assert r["On-time delivery"]["standing"] == "below target" and r["Invoice accuracy"]["standing"] == "below target"


def test_sco_ven_511_an_improvement_plan(client):
    a = sco(client, "VEN-511")
    assert a["proposal_the_rules_give"] == "for the category manager, an improvement plan"
    f = a["figures"]
    assert f["rates"] == {"on_time": 50.0, "accepted": 96.0, "invoice_accuracy": 50.0}
    assert [x["days_late"] for x in f["late_lines"]] == [6, 6]
    assert (f["quantity_accepted"], f["quantity_received"], f["score"]) == (240, 250, 63.8)
    assert f["score_parts"] == {"on_time": 20.0, "accepted": 28.8, "invoice_accuracy": 15.0}
    assert rows(a)["Weighted score"]["standing"] == "improvement plan"


def test_sco_ven_537_a_receipt_recorded_by_the_poss_requester(client):
    a = sco(client, "VEN-537")
    assert a["proposal_the_rules_give"] == "for the category manager, a control point first"
    assert (a["figures"]["score"], a["figures"]["band"]) == (100.0, "keep as approved")
    r = rows(a)
    cp = r["Receipt check, GR-7246"]
    assert cp["standing"] == "control point" and cp["rule"] == "SP-7"
    assert "GR-7246 was recorded by Elodie Sparrowe (EMP-3047), who raised PO-7143" in cp["sentence"]
    assert "no motive" in cp["sentence"] and "Receipt check, GR-7247" not in r
    assert a["receipts_recorded_by_the_requester_or_approver"] == [
        {"gr_id": "GR-7246", "po_id": "PO-7143", "recorded_by": "EMP-3047", "role": "raised"}]


def test_sco_ven_512_the_receipt_and_the_delivery_note_disagree(client):
    a = sco(client, "VEN-512")
    assert a["proposal_the_rules_give"] == "for the category manager, the records disagree"
    ways = {w["way"]: w for w in a["ways"]}
    gr, dn = ways["by the goods receipts"], ways["by the delivery notes"]
    assert (gr["rates"]["on_time"], gr["score"], gr["band"]) == (50.0, 78.5, "review with the supplier")
    assert (dn["rates"]["on_time"], dn["score"], dn["band"]) == (100.0, 98.5, "keep as approved")
    assert gr["rates"]["accepted"] == dn["rates"]["accepted"] == 95.0
    r = rows(a)
    assert r["Quality"]["standing"] == "below target" and r["Invoice accuracy"]["standing"] == "on target"
    assert r["Weighted score"]["standing"] == "disagree"
    d = r["Receipt date, GR-7249"]
    assert d["standing"] == "disagree" and "WF-DN-3318" in d["sentence"] and "3 Sep 2026" in d["sentence"]
    assert "1 Sep 2026" in d["sentence"]


def test_sco_ven_501_the_company_moved_a_promised_date(client):
    a = sco(client, "VEN-501")
    assert a["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    ways = {w["way"]: w for w in a["ways"]}
    promised = ways["against the promised dates"]
    asked = ways["against the dates the company asked for"]
    assert (promised["rates"]["on_time"], promised["score"], promised["band"]) == (75.0, 89.7, "review with the supplier")
    assert promised["late_lines"] == [{"po_id": "PO-7145", "po_line": 4, "gr_id": "GR-7251", "days_late": 8}]
    assert (asked["rates"]["on_time"], asked["score"], asked["band"]) == (100.0, 99.7, "keep as approved")
    assert promised["rates"]["accepted"] == 99.0
    r = rows(a)
    moved = r["Promised date moved, PO-7145 line 4"]
    assert moved["standing"] == "rules silent" and "Leopold Harnett (EMP-3024)" in moved["sentence"]
    assert "hold nothing on which date counts" in a["rules_silent_sentence"]


def test_sco_ven_599_not_held_and_an_incomplete_quarter(client):
    assert "VEN-599" in get(client, "/supplier-scorecards/VEN-599", 404)["detail"]
    q4 = get(client, "/supplier-scorecards/VEN-504?quarter=2026-Q4")
    assert "2026-Q4 is not complete" in q4["quarter_sentence"] and q4["id"] == "SCO-VEN-504-2026-Q4"
    last = get(client, "/supplier-scorecards/VEN-504?quarter=-")
    assert last["quarter"] == "2026-Q3" and "last complete quarter" in last["quarter_read_sentence"]
    assert get(client, "/supplier-scorecards/VEN-504?quarter=Q3 2026")["quarter"] == "2026-Q3"
    get(client, "/supplier-scorecards/VEN-504?quarter=someday", 422)


def test_sco_a_score_that_cannot_be_told_names_no_band(client):
    """VEN-504 in 2026-Q4: no receipt line with a promised date, so the on-time rate and the score cannot be told. The
    rules give a band for a score only: the proposal names no band, and the rules do not cover it."""
    a = sco(client, "VEN-504", "2026-Q4")
    assert a["figures"]["score"] is None and a["figures"]["band"] is None
    assert marks(a) == [("On-time delivery", "nothing found"), ("Quality", "on target"), ("Invoice accuracy", "on target"),
                        ("Weighted score", "rules silent"), ("Receipt check", "nothing found")]
    score = rows(a)["Weighted score"]["sentence"]
    assert score.startswith("The score cannot be told: a rate it needs cannot be told.") and "no band is given" in score
    assert a["proposal_the_rules_give"] == "for the category manager, the rules do not cover it"
    assert not any(b in a["proposal_the_rules_give"] for b in ("keep as approved", "review with", "improvement plan"))
    assert a["rules_silent_sentence"] == score


def test_sco_the_list_gives_each_version_with_its_proposal(client):
    one = {"what_the_records_show": "as the system gave it", "rule": "-"}
    for proposal in ("for the category manager, review with the supplier", "for the category manager, keep as approved"):
        post(client, "/supplier-scorecards/VEN-504", {"quarter": "2026-Q3", "rows": [
            {**one, "measure_or_check": "Weighted score", "mark": "keep as approved"}], "proposal": proposal,
            "summary": "the summary"})
    post(client, "/supplier-scorecards/VEN-507", {"quarter": "2026-Q3", "rows": [
        {**one, "measure_or_check": "Weighted score", "mark": "review"}],
        "proposal": "for the category manager, review with the supplier"})
    got = get(client, "/supplier-scorecards?vendor_id=VEN-504&quarter=2026-Q3")
    assert got["count"] == 2 and [x["version"] for x in got["items"]] == [1, 2]
    newest = got["items"][-1]
    assert (newest["id"], newest["vendor_id"], newest["quarter"]) == ("SCO-VEN-504-2026-Q3", "VEN-504", "2026-Q3")
    assert newest["proposal"] == "for the category manager, keep as approved" and newest["rows"] and newest["summary"]
    assert "score_drafts" not in newest
    every = get(client, "/supplier-scorecards")["items"]
    assert [(x["id"], x["version"]) for x in every] == [("SCO-VEN-504-2026-Q3", 1), ("SCO-VEN-504-2026-Q3", 2),
                                                         ("SCO-VEN-507-2026-Q3", 1)]
    assert get(client, "/supplier-scorecards?vendor_id=VEN-511")["items"] == []


# ---------------------------------------------------------------- agent 3, Supplier Risk Review
def test_srr_ven_504_no_action_exactly_on_two_limits(client):
    a = srr(client, "VEN-504")
    assert a["proposal_the_rules_give"] == "for the procurement lead, no action"
    assert marks(a) == [("Certificate or insurance, SRK-8301", "clear"), ("Spend share", "clear"),
                        ("Changes", "nothing found"), ("Quality incidents", "nothing found"), ("Rating", "clear"),
                        ("Bank change request", "nothing found"), ("Band", "clear")]
    r = rows(a)
    assert r["Certificate or insurance, SRK-8301"]["facts"]["days_from_today"] == 61
    assert "30 Jan 2027, 61 days, one past the watch limit" in r["Certificate or insurance, SRK-8301"]["sentence"]
    assert (a["spend"]["vendor_spend"], a["spend"]["category_spend"], a["spend"]["share"]) == (840000.0, 1200000.0, 70.0)
    assert "exactly the limit of 70.0%, which is clear" in r["Spend share"]["sentence"]
    assert "SRK-8313 closed" in r["Quality incidents"]["sentence"]
    assert a["band"] == "no action"


def test_srr_ven_520_two_watch(client):
    a = srr(client, "VEN-520")
    assert a["proposal_the_rules_give"] == "for the procurement lead, watch"
    r = rows(a)
    assert r["Change, SRK-8304"]["standing"] == "watch" and "16 Nov 2026, 14 days ago" in r["Change, SRK-8304"]["sentence"]
    assert r["Quality incident, SRK-8303"]["standing"] == "watch" and a["open_quality_incidents"][0]["days_open"] == 12
    assert a["spend"]["share"] == 40.0 and r["Rating"]["standing"] == "clear"
    assert r["Certificates and insurance"]["standing"] == "nothing found" and a["band"] == "watch"


def test_srr_ven_503_act_now(client):
    a = srr(client, "VEN-503")
    assert a["proposal_the_rules_give"] == "for the procurement lead, act now"
    r = rows(a)
    assert r["Certificate or insurance, SRK-8306"]["standing"] == "act"
    assert "20 Dec 2026, 20 days" in r["Certificate or insurance, SRK-8306"]["sentence"]
    assert r["Spend share"]["standing"] == "watch" and a["spend"]["share"] == 100.0
    assert "the only vendor in the category" in r["Spend share"]["sentence"]
    assert r["Rating"]["facts"]["rating"] == "A" and a["band"] == "act now"


def test_srr_ven_501_an_open_bank_change_request(client):
    a = srr(client, "VEN-501")
    assert a["proposal_the_rules_give"] == "for the procurement lead, a control point first"
    r = rows(a)
    cp = r["Bank change request, BCR-7401"]
    assert cp["standing"] == "control point" and "received on 28 Nov 2026" in cp["sentence"]
    assert "says nothing of who sent it" in cp["sentence"] and "brackwater-steels" not in json.dumps(cp)
    assert r["Changes"]["standing"] == "nothing found" and "BCR-7401 is not applied" in r["Changes"]["sentence"]
    assert r["Spend share"]["standing"] == "watch" and a["band"] == "watch"


def test_srr_ven_507_the_certificate_and_the_insurers_letter_disagree(client):
    a = srr(client, "VEN-507")
    assert a["proposal_the_rules_give"] == "for the procurement lead, the records disagree"
    c = rows(a)["Certificate or insurance, SRK-8309"]
    assert c["standing"] == "disagree"
    assert [(b["expires_on"], b["days_from_today"], b["level"]) for b in c["facts"]["by_record"]] == [
        ("2027-01-14", 45, "watch"), ("2026-12-15", 15, "act")]
    assert "14 Jan 2027, 45 days, watch" in c["sentence"] and "15 Dec 2026, 15 days, act" in c["sentence"]
    assert [b["band"] for b in a["band_each_way"]] == ["watch", "act now"] and a["band"] is None
    assert a["spend"]["share"] == 60.0


def test_srr_ven_511_a_change_of_owner_the_rules_do_not_hold(client):
    a = srr(client, "VEN-511")
    assert a["proposal_the_rules_give"] == "for the procurement lead, the rules do not cover it"
    r = rows(a)
    assert r["Other entry, SRK-8311"]["standing"] == "rules silent"
    assert "change of owner" in a["rules_silent_sentence"] and "the rules hold nothing on it" in a["rules_silent_sentence"]
    assert r["Rating"]["standing"] == "watch" and a["spend"]["share"] == 60.0
    assert r["Band"]["standing"] == "watch" and "By the other rows" in r["Band"]["sentence"]


def test_srr_three_months_and_ninety_days_and_the_list(client):
    # BCR-7412 (VEN-505) applied on the 90th day counts; BCR-7413 (VEN-509) on the 91st does not
    assert rows(srr(client, "VEN-505"))["Change, BCR-7412"]["standing"] == "watch"
    assert "Change, BCR-7413" not in rows(srr(client, "VEN-509"))
    assert "VEN-599" in get(client, "/supplier-risk/VEN-599", 404)["detail"]
    assert [x["id"] for x in get(client, "/risk-entries?vendor_id=VEN-504")["items"]] == ["SRK-8301", "SRK-8302", "SRK-8313"]
    assert len(get(client, "/risk-entries?kind=credit rating")["items"]) == 6
    assert [x["id"] for x in get(client, "/risk-entries?state=closed")["items"]] == ["SRK-8313"]


# ---------------------------------------------------------------- agent 4, Catalogue Price Check
def test_cpc_ven_525_exactly_one_percent_is_within(client):
    a = cpc(client, "VEN-525")
    assert a["proposal_the_rules_give"] == "for the buyer, prices as contracted"
    r = rows(a)
    l1 = r["PO-7146 line 1, copier paper A4, box"]
    assert l1["standing"] == "within tolerance" and l1["facts"]["exactly_the_limit"] is True
    assert (l1["facts"]["difference_percent"], l1["facts"]["difference_on_the_line"]) == (1.0, 10.0)
    l2 = r["PO-7146 line 2, toner cartridge, black"]
    assert l2["standing"] == "within tolerance" and l2["facts"]["difference_percent"] == -4.4
    assert "4.4% below" in l2["sentence"]
    assert "the contract price" in r["PO-7146 line 3, ring binders"]["sentence"]
    assert a["overcharge_in_the_month"] == 0.0


def test_cpc_ven_538_a_price_query(client):
    a = cpc(client, "VEN-538")
    assert a["proposal_the_rules_give"] == "for the buyer, a price query for the supplier"
    r = rows(a)
    assert (r["INV-7358 line 1, chain sling 2 t"]["facts"]["difference_percent"],
            r["INV-7358 line 1, chain sling 2 t"]["facts"]["overcharge"]) == (7.5, 60.0)
    assert (r["INV-7358 line 2, shackle 3.25 t"]["facts"]["difference_percent"],
            r["INV-7358 line 2, shackle 3.25 t"]["facts"]["overcharge"]) == (2.1, 6.0)
    assert a["overcharge_in_the_month"] == 66.0
    assert a["orders_covered_by_invoices"][0]["po_id"] == "PO-7147" and not any(k.startswith("PO-7147") for k in r)


def test_cpc_ven_540_an_expired_line_and_one_not_in_the_catalogue(client):
    a = cpc(client, "VEN-540")
    assert a["proposal_the_rules_give"] == "for the buyer, price lines to renew or add"
    r = rows(a)
    e = r["PO-7148 line 1, digital caliper 150 mm"]
    assert e["standing"] == "expired" and "CPL-8506 ended on 31 Oct 2026" in e["sentence"]
    # like every other line's row, it gives the line's quantity and unit price, and the last price it is set against
    assert e["sentence"].startswith("4 at USD 118.00 against CPL-8506's USD 112.00, the last price line of CAT-8406: ")
    assert (e["facts"]["against"]["difference_percent"], e["facts"]["against"]["difference_on_the_line"]) == (5.4, 24.0)
    n = r["PO-7148 line 2, thread gauge set"]
    assert n["standing"] == "not in catalogue" and n["facts"]["line_value"] == 190.0
    assert r["PO-7148 line 3, micrometer 25 mm"]["standing"] == "within tolerance"
    assert a["overcharge_in_the_month"] == 0.0


def test_cpc_ven_537_a_price_line_created_after_the_line(client):
    a = cpc(client, "VEN-537")
    assert a["proposal_the_rules_give"] == "for the buyer, a control point first"
    r = rows(a)
    assert r["PO-7149 line 1, valve seals"]["standing"] == "within tolerance"
    assert r["PO-7149 line 1, valve seals"]["facts"]["price_line_id"] == "CPL-8509"
    cp = r["Control point, CPL-8509"]
    assert cp["standing"] == "control point"
    assert "created on 24 Nov 2026" in cp["sentence"] and "after the line's date of 12 Nov 2026" in cp["sentence"]
    assert "valid-from of 16 Oct 2026" in cp["sentence"] and "no motive" in cp["sentence"]
    before = cp["facts"]["in_force_before_it_was_created"][0]
    assert (before["price_line_id"], before["difference_percent"], before["difference_on_the_line"]) == ("CPL-8508", 10.0, 70.0)
    assert "as the price lines now stand" in r["Overcharge in the month"]["sentence"]
    assert r["PO-7149 line 2, mounting brackets"]["standing"] == "within tolerance"


def test_cpc_ven_518_two_price_lines_in_force(client):
    a = cpc(client, "VEN-518")
    assert a["proposal_the_rules_give"] == "for the buyer, the records disagree"
    line = rows(a)["PO-7150 line 1, forklift hire, counterbalance 2.5 t, per week"]
    assert line["standing"] == "disagree"
    each = {x["price_line_id"]: x for x in line["facts"]["against_each"]}
    assert each["CPL-8511"]["within_tolerance"] is True and each["CPL-8511"]["overcharge"] == 0.0
    assert (each["CPL-8512"]["difference_percent"], each["CPL-8512"]["overcharge"]) == (7.9, 120.0)
    assert a["overcharge_by_way"] == [{"by": "CPL-8511", "overcharge": 0.0}, {"by": "CPL-8512", "overcharge": 120.0}]
    assert a["overcharge_in_the_month"] is None


def test_cpc_ven_512_a_surcharge_line_the_rules_do_not_hold(client):
    a = cpc(client, "VEN-512")
    assert a["proposal_the_rules_give"] == "for the buyer, the rules do not cover it"
    r = rows(a)
    s = r["INV-7359 line 2, steel surcharge, 4% of line 1, as the supplier's notice"]
    assert s["standing"] == "rules silent" and s["facts"]["share"] == 4.0
    assert "USD 186.00 is 4.0% of line 1's USD 4,650.00" in s["sentence"]
    assert r["INV-7359 line 1, forged brackets"]["standing"] == "within tolerance"
    assert a["overcharge_in_the_month"] == 0.0


def test_cpc_ven_599_not_held_the_month_and_the_catalogue(client):
    assert "VEN-599" in get(client, "/catalogue-price-checks/VEN-599", 404)["detail"]
    now = get(client, "/catalogue-price-checks/VEN-525?month=-")
    assert now["month"] == "November 2026" and now["id"] == "CPC-VEN-525-2026-11"
    assert get(client, "/catalogue-price-checks/VEN-525?month=2026-11")["month"] == "November 2026"
    get(client, "/catalogue-price-checks/VEN-525?month=someday", 422)
    empty = get(client, "/catalogue-price-checks/VEN-525?month=January 2025")["added_by_the_company"]
    assert empty["proposal_the_rules_give"] == "for the buyer, prices as contracted" and empty["lines_checked"] == []
    assert "No invoice dated and no purchase order approved in January 2025" in empty["rule_measures"][-1]["sentence"]
    # finance's October order PO-7126 (stationery, quarter four) matches no catalogue item
    oct_ = get(client, "/catalogue-price-checks/VEN-525?month=October 2026")["added_by_the_company"]
    assert oct_["proposal_the_rules_give"] == "for the buyer, price lines to renew or add"
    items = get(client, "/catalogue-items?vendor_id=VEN-537")["items"]
    assert [x["id"] for x in items] == ["CAT-8408", "CAT-8409", "CAT-8441"]  # CAT-8441 is group 1's, with no price line
    assert [p["id"] for p in items[0]["price_lines"]] == ["CPL-8508", "CPL-8509"]
    assert items[0]["price_lines"][0]["valid_to_changes"][0]["valid_to_after"] == "2026-10-15"


def test_cpc_last_month_is_the_month_before_for_the_clock(client):
    """A schedule carries fixed values and cannot carry a month's name, so the clock's run for the month before sends a
    word. Empty, today and a hyphen keep the current month."""
    for word in ("last month", "Last Month", "the month before", "previous month"):
        got = get(client, f"/catalogue-price-checks/VEN-525?month={word}")
        assert got["month"] == "October 2026" and got["id"] == "CPC-VEN-525-2026-10", word
        assert got["month_read_sentence"] == f"Read the month before the company's date, October 2026, from {word!r}."
    assert get(client, "/catalogue-price-checks/VEN-525?month=last month")["added_by_the_company"] == \
        get(client, "/catalogue-price-checks/VEN-525?month=October 2026")["added_by_the_company"]
    for now in ("", "-", "today"):
        assert get(client, f"/catalogue-price-checks/VEN-525?month={now}")["month"] == "November 2026", now
    assert "last month" in get(client, "/catalogue-price-checks/VEN-525?month=someday", 422)["detail"]
    # in January the month before is December of the year before
    c = TestClient(create_app(make_env(COMPANY_TODAY="2027-01-05")))
    assert get(c, "/catalogue-price-checks/VEN-525?month=last month")["month"] == "December 2026"
    # the save reads the word the same way
    saved = post(client, "/catalogue-price-checks/VEN-525", {"month": "last month", "rows": [
        {"line": "Overcharge in the month", "what_the_records_show": "x", "rule": "-", "mark": "within tolerance"}],
        "proposal": "for the buyer, prices as contracted"})
    assert saved["check_id"] == "CPC-VEN-525-2026-10"
    assert get(client, "/catalogue-price-checks?month=last month")["items"][0]["id"] == "CPC-VEN-525-2026-10"


def test_cpc_the_list_gives_each_version_with_its_proposal(client):
    one = {"line": "Overcharge in the month", "what_the_records_show": "x", "rule": "-", "mark": "over tolerance"}
    for proposal in ("for the buyer, prices as contracted", "for the buyer, a price query for the supplier"):
        post(client, "/catalogue-price-checks/VEN-538", {"month": "November 2026", "rows": [one], "proposal": proposal,
                                                         "summary": "the summary"})
    got = get(client, "/catalogue-price-checks?vendor_id=VEN-538&month=November 2026")
    assert got["count"] == 2 and [x["version"] for x in got["items"]] == [1, 2]
    newest = got["items"][-1]
    assert (newest["id"], newest["vendor_id"], newest["month"]) == ("CPC-VEN-538-2026-11", "VEN-538", "2026-11")
    assert newest["proposal"] == "for the buyer, a price query for the supplier" and newest["rows"] and newest["summary"]
    assert "check_drafts" not in newest


# ---------------------------------------------------------------- drafts, reset, rules
def test_each_save_is_a_draft_that_changes_nothing_else(client, store):
    before = copy.deepcopy(store.data)
    one = {"what_the_records_show": "as the system gave it", "rule": "-"}
    post(client, "/onboarding-checks/SOB-8201/reviews", {"rows": [{**one, "check": "Country", "mark": "Met"}],
                                                         "proposal": "Proposal: for the procurement lead, ready to decide."})
    got = get(client, "/onboarding-checks/SOB-8201")
    assert got["drafts_on_file"] == {"onboarding_reviews": 1} and "review_drafts" not in got
    assert {k: v for k, v in store.data["pc_onboarding_checks"]["SOB-8201"].items() if k != "review_drafts"} == \
        before["pc_onboarding_checks"]["SOB-8201"]
    assert post(client, "/onboarding-checks/SOB-8201/reviews", {"rows": [{**one, "check": "Country", "mark": "met"}],
                                                                "proposal": "for the procurement lead, ready to decide"}
                )["draft"]["version"] == 2
    assert [x["version"] for x in get(client, "/onboarding-checks/SOB-8201/reviews")["items"]] == [1, 2]
    s = post(client, "/supplier-scorecards/VEN-504", {"quarter": "2026-Q3", "rows": [
        {**one, "measure_or_check": "Weighted score", "mark": "keep as approved"}],
        "proposal": "for the category manager, keep as approved"})
    assert s["scorecard_id"] == "SCO-VEN-504-2026-Q3" and s["draft"]["version"] == 1
    assert get(client, "/supplier-scorecards/VEN-504?quarter=2026-Q3")["drafts_on_file"] == {"supplier_scorecards": 1}
    assert get(client, "/supplier-scorecards?vendor_id=VEN-504")["items"][0]["id"] == "SCO-VEN-504-2026-Q3"
    post(client, "/supplier-risk/VEN-503/reviews", {"rows": [{**one, "risk_or_check": "Band", "mark": "act"}],
                                                    "proposal": "for the procurement lead, act now"})
    assert get(client, "/supplier-risk/VEN-503")["drafts_on_file"] == {"supplier_risk_reviews": 1}
    assert get(client, "/supplier-risk/VEN-503/reviews")["count"] == 1
    post(client, "/catalogue-price-checks/VEN-538", {"month": "November 2026", "rows": [
        {**one, "line": "Overcharge in the month", "mark": "over tolerance"}],
        "proposal": "for the buyer, a price query for the supplier"})
    assert get(client, "/catalogue-price-checks/VEN-538?month=November 2026")["drafts_on_file"] == {"catalogue_price_checks": 1}
    assert get(client, "/catalogue-price-checks?vendor_id=VEN-538")["items"][0]["id"] == "CPC-VEN-538-2026-11"
    changed = {k for k in store.data if store.data[k] != before[k]}
    assert changed == {"pc_onboarding_checks", "pc_scorecards", "pc_risk_reviews", "pc_price_checks"}
    for key in ("rg_vendors", "ap_invoices", "ap_bank_change_requests", "pc_contract_price_lines", "pc_risk_entries"):
        assert store.data[key] == before[key]
    # the answers stand after a draft
    assert sob(client, 8201)["proposal_the_rules_give"] == "for the procurement lead, ready to decide"
    # refusals: nothing saved
    post(client, "/onboarding-checks/SOB-8201/reviews", {"rows": [{**one, "check": "Country", "mark": "fine"}],
                                                         "proposal": "for the procurement lead, ready to decide"}, 422)
    post(client, "/onboarding-checks/SOB-8201/reviews", {"rows": [], "proposal": "for the procurement lead, ready to decide"}, 422)
    post(client, "/supplier-risk/VEN-503/reviews", {"rows": [{**one, "risk_or_check": "Band", "mark": "act"}],
                                                    "proposal": "block the supplier"}, 422)
    post(client, "/supplier-scorecards/VEN-504", {"quarter": "someday", "rows": [
        {**one, "measure_or_check": "x", "mark": "review"}], "proposal": "for the category manager, review with the supplier"}, 422)
    post(client, "/catalogue-price-checks/VEN-599", {"rows": [{**one, "line": "x", "mark": "expired"}],
                                                     "proposal": "for the buyer, price lines to renew or add"}, 404)
    assert get(client, "/onboarding-checks/SOB-8201/reviews")["count"] == 2
    assert get(client, "/supplier-risk/VEN-503/reviews")["count"] == 1


def test_reset_puts_procurement_back(client, store):
    post(client, "/supplier-risk/VEN-520/reviews", {"rows": [{"risk_or_check": "Band", "what_the_records_show": "two watch",
                                                              "mark": "watch"}], "proposal": "for the procurement lead, watch"})
    post(client, "/supplier-scorecards/VEN-511", {"rows": [{"measure_or_check": "Weighted score", "what_the_records_show": "63.8",
                                                            "mark": "improvement plan"}],
                                                  "proposal": "for the category manager, an improvement plan"})
    client.post("/admin/reset/procurement", headers=H)
    assert store.data["pc_risk_reviews"] == {} and store.data["pc_scorecards"] == {}


def test_the_rules_of_the_supplier_desk(client):
    ids = [x["id"] for x in get(client, "/rules")["items"]]
    for prefix in ("OB", "SP", "SR", "CP"):
        assert [i for i in ids if i.split("-")[0] == prefix] == [f"{prefix}-{n}" for n in range(1, 10)]
    assert [x["id"] for x in get(client, "/rules?prefix=OB&words=Duvessa Calvaro")["items"]] == ["OB-9"]


# ---------------------------------------------------------------- arrivals
def test_the_onboarding_arrival_makes_a_case_with_its_answer(client):
    def sim():
        out = client.post("/admin/simulate/supplier-onboarding", headers=H).json()
        assert out["system"] == "procurement" and out["item_id"] in out["message"]
        return out["item_id"]

    assert sim() == "SOB-8270"
    a = sob(client, 8270)
    assert a["proposal_the_rules_give"] == "for the procurement lead, ready to decide"
    assert get(client, "/onboarding-checks/SOB-8270")["supplier_id"] == "SUP-8170"
    assert sim() == "SOB-8271"
    b = sob(client, 8271)
    assert b["proposal_the_rules_give"] == "back to the supplier onboarding officer to complete the record"
    assert b["cover_shortfall"] == 500000.0 and rows(b)["Insurance cover"]["standing"] == "not met"
    assert [m["standing"] for m in b["rule_measures"] if m["item"] != "Insurance cover"].count("not met") == 0
    fresh = TestClient(create_app(make_env()))
    for n in range(8201, 8206):  # no arrival changes another case's answer
        assert sob(client, n)["proposal_the_rules_give"] == sob(fresh, n)["proposal_the_rules_give"]
        assert marks(sob(client, n)) == marks(sob(fresh, n))


# ---------------------------------------------------------------- other company dates
PROPOSALS = {
    "/onboarding-checks/SOB-8201": "for the procurement lead, ready to decide",
    "/onboarding-checks/SOB-8202": "back to the supplier onboarding officer to complete the record",
    "/onboarding-checks/SOB-8203": "for the procurement lead, a control point first",
    "/onboarding-checks/SOB-8204": "for the procurement lead, the records disagree",
    "/onboarding-checks/SOB-8205": "for the procurement lead, the rules do not cover it",
    "/supplier-scorecards/VEN-504?quarter=-": "for the category manager, keep as approved",
    "/supplier-scorecards/VEN-507?quarter=-": "for the category manager, review with the supplier",
    "/supplier-scorecards/VEN-511?quarter=-": "for the category manager, an improvement plan",
    "/supplier-scorecards/VEN-537?quarter=-": "for the category manager, a control point first",
    "/supplier-scorecards/VEN-512?quarter=-": "for the category manager, the records disagree",
    "/supplier-scorecards/VEN-501?quarter=-": "for the category manager, the rules do not cover it",
    "/supplier-risk/VEN-504": "for the procurement lead, no action",
    "/supplier-risk/VEN-520": "for the procurement lead, watch",
    "/supplier-risk/VEN-503": "for the procurement lead, act now",
    "/supplier-risk/VEN-501": "for the procurement lead, a control point first",
    "/supplier-risk/VEN-507": "for the procurement lead, the records disagree",
    "/supplier-risk/VEN-511": "for the procurement lead, the rules do not cover it",
    "/catalogue-price-checks/VEN-525?month=-": "for the buyer, prices as contracted",
    "/catalogue-price-checks/VEN-538?month=-": "for the buyer, a price query for the supplier",
    "/catalogue-price-checks/VEN-540?month=-": "for the buyer, price lines to renew or add",
    "/catalogue-price-checks/VEN-537?month=-": "for the buyer, a control point first",
    "/catalogue-price-checks/VEN-518?month=-": "for the buyer, the records disagree",
    "/catalogue-price-checks/VEN-512?month=-": "for the buyer, the rules do not cover it",
}


def test_every_case_gives_the_same_answer_on_another_company_date():
    # dates on which the cases' days fall the same way: the last complete quarter holds days 82 to 131 back, and the
    # current month holds days 6 to 23 back
    for day in (TODAY, "2027-05-31", "2028-02-29"):
        c = TestClient(create_app(make_env(COMPANY_TODAY=day)))
        for path, proposal in PROPOSALS.items():
            got = c.get(f"/procurement{path}", headers=H).json()["added_by_the_company"]["proposal_the_rules_give"]
            assert got == proposal, (day, path)
    c = TestClient(create_app(make_env(COMPANY_TODAY="2027-05-31")))
    assert get(c, "/supplier-scorecards/VEN-507?quarter=-")["id"] == "SCO-VEN-507-2027-Q1"
    assert get(c, "/supplier-scorecards/VEN-507?quarter=-")["added_by_the_company"]["figures"]["score"] == 75.0


# ---------------------------------------------------------------- the records
def test_the_payables_and_register_records_of_the_desk(client):
    data = build_all(date.fromisoformat(TODAY))
    pos, grs, invs = data["ap_purchase_orders"], data["ap_goods_receipts"], data["ap_invoices"]
    assert sorted(p for p in pos if "PO-7140" <= p <= "PO-7159") == [f"PO-{n}" for n in range(7140, 7152)]
    assert sorted(g for g in grs if "GR-7240" <= g <= "GR-7259") == [f"GR-{n}" for n in range(7240, 7254)]
    assert sorted(i for i in invs if "INV-7346" <= i <= "INV-7359") == [f"INV-{n}" for n in range(7346, 7360)]
    totals = {"PO-7140": 12640.0, "PO-7141": 5500.0, "PO-7142": 3830.0, "PO-7143": 1630.0, "PO-7144": 7500.0,
              "PO-7145": 15100.0, "PO-7146": 1467.2, "PO-7147": 1154.0, "PO-7148": 1082.0, "PO-7149": 1245.0,
              "PO-7150": 1640.0, "PO-7151": 4650.0}
    assert {k: pos[k]["total"] for k in totals} == totals
    nets = [6666.4, 5742.0, 3300.0, 2200.0, 2368.0, 1184.0, 930.0, 700.0, 3574.0, 3564.0, 4140.0, 10900.0, 1154.0, 4836.0]
    assert [invs[f"INV-{n}"]["net"] for n in range(7346, 7360)] == nets
    assert (invs["INV-7358"]["tax"], invs["INV-7358"]["gross"]) == (138.48, 1292.48)
    assert (invs["INV-7359"]["tax"], invs["INV-7359"]["gross"]) == (580.32, 5416.32)
    assert invs["INV-7349"]["approved_on"] == "2026-09-06" and invs["INV-7358"]["state"] == "received"
    for p in (p for k, p in pos.items() if "PO-7140" <= k <= "PO-7151"):
        assert date.fromisoformat(p["raised_on"]).toordinal() + 1 == date.fromisoformat(p["approved_on"]).toordinal()
    emp = data["rg_employees"]
    assert [(emp[e]["name"], emp[e]["position_id"], emp[e]["cost_centre_id"], emp[e]["grade"]) for e in
            ("EMP-3325", "EMP-3326", "EMP-3327", "EMP-3328")] == [
        ("Tamsyn Arbery", "POS-2325", "CC-107", "G3"), ("Oswin Pellingham", "POS-2326", "CC-108", "G3"),
        ("Linnet Graveney", "POS-2327", "CC-108", "G4"), ("Ambrose Kettlewell", "POS-2328", "CC-107", "G3")]
    spend = [x for x in data["pc_category_spend"].values() if x["vendor_id"] == "VEN-504"]
    assert len(spend) == 12 and {x["paid_net"] for x in spend} == {70000.0}
    assert min(x["month"] for x in spend) == "2025-11" and max(x["month"] for x in spend) == "2026-10"
    # the prospective suppliers' accounts: SUP-8103's is VEN-529's; no other is held by a vendor
    on_file = {x["account_on_file"]["account_number"] for x in data["ap_vendor_bank_details"].values()}
    held = [s["id"] for s in data["pc_prospective_suppliers"].values() if s["bank_account_on_form"]["account_number"] in on_file]
    assert held == ["SUP-8103"]


def test_no_text_of_the_desk_counts_time_or_names_a_weekday():
    blob = json.dumps({k: v for k, v in build_all(date.fromisoformat(TODAY)).items() if k.startswith("pc_")}).lower()
    for word in ("yesterday", "tomorrow", "last week", "next week", "days ago", "monday", "friday", "sunday"):
        assert not re.search(rf"\b{word}\b", blob), word


def test_the_scenarios_file_holds_every_case():
    text = (ROOT / "scenarios" / "procurement-suppliers.md").read_text(encoding="utf-8")
    assert text.startswith("### ")
    area = design_notes(ROOT.parent / "procurement" / "spec" / "02-suppliers.md")
    for case in sorted(set(re.findall(r"\b(?:SOB-82\d\d|SCO-VEN-5\d\d-2026-Q3|DOI-87\d\d|SRK-83\d\d|CPL-85\d\d)\b", area))):
        assert case in text, case
    for vendor in ("VEN-504", "VEN-520", "VEN-503", "VEN-501", "VEN-507", "VEN-511", "VEN-525", "VEN-538", "VEN-540",
                   "VEN-537", "VEN-518", "VEN-512", "VEN-599"):
        assert vendor in text, vendor
    readme = (ROOT / "scenarios" / "procurement-readme.md").read_text(encoding="utf-8")
    assert "supplier desk" in readme
    assert chr(0x2014) not in text + readme
