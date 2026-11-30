"""Payroll (HR group 2): every right answer of Payroll Change Review and Variable Pay Check on scenarios/payroll.md proved
against the service, the rules that must not fire, the reads by quarter, the drafts and the arrival."""
import json
from datetime import date

from conftest import H, TODAY

from company_demo.seed_payroll import build_payroll


def get(client, path, status=200):
    r = client.get(f"/payroll{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/payroll{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, cid):
    a = get(client, f"/payroll-changes/{cid}/review")["added_by_the_company"]
    rows = {}
    for m in a["rule_measures"]:
        rows[m["item"] if m["standing"] in ("control point", "personal data point") else m["rule"]] = m
    return a, rows


def quarter(client, query=""):
    out = get(client, f"/variable-pay/check{query}")
    return out, {r["item"].split()[0]: r for r in out.get("added_by_the_company", {}).get("check_rows", [])
                 if r["standing"] != "personal data point"}


# ------------------------------------------------------------------ the records
def test_the_calendar_the_elements_and_the_rules():
    d = build_payroll(date.fromisoformat(TODAY))
    cal = d["py_payroll_calendar"]
    assert cal["2026-11"] == {"period": "2026-11", "cut_off": "2026-11-20T18:00", "pay_day": "2026-11-30"}
    assert cal["2026-12"] == {"period": "2026-12", "cut_off": "2026-12-18T18:00", "pay_day": "2026-12-31"}
    assert cal["2027-01"] == {"period": "2027-01", "cut_off": "2027-01-20T18:00", "pay_day": "2027-01-29"}
    assert list(d["py_pay_elements"]) == ["base salary", "car allowance", "shift allowance", "overtime", "variable pay",
                                          "one-off award"]
    assert list(d["py_rules"]) == [f"PC-{n}" for n in range(1, 8)] + [f"VP-{n}" for n in range(1, 9)]
    assert d["py_payslips"]["PSL-EMP-3040-2026-10"]["base_salary_yearly"] == 54000.0
    assert set(d["py_overtime_conditions"]) == {"day shift", "night shift", "field crew"}  # nothing for a split shift


def test_the_mcp_read_and_the_list(client):
    ch = get(client, "/payroll-changes/PCH-6101")
    assert ch["id"] == "PCH-6101" and ch["drafts_on_file"] == {"payroll_change_reviews": 0}
    assert "PCH-6199" in get(client, "/payroll-changes/PCH-6199", 404)["detail"]
    dec = get(client, "/payroll-changes?payroll_month=December 2026")
    assert [x["id"] for x in dec["items"]] == ["PCH-6103", "PCH-6104", "PCH-6105"]
    assert get(client, "/payroll-changes?state=applied")["count"] == 6
    assert get(client, "/payroll-changes?employee_id=EMP-3001")["count"] == 0
    assert "notes" not in json.dumps(get(client, "/payroll-changes/PCH-6105")).replace("notes_withheld", "")
    rules = get(client, "/rules")
    assert len(rules["rules"]) == 15 and len(rules["pay_elements"]) == 6
    assert get(client, "/payslips/PSL-EMP-3034-2026-10")["base_salary_yearly"] == 48000.0


# ------------------------------------------------------------------ Payroll Change Review
def test_pch_6101_received_exactly_at_the_cut_off_and_ready(client):
    a, m = review(client, "PCH-6101")
    assert a["proposal_the_rules_give"] == "for the payroll officer, ready for the payroll"
    assert [m[f"PC-{n}"]["standing"] for n in range(1, 8)] == ["met"] * 7
    assert a["position_in_band_percent"] == 72.5 and a["payroll_month"]["payroll_month"] == "2026-11"
    assert "exactly the November 2026 cut-off" in m["PC-6"]["sentence"]  # must not fire
    assert (a["back_pay_worked_out"], a["back_pay_difference"]) == (300.0, 0.0) and "October 2026" in m["PC-3"]["sentence"]
    assert (a["yearly_amount"], m["PC-4"]["facts"]["margin"]) == (3600.0, 71400.0)


def test_pch_6102_over_the_band_and_the_approver_is_the_employee(client):
    a, m = review(client, "PCH-6102")
    assert a["proposal_the_rules_give"] == "for the payroll officer, a rule not met"
    assert m["PC-1"]["standing"] == "not met" and a["position_in_band_percent"] == 109.1
    assert "2,000 over the band's 80,000" in m["PC-1"]["sentence"]
    assert m["PC-5"]["standing"] == "not met" and m["Approver"]["standing"] == "control point"
    assert "motive" in m["Approver"]["sentence"] and m["PC-4"]["facts"]["margin"] == 14000.0
    assert m["PC-3"]["standing"] == "does not apply" and a["payroll_month"]["payroll_month"] == "2027-01"
    assert "the effective month" in m["PC-6"]["sentence"]


def test_pch_6103_no_end_date_back_pay_over_and_after_the_cut_off(client):
    a, m = review(client, "PCH-6103")
    assert a["proposal_the_rules_give"] == "back to the submitter to correct the change"
    assert m["PC-2"]["standing"] == "not met" and "31 Jan 2027" in m["PC-2"]["sentence"]
    assert (a["back_pay_worked_out"], a["back_pay_difference"]) == (150.0, 150.0) and "150.00 over" in m["PC-3"]["sentence"]
    assert m["PC-6"]["standing"] == "met" and a["payroll_month"]["payroll_month"] == "2026-12"
    assert "25 minutes after the November 2026 cut-off" in m["PC-6"]["sentence"] and "not an error" in m["PC-6"]["sentence"]
    assert m["PC-1"]["standing"] == "does not apply" and m["PC-4"]["facts"]["margin"] == 73200.0


def test_pch_6104_the_change_and_the_promotion_record_disagree(client):
    a, m = review(client, "PCH-6104")
    assert a["proposal_the_rules_give"] == "for the payroll officer, the records disagree"
    assert m["PC-2"]["standing"] == "disagree" and m["PC-3"]["standing"] == "disagree"
    assert (m["PC-3"]["facts"]["back_pay_by_the_change"], m["PC-3"]["facts"]["back_pay_by_the_record"]) == (333.33, 0.0)
    assert "1 Nov 2026" in m["PC-2"]["sentence"] and "1 Dec 2026" in m["PC-2"]["sentence"]
    assert m["PC-6"]["standing"] == "met" and "Under both records: December 2026 payroll" in m["PC-6"]["sentence"]
    assert a["position_in_band_percent"] == 37.5 and m["PC-4"]["facts"]["margin"] == 16000.0


def test_pch_6105_a_salary_advance_the_rules_are_silent(client):
    out = get(client, "/payroll-changes/PCH-6105/review")
    a = out["added_by_the_company"]
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert a["proposal_the_rules_give"] == "for the payroll officer, the rules do not cover it"
    assert m["PC-2"]["standing"] == "rules silent" and "not among the pay elements" in m["PC-2"]["sentence"]
    assert m["PC-4"]["facts"]["margin"] == 18500.0 and a["payroll_month"]["payroll_month"] == "2026-12"
    assert "family circumstances" in m["PC-7"]["sentence"] and m["personal data"]["standing"] == "personal data point"
    assert out["notes_withheld"] == 1 and "family detail" not in json.dumps(out)


def test_the_plain_changes_meet_every_rule(client):
    for cid in ("PCH-6110", "PCH-6111", "PCH-6112", "PCH-6113", "PCH-6114", "PCH-6115"):
        a, _ = review(client, cid)
        assert a["proposal_the_rules_give"] == "for the payroll officer, ready for the payroll", cid


def test_a_review_is_a_draft(client, store):
    body = {"rows": [{"rule": "PC-1 band", "what_the_change_shows": "57,600, 72.5%", "source": "the grade table",
                      "mark": "met"}], "proposal": "for the payroll officer, ready for the payroll."}
    v = post(client, "/payroll-changes/PCH-6101/reviews", body)
    assert v["draft"]["version"] == 1 and store.data["py_payroll_changes"]["PCH-6101"]["state"] == "submitted"
    assert get(client, "/payroll-changes/PCH-6101/reviews")["count"] == 1
    assert get(client, "/payroll-changes/PCH-6101")["drafts_on_file"] == {"payroll_change_reviews": 1}
    post(client, "/payroll-changes/PCH-6101/reviews", {**body, "rows": [{**body["rows"][0], "mark": "approved"}]}, 422)


# ------------------------------------------------------------------ Variable Pay Check
def test_the_third_quarter_of_2026_read_by_the_clock(client):
    out, rows = quarter(client)
    a = out["added_by_the_company"]
    assert out["quarter"] == "2026-Q3" and "last quarter closed" in out["quarter_read"] and out["count"] == 11
    assert out["quarter_terms"]["payment_date"] == "2026-12-31" and out["quarter_terms"]["days"] == 92
    assert a["proposal_the_rules_give"] == "for the reward manager, results to correct before payment"
    assert a["results_taking_no_row"] == ["VPR-6210", "VPR-6211", "VPR-6212", "VPR-6213"]
    assert {k: r["standing"] for k, r in rows.items()} == {
        "VPR-6201": "agrees", "VPR-6202": "difference", "VPR-6203": "difference", "VPR-6204": "not eligible",
        "VPR-6205": "approval missing", "VPR-6206": "disagree", "VPR-6207": "rules silent"}
    assert get(client, "/variable-pay/check?quarter=third quarter of 2026")["count"] == 11
    assert get(client, "/variable-pay/check?result_id=VPR-6202")["quarter"] == "2026-Q3"


def test_the_figures_of_each_result_of_the_third_quarter(client):
    _, r = quarter(client)
    f = {k: v["facts"] for k, v in r.items()}
    assert (f["VPR-6201"]["achievement_percent"], f["VPR-6201"]["factor_percent"], f["VPR-6201"]["system_payout"],
            f["VPR-6201"]["difference"]) == (125.0, 150.0, 4500.0, 0.0)  # exactly the cap: must not fire
    assert (f["VPR-6202"]["payout_before_the_cap"], f["VPR-6202"]["system_payout"], f["VPR-6202"]["difference"]) == (
        5100.0, 4500.0, 600.0)
    assert f["VPR-6203"]["proration"]["days_employed"] == 46 and f["VPR-6203"]["system_payout"] == 1312.5
    assert f["VPR-6203"]["factor_percent"] == 87.5 and f["VPR-6203"]["difference"] == 1312.5
    assert f["VPR-6204"]["eligible_on_the_payment_date"] is False and f["VPR-6204"]["difference"] == 2250.0
    assert "2,250.00 had the participant been eligible" in r["VPR-6204"]["sentence"]
    disc = f["VPR-6205"]["discretionary_change"]
    assert (disc["percent_of_the_calculated_payout"], disc["approved"], disc["with_the_change"], disc["without_it"]) == (
        12.5, False, 4500.0, 4000.0)
    alt = f["VPR-6206"]["by_the_second_record"]
    assert (f["VPR-6206"]["achievement_percent"], alt["achievement_percent"], alt["payout"]) == (92.0, 88.0, 2100.0)
    assert "300.00 under the stated payout" in r["VPR-6206"]["sentence"]
    assert (f["VPR-6207"]["by_the_reduced_target"]["payout"], f["VPR-6207"]["by_the_list_target"]["payout"]) == (3000.0, 0.0)
    assert "below the threshold" in r["VPR-6207"]["sentence"]


def test_the_plain_results_and_the_personal_data_point(client):
    out, _ = quarter(client)
    res = {x["id"]: x["added_by_the_company"] for x in out["results"]}
    assert res["VPR-6210"]["eligible_on_the_payment_date"] is True and res["VPR-6210"]["achievement_percent"] == 80.0
    assert res["VPR-6210"]["system_payout"] == 1200.0  # leaving after the payment date, exactly 80.0%: must not fire
    assert res["VPR-6211"]["achievement_percent"] == 76.0 and res["VPR-6211"]["system_payout"] == 0.0
    pdp = [x for x in out["added_by_the_company"]["check_rows"] if x["standing"] == "personal data point"]
    assert len(pdp) == 1 and "long-term leave" in pdp[0]["sentence"] and pdp[0]["item"].startswith("VPR-6207")
    assert "health detail" not in json.dumps(out)


def test_the_earlier_quarters(client):
    q2, r2 = quarter(client, "?quarter=Q2 2026")
    assert list(r2) == ["VPR-6220"] and r2["VPR-6220"]["standing"] == "rules silent"
    assert r2["VPR-6220"]["facts"]["days_in_the_plan_position"] == 45
    assert r2["VPR-6220"]["facts"]["payout_if_prorated_by_days"] == 1483.52 and q2["quarter_terms"]["days"] == 91
    assert q2["added_by_the_company"]["proposal_the_rules_give"] == "for the reward manager, the rules do not cover it"
    q1, r1 = quarter(client, "?quarter=2026-Q1")
    assert list(r1) == ["VPR-6230"] and r1["VPR-6230"]["standing"] == "disagree"
    assert r1["VPR-6230"]["facts"]["by_the_second_record"]["payout"] == 3000.0
    assert q1["added_by_the_company"]["proposal_the_rules_give"] == "for the reward manager, the records disagree"
    q4, r4 = quarter(client, "?result_id=VPR-6241")
    assert q4["quarter"] == "2025-Q4" and [r["standing"] for r in r4.values()] == ["agrees"]
    assert q4["added_by_the_company"]["proposal_the_rules_give"] == "for the reward manager, every result agrees with the plan"
    v6241 = next(x for x in q4["results"] if x["id"] == "VPR-6241")["added_by_the_company"]
    assert (v6241["achievement_percent"], v6241["factor_percent"], v6241["system_payout"]) == (80.0, 50.0, 1500.0)


def test_a_quarter_not_closed_a_result_not_held_and_the_draft(client):
    q, _ = quarter(client, "?quarter=2026-Q4")
    assert q["quarter_closed"] is False and q["sentence"] == (
        "The fourth quarter of 2026 has not closed, and no result for it is held. Nothing was saved.")
    assert "VPR-6299" in get(client, "/variable-pay/check?result_id=VPR-6299", 404)["detail"]
    body = {"rows": [{"result": "VPR-6202 Mila Overend (EMP-3041)", "what_the_records_show": "5,100.00 stated",
                      "rule": "VP-4, VP-8", "mark": "difference"}],
            "proposal": "for the reward manager, results to correct before payment"}
    assert "Nothing was saved" in post(client, "/variable-pay/checks", {**body, "quarter": "Q4 2026"}, 409)["detail"]
    v = post(client, "/variable-pay/checks", body)
    assert v["quarter"] == "2026-Q3" and get(client, "/variable-pay/checks")["count"] == 1
    assert get(client, "/variable-pay/check")["drafts_on_file"] == {"variable_pay_checks": 1}


def test_a_pay_change_arrives_effective_in_january(client):
    out = client.post("/admin/simulate/payroll-change-submitted", headers=H).json()
    assert out["item_id"] == "PCH-6170"
    ch = get(client, "/payroll-changes/PCH-6170")
    assert ch["effective_date"] == "2027-01-01" and ch["received_at"] > "2026-11-30T08:00"
    a, _ = review(client, "PCH-6170")
    assert a["payroll_month"]["payroll_month"] == "2027-01"
