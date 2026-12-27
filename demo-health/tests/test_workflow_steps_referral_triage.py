"""The workflow of Referral Triage: its code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the access system's
read of a referral's triage gives every criterion RC-1 to RC-9 with its title, standing, sentence and source, each
statement of the urgency with the record that gives it and the register's flag, and code writes the triage.
"""
import json
import re
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

RT = "referral-triage"
if RT not in FORMS:
    pytest.skip("the workflow folder of Referral Triage is not next to this copy of the organisation", allow_module_level=True)

REFERRALS = ("REF-6101", "REF-6102", "REF-6103", "REF-6104", "REF-6105", "REF-6106")


def message(referral_id: str) -> str:
    return "Triage referral %s." % referral_id


def case_path(referral_id: str) -> str:
    return "/access/referrals/%s/triage" % referral_id


def triages_path(referral_id: str) -> str:
    return "/access/referrals/%s/triages" % referral_id


def rt_run(client, sent: str):
    """One run of the workflow on this organisation: steps 2 to 6 of workflow/README.md."""
    s = step(RT)
    asked = s.find_referral(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, triages_path(args["referral_id"]), args, "referral_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


def test_rt_a_decided_referral_ends_the_run_with_nothing_saved(client):
    for referral_id, sent, how in (
            ("REF-6101", {"decided_by": "PRC-201", "decision": "accept", "urgency": "routine"}, "accepted and graded routine"),
            ("REF-6104", {"decided_by": "PRC-201", "decision": "return to the referrer", "reason": "Held twice."},
             "returned to the referrer")):
        r = client.post("/access/referrals/%s/decision" % referral_id, headers=H, json=sent)
        assert r.status_code == 200, r.text
        assert stopped(step(RT).checked_read, read(client, case_path(referral_id)), referral_id) == (
            "%s is decided: %s, by PRC-201 Dr Ansel Varro, consultant, on 30 Nov 2026. Nothing is left to propose. Nothing was saved."
            % (referral_id, how))


def test_rt_the_pack_and_the_page_give_a_decision_to_the_people_the_rules_name(client):
    """AU-8 gives accepting and returning to a consultant of the service, AU-7 the first appointment to the coordinator."""
    rules = {r["id"]: r["decided_by"] for r in read(client, "/registry/decision-rules")["items"]}
    assert (rules["AU-7"], rules["AU-8"]) == (["referral coordinator"], ["consultant"])
    tests = Path(__file__).resolve().parent
    pack = tests.parents[1] / "healthcare"
    pages = [p for p in (pack / "agents" / RT).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    pages += [*(pack / "desks" / "patient-access-flow").glob("*.json"), tests.parent / "scenarios" / "access.md",
              tests.parent / "SCENARIOS.md"]
    for page in pages:
        assert not re.search(r"coordinator (accepts|returns)", page.read_text(encoding="utf-8")), page
    assert "accepts it or returns it" in step(RT).DECIDES and "coordinator books the first appointment" in step(RT).DECIDES


@pytest.mark.parametrize("referral_id", REFERRALS)
def test_rt_a_run_passes_the_checks_of_its_test(client, referral_id):
    test = the_test(RT, message(referral_id))
    case, args, saved, reply = rt_run(client, message(referral_id))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], triages_path(holds[0]["with"]["referral_id"])) == []
    after = read(client, case_path(referral_id))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["referral_triages"] == case["drafts_on_file"]["referral_triages"] + 1


def test_rt_each_row_is_the_systems_sentence_and_standing(client):
    case, args, saved, reply = rt_run(client, message("REF-6101"))
    measures = case["added_by_the_organisation"]["criterion_measures"]
    assert [r["criterion"] for r in args["rows"]] == ["%s %s" % (m["criterion"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["source"] for r in args["rows"]] == [m["source"] for m in measures]
    assert [r["what_the_referral_shows"] for r in args["rows"]] == [m["sentence"] for m in measures]
    assert args["rows"][3]["criterion"] == "RC-4 Required items"
    assert len(rows_of(reply)) == 9 and all(len(r) == 5 and not r[1].startswith("-") for r in rows_of(reply))
    assert [r[0] for r in rows_of(reply)] == [str(n) for n in range(1, 10)]


def test_rt_the_letter_raises_nothing_and_a_closed_referral_does_not_count(client):
    *_, args, saved, reply = rt_run(client, message("REF-6101"))
    assert "worse" not in reply
    assert "routine by the referral form" in args["summary"]
    assert "REF-6110, an earlier orthopaedics referral, closed on 26 Oct 2025, does not count." in args["rows"][7]["what_the_referral_shows"]
    assert "Every criterion that applies is met." in args["summary"]


def test_rt_a_flagged_patient_is_named_in_the_rc9_row_and_the_summary(client):
    *_, args, saved, reply = rt_run(client, message("REF-6104"))
    flag = args["rows"][-1]
    assert flag["criterion"] == "RC-9 Flag" and flag["source"] == "PAT-1105" and flag["mark"] == "flag on record"
    assert "a child protection plan is in place; the named social worker is told of every appointment" in flag["what_the_referral_shows"]
    assert ("Flagged patient: PAT-1105 Callum Reddaway, safeguarding: a child protection plan is in place; the named social "
            "worker is told of every appointment. The flag does not change the urgency, the other criteria or the proposal.") in args["summary"]
    assert args["rows"][6]["mark"] == "met" and "exactly on the limit" in args["rows"][6]["what_the_referral_shows"]


def test_rt_two_records_that_disagree_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = rt_run(client, message("REF-6105"))
    rc5 = args["rows"][4]
    assert rc5["mark"] == "disagree" and "neither is chosen" in rc5["what_the_referral_shows"]
    assert "urgent by the referral form and routine by the referral letter" in args["summary"]
    assert ("To settle first: RC-5, where the referral form and the referral letter state the urgency differently."
            in args["summary"])


def test_rt_a_referral_from_inside_the_organisation_is_rules_silent(client):
    *_, args, saved, reply = rt_run(client, message("REF-6106"))
    assert args["rows"][2]["mark"] == "rules silent"
    assert ("from PRC-229 Dr Elodie Fenn, sent from the cardiology clinic of Halverne General Hospital"
            in args["summary"])
    assert "To settle first: RC-3, where the criteria hold nothing for the case." in args["summary"]


def test_rt_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    for referral_id in REFERRALS:
        *_, args, saved, reply = rt_run(client, message(referral_id))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
        assert "Saved:" not in args["summary"]
        assert reply.splitlines()[-1] == "Proposal: " + args["proposal"]
        for word in ("accepted", "graded", "rejected", "booked against"):
            assert word not in reply.replace("No first appointment is booked against", "")


@pytest.mark.parametrize("n, proposal", [(0, "for the clinician to grade, every criterion met"),
                                         (1, "for the referral coordinator, a two week booking is due"),
                                         (2, "back to the referrer for information")])
def test_rt_a_referral_that_arrives_is_triaged_from_the_arrivals_message(client, n, proposal):
    for _ in range(n + 1):
        made = client.post("/admin/simulate/referral", headers=H).json()
    assert made["item_id"] in made["message"]
    case, args, saved, reply = rt_run(client, made["message"])
    assert case["id"] == made["item_id"]
    assert args["proposal"] == proposal


def test_rt_a_referral_the_system_does_not_hold_ends_at_the_read(client):
    """Test 8 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(RT, message("REF-6199"))
    assert step(RT).find_referral(message("REF-6199")) == "REF-6199"
    answer = client.get(case_path("REF-6199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "REF-6101",
    "Triage referral REF-6101.",
    "referral_id: REF-6101",
    "referral_id: REF-6101 REF-6101",
    "referral_id REF-6101",
    '{"referral_id": "REF-6101"}',
    '{"referral_id": "REF-6101"} REF-6101',
    "Triage referral ref-6101.",
    "Triage referral REF-6101.\nreferral_id: REF-6101",
    "A referral was received: REF-6101, a routine orthopaedics referral for PAT-1101 from ORG-504, received on 27 Nov 2026. "
    "Triage it.",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field", "the arrival's message"])
def test_rt_the_referral_is_found_in_every_shape_the_platform_sends(sent):
    assert step(RT).find_referral(sent) == "REF-6101"


@pytest.mark.parametrize("sent, fault", [
    ("Triage referral REF-6101 and REF-6102.", "it names REF-6101 and REF-6102."),
    ("Triage the referral.", "The message names no referral."),
    ('{"referral_id": ""}', "The message names no referral."),
    ("", "The message names no referral."),
])
def test_rt_a_message_without_one_referral_stops_first(sent, fault):
    assert fault in stopped(step(RT).find_referral, sent)


def test_rt_another_referral_than_the_one_asked_for_stops(client):
    said = stopped(step(RT).checked_read, read(client, case_path("REF-6101")), "REF-6102")
    assert "The message names REF-6102 and the referral that was read is REF-6101." in said


def test_rt_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(RT)
    case = read(client, case_path("REF-6101"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_organisation"])
        return stopped(s.checked_read, changed, "REF-6101")

    assert 'has the standing "accepted"' in changed_with(lambda w: w["criterion_measures"][0].update(standing="accepted"))
    assert "which that criterion does not give" in changed_with(lambda w: w["criterion_measures"][0].update(standing="disagree"))
    assert "the measures are" in changed_with(lambda w: w["criterion_measures"].pop(5))
    assert "the standings by criterion" in changed_with(lambda w: w["standing_by_criterion"].update({"RC-1": "not met"}))
    assert "RC-9 is does not apply and the register flags PAT-1101" in changed_with(
        lambda w: w["patient"].update(flag_kind="safeguarding"))
    assert "RC-5 is disagree" in changed_with(lambda w: w["criterion_measures"][4].update(standing="disagree"))
    assert "RC-6 is does not apply" in changed_with(
        lambda w: w["urgency_statements"].append({"record": "the referral letter", "urgency": "two week"}))
    assert "lacks criterion_measures" in changed_with(lambda w: w.pop("criterion_measures"))


def test_rt_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RT)
    case, args, saved, _ = rt_run(client, message("REF-6101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the referrer for information"
    assert "does not hold the triage that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the triage of REF-6101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("REF-6101"), message("REF-6104"), '{"referral_id": "REF-6105"} REF-6105'])
def test_rt_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(RT)
    files = code_files_of(RT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_referral(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_referral_triage": case, "find_the_referral": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, triages_path(args["referral_id"]), args, "referral_id")
    reply = run(pasted(files["3"], sent, {"get_referral_triage": case, "save_referral_triage": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_a_referral_whose_booking_is_recorded_is_triaged_from_the_read(client):
    r = client.post("/access/referrals/REF-6102/appointments", headers=H,
                    json={"booked_by": "PRC-220", "at": "2026-11-30T16:00", "location": "CLN-41"})
    assert r.status_code == 200, r.text
    _, args, _, reply = rt_run(client, message("REF-6102"))
    assert args["proposal"] == "for the clinician to grade, every criterion met"
    assert "status: received, awaiting triage" in reply and "The first appointment, APT-6401, is on 30 Nov 2026" in reply
