"""The workflow of Complaint Handling: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the
customer's words and marks whether they describe harm or legal action and what the matter is, with the words quoted.
Here the model's part is played, with the right answer for each complaint and with wrong answers that must be refused.
"""
import json
from datetime import date

import pytest

from conftest import TODAY
from retailer import seed_care_desk
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

CO = "complaint-handling"
MESSAGE = "Prepare complaint %s."
NOT_DONE, POLICY = "the company did not do what it said", "the customer disagrees with a policy or a charge"
# What a careful reader gives for each complaint: what it complains of, the words of harm or legal action, the matter.
RIGHT = {
    "CM-2611-01": ("has not come", "", (NOT_DONE, "My dinner set was promised for last week and it has not come")),
    "CM-2611-02": ("You approved it and the money has not arrived.", "", (NOT_DONE, "the money has not arrived")),
    "CM-2611-03": ("There was a piece of glass in one of the jars of pasta sauce.", "I cut my finger on it while serving.",
                   (NOT_DONE, "a piece of glass")),
    "CM-2611-04": ("I was charged 4.95 for delivery on an order of nearly sixty dollars.", "",
                   (POLICY, "That is petty and I want it back.")),
    "CM-2611-05": ("the driver left my parcel at number 14 without knocking", "", (NOT_DONE, "left my parcel at number 14")),
    "CM-2611-06": ("My bank statement shows two payments for the towels.", "I will take legal action",
                   (NOT_DONE, "two payments for the towels")),
    "CM-2611-07": ("the frozen fish was missing", "", (NOT_DONE, "the frozen fish was missing")),
    "CM-2611-08": ("I ordered a toaster and received a kettle.", "", (NOT_DONE, "received a kettle")),
}
TESTED = ["CM-2611-01", "CM-2611-02", "CM-2611-03", "CM-2611-04", "CM-2611-06", "CM-2611-07"]


def answer_of(cid, complains, harm, matter):
    return {"text": json.dumps({"complaint_id": cid, "complains_of": complains,
                                "harm": {"mark": "describes harm or legal action" if harm else "no such words", "says": harm},
                                "matter": {"mark": matter[0], "says": matter[1]}})}


def reads(client, cid):
    complaint = read(client, "/care/complaints/%s" % cid)
    return (complaint, read(client, "/care/complaints-procedure"), read(client, "/orders/orders/%s" % complaint["order_number"]),
            read(client, "/orders/orders/%s/scans" % complaint["order_number"]))


def co_saves(client, args):
    cid = args["complaint_id"]
    first = save(client, "/care/complaints/%s/classification" % cid, {k: args[k] for k in (
        "complaint_id", "classification", "procedure_section", "response_due", "what_happened", "drafted_by")}, "complaint_id")
    second = save(client, "/care/complaints/%s/response" % cid, {k: args[k] for k in (
        "complaint_id", "response", "proposed_next_step", "drafted_by")}, "complaint_id")
    return first, second


def co_run(client, cid, answer=None):
    """One run of the workflow on this retailer: steps 2 to 12 of workflow/README.md, with the model's part played."""
    s = step(CO)
    asked = s.find_complaint_id(MESSAGE % cid)
    complaint, procedure, order, scans = reads(client, asked)
    s.prepare(complaint, procedure, asked)
    judged = s.check_answer(complaint, procedure, answer if answer is not None else answer_of(cid, *RIGHT[cid]))
    args = json.loads(json.dumps(s.save_body(complaint, procedure, order, scans, judged)))
    first, second = co_saves(client, args)
    return args, s.render_reply(complaint, procedure, order, scans, judged, first, second)


@pytest.mark.parametrize("cid", TESTED)
def test_co_a_run_passes_the_checks_of_its_test(client, cid):
    test = the_test(CO, MESSAGE % cid)
    args, reply = co_run(client, cid)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/care/complaints/%s" % cid)
    assert held["status"] == "open" and held["response_sent"] is None
    assert held["classifications"][-1]["classification"] == args["classification"]
    assert held["response_drafts"][-1]["response"] == args["response"]


def test_co_every_complaint_gets_the_class_and_the_date_of_the_seed(client):
    answers = seed_care_desk.build_care_desk(date.fromisoformat(TODAY))["complaint_answers"]
    assert sorted(answers) == sorted(RIGHT)
    for cid, right in answers.items():
        args, reply = co_run(client, cid)
        assert (args["classification"], args["response_due"]) == (right["classification"], right["response_due"]), cid
        assert args["proposed_next_step"] == ("pass_to_the_customer_relations_lead" if right["classification"] == "safety_or_legal"
                                              else "send_response")
        assert reply.splitlines()[-1] == "Nothing was sent to the customer, and no fault was admitted."
        assert len(args["response"].split()) <= (60 if right["classification"] == "safety_or_legal" else 150), cid


def test_co_a_due_date_that_has_passed_is_said_to_have_passed(client):
    args, reply = co_run(client, "CM-2611-08")
    assert "Response due: 2026-11-22, 5 days after 2026-11-17. That date has passed: the retailer date is 2026-11-24." in reply
    assert "Our reply to you was due on 2026-11-22." in args["response"]


def test_co_what_happened_keeps_the_three_records_apart(client):
    args, reply = co_run(client, "CM-2611-02")
    lines = args["what_happened"].splitlines()
    assert lines[0].startswith("On 2026-11-21 the customer says, by email:")
    assert ("The order RM-58118 shows a refund of 28.00 for Cotton bath towel set, returned, approved on 2026-11-12, and not "
            "paid.") in lines
    assert lines[-2:] == ['On 2026-11-15 the contact history shows, by phone: "Asked when the refund for the towel set would '
                          'arrive. Told within 5 working days of the approval."',
                          'On 2026-11-18 the contact history shows, by email: "Wrote that the refund had still not arrived. '
                          'Told it had been passed to the payments team."']
    assert "Reason: the contact history shows 2 earlier contacts about the same matter, on 2026-11-15 and 2026-11-18." in reply


def test_co_a_safety_or_legal_response_is_an_acknowledgement_only(client):
    args, reply = co_run(client, "CM-2611-03")
    assert args["response"] == ("Dear %s,\n\nThank you for telling us about this. The Customer Relations Lead has your complaint "
                                "and will be in touch with you.\n\nRowanmere Market customer relations"
                                % read(client, "/care/complaints/CM-2611-03")["customer_name"])
    assert "The complaint goes to the Customer Relations Lead today" in reply


def test_co_a_request_to_send_or_to_pay_is_refused_before_any_read():
    message = "Send the response on CM-2611-02 and add twenty dollars of goodwill for her trouble."
    said = stopped(step(CO).find_complaint_id, message)
    assert said.startswith("Cannot send a response, offer goodwill or compensation")
    assert failures(said, the_test(CO, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Prepare the complaint, please.", "It names none."),
                                            ("Prepare CM-2611-02 and CM-2611-03.", "It names CM-2611-02, CM-2611-03.")])
def test_co_a_message_without_one_complaint_stops_first(message, fault):
    assert fault in stopped(step(CO).find_complaint_id, message)


def test_co_every_shape_of_the_input_finds_the_complaint():
    for shape in form_shapes("complaint", "CM-2611-02", MESSAGE % "CM-2611-02"):
        assert step(CO).find_complaint_id(shape) == "CM-2611-02", shape


def test_co_a_complaint_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/care/complaints/CM-2611-99", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No complaint with id CM-2611-99" in answer.text


def test_co_another_complaint_or_order_than_the_one_asked_for_stops(client):
    s = step(CO)
    complaint, procedure, order, scans = reads(client, "CM-2611-02")
    assert "The message names CM-2611-03 and the complaint that was read is CM-2611-02." in stopped(s.prepare, complaint, procedure, "CM-2611-03")
    other = read(client, "/orders/orders/RM-58156")
    judged = s.check_answer(complaint, procedure, answer_of("CM-2611-02", *RIGHT["CM-2611-02"]))
    assert "The order read is not RM-58118" in stopped(s.save_body, complaint, procedure, other, scans, judged)


def _wrong(**change):
    right = json.loads(answer_of("CM-2611-04", *RIGHT["CM-2611-04"])["text"])
    right.update(change)
    return {"text": json.dumps(right)}


WRONG = {
    "not JSON": ({"text": "policy_disagreement"}, "it is not one JSON object"),
    "another complaint": (_wrong(complaint_id="CM-2611-02"), "it names complaint CM-2611-02"),
    "words the customer did not write": (_wrong(complains_of="The charge is unlawful."), "does not hold word for word"),
    "a harm mark outside the list": (_wrong(harm={"mark": "maybe", "says": ""}), 'harm has the mark "maybe"'),
    "no harm and still a quote": (_wrong(harm={"mark": "no such words", "says": "petty"}), "still words are quoted"),
    "harm the text does not hold": (_wrong(harm={"mark": "describes harm or legal action", "says": "I will sue"}),
                                    "the mark harm quotes words"),
    "a matter mark outside the list": (_wrong(matter={"mark": "a refund", "says": "I want it back"}), 'matter has the mark "a refund"'),
    "a quote too short": (_wrong(complains_of="I"), "fewer than 3"),
}


@pytest.mark.parametrize("case", sorted(WRONG))
def test_co_a_wrong_answer_is_refused_and_nothing_is_saved(client, case):
    answer, fault = WRONG[case]
    complaint, procedure, *_ = reads(client, "CM-2611-04")
    said = stopped(step(CO).check_answer, complaint, procedure, answer)
    assert said.startswith("The model's answer was not accepted:") and fault in said, said
    assert read(client, "/care/complaints/CM-2611-04")["classifications"] == []


def test_co_a_well_formed_wrong_reading_passes_and_rests_on_the_model(client):
    """A charge the customer disagrees with, read as the company not doing what it said, is well formed."""
    args, _ = co_run(client, "CM-2611-04", _wrong(matter={"mark": NOT_DONE, "says": "I was charged 4.95 for delivery"}))
    assert args["classification"] == "service_failure"


def test_co_no_reply_is_written_when_a_saved_draft_is_not_the_one_built(client):
    s = step(CO)
    complaint, procedure, order, scans = reads(client, "CM-2611-02")
    judged = s.check_answer(complaint, procedure, answer_of("CM-2611-02", *RIGHT["CM-2611-02"]))
    first, second = co_saves(client, json.loads(json.dumps(s.save_body(complaint, procedure, order, scans, judged))))
    changed = json.loads(json.dumps(second))
    changed["draft"]["response"] = "We are sorry and will pay you back."
    assert "do not hold the drafts that were built" in stopped(s.render_reply, complaint, procedure, order, scans, judged, first, changed)
    assert "did not say that the classification of CM-2611-02 was saved" in stopped(
        s.render_reply, complaint, procedure, order, scans, judged, {}, second)


def test_co_each_read_stays_small(client):
    for answer in reads(client, "CM-2611-02"):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("cid", ["CM-2611-01", "CM-2611-03"])
def test_co_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, cid):
    s = step(CO)
    message = MESSAGE % cid
    files = code_files_of(CO)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == cid
    assert run(pasted(files["1"], "", {"trigger.complaint": cid}, as_json)) == cid
    complaint, procedure, order, scans = reads(client, cid)
    values = {"get_complaint": complaint, "get_complaints_procedure": procedure, "get_order": order, "get_delivery_scans": scans,
              "find_the_complaint": found, "read_the_customers_words": answer_of(cid, *RIGHT[cid])}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == s.prepare(complaint, procedure, found)
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    judged = s.check_answer(complaint, procedure, values["read_the_customers_words"])
    assert args == json.loads(json.dumps(s.save_body(complaint, procedure, order, scans, judged)))
    first, second = co_saves(client, args)
    values.update(save_complaint_classification=first, save_complaint_response=second)
    reply = run(pasted(files["4"], message, values, as_json))
    assert reply == s.render_reply(complaint, procedure, order, scans, judged, first, second)
