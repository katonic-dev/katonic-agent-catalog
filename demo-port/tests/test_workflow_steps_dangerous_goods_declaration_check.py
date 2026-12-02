"""The workflow of Dangerous Goods Declaration Check: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the terminal system's
read gives every measure, standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

DG = "dangerous-goods-declaration-check"
if DG not in FORMS:
    pytest.skip("the workflow folder of Dangerous Goods Declaration Check is not next to this copy of the operator", allow_module_level=True)

CASES = ['DGD-5201', 'DGD-5202', 'DGD-5203', 'DGD-5204', 'DGD-5205']
MESSAGE = "Check dangerous goods declaration %s."
READ = "/terminal/dangerous-goods-declarations/%s/check"
SAVES = "/terminal/dangerous-goods-declarations/%s/checks"
RECORD = "/terminal/dangerous-goods-declarations/%s"


def dg_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(DG)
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
def test_dg_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(DG, MESSAGE % asked_for)
    before = read(client, RECORD % asked_for)
    case, args, saved, reply = dg_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % asked_for) == []
    after = read(client, RECORD % asked_for)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_dg_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = dg_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["rule"], m["sentence"], m["source"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Dangerous Goods Declaration Check (workflow form)"


def test_dg_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    answer = client.get(READ % "DGD-5299", headers=H)
    assert answer.status_code == 404 and "DGD-5299" in answer.text
    said = stopped(step(DG).checked_read, answer.json(), "DGD-5299")
    assert "DGD-5299" in said and "nothing was saved" in said and "Proposal:" not in said
    test = the_test(DG, MESSAGE % "DGD-5299")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", [
    "DGD-5201", MESSAGE % "DGD-5201", "declaration_id: DGD-5201", "declaration_id DGD-5201",
    json.dumps({"declaration_id": "DGD-5201"}), json.dumps({"declaration_id": "DGD-5201"}) + " DGD-5201",
    MESSAGE % "DGD-5201" + " DGD-5201", "DGD-5201".lower()],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "lower case"])
def test_dg_the_first_step_reads_the_id_in_every_shape(message):
    assert step(DG).find_declaration_id(message) == "DGD-5201"


@pytest.mark.parametrize("message, fault", [("Check the declaration for the pool chlorine.", "It names none."),
                                            ("Compare DGD-5201 with DGD-5202.", "It names DGD-5201, DGD-5202."),
                                            ("", "It names none.")])
def test_dg_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(DG).find_declaration_id, message)


def test_dg_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(DG).checked_read, read(client, READ % "DGD-5201"), "DGD-5202")
    assert "The message names DGD-5202 and the declaration that was read is DGD-5201." in said


def test_dg_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "DGD-5201")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the dangerous goods officer, the records disagree"
    assert "and its marks give" in stopped(step(DG).checked_read, case, "DGD-5201")
    case = read(client, READ % "DGD-5201")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the check cannot be written from" in stopped(step(DG).checked_read, case, "DGD-5201")


def test_dg_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DG)
    case, args, saved, _ = dg_run(client, "DGD-5201")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the dangerous goods officer, the records disagree"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", ['DGD-5201', 'DGD-5204'])
def test_dg_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(DG)
    message = MESSAGE % asked_for
    files = code_files_of(DG)
    found = run(pasted(files["1"], "", {"trigger.declaration_id": asked_for}, as_json))
    assert found == s.find_declaration_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"declaration_id": asked_for}), {"trigger.declaration_id": asked_for}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_dangerous_goods_check": case, "find_the_declaration": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "declaration_id")
    reply = run(pasted(files["3"], message, {"get_dangerous_goods_check": case, "save_dangerous_goods_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_dg_the_dangerous_goods_come_first_and_the_nine_rules_in_order(client):
    *_, args, saved, reply = dg_run(client, "DGD-5202")
    assert [r["rule"] for r in args["rows"]] == ["the dangerous goods"] + ["SG-%d" % n for n in range(1, 10)]
    assert args["rows"][0]["mark"] == "safety point" and args["rows"][0]["source"] == "DGD-5202"
    assert "The dangerous goods: class K5, ILVU 400412 3, yard block BLK-D2." in reply


def test_dg_a_limited_quantity_mark_takes_out_the_quantity_and_the_distances(client):
    *_, args, saved, reply = dg_run(client, "DGD-5201")
    assert [r["mark"] for r in args["rows"][3:6]] == ["does not apply"] * 3
    assert "Every rule is met or does not apply." in reply


def test_dg_two_classes_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = dg_run(client, "DGD-5204")
    assert "class K3 by the declaration, class K4 by the booking" in reply
    assert "To settle first: SG-4, disagree; SG-8, disagree." in reply


def test_dg_a_class_the_table_does_not_hold_is_rules_silent(client):
    *_, args, saved, reply = dg_run(client, "DGD-5205")
    assert [r["rule"] for r in args["rows"] if r["mark"] == "rules silent"] == ["SG-3", "SG-4", "SG-5", "SG-9"]


def test_dg_a_missing_contact_and_signature_go_back_to_the_shipper(client):
    *_, args, saved, reply = dg_run(client, "DGD-5203")
    assert [r["rule"] for r in args["rows"] if r["mark"] == "not met"] == ["SG-2", "SG-6"]
    assert args["proposal"] == "back to the shipper for a corrected declaration"


def test_dg_a_declaration_that_arrives_by_the_event_is_checked(client):
    """Not a test of tests.yaml: the first declaration that arrives, DGD-5270, meets every rule."""
    made = client.post("/admin/simulate/dg-declaration", headers=H).json()
    *_, args, saved, reply = dg_run(client, made["item_id"])
    assert args["proposal"] == "for the dangerous goods officer, every rule met"


def test_dg_a_read_without_the_nine_rules_in_order_stops(client):
    case = read(client, READ % "DGD-5201")
    case["added_by_the_operator"]["rule_measures"].pop(3)
    assert "does not give the dangerous goods and the rules SG-1 to SG-9 in order" in stopped(step(DG).checked_read, case, "DGD-5201")
