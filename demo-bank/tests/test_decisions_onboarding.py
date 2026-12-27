"""The decision of Compliance on a watchlist match, under MTB-AUTH-08, and what waits for it: the approval of an application
and the completion of a periodic review (SCENARIOS.md, Onboarding)."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from conftest import H, TODAY, make_env

from bank.systems.onboarding_referrals import application_matches, review_matches

CHANGES = {"decide_compliance_referral"}

COMPLIANCE = "Thaddeus Grindleford"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-08-31", "2028-12-31")
REFER = "/onboarding/applications/%s/compliance-decision"
DECIDE = "/onboarding/applications/%s/decision"
COMPLETE = "/onboarding/reviews/%s/complete"
MATCHED = {"ONB-1003": "WL-9001", "ONB-1007": "WL-9019", "ONB-1013": "WL-9005"}


def get(client, path, expect=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:400])
    return r.json()


def refused(client, store, path, body, *said, status=409):
    """The call is refused with these words, and the records and the counters are as they were."""
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    answer = post(client, path, body, expect=status)
    assert answer["applied"] is False
    for words in said:
        assert words in answer["detail"], answer["detail"]
    if status == 409:
        assert answer["detail"].endswith("Nothing was changed.")
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return answer["detail"]


def odd_bodies(client, store, path, body):
    """A missing field, a value of another kind and a body that is not an object are refused with 422."""
    for field in body:
        refused(client, store, path, {k: v for k, v in body.items() if k != field}, status=422)
        for odd in (None, [], {}):
            refused(client, store, path, {**body, field: odd}, status=422)
    for whole in ([], "text", None, 5):
        refused(client, store, path, whole, status=422)


def sets(client):
    return set(get(client, "/admin/changes")["record_sets"])


def save_file(client, aid, entry="", outcome="strong_match", recommendation="refer_to_compliance", by="agent"):
    return post(client, f"/onboarding/applications/{aid}/file", {
        "screening_result": {"screened_name": "The applicant", "outcome": outcome, "top_entry_id": entry, "top_score": 100 if entry else 0},
        "recommendation": recommendation, "drafted_by": by})["draft"]["version"]


def says(decision="same_person", version=1, name=COMPLIANCE):
    return {"draft_version": version, "decision": decision, "decided_by": name, "reason": "The dates of birth and the numbers were compared."}


def approve(decision="approve"):
    return {"decision": decision, "decided_by": "A. Officer"}


def test_the_same_person_is_declined(client, store):
    save_file(client, "ONB-1003", "WL-9001")
    r = post(client, REFER % "ONB-1003", says())
    d = r["compliance_decision"]
    assert r["applied"] is True and r["kind"] == "change" and r["status"] == "declined" and "Say nothing to the applicant" in r["sentence"]
    assert (d["decided_by"], d["staff_id"], d["role"], d["authority"], d["decided_on"]) == (COMPLIANCE, "STF-117", "Head of Compliance", "MTB-AUTH-08", TODAY)
    assert d["entry_ids"] == ["WL-9001"] and d["draft_version"] == 1
    held = get(client, "/onboarding/applications/ONB-1003")
    assert held["status"] == "declined" and held["compliance_decisions"] == [d]
    assert held["decision"]["decision"] == "decline" and held["decision"]["message_to_applicant"] == "" and "WL-9001" not in json.dumps(held["decision"])
    assert sets(client) == {"onb_applications"}
    refused(client, store, REFER % "ONB-1003", says(), "already declined")
    refused(client, store, DECIDE % "ONB-1003", approve(), "already declined")


def test_a_near_spelling_of_the_applicants_name_is_a_match_when_the_birth_and_the_nationality_agree(client, store):
    form, entry = store.data["onb_applications"]["ONB-1001"]["form"], store.data["watchlist"]["WL-9001"]
    form.update(full_name="Wynn Castellanx", date_of_birth=entry["date_of_birth"], nationality=entry["nationality"])
    refused(client, store, DECIDE % "ONB-1001", approve(), "match WL-9001", "MTB-AUTH-08")
    form["nationality"] = "XM"
    assert post(client, DECIDE % "ONB-1001", approve())["status"] == "approved"
    for system_path, method in (("/applications/{application_id}/decision", "post"), ("/reviews/{review_id}/complete", "post")):
        text = get(client, "/onboarding/openapi.json")["paths"][system_path][method]["description"]
        assert "near spelling of one" in text and "a score of 90 or more" in text


def test_somebody_else_goes_back_to_the_officer(client, store):
    save_file(client, "ONB-1007", "WL-9019", "possible_match")
    refused(client, store, DECIDE % "ONB-1007", approve(), "WL-9019", "referred to Compliance")
    r = post(client, REFER % "ONB-1007", says("not_the_same_person"))
    assert r["status"] == "received" and r["compliance_decision"]["entry_ids"] == ["WL-9019"]
    refused(client, store, REFER % "ONB-1007", says(), "Compliance already decided", "not_the_same_person")
    assert post(client, DECIDE % "ONB-1007", approve())["status"] == "approved"


@pytest.mark.parametrize("aid", sorted(MATCHED))
def test_a_match_in_the_records_is_not_approved_without_compliance(client, store, aid):
    refused(client, store, DECIDE % aid, approve(), MATCHED[aid], "MTB-AUTH-08")
    save_file(client, aid, outcome="no_match", recommendation="approve")
    refused(client, store, DECIDE % aid, approve(), MATCHED[aid])
    refused(client, store, REFER % aid, says(version=1), "recommends approve", "nothing is referred")
    assert post(client, DECIDE % aid, approve("ask_applicant"))["status"] == "awaiting_applicant"


def test_an_application_with_no_match_is_decided_as_before(client, store):
    refused(client, store, REFER % "ONB-1001", says(), "no file on application ONB-1001 with version 1", "save one first")
    assert post(client, DECIDE % "ONB-1001", approve())["status"] == "approved"
    save_file(client, "ONB-1004", "WL-9007", "possible_match", "approve")
    assert post(client, DECIDE % "ONB-1004", approve())["status"] == "approved", "a weak hit the file does not refer"


def test_a_file_that_refers_waits_for_compliance_whatever_the_records_hold(client, store):
    save_file(client, "ONB-1001", "WL-9002")
    refused(client, store, DECIDE % "ONB-1001", approve(), "Version 1 of its file refers it to Compliance for WL-9002")
    save_file(client, "ONB-1001", outcome="no_match")
    refused(client, store, DECIDE % "ONB-1001", approve(), "Version 2 of its file refers it")
    post(client, REFER % "ONB-1001", says("not_the_same_person", 2))
    assert post(client, DECIDE % "ONB-1001", approve())["status"] == "approved"


def test_only_the_latest_file_is_decided(client, store):
    save_file(client, "ONB-1003", "WL-9001")
    save_file(client, "ONB-1003", "WL-9001")
    refused(client, store, REFER % "ONB-1003", says(version=1), "Version 2", "is the latest")
    refused(client, store, REFER % "ONB-1003", says(version=3), "version 3", "1, 2")
    post(client, REFER % "ONB-1003", says(version=2))


def test_another_entry_is_a_match_of_its_own(client, store):
    save_file(client, "ONB-1003", "WL-9007")
    refused(client, store, REFER % "ONB-1003", says("not_the_same_person"), "also match WL-9001, which the file does not name")
    save_file(client, "ONB-1003", "WL-9001")
    post(client, REFER % "ONB-1003", says("not_the_same_person", 2))
    save_file(client, "ONB-1003", "WL-9002")
    refused(client, store, DECIDE % "ONB-1003", approve(), "WL-9002")
    assert post(client, REFER % "ONB-1003", says("same_person", 3))["status"] == "declined"


def test_who_may_decide(client, store):
    save_file(client, "ONB-1003", "WL-9001", by=f"Officer {COMPLIANCE}")
    refused(client, store, REFER % "ONB-1003", says(), "wrote the draft", "MTB-AUTH-10")
    save_file(client, "ONB-1003", "WL-9001")
    for name in ("Clemency Arkwright-Moss", "Montague Selwyn-Thorpe", "STF-101"):
        refused(client, store, REFER % "ONB-1003", says(version=2, name=name), "needs the Head of Compliance under MTB-AUTH-08")
    refused(client, store, REFER % "ONB-1003", says(version=2, name="Head of Compliance"), "is not on the bank's register")
    for blank in BLANKS:
        refused(client, store, REFER % "ONB-1003", says(version=2, name=blank), status=422)
    assert post(client, REFER % "ONB-1003", says(version=2, name=" thaddeus  GRINDLEFORD "))["compliance_decision"]["decided_by"] == COMPLIANCE


def test_odd_input_is_refused_and_never_an_error(client, store):
    save_file(client, "ONB-1003", "WL-9001")
    odd_bodies(client, store, REFER % "ONB-1003", says())
    for version in (0, -1, 1.5, "one"):
        refused(client, store, REFER % "ONB-1003", says(version=version), status=422)
    refused(client, store, REFER % "ONB-1003", says(version=10 ** 30))
    refused(client, store, REFER % "ONB-1003", says("approve"), status=422)
    refused(client, store, REFER % "ONB-0000", says(), "Use list_onboarding_applications", status=404)
    odd_bodies(client, store, COMPLETE % "KYR-1004", {"signed_off_by": "P. Signer"})


def test_a_reset_of_the_system_puts_the_decision_back(client, store):
    before = json.dumps(store.data, default=str, sort_keys=True)
    save_file(client, "ONB-1003", "WL-9001")
    post(client, REFER % "ONB-1003", says())
    post(client, "/admin/reset/onboarding", {})
    assert json.dumps(store.data, default=str, sort_keys=True) == before


# ---------------------------------------------------------------- periodic reviews

def profile(client, rid, rating="standard", by="agent"):
    return post(client, f"/onboarding/reviews/{rid}/profile-draft", {"proposed_risk_rating": rating, "rating_reason": "Read from the papers.", "drafted_by": by})


def test_a_review_with_a_match_waits_for_compliance(client, store):
    profile(client, "KYR-1004")
    body = {"signed_off_by": "P. Signer"}
    refused(client, store, COMPLETE % "KYR-1004", body, "match WL-9020", "MTB-AUTH-08", "match_cleared_in_compliance")
    cleared = {**body, "match_cleared_in_compliance": COMPLIANCE, "match_cleared_reason": "His papers show another number."}
    refused(client, store, COMPLETE % "KYR-1004", {**cleared, "match_cleared_in_compliance": "R. Teague"}, "Monitoring analyst")
    for blank in BLANKS:
        for field in ("match_cleared_in_compliance", "match_cleared_reason"):
            refused(client, store, COMPLETE % "KYR-1004", {**cleared, field: blank}, "completed only with")
    done = post(client, COMPLETE % "KYR-1004", cleared)["completion"]["match_cleared"]
    assert (done["decided_by"], done["entry_ids"], done["decision"], done["authority"]) == (COMPLIANCE, ["WL-9020"], "not_the_same_person", "MTB-AUTH-08")
    refused(client, store, COMPLETE % "KYR-1004", cleared, "already completed")


def test_compliance_does_not_clear_a_match_on_its_own_draft(client, store):
    profile(client, "KYR-1004", by=COMPLIANCE)
    refused(client, store, COMPLETE % "KYR-1004", {
        "signed_off_by": "P. Signer", "match_cleared_in_compliance": "STF-117", "match_cleared_reason": "x"}, "MTB-AUTH-10")


def test_a_rating_change_is_approved_by_a_second_person(client, store):
    profile(client, "KYR-1003", "high")
    for a, b in (("P. Signer", "P. Signer"), ("P. Signer", " p.  signer\u200b"), ("Hesper Quarmby", "STF-105"), ("Hesper Quarmby, team lead", "stf-105")):
        refused(client, store, COMPLETE % "KYR-1003", {"signed_off_by": a, "rating_change_approved_by": b}, "standard to high", "second person")
    refused(client, store, COMPLETE % "KYR-1003", {"signed_off_by": "P. Signer"}, "needs rating_change_approved_by")
    r = post(client, COMPLETE % "KYR-1003", {"signed_off_by": "P. Signer", "rating_change_approved_by": "R. Head"})
    assert r["completion"]["rating_changed"] is True and "match_cleared" not in r["completion"]


def test_one_name_is_enough_when_the_rating_stays(client):
    profile(client, "KYR-1001")
    assert post(client, COMPLETE % "KYR-1001", {"signed_off_by": "P. Signer", "rating_change_approved_by": "P. Signer"})["status"] == "completed"


def test_the_review_that_arrives_for_a_customer_who_matches_an_entry(client, store):
    for _ in range(4):
        post(client, "/admin/simulate/kyc-review", {})
    found = {r["review_id"]: review_matches(store.data, r) for r in store.data["kyc_reviews"].values()}
    assert {k: v for k, v in found.items() if v} == {"KYR-1004": ["WL-9020"], "KYR-1104": ["WL-9005"]}
    profile(client, "KYR-1104")
    refused(client, store, COMPLETE % "KYR-1104", {"signed_off_by": "P. Signer"}, "WL-9005")


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_have_the_same_answers_on_any_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as client:
        found = {i: application_matches(store.data, a) for i, a in store.data["onb_applications"].items()}
        assert {i: m for i, m in found.items() if m} == {i: [e] for i, e in MATCHED.items()}
        assert [i for i, r in store.data["kyc_reviews"].items() if review_matches(store.data, r)] == ["KYR-1004"]
        for aid, entry in MATCHED.items():
            refused(client, store, DECIDE % aid, approve(), entry)
            save_file(client, aid, entry)
        assert post(client, REFER % "ONB-1003", says())["status"] == "declined"
        post(client, REFER % "ONB-1007", says("not_the_same_person"))
        assert post(client, DECIDE % "ONB-1007", approve())["status"] == "approved"
        refused(client, store, REFER % "ONB-1001", says())
        profile(client, "KYR-1004")
        refused(client, store, COMPLETE % "KYR-1004", {"signed_off_by": "P. Signer"}, "WL-9020")
