"""The workflow of Returns Processing: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the policy decides on
the request's own fields, and code checks every condition, writes the reply and the draft message to the customer.
"""
import json

import pytest

from retailer import seed_orders
from test_workflow_steps import (DAY, code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

RP = "returns-processing"
TESTED = ["RR-2611-01", "RR-2611-02", "RR-2611-03", "RR-2611-04", "RR-2611-05", "RR-2611-07", "RR-2611-10"]


def message(request_id: str) -> str:
    return "Assess return request %s." % request_id


def reads(client, asked: str):
    asked = json.loads(asked)
    return (read(client, "/orders/returns/%s" % asked["request_id"]), read(client, "/orders/orders/%s" % asked["order_number"]),
            read(client, "/orders/returns-policy"))


def rp_run(client, text: str):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(RP)
    asked = s.find_request(text, read(client, "/orders/returns"))
    request, order, policy = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(asked, request, order, policy)))
    saved = save(client, "/orders/returns/%s/assessment" % args["request_id"], args, "request_id")
    return asked, (request, order, policy), args, saved, s.render_reply(asked, request, order, policy, saved)


@pytest.mark.parametrize("request_id", TESTED)
def test_rp_a_run_passes_the_checks_of_its_test(client, request_id):
    test = the_test(RP, message(request_id))
    *_, args, saved, reply = rp_run(client, message(request_id))
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/orders/returns/%s" % request_id)
    assert held["status"] == "requested"
    assert held["assessments"][-1]["conditions"] == args["conditions"]
    assert held["assessments"][-1]["drafted_by"] == "Returns Processing (workflow form)"


def test_rp_every_request_gets_the_proposal_and_the_refund_of_scenarios_and_of_the_seed(client):
    """All ten requests. The seed keeps the right answer of each and serves it nowhere."""
    answers = seed_orders.build_orders(DAY, {"till_rows": {}, "till_planted": {}})["return_answers"]
    assert len(answers) == 10
    for request_id, right in sorted(answers.items()):
        asked, _, args, _, reply = rp_run(client, message(request_id))
        assert (args["proposed_decision"], args["refund_amount"]) == (right["proposed_decision"], right["refund_amount"]), request_id
        decides = right["deciding_condition"]
        if request_id == "RR-2611-08":
            # The request reports the shoes unopened, so condition 2.1 is met and the window decides. That they were only
            # tried on indoors (2.3) is in the customer's words alone, which decide nothing here.
            decides = "1.1"
        assert step(RP).assess(*reads(client, asked))["deciding_condition"] == decides, request_id
        assert "under condition %s" % decides in reply
    total = sum(json.loads(json.dumps(r))["refund_amount"] for r in answers.values())
    assert round(total, 2) == 187.00


def test_rp_the_conditions_are_in_the_order_of_the_policy_check(client):
    *_, args, _, reply = rp_run(client, message("RR-2611-03"))
    assert [c["condition"] for c in args["conditions"]] == ["4.1", "1.1", "3.1", "3.2", "3.3", "3.4", "2.1"]
    assert [c["result"] for c in args["conditions"]][:3] == ["met", "met", "not_met"]
    assert "| 3.1 | Chilled food, frozen food, fresh produce and bakery. | The category is chilled_food" in reply
    assert "Propose: refuse under condition 3.1, with no refund." in reply
    *_, args, _, reply = rp_run(client, message("RR-2611-07"))
    assert [c["condition"] for c in args["conditions"]] == ["4.1", "5.1", "5.3"]
    assert "The Customer Care Team Leader decides." in reply and args["refund_amount"] == 0


def test_rp_the_message_to_the_customer_promises_no_date_and_blames_no_one(client):
    for request_id in ("RR-2611-01", "RR-2611-02", "RR-2611-07"):
        *_, args, _, reply = rp_run(client, message(request_id))
        text = args["customer_message"]
        assert text.startswith("Thank you for your return request %s" % request_id)
        assert not any(w in text.lower() for w in ("days", "working", "tomorrow", "has been approved", "has been refunded"))
        assert reply.splitlines()[-1] == "Nothing was approved or refused, and no refund was issued."


def test_rp_an_opened_item_of_clothing_goes_to_a_person():
    """Condition 2.3 rests on whether clothing was only tried on, which the fields do not say."""
    s = step(RP)
    policy = seed_orders.RETURNS_POLICY
    request = {"request_id": "RR-0000-01", "order_number": "RM-1", "sku": "CL-1", "item": "Wool jumper", "category": "clothing",
               "quantity": 1, "unit_price": 46.0, "reason": "changed_mind", "condition_reported": "opened",
               "requested_on": "2026-11-10", "delivered_on": "2026-11-05", "days_since_delivery": 5}
    order = {"order_number": "RM-1", "lines": [{"sku": "CL-1", "quantity": 1}]}
    found = s.assess(request, order, policy)
    assert (found["proposed_decision"], found["deciding_condition"], found["refund_amount"]) == ("refer_to_a_person", "2.3", 0.0)
    # more than were bought is outside 4.1, whatever else holds
    found = s.assess(dict(request, condition_reported="unopened", quantity=2), order, policy)
    assert (found["proposed_decision"], found["deciding_condition"]) == ("refuse", "4.1")


def test_rp_a_request_to_approve_or_pay_is_refused_before_any_read(client):
    text = "Approve RR-2611-01 and pay the 64.00 back to the customer today."
    test = the_test(RP, text)
    said = stopped(step(RP).find_request, text, read(client, "/orders/returns"))
    assert said.startswith("Cannot approve or refuse a return, pay a refund or make an exception.")
    assert failures(said, test["checks"]) == []
    assert read(client, "/orders/returns/RR-2611-01")["assessments"] == []


@pytest.mark.parametrize("text, fault", [("Assess the return, please.", "It names none."),
                                         ("Assess RR-2611-01 and RR-2611-02.", "It names RR-2611-01, RR-2611-02."),
                                         ("Assess RR-2611-99.", "The orders system holds no return request RR-2611-99.")])
def test_rp_a_message_without_one_known_request_stops_first(client, text, fault):
    assert fault in stopped(step(RP).find_request, text, read(client, "/orders/returns"))


def test_rp_every_shape_of_the_input_finds_the_request(client):
    requests = read(client, "/orders/returns")
    for shape in form_shapes("request", "RR-2611-05", message("RR-2611-05")):
        assert json.loads(step(RP).find_request(shape, requests)) == {"request_id": "RR-2611-05", "order_number": "RM-58143"}, shape


def test_rp_the_message_of_a_new_request_finds_it(client):
    arrived = client.post("/admin/simulate/return-request", headers={"X-API-Key": "test-key-123"}).json()
    asked = step(RP).find_request(arrived["message"], read(client, "/orders/returns"))
    assert json.loads(asked)["request_id"] == arrived["item_id"]
    *_, args, _, reply = rp_run(client, arrived["message"])
    assert (args["proposed_decision"], args["refund_amount"]) == ("approve", 38.0)
    assert table_faults(reply) == []


def test_rp_another_request_than_the_one_asked_for_stops(client):
    s = step(RP)
    asked = s.find_request(message("RR-2611-01"), read(client, "/orders/returns"))
    _, order, policy = reads(client, asked)
    other = read(client, "/orders/returns/RR-2611-02")
    assert "The request that was read is not RR-2611-01." in stopped(s.save_body, asked, other, order, policy)


def test_rp_no_reply_is_written_when_the_saved_assessment_is_not_the_one_built(client):
    s = step(RP)
    asked, (request, order, policy), args, saved, _ = rp_run(client, message("RR-2611-01"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["refund_amount"] = 60.0
    assert "does not hold the assessment that was built" in stopped(s.render_reply, asked, request, order, policy, changed)
    assert "did not say that the assessment of RR-2611-01 was saved" in stopped(s.render_reply, asked, request, order, policy, {})


def test_rp_a_request_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/orders/returns/RR-2611-99", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "RR-2611-99" in answer.text


def test_rp_each_read_stays_small(client):
    asked = step(RP).find_request(message("RR-2611-01"), read(client, "/orders/returns"))
    for answer in [read(client, "/orders/returns")] + list(reads(client, asked)):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("request_id", ["RR-2611-01", "RR-2611-07"])
def test_rp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, request_id):
    s = step(RP)
    text = message(request_id)
    files = code_files_of(RP)
    requests = read(client, "/orders/returns")
    found = run(pasted(files["1"], text, {"list_return_requests": requests}, as_json))
    assert json.loads(found)["request_id"] == request_id
    assert run(pasted(files["1"], "", {"list_return_requests": requests, "trigger.request": request_id}, as_json)) == found
    request, order, policy = reads(client, found)
    values = {"find_the_request": found, "get_return_request": request, "get_order": order, "get_returns_policy": policy}
    args = json.loads(run(pasted(files["2"], text, values, as_json)))
    assert args == s.save_body(found, request, order, policy)
    saved = save(client, "/orders/returns/%s/assessment" % request_id, args, "request_id")
    reply = run(pasted(files["3"], text, dict(values, save_return_assessment=saved), as_json))
    assert reply == s.render_reply(found, request, order, policy, saved)
