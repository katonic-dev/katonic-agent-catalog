"""The changes of loan servicing decided under MTB-AUTH-02: an arrangement agreed from a saved draft, and the arrears on
record corrected (SCENARIOS.md, Loan servicing)."""

import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from conftest import H, TODAY, make_env

CHANGES = {"agree_loan_arrangement", "correct_loan_arrears_record"}

LEAD, MANAGER, OFFICER = "Hesper Quarmby", "Corisande Halloway", "Caspian Thurlbeck"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-03-31", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31",
        "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-13", "2028-12-31")
DEFERRAL = {"kind": "payment_deferral", "rationale": "He lost his job, and two instalments are unpaid."}


def plan(extra, months, by="agent"):
    return {"kind": "catch_up_plan", "extra_per_month": extra, "months": months, "rationale": "The customer can pay this much more.", "drafted_by": by}


def get(client, path, expect=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/loans" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def save(client, loan, body=DEFERRAL):
    return post(client, f"/loans/{loan}/arrangement-drafts", body)["draft"]["version"]


def yes(by=LEAD, version=1, on=TODAY, **more):
    return {"draft_version": version, "agreed_by": by, "reason": "The records show the loss of his job.", "customer_agreed_on": on, **more}


def fix(by=MANAGER):
    return {"corrected_by": by, "reason": "The instalment was deferred under ARR-8001."}


def refused(client, store, path, body, *words, status=409):
    """The call is refused with these words, and the records and the counters are as they were."""
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    answer = post(client, path, body, expect=status)
    assert answer["applied"] is False
    for w in words:
        assert w in answer["detail"], answer["detail"]
    if status == 409:
        assert answer["detail"].endswith(("Nothing was changed.", "Nothing was saved."))
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return answer["detail"]


def sets(client):
    return set(get(client, "/admin/changes")["record_sets"])


AGREE, CORRECT = "/loans/LN-9101/arrangements", "/loans/LN-9002/arrears-correction"


# ---------------------------------------------------------------- an arrangement

def test_a_deferral_is_agreed_and_every_read_shows_it(client, store):
    save(client, "LN-9101")
    r = post(client, AGREE, yes())
    assert r["applied"] is True and r["kind"] == "change"
    assert [(a["arrangement_id"], a["instalment_id"], a["kind"], a["status"]) for a in r["arrangements"]] == [
        ("ARR-8002", "LN-9101-I02", "payment_deferral", "agreed"), ("ARR-8003", "LN-9101-I03", "payment_deferral", "agreed")]
    first = r["arrangements"][0]
    assert (first["agreed_by"], first["role"], first["authority"], first["agreed_on"], first["customer_agreed_on"]) == (
        LEAD, "Collections team lead", "MTB-AUTH-02", TODAY, TODAY)
    assert "USD 210.00 due on 2026-10-12" in first["terms"]
    assert r["draft"]["agreement"]["arrangement_ids"] == ["ARR-8002", "ARR-8003"]
    assert (r["arrears_after"]["instalments_behind"], r["arrears_after"]["amount_overdue"]) == (0, 0)
    assert [i["state"] for i in get(client, "/loans/loans/LN-9101/schedule")["items"]] == ["paid", "deferred", "deferred"]
    acct = get(client, "/loans/loans/LN-9101")
    assert acct["state"] == "current" and acct["arrears_agree"] is True and len(acct["arrangements"]) == 2
    assert get(client, "/loans/servicing-check", loan_id="LN-9101")["count"] == 0
    drafts = get(client, "/loans/loans/LN-9101/arrangement-drafts")
    assert drafts["items"][0]["agreement"]["agreed_by"] == LEAD and {x["kind"]: x["most_months"] for x in drafts["limits"]} == {
        "payment_deferral": 3, "catch_up_plan": 6}
    # what a call held stays as it was on the call, and so does the promise made on it
    assert get(client, "/collections/calls/CAL-1007/arrears")["arrears"]["amount_overdue"] == 420.0
    assert store.data["promises_to_pay"]["PTP-5003"]["status"] == "open"
    assert sets(client) == {"ln_arrangements", "ln_servicing"}
    refused(client, store, AGREE, yes(), "Version 1", "already agreed on 2026-11-24 by Hesper Quarmby as ARR-8002, ARR-8003")
    assert client.post("/admin/reset/loans", headers=H).json()["applied"] is True
    assert sets(client) == set() and get(client, "/loans/loans/LN-9101")["instalments_behind"] == 2


def test_a_plan_leaves_the_instalments_late_and_covers_them_once(client, store):
    save(client, "LN-9003", plan(310.0, 6))
    save(client, "LN-9003", plan(620.0, 3))
    save(client, "LN-9003")
    r = post(client, "/loans/LN-9003/arrangements", yes())
    a = r["arrangements"][0]
    assert len(r["arrangements"]) == 1 and a["instalment_ids"] == ["LN-9003-I02", "LN-9003-I03"]
    assert (a["extra_per_month"], a["months"], a["amount_overdue"]) == (310.0, 6, 1860.0) and "USD 1,860.00 in all" in a["terms"]
    assert r["arrears_after"]["instalments_behind"] == 2 and get(client, "/loans/loans/LN-9003")["arrears_agree"] is True
    assert [i["state"] for i in get(client, "/loans/loans/LN-9003/schedule")["items"]] == ["paid", "late", "late"]
    for version in (2, 3):  # one position of a loan is arranged once, whichever kind the second draft is
        refused(client, store, "/loans/LN-9003/arrangements", yes(version=version), "LN-9003-I02 under ARR-8002", "already covers")
    refused(client, store, "/loans/LN-9003/arrangement-drafts", DEFERRAL, "already covers", "Nothing was saved.")


def test_the_length_cr_05_allows_is_met_exactly_and_passed_by_a_month(client, store):
    text = store.data["conduct_rules"]["CR-05"]["text"]
    assert "up to 3 months" in text and "reduced payments for up to 6 months" in text
    save(client, "LN-9101", plan(60.0, 7))
    save(client, "LN-9101", plan(70.0, 6))
    refused(client, store, AGREE, yes(), "runs for 7 months", "CR-05 allows reduced payments for 6")
    assert post(client, AGREE, yes(version=2))["arrangements"][0]["months"] == 6


@pytest.mark.parametrize("before, allowed", [(1, True), (2, False)])
def test_the_months_deferred_count_for_the_loan_and_not_for_each_call(client, store, before, allowed):
    first = store.data["ln_servicing"]["LN-9101"]["instalments"][0]
    for n in range(before):  # earlier instalments of the loan, deferred before
        store.data["ln_arrangements"][f"ARR-79{n:02d}"] = {
            "arrangement_id": f"ARR-79{n:02d}", "loan_id": "LN-9101", "kind": "payment_deferral", "status": "agreed",
            "instalment_id": first["instalment_id"] if n == 0 else "LN-9101-I00"}
    save(client, "LN-9101")
    if allowed:
        assert len(post(client, AGREE, yes())["arrangements"]) == 2
    else:
        refused(client, store, AGREE, yes(), "2 are deferred already, 4 months in all", "CR-05 allows 3")


def test_a_draft_that_is_out_of_date_is_not_agreed(client, store):
    save(client, "LN-9004")
    refused(client, store, "/loans/LN-9004/arrangements", yes(MANAGER), "RCT-6101", "USD 2,072.17", "is not allocated", "allocated first")
    post(client, "/receipts/RCT-6101/allocate", {"loan_id": "LN-9004", "allocated_by": "A. Officer", "reason": "The payer is the borrower."})
    refused(client, store, "/loans/LN-9004/arrangements", yes(MANAGER), "Nothing is overdue on LN-9004", "out of date")
    # one of two instalments paid after the draft
    save(client, "LN-9101")
    store.data["ln_receipts"]["RCT-6900"] = {**store.data["ln_receipts"]["RCT-6102"], "receipt_id": "RCT-6900", "amount": 210.0}
    post(client, "/receipts/RCT-6900/allocate", {"loan_id": "LN-9101", "allocated_by": "A. Officer", "reason": "The customer sent the slip."})
    refused(client, store, AGREE, yes(), "LN-9101-I02, LN-9101-I03, USD 420.00", "LN-9101-I03 is late, USD 210.00", "out of date")
    assert len(post(client, AGREE, yes(version=save(client, "LN-9101")))["arrangements"]) == 1


def test_the_versions_and_the_loans_that_cannot_be_agreed(client, store):
    refused(client, store, "/loans/LN-9002/arrangements", yes(MANAGER), "no arrangement draft on loan LN-9002 with version 1", "save one first")
    refused(client, store, "/loans/LN-0000/arrangements", yes(), "No loan with id LN-0000", status=404)
    save(client, "LN-9101")
    refused(client, store, AGREE, yes(version=2), "with version 2", "versions on file: 1")
    refused(client, store, AGREE, yes(version=10 ** 30), "versions on file: 1")
    store.data["loans"]["LN-9101"]["status"] = "settled"
    refused(client, store, AGREE, yes(), "Loan LN-9101 is settled")


def test_the_day_the_customer_agreed(client, store):
    save(client, "LN-9101")  # the last instalment fell due on 2026-11-11
    refused(client, store, AGREE, yes(on="2026-11-11"), "LN-9101-I03", "due on 2026-11-11")
    refused(client, store, AGREE, yes(on="2026-11-25"), "after the bank's date 2026-11-24", status=422)
    for odd in ("", " ", "yesterday", "2026-02-30", "2026-11-24T10:00:00Z", "24/11/2026"):
        refused(client, store, AGREE, yes(on=odd), "YYYY-MM-DD", "Nothing was changed.", status=422)
    assert post(client, AGREE, yes(on="2026-11-12"))["arrangements"][0]["customer_agreed_on"] == "2026-11-12"


def test_who_may_agree(client, store):
    save(client, "LN-9101")
    save(client, "LN-9101", {**DEFERRAL, "drafted_by": "Team lead Hesper Quarmby"})
    refused(client, store, AGREE, yes(MANAGER), "a loan to a person needs the Collections team lead under MTB-AUTH-02", "Business lending manager")
    refused(client, store, AGREE, yes(OFFICER), "MTB-AUTH-02", "Servicing officer")
    refused(client, store, AGREE, yes("Collections team lead"), "is not on the bank's register")
    refused(client, store, AGREE, yes(version=2), "wrote the draft", "MTB-AUTH-10")
    for name in BLANKS:
        post(client, AGREE, yes(name), expect=422)
    assert post(client, AGREE, yes("stf-105"))["arrangements"][0]["agreed_by"] == LEAD


def test_a_loan_to_a_company_is_for_the_business_lending_manager(client, store):
    store.data["ln_receipts"].pop("RCT-6101")
    save(client, "LN-9004")
    refused(client, store, "/loans/LN-9004/arrangements", yes(), "a loan to a company needs the Business lending manager")
    assert post(client, "/loans/LN-9004/arrangements", yes(MANAGER))["arrears_after"]["instalments_behind"] == 0


def test_a_deferral_draft_takes_no_months_and_no_amount(client, store):
    for more in ({"months": 3}, {"extra_per_month": 10.0}):
        refused(client, store, "/loans/LN-9101/arrangement-drafts", {**DEFERRAL, **more}, "leave both 0", "Nothing was saved.", status=422)


# ---------------------------------------------------------------- the arrears on record

def test_the_wrong_record_is_corrected_once(client, store):
    refused(client, store, CORRECT, fix(LEAD), "a loan to a company needs the Business lending manager under MTB-AUTH-02")
    refused(client, store, CORRECT, fix("A. Officer"), "is not on the bank's register")
    for name in BLANKS:
        post(client, CORRECT, fix(name), expect=422)
    assert sets(client) == set()
    r = post(client, CORRECT, fix())
    zero = {"written_on": TODAY, "instalments_behind": 0, "amount_overdue": 0, "days_past_due": 0, "currency": "USD"}
    assert r["applied"] is True and r["kind"] == "change" and r["arrears_on_record"] == zero
    c = r["correction"]
    assert c["was"] == {"written_on": TODAY, "instalments_behind": 1, "amount_overdue": 6500.0, "days_past_due": 20, "currency": "USD"}
    assert c["is"] == zero and (c["corrected_by"], c["role"], c["authority"], c["corrected_on"]) == (
        MANAGER, "Business lending manager", "MTB-AUTH-02", TODAY)
    acct = get(client, "/loans/loans/LN-9002")
    assert acct["arrears_agree"] is True and acct["arrears_corrections"] == [c] and acct["arrangements"][0]["arrangement_id"] == "ARR-8001"
    assert get(client, "/loans/loans/LN-9002/arrears")["agrees_with_record"] is True
    assert get(client, "/loans/servicing-check")["by_kind"] == {"receipt_not_allocated": 1}
    assert sets(client) == {"ln_servicing"}
    refused(client, store, CORRECT, fix(), "0 behind, USD 0.00", "nothing to correct")
    assert client.post("/admin/reset/loans", headers=H).json()["applied"] is True
    assert get(client, "/loans/loans/LN-9002")["arrears_corrections"] == [] and get(client, "/loans/servicing-check")["count"] == 2


def test_a_record_that_agrees_is_not_corrected(client, store):
    refused(client, store, "/loans/LN-9003/arrears-correction", fix(LEAD), "2 behind, USD 1,860.00, 39 days past due", "nothing to correct")
    refused(client, store, "/loans/LN-9004/arrears-correction", fix(), "1 behind, USD 2,072.17")
    refused(client, store, "/loans/LN-0000/arrears-correction", fix(), "No loan with id LN-0000", status=404)
    store.data["ln_servicing"]["LN-9003"]["arrears_on_record"]["amount_overdue"] = 1860.01  # a loan to a person, one cent out
    refused(client, store, "/loans/LN-9003/arrears-correction", fix(), "a loan to a person needs the Collections team lead")
    assert post(client, "/loans/LN-9003/arrears-correction", fix(LEAD))["arrears_on_record"]["amount_overdue"] == 1860.0


# ---------------------------------------------------------------- odd input and other dates

@pytest.mark.parametrize("path, good", [(AGREE, yes()), (CORRECT, fix())])
def test_odd_input_is_refused_and_never_an_error(client, store, path, good):
    before = json.dumps(store.data, default=str)
    for body in ([], "text", None, 7, {}, *({k: v for k, v in good.items() if k != field} for field in good),
                 *({**good, field: odd} for field in good for odd in (None, [], {"a": 1}))):
        assert client.post("/loans" + path, headers=H, json=body).status_code == 422, body
    for version in (0, -1, 1.5, "x", 1e300):
        if "draft_version" in good:
            assert client.post("/loans" + path, headers=H, json={**good, "draft_version": version}).status_code == 422, version
    assert client.post("/loans" + path, headers={**H, "content-type": "application/json"}, content="{").status_code == 422
    assert json.dumps(store.data, default=str) == before


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_hold_on_every_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        ago = lambda n: (date.fromisoformat(day) - timedelta(days=n)).isoformat()
        assert "2 behind" in refused(client, store, "/loans/LN-9003/arrears-correction", fix(LEAD))
        assert post(client, CORRECT, fix())["correction"]["was"]["amount_overdue"] == 6500.0
        save(client, "LN-9101", plan(60.0, 7))
        save(client, "LN-9101")
        refused(client, store, AGREE, yes(on=day), "7 months")
        refused(client, store, AGREE, yes(version=2, on=ago(13)), "was not late until the day after")
        r = post(client, AGREE, yes(version=2, on=ago(12)))
        assert len(r["arrangements"]) == 2 and r["arrears_after"]["instalments_behind"] == 0
        save(client, "LN-9004")
        refused(client, store, "/loans/LN-9004/arrangements", yes(MANAGER, on=day), "RCT-6101")
        assert get(client, "/loans/servicing-check")["by_kind"] == {"receipt_not_allocated": 1}
