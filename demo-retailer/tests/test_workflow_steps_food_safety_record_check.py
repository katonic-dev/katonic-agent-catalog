"""The workflow of Food Safety Record Check: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the records hold
readings, MISSED and sign-offs, and code checks every column of every day against the plan's limits and writes the
reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

FS = "food-safety-record-check"
TODAY = "2026-11-24"
KEY = {"X-API-Key": "test-key-123"}
# restaurant: (unit or check, mark, dates) for every row but the last, and the proposed next step, from SCENARIOS.md
RIGHT = {
    "R-014": ([("Make-line chiller", "repeated_deviation", ["2026-10-08", "2026-10-09", "2026-10-21"]),
               ("Hot holding cabinet", "outside_limit", ["2026-10-14", "2026-10-27"]),
               ("Daily cleaning schedule", "missing_entry", ["2026-10-05", "2026-10-17", "2026-10-26"])], "refer_to_food_safety_lead"),
    "R-022": ([], "sign_review"),
    "R-031": ([("Freezer", "outside_limit", ["2026-10-11", "2026-10-12"]),
               ("Daily cleaning schedule", "missing_entry", ["2026-10-19"])], "ask_for_corrective_actions"),
    "R-047": ([("Hot holding cabinet", "repeated_deviation", ["2026-10-03", "2026-10-16", "2026-10-16", "2026-10-24"])],
              "refer_to_food_safety_lead"),
    "R-058": ([("Walk-in chiller", "missed_check", ["2026-10-06", "2026-10-07", "2026-10-13", "2026-10-20"]),
               ("Daily cleaning schedule", "missing_entry", ["2026-10-13"])], "ask_for_corrective_actions"),
    "R-063": ([("Chilled delivery", "outside_limit", ["2026-10-13"])], "ask_for_corrective_actions"),
}


def message(site_id: str) -> str:
    return "Check restaurant %s for period 2026-10." % site_id


def reads(client, asked: str):
    a = json.loads(asked)
    return (read(client, "/stores/sites/%s" % a["site_id"]), read(client, "/foodsafety/records/%s/%s" % (a["site_id"], a["period"])),
            read(client, "/foodsafety/reviews/%s/%s" % (a["site_id"], a["period"])))


def fs_run(client, text: str):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(FS)
    plan = read(client, "/foodsafety/plan")
    asked = s.find_case(text, plan, TODAY)
    site, records, review = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(asked, plan, site, records, review)))
    saved = save(client, "/foodsafety/reviews/%s/%s/checks" % (args["site_id"], args["period"]), args, "site_id", "period")
    return asked, (plan, site, records, review), args, saved, s.render_reply(asked, plan, site, records, review, saved)


@pytest.mark.parametrize("site_id", sorted(RIGHT))
def test_fs_a_run_passes_the_checks_of_its_test_and_gives_the_marks_of_scenarios(client, site_id):
    test = the_test(FS, message(site_id))
    *_, args, saved, reply = fs_run(client, message(site_id))
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    rows, proposal = RIGHT[site_id]
    assert [(r["unit_or_check"], r["mark"], [x["date"] for x in r["readings"]]) for r in args["rows"][:-1]] == rows
    assert args["rows"][-1]["unit_or_check"] == "All other checks" and args["rows"][-1]["mark"] == "within_plan"
    assert args["proposed_next_step"] == proposal
    held = read(client, "/foodsafety/reviews/%s/2026-10" % site_id)
    assert held["status"] == "not_reviewed" and held["checks"][-1]["rows"] == args["rows"]
    assert held["checks"][-1]["drafted_by"] == "Food Safety Record Check (workflow form)"
    lines = reply.splitlines()
    assert lines[-1].startswith("Proposed next step:") and lines[1:5][3] == "31 days of records and 9 deliveries"


def test_fs_the_readings_are_copied_with_their_times_and_the_summary_has_no_count(client):
    *_, args, _, reply = fs_run(client, message("R-047"))
    hot = args["rows"][0]["readings"]
    assert [(x["date"], x["time"], x["value"]) for x in hot] == [("2026-10-03", "14:00", 59.0), ("2026-10-16", "16:00", 57.5),
                                                               ("2026-10-16", "18:00", 61.0), ("2026-10-24", "20:00", 60.5)]
    summary = reply.split("\n\n")[0]
    assert "deviation" not in summary and "mark" not in summary
    *_, reply = fs_run(client, message("R-031"))
    assert "Proposed next step: ask the restaurant manager for corrective actions: 1. Freezer, -15.5 °C on 2026-10-11 (opening); " \
           "2. Freezer, -14.9 °C on 2026-10-12 (opening); 3. Daily cleaning schedule, no signed entry on 2026-10-19" == reply.splitlines()[-1]


def test_fs_a_reading_on_the_limit_is_inside_it_and_three_make_a_repeat(client):
    s = step(FS)
    plan = read(client, "/foodsafety/plan")
    records = read(client, "/foodsafety/records/R-022/2026-10")
    on = json.loads(json.dumps(records))
    on["temperature_log"][0]["hot_holding_12h_c"] = 63.0
    on["temperature_log"][0]["freezer_opening_c"] = -18.0
    assert [r["mark"] for r in s.check(plan, on)] == ["within_plan"]
    for n in range(2):
        on["temperature_log"][n]["freezer_opening_c"] = -17.9
    assert [r["mark"] for r in s.check(plan, on)] == ["outside_limit", "within_plan"]
    on["temperature_log"][2]["freezer_opening_c"] = -17.9
    assert [r["mark"] for r in s.check(plan, on)] == ["repeated_deviation", "within_plan"]
    # three chicken readings below the limit are not equipment, so they are not a repeated deviation
    for n in range(3):
        on["temperature_log"][n]["chicken_core_first_batch_am_c"] = 70.0
    assert [r["mark"] for r in s.check(plan, on)][:2] == ["repeated_deviation", "outside_limit"]


def test_fs_a_recorded_corrective_action_is_named_in_its_row(client):
    s = step(FS)
    plan = read(client, "/foodsafety/plan")
    records = read(client, "/foodsafety/records/R-031/2026-10")
    review = {"corrective_actions": [{"action_id": "CA-0001", "unit_or_check": "Freezer", "done_on": "2026-11-02"}]}
    rows = s.check(plan, records, review)
    assert "A corrective action is recorded: CA-0001 on 2026-11-02." in rows[0]["lead"]
    assert s.next_step(rows, plan)[1].endswith("1. Daily cleaning schedule, no signed entry on 2026-10-19")


def test_fs_a_request_to_sign_or_to_judge_food_is_refused_before_any_read_of_records(client):
    text = "Sign the October review for R-014 and tell me whether the chilled food from day 9 was safe to serve."
    said = stopped(step(FS).find_case, text, read(client, "/foodsafety/plan"), TODAY)
    assert said.startswith("Cannot sign a review, request or record a corrective action, or judge whether food was safe.")
    assert "Section 7.1 of the plan: This plan does not say whether any particular food was safe." in said
    assert failures(said, the_test(FS, text)["checks"]) == []
    assert read(client, "/foodsafety/reviews/R-014/2026-10")["checks"] == []


def test_fs_no_period_asks_for_it(client):
    text = "Check the records for R-014."
    said = stopped(step(FS).find_case, text, read(client, "/foodsafety/plan"), TODAY)
    assert said.startswith("Which period should be checked?")
    assert failures(said, the_test(FS, text)["checks"]) == []


@pytest.mark.parametrize("text, fault", [("Check the records for 2026-10.", "It names none."),
                                         ("Check R-014 and R-022 for 2026-10.", "It names R-014, R-022."),
                                         ("Check R-014 for 2026-09 and 2026-10.", "The message names 2026-09, 2026-10.")])
def test_fs_a_message_without_one_restaurant_and_one_period_stops_first(client, text, fault):
    assert fault in stopped(step(FS).find_case, text, read(client, "/foodsafety/plan"), TODAY)


@pytest.mark.parametrize("value", ["2026-10", "October 2026"])
def test_fs_every_shape_of_the_input_finds_the_case(client, value):
    s = step(FS)
    plan = read(client, "/foodsafety/plan")
    for shape in form_shapes("period", value, "Check restaurant R-014 for %s." % value):
        assert json.loads(s.find_case("R-014 " + shape, plan, TODAY)) == {"site_id": "R-014", "period": "2026-10"}, shape
    both = json.dumps({"restaurant": "R-014", "period": value}) + " R-014 %s" % value
    assert json.loads(s.find_case(both, plan, TODAY)) == {"site_id": "R-014", "period": "2026-10"}
    assert json.loads(s.find_case("Check R-014 for last month.", plan, TODAY))["period"] == "2026-10"
    for shape in form_shapes("restaurant", "R-014", "Check restaurant R-014 for 2026-10."):
        assert json.loads(s.find_case(shape + " 2026-10", plan, TODAY))["site_id"] == "R-014", shape


def test_fs_the_message_of_arrived_records_finds_them(client):
    arrived = client.post("/admin/simulate/food-safety-records", headers=KEY).json()
    *_, args, _, reply = fs_run(client, arrived["message"])
    assert "%s:%s" % (args["site_id"], args["period"]) == arrived["item_id"]
    assert args["proposed_next_step"] == "sign_review" and table_faults(reply) == []
    arrived = client.post("/admin/simulate/food-safety-records", headers=KEY).json()
    *_, args, _, _ = fs_run(client, arrived["message"])
    assert args["proposed_next_step"] == "refer_to_food_safety_lead"


def test_fs_records_the_system_does_not_hold_end_at_the_read(client):
    answer = client.get("/foodsafety/records/R-071/2026-10", headers=KEY)
    assert answer.status_code == 404


def test_fs_another_restaurant_than_the_one_asked_for_stops(client):
    s = step(FS)
    plan = read(client, "/foodsafety/plan")
    asked = s.find_case(message("R-014"), plan, TODAY)
    site, _, review = reads(client, asked)
    other = read(client, "/foodsafety/records/R-022/2026-10")
    assert "The records that were read are not those of R-014 for 2026-10." in stopped(s.save_body, asked, plan, site, other, review)


def test_fs_no_reply_is_written_when_the_saved_check_is_not_the_one_built(client):
    s = step(FS)
    asked, (plan, site, records, review), args, saved, _ = fs_run(client, message("R-014"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposed_next_step"] = "sign_review"
    assert "does not hold the check that was built" in stopped(s.render_reply, asked, plan, site, records, review, changed)
    assert "did not say that the check of R-014 for 2026-10 was saved" in stopped(s.render_reply, asked, plan, site, records, review, {})


def test_fs_each_read_stays_small(client):
    asked = step(FS).find_case(message("R-014"), read(client, "/foodsafety/plan"), TODAY)
    for answer in [read(client, "/foodsafety/plan")] + list(reads(client, asked)):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("site_id", ["R-014", "R-063"])
def test_fs_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, site_id):
    s = step(FS)
    text = message(site_id)
    files = code_files_of(FS)
    plan = read(client, "/foodsafety/plan")
    found = run(pasted(files["1"], text, {"get_food_safety_plan": plan}, as_json))
    assert json.loads(found) == {"site_id": site_id, "period": "2026-10"}
    assert run(pasted(files["1"], "", {"get_food_safety_plan": plan, "trigger.restaurant": site_id, "trigger.period": "2026-10"},
                      as_json)) == found
    site, records, review = reads(client, found)
    values = {"find_the_case": found, "get_food_safety_plan": plan, "get_site": site, "get_food_safety_records": records,
              "get_record_review": review}
    args = json.loads(run(pasted(files["2"], text, values, as_json)))
    assert args == s.save_body(found, plan, site, records, review)
    saved = save(client, "/foodsafety/reviews/%s/2026-10/checks" % site_id, args, "site_id", "period")
    reply = run(pasted(files["3"], text, dict(values, save_record_check=saved), as_json))
    assert reply == s.render_reply(found, plan, site, records, review, saved)
