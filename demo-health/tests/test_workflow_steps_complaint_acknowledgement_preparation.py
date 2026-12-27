"""The workflow of Complaint Acknowledgement Preparation: its code steps, held to this organisation at organisation date
2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the complaint's
sentences and names the points, their topics and any sentence that tells of harm. No model runs here: a test plays the
model's part with the right answer of each complaint and with wrong answers, and code must refuse every wrong one before
anything is saved.
"""
import json

import pytest
from fastapi.testclient import TestClient

from health_demo.app import create_app
from conftest import H, make_env
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CA = "complaint-acknowledgement-preparation"
if CA not in FORMS:
    pytest.skip("the workflow folder of Complaint Acknowledgement Preparation is not next to this copy of the organisation",
                allow_module_level=True)

# The right answer of the model step for each complaint: the points (sentence number, topic) and the sentences that tell
# of harm, by number. Sentence numbers count from 0 in the system's sentences.
RIGHT = {
    "CMP-9401": ([(1, "waiting and appointments"), (2, "staff attitude"), (3, "waiting and appointments")], []),
    "CMP-9402": ([(1, "property and facilities"), (2, "communication"), (3, "property and facilities")], []),
    "CMP-9403": ([(0, "care and treatment"), (1, "care and treatment"), (2, "communication"), (3, "care and treatment")],
                 [0, 1]),
    "CMP-9404": ([(0, "billing"), (1, "communication"), (2, "billing")], []),
    "CMP-9405": ([(0, "property and facilities"), (1, "property and facilities")], []),
}
WANT = {"CMP-9401": ({"CH-1 Acknowledgement": "due", "CH-2 Consent": "not needed", "CH-5 Full response": "due",
                      "CH-4 Safety": "none stated"}, "for the complaints manager, an acknowledgement ready to check"),
        "CMP-9402": ({"CH-2 Consent": "missing", "CH-4 Safety": "none stated"},
                     "for the complaints manager, consent to ask for first"),
        "CMP-9403": ({"CH-4 Safety": "safety concern"},
                     "for the complaints manager, a safety concern to pass to the patient safety manager"),
        "CMP-9404": ({"CH-1 Acknowledgement": "late", "CH-4 Safety": "none stated"},
                     "for the complaints manager, an acknowledgement already late"),
        "CMP-9405": ({"CH-1 Acknowledgement": "cannot tell", "CH-5 Full response": "cannot tell"},
                     "for the complaints manager, the procedure does not cover it")}


def message(cid: str) -> str:
    return "Prepare the acknowledgement of complaint %s." % cid


def case_path(cid: str) -> str:
    return "/quality/complaints/%s/acknowledgement-check" % cid


def drafts_path(cid: str) -> str:
    return "/quality/complaints/%s/acknowledgements" % cid


def right_answer(case: dict) -> str:
    """The model's right answer, as the text a model step hands on."""
    sentences = case["added_by_the_organisation"]["sentences"]
    points, harm = RIGHT[case["id"]]
    return json.dumps({"complaint_id": case["id"], "points": [{"sentence": sentences[n], "topic": t} for n, t in points],
                       "harm_sentences": [sentences[n] for n in harm]})


def ca_run(client, sent: str, answer=None):
    s = step(CA)
    asked = s.find_complaint(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    question = json.loads(s.question_text(case))
    assert set(question) == {"complaint_id", "topics", "sentences"}
    answer = right_answer(case) if answer is None else answer
    args = json.loads(json.dumps(s.save_body(case, s.check_answer(case, answer))))
    saved = save(client, drafts_path(args["complaint_id"]), args, "complaint_id")
    return case, answer, args, saved, s.render_reply(case, answer, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("cid", sorted(RIGHT))
def test_ca_a_run_passes_the_checks_of_its_test(client, cid):
    marks, proposal = WANT[cid]
    test = the_test(CA, message(cid))
    case, answer, args, saved, reply = ca_run(client, message(cid))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and holds[0]["with"]["complaint_id"] == cid and record_holds(client, holds[0], drafts_path(cid)) == []
    rows = rows_of(reply)
    assert [int(r[0]) for r in rows] == list(range(1, len(rows) + 1)) and all(len(r) == 5 for r in rows)
    assert [r[1] for r in rows[:4]] == ["CH-1 Acknowledgement", "CH-2 Consent", "CH-5 Full response", "CH-4 Safety"]
    assert len(rows) == 4 + len(RIGHT[cid][0]) and all(r[4] == "to investigate" for r in rows[4:])
    assert {k: v for k, v in {r[1]: r[4] for r in rows}.items() if k in marks} == marks
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert saved["draft"]["rows"] == args["rows"] and saved["draft"]["acknowledgement"] == args["acknowledgement"]


def test_ca_the_letter_is_fixed_sentences_over_the_system_s_names_and_days(client):
    *_, args, saved, reply = ca_run(client, message("CMP-9401"))
    assert args["acknowledgement"] == (
        "Dear Hester Quinlan, thank you for your complaint, which reached us on 26 Nov 2026. We have recorded 3 points from "
        "it, about waiting and appointments and staff attitude. We will look into each point and send you a full response by "
        "31 Dec 2026. Complaints Office, Halverne Health.")
    *_, args, saved, reply = ca_run(client, message("CMP-9402"))
    assert ("we need the written consent of Winifred Galloway, and we enclose a form for it." in args["acknowledgement"]
            and args["acknowledgement"].startswith("Dear Moira Galloway,"))
    *_, args, saved, reply = ca_run(client, message("CMP-9404"))
    assert "We are sorry that this acknowledgement reaches you later than it should." in args["acknowledgement"]
    *_, args, saved, reply = ca_run(client, message("CMP-9405"))
    assert args["acknowledgement"] == "" and "Draft letter: none, as the complaint gives no way to reply." in reply


def test_ca_an_acknowledgement_late_since_a_friday_is_prepared_as_late_at_the_weekend():
    with TestClient(create_app(make_env(HEALTH_TODAY="2026-12-26"))) as client:
        *_, args, saved, reply = ca_run(client, message("CMP-9401"))
    assert args["rows"][0]["mark"] == "late" and args["proposal"] == "for the complaints manager, an acknowledgement already late"
    assert "We are sorry that this acknowledgement reaches you later than it should." in args["acknowledgement"]


def without_the_fact_late(case: dict) -> dict:
    """The read as a system gives it that has no fact late: an acknowledgement is late there once a working day has passed."""
    case = json.loads(json.dumps(case))
    worked = case["added_by_the_organisation"]
    row = worked["rows"][0]
    del row["facts"]["late"]
    if row["standing"] == "late" and not row["facts"]["working_days_late"]:
        row["standing"] = worked["standing_by_item"][row["item"]] = "due"
    return case


def test_ca_a_read_without_the_fact_late_gives_the_same_answer_or_stops():
    """No late acknowledgement is prepared as in time: where such a system still calls it due at a weekend, the run stops."""
    s = step(CA)
    code = code_files_of(CA)["2"]
    for day, stops in (("2026-11-30", []), ("2026-12-26", ["CMP-9401"]), ("2027-01-01", [])):
        with TestClient(create_app(make_env(HEALTH_TODAY=day))) as client:
            for cid in sorted(RIGHT):
                full = read(client, case_path(cid))
                case = without_the_fact_late(full)
                if cid in stops:
                    assert "CH-1 Acknowledgement is due and the complaint gives late" in stopped(s.checked_read, case, cid)
                    continue
                answer = right_answer(case)
                assert (s.save_body(s.checked_read(case, cid), s.check_answer(case, answer))
                        == s.save_body(full, s.check_answer(full, answer))), (day, cid)
                assert run(pasted(code, message(cid), {"get_complaint_acknowledgement_check": case, "find_the_complaint": cid},
                                  False)) == s.question_text(full)


def test_ca_the_summary_names_each_open_rule_and_who_decides(client):
    *_, args, saved, reply = ca_run(client, message("CMP-9403"))
    lines = args["summary"].splitlines()
    assert lines[0] == "Complaint CMP-9403, received on 30 Nov 2026 by phone from Ambrose Kettle, the patient (PAT-1124)."
    assert lines[1].startswith("CH-4 Safety, safety concern: The complaint tells of harm") and "I felt dizzy and sick" in lines[1]
    assert lines[2] == "4 points to investigate, under care and treatment and communication."
    assert lines[3].startswith("The patient safety manager decides, the same day,")
    *_, args, saved, reply = ca_run(client, message("CMP-9401"))
    assert args["summary"].splitlines()[1] == ("Nothing in the procedure stands in the way of the acknowledgement, by the "
                                               "system's measure and the reading of the words.")


def test_ca_a_complaint_that_arrives_is_prepared_from_the_arrivals_message(client):
    s = step(CA)
    for harm, proposal in (([], "an acknowledgement ready to check"), ([], "an acknowledgement ready to check"),
                           ([], "an acknowledgement ready to check"),
                           ([0, 1], "a safety concern to pass to the patient safety manager")):
        made = client.post("/admin/simulate/complaint-received", headers=H).json()
        asked = s.find_complaint(made["message"])
        case = s.checked_read(read(client, case_path(asked)), asked)
        sentences = case["added_by_the_organisation"]["sentences"]
        answer = json.dumps({"complaint_id": asked, "points": [{"sentence": sentences[-1], "topic": "communication"}],
                             "harm_sentences": [sentences[n] for n in harm]})
        *_, args, saved, reply = ca_run(client, made["message"], answer)
        assert case["id"] == made["item_id"] and args["proposal"] == "for the complaints manager, " + proposal


def test_ca_a_complaint_already_acknowledged_stops_before_the_model_is_asked(client):
    ca_run(client, message("CMP-9401"))
    sent = client.post("/quality/complaints/CMP-9401/acknowledgements/send", headers=H, json={"sent_by": "STF-9907"})
    assert sent.status_code == 200, sent.text
    case = read(client, case_path("CMP-9401"))
    said = stopped(step(CA).checked_read, case, "CMP-9401")
    assert said == ("The acknowledgement of CMP-9401 is already sent, so no other is prepared. Received on 26 Nov 2026; the "
                    "acknowledgement was due by 1 Dec 2026 and is recorded as sent on 30 Nov 2026: in time (CH-1). Nothing was saved.")


def test_ca_a_complaint_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(CA, message("CMP-9499"))
    answer = client.get(case_path("CMP-9499"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text


@pytest.mark.parametrize("sent", [
    "CMP-9401", "cmp-9401", message("CMP-9401"), "complaint_id: CMP-9401", "complaint_id CMP-9401",
    '{"complaint_id": "CMP-9401"}', '{"complaint_id": "CMP-9401"} CMP-9401', message("CMP-9401") + "\ncomplaint_id: CMP-9401",
], ids=["alone", "lower case", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field"])
def test_ca_the_complaint_is_found_in_every_shape_the_platform_sends(sent):
    assert step(CA).find_complaint(sent) == "CMP-9401"


@pytest.mark.parametrize("sent, fault", [
    ("Prepare CMP-9401 and CMP-9402.", "it names CMP-9401 and CMP-9402."),
    ("Prepare the acknowledgement of the latest complaint.", "The message names no complaint."),
    ('{"complaint_id": ""}', "The message names no complaint."),
])
def test_ca_a_message_without_one_complaint_stops_first(sent, fault):
    assert fault in stopped(step(CA).find_complaint, sent)


def test_ca_a_wrong_answer_of_the_model_is_refused_before_anything_is_saved(client):
    s = step(CA)
    case = s.checked_read(read(client, case_path("CMP-9403")), "CMP-9403")
    right = json.loads(right_answer(case))

    def changed(**parts):
        return json.dumps({**right, **parts})

    first = right["points"][0]
    assert "is not a sentence of the complaint" in stopped(s.check_answer, case, changed(points=[
        {**first, "sentence": "A nurse gave me the wrong tablets."}]))
    assert "is not a topic of the list" in stopped(s.check_answer, case, changed(points=[{**first, "topic": "medication error"}]))
    assert "is given twice as a point" in stopped(s.check_answer, case, changed(points=[first, first]))
    assert "is given as telling of harm and is not a sentence" in stopped(s.check_answer, case, changed(
        harm_sentences=["The nurse was careless."]))
    assert "it gives no point" in stopped(s.check_answer, case, changed(points=[]))
    assert 'it names the complaint "CMP-9401"' in stopped(s.check_answer, case, changed(complaint_id="CMP-9401"))
    assert "is not one JSON object with a list named points" in stopped(s.check_answer, case, "The complaint is about tablets.")
    # the mark that ends a sentence may be left off, and the answer may come as a dict that holds the text
    loose = changed(points=[{**p, "sentence": p["sentence"].rstrip(".")} for p in right["points"]])
    assert s.check_answer(case, {"text": loose}) == s.check_answer(case, right_answer(case))
    # the points come back in the order of the complaint, whatever the model's order
    assert s.check_answer(case, changed(points=right["points"][::-1])) == s.check_answer(case, right_answer(case))
    assert client.get(drafts_path("CMP-9403"), headers=H).json()["count"] == 0


def test_ca_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(CA)

    def changed_read(cid):
        return json.loads(json.dumps(read(client, case_path(cid))))

    def set_standing(case, n, standing):
        row = case["added_by_the_organisation"]["rows"][n]
        row["standing"] = standing
        case["added_by_the_organisation"]["standing_by_item"][row["item"]] = standing

    assert "The message names CMP-9402 and the complaint that was read is CMP-9401." in stopped(
        s.checked_read, read(client, case_path("CMP-9401")), "CMP-9402")
    changed = changed_read("CMP-9404")
    set_standing(changed, 0, "due")
    assert "CH-1 Acknowledgement is due and the complaint gives late" in stopped(s.checked_read, changed, "CMP-9404")
    changed = changed_read("CMP-9402")
    set_standing(changed, 1, "held")
    assert "CH-2 Consent is held and the complaint gives missing" in stopped(s.checked_read, changed, "CMP-9402")
    changed = changed_read("CMP-9405")
    set_standing(changed, 2, "due")
    assert "CH-5 Full response is due and the complaint gives cannot tell" in stopped(s.checked_read, changed, "CMP-9405")
    changed = changed_read("CMP-9401")
    changed["added_by_the_organisation"]["sentences"].pop()
    assert "the sentences are not the complaint's text whole" in stopped(s.checked_read, changed, "CMP-9401")
    changed = changed_read("CMP-9401")
    set_standing(changed, 0, "met")
    assert 'has the standing "met"' in stopped(s.checked_read, changed, "CMP-9401")


def test_ca_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CA)
    case, answer, args, saved, _ = ca_run(client, message("CMP-9402"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["acknowledgement"] = "Dear Moira Galloway, your mother's hearing aids were found."
    assert "does not hold the one that was built" in stopped(s.render_reply, case, answer, changed)
    assert "did not say that the acknowledgement of CMP-9402 was saved" in stopped(s.render_reply, case, answer, {"applied": False})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("cid", ["CMP-9402", "CMP-9403", "CMP-9405"])
def test_ca_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, cid):
    s = step(CA)
    files = code_files_of(CA)
    sent = message(cid)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_complaint(sent)
    case = read(client, case_path(found))
    question = run(pasted(files["2"], sent, {"get_complaint_acknowledgement_check": case, "find_the_complaint": found}, as_json))
    assert question == s.question_text(s.checked_read(case, found))
    answer = right_answer(case)
    values = {"get_complaint_acknowledgement_check": case, "find_the_complaint": found, "read_the_words": answer}
    args = json.loads(run(pasted(files["3"], sent, values, as_json)))
    checked = s.checked_read(case, found)
    assert args == s.save_body(checked, s.check_answer(checked, answer))
    saved = save(client, drafts_path(found), args, "complaint_id")
    reply = run(pasted(files["4"], sent, {**values, "save_complaint_acknowledgement": saved}, as_json))
    assert reply == s.render_reply(case, answer, saved)
