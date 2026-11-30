"""The workflow of Switching Plan and Permit Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the outage system's
read of a switching plan gives the standing and the sentence of every switching rule, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

SPR = "switching-plan-review"
if SPR not in FORMS:
    pytest.skip("the workflow folder of Switching Plan and Permit Review is not next to this copy of the utility", allow_module_level=True)

PLANS = ("SWP-8001", "SWP-8002", "SWP-8003", "SWP-8004")
NOTHING = "Nothing was checked or saved."


def message(plan_id: str) -> str:
    return "Review switching plan %s." % plan_id


def plan_of(client, plan_id: str) -> dict:
    return read(client, "/outage/switching-plans/%s" % plan_id)


def spr_run(client, plan_id: str):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(SPR)
    asked = s.find_plan_id(message(plan_id))
    plan = s.checked_read(plan_of(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(plan)))
    saved = save(client, "/outage/switching-plans/%s/reviews" % asked, args, "plan_id")
    return plan, args, saved, s.render_reply(plan, saved)


@pytest.mark.parametrize("plan_id", PLANS)
def test_spr_a_run_passes_the_checks_of_its_test(client, plan_id):
    test = the_test(SPR, message(plan_id))
    before = plan_of(client, plan_id)
    plan, args, saved, reply = spr_run(client, plan_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/outage/switching-plans/%s/reviews" % plan_id) == []
    after = plan_of(client, plan_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("plan_id", PLANS)
def test_spr_the_save_holds_one_row_for_each_rule_with_the_system_standing_and_sentence(client, plan_id):
    plan, args, saved, reply = spr_run(client, plan_id)
    measures = plan["added_by_the_utility"]["rule_measures"]
    latest = read(client, "/outage/switching-plans/%s/reviews" % plan_id)["items"][-1]
    assert latest["rows"] == args["rows"] and latest["drafted_by"] == "Switching Plan and Permit Review (workflow form)"
    assert [r["rule_id"] for r in args["rows"]] == ["SR-%d" % n for n in range(1, 9)]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert all(r["what_the_plan_shows"].startswith(m["sentence"]) for r, m in zip(args["rows"], measures))
    assert "Saved:" not in latest["summary"] and len(latest["summary"].splitlines()) == 5


def test_spr_the_late_earth_names_its_steps_and_the_life_support_customer_is_named(client):
    *_, args, saved, reply = spr_run(client, "SWP-8002")
    rows = {r["rule_id"]: r for r in args["rows"]}
    assert rows["SR-2"]["source"] == "SWP-8002 step 5; SWP-8002 step 4"
    assert "UP-4112 at 8 Saltings Road, Port Ilvane" in rows["SR-6"]["what_the_plan_shows"]
    assert "Registered for life support and off supply: UP-4112 (8 Saltings Road, Port Ilvane)." in reply
    assert rows["SR-3"]["source"] == "SWP-8002; PTW-8002; CRW-21"


def test_spr_the_model_count_is_never_added_to(client):
    *_, args, saved, reply = spr_run(client, "SWP-8001")
    assert "88 behind SEC-1214 (TX-624)" in reply and "TS-701" not in reply


def test_spr_a_count_that_disagrees_shows_both_figures_and_chooses_neither(client):
    *_, args, saved, reply = spr_run(client, "SWP-8004")
    row = [r for r in args["rows"] if r["rule_id"] == "SR-5"][0]
    assert row["mark"] == "disagree" and "45" in row["what_the_plan_shows"] and "61" in row["what_the_plan_shows"]
    assert row["source"] == "SWP-8004; network model; FUS-1222; TX-633" and "neither is chosen" in reply


def test_spr_a_plan_the_rules_do_not_cover_judges_nothing(client):
    *_, args, saved, reply = spr_run(client, "SWP-8003")
    assert {r["mark"] for r in args["rows"]} == {"rules silent"} and args["proposal"] == "for the control manager, the rules do not cover it"
    assert "its work is annual maintenance of gas governor GOV-902" in args["rows"][0]["what_the_plan_shows"]
    assert "CRW-25" not in "".join(r["what_the_plan_shows"] + r["source"] for r in args["rows"])


def test_spr_a_plan_that_arrives_by_the_event_goes_back_to_the_planner_on_sr_7(client):
    made = client.post("/admin/simulate/switching-plan", headers=H).json()
    *_, args, saved, reply = spr_run(client, made["item_id"])
    assert [r["rule_id"] for r in args["rows"] if r["mark"] != "met"] == ["SR-7"] and args["proposal"] == "back to the planner"


def test_spr_a_plan_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/outage/switching-plans/SWP-8099", headers=H)
    assert answer.status_code == 404 and "No switching plan with id SWP-8099" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("text, fault", [("Review the switching plan for Weir Lane.", "It names none."),
                                         ("Compare SWP-8001 with SWP-8004.", "It names SWP-8001, SWP-8004.")])
def test_spr_a_message_without_one_plan_id_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(SPR).find_plan_id(text)
    assert fault in str(stop.value)


def test_spr_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(SPR).find_plan_id(message("SWP-8001") + " SWP-8001") == "SWP-8001"


def _m(plan, rule):
    return [m for m in plan["added_by_the_utility"]["rule_measures"] if m["rule_id"] == rule][0]


BROKEN = [
    ("another plan than the one asked for", "SWP-8001", "SWP-8002", lambda p: None,
     "The message names SWP-8002 and the plan that was read is SWP-8001."),
    ("a part of the read missing", "SWP-8001", "SWP-8001", lambda p: p["added_by_the_utility"].pop("rule_measures"), "lacks rule_measures"),
    ("a rule left out", "SWP-8001", "SWP-8001", lambda p: p["added_by_the_utility"]["rule_measures"].pop(3),
     "the review needs SR-1 to SR-8, each once and in order"),
    ("the rules out of order", "SWP-8001", "SWP-8001", lambda p: p["added_by_the_utility"]["rule_measures"].reverse(),
     "the review needs SR-1 to SR-8, each once and in order"),
    ("a standing outside the marks", "SWP-8001", "SWP-8001", lambda p: _m(p, "SR-3").update(standing="fine"),
     "which is not one of the five marks"),
    ("a rule with no sentence", "SWP-8001", "SWP-8001", lambda p: _m(p, "SR-4").update(sentence=""), "SR-4 has no sentence"),
    ("rules silent on part of a plan", "SWP-8001", "SWP-8001", lambda p: _m(p, "SR-3").update(standing="rules silent"),
     "only SR-3 stand as rules silent"),
    ("a gas plan with a rule that is not silent", "SWP-8003", "SWP-8003",
     lambda p: [m.update(standing="not met") for m in p["added_by_the_utility"]["rule_measures"]],
     "the plan is on the gas network and no rule stands as rules silent"),
    ("SR-5 met on counts that differ", "SWP-8004", "SWP-8004", lambda p: _m(p, "SR-5").update(standing="met"),
     "SR-5 stands as met on the counts 45 and 61"),
    ("a life-support customer SR-6 does not name", "SWP-8002", "SWP-8002",
     lambda p: _m(p, "SR-6").update(sentence="Nobody registered for life support is off supply."),
     "UP-4112 is registered for life support and off supply"),
]


@pytest.mark.parametrize("name, plan_id, asked, spoil, fault", BROKEN, ids=[b[0] for b in BROKEN])
def test_spr_a_read_that_cannot_be_written_from_stops_before_the_save(client, name, plan_id, asked, spoil, fault):
    plan = copy.deepcopy(plan_of(client, plan_id))
    spoil(plan)
    with pytest.raises(SystemExit) as stop:
        step(SPR).checked_read(plan, asked)
    assert fault in str(stop.value) and NOTHING in str(stop.value)
    assert read(client, "/outage/switching-plans/%s/reviews" % plan_id)["items"] == []


def test_spr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SPR)
    plan, args, saved, _ = spr_run(client, "SWP-8004")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][4]["mark"] = "met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(plan, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(plan, {"applied": False, "message": "refused"})
    assert "did not say that the review of SWP-8004 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("plan_id", ["SWP-8002", "SWP-8003"])
def test_spr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, plan_id):
    s = step(SPR)
    text = message(plan_id)
    files = code_files_of(SPR)
    found = run(pasted(files["1"], "", {"trigger.plan_id": plan_id}, as_json))
    assert found == plan_id
    assert run(pasted(files["1"], text, {}, as_json)) == plan_id
    plan = plan_of(client, plan_id)
    args = json.loads(run(pasted(files["2"], text, {"get_switching_plan": plan, "find_the_plan": found}, as_json)))
    assert args == s.save_body(s.checked_read(plan, plan_id))
    saved = save(client, "/outage/switching-plans/%s/reviews" % plan_id, args, "plan_id")
    reply = run(pasted(files["3"], text, {"get_switching_plan": plan, "save_switching_review": saved}, as_json))
    assert reply == s.render_reply(plan, saved)
