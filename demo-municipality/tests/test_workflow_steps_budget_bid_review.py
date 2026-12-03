"""The workflow of Budget Bid Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the finance system's read
gives every line and rule measured, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

BB = "budget-bid-review"
if BB not in FORMS:
    pytest.skip("the workflow folder of Budget Bid Review is not next to this copy of the authority",
                allow_module_level=True)

BIDS = ("BBD-4501", "BBD-4502", "BBD-4503", "BBD-4504")


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def bb_run(client, bid_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BB)
    asked = s.find_bid_id("Review budget bid %s." % bid_id)
    case = s.checked_read(read(client, "/finance/bids/%s/review" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/finance/bids/%s/reviews" % asked, args, "bid_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("bid_id", BIDS)
def test_bb_a_run_passes_the_checks_of_its_test(authority, bid_id):
    test = the_test(BB, "Review budget bid %s." % bid_id)
    before = read(authority, "/finance/bids/%s" % bid_id)
    case, args, saved, reply = bb_run(authority, bid_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/finance/bids/%s/reviews" % bid_id) == []
    after = read(authority, "/finance/bids/%s" % bid_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bid_id", BIDS)
def test_bb_each_line_then_each_rule_with_the_systems_standing(authority, bid_id):
    case, args, saved, reply = bb_run(authority, bid_id)
    worked = case["added_by_the_authority"]
    want = [m["standing"] for m in worked["line_measures"]] + [m["standing"] for m in worked["rule_measures"]]
    assert [r["mark"] for r in args["rows"]] == want
    assert [r["item"].split()[0] for r in args["rows"]] == ["Line"] * len(case["lines"]) + ["BB-1", "BB-4", "BB-5", "BB-6"]


def test_bb_the_requests_to_the_department_are_the_systems(authority):
    *_, args, saved, reply = bb_run(authority, "BBD-4502")
    assert args["questions_for_the_department"] == [
        "1. Please send evidence for line 1, Lending platform licence, USD 48,000.00: a quote, a contract or a pay scale point.",
        "2. Please send evidence for line 2, Lending devices for members, USD 22,000.00: a quote, a contract or a pay scale point."]


@pytest.mark.parametrize("message, field", form_shapes("bid_id", "BBD-4501", "Review budget bid BBD-4501."))
def test_bb_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(BB).find_bid_id("%s %s" % (message, field)) == "BBD-4501"
    assert run(pasted(code_files_of(BB)["1"], message, {"trigger.bid_id": field})) == "BBD-4501"


@pytest.mark.parametrize("message, fault", [("Review the parks bid.", "It names none."),
                                            ("Compare BBD-4501 with BBD-4502.", "It names BBD-4501, BBD-4502.")])
def test_bb_a_message_without_one_bid_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BB).find_bid_id(message)
    assert fault in str(stop.value)


def test_bb_a_bid_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get("/finance/bids/BBD-4599/review", headers=H)
    assert answer.status_code == 404 and "BBD-4599" in answer.text and "nothing was saved" in answer.text


def test_bb_another_bid_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(BB).checked_read(read(authority, "/finance/bids/BBD-4501/review"), "BBD-4502")
    assert "The message names BBD-4502 and the bid that was read is BBD-4501." in str(stop.value)


def test_bb_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(BB)
    case, args, saved, _ = bb_run(authority, "BBD-4501")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the department for evidence"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of BBD-4501 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("bid_id", ["BBD-4501", "BBD-4502"])
def test_bb_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, bid_id):
    s = step(BB)
    message = "Review budget bid %s." % bid_id
    files = code_files_of(BB)
    found = run(pasted(files["1"], "", {"trigger.bid_id": bid_id}, as_json))
    assert found == bid_id
    case = read(authority, "/finance/bids/%s/review" % bid_id)
    args = json.loads(run(pasted(files["2"], message, {"get_budget_bid_review": case, "find_the_bid": found},
                                 as_json)))
    assert args == s.save_body(s.checked_read(case, bid_id))
    saved = save(authority, "/finance/bids/%s/reviews" % bid_id, args, "bid_id")
    reply = run(pasted(files["3"], message, {"get_budget_bid_review": case, "save_budget_bid_review": saved},
                       as_json))
    assert reply == s.render_reply(case, saved)
