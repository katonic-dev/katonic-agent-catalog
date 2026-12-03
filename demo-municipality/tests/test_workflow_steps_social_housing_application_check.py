"""The workflow of Social Housing Application Check: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the housing system's read
gives every rule measured, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

SH = "social-housing-application-check"
if SH not in FORMS:
    pytest.skip("the workflow folder of Social Housing Application Check is not next to this copy of the authority",
                allow_module_level=True)

APPLICATIONS = ("HRA-4301", "HRA-4302", "HRA-4303", "HRA-4304")


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def sh_run(client, application_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(SH)
    asked = s.find_application_id("Check housing application %s." % application_id)
    case = s.checked_read(read(client, "/housing/applications/%s/check" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/housing/applications/%s/checks" % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_sh_a_run_passes_the_checks_of_its_test(authority, application_id):
    test = the_test(SH, "Check housing application %s." % application_id)
    before = read(authority, "/housing/applications/%s" % application_id)
    case, args, saved, reply = sh_run(authority, application_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/housing/applications/%s/checks" % application_id) == []
    after = read(authority, "/housing/applications/%s" % application_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_sh_every_rule_is_a_row_with_the_systems_standing_and_no_name(authority, application_id):
    case, args, saved, reply = sh_run(authority, application_id)
    measures = case["added_by_the_authority"]["rule_measures"]
    assert args["rows"][0]["rule"] == "Priority claimed and band" and args["rows"][0]["mark"] == "recorded"
    assert [(r["rule"].split()[0], r["mark"]) for r in args["rows"][1:]] == [(m["rule"], m["standing"]) for m in measures]
    for name in ("Dalia Brook", "Ivo Marsh", "Oskar Fenn", "Fen Okafor"):
        assert name not in reply


def test_sh_the_requests_for_proof_are_the_systems(authority):
    *_, args, saved, reply = sh_run(authority, "HRA-4302")
    assert args["questions_for_the_applicant"] == ["1. Please send proof of the household's current address.",
                                                   "2. Please send a medical evidence form."]


@pytest.mark.parametrize("message, field", form_shapes("application_id", "HRA-4301", "Check housing application HRA-4301."))
def test_sh_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(SH).find_application_id("%s %s" % (message, field)) == "HRA-4301"
    assert run(pasted(code_files_of(SH)["1"], message, {"trigger.application_id": field})) == "HRA-4301"


@pytest.mark.parametrize("message, fault", [("Check the Brook household.", "It names none."),
                                            ("Compare HRA-4301 with HRA-4302.", "It names HRA-4301, HRA-4302.")])
def test_sh_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SH).find_application_id(message)
    assert fault in str(stop.value)


def test_sh_an_application_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/housing/applications/HRA-4399/check", headers=H)
    assert answer.status_code == 404 and "HRA-4399" in answer.text and "nothing was saved" in answer.text


def test_sh_another_application_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(SH).checked_read(read(authority, "/housing/applications/HRA-4301/check"), "HRA-4302")
    assert "The message names HRA-4302 and the application that was read is HRA-4301." in str(stop.value)


def test_sh_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(SH)
    case, args, saved, _ = sh_run(authority, "HRA-4301")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the applicant for proof"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of HRA-4301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["HRA-4301", "HRA-4302"])
def test_sh_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, application_id):
    s = step(SH)
    message = "Check housing application %s." % application_id
    files = code_files_of(SH)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    case = read(authority, "/housing/applications/%s/check" % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_housing_application_check": case, "find_the_application": found},
                                 as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(authority, "/housing/applications/%s/checks" % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_housing_application_check": case, "save_housing_application_check": saved},
                       as_json))
    assert reply == s.render_reply(case, saved)
