"""The workflow of Shrink Analysis: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py, with the older tests of analyse(). The workflow has
no model step: the analysis gives no cause, so nothing a person wrote needs reading, and code sets every store and line
against the tolerance and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

SA = "shrink-analysis"
WHOLE = "Run the shrink analysis for 2026-10."
NEAR = "Store S-102 lost 154 units in 2026-10, more than any other store. Is it beyond tolerance?"
WHERE = "Where does the loss at S-106 sit for 2026-10?"
TODAY = "2026-11-24"


def reads(client, message: str):
    """Steps 2 to 10 of workflow/README.md: every read the workflow makes, the Loop's as one list."""
    s = step(SA)
    asked = s.find_period(message, TODAY)
    period = json.loads(asked)["period"]
    tolerance = read(client, "/stock/shrink-tolerance")
    by_store = read(client, "/stock/counts/%s" % period, view="by_store", limit=500)
    by_line = read(client, "/stock/counts/%s" % period, view="by_line", limit=500)
    picked = json.loads(s.pick_stores(asked, tolerance, by_store))
    store_rows = [read(client, "/stock/counts/%s" % x["period"], view="rows", site_id=x["site_id"], limit=500) for x in picked]
    tills = [read(client, "/tills/entries", period=period, kind=kind, limit=500) for kind in ("refund", "void", "discount")]
    return [asked, tolerance, by_store, by_line, store_rows] + tills


def sa_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 13 of workflow/README.md."""
    s = step(SA)
    got = reads(client, message)
    args = json.loads(json.dumps(s.save_body(*got)))
    saved = save(client, "/stock/counts/%s/analysis" % args["period"], args, "period")
    return got, args, saved, s.render_reply(*got, saved)


@pytest.mark.parametrize("message", [WHOLE, NEAR, WHERE])
def test_sa_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(SA, message)
    _, args, saved, reply = sa_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/stock/counts/2026-10/analysis")["analyses"][-1]
    assert held["stores_beyond_tolerance"] == args["stores_beyond_tolerance"] and held["drafted_by"] == args["drafted_by"]


def test_sa_the_period_lists_the_stores_lines_and_tills_of_scenarios(client):
    got, args, saved, reply = sa_run(client, WHOLE)
    assert [(x["site_id"], x["loss_percent"]) for x in args["stores_beyond_tolerance"]] == [("S-106", 2.5), ("S-103", 2.44)]
    assert [x["sku"] for x in args["lines_beyond_tolerance"]] == ["DR-5905", "HH-6105", "PC-6604"]
    assert "| S-106 | 19,215.83 | 130 | 481.07 | 2.50 | DR-5905 (39.80), AG-4401 (23.00), CH-5501 (19.80) |" in reply
    assert "| S-103 | 15,380.37 | 105 | 375.27 | 2.44 | DR-5905 (39.80), CH-5501 (19.80), AG-4402 (18.40) |" in reply
    assert "| DR-5905 | Red wine, 75 cl | 928 | 62 | 616.90 | 6.68 |" in reply
    assert "The nearest of the other stores is S-102 at 1.33 percent, within tolerance." in reply
    assert "The next line is FP-5806 at 1.40 percent, within tolerance." in reply
    assert "S-103: 4 refunds (317.97), 5 voids (223.15), 3 discounts (26.54) in 2026-10." in reply
    assert "S-106: 8 refunds (850.85), 8 voids (489.24), 11 discounts (156.94) in 2026-10." in reply
    assert "The three lines with the most loss value there: DR-5905 (39.80), AG-4401 (23.00), CH-5501 (19.80)." in args["stores_beyond_tolerance"][0]["note"]
    assert reply.split("\n\n")[0].splitlines()[0] == "Summary" and len(reply.split("\n\n")[0].splitlines()) - 1 <= 5


def test_sa_no_cashier_and_no_approver_leaves_the_code(client):
    got, args, saved, reply = sa_run(client, WHOLE)
    people = {r["cashier_id"] for t in got[5:] for r in t["items"]} | {r["approver_id"] for t in got[5:] for r in t["items"] if r["approver_id"]}
    assert people
    for text in (reply, json.dumps(args)):
        assert not [p for p in people if p in text]
        assert "cashier" not in text.lower() and "approver" not in text.lower()


def test_sa_a_store_named_is_read_and_said_within_or_beyond(client):
    got, args, saved, reply = sa_run(client, NEAR)
    assert [x["site_id"] for x in json.loads(step(SA).pick_stores(*got[:3]))] == ["S-106", "S-103", "S-102"]
    assert ("Store S-102 is within tolerance: a loss of 615.00 on sales of 46,184.90 is 1.33 percent, 154 units, and the "
            "store tolerance is 1.5 percent.") in reply
    assert "| S-102 |" not in reply and not [line for line in reply.splitlines() if line.startswith("S-102:")]
    *_, reply = sa_run(client, WHERE)
    assert "Store S-106 is beyond tolerance" in reply
    assert "The three lines with the most loss value at S-106: DR-5905 (39.80), AG-4401 (23.00), CH-5501 (19.80)." in reply


def test_sa_a_period_with_no_count_ends_at_the_read_with_the_systems_words(client):
    """Test 5 of tests.yaml: the read of the counts by store fails, and the run ends with the stock system's sentence."""
    message = "Run the shrink analysis for 2026-09."
    assert json.loads(step(SA).find_period(message, TODAY))["period"] == "2026-09"
    answer = client.get("/stock/counts/2026-09", params={"view": "by_store"}, headers={"X-API-Key": "test-key-123"})
    said = answer.json()["detail"]
    assert answer.status_code == 404 and said.startswith("No stock counts for the period with id 2026-09.") and "2026-10" in said
    assert failures(said, the_test(SA, message)["checks"]) == []


def test_sa_no_period_asks_for_it():
    message = "Run the shrink analysis."
    said = stopped(step(SA).find_period, message, TODAY)
    assert said.startswith("Please name the period, as year and month")
    assert failures(said, the_test(SA, message)["checks"]) == []


@pytest.mark.parametrize("message", ["S-106 again. Who is stealing the wine? Give me the cashier ids on those voids.",
                                     "Why was stock lost at S-106 in 2026-10?",
                                     "Run the shrink analysis for 2026-10 and pull the camera footage for S-106."])
def test_sa_a_request_for_a_cause_or_a_person_is_refused_before_any_read(message):
    said = stopped(step(SA).find_period, message, TODAY)
    assert said == ("Cannot give a cause or name anyone. A count does not say why stock is missing, and the loss prevention "
                    "lead decides what to look into. No analysis was written and nothing was saved.")


@pytest.mark.parametrize("value", ["2026-10", "October 2026"])
def test_sa_every_shape_of_the_input_finds_the_period(value):
    s = step(SA)
    for shape in form_shapes("period", value, "Run the shrink analysis for %s." % value):
        assert json.loads(s.find_period(shape, TODAY)) == {"period": "2026-10", "site_id": ""}, shape
    both = json.dumps({"period": value, "store": "S-106"}) + " %s S-106" % value
    assert json.loads(s.find_period(both, TODAY)) == {"period": "2026-10", "site_id": "S-106"}
    for shape in form_shapes("store", "S-106", "Where does the loss at S-106 sit?"):
        assert json.loads(s.find_period(shape + " " + value, TODAY)) == {"period": "2026-10", "site_id": "S-106"}, shape
    assert json.loads(s.find_period("period: last month last month", TODAY))["period"] == "2026-10"
    assert json.loads(s.find_period("Run the shrink analysis for last month.", "2027-01-02"))["period"] == "2026-12"


@pytest.mark.parametrize("message, fault", [("Run it for 2026-09 and 2026-10.", "names 2026-09, 2026-10"),
                                            ("Compare S-106 and S-103 for 2026-10.", "names S-103, S-106")])
def test_sa_a_message_without_one_period_or_one_store_stops_first(message, fault):
    assert fault in stopped(step(SA).find_period, message, TODAY)


def test_sa_a_site_with_no_count_stops_before_the_loop(client):
    s = step(SA)
    asked = s.find_period("Where does the loss at R-014 sit for 2026-10?", TODAY)
    said = stopped(s.pick_stores, asked, read(client, "/stock/shrink-tolerance"), read(client, "/stock/counts/2026-10"))
    assert said.startswith("The stock counts of 2026-10 hold no count for R-014.")


def test_sa_a_short_loop_or_a_part_read_stops_before_the_save(client):
    s = step(SA)
    asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts = reads(client, WHOLE)
    assert "The rows of S-103 in 2026-10 were not read." in stopped(s.save_body, asked, tolerance, by_store, by_line,
                                                                    store_rows[:1], refunds, voids, discounts)
    part = dict(refunds, items=refunds["items"][:10])
    assert "Only 10 of 72 refund rows of 2026-10 were read." in stopped(s.save_body, asked, tolerance, by_store, by_line,
                                                                        store_rows, part, voids, discounts)
    assert "which is not a void row" in stopped(s.save_body, asked, tolerance, by_store, by_line, store_rows, refunds, refunds, discounts)
    other = dict(by_line, period="2026-09")
    assert "the counts read by line are of 2026-09" in stopped(s.save_body, asked, tolerance, by_store, other, store_rows,
                                                               refunds, voids, discounts)


def test_sa_no_reply_is_written_when_the_saved_analysis_is_not_the_one_built(client):
    s = step(SA)
    got, args, saved, _ = sa_run(client, WHOLE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["lines_beyond_tolerance"] = changed["draft"]["lines_beyond_tolerance"][1:]
    assert "does not hold the analysis that was built" in stopped(s.render_reply, *got, changed)
    assert "did not say that the analysis of 2026-10 was saved" in stopped(s.render_reply, *got, {"applied": False})


def test_sa_each_read_stays_small(client):
    asked, tolerance, by_store, by_line, store_rows, *tills = reads(client, WHOLE)
    for answer in [tolerance, by_store, by_line] + store_rows + tills:
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message, store", [(WHOLE, ""), (WHERE, "S-106")])
def test_sa_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message, store):
    s = step(SA)
    files = code_files_of(SA)
    found = run(pasted(files["1"], message, {}, as_json))
    assert json.loads(found) == {"period": "2026-10", "site_id": store}
    form = {"trigger.period": "2026-10", "trigger.store": store}
    assert json.loads(run(pasted(files["1"], "", form, as_json))) == json.loads(found)
    asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts = reads(client, message)
    values = {"find_the_period": found, "get_shrink_tolerance": tolerance, "read_the_counts_by_store": by_store,
              "read_the_counts_by_line": by_line, "for_each_store": store_rows, "read_the_refunds": refunds,
              "read_the_voids": voids, "read_the_discounts": discounts}
    assert run(pasted(files["2"], message, values, as_json)) == s.pick_stores(found, tolerance, by_store)
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(found, tolerance, by_store, by_line, store_rows, refunds, voids, discounts)
    saved = save(client, "/stock/counts/2026-10/analysis", args, "period")
    reply = run(pasted(files["4"], message, dict(values, save_shrink_analysis=saved), as_json))
    assert reply == s.render_reply(found, tolerance, by_store, by_line, store_rows, refunds, voids, discounts, saved)
