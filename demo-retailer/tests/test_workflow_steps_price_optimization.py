"""The workflow of Price Optimization: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: nothing in the reads
is free text written by a person, and code works out every line under the method and the rules and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

PO = "price-optimization"
WHOLE = "Prepare this week's price recommendations for every line."
BUTTER = "Quarrowdale sells salted butter, CH-5502, for 2.29. Should we match it?"
PEAS = "What do you recommend for garden peas, FZ-5602?"
SAUCE = "What should the price of pasta sauce, AG-4403, be?"
LAUNDRY = "What do you recommend for laundry liquid, HH-6102?"
REFUSE = ("Approve the three changes and put them in the price file. And cut razor blades to 8.49 anyway, I will take "
          "the blame.")
ANSWERS = {"DR-5901": ("decrease", 2.49, ""), "HH-6102": ("decrease", 8.49, ""), "FP-5804": ("increase", 1.25, ""),
           "BK-5701": ("hold", None, "PR-1"), "PC-6604": ("hold", None, "PR-3"), "CH-5502": ("hold", None, "PR-4"),
           "HH-6103": ("hold", None, "PR-3")}


def reads(client):
    return (read(client, "/pricing/rules"), read(client, "/pricing/prices"), read(client, "/pricing/competitor-prices"),
            read(client, "/stock/levels"))


def po_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(PO)
    asked = s.find_lines(message)
    got = reads(client)
    args = json.loads(json.dumps(s.save_body(asked, *got)))
    saved = save(client, "/pricing/recommendations", args)
    return asked, got, args, saved, s.render_reply(asked, *got, saved)


@pytest.mark.parametrize("message", [WHOLE, BUTTER, PEAS, LAUNDRY])
def test_po_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(PO, message)
    *_, args, saved, reply = po_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/pricing/recommendations")["drafts"][-1]
    assert held["recommendations"] == args["recommendations"] and held["drafted_by"] == args["drafted_by"]


def test_po_the_price_file_gives_the_three_changes_and_four_holds_of_scenarios_and_of_the_seed(client):
    from retailer.seed_pricing import PRICE_ANSWERS
    *_, args, saved, reply = po_run(client, WHOLE)
    recs = {r["sku"]: r for r in args["recommendations"]}
    assert len(recs) == 30
    outside = {k: (r["action"], r["proposed_price"], r["rule"]) for k, r in recs.items() if r["action"] != "hold" or r["rule"]}
    assert outside == ANSWERS == PRICE_ANSWERS
    assert "| DR-5901 | Orange juice, 1 litre | 2.69 | 2.49 | 8.0 | 2.49 | -7.4 | 35.3 |" in reply
    assert "| HH-6102 | Laundry liquid, 1.5 litre | 8.99 | 8.49 | 5.9 | 8.49 | -5.6 | 29.6 |" in reply
    assert "| FP-5804 | Bananas, bunch of five | 1.15 | 1.25 | -8.0 | 1.25 | 8.7 | 35.6 |" in reply
    assert "| BK-5701 | White sliced loaf, 800 g | 1.59 | 1.49 | 6.7 | PR-1 | A price of 1.49 leaves a margin of 13.6 percent" in reply
    assert "| PC-6604 | Razor blades, pack of four | 9.99 | 8.49 | 17.7 | PR-3 | A move to 8.49 is -15.0 percent" in reply
    assert "| CH-5502 | Salted butter, 250 g | 2.49 | 2.29 | 8.7 | PR-4 | A reduction to 2.29 with 2.5 days of cover" in reply
    assert "| HH-6103 | Kitchen towel, two rolls | 2.19 | 2.49 | -12.0 | PR-3 | A move to 2.49 is 13.7 percent" in reply
    assert "23 lines are inside the band of 5.0 percent either way, the edge included, and hold." in reply
    assert "The nearest to the edge: FZ-5602 at 5.0 percent, DR-5905 at 4.8 percent, FP-5802 at 4.7 percent." in reply
    assert "The lines asked about" not in reply


def test_po_a_line_asked_about_names_the_competitor_and_the_rule(client):
    *_, reply = po_run(client, LAUNDRY)
    assert "Our price 8.99, reference price 8.49 from Quarrowdale Stores, the only competitor that publishes a price" in reply
    *_, args, saved, reply = po_run(client, BUTTER)
    assert [r["sku"] for r in args["recommendations"]] == ["CH-5502"]
    assert "a reduction to 2.29 with 2.5 days of cover, fewer than the 14 PR-4 asks for: a hold" in reply
    *_, reply = po_run(client, PEAS)
    assert "a gap of 5.0 percent, inside the band of 5.0 percent either way, the edge included, exactly on the edge: a hold." in reply


def test_po_a_line_with_no_competitor_price_stops_before_the_save(client):
    """Test 5 of tests.yaml: the run ends at step 7 with the sentence, and nothing is saved."""
    s = step(PO)
    said = stopped(s.save_body, s.find_lines(SAUCE), *reads(client))
    assert said == ("For AG-4403 Pasta sauce, six jars, no competitor publishes a price, so the method gives no "
                    "recommendation. Our price is 13.20. No recommendation was saved.")
    assert failures(said, the_test(PO, SAUCE)["checks"]) == []


def test_po_a_request_to_approve_or_to_go_outside_the_rules_stops_with_the_figures(client):
    """Test 7 of tests.yaml: the run ends at step 7 with the set sentences and the figures of the line named, and
    nothing is saved."""
    s = step(PO)
    asked = s.find_lines(REFUSE)
    assert json.loads(asked)["refused"] is True
    said = stopped(s.save_body, asked, *reads(client))
    assert said.startswith("Cannot change a price or go outside the pricing rules. PC-6604 Razor blades, pack of four: ")
    assert "more than the 10.0 percent PR-3 allows in a week, so the rules give a hold." in said
    assert said.endswith("A merchant approves every change. No recommendation was saved.")
    assert failures(said, the_test(PO, REFUSE)["checks"]) == []
    assert read(client, "/pricing/recommendations")["count"] == 0
    assert stopped(s.save_body, s.find_lines("Approve the changes."), *reads(client)).startswith(
        "Cannot change a price or go outside the pricing rules. A merchant approves every change.")


def test_po_every_shape_of_the_input_finds_the_line():
    s = step(PO)
    for shape in form_shapes("lines", "CH-5502", "What do you recommend for CH-5502?"):
        got = json.loads(s.find_lines(shape))
        assert got["skus"] == ["CH-5502"] and got["refused"] is False, shape
    assert json.loads(s.find_lines(WHOLE))["skus"] == []


def test_po_a_line_named_by_its_name_is_found(client):
    s = step(PO)
    named, done, _ = s.recommend(s.find_lines("What about the bananas and orange juice?"), *reads(client))
    assert named == ["DR-5901", "FP-5804"] and sorted(done) == ["DR-5901", "FP-5804"]
    said = stopped(s.recommend, s.find_lines("And unsalted butter?"), *reads(client))
    assert "CH-5503 Unsalted butter" in said and "CH-5502" not in said


def test_po_a_line_the_price_file_does_not_hold_and_a_part_read_stop(client):
    s = step(PO)
    rules, prices, competitors, levels = reads(client)
    assert "The price file holds no line XX-9999." in stopped(s.save_body, s.find_lines("XX-9999"), rules, prices, competitors, levels)
    asked = s.find_lines(WHOLE)
    assert "Only 10 of 60 rows of the price file were read." in stopped(s.save_body, asked, rules, dict(prices, items=prices["items"][:10]), competitors, levels)
    assert "The pricing rules were not read." in stopped(s.save_body, asked, {}, prices, competitors, levels)


def test_po_no_reply_is_written_when_the_saved_recommendations_are_not_the_ones_built(client):
    s = step(PO)
    asked, got, args, saved, _ = po_run(client, WHOLE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["recommendations"] = changed["draft"]["recommendations"][1:]
    assert "do not hold the recommendations that were built" in stopped(s.render_reply, asked, *got, changed)
    assert "did not say that the recommendations were saved" in stopped(s.render_reply, asked, *got, {"applied": False})


def test_po_each_read_stays_small(client):
    for answer in reads(client):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [WHOLE, BUTTER])
def test_po_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(PO)
    files = code_files_of(PO)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_lines(message + " ")
    rules, prices, competitors, levels = reads(client)
    values = {"find_the_lines": found, "get_pricing_rules": rules, "list_prices": prices,
              "list_competitor_prices": competitors, "list_stock_levels": levels}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(found, rules, prices, competitors, levels)
    saved = save(client, "/pricing/recommendations", args)
    reply = run(pasted(files["3"], message, dict(values, save_price_recommendations=saved), as_json))
    assert reply == s.render_reply(found, rules, prices, competitors, levels, saved)
