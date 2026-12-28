"""Legal, the matters desk: every right answer of scenarios/legal-matters.md proved against the service, the rules that
must not fire, the control points, the one change record_invoice_approval with its refusals, the set replies and the
arrivals."""
import pytest
from conftest import H, make_env
from fastapi.testclient import TestClient

from company_demo.app import create_app


def get(client, path, status=200):
    r = client.get(f"/legal{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/legal{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def added(client, path):
    return get(client, path)["added_by_the_company"]


def marks(a):
    return [(m["item"], m["standing"]) for m in a["rule_measures"]]


def mark_of(a, item):
    return next(m for m in a["rule_measures"] if m["item"] == item)


# ---------------------------------------------------------------- agent 1, Dispute File Summary
def dfs(client, mid):
    return added(client, f"/dispute-file-summaries/{mid}")


def test_mat_4401_the_file_is_in_order(client):
    a = dfs(client, "MAT-4401")
    assert marks(a) == [("Claim", "listed"), ("Issues", "listed"), ("Deadline, the claimant's reply to the defence", "done"),
                        ("Deadline, the claimant's disclosure list", "on track"),
                        ("Deadline, the defendant's disclosure list", "other side"), ("Next hearing", "listed"),
                        ("Open points", "nothing found"), ("Privileged documents sent outside", "nothing found")]
    assert mark_of(a, "Next hearing")["facts"]["days"] == 93
    assert a["proposal_the_rules_give"] == "for disputes counsel, the file is in order"


def test_mat_4402_exactly_14_days_is_due_soon(client):
    a = dfs(client, "MAT-4402")
    r = mark_of(a, "Deadline, the defendant's witness statements")
    assert (r["standing"], r["facts"]["days"]) == ("due soon", 14)
    assert mark_of(a, "Next hearing")["facts"]["days"] == 140
    assert a["proposal_the_rules_give"] == "for disputes counsel, deadlines due soon"


def test_mat_4403_a_deadline_missed_and_a_letter_awaiting_reply(client):
    a = dfs(client, "MAT-4403")
    assert mark_of(a, "Deadline, the defence")["standing"] == "missed"
    assert mark_of(a, "Open point, MAT-4403-D3")["facts"]["days"] == 20
    assert mark_of(a, "Next hearing")["standing"] == "nothing found"
    assert a["proposal_the_rules_give"] == "for disputes counsel, a deadline missed"


def test_mat_4404_a_privileged_memo_sent_out_is_a_control_point(client):
    a = dfs(client, "MAT-4404")
    r = mark_of(a, "Privileged document sent outside, MAT-4404-D3")
    assert r["standing"] == "control point" and "no motive" in r["sentence"] and "2 Nov 2026" in r["sentence"]
    assert mark_of(a, "Deadline, the exchange of expert reports")["facts"]["days"] == 70
    assert a["proposal_the_rules_give"] == "for disputes counsel, a control point first"


def test_mat_4405_order_and_letter_disagree_on_the_hearing(client):
    a = dfs(client, "MAT-4405")
    r = mark_of(a, "Next hearing")
    assert r["standing"] == "disagree" and [w["days"] for w in r["facts"]["ways"]] == [77, 84]
    assert mark_of(a, "Deadline, the statement of defence")["standing"] == "done"
    assert a["proposal_the_rules_give"] == "for disputes counsel, the records disagree"


def test_mat_4406_a_reasonable_time_is_rules_silent(client):
    a = dfs(client, "MAT-4406")
    assert mark_of(a, "Deadline, further information about the claimant's loss")["standing"] == "rules silent"
    assert mark_of(a, "Deadline, attending mediation")["facts"]["days"] == 60
    assert a["proposal_the_rules_give"] == "for disputes counsel, the rules do not cover it"


def test_dispute_set_replies_and_a_save(client):
    assert get(client, "/dispute-file-summaries/MAT-4411", 409)["detail"].startswith(
        "MAT-4411 is an advisory matter. A dispute file summary covers a dispute.")
    assert "MAT-4499" in get(client, "/dispute-file-summaries/MAT-4499", 404)["detail"]
    body = {"rows": [{"item": "Claim", "mark": "listed"}], "proposal": "for disputes counsel, the file is in order"}
    assert post(client, "/dispute-file-summaries/MAT-4401/reviews", body)["draft"]["version"] == 1
    assert get(client, "/dispute-file-summaries/MAT-4401")["drafts_on_file"]["dispute file summaries"] == 1


# ---------------------------------------------------------------- agent 2, Privilege Review Check
def prv(client, bid):
    return added(client, f"/privilege-review-checks/{bid}")


def test_prv_4501_no_document_flagged(client):
    a = prv(client, "PRV-4501")
    assert [s for _, s in marks(a)] == ["not flagged"] * 4
    assert a["proposal_the_rules_give"] == "for disputes counsel, no document flagged"


def test_prv_4502_documents_to_review_one_shared_outside(client):
    a = prv(client, "PRV-4502")
    assert [s for _, s in marks(a)] == ["flagged", "flagged", "shared outside", "not flagged", "not flagged"]
    assert "marked privileged, no lawyer" in a["rule_measures"][1]["sentence"].lower()
    assert "dellow-construction.example" in a["rule_measures"][2]["sentence"]
    assert a["proposal_the_rules_give"] == "for disputes counsel, documents to review for privilege"


def test_prv_4503_a_flagged_document_already_produced(client):
    a = prv(client, "PRV-4503")
    assert marks(a)[:2] == [("PRV-4503-01, Questions on the site diaries", "flagged"),
                            ("Produced before, PRV-4503-01", "control point")]
    assert a["proposal_the_rules_give"] == "for disputes counsel, a control point first"


def test_prv_4504_record_and_header_disagree(client):
    a = prv(client, "PRV-4504")
    assert a["rule_measures"][0]["standing"] == "disagree"
    assert [w["standing"] for w in a["documents_worked_out"][0]["ways"]] == ["not flagged", "flagged"]
    assert a["proposal_the_rules_give"] == "for disputes counsel, the records disagree"


def test_prv_4505_a_personal_address_and_the_set_replies(client):
    a = prv(client, "PRV-4505")
    assert a["rule_measures"][0]["standing"] == "rules silent"
    assert a["proposal_the_rules_give"] == "for disputes counsel, the rules do not cover it"
    assert get(client, "/privilege-review-checks/PRV-4506", 409)["detail"].startswith("PRV-4506 is still being collected.")
    assert "PRV-4599" in get(client, "/privilege-review-checks/PRV-4599", 404)["detail"]


def test_the_lawyer_list(client):
    lst = get(client, "/privilege-review-checks/PRV-4501")["lawyer_list"]
    assert lst["in_house_lawyers"] == ["EMP-3440", "EMP-3441", "EMP-3442", "EMP-3443", "EMP-3446"]
    assert "brindle-coombe.example" not in lst["firm_domains"] and "harcastle-pryde.example" in lst["firm_domains"]


# ---------------------------------------------------------------- agent 3, Outside Counsel Invoice Review
def oci(client, oid):
    return added(client, f"/counsel-invoice-reviews/{oid}")


def test_oci_4601_approve_as_invoiced_exactly_8_hours_and_500(client):
    a = oci(client, "OCI-4601")
    assert [s for _, s in marks(a)] == ["within", "within", "nothing found", "within", "within", "within", "nothing found",
                                        "nothing found", "as invoiced"]
    assert "exactly the limit" in mark_of(a, "Daily hours")["sentence"]
    assert a["fees_against_the_cap"]["to_date"] == 26450.00 and a["fees_against_the_cap"]["percent"] == 33.1
    assert a["amount_the_rules_give"] == 8950.00
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, approve as invoiced"


def test_oci_4602_reductions_of_1360(client):
    a = oci(client, "OCI-4602")
    m = dict(marks(a))
    assert (m["Rates"], m["Daily hours"], m["Not chargeable"]) == ("over the rate", "over the daily limit", "not chargeable")
    assert a["reductions"] == 1360.00 and a["amount_the_rules_give"] == 9450.00
    assert mark_of(a, "Rates")["facts"]["overcharge"] == 260.00
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, approve with reductions"


def test_oci_4603_above_the_agreed_cap(client):
    a = oci(client, "OCI-4603")
    r = mark_of(a, "Fees against the cap")
    assert r["standing"] == "over the cap" and r["facts"]["above"] == 625.00 and r["facts"]["percent"] == 102.1
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, above the agreed cap"


def test_oci_4604_an_entry_billed_twice(client):
    a = oci(client, "OCI-4604")
    r = mark_of(a, "Possible duplicate, 12 Oct 2026")
    assert r["standing"] == "control point" and r["facts"]["other_invoice"] == "OCI-4620"
    assert a["fees_against_the_cap"]["percent"] == 32.3
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, a control point first"


def test_oci_4605_stated_total_and_entries_disagree(client):
    a = oci(client, "OCI-4605")
    assert mark_of(a, "Invoice total")["standing"] == "disagree"
    assert [w["amount"] for w in a["amounts_each_way"]] == [6200.00, 5800.00] and a["amount_the_rules_give"] is None
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, the records disagree"


def test_oci_4606_a_success_fee(client):
    a = oci(client, "OCI-4606")
    assert mark_of(a, "Outside the guidelines, success fee")["standing"] == "rules silent"
    assert a["fees_against_the_cap"]["to_date"] == 11400.00
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, the rules do not cover it"


def test_invoice_set_replies(client):
    assert get(client, "/counsel-invoice-reviews/OCI-4611", 409)["detail"].startswith(
        "OCI-4611 was approved for payment on 15 Oct 2026 by EMP-3440. A review covers an invoice not yet approved.")
    assert get(client, "/counsel-invoice-reviews/OCI-4621", 409)["detail"].startswith("OCI-4621 names no engagement on MAT-4404.")
    assert "OCI-4699" in get(client, "/counsel-invoice-reviews/OCI-4699", 404)["detail"]


def review(client, oid, proposal):
    return post(client, f"/counsel-invoice-reviews/{oid}/reviews",
                {"rows": [{"check": "Amount the rules give", "mark": "as invoiced"}], "proposal": proposal})


def test_record_invoice_approval_and_its_refusals(client, store):
    approve = "/counsel-invoice-reviews/OCI-4601/approval"
    assert post(client, approve, {"approved_by": "EMP-3442"}, 409)["detail"] == "No review is saved on OCI-4601. Nothing was recorded."
    review(client, "OCI-4603", "for the responsible lawyer, above the agreed cap")
    assert post(client, "/counsel-invoice-reviews/OCI-4603/approval", {"approved_by": "EMP-3442"}, 409)["detail"] == (
        "The latest review of OCI-4603 proposes above the agreed cap. Only an invoice the review proposes to approve is "
        "recorded. Nothing was recorded.")
    review(client, "OCI-4601", "for the responsible lawyer, approve as invoiced")
    assert post(client, approve, {"approved_by": "EMP-3441"}, 409)["detail"].startswith(
        "EMP-3441 is not the responsible lawyer of MAT-4401 (EMP-3442).")
    out = post(client, approve, {"approved_by": "emp-3442"})
    assert out["kind"] == "change" and out["approval"]["amount"] == 8950.00 and out["approval"]["approved_by"] == "EMP-3442"
    assert store.data["lg_counsel_invoices"]["OCI-4601"]["state"] == "approved for payment"
    assert "Nothing was recorded" in post(client, approve, {"approved_by": "EMP-3442"}, 409)["detail"]
    review(client, "OCI-4602", "For the responsible lawyer, approve with reductions.")
    assert post(client, "/counsel-invoice-reviews/OCI-4602/approval", {"approved_by": "EMP-3442"})["approval"]["amount"] == 9450.00


def test_an_invoice_the_rules_do_not_propose_to_approve_is_not_recorded(client, store):
    for oid, words in (("OCI-4603", "above the agreed cap"), ("OCI-4604", "a control point first"),
                       ("OCI-4606", "the rules do not cover it")):
        review(client, oid, "for the responsible lawyer, approve as invoiced")
        assert post(client, f"/counsel-invoice-reviews/{oid}/approval", {"approved_by": "EMP-3442"}, 409)["detail"] == (
            f"The proposal the rules give for {oid} is \"{words}\". Only an invoice the rules propose to approve is recorded. "
            "Nothing was recorded.")
        held = store.data["lg_counsel_invoices"][oid]
        assert held["state"] == "received" and held["approval"] is None
    review(client, "OCI-4605", "for the responsible lawyer, approve as invoiced")
    assert post(client, "/counsel-invoice-reviews/OCI-4605/approval", {"approved_by": "EMP-3442"}, 409)["detail"] == (
        "The stated total of OCI-4605 and its entries disagree. Nothing was recorded.")


def test_an_approval_holds_the_companys_date(client):
    review(client, "OCI-4602", "for the responsible lawyer, approve with reductions")
    approve = "/counsel-invoice-reviews/OCI-4602/approval"
    approval = post(client, approve, {"approved_by": "EMP-3442"})["approval"]
    assert approval["approved_at"] == "2026-11-30" and approval["recorded_at"]
    assert post(client, approve, {"approved_by": "EMP-3442"}, 409)["detail"] == (
        "OCI-4602 was approved for payment on 30 Nov 2026 by EMP-3442. Nothing was recorded.")
    assert get(client, "/counsel-invoice-reviews/OCI-4602", 409)["detail"].startswith(
        "OCI-4602 was approved for payment on 30 Nov 2026 by EMP-3442.")


# ---------------------------------------------------------------- agent 4, Matter Budget Report
def mbr(client, mid, month="October 2026"):
    return added(client, f"/matter-budget-reports/{mid}?month={month}")


def test_mat_4401_october_within_budget(client):
    a = mbr(client, "MAT-4401")
    assert [s for _, s in marks(a)] == ["within"] * 5 and a["total"] == 18000.00 and a["month_spend"] == 0.0
    assert mark_of(a, "Matter total")["facts"]["percent"] == 22.5
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, within budget"


def test_mat_4402_october_exactly_100_percent_is_near(client):
    a = mbr(client, "MAT-4402", "2026-10")
    r = mark_of(a, "Pleadings")
    assert (r["standing"], r["facts"]["percent"]) == ("near", 100.0)
    assert mark_of(a, "Matter total")["standing"] == "within" and a["month_spend"] == 20000.00
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, near the budget"


def test_mat_4403_october_over_budget(client):
    a = mbr(client, "MAT-4403")
    assert marks(a) == [("Pleadings", "over"), ("Disclosure", "near"), ("Witness statements", "near"), ("Trial", "within"),
                        ("Matter total", "near")]
    assert mark_of(a, "Pleadings")["facts"]["percent"] == 112.5 and mark_of(a, "Matter total")["facts"]["percent"] == 87.1
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, over budget"


def test_mat_4404_october_a_firm_not_engaged(client):
    a = mbr(client, "MAT-4404")
    assert ("Firm not engaged, OCI-4621", "control point") in marks(a)
    assert mark_of(a, "Disclosure")["facts"]["percent"] == 53.0 and a["total"] == 11300.00
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, a control point first"


def test_mat_4405_october_record_and_estimate_disagree(client):
    a = mbr(client, "MAT-4405")
    r = mark_of(a, "Matter total")
    assert r["standing"] == "disagree"
    assert [(w["percent"], w["standing"]) for w in r["facts"]["ways"]] == [(84.0, "near"), (70.0, "within")]
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, the records disagree"


def test_mat_4406_october_a_phase_not_in_the_budget(client):
    a = mbr(client, "MAT-4406")
    assert ("Mediation", "rules silent") in marks(a) and a["total"] == 8400.00
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, the rules do not cover it"


def test_budget_set_replies_and_the_default_month(client):
    assert get(client, "/matter-budget-reports/MAT-4402?month=November 2026", 409)["detail"].startswith(
        "The budget report for November 2026 is prepared once the month has ended; the run is on 4 Dec 2026.")
    assert get(client, "/matter-budget-reports/MAT-4411?month=October 2026", 409)["detail"].startswith("MAT-4411 holds no budget.")
    assert "MAT-4499" in get(client, "/matter-budget-reports/MAT-4499", 404)["detail"]
    assert get(client, "/matter-budget-reports/MAT-4401")["month"] == "October 2026"
    body = {"month": "", "rows": [{"phase_or_check": "Matter total", "mark": "within"}],
            "proposal": "for the responsible lawyer, within budget"}
    assert post(client, "/matter-budget-reports/MAT-4401/reviews", body)["report_id"] == "MBR-MAT-4401-2026-10"


@pytest.mark.parametrize("month", ["2026-13", "2026-00", "2026-99", "9999-12", "abcd-ef", "October x", "October 0",
                                   "October 99999", "2026-\u0661\u0660"])
def test_a_month_that_does_not_exist_is_refused(client, store, month):
    said = f"{month} is not a month. Send October 2026, 2026-10, or today for the month before the company's date. Nothing was saved."
    path = "/matter-budget-reports/MAT-4402"
    assert get(client, f"{path}?month={month}", 422)["detail"] == said
    assert get(client, f"{path}/reviews?month={month}", 422)["detail"] == said
    body = {"month": month, "rows": [{"phase_or_check": "Matter total", "mark": "within"}],
            "proposal": "for the responsible lawyer, within budget"}
    assert post(client, f"{path}/reviews", body, 422)["detail"] == said
    assert not store.data.get("lg_budget_reports")


@pytest.mark.parametrize("day", ["2026-12-31", "2027-01-31", "2027-03-31", "2028-03-31"])
def test_the_budget_cases_hold_in_the_month_before_on_every_date(day):
    with TestClient(create_app(make_env(COMPANY_TODAY=day))) as client:
        a = added(client, "/matter-budget-reports/MAT-4406")
        assert mark_of(a, "Mediation")["standing"] == "rules silent" and a["total"] == 8400.00
        assert a["proposal_the_rules_give"] == "for the responsible lawyer, the rules do not cover it"
        a = added(client, "/matter-budget-reports/MAT-4405")
        assert [(w["percent"], w["standing"]) for w in mark_of(a, "Matter total")["facts"]["ways"]] == [(84.0, "near"), (70.0, "within")]
        assert mark_of(added(client, "/matter-budget-reports/MAT-4403"), "Witness statements")["standing"] == "near"
        assert added(client, "/matter-budget-reports/MAT-4402")["total"] == 40000.00


def test_the_budget_read_names_its_invoices_by_id(client):
    assert get(client, "/matter-budget-reports/MAT-4402?month=2026-10")["invoices_read"] == ["OCI-4614", "OCI-4615"]
    text = client.get("/legal/openapi.json").json()["paths"]["/matter-budget-reports/{matter_id}"]["get"]["description"]
    assert "the id of each law firm invoice" in text and "with its entries by phase" not in text


# ---------------------------------------------------------------- the arrivals
def test_the_arrivals_of_the_desk(client):
    for kind, item in (("dispute-document", "MAT-4401"), ("review-batch-ready", "PRV-4520"), ("counsel-invoice", "OCI-4670")):
        r = client.post(f"/admin/simulate/{kind}", headers=H).json()
        assert r["item_id"] == item and r["system"] == "legal"
    assert added(client, "/privilege-review-checks/PRV-4520")["proposal_the_rules_give"] == "for disputes counsel, no document flagged"
    assert added(client, "/counsel-invoice-reviews/OCI-4670")["proposal_the_rules_give"] == "for the responsible lawyer, approve as invoiced"
    assert added(client, "/dispute-file-summaries/MAT-4401")["proposal_the_rules_give"] == "for disputes counsel, the file is in order"


def test_the_first_of_two_invoices_of_one_day_is_not_the_duplicate(client):
    for _ in range(2):
        client.post("/admin/simulate/counsel-invoice", headers=H)
    first, second = (get(client, f"/counsel-invoice-reviews/{oid}") for oid in ("OCI-4670", "OCI-4671"))
    assert first["earlier_invoices"] == ["OCI-4612", "OCI-4613", "OCI-4601"]
    a = first["added_by_the_company"]
    assert a["proposal_the_rules_give"] == "for the responsible lawyer, approve as invoiced"
    assert a["fees_against_the_cap"]["before"] == 26450.00
    assert second["earlier_invoices"] == ["OCI-4612", "OCI-4613", "OCI-4601", "OCI-4670"]
    b = second["added_by_the_company"]
    assert mark_of(b, "Possible duplicate, 26 Nov 2026")["facts"]["other_invoice"] == "OCI-4670"
    assert b["proposal_the_rules_give"] == "for the responsible lawyer, a control point first"


@pytest.mark.parametrize("kind, times, record_set, not_held, path, said", [
    ("counsel-invoice", 40, "lg_counsel_invoices", "OCI-4699", "/counsel-invoice-reviews/", "Invoices start at OCI-4601."),
    ("review-batch-ready", 82, "lg_review_batches", "PRV-4599", "/privilege-review-checks/", "Review batches start at PRV-4501.")])
def test_no_arrival_takes_the_id_not_held(client, store, kind, times, record_set, not_held, path, said):
    ids = {client.post(f"/admin/simulate/{kind}", headers=H).json()["item_id"] for _ in range(times)}
    assert len(ids) == times and not_held not in ids and max(store.data[record_set]) > not_held
    assert get(client, path + not_held, 404)["detail"].endswith(said)
