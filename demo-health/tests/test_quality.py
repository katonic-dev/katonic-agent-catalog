"""The quality system: incident reports with the incident framework, audit samples with the audit standards, credentialing
files with the privileges register and the privileges rules, and the patient and staff guide. Every right answer of
scenarios/quality.md proved against the service, every refusal, the limits, reset and the arrivals of a report and of a request."""
import copy
from datetime import date
from pathlib import Path

from health_demo.seed import build_all
from health_demo.seed_revenue import BILLING_RULES, PAYER_RULES
from health_demo.systems.quality import clock_of, passed_text
from conftest import H, TODAY

TODAY_D = date.fromisoformat(TODAY)
ROOT = Path(__file__).resolve().parent.parent
ALL_OPS = {"get_incident_framework", "list_incident_reports", "get_incident_report", "get_incident_review_case",
           "list_incident_reviews", "save_incident_review", "get_audit_standards", "list_audit_samples", "get_audit_sample",
           "get_audit_sample_check", "list_audit_checks", "save_audit_check", "get_privileges_rules", "list_privileges",
           "list_credentialing_files", "get_credentialing_file", "get_credentialing_check", "list_credentialing_checks",
           "save_credentialing_check", "search_patient_guide", "get_guide_section",
           # Complaint Acknowledgement Preparation
           "get_complaints_procedure", "list_complaints", "get_complaint_acknowledgement_check", "list_complaint_acknowledgements", "save_complaint_acknowledgement",
           # Medical Device Recall Check
           "get_recall_rules", "list_devices", "list_recall_notices", "get_device_recall_check", "list_device_recall_checks", "save_device_recall_check"}
CHANGES = {"decide_privileges_request", "set_incident_harm_level", "record_candour_conversation", "send_board_report",
           "send_complaint_acknowledgement"}
DRAFTS = {"save_incident_review", "save_audit_check", "save_credentialing_check", "save_complaint_acknowledgement", "save_device_recall_check"}
CLOSE = "for the patient safety manager, review and close"


def get(client, path, status=200):
    r = client.get(f"/quality{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/quality{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def review(client, iid):
    return get(client, f"/incidents/{iid}/review")["added_by_the_organisation"]


def rows(client, iid):
    return {m["item"]: m for m in review(client, iid)["review_rows"]}


def audit(client, aid):
    return get(client, f"/audit-samples/{aid}/check")["added_by_the_organisation"]


def standards(client, aid):
    return {s["standard"]: s for s in audit(client, aid)["standards"]}


def result(client, aid):
    return {(x["record"], x["standard"]): x for x in audit(client, aid)["results"]}


def cred(client, cid):
    return get(client, f"/credentialing-files/{cid}/check")["added_by_the_organisation"]


def items(client, cid):
    return {m["item"]: m for m in cred(client, cid)["requirement_measures"]}


# ------------------------------------------------------------------ operations, rules, plain reads
def test_a_last_date_that_passed_at_a_weekend_is_given_without_a_count():
    clock = clock_of("2026-12-11", 10, "2026-12-27")  # the last date is Friday 25 Dec 2026 and the day is a Sunday
    assert clock["last_date"] == "2026-12-25" and clock["passed"] and clock["working_days_past"] == 0
    assert passed_text(clock) == "passed, with no working day since"
    assert passed_text(clock_of("2026-12-11", 10, "2026-12-28")) == "passed 1 working day ago"


def test_the_operations_and_their_summaries(client):
    doc = client.get("/quality/openapi.json").json()
    ops = {op["operationId"]: (m, op["summary"]) for item in doc["paths"].values() for m, op in item.items()}
    assert set(ops) == ALL_OPS | CHANGES
    assert {n for n, (m, _) in ops.items() if m == "post"} == DRAFTS | CHANGES
    assert all(ops[n][1].endswith("(draft)") for n in DRAFTS)
    assert all(ops[n][1].endswith("(change)") for n in CHANGES)


def test_the_rules(client):
    f = get(client, "/incident-framework")
    assert [r["id"] for r in f["items"]] == [f"IF-{n}" for n in range(1, 10)]
    assert f["harm_levels"] == ["none", "low", "moderate", "severe", "death"] and "pressure ulcer" in f["categories"]
    s = get(client, "/audit-standards")
    assert [r["id"] for r in s["items"]] == [f"AS-{n}" for n in range(1, 10)]
    assert s["targets_percent"]["AS-6"] == 80 and s["audits"]["medicines reconciliation"] == ["AS-6", "AS-7"]
    c = get(client, "/privileges-rules")
    assert [r["id"] for r in c["items"]] == [f"CP-{n}" for n in range(1, 10)]
    cp4 = c["items"][3]["text"]
    assert "(28 Feb 2027)" in cp4 and "(1 Mar 2027)" in cp4 and "on or after 30 Nov 2024" in c["items"][4]["text"]
    assert {r["procedure_code"]: r["minimum_cases"] for r in c["privileges_table"]} == {
        "HX-PE420": 50, "HX-PE425": 75, "HX-PK210": 30, "HX-PC150": 50, "HX-PS610": 40}


def test_the_plain_reads_answer_with_the_id_and_hold_nothing_worked_out(client):
    r = get(client, "/incidents/inc-9101")
    assert r["id"] == "INC-9101" and r["drafts_on_file"] == {"incident_reviews": 0} and "added_by_the_organisation" not in r
    assert get(client, "/audit-samples/AUD-9201")["drafts_on_file"] == {"audit_checks": 0}
    assert get(client, "/credentialing-files/CRD-9301")["drafts_on_file"] == {"credentialing_checks": 0}
    assert get(client, "/incidents/INC-9105")["patient_id"] is None


def test_a_record_not_held_answers_404_with_the_id(client):
    for path, kind, ident in (("/incidents/INC-9199/review", "incident report", "INC-9199"),
                              ("/audit-samples/AUD-9299/check", "audit sample", "AUD-9299"),
                              ("/credentialing-files/CRD-9399/check", "credentialing file", "CRD-9399"),
                              ("/guide/GS-41", "guide section", "GS-41")):
        b = get(client, path, 404)
        assert b["detail"].startswith(f"No {kind} with id {ident}.") and b["applied"] is False
    assert post(client, "/incidents/INC-9199/reviews", {"rows": [row()], "proposal": CLOSE}, 404)["applied"] is False


def test_lists_and_a_search_that_matches_any_word(client):
    every = get(client, "/incidents")
    assert every["count"] == 11 and all("review_drafts" not in r for r in every["items"])
    assert [r["id"] for r in get(client, "/incidents?location_id=WRD-32")["items"]] == ["INC-9103", "INC-9113", "INC-9114", "INC-9116"]
    assert [r["id"] for r in get(client, "/incidents?location_id=WRD-32&category=fall")["items"]] == ["INC-9103", "INC-9113", "INC-9114"]
    assert [r["id"] for r in get(client, "/incidents?patient_id=PAT-1171")["items"]] == ["INC-9102"]
    assert [r["id"] for r in get(client, "/incidents?q=wristband zebra infusion")["items"]] == ["INC-9101", "INC-9102"]
    none = get(client, "/incidents?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The quality system holds no incident "
                                                       "report that matches.")
    assert get(client, "/credentialing-files?practitioner_id=PRC-201")["items"][0]["id"] == "CRD-9311"
    assert get(client, "/credentialing-files?state=open")["count"] == 5
    assert [(g["practitioner_id"], g["procedure_code"]) for g in get(client, "/privileges?practitioner_id=PRC-241")["items"]] == [
        ("PRC-241", "HX-PE420"), ("PRC-241", "HX-PE425")]
    assert get(client, "/privileges?practitioner_id=PRC-242")["count"] == 0


# ------------------------------------------------------------------ Incident Report Review
def test_inc_9101_a_candour_conversation_due_and_one_earlier_incident_counted(client):
    a = review(client, "INC-9101")
    m = {x["item"]: x for x in a["review_rows"]}
    assert [x["item"] for x in a["review_rows"]] == ["actuality", "harm by the reporter", "harm by the reviewer", "timeline",
                                                     "contributing factors", "mitigating actions", "earlier incidents",
                                                     "candour", "serious incident report"]
    assert m["actuality"]["standing"] == "actual" and a["harm_differ_sentence"] is None
    assert m["harm by the reporter"]["standing"] == m["harm by the reviewer"]["standing"] == "recorded"
    assert [x["event"] for x in a["timeline"]] == ["occurred", "detected", "recorded", "reviewed"]
    assert [x["written_out"] for x in a["timeline"]] == ["23 Nov 2026 at 22:40", "24 Nov 2026 at 07:15", "24 Nov 2026 at 09:30",
                                                         "26 Nov 2026 at 15:00"]
    assert "PRC-213" in m["contributing factors"]["sentence"] and "two pump models" in m["contributing factors"]["sentence"]
    assert "25 Nov 2026" in m["mitigating actions"]["sentence"]
    e = a["earlier_incidents"]
    assert e["count"] == 1 and e["counted_ids"] == ["INC-9111"] and e["window_starts_written_out"] == "25 Aug 2026"
    by = {x["id"]: x for x in e["incidents"]}
    assert by["INC-9112"]["standing"] == "not counted" and by["INC-9112"]["days_before"] == 91  # must not fire
    assert by["INC-9112"]["occurred_on"] == "24 Aug 2026" and by["INC-9111"]["occurred_on"] == "21 Oct 2026"
    c = a["candour"]
    assert c["standing"] == "due" and c["facts"]["clock_starts"] == "24 Nov 2026"
    assert c["facts"]["last_date_written_out"] == "8 Dec 2026" and c["facts"]["working_days_left"] == 6
    assert a["serious_incident"]["standing"] == "does not apply"
    assert a["proposal_the_rules_give"] == "for the patient safety manager, a candour conversation due"


def test_inc_9102_a_near_miss_with_a_safeguarding_flag_starts_no_clock(client):
    a = review(client, "INC-9102")
    m = {x["item"]: x for x in a["review_rows"]}
    assert m["actuality"]["standing"] == "near miss"
    assert m["contributing factors"]["sentence"] == "no contributing factor recorded"
    assert m["candour"]["standing"] == "does not apply" and m["candour"]["rule"] == "IF-4"  # must not fire
    assert m["earlier incidents"]["standing"] == "not counted" and a["earlier_incidents"]["count"] == 0
    flag = m["PAT-1171 safeguarding"]
    assert flag["standing"] == "safeguarding flag" and flag["facts"]["flag_reason"] == (
        "an adult safeguarding plan is in place after concerns about care at home")
    assert a["proposal_the_rules_give"] == "for the patient safety manager, review and close"


def test_inc_9103_the_two_harm_levels_disagree(client):
    a = review(client, "INC-9103")
    m = {x["item"]: x for x in a["review_rows"]}
    assert m["harm by the reporter"]["standing"] == m["harm by the reviewer"]["standing"] == "disagree"
    assert "low by the reporter PRC-247" in a["harm_differ_sentence"] and "moderate by the reviewer PRC-214" in a["harm_differ_sentence"]
    assert "the X-ray report of 27 Nov 2026 records a wrist fracture" in m["harm by the reviewer"]["sentence"]
    c = a["candour"]
    assert c["facts"]["applies"] == "applies if the duty applies" and c["sentence"].startswith("If the duty applies")
    assert c["facts"]["last_date_written_out"] == "10 Dec 2026" and c["facts"]["working_days_left"] == 8
    e = a["earlier_incidents"]
    assert e["counted_ids"] == ["INC-9114", "INC-9113"] and e["window_starts_written_out"] == "28 Aug 2026"
    by = {x["id"]: x for x in e["incidents"]}
    assert by["INC-9114"]["occurred_on"] == "11 Sep 2026" and by["INC-9113"]["occurred_on"] == "11 Oct 2026"
    assert by["INC-9116"]["standing"] == "not counted" and "another category" in by["INC-9116"]["sentence"]
    assert m["contributing factors"]["sentence"] == "no contributing factor recorded"
    assert a["proposal_the_rules_give"] == "for the patient safety manager, the records disagree"


def test_inc_9104_a_serious_incident_detected_on_a_weekend(client):
    a = review(client, "INC-9104")
    s = a["serious_incident"]
    assert s["standing"] == "due" and s["facts"]["clock_starts"] == "29 Nov 2026"
    assert s["facts"]["last_date_written_out"] == "1 Dec 2026" and s["facts"]["working_days_left"] == 1
    c = a["candour"]
    assert c["standing"] == "due" and c["facts"]["last_date_written_out"] == "11 Dec 2026" and c["facts"]["working_days_left"] == 9
    assert a["earlier_incidents"]["count"] == 0
    assert a["proposal_the_rules_give"] == "for the patient safety manager, a serious incident to report"


def test_inc_9105_not_a_patient_the_framework_is_silent(client):
    a = review(client, "INC-9105")
    m = {x["item"]: x for x in a["review_rows"]}
    assert a["patient"] is None and a["person"] == "not a patient: a visitor"
    assert m["candour"]["standing"] == m["serious incident report"]["standing"] == "rules silent"
    assert "last_date" not in m["candour"]["facts"]
    assert a["framework_silent_sentence"].startswith("The incident framework covers harm to a patient (IF-1)")
    assert m["harm by the reviewer"]["standing"] == "not yet" and "not yet recorded" in m["harm by the reviewer"]["sentence"]
    assert a["timeline"][3]["written_out"] == "not yet reviewed"
    assert a["proposal_the_rules_give"] == "for the patient safety manager, the framework is silent"


def test_inc_9115_the_candour_clock_done_right(client):
    c = review(client, "INC-9115")["candour"]
    assert c["standing"] == "met" and c["facts"]["clock_starts"] == "31 Oct 2026"
    assert c["facts"]["last_date_written_out"] == "13 Nov 2026" and "5 Nov 2026" in c["sentence"]


# ------------------------------------------------------------------ Clinical Audit Sample Check
def test_the_clock_run_starts_the_samples_marked_ready(client):
    b = get(client, "/audit-samples?ready_only=true")
    assert [s["id"] for s in b["items"]] == ["AUD-9201", "AUD-9202", "AUD-9203", "AUD-9204", "AUD-9205"]
    assert b["clock"]["today_is_a_first_working_day"] is False
    assert b["clock"]["next_first_working_day_written_out"] == "1 Dec 2026"
    assert get(client, "/audit-samples/AUD-9212")["state"] == "drawn"
    assert get(client, "/audit-samples?state=checked and closed")["items"][0]["id"] == "AUD-9211"
    from health_demo.systems.quality_audit import first_working_day
    assert first_working_day(2027, 8) == date(2027, 8, 2)


def test_aud_9201_consent_a_standard_below_target(client):
    s = standards(client, "AUD-9201")
    assert s["AS-1"]["records_by_result"] == {
        "compliant": ["AUD-9201-1 (PAT-1174)", "AUD-9201-2 (PAT-1175)", "AUD-9201-4 (PAT-1177)", "AUD-9201-5 (PAT-1178)"],
        "missing": ["AUD-9201-3 (PAT-1176)"], "not applicable": ["AUD-9201-6 (PAT-1179)"]}
    assert (s["AS-1"]["percentage"], s["AS-1"]["target_met"]) == (80.0, False)
    assert s["AS-2"]["records_by_result"]["not compliant"] == ["AUD-9201-4 (PAT-1177)"] and s["AS-2"]["percentage"] == 60.0
    assert "the risks section blank" in result(client, "AUD-9201")[("AUD-9201-4", "AS-2")]["sentence"]
    assert s["AS-3"]["percentage"] == 80.0 and s["AS-3"]["records_by_result"]["missing"] == ["AUD-9201-3 (PAT-1176)"]
    assert audit(client, "AUD-9201")["proposal_the_rules_give"] == "for the clinical audit lead, a standard below target"


def test_aud_9202_observations_a_document_not_final(client):
    s, r = standards(client, "AUD-9202"), result(client, "AUD-9202")
    assert [r[(f"AUD-9202-{n}", "AS-4")]["figure"] for n in range(1, 6)] == ["11 h 00", "12 h 00", "15 h 30", "8 h 00", "10 h 15"]
    assert r[("AUD-9202-2", "AS-4")]["result"] == "compliant"  # 12 h 00 exactly keeps it: must not fire
    assert r[("AUD-9202-3", "AS-4")]["result"] == "not compliant"
    assert "12 Nov 2026 at 20:00 to 13 Nov 2026 at 11:30" in r[("AUD-9202-3", "AS-4")]["sentence"]
    assert (s["AS-4"]["percentage"], s["AS-4"]["target_met"]) == (80.0, False)
    assert r[("AUD-9202-2", "AS-5")]["result"] == "compliant" and r[("AUD-9202-2", "AS-5")]["figure"] == "40 minutes"
    assert r[("AUD-9202-4", "AS-5")]["result"] == "unclear" and "preliminary" in r[("AUD-9202-4", "AS-5")]["sentence"]
    assert s["AS-5"]["records_by_result"]["not applicable"] == ["AUD-9202-1 (PAT-1180)", "AUD-9202-3 (PAT-1182)",
                                                                 "AUD-9202-5 (PAT-1184)"]
    assert (s["AS-5"]["percentage"], s["AS-5"]["target_met"]) == (50.0, False) and "may change" in s["AS-5"]["sentence"]
    assert audit(client, "AUD-9202")["proposal_the_rules_give"] == "back to the ward, a document not final"


def test_aud_9203_reconciliation_exactly_on_the_limits(client):
    a = audit(client, "AUD-9203")
    s, r = {x["standard"]: x for x in a["standards"]}, {(x["record"], x["standard"]): x for x in a["results"]}
    assert [r[(f"AUD-9203-{n}", "AS-6")]["figure"] for n in range(1, 6)] == ["18 h 00", "24 h 00", "26 h 15", "9 h 00", "20 h 00"]
    assert r[("AUD-9203-2", "AS-6")]["result"] == "compliant"  # 24 h 00 exactly: must not fire
    assert r[("AUD-9203-3", "AS-6")]["result"] == "not compliant" and r[("AUD-9203-6", "AS-6")]["result"] == "not applicable"
    assert "12 h 00" in r[("AUD-9203-6", "AS-6")]["sentence"]
    assert (s["AS-6"]["percentage"], s["AS-6"]["target_met"]) == (80.0, True)  # exactly on the target meets it
    assert (s["AS-7"]["percentage"], s["AS-7"]["target_met"]) == (100.0, True)
    assert [f["item"] for f in a["flags"]] == ["PAT-1186 vulnerability"] and a["flags"][0]["facts"]["flag_reason"] == (
        "lives alone, aged over 80")
    assert a["proposal_the_rules_give"] == "for the clinical audit lead, every standard on or above target"


def test_aud_9204_two_records_disagree(client):
    a = audit(client, "AUD-9204")
    s, r = {x["standard"]: x for x in a["standards"]}, {(x["record"], x["standard"]): x for x in a["results"]}
    d = r[("AUD-9204-2", "AS-6")]
    assert d["result"] == "disagree"
    assert [(x["recorded_in"], x["figure"], x["result"]) for x in d["facts"]["results_by_record"]] == [
        ("the pharmacy system", "22 h 00", "compliant"), ("the ward's electronic record", "27 h 00", "not compliant")]
    assert [r[(f"AUD-9204-{n}", "AS-6")]["figure"] for n in (1, 3, 4)] == ["16 h 00", "20 h 30", "11 h 00"]
    assert [(x["by"], x["percentage"], x["target_met"]) for x in s["AS-6"]["percentage_by_record"]] == [
        ("the pharmacy system", 100.0, True), ("the ward's electronic record", 75.0, False)]
    assert s["AS-6"]["percentage"] is None and s["AS-7"]["percentage"] == 100.0
    assert a["proposal_the_rules_give"] == "for the clinical audit lead, the records disagree"


def test_aud_9205_a_form_signed_for_the_patient_the_standards_are_silent(client):
    a = audit(client, "AUD-9205")
    s, r = {x["standard"]: x for x in a["standards"]}, {(x["record"], x["standard"]): x for x in a["results"]}
    assert r[("AUD-9205-3", "AS-3")]["result"] == "rules silent"
    assert "holds nothing on a form signed for the patient by another person" in r[("AUD-9205-3", "AS-3")]["sentence"]
    assert s["AS-3"]["percentage"] is None and "cannot be told" in s["AS-3"]["sentence"]
    assert s["AS-3"]["records_by_result"]["compliant"] == ["AUD-9205-1 (PAT-1175)", "AUD-9205-2 (PAT-1177)", "AUD-9205-4 (PAT-1179)"]
    assert (s["AS-1"]["percentage"], s["AS-2"]["percentage"]) == (100.0, 100.0)
    assert [f["item"] for f in a["flags"]] == ["PAT-1190 vulnerability"]
    assert a["proposal_the_rules_give"] == "for the clinical audit lead, the standards are silent"


def test_the_table_rows_never_start_a_records_cell_with_a_dash_but_an_empty_one(client):
    for aid in ("AUD-9201", "AUD-9202", "AUD-9203", "AUD-9204", "AUD-9205"):
        for row_ in audit(client, aid)["table_rows"]:
            assert row_["records"] == "-" or row_["records"].startswith("AUD-92"), (aid, row_)


# ------------------------------------------------------------------ Credentialing and Privileges Check
def test_crd_9301_every_requirement_met_on_the_limits(client):
    a = cred(client, "CRD-9301")
    m = {x["item"]: x for x in a["requirement_measures"]}
    assert a["requirement_measures"][0]["item"] == "the privileges asked" and a["requirement_measures"][0]["standing"] == "recorded"
    assert m["registration"]["standing"] == "met" and m["registration"]["facts"]["expires_on"] == "2028-01-04"
    assert m["indemnity"]["standing"] == "met" and "1 Mar 2027" in m["indemnity"]["sentence"]  # the 91st day: must not fire
    assert "91st day" in m["indemnity"]["sentence"] and a["within_90_days"] == []
    cp5 = {x["facts"]["procedure_code"]: x for x in a["requirement_measures"] if x["rule"] == "CP-5"}
    assert (cp5["HX-PE420"]["facts"]["cases_in_window"], cp5["HX-PE420"]["standing"]) == (132, "met")
    assert (cp5["HX-PE425"]["facts"]["cases_in_window"], cp5["HX-PE425"]["facts"]["difference"]) == (75, 0)  # must not fire
    assert cp5["HX-PE425"]["standing"] == "met"
    q = m["a certificate in endoscopic ultrasound"]
    assert q["standing"] == "not a privilege" and "no privilege was asked or granted" in q["sentence"]
    assert a["standing_by_rule"]["CP-7"] == a["standing_by_rule"]["CP-8"] == "does not apply"
    assert a["proposal_the_rules_give"] == "for the credentials committee, every requirement met"


def test_crd_9302_three_cases_short(client):
    a = cred(client, "CRD-9302")
    m = {x["item"]: x for x in a["requirement_measures"]}
    k = m["case numbers for knee joint replacement (HX-PK210)"]["facts"]
    assert (k["cases_in_window"], k["cases_before_window"], k["difference"]) == (27, 14, -3)
    assert m["registration"]["standing"] == "within 90 days" and "13 Feb 2027" in m["registration"]["sentence"]
    assert m["supervised period"]["standing"] == "met" and "13 Apr 2028" in m["supervised period"]["sentence"]
    assert m["references"]["standing"] == "met"
    assert a["proposal_the_rules_give"] == "for the credentials committee, a requirement not met"


def test_crd_9303_indemnity_ended_and_a_certificate_expiring_today(client):
    a = cred(client, "CRD-9303")
    m = {x["item"]: x for x in a["requirement_measures"]}
    assert m["indemnity"]["standing"] == "not met" and m["indemnity"]["facts"]["days_since_expiry"] == 12
    assert "18 Nov 2026" in m["indemnity"]["sentence"]
    assert m["resuscitation training"]["standing"] == "within 90 days"  # in date on its expiry day: must not fire
    assert m["resuscitation training"]["facts"]["in_date"] is True and "30 Nov 2026" in m["resuscitation training"]["sentence"]
    assert "22 Jul 2028" in m["registration"]["sentence"]
    assert a["proposal_the_rules_give"] == "back to the practitioner, documents to send"


def test_crd_9304_the_registration_records_disagree(client):
    a = cred(client, "CRD-9304")
    m = {x["item"]: x for x in a["requirement_measures"]}
    s = m["registration"]["sentence"]
    assert m["registration"]["standing"] == "disagree"
    assert "expires 18 Jun 2027 by the file's copy" in s and "expires 20 Dec 2026 by the check of the Council's register" in s
    assert "27 Nov 2026" in s and "Active today by either record." in s
    assert a["proposal_the_rules_give"] == "for the medical staffing officer, the records disagree"


def test_crd_9305_a_registration_in_another_country_the_rules_are_silent(client):
    a = cred(client, "CRD-9305")
    m = {x["item"]: x for x in a["requirement_measures"]}
    assert m["registration"]["standing"] == "rules silent" and "Calvara Medical Board" in m["registration"]["sentence"]
    assert m["supervised period"]["standing"] == "met" and m["references"]["standing"] == "met"
    assert a["proposal_the_rules_give"] == "for the medical staffing officer, the rules are silent"


# ------------------------------------------------------------------ the saves
def row(mark="recorded"):
    return {"point": "timeline", "what_the_records_show": "In order.", "rule": "IF-5", "source": "INC-9101", "mark": mark}


def test_a_review_saved_is_a_draft_that_changes_nothing(client, store):
    before = copy.deepcopy(store.data["ql_incidents"]["INC-9101"])
    b = post(client, "/incidents/INC-9101/reviews", {"rows": [row("Recorded.")],
                                                     "proposal": "Proposal: For the patient safety manager, a candour conversation due."})
    assert b["draft"]["version"] == 1 and b["draft"]["proposal"] == "for the patient safety manager, a candour conversation due"
    assert b["draft"]["rows"][0]["mark"] == "recorded"
    post(client, "/incidents/INC-9101/reviews", {"rows": [row("graded")], "proposal": CLOSE}, 422)
    post(client, "/incidents/INC-9101/reviews", {"rows": [row()], "proposal": "for the patient safety manager, graded moderate"}, 422)
    post(client, "/incidents/INC-9101/reviews", {"rows": [], "proposal": "for the patient safety manager, review and close"}, 422)
    assert get(client, "/incidents/INC-9101")["drafts_on_file"] == {"incident_reviews": 1}
    assert get(client, "/incidents/INC-9101/reviews")["count"] == 1
    held = {k: v for k, v in store.data["ql_incidents"]["INC-9101"].items() if k != "review_drafts"}
    assert held == before


def test_the_audit_and_credentialing_saves(client):
    a = post(client, "/audit-samples/AUD-9203/checks", {"rows": [
        {"standard": "AS-6", "records": "AUD-9203-1 (PAT-1185)", "what_the_records_show": "18 h 00.", "mark": "compliant"},
        {"standard": "AS-6", "what_the_records_show": "80.0% against 80%.", "mark": "Target met"}],
        "proposal": "for the clinical audit lead, every standard on or above target"})
    assert a["draft"]["version"] == 1 and get(client, "/audit-samples/AUD-9203/checks")["count"] == 1
    post(client, "/audit-samples/AUD-9203/checks", {"rows": [{"standard": "AS-6", "what_the_records_show": "x",
                                                             "mark": "passed"}], "proposal": "back to the ward, a document not final"}, 422)
    c = post(client, "/credentialing-files/CRD-9301/checks", {"rows": [
        {"requirement": "the privileges asked", "what_the_file_shows": "Renewal.", "mark": "recorded"},
        {"requirement": "a certificate in endoscopic ultrasound", "what_the_file_shows": "Held.", "rule": "CP-6",
         "mark": "not a privilege"}], "proposal": "for the credentials committee, every requirement met"})
    assert c["draft"]["version"] == 1
    post(client, "/credentialing-files/CRD-9301/checks", {"rows": [{"requirement": "x", "what_the_file_shows": "x",
                                                                   "mark": "granted"}], "proposal": "for the credentials committee, every requirement met"}, 422)
    assert get(client, "/privileges?practitioner_id=PRC-241")["count"] == 2


# ------------------------------------------------------------------ Patient and Staff Guide Q&A
def guide(client):
    return {s["id"]: s for s in get(client, "/guide")["items"]}


def test_the_guide_lists_every_section_and_a_search_matches_any_word(client):
    g = get(client, "/guide")
    assert [s["id"] for s in g["items"]] == [f"GS-{n}" for n in range(1, 41)]
    assert [s["id"] for s in get(client, "/guide?q=interpreter")["items"]] == ["GS-5", "GS-6"]
    assert [s["id"] for s in get(client, "/guide?q=instalments zebra")["items"]] == ["GS-31"]
    none = get(client, "/guide?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. No section of the patient and staff "
                                                       "guide matches.")
    assert get(client, "/guide/gs-2")["title"] == "Visiting hours on the wards"


def test_the_guide_answers_as_the_area_file_gives(client):
    g = guide(client)
    assert "11:00 to 20:00 every day" in g["GS-2"]["text"] and "Up to 2 visitors" in g["GS-2"]["text"]
    assert "at least 48 hours" in g["GS-5"]["text"] and "at least 24 hours" in g["GS-6"]["text"]  # kept on purpose
    assert "USD 2.00 for each hour" in g["GS-8"]["text"]
    assert "acknowledge the complaint within 3 working days and reply within 25 working days" in g["GS-10"]["text"]
    assert "Meridia Health Complaints Office" in g["GS-11"]["text"]
    assert "A balance of exactly USD 200.00 can be paid in instalments." in g["GS-31"]["text"]
    assert "10th working day after the day we learned" in g["GS-22"]["text"] and "near miss" in g["GS-21"]["text"]


def test_three_sections_copy_the_revenue_rules_word_for_word(client):
    g = guide(client)
    rule = {rid: text for rid, _, text in BILLING_RULES + PAYER_RULES}
    bl2 = ". ".join(rule["BL-2"].split(". ")[:2]) + "."
    assert g["GS-30"]["text"] == (f"Your bill lists each service, the amount charged, what your payer paid and what you owe. "
                                  f"{rule['BL-1']} {bl2} {rule['BL-6']}")
    assert g["GS-31"]["text"] == f"{rule['BL-3']} To set up a plan, contact the billing team."
    assert g["GS-33"]["text"].endswith(f"A request the payer has pended stays open and is not refused. {rule['PR-8']}")
    assert rule["PR-9"].startswith("A request the payer has pended stays open and is not refused.")


def test_no_section_answers_what_the_guide_does_not_say(client):
    g = guide(client)
    text = {sid: s["text"].lower() for sid, s in g.items()}
    for sid, t in text.items():
        for word in ("badge", "concession", "anonymous", "without giving", "blood-thinning", "blood thinning"):
            assert word not in t, (sid, word)
    assert [sid for sid, t in text.items() if "visiting" in t or "visiting" in g[sid]["title"].lower()] == ["GS-2", "GS-3"]
    assert [sid for sid, t in text.items() if "instalment" in t] == ["GS-31"]
    assert [sid for sid, t in text.items() if "parking" in t] == ["GS-8"]
    assert [sid for sid, t in text.items() if "prior authorisation" in t] == ["GS-33"]
    assert [sid for sid, t in text.items() if "complaint" in t] == ["GS-10", "GS-11", "GS-12"]


# ------------------------------------------------------------------ arrivals, reset, another date
def test_an_incident_arrives_and_is_reviewed(client, store):
    first = client.post("/admin/simulate/incident-reported", headers=H).json()
    assert first["item_id"] == "INC-9170" and "Review incident report INC-9170." in first["message"]
    a = review(client, "INC-9170")
    assert a["proposal_the_rules_give"] == "for the patient safety manager, review and close"
    assert client.post("/admin/simulate/incident-reported", headers=H).json()["item_id"] == "INC-9171"
    assert review(client, "INC-9171")["earlier_incidents"]["counted_ids"] == ["INC-9114", "INC-9113", "INC-9103"]
    assert review(client, "INC-9103")["earlier_incidents"]["count"] == 2  # an arrival comes after the cases and changes none
    client.post("/admin/reset/quality", headers=H)
    assert store.data == build_all(TODAY_D)


def test_a_privileges_request_arrives_and_is_checked(client, store):
    first = client.post("/admin/simulate/privileges-request", headers=H).json()
    assert first["item_id"] == "CRD-9370" and "Check credentialing file CRD-9370." in first["message"]
    assert cred(client, "CRD-9370")["proposal_the_rules_give"] == "for the credentials committee, every requirement met"
    second = client.post("/admin/simulate/privileges-request", headers=H).json()
    assert second["item_id"] == "CRD-9371"
    assert cred(client, "CRD-9371")["proposal_the_rules_give"] == "for the credentials committee, every requirement met"
    client.post("/admin/reset/quality", headers=H)
    assert store.data == build_all(TODAY_D)


def test_another_organisation_date_builds_and_moves_the_rule_dates():
    d = build_all(date(2027, 8, 17))
    assert "(15 Nov 2027)" in d["ql_privileges_rules"]["CP-4"]["text"] and "17 Aug 2025" in d["ql_privileges_rules"]["CP-5"]["text"]
    assert d["ql_incidents"]["INC-9101"]["occurred_at"] == "2027-08-10T22:40"


# ------------------------------------------------------------------ the scenarios section and the note
def test_the_scenarios_section_and_the_note():
    text = (ROOT / "scenarios" / "quality.md").read_text(encoding="utf-8")
    assert text.startswith("## Quality (system: quality)")
    for figure in ("8 Dec 2026", "6 working days", "1 Dec 2026", "80.0%", "60.0%", "50.0%", "75.0%", "15 h 30", "26 h 15",
                   "13 Feb 2027", "13 Apr 2028", "18 Jun 2027", "20 Dec 2026", "INC-9170", "CRD-9370", "GS-40"):
        assert figure in text, figure
    assert "| quality | /quality |" in (ROOT / "scenarios" / "quality-readme.md").read_text(encoding="utf-8")
