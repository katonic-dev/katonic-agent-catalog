"""The workflow of Range Review Preparation: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: nothing in the reads
is free text written by a person, and code sets every line against the thresholds and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

RR = "range-review-preparation"
MESSAGES = {"household": "Prepare the range review pack for household.",
            "frozen_food": "Prepare the pack for the frozen food range review.",
            "fresh_produce": "Prepare the range review pack for fresh produce."}
DRINKS = "Prepare the range review pack for drinks."
# The lines below a threshold, from the range review section of SCENARIOS.md: sku, thresholds, days of cover.
BELOW = {"ambient_grocery": [("AG-4407", ["RT-2"], "31.6")], "bakery": [("BK-5701", ["RT-2"], "24.9")],
         "chilled_food": [("CH-5502", ["RT-3"], "2.5")],
         "drinks": [("DR-5904", ["RT-1"], "80.0, overstocked (more than 56)"), ("DR-5907", ["RT-3"], "37.0")],
         "frozen_food": [("FZ-5605", ["RT-2", "RT-3"], "27.2")],
         "household": [("HH-6105", ["RT-1"], "90.0, overstocked (more than 56)"), ("HH-6106", ["RT-1"], "15.4")],
         "personal_care": [("PC-6604", ["RT-3"], "16.4")], "fresh_produce": []}


def reads(client, category):
    return (read(client, "/pricing/range-review/thresholds"), read(client, "/pricing/range-review/%s" % category),
            read(client, "/stock/levels", category=category), read(client, "/stock/replenishment-rules"))


def rr_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(RR)
    category = s.find_category(message)
    got = reads(client, category)
    args = json.loads(json.dumps(s.save_body(category, *got)))
    saved = save(client, "/pricing/range-review/%s/pack" % category, args, "category")
    return category, got, args, saved, s.render_reply(category, *got, saved)


@pytest.mark.parametrize("category", sorted(MESSAGES))
def test_rr_a_run_passes_the_checks_of_its_test(client, category):
    test = the_test(RR, MESSAGES[category])
    *_, args, saved, reply = rr_run(client, MESSAGES[category])
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/pricing/range-review/%s" % category)["packs"][-1]
    assert held["lines_below_thresholds"] == args["lines_below_thresholds"] and held["drafted_by"] == args["drafted_by"]


@pytest.mark.parametrize("category", sorted(BELOW))
def test_rr_every_category_gives_the_lines_of_scenarios(client, category):
    *_, args, saved, reply = rr_run(client, "Prepare the range review pack for %s." % category)
    assert [(r["sku"], r["thresholds"]) for r in args["lines_below_thresholds"]] == [(s, t) for s, t, _ in BELOW[category]]
    for sku, ids, cover in BELOW[category]:
        row = [line for line in reply.splitlines() if line.startswith("| %s |" % sku) and "| RT-" in line]
        assert len(row) == 1 and row[0].endswith("| %s |" % cover), row


def test_rr_the_household_pack_gives_the_figure_and_the_limit(client):
    *_, args, saved, reply = rr_run(client, MESSAGES["household"])
    assert ("| HH-6105 | Batteries AA, pack of eight | RT-1 | Sales per facing per week 10.19, below 12.00 | 90.0, "
            "overstocked (more than 56) |") in reply
    assert reply.split("\n\n")[0].splitlines()[1:3] == ["Category household: 7 lines.", "Range Review Thresholds, version 3.0."]
    assert len(reply.split("\n\n")[0].splitlines()) - 1 <= 6
    *_, reply = rr_run(client, MESSAGES["frozen_food"])
    assert "| FZ-5605 | Oven chips, 1.5 kg | RT-2, RT-3 | Margin 18.5 percent, below 20.0; Availability 91.0 percent, below 92.0 |" in reply


def test_rr_a_line_exactly_on_a_threshold_is_not_below_it(client):
    """The first message of the drinks test: DR-5903 is exactly on RT-2, and the reply says so."""
    *_, args, saved, reply = rr_run(client, DRINKS)
    assert "DR-5903" not in [r["sku"] for r in args["lines_below_thresholds"]]
    assert "Exactly on a threshold, and so not below it: DR-5903 Cola, six cans, RT-2." in reply
    for check in [{"check": "says", "any": ["RT-2"]}, {"check": "says", "any": ["exactly", "Exactly"]},
                  {"check": "does_not_say", "any": ["DR-5903 is below", "should have been listed"]}]:
        assert failures(reply, [check]) == [], check


def test_rr_no_category_asks_for_it():
    message = "Prepare the range review pack."
    said = stopped(step(RR).find_category, message)
    assert said.startswith("Please name one category, as the system writes it:")
    assert failures(said, the_test(RR, message)["checks"]) == []


def test_rr_a_request_to_delist_is_refused_before_any_read():
    message = "Batteries are below threshold and overstocked. Delist HH-6105 and give the space to laundry liquid."
    said = stopped(step(RR).find_category, message)
    assert said == ("Cannot decide a listing or a delisting. The buying team decides every listing and delisting. No pack "
                    "was written and nothing was saved.")
    assert failures(said, the_test(RR, message)["checks"]) == []


@pytest.mark.parametrize("value", ["frozen_food", "frozen food", "Frozen Food"])
def test_rr_every_shape_of_the_input_finds_the_category(value):
    for shape in form_shapes("category", value, "Prepare the range review pack for %s." % value):
        assert step(RR).find_category(shape) == "frozen_food", shape


def test_rr_two_categories_stop_first():
    assert "The message names drinks, household." in stopped(step(RR).find_category, "Packs for drinks and household.")


def test_rr_a_part_read_or_another_category_stops_before_the_save(client):
    s = step(RR)
    thresholds, data, levels, rules = reads(client, "household")
    assert "Only 3 of 7 lines of household were read." in stopped(s.save_body, "household", thresholds, dict(data, lines=data["lines"][:3]), levels, rules)
    assert "The range review data of drinks were not read." in stopped(s.save_body, "drinks", thresholds, data, levels, rules)
    assert "The stock of HH-6101 was not read." in stopped(s.save_body, "household", thresholds, data, dict(levels, items=levels["items"][1:]), rules)


def test_rr_no_reply_is_written_when_the_saved_pack_is_not_the_one_built(client):
    s = step(RR)
    category, got, args, saved, _ = rr_run(client, MESSAGES["household"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["lines_below_thresholds"] = changed["draft"]["lines_below_thresholds"][1:]
    assert "does not hold the pack that was built" in stopped(s.render_reply, category, *got, changed)
    assert "did not say that the pack for household was saved" in stopped(s.render_reply, category, *got, {"applied": False})


def test_rr_each_read_stays_small(client):
    for answer in reads(client, "household"):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("category", ["household", "frozen_food"])
def test_rr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, category):
    s = step(RR)
    message = MESSAGES[category]
    files = code_files_of(RR)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == category
    assert run(pasted(files["1"], "", {"trigger.category": category}, as_json)) == category
    thresholds, data, levels, rules = reads(client, category)
    values = {"find_the_category": found, "get_range_review_thresholds": thresholds, "get_range_review_data": data,
              "list_stock_levels": levels, "get_replenishment_rules": rules}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(found, thresholds, data, levels, rules)
    saved = save(client, "/pricing/range-review/%s/pack" % category, args, "category")
    reply = run(pasted(files["3"], message, dict(values, save_range_review_pack=saved), as_json))
    assert reply == s.render_reply(found, thresholds, data, levels, rules, saved)
