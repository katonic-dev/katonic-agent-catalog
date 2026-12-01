"""The workflow forms of the legal front door desk (legal group 3), held to this company's legal system: Legal Request
Triage, Data Subject Request Preparation and IP Renewal Check.

../legal/agents/<agent>/workflow/step.py is the logic of each form's Code steps. These tests read each case from this
service at company date 2026-11-30 through the operation the workflow's Tool step calls, and hold the step to the draft
and the reply scenarios/legal-front.md gives, to refusing a read that does not hang together before anything is saved,
and to the text of each Code step. No form has a model step: the part a model would play is played by right reads, by
reads changed so that they do not hang together, and by one well-formed read that is wrong. The checks every form makes
are in workflow_steps_legal_front.py; the ones here are each form's own.

The module is skipped when the agent folders are not next to this copy of the company.
"""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_legal_front as w

FORMS = [a for a in w.KINDS if w.present(a)]
if not FORMS:
    pytest.skip("the legal front door desk's workflow folders are not next to this copy of the company", allow_module_level=True)
CASES = [(a, i) for a in FORMS for i in w.KINDS[a]["cases"]]


@pytest.fixture()
def client():
    return TestClient(create_app(make_env()))


# ---------------------------------------------------------------- what every form holds

@pytest.mark.parametrize("agent", FORMS)
def test_the_step_file_uses_the_standard_library_only(agent):
    w.check_the_step_file_uses_the_standard_library_only(agent)


@pytest.mark.parametrize("agent", FORMS)
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent):
    w.check_every_code_step_holds_the_functions_of_the_step_file_unchanged(agent)


@pytest.mark.parametrize("agent", FORMS)
def test_a_code_step_takes_a_tool_steps_output_whole(agent):
    w.check_a_code_step_takes_a_tool_steps_output_whole(agent)


@pytest.mark.parametrize("agent", FORMS)
def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(agent):
    w.check_the_readme_names_every_code_step_and_says_how_far_it_was_run(agent)


@pytest.mark.parametrize("agent", FORMS)
def test_the_proposals_here_are_the_ones_scenarios_gives(client, agent):
    w.check_the_proposals_here_are_the_ones_scenarios_gives(client, agent)


@pytest.mark.parametrize("agent", FORMS)
def test_the_record_checks_of_the_tests_file_read_the_newest_versions_proposal(agent):
    w.check_the_record_checks_of_the_tests_file(agent)


@pytest.mark.parametrize("agent,ident", CASES, ids=lambda x: x)
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, ident):
    w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, agent, ident)


@pytest.mark.parametrize("agent", FORMS)
def test_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, agent):
    w.check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, agent)


@pytest.mark.parametrize("agent", FORMS)
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, agent)


@pytest.mark.parametrize("agent", FORMS)
def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, agent):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, agent)


@pytest.mark.parametrize("agent", FORMS)
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, agent)


@pytest.mark.parametrize("as_json", [False, True])
@pytest.mark.parametrize("agent", FORMS)
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, agent, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, agent, as_json)


@pytest.mark.parametrize("agent", FORMS)
def test_the_workflow_file_agrees_with_its_folder_and_its_trigger(agent):
    w.check_the_workflow_file_agrees_with_its_folder_and_its_trigger(agent)


# ---------------------------------------------------------------- Legal Request Triage

TRIAGE = "legal-request-triage"
DSR = "data-subject-request-preparation"
IP = "ip-renewal-check"


def needs(agent):
    if agent not in FORMS:
        pytest.skip("the %s workflow folder is not next to this copy of the company" % agent)
    return w.step(agent)


def test_triage_exactly_250000_goes_to_commercial_counsel_and_a_deadline_sooner_is_kept(client):
    s = needs(TRIAGE)
    body = s.save_body(w.read(client, "/request-triages/LRQ-9501"), "LRQ-9501")
    owner = next(r for r in body["rows"] if r["check"] == "Owner")
    assert owner["what_the_request_shows"].startswith("EMP-3441 Casimir Leathley") and "exactly the limit" in owner["what_the_request_shows"]
    sooner = s.save_body(w.read(client, "/request-triages/LRQ-9503"), "LRQ-9503")
    assert [r["mark"] for r in sooner["rows"]][3:] == ["sooner than the target", "control point"]
    assert "Control point: Open matters check, MAT-4403." in sooner["summary"]


def test_triage_each_item_missing_is_a_row_and_a_missing_row_out_of_place_is_refused(client):
    s = needs(TRIAGE)
    got = w.read(client, "/request-triages/LRQ-9502")
    assert [r["check"] for r in s.save_body(got, "LRQ-9502")["rows"]][1:3] == ["Missing, the yearly value", "Missing, the draft attached"]
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][3]["standing"] = "missing"
    assert "only a row of an item missing is marked missing" in w.stops(s.save_body, bad, "LRQ-9502")
    found = copy.deepcopy(got)
    found["added_by_the_company"]["rule_measures"][-1]["standing"] = "proposed"
    assert "neither nothing found nor control point" in w.stops(s.save_body, found, "LRQ-9502")


def test_triage_a_disagreement_gives_each_way_and_a_silence_says_so(client):
    s = needs(TRIAGE)
    got = w.read(client, "/request-triages/LRQ-9504")
    one_way = copy.deepcopy(got)
    row = next(r for r in one_way["added_by_the_company"]["rule_measures"] if r["item"] == "Response target")
    row["sentence"] = row["sentence"].split(";")[0] + "."
    assert "does not give each way" in w.stops(s.save_body, one_way, "LRQ-9504")
    silent = w.read(client, "/request-triages/LRQ-9505")
    assert [r["mark"] for r in s.save_body(silent, "LRQ-9505")["rows"]] == ["rules silent"] * 4 + ["nothing found"]
    row = silent["added_by_the_company"]["rule_measures"][2]
    row["sentence"] = "The owner is for the legal operations manager to choose."
    assert "does not say that the rules hold nothing" in w.stops(s.save_body, silent, "LRQ-9505")


def test_triage_an_arrival_is_triaged_like_any_request(client):
    """The arrival legal-request adds LRQ-9570, a complete NDA, and the workflow runs on the id its message names."""
    s = needs(TRIAGE)
    event = client.post("/admin/simulate/legal-request", headers=w.H).json()
    ident = s.find_request_id("Triage legal request %s." % event["item_id"])
    got = w.read(client, "/request-triages/%s" % ident)
    body = s.save_body(got, ident)
    assert ident == "LRQ-9570" and body["proposal"] == "for the legal operations manager, assign as proposed"
    assert w.post(client, "/request-triages/%s/reviews" % ident, body)["applied"] is True


# ---------------------------------------------------------------- Data Subject Request Preparation

def test_dsr_exactly_7_days_is_due_soon_and_the_rows_name_counts_and_no_contents(client):
    s = needs(DSR)
    got = w.read(client, "/data-subject-request-checks/DSR-4803")
    body = s.save_body(got, "DSR-4803")
    due = next(r for r in body["rows"] if r["check"] == "Due date")
    assert due["mark"] == "due soon" and "exactly 7 days" in due["what_the_records_show"]
    assert [r["mark"] for r in body["rows"]][-2:] == ["possible withholding", "possible withholding"]
    reply = s.render_reply(got, w.post(client, "/data-subject-request-checks/DSR-4803/reviews", body))
    assert "EMP-3445" in reply and "grievance record (1) names other people" in reply
    assert not [p["records"] for p in got["index"] if p["records"] in reply and p["count"] > 1 and not p["names_other_people"]], \
        "a kind of record is named only where a row is about it"


def test_dsr_no_record_is_gathered_before_identity_and_retention_only_on_an_erasure(client):
    s = needs(DSR)
    got = w.read(client, "/data-subject-request-checks/DSR-4802")
    assert [r["mark"] for r in s.save_body(got, "DSR-4802")["rows"]] == ["listed", "not verified", "within time", "nothing found"]
    gathered = copy.deepcopy(got)
    gathered["added_by_the_company"]["rule_measures"][3].update(standing="in scope", sentence="3 records in 1 system: people 3.")
    assert "records are given before identity is verified" in w.stops(s.save_body, gathered, "DSR-4802")
    erasure = w.read(client, "/data-subject-request-checks/DSR-4807")
    assert [r["mark"] for r in s.save_body(erasure, "DSR-4807")["rows"]][-2:] == ["kept by retention", "kept by retention"]
    access = copy.deepcopy(erasure)
    access["type"] = "access"
    assert "not for erasure" in w.stops(s.save_body, access, "DSR-4807")


def test_dsr_the_mailbox_and_the_form_each_way_and_neither_chosen(client):
    s = needs(DSR)
    got = w.read(client, "/data-subject-request-checks/DSR-4805")
    due = next(r for r in s.save_body(got, "DSR-4805")["rows"] if r["check"] == "Due date")
    assert due["mark"] == "disagree" and "2 Dec 2026" in due["what_the_records_show"] and "9 Dec 2026" in due["what_the_records_show"]
    chosen = copy.deepcopy(got)
    row = next(r for r in chosen["added_by_the_company"]["rule_measures"] if r["standing"] == "disagree")
    row["sentence"] = row["sentence"].replace(" Neither is chosen.", " The form is taken.")
    assert "does not say that neither is chosen" in w.stops(s.save_body, chosen, "DSR-4805")


def test_dsr_an_arrival_is_prepared_like_any_request(client):
    """The arrival data-subject-request adds DSR-4870 for EMP-3038, identity verified, no withholding."""
    s = needs(DSR)
    event = client.post("/admin/simulate/data-subject-request", headers=w.H).json()
    ident = s.find_request_id("Prepare data subject request %s." % event["item_id"])
    body = s.save_body(w.read(client, "/data-subject-request-checks/%s" % ident), ident)
    assert ident == "DSR-4870" and body["proposal"] == "for privacy counsel, ready to reply"
    assert w.post(client, "/data-subject-request-checks/%s/reviews" % ident, body)["applied"] is True


# ---------------------------------------------------------------- IP Renewal Check

def test_ip_the_run_for_today_is_in_date_order_and_leaves_out_92_days(client):
    s = needs(IP)
    got = w.read(client, "/ip-renewal-check?right=today")
    body = s.save_body(got, "today")
    assert body["right"] == "today"
    assert [(r["right"].split(",")[0] if not r["right"].startswith("Control") else r["right"], r["mark"]) for r in body["rows"]] == [
        ("IPR-4903", "in grace"), ("IPR-4902", "renew due"), ("IPR-4905", "disagree"), ("IPR-4901", "renew due"),
        ("IPR-4904", "nothing due"), ("Control point, IPR-4904", "control point"), ("IPR-4906", "rules silent")]
    assert "IPR-4911" not in s.render_reply(got, w.post(client, "/ip-renewal-check/reviews", body))
    assert s.find_right("Prepare the IP renewal check for today.") == "today"
    assert s.find_right("Prepare the IP renewal check for IPR-4901 today.") == "IPR-4901"


def test_ip_a_run_for_today_out_of_order_or_with_a_right_nothing_due_is_refused(client):
    s = needs(IP)
    got = w.read(client, "/ip-renewal-check?right=today")
    swapped = copy.deepcopy(got)
    for key in ("rights_read", "rights"):
        swapped[key][0], swapped[key][1] = swapped[key][1], swapped[key][0]
    rows = swapped["added_by_the_company"]["rule_measures"]
    rows[0], rows[1] = rows[1], rows[0]
    assert "not in the order of their earliest date" in w.stops(s.save_body, swapped, "today")
    plain = copy.deepcopy(got)
    plain["added_by_the_company"]["rule_measures"][1].update(standing="nothing due", sentence="Worked out 20 Dec 2026, nothing due.")
    assert "which is nothing due and holds no control point" in w.stops(s.save_body, plain, "today")
    one = w.read(client, "/ip-renewal-check?right=IPR-4901")
    assert w.stops(s.save_body, one, "today").startswith("The message asks for the IP renewal check of today")


def test_ip_a_right_held_by_a_person_needs_its_control_point_row(client):
    s = needs(IP)
    got = w.read(client, "/ip-renewal-check?right=IPR-4904")
    body = s.save_body(got, "IPR-4904")
    assert [r["mark"] for r in body["rows"]] == ["nothing due", "control point"]
    assert "Control point: IPR-4904, held in a person's name." in body["summary"]
    dropped = copy.deepcopy(got)
    dropped["added_by_the_company"]["rule_measures"].pop()
    assert "a control point row after each right held in a person's name" in w.stops(s.save_body, dropped, "IPR-4904")
