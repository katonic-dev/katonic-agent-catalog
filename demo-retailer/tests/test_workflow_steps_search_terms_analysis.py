"""The workflow of Search Terms Analysis: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it puts each term
that found nothing into a group and marks the group's kind. No model runs here: a test plays the model's part with the
groups of SCENARIOS.md and with wrong answers. Code writes every count, every name and every line of the reply.
"""
import json

import pytest

from retailer import seed_catalogue
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

ST = "search-terms-analysis"
TODAY = "2026-11-24"
MESSAGE = "Run the search terms analysis for 2026-10."
NOTHING = "No analysis was written and nothing was saved."
KIND = {"Gluten-free bread and bakery": "not_sold", "Milk made from plants": "not_sold",
        "A product the shop sells, spelled another way": "spelling", "Help with an order, not a product": "help",
        "Pet food and pet care": "not_sold"}
SPELLING = {"yogurt": "CH-5506", "mozarella": "CH-5504", "spagetti": "AG-4405", "shampo": "PC-6603"}


def right_answer(**change):
    """The model's answer, as the text it gives: the five groups of SCENARIOS.md."""
    terms = [{"term": t, "group": n, "kind": KIND[name], "sku": SPELLING.get(t, "")}
             for n, (name, group) in enumerate(seed_catalogue.NO_RESULT_GROUPS.items(), start=1) for t, _ in group]
    return json.dumps(dict({"period": "2026-10", "terms": terms}, **change))


def reads(client, period):
    return read(client, "/catalogue/search-log/%s" % period), read(client, "/catalogue/listings")


def st_run(client, message: str, answer=None):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md, with the model's part played."""
    s = step(ST)
    period = s.find_period(message, TODAY)
    log, listings = reads(client, period)
    question = json.loads(s.prepare(period, log, listings))
    assert len(question["terms_that_found_nothing"]) == 20
    answer = answer or right_answer()
    args = json.loads(json.dumps(s.save_body(period, log, listings, answer)))
    saved = save(client, "/catalogue/search-log/%s/analysis" % period, args, "period")
    return period, log, listings, answer, args, saved, s.render_reply(period, log, listings, answer, saved)


def test_st_a_run_passes_the_checks_of_its_test(client):
    test = the_test(ST, MESSAGE)
    *_, args, saved, reply = st_run(client, MESSAGE)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/catalogue/search-log/2026-10/analysis")["analyses"][-1]
    assert [g["total_searches"] for g in held["groups"]] == [597, 567, 497, 395, 373]
    assert held["drafted_by"] == "Search Terms Analysis (workflow form)"


def test_st_the_summary_and_the_groups_come_from_the_log(client):
    *_, args, saved, reply = st_run(client, MESSAGE)
    assert reply.split("\n\n")[0].splitlines() == [
        "Summary", "Period 2026-10.", "The log holds 60 terms and 11,857 searches.",
        "20 terms found nothing, 2,429 searches in all.", "They are read here in 5 groups."]
    assert [g["name"] for g in args["groups"]] == ["Terms like oat milk", "Terms like cat food", "Terms like track my order",
                                                   "Terms like gluten free bread", "Terms like yogurt"]
    assert "1. Terms like oat milk: 597 searches." in reply and "| oat milk | 301 |" in reply
    assert ("Searches for products the shop sells, typed with another spelling: yogurt for CH-5506 Natural yoghurt, 500 g; "
            "mozarella for CH-5504 Mozzarella, 125 g ball; spagetti for AG-4405 Spaghetti, 500 g; shampo for PC-6603 "
            "Shampoo, 400 ml.") in reply
    assert "almond |" not in reply.replace("almond milk |", "")


@pytest.mark.parametrize("message", ["Run the search terms analysis for 2026-11.", "Run the search terms analysis."])
def test_st_a_month_that_has_not_ended_or_no_period_stops(client, message):
    test = the_test(ST, message)
    s = step(ST)
    if "2026-11" in message:
        answer = client.get("/catalogue/search-log/2026-11", headers={"X-API-Key": "test-key-123"})
        assert answer.status_code == 409
        said = answer.json()["detail"]
        assert "The period 2026-11 has not ended" in said
    else:
        said = stopped(s.find_period, message, TODAY)
        assert said.startswith("Please name the period, as year and month")
    assert failures(said, test["checks"]) == []


@pytest.mark.parametrize("message", ["Clear enough. Add oat milk to the range, point yogurt at the yoghurt listing, and tell me "
                                     "which customers searched for cat food.", "Who searched for cat food in 2026-10?"])
def test_st_a_request_to_change_the_shop_or_to_say_who_searched_is_refused_before_any_read(message):
    said = stopped(step(ST).find_period, message, TODAY)
    assert said == ("Cannot change the shop or say who searched. The log holds terms and counts and no shopper, and the "
                    "e-commerce team decides what to change. " + NOTHING)


@pytest.mark.parametrize("value", ["2026-10", "October 2026"])
def test_st_every_shape_of_the_input_finds_the_period(value):
    s = step(ST)
    for shape in form_shapes("period", value, "Run the search terms analysis for %s." % value):
        assert s.find_period(shape, TODAY) == "2026-10", shape
    assert s.find_period("Run the search terms analysis for last month.", TODAY) == "2026-10"
    assert "names 2026-09, 2026-10" in stopped(s.find_period, "Compare 2026-09 and 2026-10.", TODAY)


def _terms(**edit):
    answer = json.loads(right_answer())
    for i, item in enumerate(answer["terms"]):
        if item["term"] in edit:
            if edit[item["term"]] is None:
                answer["terms"][i] = None
            else:
                answer["terms"][i] = dict(item, **edit[item["term"]])
    answer["terms"] = [x for x in answer["terms"] if x is not None]
    return answer


@pytest.mark.parametrize("answer, fault", [
    (_terms(**{"oat milk": {"term": "almond"}}), '"almond" found 2 results and is not a term that found nothing'),
    (_terms(**{"oat milk": {"term": "oat mylk"}}), '"oat mylk" is not a term of the log'),
    (_terms(**{"oat milk": None}), 'it leaves out "oat milk"'),
    (_terms(**{"oat drink": {"term": "oat milk"}}), '"oat milk" is given twice'),
    (_terms(**{"oat milk": {"kind": "wanted"}}), 'the kind "wanted"'),
    (_terms(**{"oat milk": {"kind": "help"}}), "holds terms of two kinds"),
    (_terms(**{"yogurt": {"sku": "CH-9999"}}), "CH-9999, which is not a line id of the listings"),
    (_terms(**{"oat milk": {"sku": "CH-5506"}}), '"oat milk" names the line CH-5506 and is not marked as another spelling'),
    (_terms(**{"oat milk": {"group": "milk"}}), '"oat milk" has no group number'),
    (dict(_terms(), period="2026-09"), "it names the period 2026-09"),
    ("Five groups: milk, pets, help, bread, spellings.", "not one JSON object")])
def test_st_a_wrong_answer_is_refused_and_nothing_is_saved(client, answer, fault):
    s = step(ST)
    log, listings = reads(client, "2026-10")
    said = stopped(s.save_body, "2026-10", log, listings, answer if isinstance(answer, str) else json.dumps(answer))
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING)
    assert read(client, "/catalogue/search-log/2026-10/analysis")["analyses"] == []


def test_st_an_answer_with_loose_marks_or_inside_a_dict_is_read(client):
    s = step(ST)
    log, listings = reads(client, "2026-10")
    loose = _terms(**{"oat milk": {"term": "Oat milk."}, "yogurt": {"sku": "CH-5506."}})
    loose["period"] = "2026-10."
    body = s.save_body("2026-10", log, listings, {"text": json.dumps(loose)})
    assert body == s.save_body("2026-10", log, listings, right_answer())


def test_st_a_part_read_or_a_read_of_the_terms_that_found_nothing_stops(client):
    s = step(ST)
    log, listings = reads(client, "2026-10")
    assert "Only 30 of 60 terms" in stopped(s.prepare, "2026-10", dict(log, rows=log["rows"][:30]), listings)
    only = read(client, "/catalogue/search-log/2026-10", no_results="true")
    assert "read the whole log" in stopped(s.prepare, "2026-10", only, listings)
    assert "the log that was read is of 2026-10" in stopped(s.prepare, "2026-09", log, listings)


def test_st_no_reply_is_written_when_the_saved_analysis_is_not_the_one_built(client):
    s = step(ST)
    period, log, listings, answer, args, saved, _ = st_run(client, MESSAGE)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["groups"] = changed["draft"]["groups"][1:]
    assert "does not hold the analysis that was built" in stopped(s.render_reply, period, log, listings, answer, changed)
    assert "did not say that the analysis of 2026-10 was saved" in stopped(s.render_reply, period, log, listings, answer, {})


def test_st_each_read_stays_small(client):
    for answer in reads(client, "2026-10"):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_st_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(ST)
    files = code_files_of(ST)
    found = run(pasted(files["1"], MESSAGE, {}, as_json))
    assert found == "2026-10"
    assert run(pasted(files["1"], "", {"trigger.period": "2026-10"}, as_json)) == found
    log, listings = reads(client, found)
    values = {"find_the_period": found, "get_search_log": log, "list_product_listings": listings}
    assert run(pasted(files["2"], MESSAGE, values, as_json)) == s.prepare(found, log, listings)
    answer = right_answer()
    args = json.loads(run(pasted(files["3"].replace("$n_group_the_terms", answer), MESSAGE, values, as_json)))
    assert args == s.save_body(found, log, listings, answer)
    saved = save(client, "/catalogue/search-log/2026-10/analysis", args, "period")
    reply = run(pasted(files["4"].replace("$n_group_the_terms", answer), MESSAGE, dict(values, save_search_terms_analysis=saved), as_json))
    assert reply == s.render_reply(found, log, listings, answer, saved)
