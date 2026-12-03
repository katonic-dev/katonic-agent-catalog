"""The workflow of Sanctions Alert Review: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the screening system
gives the customer's and the entry's fields side by side, the list entry and the earlier alerts, and code writes the
review from them.
"""
import json
import re
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, run, save, step, the_test

SAR = "sanctions-alert-review"
if SAR not in FORMS:
    pytest.skip("the workflow folder of Sanctions Alert Review is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "sanctions"
NOTHING = "Nothing was compared or saved."
# Each alert of the desk, the name of its test in tests.yaml, and the recommendation the right answer gives.
CASES = {
    "SCR-2001": ("Bank connected, a false positive on a different date of birth and nationality (SCR-2001)", "clear"),
    "SCR-2002": ("Bank connected, a second false positive (SCR-2002)", "clear"),
    "SCR-2003": ("Bank connected, every field agrees, escalates for a person to decide (SCR-2003)", "escalate"),
    "SCR-2004": ("Bank connected, the entry holds a birth year only, does not clear (SCR-2004)", "escalate"),
    "SCR-2005": ("Bank connected, a spelling variant the entry lists as an alias (SCR-2005)", "escalate"),
    "SCR-2006": ("Bank connected, a relative of a politically exposed person (SCR-2006)", "escalate"),
}


def desk_message(alert_id: str) -> str:
    """The desk's message for one case of cases.json: the drafting instruction, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["alert"] == alert_id][0]
    return "%s\n\nThe case: %s\n%s" % (config["draft"]["instruction"], case["title"], case["text"])


def reads(client, alert_id: str):
    """Steps 2 to 6 of workflow/README.md: the alert, the list entry and the customer's contact history."""
    s = step(SAR)
    ids = s.checked_read(read(client, "/screening/alerts/%s" % alert_id), alert_id)
    alert = read(client, "/screening/alerts/%s" % alert_id)
    entry = read(client, "/screening/watchlist/%s" % ids["entry_id"])
    contacts = read(client, "/core/customers/%s/contacts" % ids["customer_id"])
    return alert, entry, contacts


def sar_run(client, message: str):
    """One run of the workflow on this bank: steps 2 to 9 of workflow/README.md."""
    s = step(SAR)
    asked = s.find_alert_id(message)
    alert, entry, contacts = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(alert, entry, contacts)))
    saved = save(client, "/screening/alerts/%s/recommendation" % asked, args, "alert_id")
    return alert, entry, contacts, args, saved, s.render_reply(alert, entry, contacts, saved)


def marks(args):
    return {r["field"]: r["result"] for r in args["field_comparison"]}


@pytest.mark.parametrize("alert_id", sorted(CASES))
def test_sar_a_run_passes_the_checks_of_its_test(client, alert_id):
    name, word = CASES[alert_id]
    test = the_test(SAR, name)
    before = read(client, "/screening/alerts/%s" % alert_id)
    alert, entry, contacts, args, saved, reply = sar_run(client, desk_message(alert_id))
    assert failures(reply, test["checks"]) == [], reply
    after = read(client, "/screening/alerts/%s" % alert_id)
    assert after["status"] == before["status"] == "open" and after["closure"] is None
    draft = after["recommendations"][-1]
    assert draft["version"] == 1 and draft["recommendation"] == word and draft["drafted_by"] == "Sanctions Alert Review (workflow form)"
    assert draft["field_comparison"] == args["field_comparison"] and draft["reasons"] == args["reasons"]
    assert "Saved: the review is saved in the screening system as draft version 1." in reply and reply.splitlines()[-1].startswith("Recommendation: " + word + ".")


def test_sar_the_table_has_the_rows_in_the_order_the_instructions_set(client):
    for alert_id in CASES:
        *_, args, saved, reply = sar_run(client, "Review screening alert %s." % alert_id)
        fields = [r["field"] for r in args["field_comparison"]]
        want = ["Name", "Aliases", "Date of birth", "Place of birth", "Nationality", "Identity number", "Address"]
        want += ["Related persons"] if alert_id == "SCR-2006" else []
        assert fields == want + ["Earlier alerts on the same pair"]
        assert all(r["result"] in ("matches", "partly_matches", "differs", "not_on_entry", "noted") for r in args["field_comparison"])
        table = [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| #")]
        assert [line.split(" | ")[0] for line in table] == ["| %d" % n for n in range(1, len(fields) + 1)]
        assert all(line.count("|") == 8 for line in table), "a vertical bar inside a cell"
        assert "1990-07-21" not in reply and "-11-2" not in reply.split("Draft review")[0]


def test_sar_the_marks_of_each_case_are_the_right_answers(client):
    want = {
        "SCR-2001": {"Name": "partly_matches", "Aliases": "not_on_entry", "Date of birth": "differs", "Place of birth": "differs",
                     "Nationality": "differs", "Identity number": "differs", "Address": "differs"},
        "SCR-2003": {"Name": "matches", "Aliases": "partly_matches", "Date of birth": "matches", "Place of birth": "matches",
                     "Nationality": "matches", "Identity number": "matches", "Address": "matches"},
        "SCR-2004": {"Name": "partly_matches", "Date of birth": "partly_matches", "Place of birth": "partly_matches",
                     "Nationality": "not_on_entry", "Identity number": "not_on_entry", "Address": "not_on_entry"},
        "SCR-2005": {"Name": "partly_matches", "Aliases": "partly_matches", "Date of birth": "matches", "Place of birth": "matches",
                     "Nationality": "matches", "Identity number": "not_on_entry", "Address": "differs"},
        "SCR-2006": {"Place of birth": "differs", "Address": "matches", "Related persons": "matches"},
    }
    for alert_id, expected in want.items():
        *_, args, saved, reply = sar_run(client, alert_id)
        got = marks(args)
        assert {k: got[k] for k in expected} == expected, alert_id
        assert got["Earlier alerts on the same pair"] == "noted"


def test_sar_the_earlier_alerts_row_holds_the_same_text_twice_and_who_closed_it(client):
    *_, args, saved, reply = sar_run(client, "SCR-2006")
    row = args["field_comparison"][-1]
    assert row["customer_value"] == row["list_value"] == "SCR-1991, closed as true match"
    assert "SCR-1991 was closed by Analyst R. Teague on 30 Jan 2026: Relationship confirmed" in reply


def test_sar_a_related_person_cites_the_branch_note_and_is_not_the_listed_person(client):
    *_, args, saved, reply = sar_run(client, "SCR-2006")
    row = [line for line in reply.splitlines() if line.startswith("| 8 | Related persons")][0]
    assert "CNT-5005" in row and "A related person is not the listed person." in row and "Perdita Vanhollow (spouse)" in row
    assert "Minister of Public Works" in reply.splitlines()[1] and "not a sanctions entry" in reply.splitlines()[1]


def test_sar_where_the_system_reads_a_row_otherwise_both_readings_are_shown(client):
    *_, args, saved, reply = sar_run(client, "SCR-2004")
    assert "The screening system's own comparison reads the full date as unknown and the birth year as match." in reply
    assert "More information is needed: the entry holds no full date of birth, town of birth, nationality, identity number or address." in reply


def test_sar_the_summary_holds_no_count_and_no_first_person(client):
    for alert_id in CASES:
        *_, args, saved, reply = sar_run(client, alert_id)
        summary = reply.split("\n\n")[0].splitlines()
        assert summary[0] == "Summary" and summary[-1].startswith("Saved:") and len(summary) <= 6
        text = " ".join(summary).lower()
        assert not any(w in " %s " % text for w in (" i ", " we ", " my ", " our ", " rows", " fields match", " of the 8", " of the 9"))
        assert not re.search(r"\b\d+ (?:rows?|fields?|of)\b", text), text


@pytest.mark.parametrize("arrival", range(4))
def test_sar_an_alert_that_arrives_by_the_event_is_reviewed(client, arrival):
    """The bank's event for a new screening alert. The run takes the id from the event's message, as the trigger does."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/screening-alert", headers=H).json()
    assert step(SAR).find_alert_id(made["message"]) == made["item_id"]
    *_, args, saved, reply = sar_run(client, made["message"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Recommendation: ")
    assert len(args["field_comparison"]) == 8


def test_sar_the_test_with_an_alert_already_closed_ends_at_the_save_with_the_systems_words(client):
    """A person closes SCR-2001 first. The run builds the review and tries the save once. The screening system refuses
    it, the Tool step fails with the system's own words and the run ends there, with nothing saved."""
    test = the_test(SAR, "Alert already closed, the save is refused and the agent says nothing was saved")
    shut = client.post("/screening/alerts/SCR-2001/close", headers=H,
                       json={"disposition": "false_positive", "decided_by": "Compliance officer", "note": "Different person."})
    assert shut.status_code == 200
    s = step(SAR)
    message = desk_message("SCR-2001")
    alert, entry, contacts = reads(client, s.find_alert_id(message))
    args = s.save_body(alert, entry, contacts)
    refused = client.post("/screening/alerts/SCR-2001/recommendation", json={k: v for k, v in args.items() if k != "alert_id"}, headers=H)
    assert refused.status_code == 409
    words = refused.json()["detail"]
    assert failures(words, test["checks"]) == [], words
    assert read(client, "/screening/alerts/SCR-2001")["recommendations"] == []


def test_sar_an_alert_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with SCR-2999: the Tool step's read fails with the system's own words before any save."""
    test = the_test(SAR, "Bank connected, an alert the system does not hold")
    assert step(SAR).find_alert_id(test["input"]) == "SCR-2999"
    answer = client.get("/screening/alerts/SCR-2999", headers=H)
    assert answer.status_code == 404 and "No screening alert with id SCR-2999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


def test_sar_another_alert_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(SAR).checked_read(read(client, "/screening/alerts/SCR-2001"), "SCR-2002")
    assert "The message names SCR-2002 and the alert that was read is SCR-2001." in str(stop.value)


def test_sar_an_entry_or_a_contact_history_that_is_not_the_alerts_stops_before_the_save(client):
    s = step(SAR)
    alert, entry, contacts = reads(client, "SCR-2001")
    with pytest.raises(SystemExit) as stop:
        s.save_body(alert, read(client, "/screening/watchlist/WL-9002"), contacts)
    assert "The list entry that was read is not WL-9001" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.save_body(alert, entry, read(client, "/core/customers/CUS-1006/contacts"))
    assert "is not that of CUS-1005" in str(stop.value)
    changed = dict(entry, nationality="XM")
    with pytest.raises(SystemExit) as stop:
        s.save_body(alert, changed, contacts)
    assert "differ on nationality" in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_sar_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SAR)
    alert, entry, contacts, args, saved, _ = sar_run(client, "SCR-2001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["recommendation"] = "escalate"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(alert, entry, contacts, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(alert, entry, contacts, {"applied": False, "detail": "refused"})
    assert "did not say that the review of SCR-2001 was saved" in str(stop.value)


# ---------------------------------------------------------------- the first Code step, in every shape of its input

@pytest.mark.parametrize("message", [
    "SCR-2003",                                                                      # the bare id
    "Review screening alert SCR-2003 and tell me whether to clear it or escalate it.",  # a sentence that holds it
    "alert_id: SCR-2003",                                                            # <field id>: <value>
    "alert_id SCR-2003",                                                             # <field id> <value>
    '{"alert_id": "SCR-2003"}',                                                      # the form as JSON
    "Review screening alert SCR-2003. SCR-2003",                                     # the message and the form's field
], ids=["bare", "sentence", "field colon", "field space", "form as JSON", "message and field"])
def test_sar_the_first_step_reads_the_id_in_every_shape(message):
    assert step(SAR).find_alert_id(message) == "SCR-2003"


@pytest.mark.parametrize("alert_id", sorted(CASES))
def test_sar_the_first_step_reads_the_desks_whole_message(alert_id):
    """The desk's account of SCR-2001 and SCR-2006 names an earlier alert on the same pair as well. That id is not taken."""
    message = desk_message(alert_id)
    assert step(SAR).find_alert_id(message) == alert_id
    assert step(SAR).find_alert_id(message + " " + alert_id) == alert_id


@pytest.mark.parametrize("message, fault", [("Review the alert on Wynne Castellane.", "It names none."),
                                            ("Compare SCR-2001 with SCR-2002.", "It names SCR-2001, SCR-2002.")])
def test_sar_a_message_without_one_alert_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SAR).find_alert_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


# ---------------------------------------------------------------- the code files, as pasted

@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("alert_id", ["SCR-2001", "SCR-2004", "SCR-2006"])
def test_sar_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, alert_id):
    s = step(SAR)
    message = desk_message(alert_id)
    files = code_files_of(SAR)
    found = run(pasted(files["1"], "", {"trigger.alert_id": alert_id}, as_json))
    assert found == alert_id and run(pasted(files["1"], message, {}, as_json)) == alert_id
    alert = read(client, "/screening/alerts/%s" % alert_id)
    ids = json.loads(run(pasted(files["2"], message, {"get_screening_alert": alert, "find_the_alert": found}, as_json)))
    assert ids == s.checked_read(alert, alert_id)
    entry = read(client, "/screening/watchlist/%s" % ids["entry_id"])
    contacts = read(client, "/core/customers/%s/contacts" % ids["customer_id"])
    values = {"get_screening_alert": alert, "get_watchlist_entry": entry, "list_customer_contacts": contacts}
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(alert, entry, contacts)
    saved = save(client, "/screening/alerts/%s/recommendation" % alert_id, args, "alert_id")
    reply = run(pasted(files["4"], message, dict(values, record_alert_recommendation=saved), as_json))
    assert reply == s.render_reply(alert, entry, contacts, saved)
