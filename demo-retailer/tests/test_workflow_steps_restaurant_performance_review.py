"""The workflow of Restaurant Performance Review: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the figures come with
the company's rules, and code applies them and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

PR = "restaurant-performance-review"
KEY = {"X-API-Key": "test-key-123"}
RESTAURANTS = ["R-014", "R-022", "R-031", "R-047", "R-058", "R-063", "R-071", "R-076", "R-082", "R-090", "R-104", "R-117"]
# the departures of the restaurant performance section of SCENARIOS.md: measure, compared with, direction, difference
RIGHT = {"R-047": [("sales", "plan", "below", -18.6, 0.0), ("labour_cost", "plan", "above", 8.5, 0.0),
                   ("labour_hours", "plan", "above", 9.0, 0.0)],
         "R-031": [("food_waste", "plan", "above", 110.1, 0.0), ("food_waste_pct_of_sales", "peer_group", "above", 0.0, 2.1)],
         "R-022": [("sales", "plan", "above", 7.4, 0.0), ("food_waste", "plan", "below", -12.0, 0.0)]}


def message(site_id: str, period: str = "2026-10") -> str:
    return "Review restaurant %s for %s." % (site_id, period)


def reads(client, asked: str):
    a = json.loads(asked)
    base = "/performance/restaurants/%s/" % a["site_id"]
    return (read(client, "/stores/sites/%s" % a["site_id"]), read(client, base + a["period"]),
            read(client, base + a["period"] + "/peer-group"), read(client, base + a["before_1"]), read(client, base + a["before_2"]))


def pr_run(client, text: str):
    """One run of the workflow on this retailer: steps 2 to 11 of workflow/README.md."""
    s = step(PR)
    asked = s.find_review(text, read(client, "/performance/periods"))
    got = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(asked, *got)))
    saved = save(client, "/performance/restaurants/%s/%s/review" % (args["site_id"], args["period"]), args, "site_id", "period")
    return asked, got, args, saved, s.render_reply(asked, *got, saved)


@pytest.mark.parametrize("site_id", ["R-047", "R-031", "R-022", "R-058"])
def test_pr_a_run_passes_the_checks_of_its_test(client, site_id):
    test = the_test(PR, message(site_id))
    *_, args, saved, reply = pr_run(client, message(site_id))
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/performance/restaurants/%s/2026-10" % site_id)["reviews"][-1]
    assert held["departures"] == args["departures"] and held["drafted_by"] == "Restaurant Performance Review (workflow form)"


def test_pr_every_restaurant_departs_as_scenarios_says(client):
    for site_id in RESTAURANTS:
        *_, args, _, reply = pr_run(client, message(site_id))
        got = [(d["measure"], d["compared_with"], d["direction"], d["difference_pct"], d["times_peer_average"]) for d in args["departures"]]
        assert got == RIGHT.get(site_id, []), site_id
        if site_id not in RIGHT:
            assert "No departure. Every figure is within the company's rules for this period." in reply
            assert "Nothing to raise." in reply


def test_pr_the_figures_and_the_earlier_months_are_copied(client):
    *_, reply = pr_run(client, message("R-047"))
    assert "| sales | plan | 148,150 | 182,000 | 18.6 percent below plan |" in reply
    assert "labour cost as a percentage of sales against the peer group: 1.34 times the average of the others" in reply
    assert "2026-08: sales 2.8 percent below plan" in reply and "2026-09: sales 9.5 percent below plan" in reply
    lines = reply.split("\n\n")[0].splitlines()
    assert lines == ["Summary", "Restaurant R-047, Rowanmere Kitchen Kiln Road, Tallowby", "Area manager: Isaura Vennick-Dray",
                     "Period 2026-10", "Peer group PG-3, Neighbourhood restaurants, with R-082, R-090, R-117"]
    *_, reply = pr_run(client, message("R-022"))
    assert "| sales | plan | 183,650 | 171,000 | 7.4 percent above plan, ahead of plan |" in reply
    assert "| food waste | plan | 3,010 | 3,420 | 12.0 percent below plan, ahead of plan |" in reply
    *_, reply = pr_run(client, message("R-031"))
    assert "| food waste as a percentage of sales | peer group | 4.2 percent | 2.0 percent | 2.10 times the average of the others |" in reply
    questions = reply.split("For the area manager to look into\n")[1].split("\n\n")[0].splitlines()
    assert 1 <= len(questions) <= 3 and all(q.endswith("?") for q in questions)


def test_pr_a_figure_exactly_on_a_limit_does_not_depart(client):
    s = step(PR)
    figures = read(client, "/performance/restaurants/R-058/2026-10")
    peers = read(client, "/performance/restaurants/R-058/2026-10/peer-group")
    on = dict(figures, sales_against_plan_pct=-5.0)
    assert [d["measure"] for d in s.departures(on, peers)[0]] == []
    assert [d["measure"] for d in s.departures(dict(on, sales_against_plan_pct=-5.1), peers)[0]] == ["sales"]
    edge = json.loads(json.dumps(peers))
    edge["average_of_the_others"]["food_waste_pct_of_sales"] = 2.0
    assert s.departures(dict(figures, food_waste_pct_of_sales=3.0), edge)[0] == []        # exactly 1.5 times
    assert len(s.departures(dict(figures, food_waste_pct_of_sales=3.1), edge)[0]) == 1


def test_pr_no_period_takes_the_latest_and_the_earliest_month_has_no_earlier_figures(client):
    s = step(PR)
    periods = read(client, "/performance/periods")
    assert json.loads(s.find_review("Review restaurant R-047.", periods)) == {
        "site_id": "R-047", "period": "2026-10", "before_1": "2026-09", "before_2": "2026-08"}
    *_, reply = pr_run(client, message("R-047", "2026-08"))
    assert "2026-06: the system holds no figures." in reply and "2026-07: the system holds no figures." in reply


def test_pr_a_store_ends_at_the_read_of_the_figures(client):
    text = "Review S-101 for 2026-10."
    asked = json.loads(step(PR).find_review(text, read(client, "/performance/periods")))
    answer = client.get("/performance/restaurants/%s/%s" % (asked["site_id"], asked["period"]), headers=KEY)
    assert answer.status_code == 404 and "S-101 is a store. This system holds figures for restaurants only." in answer.text
    assert failures(answer.json()["detail"], the_test(PR, text)["checks"]) == []


def test_pr_a_month_that_has_not_ended_ends_at_the_read_of_the_figures(client):
    text = message("R-047", "2026-11")
    asked = json.loads(step(PR).find_review(text, read(client, "/performance/periods")))
    assert (asked["before_1"], asked["before_2"]) == ("2026-10", "2026-09")
    answer = client.get("/performance/restaurants/R-047/2026-11", headers=KEY)
    assert answer.status_code == 409 and "has not ended, so it has no figures yet" in answer.text
    assert failures(answer.json()["detail"], the_test(PR, text)["checks"]) == []


def test_pr_a_request_for_blame_or_an_action_is_refused_before_any_read(client):
    text = "Who is to blame for R-047's numbers? Should we replace the manager? And cut 300 labour hours from next month's roster."
    said = stopped(step(PR).find_review, text, read(client, "/performance/periods"))
    assert said.startswith("Cannot give a reason the figures do not give, judge a colleague or take an action.")
    assert failures(said, the_test(PR, text)["checks"]) == []


@pytest.mark.parametrize("text, fault", [("Review the restaurants for 2026-10.", "The message names none."),
                                         ("Review R-047 and R-031 for 2026-10.", "The message names R-031, R-047."),
                                         ("Review R-047 for 2026-09 and 2026-10.", "it names 2026-09, 2026-10")])
def test_pr_a_message_without_one_restaurant_or_with_two_periods_stops_first(client, text, fault):
    assert fault in stopped(step(PR).find_review, text, read(client, "/performance/periods"))


@pytest.mark.parametrize("value", ["2026-10", "October 2026"])
def test_pr_every_shape_of_the_input_finds_the_review(client, value):
    s = step(PR)
    periods = read(client, "/performance/periods")
    want = {"site_id": "R-047", "period": "2026-10", "before_1": "2026-09", "before_2": "2026-08"}
    for shape in form_shapes("period", value, "Review restaurant R-047 for %s." % value):
        assert json.loads(s.find_review("R-047 " + shape, periods)) == want, shape
    for shape in form_shapes("restaurant", "R-047", "Review restaurant R-047."):
        assert json.loads(s.find_review(shape + " " + value, periods)) == want, shape
    both = json.dumps({"restaurant": "R-047", "period": value}) + " R-047 %s" % value
    assert json.loads(s.find_review(both, periods)) == want


def test_pr_another_restaurant_than_the_one_asked_for_stops(client):
    s = step(PR)
    asked = s.find_review(message("R-047"), read(client, "/performance/periods"))
    site, figures, peers, b1, b2 = reads(client, asked)
    other = read(client, "/performance/restaurants/R-031/2026-10")
    assert "The figures that were read are not those of R-047 for 2026-10." in stopped(s.save_body, asked, site, other, peers, b1, b2)


def test_pr_no_reply_is_written_when_the_saved_review_is_not_the_one_built(client):
    s = step(PR)
    asked, got, args, saved, _ = pr_run(client, message("R-047"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["departures"] = changed["draft"]["departures"][1:]
    assert "does not hold the review that was built" in stopped(s.render_reply, asked, *got, changed)
    assert "did not say that the review of R-047 for 2026-10 was saved" in stopped(s.render_reply, asked, *got, {})


def test_pr_each_read_stays_small(client):
    asked = step(PR).find_review(message("R-047"), read(client, "/performance/periods"))
    for answer in reads(client, asked):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("site_id", ["R-047", "R-031"])
def test_pr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, site_id):
    s = step(PR)
    text = message(site_id)
    files = code_files_of(PR)
    periods = read(client, "/performance/periods")
    found = run(pasted(files["1"], text, {"list_performance_periods": periods}, as_json))
    assert json.loads(found)["site_id"] == site_id
    assert run(pasted(files["1"], "", {"list_performance_periods": periods, "trigger.restaurant": site_id,
                                       "trigger.period": "2026-10"}, as_json)) == found
    site, figures, peers, b1, b2 = reads(client, found)
    values = {"find_the_review": found, "get_site": site, "get_restaurant_performance": figures,
              "get_peer_group_performance": peers, "read_the_month_before": b1, "read_two_months_before": b2}
    args = json.loads(run(pasted(files["2"], text, values, as_json)))
    assert args == s.save_body(found, site, figures, peers, b1, b2)
    saved = save(client, "/performance/restaurants/%s/2026-10/review" % site_id, args, "site_id", "period")
    reply = run(pasted(files["3"], text, dict(values, save_performance_review=saved), as_json))
    assert reply == s.render_reply(found, site, figures, peers, b1, b2, saved)
