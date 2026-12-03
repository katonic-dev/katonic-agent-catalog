"""The workflow of Council Meeting Paper Preparation: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the council system's read
gives every paper rule measured, and code writes the paper.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

CP = "council-meeting-paper-preparation"
if CP not in FORMS:
    pytest.skip("the workflow folder of Council Meeting Paper Preparation is not next to this copy of the authority",
                allow_module_level=True)

ITEMS = ("AGI-4101", "AGI-4102", "AGI-4103", "AGI-4104", "AGI-4105")
SECTIONS = ["Title and meeting", "Purpose", "Decisions asked for (CP-1)", "Background", "Financial implications (CP-2)",
            "Legal implications (CP-3)", "Equality implications (CP-4)", "Consultation", "Key decision and forward plan (CP-5)",
            "Exempt information (CP-6)", "Publication (CP-7)", "Background papers"]


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def cp_run(client, item_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(CP)
    asked = s.find_item_id("Prepare the council paper for agenda item %s." % item_id)
    case = s.checked_read(read(client, "/council/agenda-items/%s/paper-check" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/council/agenda-items/%s/papers" % asked, args, "item_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("item_id", ITEMS)
def test_cp_a_run_passes_the_checks_of_its_test(authority, item_id):
    test = the_test(CP, "Prepare the council paper for agenda item %s." % item_id)
    before = read(authority, "/council/agenda-items/%s" % item_id)
    case, args, saved, reply = cp_run(authority, item_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/council/agenda-items/%s/papers" % item_id) == []
    after = read(authority, "/council/agenda-items/%s" % item_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("item_id", ITEMS)
def test_cp_the_sections_are_the_councils_and_each_rule_has_the_systems_standing(authority, item_id):
    case, args, saved, reply = cp_run(authority, item_id)
    assert [r["section"] for r in args["sections"]] == SECTIONS
    standing = case["added_by_the_authority"]["standing_by_rule"]
    for row in args["sections"]:
        rule = row["section"].rsplit("(", 1)[-1].rstrip(")") if row["section"].endswith(")") else None
        assert row["mark"] == (standing[rule] if rule else "recorded"), row


def test_cp_the_items_for_the_report_author_are_the_systems(authority):
    *_, args, saved, reply = cp_run(authority, "AGI-4103")
    assert args["for_the_report_author"] == [
        "1. Please add the name of the finance officer who signed the financial implications off.",
        "2. Please add an equality impact assessment, or a screening that finds no assessment is needed."]


@pytest.mark.parametrize("message, field", form_shapes("item_id", "AGI-4101", "Prepare the council paper for agenda item AGI-4101."))
def test_cp_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(CP).find_item_id("%s %s" % (message, field)) == "AGI-4101"
    assert run(pasted(code_files_of(CP)["1"], message, {"trigger.item_id": field})) == "AGI-4101"


@pytest.mark.parametrize("message, fault", [("Prepare the paper on the lighting.", "It names none."),
                                            ("Compare AGI-4101 with AGI-4102.", "It names AGI-4101, AGI-4102.")])
def test_cp_a_message_without_one_item_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CP).find_item_id(message)
    assert fault in str(stop.value)


def test_cp_an_item_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/council/agenda-items/AGI-4199/paper-check", headers=H)
    assert answer.status_code == 404 and "AGI-4199" in answer.text and "nothing was saved" in answer.text


def test_cp_another_item_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(CP).checked_read(read(authority, "/council/agenda-items/AGI-4101/paper-check"), "AGI-4102")
    assert "The message names AGI-4102 and the item that was read is AGI-4101." in str(stop.value)


def test_cp_a_read_without_the_seven_rules_stops(authority):
    case = read(authority, "/council/agenda-items/AGI-4101/paper-check")
    case["added_by_the_authority"]["rule_measures"] = case["added_by_the_authority"]["rule_measures"][:6]
    with pytest.raises(SystemExit) as stop:
        step(CP).checked_read(case, "AGI-4101")
    assert "does not give the rules CP-1 to CP-7" in str(stop.value)


def test_cp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(CP)
    case, args, saved, _ = cp_run(authority, "AGI-4101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the committee clerk, a rule is not met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the paper that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the paper of AGI-4101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("item_id", ["AGI-4101", "AGI-4103"])
def test_cp_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, item_id):
    s = step(CP)
    message = "Prepare the council paper for agenda item %s." % item_id
    files = code_files_of(CP)
    found = run(pasted(files["1"], "", {"trigger.item_id": item_id}, as_json))
    assert found == item_id
    case = read(authority, "/council/agenda-items/%s/paper-check" % item_id)
    args = json.loads(run(pasted(files["2"], message, {"get_council_paper_check": case, "find_the_item": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, item_id))
    saved = save(authority, "/council/agenda-items/%s/papers" % item_id, args, "item_id")
    reply = run(pasted(files["3"], message, {"get_council_paper_check": case, "save_council_paper": saved}, as_json))
    assert reply == s.render_reply(case, saved)
