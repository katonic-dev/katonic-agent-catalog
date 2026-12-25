"""The changes of the revenue system made in the name of a member of staff: a prior authorisation request sent, a denied claim
decided, a bill corrected, and the payer's answer that arrives. Every row of the tables in scenarios/revenue.md, every
refusal, what the reads show afterwards, and the same answers on days to the end of 2028."""
import copy
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from health_demo.app import create_app
from health_demo.seed import build_all
from health_demo.seed_common import long_date
from conftest import H, TODAY, make_env

BLANKS = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164", "\u115f")
DAYS = ("2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31", "2027-10-31",
        "2028-01-01", "2028-02-29", "2028-03-01", "2028-04-02", "2028-09-30", "2028-12-31")
SENT, CHANGED = "Nothing was sent.", "Nothing was changed."
APPEAL, CORRECT, ACCEPT = "appeal", "send a corrected claim", "accept the adjustment"


def get(client, path, status=200):
    r = client.get(f"/revenue{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/revenue{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    assert r.json()["applied"] is (status == 200)
    return r.json()


def send(client, rid, status=200, who="STF-9901", **extra):
    return post(client, f"/authorisation-requests/{rid}/send", {"sent_by": who, **extra}, status)


def decide(client, cid, decision, status=200, who="STF-9902", **extra):
    return post(client, f"/claims/{cid}/denial-decision", {"decided_by": who, "decision": decision,
                                                           "grounds": "The records contradict it.", **extra}, status)


def correct(client, bid, status=200, who="STF-9904", **extra):
    return post(client, f"/bills/{bid}/correction", {"corrected_by": who, "reason": "The claim response gives less.", **extra}, status)


def check(client, rid):
    return get(client, f"/authorisation-requests/{rid}/check")["added_by_the_organisation"]


def denial(client, cid):
    return get(client, f"/claims/{cid}/denial-review")["added_by_the_organisation"]


def bill(client, bid):
    return get(client, f"/bills/{bid}/explanation")["added_by_the_organisation"]


def arrive(client, kind, times=1):
    for _ in range(times):
        made = client.post(f"/admin/simulate/{kind}", headers=H).json()
    return made


def every_read(client, store):
    paths = [f"/{name}" for name in ("payer-rules", "payer-tables", "coding-rules", "billing-rules", "coverage", "coding-queries",
                                     "letters", "authorisation-requests", "claims", "bills")]
    paths += [f"/authorisation-requests/{x}/check" for x in store.data["rv_authorisation_requests"]]
    paths += [f"/claims/{x}/denial-review" for x in store.data["rv_claims"]]
    paths += [f"/bills/{x}/explanation" for x in store.data["rv_bills"]]
    return {p: get(client, p) for p in paths}


def moved(client, store, change):
    before = every_read(client, store)
    change()
    after = every_read(client, store)
    return {p for p in before if before[p] != after[p]}


@pytest.fixture()
def untouched(store):
    """The data and the counters at the end are what they were when the fixture was asked, or when it was last called."""
    held = {}

    def again():
        held.update(data=copy.deepcopy(store.data), counters=dict(store.counters))
    again()
    yield again
    assert store.data == held["data"] and dict(store.counters) == held["counters"]


# ------------------------------------------------------------------ a request sent to the payer
def test_a_request_that_is_ready_is_sent_and_the_check_says_so(client, store):
    b = send(client, "pa-8101", who=" stf-9901 ", note="By the portal.")
    r = b["request"]
    assert b["kind"] == "change" and b["request_id"] == "PA-8101" and (r["status"], r["sent_on"]) == ("sent", TODAY)
    assert r["sending"] == {"by": "STF-9901", "name": "Casper Winlow", "role": "authorisation officer", "on": TODAY,
                            "payer_id": "ORG-502", "documents": ["referral", "specialist assessment", "imaging report",
                                                                 "consent to share records"], "note": "By the portal."}
    assert "to Harbourline Health Insurance (ORG-502) on 30 Nov 2026 by STF-9901 Casper Winlow, with 4 documents" in b["message"]
    a = check(client, "PA-8101")
    pr9 = next(m for m in a["rule_measures"] if m["rule"] == "PR-9")
    assert pr9["standing"] == "recorded" and a["proposal_the_rules_give"] is None
    assert pr9["sentence"] == ("PA-8101 was sent to Harbourline Health Insurance (ORG-502) on 30 Nov 2026 by STF-9901 Casper Winlow "
                               "and waits for the payer's answer. No second request is sent while it waits.")
    assert [x["id"] for x in get(client, "/authorisation-requests?status=sent")["items"]] == ["PA-8101"]
    assert client.get("/admin/changes", headers=H).json()["record_sets"].keys() == {"rv_authorisation_requests"}
    again = send(client, "PA-8101", 409)["detail"]
    assert again == ("The sending is already recorded on PA-8101, by STF-9901 Casper Winlow on 30 Nov 2026. It is made once (AU-2). "
                     "Nothing was sent.")
    client.post("/admin/reset/revenue", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


@pytest.mark.parametrize("rid, said", [
    ("PA-8102", "PR-9: ORG-501 pended PA-8102 on 26 Nov 2026"), ("PA-8102", "PR-4: The physiotherapy assessment"),
    ("PA-8103", "PR-3: PA-8113, approved by ORG-503"), ("PA-8104", "PR-8: PAT-1153 has no coverage"),
    ("PA-8105", "PR-5: REF-6194 gives HX-PE420"), ("PA-8106", "PR-2: ORG-502's rules give no entry"),
    ("PA-8115", "PR-1: COV-8002 is not active on 15 Dec 2026"), ("PA-8111", "The status of PA-8111 is approved.")])
def test_a_request_that_is_not_ready_is_not_sent(client, untouched, rid, said):
    b = send(client, rid, 409)
    assert said in b["detail"] and "(AU-4)" in b["detail"] and b["detail"].endswith(SENT)


def test_units_over_the_limit_and_a_procedure_the_payer_asks_nothing_for_are_not_sent(client, store):
    r = store.data["rv_authorisation_requests"]["PA-8101"]
    r["units"] = 2
    assert "PR-7: 2 units asked" in send(client, "PA-8101", 409)["detail"]
    r["units"], r["procedure_code"] = 1, "HX-PM330"
    store.data["ac_referrals"]["REF-6198"]["procedure_code"] = "HX-PM330"
    assert "PR-2: ORG-502's rules: authorisation is not needed" in send(client, "PA-8101", 409)["detail"]


def test_who_sends_a_request(client, untouched):
    for who in ("STF-9902", "STF-9904", "PRC-298"):
        d = send(client, "PA-8101", 409, who)["detail"]
        assert "belongs to the authorisation officer (AU-1)" in d and d.endswith(SENT)
    assert send(client, "PA-8101", 404, "STF-9999")["detail"].endswith(SENT)
    assert send(client, "PA-8199", 404)["detail"].endswith(SENT)
    for who in (*BLANKS, None, 7, ["STF-9901"], {}):
        assert send(client, "PA-8101", 422, who)["detail"].endswith(SENT), repr(who)


def test_the_requests_that_arrive(client):
    arrive(client, "procedure-booked", 3)
    send(client, "PA-8170")
    assert "PR-4: The specialist assessment (clinical) that ORG-501 asks for is not held." in send(client, "PA-8171", 409)["detail"]
    assert "PR-3: PA-8113" in send(client, "PA-8172", 409)["detail"]


# ------------------------------------------------------------------ the payer's answer
def test_the_payer_answers_the_request_that_waits_longest_approved_then_pended(client, store):
    arrive(client, "procedure-booked")
    send(client, "PA-8170")
    send(client, "PA-8101")
    one = arrive(client, "payer-reply")
    assert one["item_id"] == "PA-8101" and "approved, for a date from 14 Dec 2026 to 4 Jan 2027" in one["message"]
    a = check(client, "PA-8101")
    assert a["standing_by_rule"]["PR-3"] == "satisfied" and a["proposal_the_rules_give"].endswith("not needed")
    assert a["payer_replies_written_out"] == [{"on": "30 Nov 2026", "outcome": "approved", "words": "Approved as asked."}]
    two = arrive(client, "payer-reply")
    b = check(client, two["item_id"])
    assert two["item_id"] == "PA-8170" and b["standing_by_rule"]["PR-9"] == "pended"
    assert b["proposal_the_rules_give"] == "back to the clinic for documents"
    for rid in ("PA-8101", "PA-8170"):
        assert "(AU-2)" in send(client, rid, 409)["detail"]
    assert len(store.data["rv_authorisation_requests"]) == 12


def test_an_answer_with_no_request_waiting_brings_its_own(client, store):
    seeded = copy.deepcopy(store.data["rv_authorisation_requests"])
    checks = {x: check(client, x) for x in seeded}
    one, two = arrive(client, "payer-reply"), arrive(client, "payer-reply")
    assert (one["item_id"], two["item_id"]) == ("PA-8170", "PA-8171") and "pended" in two["message"]
    r = get(client, "/authorisation-requests/PA-8170")
    assert (r["status"], r["sent_on"], r["planned_on"]) == ("approved", "2026-11-27", "2027-01-09")
    assert {k: v for k, v in store.data["rv_authorisation_requests"].items() if k in seeded} == seeded
    assert {x: check(client, x) for x in seeded} == checks
    assert "The status of PA-8170 is approved" in send(client, "PA-8170", 409)["detail"]


# ------------------------------------------------------------------ a denied claim
def test_an_appeal(client, store, untouched):
    for step in (CORRECT, ACCEPT):
        d = decide(client, "CLM-8201", step, 409)["detail"]
        assert d.startswith(f"The step the rules give for CLM-8201 is: appeal. This decision is: {step} (AU-5). DN-4: MHF-01")
        assert d.endswith(CHANGED)
    answers = []
    reads = moved(client, store, lambda: answers.append(decide(client, "clm-8201", APPEAL, note="By letter.")))
    c = answers[0]["claim"]
    assert reads == {"/claims", "/claims/CLM-8201/denial-review"} and c["status"] == "appeal sent"
    x = c["denial_decision"]
    assert (x["by"], x["decision"], x["grounds"], x["amount"], x["last_filing_date"], x["note"]) == (
        "STF-9902", "appeal", "The records contradict it.", 1850.0, "2026-12-09", "By letter.")
    assert x["lines"] == [{"line": 1, "procedure_code": "HX-PE420", "reason_code": "MHF-01", "amount": 1850.0,
                           "carried_by": "the payer's own correction", "rule": "DN-4"}]
    a = denial(client, "CLM-8201")
    assert a["proposal_the_rules_give"] is None
    assert a["decision_sentence"] == ("The denial of CLM-8201 is decided: appeal, by STF-9902 Amos Trevick on 30 Nov 2026. Nothing is "
                                      "left to propose.")
    untouched()
    for step, who in ((APPEAL, "STF-9902"), (ACCEPT, "STF-9903")):
        assert "A decision is already recorded on CLM-8201" in decide(client, "CLM-8201", step, 409, who)["detail"]


def test_a_corrected_claim_on_its_last_filing_date(client, store):
    assert "The step the rules give for CLM-8202 is: send a corrected claim." in decide(client, "CLM-8202", APPEAL, 409)["detail"]
    old = copy.deepcopy(store.data["rv_claims"]["CLM-8202"])
    answers = []
    reads = moved(client, store, lambda: answers.append(decide(client, "CLM-8202", CORRECT, grounds="")))
    assert reads == {"/claims", "/claims/CLM-8202/denial-review"}
    new = answers[0]["corrected_claim"]
    assert new == {**old, "id": "CLM-8301", "sent_on": TODAY, "status": "corrected claim sent", "corrects_claim_id": "CLM-8202",
                   "lines": [{**old["lines"][0], "authorisation_ref": "PA-8112"}]}
    assert get(client, "/claims/CLM-8301")["lines"][0]["authorisation_ref"] == "PA-8112"
    c = get(client, "/claims/CLM-8202")
    assert c["status"] == "replaced by a corrected claim" and c["lines"] == old["lines"]
    assert c["denial_decision"]["corrected_claim_id"] == "CLM-8301"
    assert "CLM-8301 was sent in its place." in denial(client, "CLM-8202")["decision_sentence"]
    assert denial(client, "CLM-8301")["proposal_the_rules_give"] is None
    decide(client, "CLM-8202", CORRECT, 409)
    assert "No claim response is held for CLM-8301" in decide(client, "CLM-8301", CORRECT, 409)["detail"]
    client.post("/admin/reset/revenue", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_claim_response_that_came_a_day_earlier_is_past_its_last_filing_date(client, store, untouched):
    resp = store.data["rv_claim_responses"]["CRS-8302"]
    resp["received_on"] = (date.fromisoformat(resp["received_on"]) - timedelta(days=1)).isoformat()
    untouched()
    d = decide(client, "CLM-8202", CORRECT, 409)["detail"]
    assert d.startswith("The last filing date has passed (AU-5, DN-3).") and "29 Nov 2026" in d and d.endswith(CHANGED)


def test_the_adjustment_is_held_to_what_the_person_accepts_for_the_whole_claim(client):
    d = decide(client, "CLM-8203", ACCEPT, 409)["detail"]
    assert "the amount here is USD 320.00 (AU-5). The revenue manager, STF-9903 Greta Paxford, may accept it." in d
    b = decide(client, "CLM-8203", ACCEPT, who="STF-9903")
    assert b["message"] == ("STF-9903 Greta Paxford accepts the adjustment of USD 320.00 on CLM-8203: line 1 HX-PS610, USD 180.00 and "
                            "line 2 HX-PL020, USD 140.00. USD 180.00 is carried by the organisation under the contract. None of it is "
                            "billed to the patient.")
    assert b["claim"]["status"] == "adjustment accepted" and "The adjustment is USD 320.00." in denial(client, "CLM-8203")["decision_sentence"]


def test_exactly_the_limit_is_accepted_and_a_cent_more_is_not(client, store):
    arrive(client, "claim-response-denial", 4)
    assert "USD 3,200.00" in decide(client, "CLM-8271", ACCEPT, 409)["detail"]
    decide(client, "CLM-8271", ACCEPT, who="STF-9903")
    decide(client, "CLM-8272", ACCEPT)
    claim = store.data["rv_claims"]["CLM-8273"]["lines"][0]
    line = store.data["rv_claim_responses"]["CRS-8373"]["lines"][0]
    line["denied"] = 300.01
    assert "USD 300.01" in decide(client, "CLM-8273", ACCEPT, 409)["detail"]
    line["denied"] = 300.0
    assert claim["billed"] == 2050.0 and decide(client, "CLM-8273", ACCEPT)["claim"]["denial_decision"]["amount"] == 300.0


def test_an_adjustment_the_payers_table_gives_to_the_patient_says_so(client, store):
    store.data["rv_coverage"]["COV-8014"].update(last_day="2026-10-31")
    b = decide(client, "CLM-8204", ACCEPT, who="STF-9903")
    assert "The payer's table gives USD 1,100.00 of it as carried by the patient." in b["message"] and "None of it" not in b["message"]


@pytest.mark.parametrize("cid, said", [
    ("CLM-8204", "The records disagree on CLM-8204, so no step is taken (AU-5). DN-7:"),
    ("CLM-8205", "The rules are silent on CLM-8205, so no step is taken (AU-5). DN-2: TMH-990"),
    ("CLM-8211", "Nothing on CLM-8211 is denied in CRS-8311"), ("CLM-8214", "No claim response is held for CLM-8214"),
    ("CLM-8216", "No claim response is held for CLM-8216"), ("CLM-8222", "Nothing on CLM-8222 is denied"),
    ("CLM-8217", "CLM-8217 is already replaced by the corrected claim CLM-8216 (AU-2)."),
    ("CLM-8221", "The rules give no step on CLM-8221, so no step is taken (AU-5). DN-2: HHI-N4")])
def test_a_claim_no_step_is_taken_on(client, untouched, cid, said):
    for step in (APPEAL, CORRECT, ACCEPT):
        d = decide(client, cid, step, 409, "STF-9903")["detail"]
        assert d.startswith(said) and d.endswith(CHANGED)


def test_who_decides_a_claim_and_what_the_body_needs(client, untouched):
    for who in ("STF-9901", "STF-9904", "PRC-298"):
        assert "belongs to the billing officer or the revenue manager (AU-1)" in decide(client, "CLM-8201", APPEAL, 409, who)["detail"]
    decide(client, "CLM-8201", APPEAL, 404, "STF-9999")
    assert decide(client, "CLM-8299", APPEAL, 404)["detail"].endswith(CHANGED)
    for bad in BLANKS:
        assert decide(client, "CLM-8201", APPEAL, 422, bad)["detail"].endswith(CHANGED), repr(bad)
        said = decide(client, "CLM-8201", APPEAL, 422, grounds=bad)["detail"]
        assert "the grounds are needed for an appeal" in said and said.endswith(CHANGED), repr(bad)
    for bad in ("write it off", "", None, 1, [APPEAL]):
        decide(client, "CLM-8201", bad, 422)


# ------------------------------------------------------------------ a bill corrected
LETTER = {"rows": [{"what_the_letter_must_hold": "the balance", "what_the_record_shows": "USD 168.00", "mark": "in the letter"}],
          "letter_text": "Your balance is USD 168.00.", "proposal": "for the billing team leader to approve and send"}


def test_a_bill_corrected_explained_and_sent(client, store):
    assert bill(client, "BIL-8504")["proposal_the_rules_give"].endswith("the amounts disagree")
    answers = []
    reads = moved(client, store, lambda: answers.append(correct(client, "bil-8504")))
    assert reads == {"/bills", "/bills/BIL-8504/explanation"}
    b = answers[0]["bill"]
    assert [x["amount"] for x in b["lines"]] == [140.0, 28.0] and b["dated"] == "2026-11-24"
    assert b["correction"] == {"by": "STF-9904", "name": "Ilka Warren", "role": "billing team leader", "on": TODAY,
                               "reason": "The claim response gives less.", "claim_response_id": "CRS-8324",
                               "lines": [{"line": 1, "procedure_code": "HX-PM330", "from": 240.0, "to": 140.0}], "note": ""}
    assert "line 1 from USD 240.00 to USD 140.00. Owed USD 168.00: balance USD 168.00." in answers[0]["message"]
    a = bill(client, "BIL-8504")
    assert (a["totals"]["balance"], a["totals"]["plan"], a["totals"]["due_date_written_out"]) == (168.0, None, "24 Dec 2026")
    assert a["proposal_the_rules_give"] == "for the billing team leader to approve and send"
    assert next(m["sentence"] for m in a["rule_measures"] if m["rule"] == "BL-5") == (
        "The bill and the claim response give the same amounts. Line 1 was corrected from USD 240.00 to USD 140.00 on 30 Nov 2026.")
    assert "A correction is already recorded on BIL-8504, by STF-9904 Ilka Warren" in correct(client, "BIL-8504", 409)["detail"]
    post(client, "/bills/BIL-8504/letters", LETTER)
    assert post(client, "/bills/BIL-8504/letters/send", {"sent_by": "Ilka Warren"})["letter"]["id"] == "LTR-8603"
    client.post("/admin/reset/revenue", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_draft_letter_from_before_the_correction_is_told(client):
    post(client, "/bills/BIL-8504/letters", LETTER)
    assert correct(client, "BIL-8504")["message"].endswith("1 draft letter saved before the correction still gives the old amount.")


@pytest.mark.parametrize("bid, said", [
    ("BIL-8501", "The bill and the claim response give the same amounts."), ("BIL-8502", "The claim response CRS-8322 is not complete"),
    ("BIL-8505", "A self-pay bill has no claim response to differ from."), ("BIL-8511", "The bill and the claim response give")])
def test_a_bill_that_is_not_corrected(client, untouched, bid, said):
    d = correct(client, bid, 409)["detail"]
    assert d.startswith(said) and "(AU-14" in d and d.endswith(CHANGED)


def test_who_corrects_a_bill_and_what_the_body_needs(client, untouched):
    for who in ("STF-9902", "STF-9903", "PRC-298"):
        assert "belongs to the billing team leader (AU-1)" in correct(client, "BIL-8504", 409, who)["detail"]
    correct(client, "BIL-8504", 404, "STF-9999")
    assert correct(client, "BIL-8599", 404)["detail"].endswith(CHANGED)
    for bad in BLANKS:
        assert correct(client, "BIL-8504", 422, bad)["detail"].endswith(CHANGED), repr(bad)
        assert correct(client, "BIL-8504", 422, reason=bad)["detail"].endswith(CHANGED), repr(bad)


# ------------------------------------------------------------------ odd input, other days, the page
def test_odd_input_is_refused_and_changes_nothing(client, untouched):
    for path in ("/authorisation-requests/PA-8101/send", "/claims/CLM-8201/denial-decision", "/bills/BIL-8504/correction"):
        for raw in ("", "null", "[]", "7", '"x"', "{", "{}", '{"note": 1e999}'):
            r = client.post(f"/revenue{path}", headers={**H, "Content-Type": "application/json"}, content=raw)
            assert r.status_code == 422, (path, raw, r.text)
    for path in ("/authorisation-requests/%00/send", "/claims/9" + "9" * 400 + "/denial-decision", "/bills/%E2%80%8B/correction"):
        body = {"sent_by": "STF-9901", "decided_by": "STF-9902", "decision": APPEAL, "grounds": "x", "corrected_by": "STF-9904",
                "reason": "x"}
        only = {k: body[k] for k in (("sent_by",) if path.endswith("send") else ("decided_by", "decision", "grounds")
                                     if path.endswith("decision") else ("corrected_by", "reason"))}
        assert client.post(f"/revenue{path}", headers=H, json=only).status_code == 404, path


@pytest.mark.parametrize("day", DAYS)
def test_every_planted_case_stands_on_other_days(day):
    today = date.fromisoformat(day)

    def written(ahead):
        return long_date((today + timedelta(days=ahead)).isoformat())

    with TestClient(create_app(make_env(HEALTH_TODAY=day))) as client:
        arrive(client, "procedure-booked", 3)
        arrive(client, "claim-response-denial", 4)
        for rid in ("PA-8101", "PA-8170"):
            assert send(client, rid)["request"]["sent_on"] == day
        for rid in ("PA-8102", "PA-8103", "PA-8104", "PA-8105", "PA-8106", "PA-8111", "PA-8115", "PA-8171", "PA-8172", "PA-8101"):
            send(client, rid, 409)
        said = arrive(client, "payer-reply")
        assert said["item_id"] == "PA-8101" and f"from {written(14)} to {written(35)}" in said["message"]
        assert check(client, "PA-8101")["proposal_the_rules_give"].endswith("not needed")
        assert arrive(client, "payer-reply")["item_id"] == "PA-8170"
        assert check(client, "PA-8170")["proposal_the_rules_give"].startswith("back to the clinic")
        for cid, step, who, status in (
                ("CLM-8201", ACCEPT, "STF-9903", 409), ("CLM-8201", APPEAL, "STF-9902", 200),
                ("CLM-8202", APPEAL, "STF-9902", 409), ("CLM-8202", CORRECT, "STF-9902", 200),
                ("CLM-8203", ACCEPT, "STF-9902", 409), ("CLM-8203", ACCEPT, "STF-9903", 200),
                ("CLM-8204", APPEAL, "STF-9903", 409), ("CLM-8205", APPEAL, "STF-9903", 409),
                ("CLM-8211", ACCEPT, "STF-9903", 409), ("CLM-8270", APPEAL, "STF-9902", 200),
                ("CLM-8271", ACCEPT, "STF-9902", 409), ("CLM-8271", ACCEPT, "STF-9903", 200),
                ("CLM-8272", ACCEPT, "STF-9902", 200), ("CLM-8273", ACCEPT, "STF-9902", 200)):
            decide(client, cid, step, status, who)
        for bid in ("BIL-8501", "BIL-8502", "BIL-8505"):
            correct(client, bid, 409)
        correct(client, "BIL-8504")
        t = bill(client, "BIL-8504")["totals"]
        assert (t["balance"], t["due_date_written_out"]) == (168.0, written(24))


def test_the_page_gives_every_change_its_table():
    text = (Path(__file__).resolve().parent.parent / "scenarios" / "revenue.md").read_text(encoding="utf-8")
    part = text.split("### Changes made by named staff")[1]
    for word in ("send_authorisation_request", "decide_claim_denial", "correct_patient_bill", "STF-9901", "STF-9902", "STF-9903",
                 "STF-9904", "PA-8101", "PA-8115", "PA-8171", "CLM-8201", "CLM-8205", "CLM-8221", "CLM-8273", "CLM-8301", "BIL-8504",
                 "USD 320.00", "USD 300.00", "USD 168.00", "24 Dec 2026", "AU-4", "AU-5", "AU-14"):
        assert word in part, word


def test_no_agent_holds_a_change_of_revenue():
    agents = Path(__file__).resolve().parents[2] / "healthcare" / "agents"
    if not agents.is_dir():
        pytest.skip("the agent packs are not next to this copy of the organisation")
    for f in agents.glob("*/agent.yaml"):
        text = f.read_text(encoding="utf-8")
        for op in ("send_authorisation_request", "decide_claim_denial", "correct_patient_bill"):
            assert op not in text, (f.parent.name, op)
