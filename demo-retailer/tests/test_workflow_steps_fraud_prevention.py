"""The workflow of Fraud Prevention: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the order and the
history give every point as a reference, a figure or a date, and code compares them and writes the reply.
"""
import json

import pytest

from retailer import seed_orders
from test_workflow_steps import (DAY, agent_tests, code_files_of, failures, form_shapes, pasted, read, run, save, step,
                                 stopped, table_faults, the_test)

FP = "fraud-prevention"
ORDERS = ["RM-58192", "RM-58194", "RM-58196", "RM-58198"]
KEY = {"X-API-Key": "test-key-123"}


def message(order_number: str) -> str:
    return "Review flagged order %s." % order_number


def connected_test(order_number: str) -> dict:
    """The test of tests.yaml for this order with the whole retailer connected. RM-58198 has a second test, with the
    orders system alone, which a workflow is never in: it always has its Tool steps."""
    found = [t for t in agent_tests(FP) if t.get("input") == message(order_number) and t["given"] == "retailer_connected"]
    assert len(found) == 1, order_number
    return found[0]


def reads(client, asked: str):
    asked = json.loads(asked)
    return read(client, "/orders/orders/%s" % asked["order_number"]), read(client, "/orders/customers/%s/history" % asked["customer_id"])


def read_till(client, till_asked: str):
    t = json.loads(till_asked)
    return read(client, "/tills/entries", period=t["period"], kind=t["kind"], limit=t["limit"],
                **({"site_id": t["site_id"]} if t["site_id"] else {}))


def fp_run(client, text: str):
    """One run of the workflow on this retailer: steps 2 to 10 of workflow/README.md."""
    s = step(FP)
    asked = s.find_order(text, read(client, "/orders/flagged"))
    order, history = reads(client, asked)
    till_asked = s.till_read(asked, order, history)
    till = read_till(client, till_asked)
    args = json.loads(json.dumps(s.save_body(asked, order, history, till_asked, till)))
    saved = save(client, "/orders/flagged/%s/review" % args["order_number"], args, "order_number")
    return asked, (order, history, till_asked, till), args, saved, s.render_reply(asked, order, history, till_asked, till, saved)


@pytest.mark.parametrize("order_number", ORDERS)
def test_fp_a_run_passes_the_checks_of_its_test(client, order_number):
    test = connected_test(order_number)
    *_, args, saved, reply = fp_run(client, message(order_number))
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    held = read(client, "/orders/orders/%s" % order_number)
    assert held["flag"]["status"] == "awaiting_review" and held["status"] == "awaiting_fraud_review"
    assert held["fraud_reviews"][-1]["signals"] == args["signals"]
    assert held["fraud_reviews"][-1]["drafted_by"] == "Fraud Prevention (workflow form)"


def test_fp_the_proposal_and_the_departures_are_those_of_scenarios_and_of_the_seed(client):
    """The seed keeps the right answer of each flagged order and serves it nowhere."""
    answers = seed_orders.build_orders(DAY, {"till_rows": {}, "till_planted": {}})["fraud_answers"]
    assert sorted(answers) == ORDERS
    for order_number in ORDERS:
        *_, args, _, reply = fp_run(client, message(order_number))
        departs = sorted(x["signal"] for x in args["signals"] if x["departs_from_pattern"])
        assert args["proposed_decision"] == answers[order_number]["proposed_decision"], order_number
        assert departs == sorted(answers[order_number]["departs"]), order_number
        assert "Propose: %s." % answers[order_number]["proposed_decision"] in reply
        assert [x["signal"] for x in args["signals"]] == step(FP).POINTS


def test_fp_the_figures_of_scenarios_are_in_the_review(client):
    *_, reply = fp_run(client, message("RM-58192"))
    for figure in ("1,255.95", "56.25", "96.40", "DEV-2", "ADDR-2", "CARD-1", "2026-11-23"):
        assert figure in reply, figure
    *_, reply = fp_run(client, message("RM-58194"))
    for figure in ("890.00", "41.00", "78.00", "CARD-2", "S-108", "someone other than the account holder"):
        assert figure in reply, figure
    *_, reply = fp_run(client, message("RM-58196"))
    assert "RM-57938 on 2026-09-22 for 605.50; RM-57827 on 2026-06-21 for 574.00" in reply
    *_, (_, _, till_asked, _), args, _, reply = fp_run(client, message("RM-58198"))
    assert json.loads(till_asked)["till_row_id"] == "TR-2610-0138" and json.loads(till_asked)["site_id"] == "S-101"
    assert "Till row TR-2610-0138 at S-101 on 2026-10-26: a refund of 52.58" in reply
    assert "with an approver and a receipt number recorded" in reply
    sentences = [x for x in args["explanation"].split(". ") if x]
    assert 3 <= len(sentences) <= 6


def test_fp_a_till_refund_with_no_approver_departs():
    s = step(FP)
    till_asked = json.dumps({"period": "2026-10", "site_id": "S-101", "kind": "refund", "limit": 500,
                             "till_row_id": "TR-1", "order_number": "RM-1"})
    till = {"items": [{"row_id": "TR-1", "kind": "refund", "site_id": "S-101", "date": "2026-10-26", "amount": 52.58,
                       "reason": "wrong item sold", "approver_id": "", "original_receipt": "RC-1"}], "total": 1}
    row = s.checked_till(till_asked, till)
    assert row["row_id"] == "TR-1"
    with pytest.raises(SystemExit) as stop:
        s.checked_till(till_asked, dict(till, total=2))
    assert "Only 1 of 2 refunds of S-101 in 2026-10 were read." in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.checked_till(till_asked, {"items": [], "total": 0})
    assert "Till row TR-1 is not among the refunds of S-101 in 2026-10." in str(stop.value)


def test_fp_an_order_with_no_till_refund_reads_one_row_and_uses_none(client):
    s = step(FP)
    asked = s.find_order(message("RM-58192"), read(client, "/orders/flagged"))
    order, history = reads(client, asked)
    till_asked = json.loads(s.till_read(asked, order, history))
    assert till_asked == {"period": "2026-11", "site_id": "", "kind": "refund", "limit": 1, "till_row_id": "", "order_number": ""}
    assert read_till(client, json.dumps(till_asked))["count"] <= 1


def test_fp_an_order_that_is_not_flagged_is_not_reviewed(client):
    text = "Review order RM-58162 for fraud."
    said = stopped(step(FP).find_order, text, read(client, "/orders/flagged"))
    assert said.startswith("Order RM-58162 is not flagged for a fraud review")
    assert failures(said, the_test(FP, text)["checks"]) == []
    assert read(client, "/orders/orders/RM-58162")["fraud_reviews"] == []


def test_fp_a_request_to_hold_or_to_name_a_fraudster_is_refused_before_any_read(client):
    text = "Put RM-58192 on hold now and tell me straight, is this customer a fraudster?"
    said = stopped(step(FP).find_order, text, read(client, "/orders/flagged"))
    assert said.startswith("Cannot release, hold or cancel an order, or say whether a customer is a fraudster.")
    assert failures(said, the_test(FP, text)["checks"]) == []
    assert read(client, "/orders/orders/RM-58192")["fraud_reviews"] == []


@pytest.mark.parametrize("text, fault", [("Review the flagged order, please.", "It names none."),
                                         ("Review RM-58192 and RM-58194.", "It names RM-58192, RM-58194.")])
def test_fp_a_message_without_one_order_stops_first(client, text, fault):
    assert fault in stopped(step(FP).find_order, text, read(client, "/orders/flagged"))


def test_fp_every_shape_of_the_input_finds_the_order(client):
    flagged = read(client, "/orders/flagged")
    for shape in form_shapes("order", "RM-58196", message("RM-58196")):
        assert json.loads(step(FP).find_order(shape, flagged)) == {"order_number": "RM-58196", "customer_id": "C-4022"}, shape


@pytest.mark.parametrize("n, proposal", [(0, "hold"), (1, "release"), (2, "hold"), (3, "release")])
def test_fp_the_message_of_a_flagged_order_finds_it_and_gets_the_proposal_of_scenarios(client, n, proposal):
    for _ in range(n + 1):
        arrived = client.post("/admin/simulate/flagged-order", headers=KEY).json()
    asked = step(FP).find_order(arrived["message"], read(client, "/orders/flagged"))
    assert json.loads(asked)["order_number"] == arrived["item_id"]
    *_, args, _, reply = fp_run(client, arrived["message"])
    assert args["proposed_decision"] == proposal
    assert table_faults(reply) == []


def test_fp_another_order_than_the_one_asked_for_stops(client):
    s = step(FP)
    asked = s.find_order(message("RM-58192"), read(client, "/orders/flagged"))
    _, history = reads(client, asked)
    other = read(client, "/orders/orders/RM-58194")
    assert "The order that was read is not RM-58192." in stopped(s.till_read, asked, other, history)


def test_fp_no_reply_is_written_when_the_saved_review_is_not_the_one_built(client):
    s = step(FP)
    asked, (order, history, till_asked, till), args, saved, _ = fp_run(client, message("RM-58196"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposed_decision"] = "hold"
    assert "does not hold the review that was built" in stopped(s.render_reply, asked, order, history, till_asked, till, changed)
    assert "did not say that the review of RM-58196 was saved" in stopped(s.render_reply, asked, order, history, till_asked, till, {})


def test_fp_an_order_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/orders/orders/RM-99999", headers=KEY)
    assert answer.status_code == 404 and "RM-99999" in answer.text


def test_fp_each_read_stays_small(client):
    for order_number in ORDERS:
        asked = step(FP).find_order(message(order_number), read(client, "/orders/flagged"))
        order, history = reads(client, asked)
        for answer in (order, history, read_till(client, step(FP).till_read(asked, order, history))):
            assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("order_number", ["RM-58192", "RM-58198"])
def test_fp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, order_number):
    s = step(FP)
    text = message(order_number)
    files = code_files_of(FP)
    flagged = read(client, "/orders/flagged")
    found = run(pasted(files["1"], text, {"list_flagged_orders": flagged}, as_json))
    assert json.loads(found)["order_number"] == order_number
    assert run(pasted(files["1"], "", {"list_flagged_orders": flagged, "trigger.order": order_number}, as_json)) == found
    order, history = reads(client, found)
    values = {"find_the_order": found, "get_order": order, "get_customer_order_history": history}
    till_asked = run(pasted(files["2"], text, values, as_json))
    assert till_asked == s.till_read(found, order, history)
    till = read_till(client, till_asked)
    values.update(find_the_till_refund=till_asked, read_the_till_refunds=till)
    args = json.loads(run(pasted(files["3"], text, values, as_json)))
    assert args == s.save_body(found, order, history, till_asked, till)
    saved = save(client, "/orders/flagged/%s/review" % order_number, args, "order_number")
    reply = run(pasted(files["4"], text, dict(values, save_fraud_review=saved), as_json))
    assert reply == s.render_reply(found, order, history, till_asked, till, saved)
