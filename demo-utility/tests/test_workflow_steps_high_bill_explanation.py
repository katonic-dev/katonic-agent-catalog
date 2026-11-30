"""The workflow of High Bill Explanation: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the bill's
tariff section and quotes the section's sentence on who keeps the pipes on the customer's side of the meter in repair.
No model runs here: a test plays the model's part with the right answer and with wrong answers.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

HBE = "high-bill-explanation"
if HBE not in FORMS:
    pytest.skip("the workflow folder of High Bill Explanation is not next to this copy of the utility", allow_module_level=True)

BILLS = ("BIL-5101", "BIL-5102", "BIL-5103", "BIL-5104")
PIPES = "The pipes on the customer's side of the meter are the customer's to keep in repair."
NOTHING = "Nothing was prepared or saved."


def right_answer(bill_id: str, section_id: str) -> str:
    """The model's right answer, as the text it gives: TS-5 says who keeps the pipes in repair, and no other section does."""
    if section_id == "TS-5":
        return json.dumps({"bill_id": bill_id, "section_id": section_id, "mark": "says who keeps the pipes in repair", "says": PIPES})
    return json.dumps({"bill_id": bill_id, "section_id": section_id, "mark": "says nothing on the pipes", "says": ""})


def reads(client, bill_id: str):
    """Steps 2 to 6 of workflow/README.md: the bill, its tariff section and the question for the model."""
    s = step(HBE)
    asked = s.find_bill_id("Explain bill %s." % bill_id)
    case = read(client, "/customer/bills/%s/comparison" % asked)
    section_id = s.checked_read(case, asked)["tariff_section_id"]
    section = read(client, "/customer/tariff-sections/%s" % section_id)
    return case, section, s.prepare(case, section)


def hbe_run(client, bill_id: str, answer=None):
    """One run of the workflow on this utility, with the model's part played by answer (the right one when None)."""
    s = step(HBE)
    case, section, question = reads(client, bill_id)
    answer = answer if answer is not None else right_answer(bill_id, section["id"])
    judged = s.check_answer(case, section, answer)
    args = json.loads(json.dumps(s.save_body(case, judged)))
    saved = save(client, "/customer/bills/%s/explanations" % bill_id, args, "bill_id")
    return case, section, judged, args, saved, s.render_reply(case, judged, saved)


def _without_drafts(record):
    return {k: v for k, v in record.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("bill_id", BILLS)
def test_hbe_a_run_passes_the_checks_of_its_test(client, bill_id):
    test = the_test(HBE, "Explain bill %s." % bill_id)
    before = read(client, "/customer/bills/%s" % bill_id)
    *_, args, saved, reply = hbe_run(client, bill_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/customer/bills/%s/explanations" % bill_id) == []
    assert _without_drafts(read(client, "/customer/bills/%s" % bill_id)) == _without_drafts(before)


def test_hbe_the_question_holds_the_bill_and_its_section_and_nothing_else(client):
    case, section, question = reads(client, "BIL-5102")
    assert question == {"bill_id": "BIL-5102", "section": {"section_id": "TS-5", "title": "Water tariff", "text": section["text"]}}


def test_hbe_the_save_holds_a_row_for_the_total_and_one_for_each_point_and_the_letter(client):
    *_, args, saved, reply = hbe_run(client, "BIL-5101")
    latest = read(client, "/customer/bills/BIL-5101/explanations")["items"][-1]
    assert [r["what_changed"] for r in latest["rows"]] == ["The total and the charges", "Days in the period", "The reads", "The use",
                                                           "The rates", "The meter", "The same period a year before"]
    assert [r["number"] for r in latest["rows"]] == [1, 2, 3, 4, 5, 6, 7] and {r["mark"] for r in latest["rows"]} == {"explained"}
    assert latest["rows"][2]["source"] == "RD-80020; RD-80021; RD-80018; BIL-5108; BIL-5109"
    assert latest["drafted_by"] == "High Bill Explanation (workflow form)"
    letter = latest["letter"]
    assert letter.startswith("Dear customer,\n\n") and letter.endswith("\n\nCustomer care") and letter.count("This letter does not change your bill.") == 1
    assert "31 days more" in letter and "242 kWh" in letter and "USD 70.66" in letter
    assert not [x for x in ("ACC-", "MTR-", "RD-", "MEV-", "BIL-5109", "BIL-5105") if x in letter]


def test_hbe_continuous_flow_asks_the_customer_to_check_and_gives_the_sections_words(client):
    *_, args, saved, reply = hbe_run(client, "BIL-5102")
    letter = args["letter"]
    assert "continuous flow over 24 hours on 41 days of this period, from 16 Oct 2026 to 25 Nov 2026" in letter
    assert "check the pipes on your side of the meter for a leak" in letter and 'TS-5 says: "%s"' % PIPES in letter
    assert args["rows"][5]["what_the_records_show"].endswith("; MEV-5551 to MEV-5591.") and args["rows"][5]["source"] == "MTR-5124; MEV-5551; MEV-5591"


def test_hbe_a_change_of_rate_is_explained_with_the_systems_split_and_no_estimate(client):
    *_, args, saved, reply = hbe_run(client, "BIL-5103")
    letter = args["letter"]
    assert "The gas use rate of TS-4 changed on 1 Oct 2026, from USD 1.05 to USD 1.24 a cubic metre." in letter
    assert "(15 days), 32 cubic metres at USD 1.05 a cubic metre, USD 33.60" in letter and "USD 18.81" in letter
    assert "estimate" not in letter and "2.15 cubic metres a day against 2.1" in letter


def test_hbe_two_reads_that_disagree_are_both_shown_and_neither_is_chosen(client):
    *_, args, saved, reply = hbe_run(client, "BIL-5104")
    assert [r["mark"] for r in args["rows"]] == ["disagree", "explained", "explained", "disagree", "explained", "disagree", "disagree"]
    assert args["rows"][5]["source"] == "MTR-5106; RD-80039"
    assert "being checked against the read our meter system holds for the same day" in args["letter"]
    assert "18,240" not in args["letter"] and "18,402" not in args["letter"]


@pytest.mark.parametrize("arrival, proposal", [(0, "for the care agent, a point to check first"), (1, "for the care agent, the bill is explained"),
                                               (2, "for the care agent, the bill is explained")])
def test_hbe_a_bill_that_arrives_by_the_event_is_explained(client, arrival, proposal):
    """Not tests of tests.yaml: the bills of the arrival, as the workflow.yaml's checks on a cluster name them."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/high-bill-enquiry", headers=H).json()
    *_, args, saved, reply = hbe_run(client, made["item_id"])
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert args["rows"][-1]["mark"] == "cannot be told" and args["rows"][-1]["source"] == "-"


@pytest.mark.parametrize("answer, fault", [
    ("The section says the pipes are the customer's.", "it is not one JSON object with a mark"),
    ({"bill_id": "BIL-5101", "section_id": "TS-5", "mark": "says who keeps the pipes in repair", "says": PIPES}, "it names bill BIL-5101"),
    ({"bill_id": "BIL-5102", "section_id": "TS-1", "mark": "says who keeps the pipes in repair", "says": PIPES}, "it names section TS-1"),
    ({"bill_id": "BIL-5102", "section_id": "TS-5", "mark": "a leak was found", "says": PIPES}, 'the mark "a leak was found", which is not one of'),
    ({"bill_id": "BIL-5102", "section_id": "TS-5", "mark": "says who keeps the pipes in repair",
      "says": "The pipes on your side of the meter are yours to repair."}, "does not hold letter for letter"),
    ({"bill_id": "BIL-5102", "section_id": "TS-5", "mark": "says who keeps the pipes in repair", "says": "The meter is the property of the utility."},
     "the words quoted say nothing of a pipe"),
    ({"bill_id": "BIL-5102", "section_id": "TS-5", "mark": "says nothing on the pipes", "says": PIPES}, "still quotes words"),
    ({"bill_id": "BIL-5102", "section_id": "TS-5", "mark": "says who keeps the pipes in repair", "says": ""}, "fewer than 3"),
], ids=["not JSON", "another bill", "another section", "a mark outside the list", "words not in the section", "words not on the pipes",
        "silent and quoting", "saying and quoting nothing"])
def test_hbe_a_wrong_answer_is_refused_and_nothing_is_saved(client, answer, fault):
    s = step(HBE)
    case, section, question = reads(client, "BIL-5102")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(case, section, json.dumps(answer) if isinstance(answer, dict) else answer)
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING)
    assert read(client, "/customer/bills/BIL-5102/explanations")["items"] == []


def test_hbe_an_answer_the_code_cannot_see_is_wrong_passes_and_the_letter_lacks_the_sections_words(client):
    """What still rests on the model: TS-5 marked as saying nothing on the pipes is a well-formed answer. It passes every
    check, and the letter then asks the customer to check the pipes without the section's words. README, What still
    rests on the model."""
    test = the_test(HBE, "Explain bill BIL-5102.")
    silent = json.dumps({"bill_id": "BIL-5102", "section_id": "TS-5", "mark": "says nothing on the pipes", "says": ""})
    *_, args, saved, reply = hbe_run(client, "BIL-5102", silent)
    assert failures(reply, test["checks"]) == []
    assert "keep in repair" not in args["letter"] and "for a leak" in args["letter"]


def test_hbe_an_answer_handed_on_as_a_dict_that_holds_the_text_is_read(client):
    s = step(HBE)
    case, section, question = reads(client, "BIL-5102")
    assert s.check_answer(case, section, {"text": right_answer("BIL-5102", "TS-5")})["pipes_sentence"] == PIPES


@pytest.mark.parametrize("message, fault", [("Explain the high bill on Kiln Street.", "It names none."),
                                            ("Compare BIL-5101 with BIL-5109.", "It names BIL-5101, BIL-5109.")])
def test_hbe_a_message_without_one_bill_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(HBE).find_bill_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_hbe_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(HBE).find_bill_id("Explain bill BIL-5101. BIL-5101") == "BIL-5101"


def test_hbe_a_bill_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with BIL-5199: the Tool step's read fails with the system's own words, before the model
    and before any save."""
    answer = client.get("/customer/bills/BIL-5199/comparison", headers=H)
    assert answer.status_code == 404 and "No bill with id BIL-5199" in answer.text and "nothing was saved" in answer.text


def test_hbe_another_bill_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(HBE).checked_read(read(client, "/customer/bills/BIL-5101/comparison"), "BIL-5102")
    assert "The message names BIL-5102 and the bill that was read is BIL-5101." in str(stop.value)
    assert read(client, "/customer/bills/BIL-5102/explanations")["items"] == []


def test_hbe_another_section_than_the_bills_stops_before_the_model(client):
    with pytest.raises(SystemExit) as stop:
        step(HBE).prepare(read(client, "/customer/bills/BIL-5102/comparison"), read(client, "/customer/tariff-sections/TS-1"))
    assert "The tariff section that was read is not TS-5, the section BIL-5102 names" in str(stop.value)


def test_hbe_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(HBE)
    case, section, judged, args, saved, _ = hbe_run(client, "BIL-5101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["letter"] = changed["draft"]["letter"].replace("USD 70.66", "USD 0.00")
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, judged, changed)
    assert "does not hold the explanation that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, judged, {"applied": False, "message": "refused"})
    assert "did not say that the explanation of BIL-5101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("bill_id", ["BIL-5101", "BIL-5102"])
def test_hbe_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, bill_id):
    """The model's answer is pasted bare, as the text it gives, as the telecom pack's runs on a cluster pasted a model
    step's output; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(HBE)
    message = "Explain bill %s." % bill_id
    files = code_files_of(HBE)
    found = run(pasted(files["1"], "", {"trigger.bill_id": bill_id}, as_json))
    assert found == bill_id and run(pasted(files["1"], message, {}, as_json)) == bill_id
    case = read(client, "/customer/bills/%s/comparison" % bill_id)
    section_id = run(pasted(files["2"], message, {"get_bill_comparison": case, "find_the_bill": found}, as_json))
    assert section_id == s.checked_read(case, bill_id)["tariff_section_id"]
    section = read(client, "/customer/tariff-sections/%s" % section_id)
    question = json.loads(run(pasted(files["3"], message, {"get_bill_comparison": case, "get_tariff_section": section}, as_json)))
    assert question == s.prepare(case, section)
    answer = right_answer(bill_id, section_id)
    given = {"get_bill_comparison": case, "get_tariff_section": section}
    args = json.loads(run(pasted(files["4"].replace("$n_read_the_section", answer), message, given, as_json)))
    assert args == s.save_body(case, s.check_answer(case, section, answer))
    saved = save(client, "/customer/bills/%s/explanations" % bill_id, args, "bill_id")
    reply = run(pasted(files["5"].replace("$n_read_the_section", answer), message, dict(given, save_bill_explanation=saved), as_json))
    assert reply == s.render_reply(case, s.check_answer(case, section, answer), saved)
