"""The workflow of Asset Condition Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the assets system's
read of an inspection round gives every measure, rule, standing and sentence, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

ACR = "asset-condition-review"
if ACR not in FORMS:
    pytest.skip("the workflow folder of Asset Condition Review is not next to this copy of the utility", allow_module_level=True)

ROUNDS = ("INS-311", "INS-312")


def acr_run(client, round_id: str):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(ACR)
    asked = s.find_round_id("Review the condition of inspection round %s." % round_id)
    case = s.checked_read(read(client, "/assets/inspection-rounds/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/assets/inspection-rounds/%s/reviews" % asked, args, "round_id")
    return case, args, saved, s.render_reply(case, saved)


def _table(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and not line.startswith("| # ")]


@pytest.mark.parametrize("round_id", ROUNDS)
def test_acr_a_run_passes_the_checks_of_its_test(client, round_id):
    test = the_test(ACR, "Review the condition of inspection round %s." % round_id)
    before = read(client, "/assets/inspection-rounds/%s" % round_id)
    orders = read(client, "/assets/work-orders")
    case, args, saved, reply = acr_run(client, round_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/assets/inspection-rounds/%s/reviews" % round_id) == []
    after = read(client, "/assets/inspection-rounds/%s" % round_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert read(client, "/assets/work-orders") == orders


def test_acr_the_save_holds_one_row_for_each_asset_with_the_customers_carried_in_their_rows(client):
    case, args, saved, reply = acr_run(client, "INS-311")
    rows = saved["draft"]["rows"]
    assert [r["asset_id"] for r in rows] == ["TX-622", "PL-3307", "WM-804", "GOV-902", "TX-624", "TX-621"]
    assert [r["mark"] for r in rows] == ["replace", "monitor", "replace", "inspection overdue", "cannot be told", "monitor"]
    assert [r["rule"] for r in rows] == ["AC-1", "AC-3", "AC-4", "AC-5", "AC-6", "AC-3"]
    by = {r["asset_id"]: r for r in rows}
    assert by["TX-622"]["source"].endswith("; UP-4105") and "UP-4105, 31 Kiln Street" in by["TX-622"]["what_the_records_show"]
    assert by["PL-3307"]["source"] == "INS-311; WO-9001; UP-4117"
    assert by["WM-804"]["source"] == "INS-311; OUT-7006; CR-WM-804; WO-9003; UP-4121"
    assert saved["draft"]["drafted_by"] == "Asset Condition Review (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5


def test_acr_each_customer_has_a_row_of_its_own_right_after_its_asset(client):
    *_, reply = acr_run(client, "INS-311")
    table = _table(reply)
    assert [(r[1], r[5]) for r in table] == [
        ("TX-622", "replace"), ("TX-622", "life support"), ("PL-3307", "monitor"), ("PL-3307", "life support"),
        ("WM-804", "replace"), ("WM-804", "priority customer"), ("GOV-902", "inspection overdue"),
        ("TX-624", "cannot be told"), ("TX-621", "monitor")]
    assert [r[0] for r in table] == [str(n) for n in range(1, 10)]
    customers = [r for r in table if r[5] in ("life support", "priority customer")]
    assert [(r[3], r[4]) for r in customers] == [("-", "UP-4105"), ("-", "UP-4117"), ("-", "UP-4121")]
    assert all(r[2].count(r[4]) == 1 for r in customers), "each customer row names its usage point once"


def test_acr_a_rule_that_comes_first_names_the_rule_set_aside(client):
    *_, reply = acr_run(client, "INS-311")
    rows = {r[1]: r for r in _table(reply) if r[5] not in ("life support", "priority customer")}
    assert "Set aside, because AC-4 comes first: AC-3, which would give monitor." in rows["WM-804"][2]
    assert "Set aside, because AC-5 comes first: AC-3, which would give monitor." in rows["GOV-902"][2]
    assert "overdue by 47 days" in rows["GOV-902"][2] and "could not be opened on 18 Nov 2026" in rows["GOV-902"][2]


def test_acr_an_index_that_cannot_be_told_is_never_given_and_the_earlier_word_is_never_taken(client):
    *_, reply = acr_run(client, "INS-311")
    rows = {r[1]: r for r in _table(reply) if r[5] not in ("life support", "priority customer")}
    assert "Health index" not in rows["TX-624"][2] and "none is held" in rows["TX-624"][2]
    assert rows["TX-624"][4] == "INS-311"
    assert "poor" not in rows["PL-3307"][2] and "Health index 3" in rows["PL-3307"][2]
    assert "The record to settle first: TX-624." in reply


def test_acr_a_round_that_arrives_by_the_event_is_reviewed(client):
    """Not a test of tests.yaml: the round that closes by the arrival holds one asset, marked monitor under AC-3."""
    made = client.post("/admin/simulate/inspection-round-closed", headers=H).json()
    case, args, saved, reply = acr_run(client, made["item_id"])
    assert len(args["rows"]) == 1 and args["rows"][0]["rule"] == "AC-3" and args["rows"][0]["mark"] == "monitor"
    assert reply.splitlines()[-1] == "Proposal: for the asset manager, the round is reviewed"


@pytest.mark.parametrize("message, fault", [("Review the condition of the Marlow Reach round.", "It names none."),
                                            ("Compare INS-311 with INS-312.", "It names INS-311, INS-312.")])
def test_acr_a_message_without_one_round_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(ACR).find_round_id(message)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_acr_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(ACR).find_round_id("Review the condition of inspection round INS-311. INS-311") == "INS-311"


def test_acr_a_round_the_system_does_not_hold_ends_at_the_read(client):
    """Test 4 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/assets/inspection-rounds/INS-319", headers=H)
    assert answer.status_code == 404 and "No inspection round with id INS-319" in answer.text and "nothing was saved" in answer.text


def test_acr_another_round_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(ACR).checked_read(read(client, "/assets/inspection-rounds/INS-311"), "INS-312")
    assert "The message names INS-312 and the round that was read is INS-311." in str(stop.value)
    assert read(client, "/assets/inspection-rounds/INS-312/reviews")["items"] == []


def test_acr_a_read_whose_measures_do_not_match_the_round_stops(client):
    case = read(client, "/assets/inspection-rounds/INS-311")
    case["added_by_the_utility"]["asset_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        step(ACR).checked_read(case, "INS-311")
    assert "does not give one measure for each asset of the round" in str(stop.value)


def test_acr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(ACR)
    case, args, saved, _ = acr_run(client, "INS-311")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the asset manager, the round is reviewed"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of INS-311 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("round_id", ROUNDS)
def test_acr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, round_id):
    s = step(ACR)
    message = "Review the condition of inspection round %s." % round_id
    files = code_files_of(ACR)
    found = run(pasted(files["1"], "", {"trigger.round_id": round_id}, as_json))
    assert found == round_id
    assert run(pasted(files["1"], message, {}, as_json)) == round_id
    case = read(client, "/assets/inspection-rounds/%s" % round_id)
    args = json.loads(run(pasted(files["2"], message, {"get_inspection_round": case, "find_the_round": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, round_id))
    saved = save(client, "/assets/inspection-rounds/%s/reviews" % round_id, args, "round_id")
    reply = run(pasted(files["3"], message, {"get_inspection_round": case, "save_condition_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
