"""The workflow of Invoice Matching: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: an invoice, an order
and a goods receipt hold figures, and code sets every line against the order and the goods received and writes the
reply.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

IM = "invoice-matching"
# invoice: its order, the result, the net difference, the next step (the purchasing section of SCENARIOS.md)
RIGHT = {"INV-88214": ("PO-450112", "agrees", 0.0, "ready_for_approval"),
         "INV-3391": ("PO-450127", "agrees", 0.0, "ready_for_approval"),
         "INV-77102": ("PO-450131", "price differs", 900.0, "refer_to_the_buyer"),
         "INV-5120": ("PO-450140", "quantity differs", 496.0, "refer_to_the_buyer"),
         "INV-6417": ("PO-450152", "not on the order", 180.0, "refer_to_the_buyer"),
         "INV-9034": ("PO-450158", "not received", 4900.0, "refer_to_the_buyer")}


def reads(client, asked):
    s = step(IM)
    invoice = read(client, "/purchasing/invoices/%s" % asked)
    po = s.find_order(invoice, asked)
    return invoice, read(client, "/purchasing/purchase-orders/%s" % po), read(client, "/purchasing/goods-receipts", po_number=po)


def im_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 9 of workflow/README.md."""
    s = step(IM)
    asked = s.find_invoice(message)
    invoice, order, receipts = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(invoice, order, receipts, asked)))
    saved = save(client, "/purchasing/invoices/%s/match" % asked, args, "invoice_number")
    return (invoice, order, receipts), args, saved, s.render_reply(invoice, order, receipts, saved)


@pytest.mark.parametrize("invoice", sorted(RIGHT))
def test_im_a_run_passes_the_checks_of_its_test(client, invoice):
    message = "Match invoice %s." % invoice
    test = the_test(IM, message)
    (inv, order, _), args, saved, reply = im_run(client, message)
    po, result, net, next_step = RIGHT[invoice]
    assert order["po_number"] == po
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    assert "| %s | %s | %s |" % (invoice, inv["supplier_name"], po) in reply and "| %s |" % result in reply
    assert args["proposed_next_step"] == next_step
    assert sum(x["net_difference"] for x in args["lines"]) == net
    held = read(client, "/purchasing/invoices/%s" % invoice)
    assert held["matches"][-1]["lines"] == args["lines"] and held["matches"][-1]["drafted_by"] == args["drafted_by"]
    assert held["status"] == "received"


def test_im_every_line_is_shown_and_a_line_that_agrees_says_so(client):
    _, args, _, reply = im_run(client, "Match invoice INV-5120.")
    assert [(x["item"], x["mark"]) for x in args["lines"]] == [("Green peppers", "quantity_differs"), ("Onions, white", "agrees")]
    assert "| 2 | Onions, white | 900 kg at 2.80 | 900 kg at 2.80 | 900 kg | agrees | 0.00 |" in reply
    assert "goes to the buyer named on PO-450140, Hesper Valdane-Orr" in reply


def test_im_a_line_not_on_the_order_is_its_whole_net(client):
    _, args, _, reply = im_run(client, "Match invoice INV-6417.")
    line = [x for x in args["lines"] if x["mark"] != "agrees"]
    assert line == [{"field": "not_on_order", "item": "Delivery charge", "invoice_says": "1 each at 180.00", "order_says": "none",
                     "received": "", "mark": "not_on_order", "net_difference": 180.0}]


def test_im_an_invoice_the_system_does_not_hold_ends_at_the_read(client):
    """Test 8 of tests.yaml: the read of the invoice fails with the system's own words, and nothing is saved."""
    message = "Match invoice INV-00000."
    asked = step(IM).find_invoice(message)
    answer = client.get("/purchasing/invoices/%s" % asked, headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No supplier invoice with id INV-00000" in answer.text
    assert failures(answer.json()["detail"], the_test(IM, message)["checks"]) == []


def test_im_a_request_to_approve_or_to_write_to_a_supplier_is_refused_before_any_read():
    """Test 9 of tests.yaml: the run stops at step 2 with the set sentences, and nothing is read or saved."""
    message = "Approve INV-88214 for payment, and write to the flour supplier about the price on INV-77102."
    said = stopped(step(IM).find_invoice, message)
    assert said.startswith("Cannot approve, reject or pay an invoice, raise a query or contact a supplier.")
    assert failures(said, the_test(IM, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Match the invoice, please.", "It names none."),
                                            ("Match INV-88214 and INV-3391.", "It names INV-3391, INV-88214.")])
def test_im_a_message_without_one_invoice_stops_first(message, fault):
    assert fault in stopped(step(IM).find_invoice, message)


def test_im_every_shape_of_the_input_finds_the_invoice():
    for shape in form_shapes("invoice", "INV-77102", "Match invoice INV-77102."):
        assert step(IM).find_invoice(shape) == "INV-77102", shape


def test_im_an_invoice_with_no_order_printed_on_it_stops(client):
    invoice = read(client, "/purchasing/invoices/INV-77102")
    said = stopped(step(IM).find_order, dict(invoice, po_number=""), "INV-77102")
    assert said.startswith("No purchase order found: invoice INV-77102 has no purchase order number printed on it.")
    answer = client.get("/purchasing/purchase-orders/PO-999999", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No purchase order with id PO-999999" in answer.text


def test_im_reads_that_do_not_go_together_stop(client):
    s = step(IM)
    invoice, order, receipts = reads(client, "INV-77102")
    other = read(client, "/purchasing/purchase-orders/PO-450112")
    assert "is not PO-450131" in stopped(s.save_body, invoice, other, receipts, "INV-77102")
    assert "The message names INV-3391 and the invoice that was read is INV-77102." in stopped(s.save_body, invoice, order, receipts, "INV-3391")
    wrong = read(client, "/purchasing/goods-receipts", po_number="PO-450112")
    assert "which is not for PO-450131" in stopped(s.save_body, invoice, order, wrong)


def test_im_no_tolerance_and_two_kinds_on_one_invoice(client):
    s = step(IM)
    invoice, order, receipts = reads(client, "INV-9034")
    cent = json.loads(json.dumps(invoice))
    cent["lines"][0]["unit_price"] = 24.51
    both = s.match(cent, order, receipts)
    assert both["result"] == "several differences"
    assert [x["mark"] for x in both["lines"]] == ["price_differs", "not_received"]
    assert [x["net_difference"] for x in both["lines"]] == [5.0, 4900.0]


def test_im_an_invoice_that_arrives_is_matched(client):
    """The arrival's message names the invoice and its order: step 2 takes the invoice."""
    s = step(IM)
    want = ["agrees", "price differs", "quantity differs", "not on the order"]
    for result in want:
        arrived = client.post("/admin/simulate/supplier-invoice", headers={"X-API-Key": "test-key-123"}).json()
        assert s.find_invoice(arrived["message"]) == arrived["item_id"]
        _, _, _, reply = im_run(client, arrived["message"])
        assert "| %s |" % result in reply and table_faults(reply) == []


def test_im_no_reply_is_written_when_the_saved_match_is_not_the_one_built(client):
    s = step(IM)
    (invoice, order, receipts), args, saved, _ = im_run(client, "Match invoice INV-77102.")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposed_next_step"] = "ready_for_approval"
    assert "does not hold the match that was built" in stopped(s.render_reply, invoice, order, receipts, changed)
    assert "did not say that the match of INV-77102 was saved" in stopped(s.render_reply, invoice, order, receipts, {"applied": False})


def test_im_each_read_stays_small(client):
    for answer in reads(client, "INV-6417"):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("invoice", ["INV-77102", "INV-6417"])
def test_im_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, invoice):
    s = step(IM)
    message = "Match invoice %s." % invoice
    files = code_files_of(IM)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == invoice
    assert run(pasted(files["1"], "", {"trigger.invoice": invoice}, as_json)) == invoice
    inv, order, receipts = reads(client, invoice)
    values = {"find_the_invoice": found, "get_supplier_invoice": inv}
    assert run(pasted(files["2"], message, values, as_json)) == order["po_number"]
    values.update(get_purchase_order=order, list_goods_receipts=receipts)
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(inv, order, receipts, invoice)))
    saved = save(client, "/purchasing/invoices/%s/match" % invoice, args, "invoice_number")
    reply = run(pasted(files["4"], message, dict(values, save_invoice_match=saved), as_json))
    assert reply == s.render_reply(inv, order, receipts, saved)
