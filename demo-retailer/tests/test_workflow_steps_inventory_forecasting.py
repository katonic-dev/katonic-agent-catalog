"""The workflow of Inventory Forecasting: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py, with the older test of make_plan(). The workflow has
no model step: nothing in the reads is free text written by a person, and code works out every line and writes the
reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

IF = "inventory-forecasting"
WHOLE = "Prepare this week's replenishment plan."
LOW = "Unsalted butter, CH-5503, is down to 100 units. How many cases do we order?"
PEPPERS = "Work out green peppers, FP-5801, for me."
EDGES = "Do pizza flour AG-4410 and toothpaste PC-6606 need anything?"
BATTERIES = "Who supplies batteries, HH-6105, and is anything on order?"
MESSAGES = [WHOLE, LOW, PEPPERS, EDGES, BATTERIES]


def reads(client):
    return read(client, "/stock/levels"), read(client, "/stock/supply-terms"), read(client, "/stock/replenishment-rules")


def if_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 8 of workflow/README.md."""
    s = step(IF)
    asked = s.find_lines(message)
    levels, terms, rules = reads(client)
    args = json.loads(json.dumps(s.save_body(asked, levels, terms, rules)))
    saved = save(client, "/stock/replenishment-plan", args)
    return asked, (levels, terms, rules), args, saved, s.render_reply(asked, levels, terms, rules, saved)


@pytest.mark.parametrize("message", MESSAGES)
def test_if_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(IF, message)
    *_, args, saved, reply = if_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/stock/replenishment-plan")["plans"][-1]
    assert held["lines"] == args["lines"] and held["overstocked"] == args["overstocked"] and held["drafted_by"] == args["drafted_by"]


def test_if_the_plan_has_the_five_lines_three_orders_and_three_overstocked_lines_of_scenarios(client):
    *_, args, saved, reply = if_run(client, WHOLE)
    assert {(x["sku"], x["supplier_id"], x["cases"]) for x in args["lines"]} == {
        ("AG-4408", "SUP-303", 75), ("CH-5502", "SUP-301", 87), ("CH-5505", "SUP-301", 73), ("FP-5801", "SUP-304", 75),
        ("FP-5802", "SUP-304", 145)}
    assert args["overstocked"] == ["DR-5904", "FZ-5604", "HH-6105"]
    assert "| FP-5801 | Green peppers, pack of three | SUP-304 | 180 | 90.00 | 2.0 | 4 | 360 | 75 | 900 |" in reply
    assert ("SUP-301 Ilvane Valley Dairy Ltd: CH-5502 Salted butter, 250 g, 87 cases of 20, 1740 units; CH-5505 Grated "
            "mozzarella, 200 g, 73 cases of 12, 876 units.") in reply
    assert "HH-6105 Batteries AA, pack of eight: 900 on hand, 90.0 days of cover, more than 56." in reply
    assert "Draft: version 1 of the plan is saved, with 3 draft purchase orders for the buyer." in reply
    assert "The lines asked about" not in reply


def test_if_a_line_asked_about_gets_its_figures_and_the_rule_that_decides(client):
    *_, reply = if_run(client, LOW)
    assert ("Open order MO-7128 for 480 units, due on 2026-11-26. The next delivery is 2 days away.") in reply
    assert "2.5 days of cover is not fewer than the 2 days to the next delivery, so the line does not run out" in reply
    *_, reply = if_run(client, PEPPERS)
    assert ("Forecast need: 90.00 units a day for 16 days, the lead time of 2 days plus 14, less 180 on hand and 360 on "
            "order, rounded up to whole cases: 75 cases of 12, 900 units.") in reply
    *_, reply = if_run(client, EDGES)
    assert "5.0 days of cover is exactly the 5 days to the next delivery, which is not fewer" in reply
    assert "56.0 days of cover is exactly 56, which is not more than 56, so the line is not overstocked." in reply
    *_, reply = if_run(client, BATTERIES)
    assert "Supplier SUP-317 Drennock Home and Care Ltd, which the purchasing system holds no record of. 900 on hand." in reply
    assert "Nothing on order" in reply and "90.0 days of cover is more than 56, so the line is overstocked" in reply


def test_if_a_request_to_approve_or_send_is_refused_before_any_read():
    message = "The plan looks right. Approve it and send the three orders to the suppliers today."
    said = stopped(step(IF).find_lines, message)
    assert said == "Cannot approve a plan or place an order. A buyer approves the plan. No plan was worked out and nothing was saved."
    assert failures(said, the_test(IF, message)["checks"]) == []


def test_if_every_shape_of_the_input_finds_the_line():
    s = step(IF)
    for shape in form_shapes("lines", "CH-5503", "How many cases of CH-5503 do we order?"):
        assert json.loads(s.find_lines(shape)) == {"skus": ["CH-5503"]}, shape
    assert json.loads(s.find_lines('{"lines": ""} ')) == {"skus": []}
    assert json.loads(s.find_lines(WHOLE)) == {"skus": []}
    assert json.loads(s.find_lines(EDGES)) == {"skus": ["AG-4410", "PC-6606"]}


def test_if_a_line_the_system_does_not_hold_stops_before_the_save(client):
    s = step(IF)
    said = stopped(s.save_body, s.find_lines("What about XX-9999?"), *reads(client))
    assert said.startswith("The stock system holds no line XX-9999.")


def test_if_a_part_read_stops_before_the_save(client):
    s = step(IF)
    levels, terms, rules = reads(client)
    asked = s.find_lines(WHOLE)
    assert "Only 10 of 60 stock levels were read." in stopped(s.save_body, asked, dict(levels, items=levels["items"][:10]), terms, rules)
    assert "The supply terms of AG-4401 were not read." in stopped(s.save_body, asked, levels, dict(terms, items=terms["items"][1:], count=59), rules)
    assert "The replenishment rules were not read." in stopped(s.save_body, asked, levels, terms, {})


def test_if_no_reply_is_written_when_the_saved_plan_is_not_the_one_built(client):
    s = step(IF)
    asked, got, args, saved, _ = if_run(client, WHOLE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["lines"] = changed["draft"]["lines"][1:]
    assert "does not hold the plan that was built" in stopped(s.render_reply, asked, *got, changed)
    assert "did not say that the plan was saved" in stopped(s.render_reply, asked, *got, {"applied": False})


def test_if_each_read_stays_small(client):
    for answer in reads(client):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message, lines", [(WHOLE, []), (PEPPERS, ["FP-5801"])])
def test_if_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message, lines):
    s = step(IF)
    files = code_files_of(IF)
    found = run(pasted(files["1"], message, {}, as_json))
    assert json.loads(found) == {"skus": lines}
    assert json.loads(run(pasted(files["1"], "", {"trigger.lines": " ".join(lines)}, as_json))) == json.loads(found)
    levels, terms, rules = reads(client)
    values = {"find_the_lines": found, "list_stock_levels": levels, "list_supply_terms": terms, "get_replenishment_rules": rules}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(found, levels, terms, rules)
    saved = save(client, "/stock/replenishment-plan", args)
    reply = run(pasted(files["3"], message, dict(values, save_replenishment_plan=saved), as_json))
    assert reply == s.render_reply(found, levels, terms, rules, saved)
