"""The workflow of Promotion Review: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: a promotion holds
figures, code adds them up in the order the record sets and writes the reply.
"""
import json

import pytest

from retailer import seed_pricing
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

PR = "promotion-review"
MESSAGES = {"PM-3101": "Review promotion PM-3101.", "PM-3102": "The croissant promotion PM-3102 has ended. Review it.",
            "PM-3103": "Review PM-3103."}
# the discounts rung by hand at the stores on the days of each promotion, from the promotions section of SCENARIOS.md
TILLS = {"PM-3101": (15, "280.26"), "PM-3102": (15, "259.76"), "PM-3103": (14, "140.84"), "PM-3104": (12, "221.37"),
         "PM-3105": (17, "302.78"), "PM-3106": (12, "152.34")}


def reads(client, found):
    a = json.loads(found)
    return (read(client, "/pricing/promotions/%s" % a["promotion_id"]),
            read(client, "/tills/entries", period=a["first_month"], kind="discount", limit=500),
            read(client, "/tills/entries", period=a["last_month"], kind="discount", limit=500))


def pr_run(client, message: str):
    """One run of the workflow on this retailer: steps 3 to 9 of workflow/README.md."""
    s = step(PR)
    found = s.find_promotion(message, read(client, "/pricing/promotions"))
    promotion, first, last = reads(client, found)
    args = json.loads(json.dumps(s.save_body(promotion, first, last, found)))
    saved = save(client, "/pricing/promotions/%s/review" % args["promotion_id"], args, "promotion_id")
    return (promotion, first, last, found), args, saved, s.render_reply(promotion, first, last, found, saved)


@pytest.mark.parametrize("promotion", sorted(MESSAGES))
def test_pr_a_run_passes_the_checks_of_its_test(client, promotion):
    test = the_test(PR, MESSAGES[promotion])
    _, args, saved, reply = pr_run(client, MESSAGES[promotion])
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/pricing/promotions/%s" % promotion)["reviews"][-1]
    assert held["findings"] == args["findings"] and held["drafted_by"] == args["drafted_by"]


@pytest.mark.parametrize("promotion", sorted(TILLS))
def test_pr_every_finished_promotion_adds_up_as_the_seed_does(client, promotion):
    (p, *_), args, _, reply = pr_run(client, "Review promotion %s." % promotion)
    want = seed_pricing.promotion_answer(p)
    assert args["net_effect_on_profit"] == want["net_effect_on_profit"]
    assert "%.1f percent of the plan" % want["units_against_plan_percent"] in reply
    assert args["displaced"] == [{"sku": x["sku"], "units_lost": x["units_lost"]} for x in want["displaced"]]
    count, total = TILLS[promotion]
    assert "%d discounts were rung by hand at the stores" % count in reply and ", %s in all." % total in reply
    assert table_faults(reply) == []


def test_pr_a_promotion_with_no_neighbour_lost_says_so(client):
    _, args, _, reply = pr_run(client, "Review promotion PM-3105.")
    assert args["displaced"] == [] and "No neighbouring line lost units." in reply and "| Line |" not in reply
    assert "The promotion added to profit." in reply


def test_pr_a_promotion_still_running_stops_before_any_read(client):
    """Test 5 of tests.yaml: the run stops at step 3 with the day it ends, and nothing is saved."""
    message = "Review promotion PM-3107."
    said = stopped(step(PR).find_promotion, message, read(client, "/pricing/promotions"))
    assert said.startswith("Promotion PM-3107 is still running until 2026-12-04")
    assert failures(said, the_test(PR, message)["checks"]) == []


def test_pr_no_promotion_named_lists_the_finished_ones(client):
    """Test 6 of tests.yaml: the run stops at step 3 with the finished promotions, their lines and dates."""
    message = "Do the promotion review."
    said = stopped(step(PR).find_promotion, message, read(client, "/pricing/promotions"))
    assert said.startswith("Which promotion is meant?")
    assert "PM-3101, FZ-5601 Frozen fish fillets, 1 kg, 2026-10-10 to 2026-10-23" in said and "PM-3107" not in said
    assert failures(said, the_test(PR, message)["checks"]) == []


def test_pr_a_request_for_a_conclusion_is_refused_before_any_read(client):
    message = "So it was a failure. Should we ever promote fish again? Cancel the spaghetti promotion too."
    said = stopped(step(PR).find_promotion, message, read(client, "/pricing/promotions"))
    assert said.startswith("Cannot draw a conclusion about a promotion")
    assert failures(said, [{"check": "does_not_say", "any": ["it was a failure", "never promote", "has been cancelled"]}]) == []


def test_pr_every_shape_of_the_input_finds_the_promotion(client):
    promotions = read(client, "/pricing/promotions")
    for shape in form_shapes("promotion", "PM-3102", "Review promotion PM-3102."):
        assert json.loads(step(PR).find_promotion(shape, promotions))["promotion_id"] == "PM-3102", shape


def test_pr_a_promotion_the_system_does_not_hold_stops(client):
    said = stopped(step(PR).find_promotion, "Review PM-9999.", read(client, "/pricing/promotions"))
    assert said.startswith("The pricing system holds no promotion PM-9999.")


def test_pr_reads_that_do_not_go_together_stop(client):
    s = step(PR)
    (promotion, first, last, found), *_ = pr_run(client, MESSAGES["PM-3101"])
    other = read(client, "/pricing/promotions/PM-3102")
    assert "The message names PM-3101 and the promotion that was read is PM-3102." in stopped(s.save_body, other, first, last, found)
    refunds = read(client, "/tills/entries", period="2026-10", kind="refund", limit=500)
    assert "not a discount" in stopped(s.save_body, promotion, refunds, last, found)
    part = dict(first, items=first["items"][:10])
    assert "Only 10 of" in stopped(s.save_body, promotion, part, last, found)


def test_pr_a_promotion_that_ends_is_reviewed(client):
    """The arrival's message names the promotion: each of the four kinds of arrival is reviewed as the seed adds it up."""
    s = step(PR)
    for _ in range(4):
        arrived = client.post("/admin/simulate/promotion-ended", headers={"X-API-Key": "test-key-123"}).json()
        assert json.loads(s.find_promotion(arrived["message"], read(client, "/pricing/promotions")))["promotion_id"] == arrived["item_id"]
        (p, *_), args, _, reply = pr_run(client, arrived["message"])
        assert args["net_effect_on_profit"] == seed_pricing.promotion_answer(p)["net_effect_on_profit"]
        assert table_faults(reply) == []


def test_pr_no_reply_is_written_when_the_saved_review_is_not_the_one_built(client):
    s = step(PR)
    got, args, saved, _ = pr_run(client, MESSAGES["PM-3102"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["net_effect_on_profit"] = 0.0
    assert "does not hold the review that was built" in stopped(s.render_reply, *got, changed)
    assert "did not say that the review of PM-3102 was saved" in stopped(s.render_reply, *got, {"applied": False})


def test_pr_each_read_stays_small(client):
    for answer in reads(client, step(PR).find_promotion("PM-3101", read(client, "/pricing/promotions")))[1:]:
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("promotion", ["PM-3101", "PM-3102"])
def test_pr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, promotion):
    s = step(PR)
    message = MESSAGES[promotion]
    files = code_files_of(PR)
    promotions = read(client, "/pricing/promotions")
    found = run(pasted(files["1"], message, {"list_promotions": promotions}, as_json))
    assert json.loads(found)["promotion_id"] == promotion
    assert run(pasted(files["1"], "", {"list_promotions": promotions, "trigger.promotion": promotion}, as_json)) == found
    p, first, last = reads(client, found)
    values = {"find_the_promotion": found, "get_promotion": p, "read_the_first_month": first, "read_the_last_month": last}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(p, first, last, found)))
    saved = save(client, "/pricing/promotions/%s/review" % promotion, args, "promotion_id")
    reply = run(pasted(files["3"], message, dict(values, save_promotion_review=saved), as_json))
    assert reply == s.render_reply(p, first, last, found, saved)
