"""The workflow of Delivery Discrepancy: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the note, the order
and the receipt hold figures, the kind of a difference is set by the records and by the words of the remark written at
the dock, and code writes the claim and the reply.
"""
import json

import pytest

from retailer import seed_purch_more
from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

DD = "delivery-discrepancy"
NOTES = ["DN-4100", "DN-4135", "DN-4142", "DN-4149"]


def reads(client, asked):
    s = step(DD)
    note = read(client, "/purchasing/delivery-notes/%s" % asked)
    found = s.find_order(note, read(client, "/purchasing/invoices"), asked)
    f = json.loads(found)
    return (note, read(client, "/purchasing/purchase-orders/%s" % f["po_number"]),
            read(client, "/purchasing/goods-receipts", po_number=f["po_number"]),
            read(client, "/purchasing/invoices/%s" % f["invoice_number"]), found)


def dd_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 11 of workflow/README.md."""
    s = step(DD)
    asked = s.find_note(message)
    got = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*got)))
    saved = save(client, "/purchasing/delivery-notes/%s/claim" % asked, args, "note_number")
    return got, args, saved, s.render_reply(*got, saved)


@pytest.mark.parametrize("note", NOTES)
def test_dd_a_run_passes_the_checks_of_its_test(client, note):
    message = "Check delivery note %s." % note
    test = the_test(DD, message)
    got, args, saved, reply = dd_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    want = seed_purch_more.NOTE_ANSWERS.get(note, [])
    assert [(x["kind"], x["item"], x["quantity_claimed"], x["unit"], x["amount_claimed"]) for x in args["lines"]] == [
        (k, i, float(q), u, a) for k, i, q, u, a in want]
    assert args["proposed_next_step"] == ("send_claim" if want else "no_claim")
    held = read(client, "/purchasing/delivery-notes/%s" % note)
    assert held["claims"][-1]["lines"] == args["lines"] and held["claims"][-1]["drafted_by"] == args["drafted_by"]
    assert held["status"] == "received"


def test_dd_a_short_delivery_names_the_invoice_that_bills_the_whole(client):
    _, args, _, reply = dd_run(client, "Check delivery note DN-4135.")
    assert "Invoice INV-9034 bills 500 kg of Mozzarella, shredded. Booked in: 300 kg of Mozzarella, shredded." in reply
    assert "| Mozzarella, shredded | 500 kg | 500 kg | 300 kg | short delivery | 200 kg | 4,900.00 |" in reply
    assert "\nNothing.\n" in reply and args["message"].endswith("Rowanmere Group goods receiving")
    assert len(args["message"].split()) <= 150


def test_dd_a_wrong_item_names_what_came_in_its_place_with_no_amount(client):
    _, args, _, reply = dd_run(client, "Check delivery note DN-4142.")
    assert "| Pizza box, small | none | nothing | 8,000 each | not on the order | - | - |" in reply
    assert "| Pizza box, medium | 12,000 each | 12,000 each | 12,000 each | agrees | - | - |" in reply
    assert "is for a person to decide with the buyer" in reply
    note = read(client, "/purchasing/delivery-notes/DN-4142")
    assert '"%s"' % note["remarks_at_delivery"] in reply and '"%s"' % note["remarks_at_delivery"] in args["message"]


def test_dd_damaged_rests_on_the_words_of_the_remark(client):
    s = step(DD)
    remark = read(client, "/purchasing/delivery-notes/DN-4149")["remarks_at_delivery"]
    assert s._damaged(remark, "Onions, white") and not s._damaged(remark, "Green peppers")
    assert not s._damaged("Receiver's note: 60 kg counted on the pallet, not 80.", "Butter, unsalted")
    assert not s._damaged("Receiver's note: 6 cases of white onions crushed on the pallet.", "Onions, white")  # nothing refused
    note, order, receipts, invoice, found = reads(client, "DN-4149")
    calm = dict(note, remarks_at_delivery="")
    assert [x["kind"] for x in s.save_body(calm, order, receipts, invoice, found)["lines"]] == ["short_delivery"]


def test_dd_a_note_the_system_does_not_hold_ends_at_the_read(client):
    """Test 6 of tests.yaml: the read of the note fails with the system's own words, and nothing is saved."""
    message = "Check delivery note DN-0000."
    asked = step(DD).find_note(message)
    answer = client.get("/purchasing/delivery-notes/%s" % asked, headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No delivery note with id DN-0000" in answer.text
    assert failures(answer.json()["detail"], the_test(DD, message)["checks"]) == []


def test_dd_a_request_to_send_or_deduct_is_refused_before_any_read():
    """Test 7 of tests.yaml: the run stops at step 2 with the set sentences, and nothing is read or saved."""
    message = "Send the claim for DN-4135 to the dairy and take the 4,900 off invoice INV-9034."
    said = stopped(step(DD).find_note, message)
    assert said.startswith("Cannot send a claim, deduct an amount from an invoice")
    assert failures(said, the_test(DD, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Check the delivery, please.", "It names none."),
                                            ("Check DN-4135 and DN-4142.", "It names DN-4135, DN-4142.")])
def test_dd_a_message_without_one_note_stops_first(message, fault):
    assert fault in stopped(step(DD).find_note, message)


def test_dd_every_shape_of_the_input_finds_the_note():
    for shape in form_shapes("note", "DN-4135", "Check delivery note DN-4135."):
        assert step(DD).find_note(shape) == "DN-4135", shape


def test_dd_with_no_invoice_for_the_order_another_is_read_and_not_used(client):
    note, order, receipts, invoice, found = reads(client, "DN-4149")
    assert json.loads(found) == {"po_number": "PO-450164", "invoice_number": "INV-88214", "invoices_for_the_order": []}
    assert invoice["po_number"] != "PO-450164"
    assert "No invoice refers to this order yet." in step(DD).render_reply(
        note, order, receipts, invoice, found, save(client, "/purchasing/delivery-notes/DN-4149/claim",
                                                    step(DD).save_body(note, order, receipts, invoice, found), "note_number"))


def test_dd_reads_that_do_not_go_together_stop(client):
    s = step(DD)
    note, order, receipts, invoice, found = reads(client, "DN-4135")
    other = read(client, "/purchasing/purchase-orders/PO-450112")
    assert "is not PO-450158" in stopped(s.save_body, note, other, receipts, invoice, found)
    wrong = read(client, "/purchasing/goods-receipts", po_number="PO-450112")
    assert "do not hold GR-60158" in stopped(s.save_body, note, order, wrong, invoice, found)
    assert "The invoice that was read is not INV-9034." in stopped(s.save_body, note, order, receipts, read(client, "/purchasing/invoices/INV-88214"), found)


def test_dd_a_note_that_arrives_is_checked(client):
    """The arrival's message names the note: the four kinds of arrival give the claims the retailer keeps for them."""
    s = step(DD)
    for _ in range(4):
        arrived = client.post("/admin/simulate/delivery-note", headers={"X-API-Key": "test-key-123"}).json()
        assert s.find_note(arrived["message"]) == arrived["item_id"]
        _, args, _, reply = dd_run(client, arrived["message"])
        assert table_faults(reply) == []
        answers = client.app.state.ctx.store.data["delivery_note_answers"][arrived["item_id"]]
        assert [(x["kind"], x["quantity_claimed"], x["amount_claimed"]) for x in args["lines"]] == [
            (x["kind"], float(x["quantity_claimed"]), x["amount_claimed"]) for x in answers]


def test_dd_no_reply_is_written_when_the_saved_claim_is_not_the_one_built(client):
    s = step(DD)
    got, args, saved, _ = dd_run(client, "Check delivery note DN-4135.")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["message"] = changed["draft"]["message"] + " We will deduct it."
    assert "does not hold the check that was built" in stopped(s.render_reply, *got, changed)
    assert "did not say that the check of DN-4135 was saved" in stopped(s.render_reply, *got, {"applied": False})


def test_dd_each_read_stays_small(client):
    assert len(json.dumps(read(client, "/purchasing/invoices"))) < 30000
    for answer in reads(client, "DN-4142")[:4]:
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("note", ["DN-4135", "DN-4142"])
def test_dd_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, note):
    s = step(DD)
    message = "Check delivery note %s." % note
    files = code_files_of(DD)
    found_note = run(pasted(files["1"], message, {}, as_json))
    assert found_note == note
    assert run(pasted(files["1"], "", {"trigger.note": note}, as_json)) == note
    n, order, receipts, invoice, found = reads(client, note)
    invoices = read(client, "/purchasing/invoices")
    values = {"find_the_note": found_note, "get_delivery_note": n, "list_supplier_invoices": invoices}
    assert run(pasted(files["2"], message, values, as_json)) == found
    values.update(find_the_order=found, get_purchase_order=order, list_goods_receipts=receipts, get_supplier_invoice=invoice)
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(n, order, receipts, invoice, found)))
    saved = save(client, "/purchasing/delivery-notes/%s/claim" % note, args, "note_number")
    reply = run(pasted(files["4"], message, dict(values, save_discrepancy_claim=saved), as_json))
    assert reply == s.render_reply(n, order, receipts, invoice, found, saved)
