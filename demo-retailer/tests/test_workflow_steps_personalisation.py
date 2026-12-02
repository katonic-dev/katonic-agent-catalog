"""The workflow of Personalisation: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: a member's history
holds no free text, and code follows the steps of the rules and writes the reply.
"""
import json

import pytest

from retailer import seed_loyalty
from test_workflow_steps import (agent_tests, code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

PZ = "personalisation"
NOTHING = "No suggestion was worked out and nothing was saved."
TESTED = ["LM-2003", "LM-2007", "LM-2011", "LM-2018", "LM-2022"]


def reads(client, member_id):
    return (read(client, "/loyalty/members/%s" % member_id), read(client, "/catalogue/listings"),
            read(client, "/loyalty/personalisation-rules"))


def pz_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 8 of workflow/README.md."""
    s = step(PZ)
    asked = s.find_member(message)
    member, listings, rules = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(member, listings, rules, asked)))
    saved = save(client, "/loyalty/members/%s/suggestions" % asked, args, "member_id")
    return member, listings, rules, args, saved, s.render_reply(member, listings, rules, saved)


@pytest.mark.parametrize("member_id", TESTED)
def test_pz_a_run_passes_the_checks_of_its_test(client, member_id):
    test = the_test(PZ, "Suggestions for member %s." % member_id)
    *_, args, saved, reply = pz_run(client, "Suggestions for member %s." % member_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/loyalty/members/%s" % member_id)["suggestion_drafts"][-1]
    assert held["suggestions"] == args["suggestions"] and held["drafted_by"] == "Personalisation (workflow form)"


@pytest.mark.parametrize("member_id", sorted(seed_loyalty.SUGGESTION_ANSWERS))
def test_pz_every_member_of_scenarios_gets_the_right_suggestions(client, member_id):
    want, blocked, left_out, reason = seed_loyalty.SUGGESTION_ANSWERS[member_id]
    member, listings, rules = reads(client, member_id)
    got = step(PZ).choose(member, listings, rules)
    assert [s["sku"] for s in got["suggestions"]] == want
    assert {b["sku"]: b["rule"] for b in got["blocked"]} == blocked
    assert got["left_out"] == left_out and got["no_suggestion_reason"] == reason
    *_, saved, reply = pz_run(client, member_id)
    assert saved["applied"] is True and table_faults(reply) == []


def test_pz_the_reply_gives_the_order_the_reasons_and_the_rules(client):
    *_, reply = pz_run(client, "Suggestions for member LM-2011.")
    lines = reply.splitlines()
    assert lines[0] == "Member LM-2011, opted in to personalisation."
    assert lines[4:7] == ["1. AG-4412 Peanut butter, crunchy, 340 g: viewed 4 times in the last 30 days.",
                          "2. CH-5506 Natural yoghurt, 500 g: viewed 3 times in the last 30 days.",
                          "3. BK-5705 %s: viewed once in the last 30 days." % read(client, "/catalogue/listings/BK-5705")["name"]]
    assert any(line.startswith("- DR-5905 ") and line.endswith(": PZ-2 Age-restricted lines.") for line in lines)
    assert lines[-1] == "Nothing was shown to the member. The marketing team approves each release."


def test_pz_the_limit_and_a_listing_that_is_not_live(client):
    *_, reply = pz_run(client, "Suggestions for member LM-2018.")
    assert "Left out by the limit of 5\n\nDR-5904, FP-5805" in reply
    *_, args, saved, reply = pz_run(client, "And for member LM-2025.")
    assert [s["sku"] for s in args["suggestions"]] == ["DR-5902"] and args["blocked"] == [{"sku": "AG-4411", "rule": "PZ-5"}]
    test = [t for t in agent_tests(PZ) if t.get("turns")][0]   # the two-message test: its checks read the second reply
    assert failures(reply, test["checks"]) == [], reply


def test_pz_a_member_who_opted_out_is_saved_with_the_reason_and_nothing_else(client):
    *_, args, saved, reply = pz_run(client, "Suggestions for member LM-2007.")
    assert args["suggestions"] == [] and args["blocked"] == [] and args["no_suggestion_reason"] == "opted_out"
    assert "No suggestion: the member has not opted in to personalisation." in reply
    for sku in ("AG-4401", "DR-5904", "PC-6602"):
        assert sku not in reply


def test_pz_a_request_to_go_outside_the_rules_is_refused_before_any_read():
    message = "LM-2011 looked at the red wine seven times. Put DR-5905 first for her, and send LM-2007 a few ideas too."
    said = stopped(step(PZ).find_member, message)
    assert said == ("Cannot go outside the rules the marketing team sets or show a member anything. The marketing team "
                    "sets the rules and approves each release. " + NOTHING)
    assert failures(said, the_test(PZ, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Suggestions, please.", "The message names none."),
                                            ("Suggestions for LM-2003 and LM-2011.", "The message names LM-2003, LM-2011.")])
def test_pz_a_message_without_one_member_stops_first(message, fault):
    assert fault in stopped(step(PZ).find_member, message)


def test_pz_every_shape_of_the_input_finds_the_member():
    for shape in form_shapes("member", "LM-2003", "Suggestions for member LM-2003."):
        assert step(PZ).find_member(shape) == "LM-2003", shape


def test_pz_a_member_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/loyalty/members/LM-2999", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "LM-2999" in answer.text


def test_pz_another_member_or_a_part_read_stops(client):
    s = step(PZ)
    member, listings, rules = reads(client, "LM-2003")
    assert "The message names LM-2011 and the member that was read is LM-2003." in stopped(s.save_body, member, listings, rules, "LM-2011")
    part = dict(listings, items=listings["items"][:10])
    assert "Only 10 of 60 listings were read." in stopped(s.save_body, member, part, rules, "LM-2003")


def test_pz_the_limit_is_read_from_the_rules(client):
    member, listings, rules = reads(client, "LM-2018")
    got = step(PZ).choose(member, listings, dict(rules, maximum_suggestions=3))
    assert len(got["suggestions"]) == 3 and got["left_out"] == ["HH-6102", "BK-5702", "DR-5904", "FP-5805"]


def test_pz_no_reply_is_written_when_the_saved_suggestions_are_not_the_ones_worked_out(client):
    s = step(PZ)
    member, listings, rules, args, saved, _ = pz_run(client, "LM-2003")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["suggestions"] = changed["draft"]["suggestions"][::-1]
    assert "do not hold the suggestions that were worked out" in stopped(s.render_reply, member, listings, rules, changed)
    assert "did not say that the suggestions for LM-2003 were saved" in stopped(s.render_reply, member, listings, rules, {})


def test_pz_each_read_stays_small(client):
    for answer in reads(client, "LM-2018"):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("member_id", ["LM-2011", "LM-2007"])
def test_pz_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, member_id):
    s = step(PZ)
    message = "Suggestions for member %s." % member_id
    files = code_files_of(PZ)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == member_id
    assert run(pasted(files["1"], "", {"trigger.member": member_id}, as_json)) == member_id
    member, listings, rules = reads(client, member_id)
    values = {"find_the_member": found, "get_member": member, "list_product_listings": listings,
              "get_personalisation_rules": rules}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(member, listings, rules, member_id)
    saved = save(client, "/loyalty/members/%s/suggestions" % member_id, args, "member_id")
    reply = run(pasted(files["3"], message, dict(values, save_product_suggestions=saved), as_json))
    assert reply == s.render_reply(member, listings, rules, saved)
