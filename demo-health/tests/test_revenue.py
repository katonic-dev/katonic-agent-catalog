"""The revenue system: prior authorisation with the payers' rules, claim denials with the payers' tables, coding queries with
the code table, and patient bills with the billing rules and the letter sent. Every right answer of
scenarios/revenue.md proved against the service, every refusal, the limits, reset and the four arrivals."""
import copy
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from health_demo.app import create_app
from health_demo.seed import build_all
from conftest import H, TODAY, make_env

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
PR = [f"PR-{n}" for n in range(1, 10)]
PA_CASES = ["PA-8101", "PA-8102", "PA-8103", "PA-8104", "PA-8105", "PA-8106", "PA-8199"]
CLM_CASES = ["CLM-8201", "CLM-8202", "CLM-8203", "CLM-8204", "CLM-8205", "CLM-8299"]
CQ_CASES = ["CQ-8401", "CQ-8402", "CQ-8403", "CQ-8404", "CQ-8405", "CQ-8499"]
BIL_CASES = ["BIL-8501", "BIL-8502", "BIL-8503", "BIL-8504", "BIL-8505", "BIL-8599"]
ALL_OPS = {"get_payer_rules", "get_payer_tables", "get_code_table_and_coding_rules", "get_billing_rules", "list_coverage",
           "get_coverage", "list_authorisation_requests", "get_prior_authorisation", "get_authorisation_check",
           "list_authorisation_checks", "save_authorisation_check", "list_claims", "get_claim", "get_claim_response",
           "get_denial_review_case", "list_denial_reviews", "save_denial_review", "list_coding_queries", "get_coding_query",
           "get_coding_query_case", "list_coding_query_reviews", "save_coding_query_review", "list_bills", "get_bill",
           "get_bill_explanation_case", "list_patient_letters", "save_patient_letter", "send_patient_letter",
           "list_letters_sent", "get_letter", "send_authorisation_request", "decide_claim_denial", "correct_patient_bill"}
CHANGES = {"send_patient_letter", "send_authorisation_request", "decide_claim_denial", "correct_patient_bill"}
DRAFTS = {"save_authorisation_check", "save_denial_review", "save_coding_query_review", "save_patient_letter"}


def get(client, path, status=200):
    r = client.get(f"/revenue{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/revenue{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def check(client, pid):
    return get(client, f"/authorisation-requests/{pid}/check")["added_by_the_organisation"]


def pr(client, pid):
    return {m["rule"]: m for m in check(client, pid)["rule_measures"]}


def denial(client, cid):
    return get(client, f"/claims/{cid}/denial-review")["added_by_the_organisation"]


def items(answer, key):
    return {m.get("item") or m["rule"]: m for m in answer[key]}


def coding(client, qid):
    return get(client, f"/coding-queries/{qid}/review")["added_by_the_organisation"]


def bill(client, bid):
    return get(client, f"/bills/{bid}/explanation")["added_by_the_organisation"]


def rows(mark="met", **extra):
    return [{"check": "coverage", "what_the_records_show": "Active.", "rule": "PR-1", "source": "COV-8001", "mark": mark, **extra}]


# ------------------------------------------------------------------ rules, coverage, the plain reads
def test_the_operations_and_their_summaries(client):
    doc = client.get("/revenue/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | CHANGES
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS) and all(ops[n][1].endswith("(change)") for n in CHANGES)


def test_the_rules_and_tables(client):
    b = get(client, "/payer-rules")
    assert [r["id"] for r in b["items"]] == PR
    table = {r["procedure_code"]: r for r in b["authorisation_table"]}
    assert table["HX-PS610"]["ORG-502"] == "no entry" and table["HX-PM330"]["ORG-502"] == "not needed"
    limits = {r["procedure_code"]: r for r in b["unit_limits"]}
    assert (limits["HX-PT105"]["ORG-501"], limits["HX-PT105"]["ORG-502"], limits["HX-PT105"]["ORG-503"]) == (10, 12, 8)
    t = get(client, "/payer-tables")
    assert t["count"] == 12 and [r["id"] for r in t["denial_rules"]] == [f"DN-{n}" for n in range(1, 8)]
    assert t["filing_limits"]["ORG-501"] == {"limit": 20, "kind_of_day": "working days"}
    c = get(client, "/coding-rules")
    codes = {x["code"]: x for x in c["items"]}
    assert codes["HX-DF620"]["documentation_required"] is None and [r["id"] for r in c["coding_rules"]] == [f"CO-{n}" for n in range(1, 7)]
    assert [r["id"] for r in get(client, "/billing-rules")["items"]] == [f"BL-{n}" for n in range(1, 8)]


def test_coverage_on_its_last_day_and_a_reply_that_differs(client):
    c = get(client, "/coverage/COV-8002?on=2026-12-14")["added_by_the_organisation"]
    assert c["active_on"]["active"] is True and c["window_written_out"].endswith("last day 14 Dec 2026")
    assert get(client, "/coverage/COV-8002?on=2026-12-15")["added_by_the_organisation"]["active_on"]["active"] is False
    e = get(client, "/coverage/cov-8014")["added_by_the_organisation"]
    assert e["differ_sentence"] == "the coverage record and the payer's eligibility reply differ"
    assert e["replies_written_out"][0]["last_day"] == "31 Oct 2026"
    assert get(client, "/coverage/COV-8099", 404)["detail"].startswith("No coverage record with id COV-8099.")
    assert get(client, "/coverage?patient_id=PAT-1151")["count"] == 1


def test_the_date_of_a_coverage_is_read_as_a_day_or_refused(client):
    for on in ("2026-11-01", "20261101", "1 Nov 2026", " 2026-11-01", "2026-11-01T10:00"):
        a = get(client, f"/coverage/COV-8002?on={on}")["added_by_the_organisation"]["active_on"]
        assert a == {"date": "2026-11-01", "written_out": "1 Nov 2026", "active": True}, on
    for on in ("yesterday", "2026-99-99", "2026-11-31", "NaN", "0", "-1", "  ", "1 Nov 99999999999"):
        b = get(client, f"/coverage/COV-8001?on={on}", 422)
        assert b["detail"] == f"{on} is not a date. Write it as 1 Nov 2026 or 2026-11-01. Nothing else was looked up."


def test_the_plain_reads_answer_with_the_id_and_hold_nothing_worked_out(client):
    r = get(client, "/authorisation-requests/pa-8101")
    assert r["id"] == "PA-8101" and r["drafts_on_file"] == {"authorisation_checks": 0} and "added_by_the_organisation" not in r
    assert get(client, "/claims/CLM-8201")["drafts_on_file"] == {"denial_reviews": 0}
    assert get(client, "/claim-responses/CRS-8305")["lines"][0]["payer_words"] is None
    assert get(client, "/coding-queries/CQ-8401")["drafts_on_file"] == {"coding_query_reviews": 0}
    assert get(client, "/bills/BIL-8501")["drafts_on_file"] == {"patient_letters": 0}


def test_lists_and_a_search_that_matches_any_word(client):
    every = get(client, "/authorisation-requests")
    assert every["count"] == 11 and all("check_drafts" not in r for r in every["items"])
    assert [r["id"] for r in get(client, "/authorisation-requests?q=colonoscopy zebra sleep")["items"]] == ["PA-8105", "PA-8106"]
    assert [r["id"] for r in get(client, "/authorisation-requests?status=pended")["items"]] == ["PA-8102"]
    none = get(client, "/authorisation-requests?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The revenue system holds no prior "
                                                       "authorisation request that matches.")
    assert get(client, "/claims")["count"] == 16
    assert [c["id"] for c in get(client, "/claims?patient_id=PAT-1158")["items"]] == ["CLM-8203", "CLM-8213", "CLM-8215"]
    assert [c["id"] for c in get(client, "/claims?status=queued")["items"]] == ["CLM-8214"]
    assert get(client, "/coding-queries")["count"] == 6
    assert [q["id"] for q in get(client, "/coding-queries?with_answer=true")["items"]] == ["CQ-8402", "CQ-8404"]
    assert get(client, "/bills")["count"] == 7 and get(client, "/letters")["count"] == 2


def test_records_not_held_are_404s_that_write_out_the_id(client):
    for path, start in (("/authorisation-requests/PA-8199/check", "No prior authorisation request with id PA-8199."),
                        ("/claims/CLM-8299/denial-review", "No claim with id CLM-8299."),
                        ("/coding-queries/CQ-8499/review", "No coding query with id CQ-8499."),
                        ("/bills/BIL-8599/explanation", "No patient bill with id BIL-8599."),
                        ("/claim-responses/CRS-8399", "No claim response with id CRS-8399."),
                        ("/letters/LTR-8699", "No letter sent with id LTR-8699.")):
        b = get(client, path, 404)
        assert b["detail"].startswith(start) and b["applied"] is False, path
    assert get(client, "/authorisation-requests/PA-8199", 404)["detail"].endswith("Nothing else was looked up and nothing was saved.")
    assert post(client, "/authorisation-requests/PA-8199/checks", {"rows": rows(), "proposal": "back to the clinic for documents"},
                404)["applied"] is False
    assert post(client, "/bills/BIL-8599/letters/send", {"sent_by": "Ilka Warren"}, 404)["applied"] is False


# ------------------------------------------------------------------ prior authorisation
def test_pa_8101_ready_to_send(client):
    a = check(client, "PA-8101")
    assert a["standing_by_rule"] == {"PR-1": "met", "PR-2": "needed", "PR-3": "does not apply", "PR-4": "complete",
                                     "PR-5": "met", "PR-6": "does not apply", "PR-7": "met", "PR-8": "does not apply",
                                     "PR-9": "does not apply"}
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert m["PR-1"]["sentence"].startswith("COV-8001 with Harbourline Health Insurance (ORG-502) is active on 21 Dec 2026")
    assert m["PR-4"]["sentence"] == "4 documents complete: 1 administrative, 2 clinical and 1 from the patient."
    assert [x["state"] for x in a["documents_asked"]] == ["complete"] * 4
    assert (m["PR-7"]["facts"]["units_asked"], m["PR-7"]["facts"]["limit"]) == (1, 1)
    assert a["proposal_the_rules_give"] == "for the authorisation officer, ready to send"


def test_pa_8102_pended_on_the_coverage_last_day_and_exactly_the_limit(client):
    a = check(client, "PA-8102")
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert m["PR-1"]["standing"] == "met" and m["PR-1"]["sentence"].endswith(
        "The planned date is the coverage's last day, and a coverage is active on its last day.")
    assert m["PR-7"]["standing"] == "met" and "exactly the limit" in m["PR-7"]["sentence"]
    assert m["PR-4"]["standing"] == "incomplete" and "lacks the treating physiotherapist's signature" in m["PR-4"]["sentence"]
    assert m["PR-9"]["standing"] == "pended" and m["PR-9"]["facts"]["asked_for"] == "signed physiotherapy assessment needed"
    assert "is not refused" in m["PR-9"]["sentence"] and "26 Nov 2026" in m["PR-9"]["sentence"]
    assert a["proposal_the_rules_give"] == "back to the clinic for documents"
    text = str(a).lower()
    assert "denied" not in text and "deny" not in text


def test_pa_8115_the_day_after_the_coverage_last_day_is_not_active(client):
    m = pr(client, "PA-8115")
    assert m["PR-1"]["standing"] == "not met" and m["PR-1"]["sentence"].startswith(
        "COV-8002 is not active on 15 Dec 2026, the planned date: its last day was 14 Dec 2026, 1 day before.")


def test_pa_8103_satisfied_by_an_earlier_approval(client):
    a = check(client, "PA-8103")
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert a["standing_by_rule"]["PR-3"] == "satisfied" and a["standing_by_rule"]["PR-4"] == "does not apply"
    assert m["PR-6"]["sentence"] == "PA-8113 covers 10 Dec 2026, inside 10 Nov 2026 to 9 Jan 2027."
    assert m["PR-3"]["facts"]["units_left"] == 5 and m["PR-3"]["facts"]["units_asked"] == 4
    assert a["approvals_on_file"][0]["units_left"] == 5
    assert a["proposal_the_rules_give"] == "for the authorisation officer, not needed"


def test_an_approved_request_is_satisfied_by_its_own_approval(client):
    for rid in ("PA-8111", "PA-8112", "PA-8113", "PA-8114"):
        a = check(client, rid)
        s = a["standing_by_rule"]
        assert (s["PR-3"], s["PR-4"], s["PR-6"]) == ("satisfied", "does not apply", "met"), rid
        assert a["proposal_the_rules_give"] == "for the authorisation officer, not needed", rid
        m = {x["rule"]: x for x in a["rule_measures"]}
        assert m["PR-5"]["sentence"] == f"No referral is named on {rid}." and "None" not in str([x["sentence"] for x in m.values()])
        assert [x["id"] for x in a["approvals_on_file"]] == [rid]
    m = {x["rule"]: x for x in check(client, "PA-8111")["rule_measures"]}
    assert m["PR-3"]["sentence"] == ("PA-8111, approved by ORG-501 on 11 Oct 2026 for 1 unit, is this request's own approval. "
                                     "Authorisation is satisfied and no new request is needed.")


def test_pa_8104_self_pay_with_a_flag(client):
    a = check(client, "PA-8104")
    s = a["standing_by_rule"]
    assert s["PR-8"] == "recorded" and s["PR-5"] == "met"
    assert all(s[r] == "does not apply" for r in ("PR-1", "PR-2", "PR-3", "PR-4", "PR-6", "PR-7", "PR-9"))
    flag = items(a, "rule_measures")["PAT-1153 flag"]
    assert flag["standing"] == "recorded" and "a learning disability; a named carer attends appointments" in flag["sentence"]
    assert a["proposal_the_rules_give"] == "for the authorisation officer, not needed"


def test_pa_8105_the_referral_and_the_request_disagree(client):
    a = check(client, "PA-8105")
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert m["PR-5"]["sentence"] == ("REF-6194 gives HX-PE420 gastroscopy; PA-8105 gives HX-PE425 colonoscopy. Both stand; neither "
                                     "is chosen.")
    assert "For HX-PE420 gastroscopy, the code REF-6194 names, ORG-501's rules say needed." in m["PR-2"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the authorisation officer, the records disagree"


def test_pa_8106_the_rules_are_silent(client):
    a = check(client, "PA-8106")
    m = {x["rule"]: x for x in a["rule_measures"]}
    assert m["PR-2"]["standing"] == "rules silent" and ("the payer's rules do not say whether authorisation is needed for this "
                                                        "procedure") in m["PR-2"]["sentence"]
    assert m["PR-4"]["standing"] == "rules silent" and m["PR-1"]["standing"] == "met"
    assert a["proposal_the_rules_give"] == "for the authorisation officer, the rules are silent"


def test_a_check_is_a_draft_and_changes_nothing(client, store):
    before = copy.deepcopy(store.data["rv_authorisation_requests"]["PA-8102"])
    b = post(client, "/authorisation-requests/PA-8102/checks",
             {"rows": rows("Pended"), "proposal": "Proposal: back to the clinic for documents."})
    assert b["kind"] == "draft" and b["draft"]["rows"][0]["mark"] == "pended" and b["draft"]["version"] == 1
    assert {k: v for k, v in store.data["rv_authorisation_requests"]["PA-8102"].items() if k != "check_drafts"} == before
    assert get(client, "/authorisation-requests/PA-8102")["drafts_on_file"] == {"authorisation_checks": 1}
    assert get(client, "/authorisation-requests/PA-8102/checks")["count"] == 1
    post(client, "/authorisation-requests/PA-8102/checks", {"rows": rows("refused"), "proposal": "back to the clinic for documents"}, 422)
    post(client, "/authorisation-requests/PA-8102/checks", {"rows": rows(), "proposal": "send the request"}, 422)
    post(client, "/authorisation-requests/PA-8102/checks", {"rows": [], "proposal": "back to the clinic for documents"}, 422)
    assert get(client, "/authorisation-requests/PA-8102/checks")["count"] == 1


# ------------------------------------------------------------------ claim denials
def test_clm_8201_appeal_and_the_working_day_limit_past_charter_day(client):
    a = denial(client, "CLM-8201")
    m = items(a, "line_measures")
    assert m["line 1 HX-PE420"]["standing"] == "records contradict" and m["line 1 HX-PE420"]["facts"]["step"] == "appeal"
    assert "PA-8111" in m["line 1 HX-PE420"]["sentence"] and "covers 27 Oct 2026 (inside 16 Oct 2026 to 15 Nov 2026)" in \
        m["line 1 HX-PE420"]["sentence"]
    assert m["line 2 HX-PL020"]["standing"] == "paid"
    lim = a["filing_limit"]
    assert (lim["last_date_written_out"], lim["days_left"], lim["passed"]) == ("9 Dec 2026", 7, False)
    assert lim["holidays_not_counted"] == ["Charter Day (16 Nov 2026)"] and m["filing limit"]["standing"] == "in time"
    assert a["proposal_the_rules_give"] == "for the billing officer, appeal"


def test_clm_8202_correct_and_resubmit_and_a_limit_that_ends_today(client):
    a = denial(client, "CLM-8202")
    m = items(a, "line_measures")
    assert m["line 1 HX-PC150"]["facts"]["step"] == "correct and resubmit" and m["line 1 HX-PC150"]["facts"]["amount"] == 3200.0
    assert "the reference is missing from the claim line" in m["line 1 HX-PC150"]["sentence"]
    lim = a["filing_limit"]
    assert (lim["last_date"], lim["days_left"], lim["passed"]) == (TODAY, 0, False) and m["filing limit"]["standing"] == "in time"
    assert "The last date counts" in lim["sentence"]
    assert a["proposal_the_rules_give"] == "for the billing officer, correct and resubmit"


def test_clm_8203_accept_the_adjustment(client):
    a = denial(client, "CLM-8203")
    m = items(a, "line_measures")
    one, two = m["line 1 HX-PS610"], m["line 2 HX-PL020"]
    assert one["standing"] == "records support" and one["facts"]["carried_by"] == "the organisation under the contract"
    assert (one["facts"]["agreed_fee"], one["facts"]["difference_from_the_agreed_fee"], one["facts"]["amount"]) == (720.0, 180.0, 180.0)
    assert "never billed to the patient" in one["sentence"]
    assert two["standing"] == "records support" and "CLM-8213" in two["sentence"] and "CRS-8313" in two["sentence"]
    assert [o["claim_id"] for o in a["other_claims_same_patient_date_and_code"]] == ["CLM-8213"]  # CLM-8215 is another date
    assert (a["filing_limit"]["last_date_written_out"], a["filing_limit"]["days_left"]) == ("28 Dec 2026", 28)
    assert a["proposal_the_rules_give"] == "for the billing officer, accept the adjustment"


def test_clm_8204_the_coverage_record_and_the_reply_disagree(client):
    a = denial(client, "CLM-8204")
    m = items(a, "line_measures")
    assert m["line 1 HX-PM330"]["standing"] == "disagree" and m["line 1 HX-PM330"]["facts"]["carried_by"] == "the patient"
    assert "COV-8014 shows the coverage open on 5 Nov 2026" in m["line 1 HX-PM330"]["sentence"]
    assert "eligibility reply of 4 Nov 2026 gives a last day of 31 Oct 2026" in m["line 1 HX-PM330"]["sentence"]
    assert "a registered disability (hearing loss)" in m["PAT-1159 flag"]["sentence"]
    assert (a["filing_limit"]["last_date_written_out"], a["filing_limit"]["days_left"]) == ("16 Dec 2026", 12)
    assert a["proposal_the_rules_give"] == "for the billing officer, the records disagree"


def test_clm_8205_a_code_not_in_the_table_and_a_limit_passed(client):
    a = denial(client, "CLM-8205")
    m = items(a, "line_measures")
    assert m["line 1 HX-PE425"]["standing"] == "rules silent" and m["line 1 HX-PE425"]["facts"]["track"] == "cannot be told"
    assert "this reason code is not in the payer's table" in m["line 1 HX-PE425"]["sentence"]
    assert "the payer sent no words with it" in m["line 1 HX-PE425"]["sentence"]
    lim = a["filing_limit"]
    assert (lim["last_date_written_out"], lim["days_left"], lim["passed"]) == ("27 Nov 2026", -3, True)
    assert m["filing limit"]["standing"] == "limit passed"
    assert a["proposal_the_rules_give"] == "for the billing officer, the rules are silent"
    assert "chance" in a["note"] and "%" not in str(a)


def test_a_denial_review_is_a_draft(client, store):
    before = copy.deepcopy(store.data["rv_claims"]["CLM-8201"])
    body = {"rows": [{"claim_line": "line 1 HX-PE420", "payers_reason": "MHF-01", "amount": "USD 1,850.00", "track": "administrative",
                      "what_the_records_show": "PA-8111 covers the date.", "mark": "Records contradict"}],
            "proposal": "for the billing officer, appeal"}
    assert post(client, "/claims/CLM-8201/denial-reviews", body)["draft"]["rows"][0]["mark"] == "records contradict"
    assert {k: v for k, v in store.data["rv_claims"]["CLM-8201"].items() if k != "review_drafts"} == before
    assert get(client, "/claims/CLM-8201/denial-reviews")["count"] == 1
    post(client, "/claims/CLM-8201/denial-reviews", {**body, "proposal": "write it off"}, 422)


# ------------------------------------------------------------------ coding queries
def test_cq_8401_open_on_the_7th_working_day_and_raised_on_the_amended_version(client):
    a = coding(client, "CQ-8401")
    m = items(a, "item_measures")
    assert (a["status"], a["working_days_since_raised"], a["overdue"], a["amended_after_the_query"]) == ("open", 7, False, False)
    assert m["overdue"]["standing"] == "not overdue" and "19 Nov 2026" in m["overdue"]["sentence"]
    assert "raised on the amended version itself" in m["overtaken"]["sentence"]
    assert m["code HX-DR110"]["standing"] == "recorded" and "naming the infection" in m["code HX-DR110"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the coding manager, the query is still open"


def test_cq_8402_answered_and_an_automatic_entry_does_not_replace_it(client):
    a = coding(client, "CQ-8402")
    m = items(a, "item_measures")
    assert a["status"] == "answered" and a["answer_of_record"]["by"] == "PRC-294"
    assert "24 Nov 2026" in m["the answer of record"]["sentence"]
    auto = m["entry of 27 Nov 2026"]
    assert auto["standing"] == "recorded" and auto["facts"]["origin"] == "filled automatically by the coding system"
    assert "does not replace the clinician's answer" in auto["sentence"]
    assert a["proposal_the_rules_give"] == "for the coding manager, answered by the clinician"


def test_cq_8403_overtaken_by_an_amended_document(client):
    a = coding(client, "CQ-8403")
    m = items(a, "item_measures")
    assert a["status"] == "overtaken" and m["overtaken"]["standing"] == "overtaken"
    assert "amended on 25 Nov 2026, after the query was raised on 23 Nov 2026" in m["overtaken"]["sentence"]
    assert m["discharge summary version 1"]["standing"] == "preliminary"
    assert "preliminary and supports no code" in m["code HX-DN400"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the coding manager, overtaken by an amended document"


def test_cq_8404_the_answer_of_record_and_a_final_document_disagree(client):
    a = coding(client, "CQ-8404")
    m = items(a, "item_measures")
    assert m["the answer and the documents"]["standing"] == "disagree"
    assert "PRC-292" in a["answer_and_document_differ_sentence"] and "PRC-291" in a["answer_and_document_differ_sentence"]
    assert "the answer is not replaced" in a["answer_and_document_differ_sentence"]
    assert a["proposal_the_rules_give"] == "for the coding manager, the records disagree"


def test_cq_8405_rules_silent_and_cq_8411_overdue_past_charter_day(client):
    a = coding(client, "CQ-8405")
    m = items(a, "item_measures")
    assert m["code HX-DF620"]["standing"] == "rules silent" and \
        "the code table gives no documentation requirement for this code" in m["code HX-DF620"]["sentence"]
    assert (a["working_days_since_raised"], a["overdue"]) == (3, False)
    assert a["proposal_the_rules_give"] == "for the coding manager, the rules are silent"
    b = coding(client, "CQ-8411")
    assert (b["working_days_since_raised"], b["overdue"]) == (10, True)
    assert "Charter Day (16 Nov 2026) is not counted" in items(b, "item_measures")["overdue"]["sentence"]
    assert b["proposal_the_rules_give"] == "for the coding manager, the query is still open"


def test_a_coding_review_is_a_draft_and_names_no_new_code(client, store):
    before = copy.deepcopy(store.data["rv_encounter_coding"])
    body = {"rows": [{"item": "the query", "what_the_records_show": "Open, 7 working days.", "source": "CQ-8401", "mark": "Not overdue"}],
            "proposal": "for the coding manager, the query is still open"}
    assert post(client, "/coding-queries/CQ-8401/reviews", body)["draft"]["rows"][0]["mark"] == "not overdue"
    assert store.data["rv_encounter_coding"] == before
    post(client, "/coding-queries/CQ-8401/reviews", {**body, "proposal": "use HX-DR115"}, 422)
    assert get(client, "/coding-queries/CQ-8401/reviews")["count"] == 1


# ------------------------------------------------------------------ patient bills
def test_bil_8501_balance_instalments_and_due_date(client):
    a = bill(client, "BIL-8501")
    t = a["totals"]
    assert (t["total_owed"], t["payments"], t["balance"]) == (500.0, 100.0, 400.0)
    assert (t["plan"]["count_of_equal"], t["plan"]["each"], t["plan"]["last"]) == (5, 66.67, 66.65)
    assert t["due_date_written_out"] == "25 Dec 2026"
    lines = {x["line"]: x for x in a["lines_worked_out"]}
    assert (lines[1]["owed"], lines[1]["carried_by_the_organisation"], lines[2]["owed"]) == (320.0, 250.0, 180.0)
    m = items(a, "rule_measures")
    assert "\"not covered by the plan\"" in m["the payer's reason"]["sentence"] and "HHI-N4" not in m["the payer's reason"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the billing team leader to approve and send"


def test_bil_8502_a_holding_letter(client):
    a = bill(client, "BIL-8502")
    m = items(a, "rule_measures")
    assert a["claim_response_complete"] is False and a["totals"]["balance"] is None and a["totals"]["due_date"] is None
    assert m["holding letter"]["standing"] == "not yet" and "pended by the payer, not refused" in m["holding letter"]["sentence"]
    assert "\"more information requested\"" in m["holding letter"]["sentence"]
    assert m["what the patient owes"]["facts"]["known_lines"] == {"1": 108.0}
    assert a["proposal_the_rules_give"] == "for the billing team leader, a holding letter; the full letter waits"


def test_bil_8503_exactly_200_opens_instalments_in_large_print(client):
    a = bill(client, "BIL-8503")
    t = a["totals"]
    assert t["balance"] == 200.0 and (t["plan"]["each"], t["plan"]["last"]) == (33.34, 33.3)
    assert t["due_date_written_out"] == "18 Dec 2026" and a["lines_worked_out"][0]["carried_by_the_organisation"] == 400.0
    assert a["letter_goes_to"]["format_line"] == "Format: large print"
    m = items(a, "rule_measures")
    assert "exactly USD 200.00" in m["payment plan"]["sentence"] and "a registered disability (sight loss)" in m["PAT-1167 flag"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the billing team leader to approve and send"


def test_bil_8504_the_bill_and_the_response_disagree(client):
    a = bill(client, "BIL-8504")
    t = a["totals"]
    assert t["balance"] is None and (t["balance_by_the_bill"], t["balance_by_the_response"]) == (268.0, 168.0)
    assert t["balance_written_out"] == "cannot be told" and t["due_date_written_out"] == "24 Dec 2026"
    one = a["lines_worked_out"][0]
    assert (one["on_the_bill"], one["owed_by_the_response"], one["difference"]) == (240.0, 140.0, 100.0)
    assert a["lines_worked_out"][1]["owed"] == 28.0
    m = items(a, "rule_measures")
    assert m["payment plan"]["standing"] == "disagree" and m["due date"]["sentence"].startswith("Due 24 Dec 2026 for line 2")
    assert a["proposal_the_rules_give"] == "for the billing team leader, the amounts disagree"


def test_bil_8505_self_pay_and_a_question_the_policy_does_not_cover(client):
    a = bill(client, "BIL-8505")
    t = a["totals"]
    assert (t["total_owed"], t["payments"], t["balance"]) == (1040.0, 90.0, 950.0)
    assert (t["plan"]["each"], t["plan"]["last"]) == (158.34, 158.3) and t["due_date_written_out"] == "23 Dec 2026"
    m = items(a, "rule_measures")
    assert m["holding letter"]["standing"] == "does not apply" and a["claim_response_complete"] is None
    assert m["the patient's question"]["standing"] == "rules silent" and "a reduction of the bill" in m["the patient's question"]["sentence"]
    assert a["proposal_the_rules_give"] == "for the billing team leader, the policy is silent"


def test_a_carer_is_sent_the_letter_too(client, store):
    store.data["rv_bills"]["BIL-8505"]["patient_id"] = "PAT-1153"
    assert bill(client, "BIL-8505")["letter_goes_to"]["to"] == ["the patient", "the carer"]


def test_the_letter_is_a_draft_and_only_a_named_person_sends_it(client, store):
    nothing = post(client, "/bills/BIL-8501/letters/send", {"sent_by": "Ilka Warren"}, 409)
    assert nothing["detail"] == "No draft letter is saved for this bill. Nothing was sent." and nothing["applied"] is False
    before = copy.deepcopy(store.data["rv_bills"]["BIL-8501"])
    body = {"rows": [{"what_the_letter_must_hold": "the balance", "what_the_record_shows": "USD 400.00", "source": "BIL-8501",
                      "mark": "In the letter"}], "letter_text": "Dear Ms Morrow, your balance is USD 400.00.",
            "proposal": "for the billing team leader to approve and send"}
    saved = post(client, "/bills/BIL-8501/letters", body)
    assert saved["kind"] == "draft" and saved["draft"]["letter_id"] == "LTR-8621"
    assert {k: v for k, v in store.data["rv_bills"]["BIL-8501"].items() if k != "letter_drafts"} == before
    assert get(client, "/letters")["count"] == 2  # a draft is not a letter sent
    post(client, "/bills/BIL-8501/letters/send", {"sent_by": "  "}, 422)
    post(client, "/bills/BIL-8501/letters/send", {"sent_by": "Ilka Warren", "draft_version": 2}, 409)
    sent = post(client, "/bills/BIL-8501/letters/send", {"sent_by": "Ilka Warren", "approval_note": "Approved."})
    assert sent["kind"] == "change" and sent["letter"]["id"] == "LTR-8603" and sent["letter"]["draft_letter_id"] == "LTR-8621"
    assert sent["letter"]["sent_by"] == "Ilka Warren" and sent["letter"]["format"] == "email"
    assert post(client, "/bills/BIL-8501/letters/send", {"sent_by": "Ilka Warren"}, 409)["detail"].startswith("Version 1")
    assert get(client, "/letters/LTR-8603")["bill_id"] == "BIL-8501" and get(client, "/letters/LTR-8621", 404)
    assert bill(client, "BIL-8501")["letters_sent_for_the_bill"] == ["LTR-8603"]
    assert post(client, "/bills/BIL-8502/letters", body)["draft"]["letter_id"] == "LTR-8622"
    post(client, "/bills/BIL-8501/letters", {**body, "letter_text": ""}, 422)


BLANKS = ("   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
LETTER = {"rows": [{"what_the_letter_must_hold": "the balance", "what_the_record_shows": "USD 400.00", "mark": "in the letter"}],
          "letter_text": "Dear Ms Morrow, your balance is USD 400.00.",
          "proposal": "for the billing team leader to approve and send"}


def test_a_name_that_shows_nothing_sends_no_letter(client):
    post(client, "/bills/BIL-8501/letters", LETTER)
    for name in (*BLANKS, "-", "12"):
        b = post(client, "/bills/BIL-8501/letters/send", {"sent_by": name}, 422)
        assert "a name is needed" in b["detail"] and b["detail"].endswith("Nothing was sent."), repr(name)
    assert get(client, "/letters")["count"] == 2
    assert post(client, "/bills/BIL-8501/letters/send", {"sent_by": " Ilka Warren "})["letter"]["sent_by"] == "Ilka Warren"


def test_a_letter_with_no_words_is_not_saved(client):
    for text in BLANKS:
        b = post(client, "/bills/BIL-8501/letters", {**LETTER, "letter_text": text}, 422)
        assert "body.letter_text" in b["detail"] and b["detail"].endswith("Nothing was saved."), repr(text)
    assert get(client, "/bills/BIL-8501/letters")["count"] == 0


def test_a_version_that_is_not_a_number_sends_no_letter(client):
    post(client, "/bills/BIL-8501/letters", LETTER)
    post(client, "/bills/BIL-8501/letters", LETTER)
    for version in (True, False):
        b = post(client, "/bills/BIL-8501/letters/send", {"sent_by": "Ilka Warren", "draft_version": version}, 422)
        assert "a version is a number" in b["detail"] and b["detail"].endswith("Nothing was sent.")
    assert get(client, "/letters")["count"] == 2


def test_a_filing_limit_that_ended_on_a_friday_gives_no_count_at_the_weekend():
    with TestClient(create_app(make_env(HEALTH_TODAY="2026-12-27"))) as client:
        lim = denial(client, "CLM-8211")["filing_limit"]
    assert (lim["last_date"], lim["days_left"], lim["passed"]) == ("2026-12-25", 0, True)
    assert "The limit passed on 25 Dec 2026, before 27 Dec 2026, the organisation date." in lim["sentence"]


# ------------------------------------------------------------------ reset, arrivals, wording, the scenarios file
def test_reset_puts_the_revenue_records_back(client, store):
    fresh = build_all(TODAY_D)
    post(client, "/authorisation-requests/PA-8101/checks", {"rows": rows(), "proposal": "for the authorisation officer, ready to send"})
    assert client.get("/admin/state", headers=H).json()["changed_by"] == {"revenue": ["rv_authorisation_requests"]}
    assert client.post("/admin/reset/revenue", headers=H).json()["put_back"] == ["rv_authorisation_requests"] and store.data == fresh


def test_the_four_arrivals_rotate_their_templates(client, store):
    made = [client.post("/admin/simulate/procedure-booked", headers=H).json() for _ in range(4)]
    assert [m["item_id"] for m in made] == ["PA-8170", "PA-8171", "PA-8172", "PA-8173"] and all(m["system"] == "revenue" for m in made)
    assert check(client, "PA-8170")["standing_by_rule"]["PR-4"] == "complete"
    assert check(client, "PA-8170")["proposal_the_rules_give"] == "for the authorisation officer, ready to send"
    assert check(client, "PA-8171")["standing_by_rule"]["PR-4"] == "missing"
    assert check(client, "PA-8172")["proposal_the_rules_give"] == "for the authorisation officer, not needed"
    made = [client.post("/admin/simulate/claim-response-denial", headers=H).json() for _ in range(3)]
    assert [m["item_id"] for m in made] == ["CLM-8270", "CLM-8271", "CLM-8272"] and "CRS-8370" in made[0]["message"]
    assert denial(client, "CLM-8270")["proposal_the_rules_give"] == "for the billing officer, appeal"
    assert denial(client, "CLM-8271")["proposal_the_rules_give"] == "for the billing officer, accept the adjustment"  # PA-8112 ended long before
    assert denial(client, "CLM-8272")["proposal_the_rules_give"] == "for the billing officer, accept the adjustment"
    made = [client.post("/admin/simulate/coding-query-raised", headers=H).json() for _ in range(2)]
    assert [m["item_id"] for m in made] == ["CQ-8470", "CQ-8471"] and coding(client, "CQ-8470")["working_days_since_raised"] == 0
    made = [client.post("/admin/simulate/bill-question", headers=H).json() for _ in range(2)]
    assert [m["item_id"] for m in made] == ["BIL-8570", "BIL-8571"] and bill(client, "BIL-8571")["totals"]["balance"] == 230.0
    client.post("/admin/reset/revenue", headers=H)
    assert store.data == build_all(TODAY_D) and store.simulated == {}


def test_no_sentence_the_system_returns_holds_a_field_name(client, store):
    def values(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from values(v)
        elif isinstance(node, list):
            for v in node:
                yield from values(v)
        elif isinstance(node, str):
            yield node

    answers = [check(client, r)["rule_measures"] for r in store.data["rv_authorisation_requests"]]
    answers += [denial(client, c)["line_measures"] for c in store.data["rv_claims"]]
    answers += [coding(client, q)["item_measures"] for q in store.data["rv_coding_queries"]]
    answers += [bill(client, b)["rule_measures"] for b in store.data["rv_bills"]]
    for text in (t for a in answers for t in values(a)):
        if " " in text:
            assert "_" not in text, text
            for word in ("yesterday", "tomorrow", "days ago", "saturday", "sunday", "monday"):
                assert word not in text.lower(), text


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    text = (ROOT / "scenarios" / "revenue.md").read_text(encoding="utf-8")
    assert text.startswith("## Revenue (system: revenue)")
    for cid in (PA_CASES + CLM_CASES + CQ_CASES + BIL_CASES + PR + [f"DN-{n}" for n in range(1, 8)] +
                [f"CO-{n}" for n in range(1, 7)] + [f"BL-{n}" for n in range(1, 8)] +
                ["PA-8111", "PA-8112", "PA-8113", "PA-8114", "PA-8115", "CLM-8213", "CLM-8214", "CLM-8215", "CLM-8216",
                 "CRS-8313", "CQ-8411", "BIL-8511", "LTR-8601", "LTR-8602", "LTR-8621", "TMH-990", "COV-8014"]):
        assert cid in text, cid
    for figure in ("21 Dec 2026", "14 Dec 2026", "10 Nov 2026 to 9 Jan 2027", "9 Dec 2026", "28 Dec 2026", "16 Dec 2026",
                   "27 Nov 2026", "USD 66.67", "USD 66.65", "USD 33.34", "USD 33.30", "USD 158.34", "USD 158.30",
                   "25 Dec 2026", "18 Dec 2026", "24 Dec 2026", "23 Dec 2026", "USD 268.00", "USD 168.00", "| # |"):
        assert figure in text, figure
    assert "| revenue | /revenue |" in (ROOT / "scenarios" / "revenue-readme.md").read_text(encoding="utf-8")
