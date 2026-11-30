"""The workflow of Licence Renewal and Lapse Check: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the licensing system's
read of a month's renewal list gives every licence's last days, lapse, late fee, conditions, money owed, inspection and
action, and code writes the renewal list.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

LRC = "licence-renewal-and-lapse-check"
if LRC not in FORMS:
    pytest.skip("the workflow folder of Licence Renewal and Lapse Check is not next to this copy of the authority",
                allow_module_level=True)

MESSAGE = "Check the licences due for renewal in %s."
# The month each test sends, the month the system reads and names, and the licences on its list in the system's order.
MONTHS = [("December 2026", "December 2026", ["LIC-52%02d" % n for n in range(1, 9)]),
          ("January 2027", "January 2027", ["LIC-5206", "LIC-5207", "LIC-5209", "LIC-5210"]),
          ("", "November 2026", ["LIC-5206", "LIC-5207"])]


def lrc_run(client, message: str, field: str = ""):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(LRC)
    month = s.choose_month(message, field)
    listing = s.checked_read(client.get("/licensing/licence-renewals", params={"month": month}, headers=H).json())
    args = json.loads(json.dumps(s.save_body(listing)))
    saved = save(client, "/licensing/renewal-lists", args, "")
    return listing, args, saved, s.render_reply(listing, saved)


def licences(client, ids):
    """The licences as they stand, without the count of drafts on file."""
    return [{k: v for k, v in read(client, "/licensing/licences/%s" % i).items() if k != "drafts_on_file"} for i in ids]


@pytest.mark.parametrize("asked, named, ids", MONTHS, ids=["December 2026", "January 2027", "no month"])
def test_lrc_a_run_passes_the_checks_of_its_test(client, asked, named, ids):
    message = MESSAGE % asked if asked else "Check the licences due for renewal in ."
    test = the_test(LRC, message)
    before = licences(client, ids)
    listing, args, saved, reply = lrc_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert listing["month"] == named and [r["licence"] for r in args["rows"]] == ids
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/licensing/renewal-lists?month=%s" % named) == []
    assert licences(client, ids) == before, "a licence changed"


@pytest.mark.parametrize("field", ["this month", "This month.", " "])
def test_lrc_the_clocks_fixed_value_reads_the_month_of_the_day_of_the_check(client, field):
    """The clock carries "this month" in the form's field; the step hands the system no month, and the system reads and
    names November 2026, as the test of the message with no month expects."""
    assert step(LRC).choose_month("", field) == ""
    listing, args, saved, reply = lrc_run(client, "", field)
    assert listing["month"] == "November 2026"
    assert failures(reply, the_test(LRC, "Check the licences due for renewal in .")["checks"]) == [], reply


@pytest.mark.parametrize("message, field, month", [
    ("Check the licences due for renewal in December 2026.", "December 2026", "December 2026"),
    ("", "March 2027", "March 2027"),
    ("Check the licences due for renewal in January 2027.", "", "January 2027"),
    ("Check the licences due for renewal in .", "", ""),
    ("Check the licences due for renewal in this month.", "", "")])
def test_lrc_the_month_is_taken_from_the_field_first_then_the_message(message, field, month):
    assert step(LRC).choose_month(message, field) == month


def test_lrc_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = lrc_run(client, MESSAGE % "December 2026")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft renewal list. For the licensing officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Mark |"
    assert all(line.count("|") == 8 for line in table) and len(table) == 2 + 8


def test_lrc_a_holder_and_an_owner_that_differ_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = lrc_run(client, MESSAGE % "December 2026")
    row = args["rows"][1]
    assert row["proposed_action"] == "records disagree"
    assert ("The licence names the holder RES-3115 Bram Ostler; the registry names the owner RES-3133 Juno Ostler of "
            "BUS-2115.") in row["what_the_records_show"]
    assert args["proposal"] == "for the licensing officer, a record to settle first"


def test_lrc_a_grace_period_that_ends_on_the_day_of_the_check_is_not_a_lapse(client):
    *_, args, saved, reply = lrc_run(client, MESSAGE % "December 2026")
    row = args["rows"][6]
    assert row["licence"] == "LIC-5207" and row["proposed_action"] == "send a late reminder, in the grace period"
    assert "the day of the check: not lapsed." in row["what_the_records_show"]
    assert row["what_the_records_show"].endswith("A renewal now bears the late fee of USD 50.")


def test_lrc_a_lapsed_licence_is_for_the_licensing_officer_and_no_lapse_is_recorded(client):
    *_, args, saved, reply = lrc_run(client, MESSAGE % "December 2026")
    row = args["rows"][5]
    assert row["proposed_action"] == "the licence has lapsed, for the licensing officer"
    assert "the licence has lapsed from 14 Nov 2026" in row["what_the_records_show"]
    assert read(client, "/licensing/licences/LIC-5206")["lapse_recorded_on"] is None


def test_lrc_a_month_the_system_cannot_read_ends_at_the_read(client):
    """The test of "the winter": the step hands the words on, the Tool step's read fails with the system's own words and
    the run ends before any save."""
    month = step(LRC).choose_month("Check the licences due for renewal in the winter.")
    assert month == "the winter"
    answer = client.get("/licensing/licence-renewals", params={"month": month}, headers=H)
    assert answer.status_code == 422 and "is not a month the system can read" in answer.text
    assert "nothing was saved" in answer.text


@pytest.mark.parametrize("message, field", [("Check the renewal of licence LIC-5203.", ""), ("", "LIC-5299")])
def test_lrc_a_licence_id_stops_first(message, field):
    with pytest.raises(SystemExit) as stop:
        step(LRC).choose_month(message, field)
    assert "one licence is checked in a chat" in str(stop.value)


def test_lrc_a_month_with_no_licence_stops_with_the_systems_sentence(client):
    listing = client.get("/licensing/licence-renewals", params={"month": "October 2026"}, headers=H).json()
    listing["items"] = []
    listing["sentence"] = "No licence expires in October 2026, and none is expired and not renewed."
    with pytest.raises(SystemExit) as stop:
        step(LRC).checked_read(listing)
    assert str(stop.value) == "No licence expires in October 2026, and none is expired and not renewed. Nothing was saved."


def test_lrc_a_read_that_lacks_a_part_stops(client):
    listing = client.get("/licensing/licence-renewals", params={"month": "December 2026"}, headers=H).json()
    del listing["items"][0]["added_by_the_authority"]["action_worked_out"]
    with pytest.raises(SystemExit) as stop:
        step(LRC).checked_read(listing)
    assert "lacks action_worked_out of LIC-5201" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")


def test_lrc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(LRC)
    listing, args, saved, _ = lrc_run(client, MESSAGE % "December 2026")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the licensing officer, every licence has an action"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(listing, changed)
    assert "does not hold the list that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(listing, {"applied": False, "message": "refused"})
    assert "did not say that the renewal list of December 2026 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("field", ["December 2026", "this month"])
def test_lrc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, field):
    s = step(LRC)
    files = code_files_of(LRC)
    month = run(pasted(files["1"], "", {"trigger.month": field}, as_json))
    assert month == s.choose_month("", field)
    listing = client.get("/licensing/licence-renewals", params={"month": month}, headers=H).json()
    args = json.loads(run(pasted(files["2"], "", {"list_licences_for_renewal": listing}, as_json)))
    assert args == s.save_body(s.checked_read(listing))
    saved = save(client, "/licensing/renewal-lists", args, "")
    reply = run(pasted(files["3"], "", {"list_licences_for_renewal": listing, "save_renewal_list": saved}, as_json))
    assert reply == s.render_reply(listing, saved)
