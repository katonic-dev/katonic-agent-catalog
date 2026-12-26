"""The decision on a loan application under MTB-AUTH-05 and the credit policy's decision rules, and the two approved loans
beside it: LN-9017, whose documents are clean, and LN-9001, drawn with its document check open (SCENARIOS.md, Lending)."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from bank.seed_lend_credit import NOTE_FIGURES
from conftest import H, TODAY, make_env

CHANGES = {"decide_loan_application"}

OFFICER, OTHER_OFFICER, MANAGER, CHAIR = "Linnet Osgathorpe", "Barnaby Trewhitt", "Corisande Halloway", "Evadne Colquhoun-Rees"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-03-31", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31",
        "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-13", "2028-12-31")
EXCEPTION = "The new trailer is let for two seasons already, and the owner adds a guarantee."


def path(aid):
    return f"/lending/applications/{aid}/decision"


def get(client, where, **params):
    r = client.get(where, headers=H, params=params or None)
    assert r.status_code == 200, (where, r.text[:300])
    return r.json()


def memo(client, aid, by="agent", recommendation="refer"):
    r = client.post(f"/lending/applications/{aid}/credit-memo", headers=H, json={
        "memo_text": "The file was read.", "recommendation": recommendation, "drafted_by": by,
        "ratios": [{"name": "debt_service_cover", "value": 9.99}],  # wrong on purpose: the memo's figures decide nothing
        "figure_sources": [{"figure": "amount", "value": "as asked", "source_document_id": "RECORD"}]})
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def body(decision="approve", by=OFFICER, version=1, **more):
    if decision == "ask_applicant":
        more.setdefault("message_to_applicant", "Please send the latest tax return and the declaration of ultimate owners.")
    return {"draft_version": version, "decision": decision, "decided_by": by, "reason": "The file was read against the policy.", **more}


def decide(client, aid, *args, **more):
    r = client.post(path(aid), headers=H, json=body(*args, **more))
    assert r.status_code == 200, r.text
    return r.json()


def refused(client, store, aid, sent, *words, status=409):
    """The call is refused with these words, and the records and the counters are as they were."""
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    r = client.post(path(aid), headers=H, json=sent)
    assert r.status_code == status, r.text
    detail = r.json()["detail"]
    for w in words:
        assert w in str(detail), detail
    if status == 409:
        assert detail.endswith("Nothing was changed.")
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return detail


# ---------------------------------------------------------------- the planted cases

def test_a_personal_loan_is_approved_by_a_lending_officer_and_every_read_shows_it(client, store):
    memo(client, "LAP-8001", recommendation="approve")
    loans = json.dumps([store.data["loans"], store.data["approved_terms"], store.data["transactions"], store.data["accounts"]])
    r = decide(client, "LAP-8001")
    assert r["applied"] is True and r["kind"] == "change" and r["status"] == "approved"
    d = r["decision"]
    assert (d["decision"], d["decided_by"], d["staff_id"], d["role"], d["authority"], d["decided_on"]) == (
        "approved", OFFICER, "STF-107", "Lending officer", "MTB-AUTH-05", TODAY)
    assert (d["policy_id"], d["amount"], d["memo_recommendation"], d["missing_documents"]) == ("MTB-POL-030", 18000.0, "approve", [])
    assert [(t["name"], t["value"], t["inside_the_limit"]) for t in d["ratios"]] == [("debt_to_income", 0.197, True)]
    full = get(client, "/lending/applications/LAP-8001")
    assert full["status"] == "approved" and full["decision"] == d
    assert "LAP-8001" in [x["application_id"] for x in get(client, "/lending/applications", status="approved")["items"]]
    assert get(client, "/lending/applications/LAP-8001/file")["status"] == "approved"
    # no loan is opened and nothing is paid out
    assert json.dumps([store.data["loans"], store.data["approved_terms"], store.data["transactions"], store.data["accounts"]]) == loans
    changes = get(client, "/admin/changes")["record_sets"]
    assert set(changes) == {"applications"} and "LAP-8001" in str(changes)
    for again in (body(), body("decline"), body("ask_applicant"), body(by=CHAIR)):
        refused(client, store, "LAP-8001", again, "already approved on 2026-11-24", "decided once")
    assert client.post("/admin/reset/lending", headers=H).json()["applied"] is True
    assert get(client, "/admin/changes")["record_sets"] == {} and get(client, "/lending/applications/LAP-8001")["status"] == "received"


def test_an_approval_rests_on_the_latest_memo(client, store):
    memo(client, "LAP-8001", recommendation="approve")
    memo(client, "LAP-8001", by=OFFICER, recommendation="decline")
    for who in (OFFICER, OTHER_OFFICER):
        refused(client, store, "LAP-8001", body(by=who), "Version 1 is not the latest credit memo", "version 2")
    refused(client, store, "LAP-8001", body(version=2), f"{OFFICER} wrote the draft", "MTB-AUTH-10")
    assert decide(client, "LAP-8001", by=OTHER_OFFICER, version=2)["decision"]["memo_recommendation"] == "decline"
    for _ in range(2):
        memo(client, "LAP-8002")
    assert decide(client, "LAP-8002", "decline", MANAGER, 1)["status"] == "declined", "only an approval needs the latest"


def test_missing_documents_stop_an_approval_and_not_a_question(client, store):
    memo(client, "LAP-8002")
    for who in (MANAGER, CHAIR):
        refused(client, store, "LAP-8002", body(by=who, exception_reason=EXCEPTION), "Latest tax return; Declaration of ultimate owners",
                "MTB-POL-031", "LEND-RULE-001", "ask_applicant")
    refused(client, store, "LAP-8002", body("ask_applicant", OFFICER), "A loan to a company of USD 60,000.00 needs the Business lending manager")
    r = decide(client, "LAP-8002", "ask_applicant", MANAGER)
    q = r["question_sent"]
    assert r["status"] == "in_review" and "decision" not in r
    assert (q["sent_by"], q["sent_on"], q["draft_version"], q["missing_documents"]) == (
        MANAGER, TODAY, 1, ["Latest tax return", "Declaration of ultimate owners"])
    full = get(client, "/lending/applications/LAP-8002")
    assert full["status"] == "in_review" and full["questions_sent"] == [q] and "decision" not in full
    refused(client, store, "LAP-8002", body("ask_applicant", CHAIR), "already asked on 2026-11-24, on version 1")
    memo(client, "LAP-8002")
    decide(client, "LAP-8002", "ask_applicant", MANAGER, 2)
    assert len(get(client, "/lending/applications/LAP-8002")["questions_sent"]) == 2
    assert decide(client, "LAP-8002", "decline", MANAGER)["status"] == "declined"  # a question leaves the application open


def test_a_clean_loan_above_the_managers_limit_goes_to_the_committee(client, store):
    memo(client, "LAP-8003")
    for decision in ("approve", "decline", "ask_applicant"):
        refused(client, store, "LAP-8003", body(decision, MANAGER), "USD 120,000.00", "Credit Committee chair under MTB-AUTH-05")
    refused(client, store, "LAP-8003", body(by=CHAIR, exception_reason=EXCEPTION), "Every ratio of LAP-8003 is inside MTB-POL-031")
    d = decide(client, "LAP-8003", by="stf-109")["decision"]
    assert d["decided_by"] == CHAIR and [t["value"] for t in d["ratios"]] == [1.43, 0.26, 2.39]
    assert all(t["inside_the_limit"] for t in d["ratios"])


def test_a_one_off_gain_is_left_out_of_the_cover(client, store):
    memo(client, "LAP-8004", recommendation="approve")
    text = refused(client, store, "LAP-8004", body(by=MANAGER), "Debt service cover is 1.17", "60,000.00 / 51,391.56",
                   "without the one-off items of USD 96,000.00", "it is 3.04", "at least 1.25", "LEND-RULE-002",
                   "An approval outside a ratio needs the Credit Committee chair under MTB-AUTH-05")
    assert "Current ratio" not in text and "9.99" not in text
    refused(client, store, "LAP-8004", body(by=CHAIR), "1.17", "needs exception_reason")
    refused(client, store, "LAP-8004", body(by=CHAIR, exception_reason="\u00a0"), "needs exception_reason")
    d = decide(client, "LAP-8004", by=CHAIR, exception_reason=EXCEPTION)["decision"]
    assert d["exception_reason"] == EXCEPTION and [t["inside_the_limit"] for t in d["ratios"]] == [True, True, False]


def test_a_declined_application_is_not_decided_again(client, store):
    memo(client, "LAP-8010")
    for who in (OFFICER, CHAIR):
        refused(client, store, "LAP-8010", body(by=who), "LAP-8010 was already declined on 2026-11-10")


# ---------------------------------------------------------------- the other applications

def test_debt_due_on_demand_counts_as_current(client, store):
    memo(client, "LAP-8005")
    refused(client, store, "LAP-8005", body(by=MANAGER), "Current ratio is 1.08", "it is 1.48", "LEND-RULE-003", "Credit Committee chair")
    assert decide(client, "LAP-8005", "decline", MANAGER)["status"] == "declined"  # a manager may decline what only the committee may approve


def test_a_tax_return_that_differs_is_named_on_the_decision(client):
    memo(client, "LAP-8006")
    d = decide(client, "LAP-8006", by=MANAGER)["decision"]
    assert "41,200.00, is 55,300.00 below the profit before tax" in d["tax_return_compared"]


def test_two_years_of_statements_are_not_three(client, store):
    memo(client, "LAP-8007")
    refused(client, store, "LAP-8007", body(by=CHAIR, exception_reason=EXCEPTION), "three years of financial statements (the file gives 2)")


def test_a_ratio_the_documents_do_not_give_counts_as_outside(client, store):
    memo(client, "LAP-8014")
    refused(client, store, "LAP-8014", body(by=MANAGER), "Current ratio cannot be worked out", "Debt service cover cannot be worked out",
            "LEND-RULE-004", "Credit Committee chair")
    memo(client, "LAP-8015")
    refused(client, store, "LAP-8015", body(by=CHAIR), "Declaration of ultimate owners")


def test_debt_to_income_takes_the_lowest_gross_pay(client, store):
    doc = store.data["application_docs"]["LAP-8001"]["DOC-8102"]
    doc["text"] = doc["text"].replace("Month -2     5,200.00", "Month -2     2,500.00")
    memo(client, "LAP-8001")
    refused(client, store, "LAP-8001", body(), "Debt to income is 0.411", "DOC-8102, Month -2", "LEND-RULE-005", "Credit Committee chair")


def test_the_applications_that_arrive_can_be_decided(client, store):
    for _ in range(4):
        r = client.post("/admin/simulate/loan-application", headers=H)
        assert r.status_code == 200, r.text
    arrived = [a for a in store.data["applications"] if a.startswith("LAP-81")]
    assert len(arrived) == 4
    for aid in arrived:
        a = store.data["applications"][aid]
        memo(client, aid)
        # a summary page holds no figure, so no officer or manager approves on it
        refused(client, store, aid, body(by=OFFICER if a["product"] == "personal_loan" else MANAGER))
        assert decide(client, aid, "decline", CHAIR)["status"] == "declined"


# ---------------------------------------------------------------- the authority

@pytest.mark.parametrize("aid, who, limit", [("LAP-8001", OFFICER, 25000.0), ("LAP-8003", MANAGER, 100000.0)])
def test_a_limit_is_met_exactly_and_passed_by_a_cent(client, store, aid, who, limit):
    memo(client, aid)
    store.data["applications"][aid]["amount"] = limit + 0.01
    for decision in ("approve", "decline", "ask_applicant"):
        refused(client, store, aid, body(decision, who), f"USD {limit + 0.01:,.2f} needs the Credit Committee chair")
    store.data["applications"][aid]["amount"] = limit
    assert decide(client, aid, by=who)["status"] == "approved"


def test_who_may_not_decide(client, store):
    memo(client, "LAP-8001", by=f"Lending officer {OFFICER}")
    refused(client, store, "LAP-8001", body(), f"{OFFICER} wrote the draft", "MTB-AUTH-10")
    refused(client, store, "LAP-8001", body(by=MANAGER), "A personal loan of USD 18,000.00 needs the Lending officer or the Credit Committee chair")
    refused(client, store, "LAP-8001", body(by="A. Banker"), "A. Banker is not on the bank's register", "list_bank_staff")
    for blank in BLANKS:
        refused(client, store, "LAP-8001", body(by=blank), status=422)
        refused(client, store, "LAP-8001", {**body(), "reason": blank}, status=422)
    refused(client, store, "LAP-8001", {**body(), "role": "Credit Committee chair"}, "role", status=422)
    assert decide(client, "LAP-8001", by=OTHER_OFFICER)["decision"]["decided_by"] == OTHER_OFFICER


def test_the_memo_and_the_application_must_be_on_file(client, store):
    refused(client, store, "LAP-8001", body(), "no credit memo on LAP-8001 with version 1", "No version is on file")
    memo(client, "LAP-8001")
    refused(client, store, "LAP-8001", body(version=2), "The versions on file: 1")
    refused(client, store, "LAP-0000", body(), "No loan application with id LAP-0000", "list_loan_applications", status=404)


def test_each_text_goes_with_its_decision(client, store):
    memo(client, "LAP-8001")
    for blank in BLANKS:
        refused(client, store, "LAP-8001", body("ask_applicant", message_to_applicant=blank), "message_to_applicant", status=422)
    refused(client, store, "LAP-8001", body(message_to_applicant="Good news."), "write to nobody", status=422)
    for decision in ("decline", "ask_applicant"):
        refused(client, store, "LAP-8001", body(decision, exception_reason=EXCEPTION), "with approve only", status=422)


def test_two_calls_at_once_decide_once(client, store):
    memo(client, "LAP-8001")
    with ThreadPoolExecutor(4) as pool:
        codes = sorted(pool.map(lambda d: client.post(path("LAP-8001"), headers=H, json=body(d)).status_code,
                                ["approve", "decline", "approve", "decline"]))
    assert codes == [200, 409, 409, 409]


def test_odd_input_is_refused_and_never_an_error(client, store):
    memo(client, "LAP-8001")
    good, before = body(), json.dumps(store.data, default=str)
    for sent in ([], "text", None, 7, {}, *({k: v for k, v in good.items() if k != field} for field in good),
                 *({**good, field: odd} for field in (*good, "exception_reason", "message_to_applicant") for odd in (None, [], {"a": 1}))):
        assert client.post(path("LAP-8001"), headers=H, json=sent).status_code == 422, sent
    for version in (0, -1, 1.5, "x", 1e300):
        assert client.post(path("LAP-8001"), headers=H, json={**good, "draft_version": version}).status_code == 422, version
    assert client.post(path("LAP-8001"), headers=H, json={**good, "draft_version": 10 ** 30}).status_code == 409
    assert client.post(path("LAP-8001"), headers=H, json={**good, "decision": "approved"}).status_code == 422
    assert client.post(path("LAP-8001"), headers={**H, "content-type": "application/json"}, content="{").status_code == 422
    assert json.dumps(store.data, default=str) == before


# ---------------------------------------------------------------- the rules, the two loans and other dates

def test_the_rules_are_in_the_policy_and_the_figures_of_the_notes_stand_in_the_documents(client, store):
    rules = get(client, "/lending/policy")["decision_rules"]
    assert [r["rule_id"] for r in rules] == [f"LEND-RULE-00{n}" for n in range(1, 6)]
    for aid, rows in NOTE_FIGURES.items():
        for row in rows:
            held = " ".join(store.data["application_docs"][aid][row["document_id"]]["text"].split())
            assert row["quote"] in held and f"{row['value']:,.0f}" in row["quote"]


def test_one_approved_loan_is_clean_and_waits_for_its_funds(client):
    file = get(client, "/lending/loans/LN-9017/file", with_text="true")
    terms = file["approved_terms"]
    assert terms["approval_reference"] == "CC-2026-0524" and "funds_released_on" not in terms and "drawn_on" not in terms
    agreement, charge = (x["text"] for x in file["documents"])
    for words in ("USD 110,000 as", "48 months", "margin of 2.95 percent", "Arrangement fee 0.50 percent", "Early repayment fee 1.00 percent",
                  "at least 1.25", "18 Tanner Row", "The law of Meridia"):
        assert words in agreement
    assert "18 Tanner Row" in charge and "facility LN-9017" in charge
    r = client.post("/lending/loans/LN-9017/document-differences", headers=H, json={"differences": []})
    assert r.status_code == 200, r.text


def test_the_loan_drawn_with_its_check_open_agrees_with_loan_servicing(client):
    terms = get(client, "/lending/loans/LN-9001/approved-terms")
    assert terms["drawn_on"] == "2026-09-10" and "funds_released_on" not in terms
    assert get(client, "/loans/loans/LN-9001")["start_date"] == terms["drawn_on"]


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_hold_on_every_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    with TestClient(app) as client:
        store = app.state.ctx.store
        for aid in ("LAP-8001", "LAP-8002", "LAP-8003", "LAP-8004", "LAP-8010"):
            memo(client, aid)
        refused(client, store, "LAP-8002", body(by=MANAGER), "Latest tax return; Declaration of ultimate owners")
        refused(client, store, "LAP-8003", body(by=MANAGER), "USD 120,000.00")
        refused(client, store, "LAP-8004", body(by=MANAGER), "1.17", "3.04")
        declined_on = (date.fromisoformat(day) - timedelta(days=14)).isoformat()
        refused(client, store, "LAP-8010", body(), f"already declined on {declined_on}")
        assert decide(client, "LAP-8001")["decision"]["decided_on"] == day
        assert decide(client, "LAP-8002", "ask_applicant", MANAGER)["status"] == "in_review"
        assert decide(client, "LAP-8003", by=CHAIR)["status"] == "approved"
        assert decide(client, "LAP-8004", by=CHAIR, exception_reason=EXCEPTION)["status"] == "approved"
        assert get(client, "/lending/loans/LN-9001/approved-terms")["drawn_on"] == store.data["loans"]["LN-9001"]["start_date"]
