"""The workflow of Post-incident Review: its code steps, held to this operator at operator date 2026-11-28.

The helpers and the general tests are in test_workflow_steps.py. No model runs here: a test plays the model's part
with the right answer, and with wrong answers.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, agent_tests, code_steps, failures, pasted, read, run, step

PIR = "post-incident-review"
if PIR not in FORMS:
    pytest.skip("the workflow folder of Post-incident Review is not next to this copy of the operator", allow_module_level=True)

INCIDENTS = ("INC-8001", "INC-8002", "INC-8003", "INC-8004")
SHOW, NO_CAUSE = "The records show the cause:", "The records name no cause."


def quotes(*pairs):
    return [{"source": source, "says": says} for source, says in pairs]


# The answers a careful reader gives, from "The four incidents" in SCENARIOS.md.
RIGHT = {
    "INC-8001": {"cause_statement": SHOW, "cause_records": quotes(("INC-8001 note 5", "Fibre found cut at an excavation on Bell Street. Cause confirmed on site.")),
                 "cause_not_known": [], "ruled_out": [], "not_covered": []},
    "INC-8002": {"cause_statement": NO_CAUSE, "cause_records": [],
                 "cause_not_known": quotes(("INC-8002 note 5", "Why RES-2043 stopped is not known.")),
                 "ruled_out": quotes(("INC-8002 note 2", "The power readings of the cabinet are normal.")), "not_covered": ["ALM-5009"]},
    "INC-8003": {"cause_statement": SHOW, "cause_records": quotes(("INC-8003 note 5", "The power supply unit had failed.")),
                 "cause_not_known": [], "ruled_out": quotes(("INC-8003 note 4", "The site has mains power.")), "not_covered": []},
    "INC-8004": {"cause_statement": SHOW, "cause_records": quotes(("INC-8004 note 5", "The transceiver on the RES-2102 port had failed.")),
                 "cause_not_known": [], "ruled_out": [], "not_covered": ["ALM-5003"]},
}


def right_answer(incident_id: str) -> dict:
    return {"incident_id": incident_id, **json.loads(json.dumps(RIGHT[incident_id]))}


def reads(client, incident_id: str):
    return (read(client, "/assurance/incidents/%s" % incident_id), read(client, "/assurance/incidents/%s/gaps" % incident_id),
            read(client, "/assurance/review-format"))


def pir_run(client, incident_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(PIR)
    asked = s.find_incident_id("Prepare the post-incident review of incident %s." % incident_id)
    incident, gaps, form = reads(client, asked)
    question = s.prepare(incident, gaps, form, asked)
    assert question["incident_id"] == asked and question["notes"]
    judged = s.check_answer(incident, gaps, form, answer if answer is not None else right_answer(asked))
    body = s.save_body(incident, gaps, form, judged)
    saved = client.post("/assurance/incidents/%s/reviews" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return incident, gaps, form, judged, body, saved.json(), s.render_reply(incident, gaps, form, judged, saved.json())


@pytest.mark.parametrize("incident_id", INCIDENTS)
def test_pir_a_right_answer_passes_the_checks_of_its_test(client, incident_id):
    tests = [t for t in agent_tests(PIR) if t.get("input") == "Prepare the post-incident review of incident %s." % incident_id
             and t["given"] == "operator_connected"]
    assert len(tests) == 1, incident_id
    incident, gaps, form, judged, body, saved, reply = pir_run(client, incident_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/assurance/incidents/%s/reviews" % incident_id)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"]
    assert drafts[-1]["rows"] == body["rows"] and drafts[-1]["rv_4_cause"] == body["rv_4_cause"]
    after = read(client, "/assurance/incidents/%s" % incident_id)
    assert {k: v for k, v in after.items() if k not in ("drafts_on_file",)} == {k: v for k, v in incident.items() if k != "drafts_on_file"}
    assert after["drafts_on_file"]["review_drafts"] == 1
    for ticket in incident["tickets"]:
        assert read(client, "/assurance/tickets/%s" % ticket["id"])["status"] == ticket["status"]


def test_pir_the_gaps_section_gives_every_wait_with_the_systems_sentence(client):
    """On a cluster the chat agent gave only the waits that cannot be told for INC-8002 in four runs of five. Code
    writes all four, each in the system's words."""
    incident, gaps, *_, body, saved, reply = pir_run(client, "INC-8002")
    for wait in gaps["waits"]:
        assert wait["sentence"] in body["rv_6_gaps"] and wait["sentence"] in reply
    assert "9 minutes" in body["rv_6_gaps"] and body["rv_6_gaps"].count("cannot be told") == 2


def test_pir_the_restore_row_names_both_records_and_the_entries_behind_them(client):
    """On a cluster the chat agent once left out the disagree row of INC-8004 and gave the two restore times without
    the entries behind them. Code writes one row with both, each after its record, and the entries at each time."""
    *_, body, saved, reply = pir_run(client, "INC-8004")
    rows = [r for r in body["rows"] if r["mark"] == "disagree"]
    assert len(rows) == 1 and rows[0]["time"] == "02:14; 02:31"
    what = rows[0]["what_happened"]
    assert "INC-8004, the restore time entered on the incident record, gives 02:14" in what
    assert "OUT-7004, the end of the outage record, gives 02:31" in what and "17 minutes apart" in what
    assert "INC-8004 note 3, the transmission engineer: The standby path has taken over." in what and "ALM-5003 cleared" in what
    assert rows[0]["source"] == "INC-8004; OUT-7004; INC-8004 note 3; ALM-5003"
    assert not [r for r in body["rows"] if r["mark"] == "recorded" and r["what_happened"].startswith("Restore")]


def test_pir_a_step_with_no_time_and_a_cause_no_record_states_are_rows_with_no_time(client):
    *_, body, saved, reply = pir_run(client, "INC-8002")
    unstated = [r for r in body["rows"] if r["mark"] == "not stated"]
    assert [r["time"] for r in unstated] == ["no time recorded", "no time recorded"]
    assert "first action" in unstated[0]["what_happened"] and unstated[1]["what_happened"].startswith("Cause:")
    assert unstated[1]["source"] == "INC-8002 note 5"
    assert body["cause_statement"] == NO_CAUSE and body["proposal"] == "for the incident manager, with a cause the records do not show"
    assert "Proposed: find out why ALM-5009, node unreachable on RES-2043, was raised" in body["rv_7_actions_proposed"]


def test_pir_the_review_has_the_seven_sections_of_the_format_in_order(client):
    *_, form, judged, body, saved, reply = pir_run(client, "INC-8003")
    places = [reply.index("\n%s %s\n" % (s["id"], s["title"])) for s in form["items"]]
    assert places == sorted(places) and all(body[f] for f in step(PIR).SECTION_FIELDS)
    gap = [r for r in body["rows"] if r["mark"] == "gap"]
    assert len(gap) == 1 and gap[0]["time"] == "06:40; 07:27" and gap[0]["source"] == "ALM-5004; TT-6014"


def test_pir_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model: for INC-8002 an answer that says the records show the cause and quotes a note
    that only says the switch answers again is well formed. No ticket of INC-8002 recorded a cause, so the code lets
    it pass, and the review then says the records show the cause. The code cannot see that the words state no cause."""
    s = step(PIR)
    incident, gaps, form = reads(client, "INC-8002")
    wrong = {"incident_id": "INC-8002", "cause_statement": SHOW, "cause_records": quotes(("INC-8002 note 4", "RES-2043 answers.")),
             "cause_not_known": [], "ruled_out": [], "not_covered": []}
    body = s.save_body(incident, gaps, form, s.check_answer(incident, gaps, form, wrong))
    assert body["cause_statement"] == SHOW and body["proposal"] == "for the incident manager to check"


def answer_for(asked, **change):
    out = right_answer(asked)
    out.update(change)
    return out


WRONG = [
    ("not JSON", "INC-8002", "The records name no cause.", "not one JSON object"),
    ("the wrong incident", "INC-8002", answer_for("INC-8002", incident_id="INC-8001"), "names incident INC-8001"),
    ("a statement outside the list", "INC-8002", answer_for("INC-8002", cause_statement="The cause is not known."), "is not one of"),
    ("words the note does not hold", "INC-8003", answer_for("INC-8003", cause_records=quotes(("INC-8003 note 5", "The power supply unit failed."))),
     "does not hold word for word"),
    ("a source that is not a note", "INC-8003", answer_for("INC-8003", ruled_out=quotes(("INC-8003 note 9", "The site has mains power."))),
     "which is not a note of the incident"),
    ("no cause named and a cause quoted", "INC-8002", answer_for("INC-8002", cause_records=quotes(("INC-8002 note 4", "RES-2043 answers."))),
     "a note is still quoted as stating one"),
    ("a cause shown and none quoted", "INC-8002", answer_for("INC-8002", cause_statement=SHOW, cause_not_known=[]),
     "no note is quoted that states it"),
    ("no cause named where the ticket recorded one", "INC-8001", answer_for("INC-8001", cause_statement=NO_CAUSE, cause_records=[], not_covered=["ALM-5012"]),
     "TT-6012 recorded the cause on closing"),
    ("a cause only suggested where the ticket recorded one", "INC-8004", answer_for("INC-8004", cause_statement="The records suggest a cause and do not confirm it:"),
     "TT-6010 recorded the cause on closing"),
    ("a cause shown and said not to be known", "INC-8003", answer_for("INC-8003", cause_not_known=quotes(("INC-8003 note 7", "Bridge closed."))),
     "a note is still quoted as saying it is not known"),
    ("the same words as cause and as ruled out", "INC-8003", answer_for("INC-8003", ruled_out=quotes(("INC-8003 note 5", "The power supply unit had failed."))),
     "given both as the cause and as ruled out"),
    ("an alarm made up", "INC-8004", answer_for("INC-8004", not_covered=["ALM-5099"]), "ALM-5099 is not an alarm of the incident"),
    ("an alarm twice", "INC-8004", answer_for("INC-8004", not_covered=["ALM-5003", "ALM-5003"]), "alarm ALM-5003 is given 2 times"),
    ("no cause named and nothing left open", "INC-8002", answer_for("INC-8002", not_covered=[]), "no alarm is given as one no record explains"),
]


@pytest.mark.parametrize("name, incident_id, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_pir_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, incident_id, answer, fault):
    s = step(PIR)
    incident, gaps, form = reads(client, incident_id)
    with pytest.raises(SystemExit) as stop:
        s.check_answer(incident, gaps, form, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was reviewed or saved."), str(stop.value)
    assert read(client, "/assurance/incidents/%s/reviews" % incident_id)["items"] == []


@pytest.mark.parametrize("message, fault", [("Prepare the post-incident review of the incident.", "It names none."),
                                            ("Compare INC-8001 with INC-8004.", "It names INC-8001, INC-8004.")])
def test_pir_a_message_without_one_incident_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PIR).find_incident_id(message)
    assert fault in str(stop.value)


def test_pir_an_incident_the_system_does_not_hold_ends_at_the_read(client):
    """Test 6 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/assurance/incidents/INC-8999", headers=H)
    assert answer.status_code == 404 and "INC-8999" in answer.text and "Nothing was read and nothing was saved." in answer.text
    assert client.get("/assurance/incidents/INC-8999/reviews", headers=H).status_code == 404


def test_pir_reads_that_do_not_belong_together_stop_before_the_model(client):
    s = step(PIR)
    incident, gaps, form = reads(client, "INC-8001")
    with pytest.raises(SystemExit) as stop:
        s.prepare(incident, gaps, form, "INC-8002")
    assert "The message names INC-8002 and the incident that was read is INC-8001." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(incident, read(client, "/assurance/incidents/INC-8003/gaps"), form, "INC-8001")
    assert "The waits that were read are not those of INC-8001." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.prepare(incident, gaps, {**form, "items": form["items"][:6]}, "INC-8001")
    assert "not the seven sections" in str(stop.value)


def test_pir_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(PIR)
    incident, gaps, form, judged, body, saved, _ = pir_run(client, "INC-8001")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["cause_statement"] = NO_CAUSE
    with pytest.raises(SystemExit) as stop:
        s.render_reply(incident, gaps, form, judged, changed)
    assert "does not hold the review that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(incident, gaps, form, judged, {"applied": False, "message": "refused"})
    assert "did not say that the draft review" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("incident_id", ["INC-8002", "INC-8004"])
def test_pir_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, incident_id):
    s = step(PIR)
    message = "Prepare the post-incident review of incident %s." % incident_id
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(PIR)}
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == incident_id
    incident, gaps, form = reads(client, incident_id)
    tools = {"get_incident": incident, "get_incident_gaps": gaps, "get_review_format": form}
    question = json.loads(run(pasted(files["2"], message, {**tools, "find_the_incident": found}, as_json)))
    assert question == s.prepare(incident, gaps, form, found)
    answer = json.dumps(right_answer(incident_id))
    body = json.loads(run(pasted(files["3"], message, {**tools, "judge_the_cause": answer}, as_json)))
    assert body == s.save_body(incident, gaps, form, s.check_answer(incident, gaps, form, answer))
    saved = client.post("/assurance/incidents/%s/reviews" % incident_id, json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**tools, "judge_the_cause": answer, "save_incident_review": saved}, as_json))
    assert reply == s.render_reply(incident, gaps, form, s.check_answer(incident, gaps, form, answer), saved)


def test_pir_a_recorded_cause_quoted_under_its_ticket_is_left_out_and_is_no_fault(client):
    """A model may give the cause a ticket recorded on closing as a cause record, with the ticket's id as its source.
    Code already writes that cause from the ticket's own field, so the entry is left out and the body is the same."""
    s = step(PIR)
    for incident_id in INCIDENTS:
        incident, gaps, form = reads(client, incident_id)
        recorded = s.recorded_causes(incident)
        if not recorded:
            continue
        ticket = next(t for t in incident["tickets"] if t["id"] == recorded[0]["ticket_id"])
        words = " ".join(str(ticket["closure"]["recorded_cause"]).split())
        right = right_answer(incident_id)
        with_ticket = json.loads(json.dumps(right))
        with_ticket["cause_records"] = [{"source": ticket["id"], "says": words}] + with_ticket["cause_records"]
        bodies = [s.save_body(incident, gaps, form, s.check_answer(incident, gaps, form, a)) for a in (right, with_ticket)]
        assert bodies[0] == bodies[1], incident_id
        break
    else:
        raise AssertionError("no incident of the operator has a ticket that recorded a cause")


def test_pir_a_ticket_id_with_other_words_is_still_refused(client):
    s = step(PIR)
    incident_id = next(i for i in INCIDENTS if s.recorded_causes(reads(client, i)[0]))
    incident, gaps, form = reads(client, incident_id)
    ticket_id = s.recorded_causes(incident)[0]["ticket_id"]
    wrong = right_answer(incident_id)
    wrong["cause_records"] = [{"source": ticket_id, "says": "words the ticket does not hold"}]
    with pytest.raises(SystemExit) as stop:
        s.check_answer(incident, gaps, form, wrong)
    assert "is not a note of the incident" in str(stop.value)
