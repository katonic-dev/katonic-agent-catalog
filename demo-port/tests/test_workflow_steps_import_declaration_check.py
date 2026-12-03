"""The workflow of Import Declaration Check: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the customs system's
read gives every measure, standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

IDC = "import-declaration-check"
if IDC not in FORMS:
    pytest.skip("the workflow folder of Import Declaration Check is not next to this copy of the operator", allow_module_level=True)

CASES = ['DEC-6101', 'DEC-6102', 'DEC-6103', 'DEC-6104', 'DEC-6105']
MESSAGE = "Check import declaration %s."
READ = "/customs/declarations/%s/check"
SAVES = "/customs/declarations/%s/checks"
RECORD = "/customs/declarations/%s"


def idc_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(IDC)
    asked = s.find_declaration_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "declaration_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_idc_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(IDC, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = idc_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_idc_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = idc_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Import Declaration Check (workflow form)"


def test_idc_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "DEC-6199", headers=H)
    assert answer.status_code == 404 and "DEC-6199" in answer.text
    said = stopped(step(IDC).checked_read, answer.json(), "DEC-6199")
    assert "DEC-6199" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(IDC, MESSAGE % "DEC-6199")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "DEC-6101", MESSAGE % "DEC-6101", "declaration_id: DEC-6101", "declaration_id DEC-6101",
    json.dumps({"declaration_id": "DEC-6101"}), json.dumps({"declaration_id": "DEC-6101"}) + " DEC-6101",
    MESSAGE % "DEC-6101" + " DEC-6101", "DEC-6101".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_idc_the_first_step_reads_the_id_in_every_shape(message):
    assert step(IDC).find_declaration_id(message) == "DEC-6101"


@pytest.mark.parametrize("message, fault", [("Check the declaration for the fish fillets.", "It names none."),
                                            ("Compare DEC-6101 with DEC-6102.", "It names DEC-6101, DEC-6102."),
                                            ("", "It names none.")])
def test_idc_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(IDC).find_declaration_id, message)


def test_idc_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(IDC).checked_read, read(client, READ % "DEC-6101"), "DEC-6102")
    assert "The message names DEC-6102 and the declaration that was read is DEC-6101." in said


def test_idc_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "DEC-6101")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the customs broker supervisor, warnings to weigh"
    assert "and its marks give" in stopped(step(IDC).checked_read, case, "DEC-6101")
    case = read(client, READ % "DEC-6101")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the check cannot be written from" in stopped(step(IDC).checked_read, case, "DEC-6101")


def test_idc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IDC)
    case, args, saved, _ = idc_run(client, "DEC-6101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the customs broker supervisor, warnings to weigh"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['DEC-6102', 'DEC-6104'])
def test_idc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(IDC)
    message = MESSAGE % asked_for
    files = code_files_of(IDC)
    found = run(pasted(files["1"], "", {"trigger.declaration_id": asked_for}, as_json))
    assert found == s.find_declaration_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"declaration_id": asked_for}), {"trigger.declaration_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_declaration_check": case, "find_the_declaration": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "declaration_id")
    reply = run(pasted(files["3"], message, {"get_declaration_check": case, "save_declaration_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_idc_dangerous_goods_stand_first_in_a_row_of_their_own(client):
    *_, args, saved, reply = idc_run(client, "DEC-6102")
    assert args["rows"][0] == {"check": "dangerous goods", "what_the_records_show": args["rows"][0]["what_the_records_show"],
                               "rule": "-", "mark": "safety point"}
    assert "Dangerous goods: agricultural pesticides, class K3, ILVU 620189 9." in reply
    assert [r["rule"] for r in args["rows"] if r["mark"] == "error"] == ["CU-1", "CU-2", "CU-4", "CU-7"]


def test_idc_a_clean_declaration_gives_the_duty_and_tax_in_the_summary(client):
    *_, args, saved, reply = idc_run(client, "DEC-6101")
    assert "Every rule is met or does not apply. At 0%: duty USD 0.00 and import tax USD 5,025.00" in reply
    assert "Dangerous goods" not in reply


def test_idc_a_blank_heading_is_said_and_no_heading_is_named(client):
    *_, args, saved, reply = idc_run(client, "DEC-6103")
    assert "ceramic floor tiles with the heading blank" in reply
    assert "CU-5 issued transport document, disagree" in reply


def test_idc_both_rates_are_given_and_the_choice_is_the_supervisors(client):
    *_, args, saved, reply = idc_run(client, "DEC-6104")
    assert "Which to file on is the supervisor's." in reply and args["proposal"] == "for the customs broker supervisor, warnings to weigh"


def test_idc_a_heading_the_tariff_does_not_hold_is_rules_silent(client):
    *_, args, saved, reply = idc_run(client, "DEC-6105")
    assert [r["rule"] for r in args["rows"] if r["mark"] == "rules silent"] == ["CU-7", "CU-8", "CU-9"]


def test_idc_a_declaration_that_arrives_by_the_event_is_checked(client):
    """Not a test of tests.yaml: the first declaration that arrives, DEC-6170, ends ready to file."""
    made = client.post("/admin/simulate/declaration-drafted", headers=H).json()
    *_, args, saved, reply = idc_run(client, made["item_id"])
    assert args["proposal"] == "for the customs broker supervisor, ready to file"


def test_idc_a_read_that_hides_the_dangerous_goods_stops(client):
    case = read(client, READ % "DEC-6102")
    case["added_by_the_operator"]["rule_measures"].pop(0)
    assert "dangerous goods the declaration names" in stopped(step(IDC).checked_read, case, "DEC-6102")
