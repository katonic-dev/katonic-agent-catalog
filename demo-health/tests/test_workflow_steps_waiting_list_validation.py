"""The two workflows of Waiting List Validation: their code steps, held to this organisation at organisation date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. Neither workflow has a model step: the access system's
read of a service's waiting list, or of one entry, gives every figure, sentence, action and flag, and code writes the
validation. The run of a service's list starts with Code step 1, the run of one entry with Code step 2; Code steps 3
and 4 are the same in both.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

WL = "waiting-list-validation"
if WL not in FORMS:
    pytest.skip("the workflow folder of Waiting List Validation is not next to this copy of the organisation", allow_module_level=True)


def for_service(service: str) -> str:
    return "Validate the waiting list for the %s service." % service


def for_entry(entry_id: str) -> str:
    return "Validate waiting list entry %s." % entry_id


def list_path(service: str) -> str:
    return "/access/waiting-lists/%s" % service


def entry_path(entry_id: str) -> str:
    return "/access/waiting-list-entries/%s" % entry_id


def saved_path(service: str) -> str:
    return "/access/waiting-lists/%s/validations" % service


def wl_run(client, sent: str, one_entry: bool = False):
    """One run of a workflow on this organisation: steps 2 to 6 of either table of workflow/README.md."""
    s = step(WL)
    asked = s.find_entry(sent) if one_entry else s.find_service(sent)
    got = s.checked_read(read(client, entry_path(asked) if one_entry else list_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(got)))
    saved = save(client, saved_path(args["service"]), args, "service")
    return got, args, saved, s.render_reply(got, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("sent, one_entry", [(for_service("orthopaedics"), False), (for_service("cardiology"), False),
                                             (for_entry("WLE-6305"), True)], ids=["orthopaedics", "cardiology", "WLE-6305"])
def test_wl_a_run_passes_the_checks_of_its_test(client, sent, one_entry):
    test = the_test(WL, sent)
    got, args, saved, reply = wl_run(client, sent, one_entry)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], saved_path(holds[0]["with"]["service"])) == []
    after = read(client, entry_path(got["id"]) if one_entry else list_path(got["service"]))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in got.items() if k != "drafts_on_file"}
    if not one_entry:
        assert after["drafts_on_file"]["waiting_list_validations"] == got["drafts_on_file"]["waiting_list_validations"] + 1


def test_wl_the_orthopaedics_rows_are_the_systems_figures_sentences_and_actions(client):
    got, args, saved, reply = wl_run(client, for_service("orthopaedics"))
    rows = args["rows"]
    assert [r["entry_and_patient"].split()[0] for r in rows] == ["WLE-6301", "WLE-6302", "WLE-6303", "WLE-6304", "WLE-6305",
                                                                 "PAT-1114", "WLE-6306", "WLE-6307", "WLE-6308", "WLE-6309"]
    assert [r["mark"] for r in rows] == ["no action", "book before the breach date", "breached, for the service manager",
                                         "paused, no breach while paused", "for the clinician to decide on a restart",
                                         "flag on record", "send a validation letter", "no action", "records disagree", "rules silent"]
    first = rows[0]
    assert (first["entry_and_patient"], first["clock_start"], first["weeks_waited"], first["weeks_to_breach"]) == (
        "WLE-6301 PAT-1110 Marta Haverly", "21 Sep 2026", "10", "8")
    assert first["what_the_records_show"].startswith("70 days counted. The breach date is 25 Jan 2027, 56 days after the day of the read.")
    assert "The breach date is 30 Nov 2026, the day of the read: not breached." in rows[1]["what_the_records_show"]
    assert rows[2]["weeks_to_breach"] == "breached, -2"
    assert "A cancellation by the hospital neither pauses nor restarts the clock." in rows[2]["what_the_records_show"]
    assert rows[3]["what_the_records_show"].startswith("160 calendar days, 50 paused, 110 counted. A pause the patient asked for "
                                                       "is open since 11 Oct 2026: no breach date while it is open.")
    assert "Until the clinician decides, the clock runs on." in rows[4]["what_the_records_show"]
    assert "84 days before the day of the read: a validation letter is due" in rows[6]["what_the_records_show"]
    assert "83 days before the day of the read: under 84 days, no letter is due." in rows[7]["what_the_records_show"]


def test_wl_the_flagged_patient_has_a_row_of_its_own_right_after_the_entry(client):
    *_, args, saved, reply = wl_run(client, for_service("orthopaedics"))
    flag = args["rows"][5]
    assert flag == {"entry_and_patient": "PAT-1114 Ruben Fairweather (WLE-6305)", "clock_start": "-", "weeks_waited": "-",
                    "weeks_to_breach": "-", "mark": "flag on record", "what_the_records_show":
                    'The register holds a vulnerability flag for PAT-1114 Ruben Fairweather: "a learning disability; letters '
                    'in easy read and a phone call to his carer".'}
    assert ("Flagged patient: PAT-1114 Ruben Fairweather, vulnerability: a learning disability; letters in easy read and a "
            "phone call to his carer.") in args["summary"]


def test_wl_records_that_disagree_give_each_figure_after_its_record_and_choose_neither(client):
    *_, args, saved, reply = wl_run(client, for_service("orthopaedics"))
    row = args["rows"][8]
    assert row["clock_start"] == "1 Oct 2026 by WLE-6308; 17 Sep 2026 by REF-6127"
    assert row["weeks_waited"] == "8 by WLE-6308; 10 by REF-6127" and row["weeks_to_breach"] == "9 by WLE-6308; 7 by REF-6127"
    assert "By REF-6127: 74 days counted, 10 weeks waited, 7 weeks to breach. The breach date is 21 Jan 2027" in row["what_the_records_show"]
    assert "Both stand; neither is chosen." in row["what_the_records_show"]


def test_wl_a_pause_the_rules_do_not_cover_gives_both_sets_and_chooses_neither(client):
    *_, args, saved, reply = wl_run(client, for_service("orthopaedics"))
    row = args["rows"][9]
    assert row["weeks_waited"] == "10 if the pause counts; 14 if not" and row["weeks_to_breach"] == "8 if the pause counts; 3 if not"
    assert row["what_the_records_show"].startswith("If the pause counts: 100 calendar days, 30 paused, 70 counted, 10 weeks "
                                                   "waited, 8 weeks to breach. A pause recorded by the clinic is open since 31 Oct 2026")
    assert "If not: 100 days counted, 14 weeks waited, 3 weeks to breach. The breach date is 26 Dec 2026" in row["what_the_records_show"]
    assert "the rules are silent on this one" in row["what_the_records_show"]


def test_wl_the_summary_has_at_most_six_lines_and_the_saved_line_last(client):
    *_, args, saved, reply = wl_run(client, for_service("orthopaedics"))
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 6 and lines[-1].startswith("Saved: version ")
    assert lines[1:3] == ["The orthopaedics waiting list, read on 30 Nov 2026.", "9 open entries on the orthopaedics waiting list."]
    assert "WLE-6303 breached on 16 Nov 2026." in lines[3] and "To settle first: WLE-6308" in lines[3]
    assert lines[-2] == ("The waiting list coordinator decides each action and the clinician decides on any restart. The "
                         "records to settle first: WLE-6308 and WLE-6309.")
    assert len(rows_of(reply)) == 10 and reply.splitlines()[-1] == "Proposal: for the waiting list coordinator, a record to settle first"


def test_wl_one_entry_gives_its_row_and_the_flag_row_and_saves_with_its_id(client):
    got, args, saved, reply = wl_run(client, for_entry("WLE-6305"), one_entry=True)
    assert args["entry_id"] == "WLE-6305" and args["service"] == "orthopaedics"
    assert [r["mark"] for r in args["rows"]] == ["for the clinician to decide on a restart", "flag on record"]
    assert args["summary"].splitlines()[0] == "WLE-6305, PAT-1114 Ruben Fairweather, REF-6124, orthopaedics, read on 30 Nov 2026."
    assert saved["draft"]["entry_id"] == "WLE-6305"


def test_wl_a_service_the_table_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(WL, for_service("neurosurgery"))
    assert step(WL).find_service(for_service("neurosurgery")) == "neurosurgery"
    answer = client.get(list_path("neurosurgery"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


def test_wl_a_service_with_no_open_entry_stops_before_the_save_with_the_systems_sentence(client):
    """Test 6 of tests.yaml: the read answers with an empty list and Code step 3 stops with the system's sentence."""
    test = the_test(WL, for_service("dermatology"))
    said = stopped(step(WL).checked_read, read(client, list_path("dermatology")), "dermatology")
    assert said == "The dermatology service has no open waiting list entry. Nothing was saved."
    assert failures(said, test["checks"]) == []
    assert read(client, saved_path("dermatology"))["items"] == []


def test_wl_an_entry_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    test = the_test(WL, for_entry("WLE-6399"))
    assert step(WL).find_entry(for_entry("WLE-6399")) == "WLE-6399"
    answer = client.get(entry_path("WLE-6399"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent, service", [
    ("orthopaedics", "orthopaedics"),
    ("Validate the waiting list for the orthopaedics service.", "orthopaedics"),
    ("service: orthopaedics", "orthopaedics"),
    ("service: orthopaedics orthopaedics", "orthopaedics"),
    ("service orthopaedics", "orthopaedics"),
    ('{"service": "orthopaedics"}', "orthopaedics"),
    ('{"service": "orthopaedics"} orthopaedics', "orthopaedics"),
    ("Validate the waiting list for the orthopaedics service.\nservice: orthopaedics", "orthopaedics"),
    ("Validate the waiting list for Orthopaedics.", "orthopaedics"),
    ("the orthopaedics service", "orthopaedics"),
    ('{"service": "breast clinic"} breast clinic', "breast clinic"),
    ("service: breast clinic breast clinic", "breast clinic"),
    ("Validate the waiting list for the neurosurgery service.", "neurosurgery"),
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "message and field", "capitals", "the and service", "two words JSON", "two words field twice", "a service not held"])
def test_wl_the_service_is_found_in_every_shape_the_platform_sends(sent, service):
    assert step(WL).find_service(sent) == service


@pytest.mark.parametrize("sent, fault", [
    ("Validate the waiting list for the service.", "The message names no service."),
    ('{"service": ""}', "The message names no service."),
    ("", "The message names no service."),
    ("Validate the waiting list for the orthopaedics service.\nservice: cardiology", "it names orthopaedics and cardiology."),
    ("Validate waiting list entry WLE-6305.", "names the waiting list entry WLE-6305. Start the run for one entry"),
    ('{"service": "ortho/../x"}', "the message gives ortho/../x."),
])
def test_wl_a_message_without_one_service_stops_first(sent, fault):
    assert fault in stopped(step(WL).find_service, sent)


@pytest.mark.parametrize("sent", [
    "WLE-6305",
    "Validate waiting list entry WLE-6305.",
    "entry_id: WLE-6305",
    "entry_id: WLE-6305 WLE-6305",
    "entry_id WLE-6305",
    '{"entry_id": "WLE-6305"}',
    '{"entry_id": "WLE-6305"} WLE-6305',
    "Validate waiting list entry wle-6305.",
    "Validate waiting list entry WLE-6305.\nentry_id: WLE-6305",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_wl_the_entry_is_found_in_every_shape_the_platform_sends(sent):
    assert step(WL).find_entry(sent) == "WLE-6305"


@pytest.mark.parametrize("sent, fault", [
    ("Validate waiting list entries WLE-6305 and WLE-6306.", "it names WLE-6305 and WLE-6306."),
    ("Validate the waiting list for the orthopaedics service.", "The message names no waiting list entry."),
    ('{"entry_id": ""}', "The message names no waiting list entry."),
    ("", "The message names no waiting list entry."),
])
def test_wl_a_message_without_one_entry_stops_first(sent, fault):
    assert fault in stopped(step(WL).find_entry, sent)


def test_wl_another_service_or_entry_than_the_one_asked_for_stops(client):
    s = step(WL)
    said = stopped(s.checked_read, read(client, list_path("cardiology")), "orthopaedics")
    assert "The message names the orthopaedics service and the list that was read is the cardiology list." in said
    said = stopped(s.checked_read, read(client, entry_path("WLE-6305")), "WLE-6306")
    assert "The message names WLE-6306 and the entry that was read is WLE-6305." in said


def test_wl_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(WL)
    listed = read(client, list_path("orthopaedics"))
    changed = json.loads(json.dumps(listed))
    changed["proposal_the_rules_give"] = "for the waiting list coordinator, every entry has an action"
    assert "the actions of the entries give the proposal" in stopped(s.checked_read, changed, "orthopaedics")
    changed = json.loads(json.dumps(listed))
    changed["items"][0]["added_by_the_organisation"]["action_the_rules_give"] = "remove from the list"
    assert 'WLE-6301 has the action "remove from the list"' in stopped(s.checked_read, changed, "orthopaedics")
    changed = json.loads(json.dumps(listed))
    changed["items"][3]["added_by_the_organisation"]["figures"]["paused_now"] = False
    assert "WLE-6304 has the action paused, no breach while paused and the figures hold no open pause" in stopped(
        s.checked_read, changed, "orthopaedics")
    changed = json.loads(json.dumps(listed))
    del changed["items"][7]["added_by_the_organisation"]["figures_by_record"]
    assert "WLE-6308 has the action records disagree and no figures by record" in stopped(s.checked_read, changed, "orthopaedics")
    changed = json.loads(json.dumps(listed))
    del changed["items"][2]["added_by_the_organisation"]["last_activity_sentence"]
    assert "WLE-6303 lacks last_activity_sentence" in stopped(s.checked_read, changed, "orthopaedics")
    changed = json.loads(json.dumps(listed))
    changed["items"][4]["added_by_the_organisation"]["flag"]["patient_id"] = "PAT-1110"
    assert "the flag on WLE-6305 is not of its patient" in stopped(s.checked_read, changed, "orthopaedics")


def test_wl_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(WL)
    got, args, saved, _ = wl_run(client, for_service("orthopaedics"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the waiting list coordinator, every entry has an action"
    assert "does not hold the validation that was built" in stopped(s.render_reply, got, changed)
    changed = json.loads(json.dumps(saved))
    changed["draft"]["entry_id"] = "WLE-6305"
    assert "does not hold the validation that was built" in stopped(s.render_reply, got, changed)
    assert "did not say that the validation of the orthopaedics waiting list was saved" in stopped(
        s.render_reply, got, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent, first", [(for_service("orthopaedics"), "1"), (for_service("cardiology"), "1"),
                                         ('{"service": "cardiology"} cardiology', "1"), (for_entry("WLE-6305"), "2"),
                                         ('{"entry_id": "WLE-6305"} WLE-6305', "2")])
def test_wl_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent, first):
    s = step(WL)
    files = code_files_of(WL)
    found = run(pasted(files[first], sent, {}, as_json))
    one_entry = first == "2"
    assert found == (s.find_entry(sent) if one_entry else s.find_service(sent))
    got = read(client, entry_path(found) if one_entry else list_path(found))
    args = json.loads(run(pasted(files["3"], sent, {"read_the_waiting_list": got, "find_what_is_asked": found}, as_json)))
    assert args == s.save_body(s.checked_read(got, found))
    saved = save(client, saved_path(args["service"]), args, "service")
    reply = run(pasted(files["4"], sent, {"read_the_waiting_list": got, "save_waiting_list_validation": saved}, as_json))
    assert reply == s.render_reply(got, saved)


def test_a_clock_a_consultant_restarted_is_set_out_from_its_restart_date(client):
    r = client.post("/access/waiting-list-entries/WLE-6305/clock-restart", headers=H,
                    json={"decided_by": "PRC-201", "appointment_id": "APT-6206", "reason": "No reply to two calls."})
    assert r.status_code == 200, r.text
    _, args, _, reply = wl_run(client, for_entry("WLE-6305"), True)
    row = args["rows"][0]
    assert (row["clock_start"], row["weeks_waited"], row["weeks_to_breach"], row["mark"]) == ("21 Oct 2026", "5", "12", "no action")
    assert "The clock was restarted from 21 Oct 2026" in row["what_the_records_show"] and "may restart" not in reply
