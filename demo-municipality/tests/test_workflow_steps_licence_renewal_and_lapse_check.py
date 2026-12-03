"""The workflow of Licence Renewal and Lapse Check: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read of a
month's renewal list gives every licence with its action worked out, and code writes the list.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, one_authority, pasted, read, record_holds, run, save, step,
                                 table_faults, the_test)

LR = "licence-renewal-and-lapse-check"
if LR not in FORMS:
    pytest.skip("the workflow folder of Licence Renewal and Lapse Check is not next to this copy of the authority",
                allow_module_level=True)

MESSAGES = ("Check the licences due for renewal in December 2026.", "Check the licences due for renewal in January 2027.",
            "Check the licences due for renewal in .")


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def save_list(client, args):
    answer = client.post("/licensing/renewal-lists", json=args, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def lr_run(client, message):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(LR)
    month = s.find_month(message)
    listing = s.checked_read(read(client, "/licensing/licence-renewals", {"month": month}), month)
    args = json.loads(json.dumps(s.save_body(listing)))
    saved = save_list(client, args)
    return listing, args, saved, s.render_reply(listing, saved)


@pytest.mark.parametrize("message", MESSAGES)
def test_lr_a_run_passes_the_checks_of_its_test(authority, message):
    test = the_test(LR, message)
    listing, args, saved, reply = lr_run(authority, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds
    items = read(authority, "/licensing/renewal-lists", holds[0]["with"])["items"]
    assert items and items[-1]["proposal"] == holds[0]["latest"]["proposal"] and items[-1]["rows"] and items[-1]["summary"]
    for item in listing["items"]:
        assert read(authority, "/licensing/licences/%s" % item["id"])["status"] == item["status"]


def test_lr_every_licence_is_a_row_with_the_systems_action(authority):
    listing, args, saved, reply = lr_run(authority, MESSAGES[0])
    assert [(r["licence"], r["proposed_action"]) for r in args["rows"]] == [
        (i["id"], i["added_by_the_authority"]["action_worked_out"]) for i in listing["items"]]
    row = [r for r in args["rows"] if r["licence"] == "LIC-5207"][0]
    assert row["what_the_records_show"].endswith("A renewal now bears the late fee of USD 50.")
    assert args["proposal"] == "for the licensing officer, a record to settle first"
    assert "the licence names RES-3115 Bram Ostler and the registry names the owner RES-3133 Juno Ostler" in reply


def test_lr_no_month_reads_the_month_of_the_day_of_the_check_and_saves_it(authority):
    listing, args, saved, reply = lr_run(authority, MESSAGES[2])
    assert listing["month"] == "November 2026" and args["month"] == "November 2026" and saved["month"] == "2026-11"


@pytest.mark.parametrize("message, field", [
    ("Check the licences due for renewal in December 2026.", ""), ("December 2026", ""), ("", "December 2026"),
    ("month: December 2026", "December 2026"), ("month: December 2026 December 2026", "December 2026"),
    ("month December 2026", "December 2026"), (json.dumps({"month": "December 2026"}), "December 2026"),
    (json.dumps({"month": "December 2026"}), ""), ("2026-12", ""), ("check the licences due for renewal in december 2026", "")])
def test_lr_the_first_step_reads_the_month_in_every_shape_the_platform_sends(message, field):
    assert step(LR).find_month("%s %s" % (message, field)) == "December 2026"
    assert run(pasted(code_files_of(LR)["1"], message, {"trigger.month": field})) == "December 2026"


@pytest.mark.parametrize("message, field", [("Check the licences due for renewal in .", ""), ("", ""),
                                            (json.dumps({"month": ""}), ""), ("month:", "")])
def test_lr_a_message_with_no_month_asks_for_the_month_of_the_day_of_the_check(message, field):
    assert step(LR).find_month("%s %s" % (message, field)) == ""
    assert run(pasted(code_files_of(LR)["1"], message, {"trigger.month": field})) == ""


@pytest.mark.parametrize("message, fault", [
    ("Check the licences due for renewal in the winter.", "The system reads a month written as a month and year"),
    ("Check the licences due for renewal in December 2026 and January 2027.", "names December 2026, January 2027"),
    ("Check the renewal of licence LIC-5203.", "names a licence by its id")])
def test_lr_a_message_that_is_not_one_month_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(LR).find_month(message)
    assert fault in str(stop.value) and "Nothing was read or saved." in str(stop.value)


def test_lr_a_month_with_no_licence_stops_with_the_systems_sentence():
    listing = {"month": "March 2031", "day_of_the_check": "30 Nov 2026", "items": [], "records_to_settle_first": [],
               "sentence": "No licence expires in March 2031, and none is expired and not renewed."}
    with pytest.raises(SystemExit) as stop:
        step(LR).checked_read(listing, "March 2031")
    assert str(stop.value) == "No licence expires in March 2031, and none is expired and not renewed. Nothing was saved."


def test_lr_another_month_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(LR).checked_read(read(authority, "/licensing/licence-renewals", {"month": "December 2026"}), "January 2027")
    assert "The message names January 2027 and the list that was read is of December 2026." in str(stop.value)


def test_lr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(LR)
    listing, args, saved, _ = lr_run(authority, MESSAGES[1])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the licensing officer, a record to settle first"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(listing, changed)
    assert "does not hold the renewal list that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(listing, {"applied": False, "message": "refused"})
    assert "did not say that the renewal list of January 2027 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", MESSAGES[:2])
def test_lr_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, message):
    s = step(LR)
    files = code_files_of(LR)
    found = run(pasted(files["1"], message, {"trigger.month": ""}, as_json))
    assert found == s.find_month(message)
    listing = read(authority, "/licensing/licence-renewals", {"month": found})
    args = json.loads(run(pasted(files["2"], message, {"list_licences_for_renewal": listing, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(listing, found))
    saved = save_list(authority, args)
    reply = run(pasted(files["3"], message, {"list_licences_for_renewal": listing, "save_renewal_list": saved}, as_json))
    assert reply == s.render_reply(listing, saved)
