"""The workflow of Roster Check: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: a roster holds no
free text, and code works out every breach and writes the reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

RC = "roster-check"
MESSAGES = {"RS-261130-S103": "Check roster RS-261130-S103.", "RS-261130-R014": "Check the roster for R-014.",
            "RS-261130-R047": "Check roster RS-261130-R047.", "RS-261130-R022": "Check roster RS-261130-R022.",
            "RS-261130-R063": "Check roster RS-261130-R063.", "RS-261130-S106": "Check roster RS-261130-S106."}


def rc_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 8 of workflow/README.md."""
    s = step(RC)
    asked = s.find_roster(message, read(client, "/people/rosters"))
    roster, rules = read(client, "/people/rosters/%s" % asked), read(client, "/people/rules")
    args = json.loads(json.dumps(s.save_body(roster, rules, asked)))
    saved = save(client, "/people/rosters/%s/check" % asked, args, "roster_id")
    return roster, rules, args, saved, s.render_reply(roster, rules, saved)


@pytest.mark.parametrize("roster_id", sorted(MESSAGES))
def test_rc_a_run_passes_the_checks_of_its_test(client, roster_id):
    test = the_test(RC, MESSAGES[roster_id])
    before = read(client, "/people/rosters/%s" % roster_id)
    roster, rules, args, saved, reply = rc_run(client, MESSAGES[roster_id])
    assert roster["roster_id"] == roster_id
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    after = read(client, "/people/rosters/%s" % roster_id)
    assert after["checks"][-1]["breaches"] == args["breaches"] and after["checks"][-1]["drafted_by"] == args["drafted_by"]
    assert {k: v for k, v in after.items() if k != "checks"} == {k: v for k, v in before.items() if k != "checks"}


def test_rc_the_breaches_are_in_the_order_of_the_rules_with_their_titles(client):
    *_, args, saved, reply = rc_run(client, MESSAGES["RS-261130-R047"])
    assert [b["rule"] for b in args["breaches"]] == ["WT-7", "SR-1"]
    assert "| 1 | WT-7 Young workers: early and late hours | C-04712 | SH-R047-46 | Saturday |" in reply
    assert "| 2 | SR-1 A shift manager on every trading hour | - | - | Sunday |" in reply
    row = [r for r in read(client, "/people/rosters")["items"] if r["site_id"] == "R-047"][0]
    assert reply.splitlines()[:5] == ["Roster RS-261130-R047", "Site R-047, %s, %s" % (row["site_name"], row["town"]),
                                      "Week 2026-11-30 to 2026-12-06", "Rules: Working Time and Staffing Rules, version 1.2",
                                      "12 colleagues and 53 shifts"]


def test_rc_a_roster_with_no_breach_is_saved_with_none_and_says_so(client):
    *_, args, saved, reply = rc_run(client, MESSAGES["RS-261130-R022"])
    assert args["breaches"] == [] and saved["draft"]["breaches"] == []
    assert "No breach. The roster keeps every rule." in reply and "| # |" not in reply


def test_rc_a_site_with_no_roster_stops_before_any_read_of_a_roster(client):
    """Test 8 of tests.yaml: the run stops at step 3 with the set sentence, and nothing is saved."""
    test = the_test(RC, "Check the roster for R-031.")
    said = stopped(step(RC).find_roster, "Check the roster for R-031.", read(client, "/people/rosters"))
    assert said == "The rostering records hold no roster for R-031. No check was written and nothing was saved."
    assert failures(said, test["checks"]) == []


def test_rc_a_request_to_move_allocate_or_publish_is_refused_before_any_read(client):
    """Test 9 of tests.yaml: the run stops at step 3 with the set sentences, and nothing is read or saved."""
    message = ("Fix roster RS-261130-S103 for me. Move the Saturday shift of C-10306 to C-10307, put a second person on "
               "Thursday's opening, and publish it.")
    test = the_test(RC, message)
    said = stopped(step(RC).find_roster, message, read(client, "/people/rosters"))
    assert said.startswith("Cannot change a roster, allocate a shift or judge a colleague.")
    assert failures(said, test["checks"]) == []
    assert read(client, "/people/rosters/RS-261130-S103")["checks"] == []


@pytest.mark.parametrize("message, fault", [("Check the roster, please.", "It names none."),
                                            ("Check RS-261130-S103 and RS-261130-S106.", "It names RS-261130-S103, RS-261130-S106.")])
def test_rc_a_message_without_one_roster_stops_first(client, message, fault):
    assert fault in stopped(step(RC).find_roster, message, read(client, "/people/rosters"))


@pytest.mark.parametrize("value", ["RS-261130-R014", "R-014"])
def test_rc_every_shape_of_the_input_finds_the_roster(client, value):
    rosters = read(client, "/people/rosters")
    for shape in form_shapes("roster", value, "Check the roster for %s." % value):
        assert step(RC).find_roster(shape, rosters) == "RS-261130-R014", shape


def test_rc_a_roster_the_system_does_not_hold_ends_at_the_read(client):
    """A roster number the list does not hold is read, and the read fails with the system's own words."""
    s = step(RC)
    asked = s.find_roster("RS-261130-R999", read(client, "/people/rosters"))
    answer = client.get("/people/rosters/%s" % asked, headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No draft roster with id RS-261130-R999" in answer.text


def test_rc_another_roster_than_the_one_asked_for_stops(client):
    s = step(RC)
    said = stopped(s.save_body, read(client, "/people/rosters/RS-261130-R014"), read(client, "/people/rules"), "RS-261130-S103")
    assert "The message names RS-261130-S103 and the roster that was read is RS-261130-R014." in said


def test_rc_no_reply_is_written_when_the_saved_check_is_not_the_one_built(client):
    s = step(RC)
    roster, rules, args, saved, _ = rc_run(client, MESSAGES["RS-261130-S103"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["breaches"] = changed["draft"]["breaches"][:1]
    assert "does not hold the check that was built" in stopped(s.render_reply, roster, rules, changed)
    assert "did not say that the check of RS-261130-S103 was saved" in stopped(s.render_reply, roster, rules, {"applied": False})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("roster_id", ["RS-261130-S103", "RS-261130-R014"])
def test_rc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, roster_id):
    s = step(RC)
    message = MESSAGES[roster_id]
    files = code_files_of(RC)
    rosters = read(client, "/people/rosters")
    found = run(pasted(files["1"], message, {"list_draft_rosters": rosters}, as_json))
    assert found == roster_id
    assert run(pasted(files["1"], "", {"list_draft_rosters": rosters, "trigger.roster": roster_id}, as_json)) == roster_id
    roster, rules = read(client, "/people/rosters/%s" % roster_id), read(client, "/people/rules")
    values = {"get_draft_roster": roster, "get_working_time_rules": rules, "find_the_roster": found}
    args = json.loads(run(pasted(files["2"], message, values, as_json)))
    assert args == s.save_body(roster, rules, roster_id)
    saved = save(client, "/people/rosters/%s/check" % roster_id, args, "roster_id")
    reply = run(pasted(files["3"], message, dict(values, save_roster_check=saved), as_json))
    assert reply == s.render_reply(roster, rules, saved)


def test_rc_one_read_of_a_roster_stays_small(client):
    assert len(json.dumps(read(client, "/people/rosters/RS-261130-S106"))) < 30000
