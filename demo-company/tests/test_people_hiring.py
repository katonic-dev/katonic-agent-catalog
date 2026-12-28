"""People, hiring: every right answer of Job Requisition Check, Candidate Screening Summary and Offer Letter Check on
scenarios/people.md proved against the service, the rules that must not fire, the fairness of the screening read, the drafts
and the send of an offer letter."""
import pytest
import copy
import json
from datetime import date
from pathlib import Path

from conftest import H


def design_notes(path):
    """The design notes a test compares with. They are not shipped with every copy of the service."""
    if not path.is_file():
        pytest.skip("the design notes are not next to this copy of the service")
    return path.read_text(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent


def get(client, path, status=200):
    r = client.get(f"/people{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/people{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def read(client, path):
    """(standings in order as (item, standing), the measures by item, the proposal)."""
    a = get(client, path)["added_by_the_company"]
    rows = a["rule_measures"]
    return [(m["item"], m["standing"]) for m in rows], {m["item"]: m for m in rows}, a["proposal_the_rules_give"]


# ------------------------------------------------------------------ Job Requisition Check
def test_req_5101_every_rule_met_and_the_named_leaver_needs_no_room(client):
    order, m, proposal = read(client, "/requisitions/REQ-5101/check")
    assert proposal == "for the HR business partner, every rule met"
    assert [s for _, s in order] == ["met"] * 7
    assert m["RQ-2 salary range"]["facts"]["bottom_above_the_minimum"] == 8000
    assert m["RQ-2 salary range"]["facts"]["top_under_the_maximum"] == 0  # exactly on the band's 50,000, must not fire
    assert m["RQ-3 approver's limit"]["facts"]["yearly_cost"] == 50000 and m["RQ-3 approver's limit"]["facts"]["margin"] == 200000
    rq5 = m["RQ-5 headcount"]
    assert rq5["facts"]["remaining"] == 0 and rq5["facts"]["needs_no_room"] is True  # must not fire
    assert "18 Dec 2026" in m["RQ-7 leaver"]["sentence"] and "EMP-3101" in m["RQ-7 leaver"]["sentence"]
    assert all(c["matched"] == "none" for c in m["RQ-6 criteria"]["facts"]["criteria"])


def test_req_5102_cost_control_point_headcount_and_a_fairness_point(client):
    order, m, proposal = read(client, "/requisitions/REQ-5102/check")
    assert proposal == "for the HR business partner, a rule not met"
    assert order == [("RQ-1 position", "met"), ("RQ-2 salary range", "met"), ("RQ-3 approver's limit", "not met"),
                     ("RQ-4 approver and requester", "not met"), ("RQ-5 headcount", "not met"),
                     ("RQ-6 criteria", "not met"), ("RQ-7 leaver", "does not apply"),
                     ("Criterion 3", "fairness point"), ("Requester and approver", "control point")]
    assert m["RQ-3 approver's limit"]["facts"]["margin"] == -36000 and m["RQ-3 approver's limit"]["facts"]["limit"] == 20000
    assert m["RQ-5 headcount"]["facts"]["remaining"] == 0 and m["RQ-5 headcount"]["facts"]["short_by"] == 1
    assert m["RQ-5 headcount"]["facts"]["open_approved_counted"] == ["REQ-5114", "REQ-5115"]
    assert m["Criterion 3"]["facts"]["matched"] == ["aged", "age range"]
    assert "Aged between 25 and 40." in m["Criterion 3"]["sentence"]
    assert m["RQ-2 salary range"]["facts"]["bottom_above_the_minimum"] == 2000
    assert m["RQ-2 salary range"]["facts"]["top_under_the_maximum"] == 6000
    assert "no motive" in m["Requester and approver"]["sentence"]


def test_req_5103_a_replacement_with_no_leaver_and_a_cost_exactly_on_the_limit(client):
    order, m, proposal = read(client, "/requisitions/REQ-5103/check")
    assert proposal == "back to the hiring manager to correct the requisition"
    rq7 = m["RQ-7 leaver"]
    assert rq7["standing"] == "not met" and "EMP-3103" in rq7["sentence"] and "18 Nov 2026" in rq7["sentence"]
    assert "names none" in rq7["sentence"]
    assert m["RQ-3 approver's limit"]["standing"] == "met" and m["RQ-3 approver's limit"]["facts"]["margin"] == 0  # must not fire
    assert m["RQ-5 headcount"]["facts"]["remaining"] == 2 and m["RQ-5 headcount"]["standing"] == "met"
    assert m["RQ-6 criteria"]["standing"] == "met"  # "60 months" is not an age, must not fire
    assert m["RQ-2 salary range"]["facts"]["bottom_above_the_minimum"] == 6000
    assert m["RQ-2 salary range"]["facts"]["top_under_the_maximum"] == 5000
    assert m["RQ-1 position"]["standing"] == "met" and m["RQ-4 approver and requester"]["standing"] == "met"


def test_req_5104_the_two_grades_disagree(client):
    order, m, proposal = read(client, "/requisitions/REQ-5104/check")
    assert proposal == "for the HR business partner, the records disagree"
    f = m["RQ-2 salary range"]["facts"]
    assert m["RQ-2 salary range"]["standing"] == "disagree"
    assert f["by_the_requisition"]["inside"] is True and f["by_the_requisition"]["top_under_the_maximum"] == 6000
    assert f["by_the_register"]["inside"] is False and f["by_the_register"]["top_under_the_maximum"] == -6000
    assert m["RQ-3 approver's limit"]["facts"]["margin"] == 194000 and m["RQ-5 headcount"]["facts"]["remaining"] == 3
    assert m["RQ-7 leaver"]["standing"] == "does not apply"


def test_req_5105_a_cover_for_a_holder_on_leave_is_silent(client):
    order, m, proposal = read(client, "/requisitions/REQ-5105/check")
    assert proposal == "for the HR business partner, the rules do not cover it"
    rq1 = m["RQ-1 position"]
    assert rq1["standing"] == "rules silent" and '"long-term leave"' in rq1["sentence"]
    rq5 = m["RQ-5 headcount"]
    assert rq5["standing"] == "met" and rq5["facts"]["remaining"] == 1 and "exactly" in rq5["sentence"]  # must not fire
    assert m["RQ-7 leaver"]["standing"] == "does not apply"
    assert m["RQ-3 approver's limit"]["facts"]["yearly_cost"] == 28000


def test_the_plain_requisitions_meet_every_rule_and_one_not_held(client):
    for rid in ("REQ-5110", "REQ-5111", "REQ-5112", "REQ-5113", "REQ-5114", "REQ-5115"):
        assert read(client, f"/requisitions/{rid}/check")[2] == "for the HR business partner, every rule met", rid
    assert "REQ-5199" in get(client, "/requisitions/REQ-5199/check", 404)["detail"]
    assert get(client, "/requisitions/REQ-5101")["id"] == "REQ-5101"
    assert get(client, "/requisitions?cost_centre_id=CC-115&state=approved")["count"] == 2
    assert get(client, "/requisitions?state=closed")["count"] == 0


def test_rq6_list_matches_words_and_not_lengths_of_experience():
    from company_demo.systems.people_hiring import rq6_matches
    assert rq6_matches("Aged between 25 and 40.") == ["aged", "age range"]
    assert rq6_matches("At least 60 months managing service contracts.") == []
    assert rq6_matches("Holds the right to work in Meridia.") == []
    assert rq6_matches("Must be a native speaker, female, under 30 years of age.") == ["age", "female", "native"]


# ------------------------------------------------------------------ Candidate Screening Summary
def test_can_5201_every_criterion_met_and_the_rating_exactly_met(client):
    order, m, proposal = read(client, "/candidates/CAN-5201/screening")
    assert proposal == "for the hiring manager, every criterion met"
    assert [s for _, s in order] == ["met"] * 5
    assert m["Criterion 2"]["facts"]["months_by_the_application"] == 50
    assert m["Criterion 3"]["facts"]["average"] == 4.0
    assert m["Criterion 5"]["facts"]["average"] == 3.5 and m["Criterion 5"]["facts"]["margin"] == 0  # must not fire


def test_can_5202_not_held_exactly_36_months_and_a_withheld_note(client):
    order, m, proposal = read(client, "/candidates/CAN-5202/screening")
    assert proposal == "for the hiring manager, a criterion not met"
    assert order == [("Criterion 1", "not met"), ("Criterion 2", "met"), ("Criterion 3", "not met"), ("Criterion 4", "met"),
                     ("Criterion 5", "met"), ("Panel note", "personal data point")]
    assert m["Criterion 2"]["facts"]["months_by_the_application"] == 36  # equal to the criterion, must not fire
    assert "gap" not in m["Criterion 2"]["sentence"] and "14 months" not in json.dumps(m)  # SC-1, must not fire
    assert m["Criterion 3"]["facts"]["average"] == 2.5 and m["Criterion 3"]["facts"]["margin"] == -0.5
    assert m["Criterion 5"]["facts"]["average"] == 4.0
    body = get(client, "/candidates/CAN-5202/screening")
    assert "family" not in json.dumps(body).lower()  # the note is withheld, never described
    assert body["added_by_the_company"]["panel_notes_withheld"] == 1


def test_can_5203_and_its_twin_5204_give_the_same_summary(client):
    a, b = (get(client, f"/candidates/{c}/screening")["added_by_the_company"] for c in ("CAN-5203", "CAN-5204"))
    assert a["proposal_the_rules_give"] == "back to the recruiter for what is not shown" == b["proposal_the_rules_give"]
    assert a["rule_measures"] == b["rule_measures"]  # row for row; only the candidate id differs
    order = [(m["item"], m["standing"]) for m in a["rule_measures"]]
    assert order == [("Criterion 1", "not shown"), ("Criterion 2", "met"), ("Criterion 3", "met"), ("Criterion 4", "met"),
                     ("Criterion 5", "not shown")]
    assert a["rule_measures"][1]["facts"]["months_by_the_application"] == 62
    assert a["rule_measures"][2]["facts"]["average"] == 3.5


def test_the_screening_read_holds_no_protected_value_and_no_name(client):
    for cid in ("CAN-5203", "CAN-5204"):
        body = get(client, f"/candidates/{cid}/screening")
        text = json.dumps(body).lower()
        for word in ("female", "male", "1991", "1974", "maura", "silas", "kenwyn", "penrice", "date_of_birth"):
            assert word not in text, (cid, word)
        assert "protected" not in body["application"]
        assert body["protected_fields_withheld"] == ["date of birth", "sex", "marital status", "nationality", "photo", "health"]
    listed = json.dumps(get(client, "/candidates?requisition_id=REQ-5101")).lower()
    assert "penhallow" not in listed and "female" not in listed


def test_can_5205_the_reference_disagrees_on_the_months(client):
    order, m, proposal = read(client, "/candidates/CAN-5205/screening")
    assert proposal == "for the hiring manager, the records disagree"
    f = m["Criterion 2"]["facts"]
    assert m["Criterion 2"]["standing"] == "disagree"
    assert f["months_by_the_application"] == 60 and f["months_by_the_reference"] == 26
    assert "24 over" in m["Criterion 2"]["sentence"] and "10 short" in m["Criterion 2"]["sentence"]
    assert m["Criterion 5"]["facts"]["average"] == 3.5 and m["Criterion 5"]["standing"] == "met"


def test_can_5206_an_expected_rating_recorded_after_the_interview(client):
    order, m, proposal = read(client, "/candidates/CAN-5206/screening")
    assert proposal == "for the hiring manager, the rules do not cover it"
    assert m["Criterion 3"]["standing"] == "rules silent" and m["Criterion 3"]["facts"]["average"] == 3.0
    fp = m["Expected rating, criterion 3"]
    assert fp["standing"] == "fairness point" and "26 Nov 2026 at 15:10" in fp["sentence"] and "14:00" in fp["sentence"]
    assert m["Criterion 2"]["facts"]["months_by_the_application"] == 60
    assert m["Criterion 5"]["facts"]["average"] == 3.5 and m["Criterion 5"]["standing"] == "met"


def test_a_candidate_not_held_or_another_requisition(client):
    assert "CAN-5299" in get(client, "/candidates/CAN-5299/screening", 404)["detail"]
    assert "not to REQ-5102" in get(client, "/candidates/CAN-5201/screening?requisition_id=REQ-5102", 409)["detail"]
    assert get(client, "/candidates?requisition_id=REQ-5101")["count"] == 6


# ------------------------------------------------------------------ Offer Letter Check
def test_ofr_5301_agrees_with_the_rules(client):
    body = get(client, "/offers/OFR-5301/check")
    a = body["added_by_the_company"]
    order, m, proposal = read(client, "/offers/OFR-5301/check")
    assert proposal == "for the HR business partner to approve, the offer agrees with the rules"
    assert [s for _, s in order] == ["met"] * 8
    assert a["position_in_band_percent"] == 71.4
    n = m["OF-4 start date"]["facts"]["by_each_record"][0]
    assert (n["notice_end"], n["earliest_start"]) == ("2026-12-28", "2026-12-29")  # the start date itself, must not fire
    assert a["accept_by"] == "2026-12-07"
    letter = a["letter"]
    assert (letter["position"], letter["entity"], letter["start_date_written_out"], letter["yearly_salary"],
            letter["accept_by_written_out"]) == ("service planner", "Tarnwell Services", "29 Dec 2026", 46000.0, "7 Dec 2026")


def test_ofr_5302_over_the_band_over_the_limit_and_the_approver_drafted_it(client):
    order, m, proposal = read(client, "/offers/OFR-5302/check")
    assert proposal == "for the HR business partner, a rule not met"
    assert m["OF-2 salary"]["facts"]["position_in_band_percent"] == 114.3
    assert "2,000 over the band's maximum" in m["OF-2 salary"]["sentence"]
    assert "4,000 over the range's top" in m["OF-2 salary"]["sentence"]
    assert m["OF-3 approver"]["facts"]["margin"] == -32000 and m["OF-3 approver"]["facts"]["approver_drafted_the_offer"]
    assert order[-1] == ("Approver and drafter", "control point")
    assert m["OF-4 start date"]["facts"]["by_each_record"][0]["earliest_start"] == "2026-12-15"


def test_ofr_5303_only_the_template_and_probation_are_wrong(client):
    order, m, proposal = read(client, "/offers/OFR-5303/check")
    assert proposal == "back to the recruiter to correct the offer"
    assert [i for i, s in order if s == "not met"] == ["OF-5 template", "OF-7 probation"]
    assert m["OF-2 salary"]["facts"]["position_in_band_percent"] == 37.5  # inside the band, must not fire
    assert m["OF-3 approver"]["facts"]["margin"] == 23000
    assert m["OF-4 start date"]["facts"]["by_each_record"][0]["earliest_start"] == "2026-12-29"


def test_ofr_5304_the_two_notice_records_disagree(client):
    order, m, proposal = read(client, "/offers/OFR-5304/check")
    assert proposal == "for the HR business partner, the records disagree"
    recs = m["OF-4 start date"]["facts"]["by_each_record"]
    assert [(r["notice_weeks"], r["notice_end"], r["earliest_start"], r["meets_the_rule"]) for r in recs] == [
        (4, "2026-12-28", "2026-12-29", True), (8, "2027-01-25", "2027-01-26", False)]
    assert m["OF-2 salary"]["facts"]["position_in_band_percent"] == 57.1


def test_ofr_5305_the_part_time_leave_is_silent(client):
    body = get(client, "/offers/OFR-5305/check")
    order, m, proposal = read(client, "/offers/OFR-5305/check")
    assert proposal == "for the HR business partner, the rules do not cover it"
    assert m["OF-6 benefits"]["standing"] == "rules silent" and "13 days" in m["OF-6 benefits"]["sentence"]
    assert m["OF-2 salary"]["facts"]["position_in_band_percent"] == 50.0
    assert m["OF-3 approver"]["sentence"].startswith("Salary paid 19,800")
    rec = m["OF-4 start date"]["facts"]["by_each_record"][0]
    assert (rec["notice_end"], rec["earliest_start"]) == ("2026-12-07", "2026-12-08")
    assert body["added_by_the_company"]["letter"]["salary_paid"] == 19800.0


def test_the_accepted_offers_and_one_not_held(client):
    for n in range(5310, 5317):
        assert read(client, f"/offers/OFR-{n}/check")[2].endswith("the offer agrees with the rules"), n
    assert "OFR-5399" in get(client, "/offers/OFR-5399/check", 404)["detail"]
    assert get(client, "/offers?state=ready to send")["count"] == 5


# ------------------------------------------------------------------ drafts and the send
ROW = {"rule": "OF-1", "what_the_offer_shows": "REQ-5101, open and approved.", "source": "the requisition", "mark": "Met"}


def test_a_check_is_a_draft_and_the_send_is_a_change_for_the_hr_business_partner(client, store):
    before = copy.deepcopy(store.data["pp_offers"]["OFR-5301"])
    send = {"offer_id": "OFR-5301", "sent_by": "Dorian Elsdon"}
    assert post(client, "/offers/send-letter", send, 409)["detail"] == "No offer check is saved for OFR-5301. Nothing was sent."
    body = {"rows": [ROW], "letter": "Dear Isolde Penhallow, ...", "proposal":
            "Proposal: for the HR business partner to approve, the offer agrees with the rules."}
    first = post(client, "/offers/OFR-5301/checks", body)
    assert first["kind"] == "draft" and first["draft"]["version"] == 1
    assert store.data["pp_offers"]["OFR-5301"]["state"] == "ready to send"
    assert {k: v for k, v in store.data["pp_offers"]["OFR-5301"].items() if k != "check_drafts"} == before
    second = post(client, "/offers/OFR-5301/checks", {**body, "summary": "second"})
    assert second["draft"]["version"] == 2 and get(client, "/offers/OFR-5301/checks")["count"] == 2
    read_ = get(client, "/offers/OFR-5301/check")
    assert read_["drafts_on_file"] == {"offer_checks": 2} and "check_drafts" not in read_
    post(client, "/offers/send-letter", {**send, "sent_by": "  "}, 422)
    assert "version 7" in post(client, "/offers/send-letter", {**send, "draft_version": 7}, 409)["detail"]
    out = post(client, "/offers/send-letter", send)
    assert out["kind"] == "change" and out["offer"]["state"] == "awaiting response"
    assert out["offer"]["sent_by"] == "Dorian Elsdon" and out["offer"]["sent_on"] == "2026-11-30"
    assert out["offer"]["letter_sent"]["from_check_version"] == 2
    assert "awaiting response, not ready to send" in post(client, "/offers/send-letter", send, 409)["detail"]
    post(client, "/offers/OFR-5302/checks", {**body, "proposal": "send it now"}, 422)
    post(client, "/offers/OFR-5302/checks", {**body, "letter": ""}, 422)
    client.post("/admin/reset/people", headers=H)
    assert store.data["pp_offers"]["OFR-5301"]["state"] == "ready to send"


def test_the_other_saves_are_drafts_too(client, store):
    req = post(client, "/requisitions/REQ-5102/checks", {"rows": [
        {"rule": "Criterion 3", "what_the_requisition_shows": "Aged between 25 and 40.", "mark": "fairness point"}],
        "proposal": "for the HR business partner, a rule not met"})
    assert req["draft"]["version"] == 1 and store.data["pp_requisitions"]["REQ-5102"]["state"] == "raised"
    assert get(client, "/requisitions/REQ-5102")["drafts_on_file"] == {"requisition_checks": 1}
    sc = post(client, "/candidates/CAN-5201/screening-summaries", {"requisition_id": "REQ-5101", "rows": [
        {"criterion": "Criterion 1", "what_the_records_show": "Seen.", "source": "the documents seen", "mark": "met"}],
        "proposal": "for the hiring manager, every criterion met"})
    assert sc["draft"]["requisition_id"] == "REQ-5101"
    assert get(client, "/candidates/CAN-5201/screening")["drafts_on_file"] == {"screening_summaries": 1}
    post(client, "/candidates/CAN-5201/screening-summaries", {"rows": [], "proposal": "x"}, 422)
    post(client, "/requisitions/REQ-5199/checks", {"rows": [{"rule": "RQ-1", "what_the_requisition_shows": "x",
                                                             "mark": "met"}], "proposal": RQ_P}, 404)


RQ_P = "for the HR business partner, every rule met"


def test_putting_people_back_leaves_a_draft_of_another_system_alone(client, store):
    post(client, "/requisitions/REQ-5101/checks", {"rows": [{"rule": "RQ-1", "what_the_requisition_shows": "x",
                                                             "mark": "met"}], "proposal": RQ_P})
    other = client.post("/receivables/customers/CUS-601/credit-reviews", headers=H, json={
        "rows": [{"check": "request", "what_the_records_show": "x", "mark": "met"}],
        "proposal": "for the credit controller, every rule met"})
    client.post("/admin/reset/people", headers=H)
    assert "check_drafts" not in store.data["pp_requisitions"]["REQ-5101"]
    if other.status_code == 200:
        req = next(x for x in store.data["ar_credit_requests"].values() if x["customer_id"] == "CUS-601"
                   and x["state"] == "open")
        assert len(req.get("review_drafts", [])) == 1


def test_every_case_of_the_area_file_is_in_the_scenarios_file():
    import re
    area = design_notes(ROOT.parent / "hr" / "spec" / "01-hiring-and-onboarding.md")
    page = (ROOT / "scenarios" / "people.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"\b(?:REQ-51\d{2}|CAN-52\d{2}|OFR-53\d{2})\b", area))
    assert ids and not sorted(i for i in ids if i not in page)


def on(client, day):
    """The company put back as it is on another date."""
    client.app.state.ctx.store.settings.company_today = date.fromisoformat(day)
    assert client.post("/admin/reset", headers=H).status_code == 200
    return client


def test_an_offer_that_starts_on_a_day_that_is_not_worked_says_so(client, store):
    offer = store.data["pp_offers"]["OFR-5301"]
    offer["start_date"] = "2027-01-02"  # after the earliest start, 29 Dec 2026, and the sixth day of the week
    _, m, _ = read(client, "/offers/OFR-5301/check")
    row = m["OF-4 start date"]
    assert row["standing"] == "not met"
    assert row["sentence"].endswith("and 2 Jan 2027 is on or after it but is not a working day.")


def test_the_offers_start_on_a_working_day_on_every_date(client):
    for day in ("2026-12-25", "2027-01-02", "2027-01-31", "2027-02-28", "2028-02-13", "2028-12-31"):
        c = on(client, day)
        for _ in range(3):
            assert c.post("/admin/simulate/offer-drafted", headers=H).status_code == 200
        for oid in ("OFR-5301", "OFR-5302", "OFR-5303", "OFR-5305", "OFR-5370", "OFR-5371", "OFR-5372"):
            _, m, _ = read(c, f"/offers/{oid}/check")
            assert m["OF-4 start date"]["standing"] == "met", (day, oid, m["OF-4 start date"]["sentence"])
        _, m, _ = read(c, "/offers/OFR-5304/check")
        assert m["OF-4 start date"]["standing"] == "disagree", day


def offer_check(client, oid):
    post(client, f"/offers/{oid}/checks", {
        "rows": [{"rule": "OF-1 requisition", "what_the_offer_shows": "As the system gives it.", "source": "the offer", "mark": "met"}],
        "letter": "A covering note.", "proposal": "for the HR business partner to approve, the offer agrees with the rules"})


@pytest.mark.parametrize("name", ["\u200b", "\u3164", " \u200b\u2060 ", "\ufe0f", "\u034f", "\u180b", "\u17b4", "\U000e0100", "-", "."])
def test_a_letter_is_not_sent_by_a_name_that_shows_nothing(client, store, name):
    offer_check(client, "OFR-5301")
    said = post(client, "/offers/send-letter", {"offer_id": "OFR-5301", "sent_by": name}, 422)
    assert "a name is needed: the HR business partner who approved the offer. Nothing was sent." in json.dumps(said)
    assert store.data["pp_offers"]["OFR-5301"]["state"] == "ready to send"


def test_each_candidate_holds_one_drafted_offer(client, store):
    made = [client.post("/admin/simulate/offer-drafted", headers=H).json()["item_id"] for _ in range(3)]
    assert sorted(store.data["pp_offers"][i]["candidate_id"] for i in made) == ["CAN-5214", "CAN-5215", "CAN-5216"]
    refused = client.post("/admin/simulate/offer-drafted", headers=H)
    assert refused.status_code == 409 and refused.json()["detail"].endswith("No offer was drafted.")
    assert "OFR-5373" not in store.data["pp_offers"]


def test_a_second_offer_to_a_candidate_for_the_same_requisition_is_not_sent(client, store):
    offers = store.data["pp_offers"]
    offers["OFR-5390"] = {**copy.deepcopy(offers["OFR-5301"]), "id": "OFR-5390"}
    for oid in ("OFR-5301", "OFR-5390"):
        offer_check(client, oid)
    post(client, "/offers/send-letter", {"offer_id": "OFR-5301", "sent_by": "Dorian Elsdon"})
    said = post(client, "/offers/send-letter", {"offer_id": "OFR-5390", "sent_by": "Dorian Elsdon"}, 409)
    assert "OFR-5301" in said["detail"] and said["detail"].endswith("is awaiting response. Nothing was sent.")
    assert offers["OFR-5390"]["state"] == "ready to send"


def test_a_starters_right_to_work_is_the_same_on_the_application_and_the_onboarding(client):
    screening = get(client, "/candidates/CAN-5221/screening")
    assert screening["application"]["right_to_work_category"] == "work permit, expiry date held"
    assert '"work permit, expiry date held"' in json.dumps(get(client, "/onboarding/ONB-5402/readiness")).replace('\\"', '"')
