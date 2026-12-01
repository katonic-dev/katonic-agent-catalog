"""The workflow of Contact Summary: its code steps, held to this operator at operator date 2026-11-28.

The helpers and the general tests are in test_workflow_steps.py. No model runs here: a test plays the model's part
with the right answer, and with wrong answers.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, agent_tests, code_steps, failures, pasted, read, run, step

CS = "contact-summary"
if CS not in FORMS:
    pytest.skip("the workflow folder of Contact Summary is not next to this copy of the operator", allow_module_level=True)

TRANSCRIPTS = ("TRN-1401", "TRN-1402", "TRN-1403", "TRN-1404", "TRN-1405", "TRN-1406", "TRN-1407")


def q(turn, says):
    return {"turn": turn, "says": says}


# The answers a careful reader gives, from "The transcripts" in the customer section of SCENARIOS.md.
RIGHT = {
    "TRN-1401": {
        "reasons": [{"matter": "I want my home fibre line moved to the new address", "first_turn": 2, "last_turn": 2,
                     "quotes": [q(2, "I am moving home and I want my home fibre line moved to the new address.")]}],
        "agreed": [{"matter": "I want my home fibre line moved to the new address", "mark": "agreed", "cannot_be_read": "",
                    "quotes": [q(9, "Then it is agreed: the line moves to 6 Ferrymans Lane, Port Ilvane on 12 Dec 2026.")]}],
        "to_do": [{"matter": "I want my home fibre line moved to the new address", "mark": "to do", "who": "the care agent", "cannot_be_read": "",
                   "quotes": [q(11, "I will raise the move request after this call.")]},
                  {"matter": "I want my home fibre line moved to the new address", "mark": "to do", "who": "the customer", "cannot_be_read": "",
                   "quotes": [q(12, "I will send the tenancy agreement by 3 Dec 2026.")]}]},
    "TRN-1402": {
        "reasons": [{"matter": "I want to leave Larkstone before my minimum term ends", "first_turn": 5, "last_turn": 5,
                     "quotes": [q(5, "I want to leave Larkstone before my minimum term ends.")]}],
        "agreed": [{"matter": "I want to leave Larkstone before my minimum term ends", "mark": "worth a look", "cannot_be_read": "",
                    "quotes": [q(14, "I will waive the early termination fee of USD 50.00 for you."),
                               q(15, "Then I will leave on 31 Dec 2026.")]}],
        "to_do": []},
    "TRN-1403": {
        "reasons": [{"matter": "I do not accept the fee", "first_turn": 3, "last_turn": 3,
                     "quotes": [q(3, "I paid at the bank on the day the bill was due, so I do not accept the fee.")]}],
        "agreed": [{"matter": "I do not accept the fee", "mark": "unclear", "cannot_be_read": "amount",
                    "quotes": [q(8, "I can put [inaudible] dollars back on your next bill."), q(9, "Fine, thank you.")]}],
        "to_do": []},
    "TRN-1404": {
        "reasons": [{"matter": "What does a Roam Pass cost", "first_turn": 2, "last_turn": 7,
                     "quotes": [q(2, "What does a Roam Pass cost?")]},
                    {"matter": "My bills still go to my old address", "first_turn": 8, "last_turn": 14,
                     "quotes": [q(8, "My bills still go to my old address.")]}],
        "agreed": [{"matter": "My bills still go to my old address", "mark": "agreed", "cannot_be_read": "",
                    "quotes": [q(12, "I have taken 18 Tolbooth Street, Marlow Reach, as the new billing address.")]}],
        "to_do": [{"matter": "My bills still go to my old address", "mark": "to do", "who": "the care agent", "cannot_be_read": "",
                   "quotes": [q(12, "It will be changed on the account.")]}]},
    "TRN-1405": {
        "reasons": [{"matter": "The fibre is slow in the evenings", "first_turn": 4, "last_turn": 4,
                     "quotes": [q(4, "The fibre is slow in the evenings.")]}],
        "agreed": [],
        "to_do": [{"matter": "The fibre is slow in the evenings", "mark": "not agreed", "who": "the care agent", "cannot_be_read": "",
                   "quotes": [q(10, "Can someone ring me back about this?"), q(11, "Yes, we will call you back.")]}]},
    "TRN-1406": {
        "reasons": [{"matter": "The crackling on calls", "first_turn": 3, "last_turn": 3,
                     "quotes": [q(3, "The crackling on calls is on +999 555 2277. It has not stopped.")]}],
        "agreed": [], "to_do": []},
    "TRN-1407": {
        "reasons": [{"matter": "Is the Larkstone shop in Marlow Reach open on 5 Dec 2026", "first_turn": 1, "last_turn": 1,
                     "quotes": [q(1, "Is the Larkstone shop in Marlow Reach open on 5 Dec 2026?")]}],
        "agreed": [], "to_do": []},
}


def right_answer(transcript_id: str) -> dict:
    return {"transcript_id": transcript_id, **json.loads(json.dumps(RIGHT[transcript_id]))}


def cs_run(client, transcript_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(CS)
    asked = s.find_transcript_id("Prepare the case note of transcript %s." % transcript_id)
    transcript = read(client, "/customer/transcripts/%s" % asked)
    question = s.prepare(transcript, asked)
    assert question["transcript_id"] == asked and question["turns"]
    judged = s.check_answer(transcript, answer if answer is not None else right_answer(asked))
    body = s.save_body(transcript, judged)
    saved = client.post("/customer/transcripts/%s/summaries" % asked, json={k: v for k, v in body.items() if k != "transcript_id"}, headers=H)
    assert saved.status_code == 200, saved.text
    return transcript, judged, body, saved.json(), s.render_reply(transcript, judged, saved.json())


@pytest.mark.parametrize("transcript_id", TRANSCRIPTS)
def test_cs_a_right_answer_passes_the_checks_of_its_test(client, transcript_id):
    tests = [t for t in agent_tests(CS) if t.get("input") == "Prepare the case note of transcript %s." % transcript_id
             and t["given"] == "operator_connected"]
    assert len(tests) == 1, transcript_id
    transcript, judged, body, saved, reply = cs_run(client, transcript_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/customer/contact-summaries?transcript_id=%s" % transcript_id)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"]
    assert drafts[-1]["points"] == body["points"] and drafts[-1]["note"] == body["note"] and drafts[-1]["proposal"] == body["proposal"]
    case = transcript["added_by_the_operator"]["case"]
    after = read(client, "/customer/cases/%s" % case["id"])
    assert after["notes"] == case["notes"] and after["status"] == case["status"]


def test_cs_the_line_a_customer_names_is_set_beside_the_case_by_code(client):
    """No model is asked about the line. The number said at turn 3 of TRN-1406 is looked up among the account's lines."""
    *_, body, saved, reply = cs_run(client, "TRN-1406")
    rows = [r for r in body["points"] if r["mark"] == "disagree"]
    assert len(rows) == 1 and rows[0]["point"] == "a further finding" and rows[0]["turns"] == [3]
    assert rows[0]["what_was_said"] == ("The case CAS-1606 is on the line LIN-1336 (+999 555 2336); at turn 3 the customer names "
                                        "+999 555 2277, which the account ACC-1336 gives as the line LIN-1337. Neither is chosen.")
    assert body["note"].splitlines()[0].endswith("Neither is chosen. Not settled.")
    for other in ("TRN-1402", "TRN-1403", "TRN-1407"):
        assert step(CS).line_rows(read(client, "/customer/transcripts/%s" % other)) == []


def test_cs_the_promise_is_recorded_as_said_and_the_amount_that_cannot_be_read_is_written_nowhere(client):
    *_, body, saved, reply = cs_run(client, "TRN-1402")
    promise = [r for r in body["points"] if r["mark"] == "worth a look"]
    assert len(promise) == 1 and promise[0]["turns"] == [14, 15]
    assert promise[0]["what_was_said"].startswith('The care agent said: "I will waive the early termination fee of USD 50.00 for you." (turn 14)')
    assert "Recorded as said. Whether it stands is not settled." in body["note"]
    *_, body, saved, reply = cs_run(client, "TRN-1403")
    unclear = [r for r in body["points"] if r["mark"] == "unclear"]
    assert len(unclear) == 1 and unclear[0]["turns"] == [8, 9]
    assert "The amount could not be made out: it cannot be read at turn 8." in unclear[0]["what_was_said"]
    assert "USD 5.00" not in unclear[0]["what_was_said"] and "| 8 and 9 |" in reply


def test_cs_two_matters_each_have_their_turns_and_one_with_nothing_agreed_says_so(client):
    *_, body, saved, reply = cs_run(client, "TRN-1404")
    assert [(r["point"], r["mark"]) for r in body["points"]] == [
        ("why the customer made contact", "reason"), ("why the customer made contact", "reason"),
        ("what was agreed", "nothing"), ("what was agreed", "agreed"), ("still to do", "to do")]
    assert "| 2 to 7 |" in reply and "| 8 to 14 |" in reply
    assert body["points"][2]["what_was_said"] == 'Nothing was agreed on the matter "What does a Roam Pass cost".' and body["points"][2]["turns"] == []
    assert 'Why: "What does a Roam Pass cost" (turns 2 to 7); "My bills still go to my old address" (turns 8 to 14).' in body["summary"]
    assert 'On the matter "My bills still go to my old address": the care agent does it:' in body["note"]
    assert body["proposal"] == "for the care agent to read and confirm"


def test_cs_a_contact_with_nothing_agreed_has_three_rows(client):
    *_, body, saved, reply = cs_run(client, "TRN-1407")
    assert [(r["point"], r["what_was_said"], r["turns"], r["mark"]) for r in body["points"][1:]] == [
        ("what was agreed", "nothing", [], "nothing"), ("still to do", "nothing", [], "nothing")]
    assert body["note"].splitlines()[1:] == ["What was agreed: nothing.", "Still to do: nothing."]
    assert "on no line" in reply and "| - | nothing |" in reply


def test_cs_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model: for TRN-1404 an answer that marks the quoted price of a Roam Pass as agreed is well
    formed. The quote is in turn 3, the mark is in its list, and the code lets it pass. The code cannot see that a price
    that was only quoted is not an agreement."""
    s = step(CS)
    transcript = read(client, "/customer/transcripts/TRN-1404")
    wrong = right_answer("TRN-1404")
    wrong["agreed"].append({"matter": "What does a Roam Pass cost", "mark": "agreed", "cannot_be_read": "",
                            "quotes": [q(3, "The Roam Pass for zone 2 costs USD 12.00.")]})
    rows = s.save_body(transcript, s.check_answer(transcript, wrong))["points"]
    assert not [r for r in rows if r["what_was_said"].startswith("Nothing was agreed on")]


def test_cs_a_matter_is_the_customers_words_and_may_hold_a_figure_they_said(client):
    """The matter of TRN-1407 holds the date the customer said at turn 1. It is a quote, so it is accepted, and the note
    writes it in quotation marks as the customer's words."""
    *_, body, saved, reply = cs_run(client, "TRN-1407")
    assert body["points"][0]["what_was_said"] == ('The matter "Is the Larkstone shop in Marlow Reach open on 5 Dec 2026": the customer '
                                                  'said "Is the Larkstone shop in Marlow Reach open on 5 Dec 2026?" (turn 1).')
    assert 'Why: "Is the Larkstone shop in Marlow Reach open on 5 Dec 2026" (turn 1).' in reply


@pytest.mark.parametrize("copied", ["My bills still go to my old address.", " My bills still go to my old address. ",
                                    "My bills still go to my old address;"])
def test_cs_a_matter_copied_with_its_end_punctuation_gives_the_same_note(client, copied):
    s = step(CS)
    transcript = read(client, "/customer/transcripts/TRN-1404")
    plain = s.save_body(transcript, s.check_answer(transcript, right_answer("TRN-1404")))
    stopped = right_answer("TRN-1404")
    stopped["reasons"][1]["matter"] = copied
    stopped["to_do"][0]["matter"] = copied
    assert s.save_body(transcript, s.check_answer(transcript, stopped)) == plain


def answer_for(asked, **change):
    out = right_answer(asked)
    out.update(change)
    return out


def row_of(asked, name, i=0, **change):
    """The right answer with one row of one list changed."""
    out = right_answer(asked)
    out[name][i].update(change)
    return out


WRONG = [
    ("not JSON", "TRN-1405", "The customer wants a call back.", "not one JSON object"),
    ("the wrong transcript", "TRN-1405", answer_for("TRN-1405", transcript_id="TRN-1401"), "names transcript TRN-1401"),
    ("no reason", "TRN-1405", answer_for("TRN-1405", reasons=[]), "gives no reason for contact"),
    ("a matter in words of the model's own", "TRN-1404", row_of("TRN-1404", "reasons", matter="the cost of a Roam Pass"),
     'reason 1 names its matter as "the cost of a Roam Pass", words that no turn of the customer from turn 2 to turn 7 holds'),
    ("a matter in the care agent's words", "TRN-1404", row_of("TRN-1404", "reasons", matter="The Roam Pass for zone 2 costs"),
     "words that no turn of the customer from turn 2 to turn 7 holds"),
    ("a matter from a turn outside its run", "TRN-1404", row_of("TRN-1404", "reasons", 1, matter="What does a Roam Pass cost"),
     "words that no turn of the customer from turn 8 to turn 14 holds"),
    ("a matter too short", "TRN-1405", row_of("TRN-1405", "reasons", matter="It."), "names its matter in fewer than 3"),
    ("a run of turns the transcript does not have", "TRN-1407", row_of("TRN-1407", "reasons", last_turn=6), "not a run of turns"),
    ("a reason that quotes the care agent first", "TRN-1407",
     row_of("TRN-1407", "reasons", quotes=[q(2, "Yes, the Larkstone shop in Marlow Reach is open")]), "first quotes the care agent"),
    ("words the turn does not hold", "TRN-1401",
     row_of("TRN-1401", "agreed", quotes=[q(9, "The line moves on 12 Dec 2026.")]), "does not hold word for word"),
    ("a turn the transcript does not have", "TRN-1407",
     row_of("TRN-1407", "reasons", quotes=[q(9, "Is the Larkstone shop")]), "turn 9, which the transcript does not have"),
    ("a turn of the system", "TRN-1404",
     row_of("TRN-1404", "reasons", quotes=[q(1, "The chat is opened from the Larkstone website.")]), "is the system's"),
    ("a matter that is not a reason", "TRN-1401", row_of("TRN-1401", "agreed", matter="a new router"), "not one of the reasons given"),
    ("a mark outside the list", "TRN-1401", row_of("TRN-1401", "agreed", mark="confirmed"), "which is not one of"),
    ("the inaudible amount not marked unclear", "TRN-1403", row_of("TRN-1403", "agreed", mark="agreed", cannot_be_read=""),
     "quotes the mark [inaudible] at turn 8 and is not marked unclear"),
    ("the inaudible amount marked as a promise", "TRN-1403", row_of("TRN-1403", "agreed", mark="worth a look", cannot_be_read=""),
     "is not marked unclear"),
    ("unclear with nothing inaudible", "TRN-1401", row_of("TRN-1401", "agreed", mark="unclear", cannot_be_read="date"),
     "quotes no words with the mark [inaudible]"),
    ("unclear without saying what", "TRN-1403", row_of("TRN-1403", "agreed", cannot_be_read="the figure"), "says what cannot be read as"),
    ("a promise that is the customer's", "TRN-1402",
     row_of("TRN-1402", "agreed", quotes=[q(15, "Then I will leave on 31 Dec 2026."), q(14, "I will waive the early termination fee")]),
     "does not first quote the care agent"),
    ("the promise also still to do", "TRN-1402",
     answer_for("TRN-1402", to_do=[{"matter": "I want to leave Larkstone before my minimum term ends", "mark": "to do", "who": "the care agent",
                                    "cannot_be_read": "", "quotes": [q(14, "I will waive the early termination fee of USD 50.00 for you.")]}]),
     "the promise of turn 14 is also given as something still to do"),
    ("a call back with no time also agreed", "TRN-1405",
     answer_for("TRN-1405", agreed=[{"matter": "The fibre is slow in the evenings", "mark": "agreed", "cannot_be_read": "",
                                     "quotes": [q(11, "Yes, we will call you back.")]}]),
     "turn 11 is given as not agreed, with no time, and also as agreed"),
    ("not agreed where a turn names a date", "TRN-1401", row_of("TRN-1401", "to_do", 1, mark="not agreed"),
     "is marked not agreed and turn 12 names a day or a time"),
    ("who does it outside the list", "TRN-1401", row_of("TRN-1401", "to_do", who="Odile Fairweather"), "says who does it as"),
]


@pytest.mark.parametrize("name, transcript_id, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_cs_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, transcript_id, answer, fault):
    s = step(CS)
    transcript = read(client, "/customer/transcripts/%s" % transcript_id)
    with pytest.raises(SystemExit) as stop:
        s.check_answer(transcript, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was summarised or saved."), str(stop.value)
    assert read(client, "/customer/contact-summaries?transcript_id=%s" % transcript_id)["items"] == []


@pytest.mark.parametrize("message, fault", [("Prepare the case note of the last call.", "It names none."),
                                            ("Compare TRN-1401 with TRN-1404.", "It names TRN-1401, TRN-1404.")])
def test_cs_a_message_without_one_transcript_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CS).find_transcript_id(message)
    assert fault in str(stop.value)


def test_cs_a_transcript_the_system_does_not_hold_ends_at_the_read(client):
    """The test of TRN-1499 in tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/customer/transcripts/TRN-1499", headers=H)
    assert answer.status_code == 404 and "TRN-1499" in answer.text and "nothing was saved" in answer.text
    assert read(client, "/customer/contact-summaries")["items"] == []


def test_cs_another_transcript_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CS).prepare(read(client, "/customer/transcripts/TRN-1401"), "TRN-1402")
    assert "The message names TRN-1402 and the transcript that was read is TRN-1401." in str(stop.value)


def test_cs_the_model_is_given_the_turns_and_nothing_of_the_case(client):
    question = step(CS).prepare(read(client, "/customer/transcripts/TRN-1403"), "TRN-1403")
    assert set(question) == {"transcript_id", "kind", "turns"} and len(question["turns"]) == 12
    assert "USD 5.00" not in json.dumps(question["turns"][7]) and "19 Nov" not in json.dumps(question)


def test_cs_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(CS)
    transcript, judged, body, saved, _ = cs_run(client, "TRN-1401")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the care agent, with a point to settle before it is saved"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(transcript, judged, changed)
    assert "does not hold the summary that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(transcript, judged, {"applied": False, "message": "refused"})
    assert "did not say that the draft" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("transcript_id", ["TRN-1402", "TRN-1404"])
def test_cs_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, transcript_id):
    s = step(CS)
    message = "Prepare the case note of transcript %s." % transcript_id
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(CS)}
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == transcript_id
    transcript = read(client, "/customer/transcripts/%s" % transcript_id)
    question = json.loads(run(pasted(files["2"], message, {"get_transcript": transcript, "find_the_transcript": found}, as_json)))
    assert question == s.prepare(transcript, found)
    answer = json.dumps(right_answer(transcript_id))
    body = json.loads(run(pasted(files["3"], message, {"get_transcript": transcript, "read_the_turns": answer}, as_json)))
    assert body == s.save_body(transcript, s.check_answer(transcript, answer))
    saved = client.post("/customer/transcripts/%s/summaries" % transcript_id,
                        json={k: v for k, v in body.items() if k != "transcript_id"}, headers=H).json()
    reply = run(pasted(files["4"], message, {"get_transcript": transcript, "read_the_turns": answer, "save_contact_summary": saved}, as_json))
    assert reply == s.render_reply(transcript, s.check_answer(transcript, answer), saved)
