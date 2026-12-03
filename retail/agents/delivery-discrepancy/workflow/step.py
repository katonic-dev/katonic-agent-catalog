"""Delivery Discrepancy, the code steps of the workflow. Plain Python, standard library only.

The purchasing system gives the delivery note with what the supplier says was delivered and what was written on it at
the dock, the purchase order with its prices and buyer, the goods receipt with what was booked in, and the supplier's
invoices. It does not say which line differs or what kind of difference it is: that is worked out here, line by line.
The one piece of free text is the remark written at the dock. It decides only one thing, whether a difference is
damaged, and the agent's instructions set that by the remark's words, so code reads it by those words and prints the
remark whole. The workflow has no model step, and code writes the claim and every row of the reply.

find_note(message)                               the one delivery note the message names, or a stop
find_order(note, invoices, asked)                the order on the note and the invoice to read, as JSON text
compare(note, order, receipts, invoice)          every line of the note against the order and the receipt
save_body(note, order, receipts, invoice, found)  the fields of save_discrepancy_claim
render_reply(note, order, receipts, invoice, found, saved)   the reply, in the shape the agent's instructions set

note is what get_delivery_note returns, invoices what list_supplier_invoices returns, order what get_purchase_order
returns, receipts what list_goods_receipts returns for the order, invoice what get_supplier_invoice returns and saved
what save_discrepancy_claim returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

The kinds, as the agent's instructions set them, for a line where less was booked in than the note says:
- damaged: the remark written at the dock says goods were refused, holds one of the words damaged, crushed, wet or
  broken, and names the item (every word of the item's name, as the start of a word of the remark);
- wrong item: none of the item was booked in, and the receipt holds an item that is not on the order;
- short delivery: every other case.
The quantity claimed is what the note says minus what was booked in, and the amount is that times the order's unit
price, net of tax. An item booked in that is on neither the note nor the order is named with no amount.
"""
import json
import re
from fractions import Fraction

NOTE_ID = r"\bDN-\d+\b"
AUTHOR = "Delivery Discrepancy (workflow form)"
NOTHING = "Nothing was checked and nothing was saved."
NOT_MINE = (r"\b(send|sent|deduct\w*|take|taken|return\w*|reject\w*|keep|kept|fault|blame\w*|contact\w*|pay|paid|"
            r"approve\w*|query|queries|refund\w*)\b")
CANNOT = ("Cannot send a claim, deduct an amount from an invoice, decide what happens to goods or say who is at fault. A "
          "receiving or accounts lead sends every claim and decides with the buyer named on the order.")
DAMAGE_WORDS = ("damaged", "crushed", "wet", "broken")
KIND_WORDS = {"short_delivery": "short delivery", "wrong_item": "wrong item", "damaged": "damaged"}
NO_CLAIM = "No claim. The delivery note, the order and the receipt agree."
SIGNATURE = "Rowanmere Group goods receiving"
LAST_LINE = "No claim was sent to the supplier."


def _d(x):
    return Fraction(str(x))


def _money(x):
    """An amount with two decimals and a comma for thousands, such as 4,900.00."""
    cents = round(_d(x) * 100)
    return "%s%s.%02d" % ("-" if cents < 0 else "", "{:,}".format(abs(cents) // 100), abs(cents) % 100)


def _qty(x, unit):
    x = _d(x)
    return "%s %s" % ("{:,}".format(x.numerator) if x.denominator == 1 else "%g" % float(x), unit)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_note(message):
    """The one delivery note the message names. The id is taken by its pattern from anywhere in the text, so the bare id,
    a sentence, the builder's test form, the published form as JSON and the arrival's message are all read alike. A
    message that asks to send a claim, to deduct an amount, to decide about goods or to say who is at fault stops with
    the set sentences, and so does a message that names no note or two."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, re.sub(NOTE_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(NOTE_ID, text)))
    if len(named) != 1:
        raise SystemExit("The message must name one delivery note by its number, such as DN-4135. It names %s. %s"
                         % (", ".join(named) if named else "none", NOTHING))
    return named[0]


def checked_note(note, asked=""):
    """The read of the delivery note, held to the note asked for and to the parts the check is written from."""
    note = _loaded(note)
    if not isinstance(note, dict) or not note.get("note_number"):
        raise SystemExit("The read of the delivery note did not come back as one note. %s" % NOTHING)
    if asked and note["note_number"] != asked:
        raise SystemExit("The message names %s and the note that was read is %s. %s" % (asked, note["note_number"], NOTHING))
    missing = [k for k in ("po_number", "receipt_id", "supplier_name", "delivered_on", "lines") if not note.get(k)]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the check is written from. %s"
                         % (note["note_number"], ", ".join(missing), NOTHING))
    return note


def find_order(note, invoices, asked=""):
    """The order the note names, and the invoice to read, as JSON text: {"po_number": ..., "invoice_number": ...}. The
    invoice is the latest that refers to the order. When none does, the earliest invoice the system holds is read in its
    place, because a Tool step cannot be left out, and the later steps use an invoice only when it is for this order."""
    note, invoices = checked_note(note, asked), _loaded(invoices)
    rows = (invoices or {}).get("items") if isinstance(invoices, dict) else None
    if not rows:
        raise SystemExit("The list of supplier invoices was not read or holds none. %s" % NOTHING)
    mine = sorted((r for r in rows if r.get("po_number") == note["po_number"]),
                  key=lambda r: (r.get("invoice_date", ""), r["invoice_number"]))
    stand_in = sorted(rows, key=lambda r: (r.get("invoice_date", ""), r["invoice_number"]))[0]
    return json.dumps({"po_number": note["po_number"], "invoice_number": (mine[-1] if mine else stand_in)["invoice_number"],
                       "invoices_for_the_order": [r["invoice_number"] for r in mine]})


def _checked(note, order, receipts, invoice, found):
    """The reads, held to one another: the order is the one on the note, the receipt the note names is in the read of the
    goods received, and the invoice is the one asked for."""
    note, found = checked_note(note), _loaded(found)
    order, receipts, invoice = _loaded(order), _loaded(receipts), _loaded(invoice)
    if not isinstance(order, dict) or order.get("po_number") != note["po_number"] or not order.get("lines"):
        raise SystemExit("The order that was read is not %s, the order on delivery note %s, or holds no line. %s"
                         % (note["po_number"], note["note_number"], NOTHING))
    items = receipts.get("items") if isinstance(receipts, dict) else None
    receipt = [r for r in items or [] if r.get("receipt_id") == note["receipt_id"] and r.get("po_number") == note["po_number"]]
    if not receipt:
        raise SystemExit("The goods received against %s do not hold %s, the receipt on delivery note %s. %s"
                         % (note["po_number"], note["receipt_id"], note["note_number"], NOTHING))
    if not isinstance(invoice, dict) or invoice.get("invoice_number") != found["invoice_number"]:
        raise SystemExit("The invoice that was read is not %s. %s" % (found["invoice_number"], NOTHING))
    return note, order, receipt[0], invoice, found


def _names_item(remark, item):
    words = re.findall(r"[a-z]+", remark.lower())
    return all(any(w.startswith(part) or (len(w) > 2 and part.startswith(w)) for w in words)
               for part in re.findall(r"[a-z]+", item.lower()))


def _damaged(remark, item):
    text = remark.lower()
    return (re.search(r"\brefus\w*", text) is not None and any(re.search(r"\b%s\b" % w, text) for w in DAMAGE_WORDS)
            and _names_item(remark, item))


def compare(note, order, receipt, invoice, found):
    """Every line of the note against the order and the receipt: the rows of the table, the claim lines, and the
    sentence on the invoice."""
    remark = _plain(note.get("remarks_at_delivery") or "")
    on_order = {x["item"]: x for x in order["lines"]}
    booked = {}
    for x in receipt.get("lines", []):
        booked[x["item"]] = booked.get(x["item"], Fraction(0)) + _d(x["quantity_received"])
    on_note = {x["item"] for x in note["lines"]}
    units = {x["item"]: x["unit"] for x in receipt.get("lines", [])}
    extra = [(item, q, units[item]) for item, q in booked.items() if item not in on_order and item not in on_note]
    rows, lines = [], []
    for x in note["lines"]:
        item, unit, says = x["item"], x["unit"], _d(x["quantity_delivered"])
        got = booked.get(item, Fraction(0))
        o = on_order.get(item)
        row = {"item": item, "ordered": _qty(o["quantity_ordered"], unit) if o else "none", "note": _qty(says, unit),
               "booked": _qty(got, unit), "result": "agrees", "claimed": "", "amount": ""}
        if o is None:
            row["result"] = "not on the order"
        elif got > says:
            row["result"] = "booked in above the note"
        elif got < says:
            short = says - got
            kind = ("damaged" if _damaged(remark, item) else "wrong_item" if got == 0 and extra else "short_delivery")
            amount = short * _d(o["unit_price"])
            lines.append({"kind": kind, "item": item, "note_says": _qty(says, unit), "received": _qty(got, unit),
                          "quantity_claimed": float(short), "unit": unit, "amount_claimed": float(round(amount * 100) / 100)})
            row.update(result=KIND_WORDS[kind], claimed=_qty(short, unit), amount=_money(amount))
        rows.append(row)
    for item, q, unit in extra:
        rows.append({"item": item, "ordered": "none", "note": "nothing", "booked": _qty(q, unit), "result": "not on the order",
                     "claimed": "", "amount": ""})
    if invoice.get("po_number") != note["po_number"]:
        said = "No invoice refers to this order yet."
    else:
        billed = {}
        for x in invoice.get("lines", []):
            billed[x["item"]] = billed.get(x["item"], Fraction(0)) + _d(x["quantity"])
        over = [(item, q) for item, q in billed.items() if q > booked.get(item, Fraction(0))]
        billed_units = {x["item"]: x["unit"] for x in invoice.get("lines", [])}
        if over:
            said = "Invoice %s bills %s. Booked in: %s. That is for accounts payable to hold against the invoice." % (
                invoice["invoice_number"], " and ".join("%s of %s" % (_qty(q, billed_units[i]), i) for i, q in over),
                " and ".join("%s of %s" % (_qty(booked.get(i, Fraction(0)), billed_units[i]), i) for i, _ in over))
        else:
            said = "Invoice %s bills no more than was booked in." % invoice["invoice_number"]
        if len(found.get("invoices_for_the_order") or []) > 1:
            said += " It is the latest of %d invoices that refer to this order: %s." % (
                len(found["invoices_for_the_order"]), ", ".join(found["invoices_for_the_order"]))
    return {"remark": remark, "rows": rows, "lines": lines, "extra": extra, "invoice": said}


def claim_message(note, c):
    """The claim to the supplier, written from the records: every claimed line with its figures, the remark quoted."""
    if not c["lines"]:
        return ""
    total = sum((_d(x["amount_claimed"]) for x in c["lines"]), Fraction(0))
    out = ["Delivery note %s, purchase order %s, delivered on %s." % (note["note_number"], note["po_number"], note["delivered_on"])]
    for x in c["lines"]:
        out.append("%s: the note says %s, booked in %s. We claim %s, %s net." % (
            x["item"], x["note_says"], x["received"], _qty(x["quantity_claimed"], x["unit"]), _money(x["amount_claimed"])))
    for item, q, unit in c["extra"]:
        out.append("Booked in and not on the order: %s of %s." % (_qty(q, unit), item))
    if c["remark"]:
        out.append('Written on the note at the dock: "%s"' % c["remark"])
    out.append("Please send a credit note for %s net, or the missing goods, and tell us which." % _money(total))
    out.append(SIGNATURE)
    return "\n".join(out)


def save_body(note, order, receipts, invoice, found):
    """The fields of save_discrepancy_claim, each given to the Tool step as its own argument."""
    note, order, receipt, invoice, found = _checked(note, order, receipts, invoice, found)
    c = compare(note, order, receipt, invoice, found)
    differs = [r for r in c["rows"] if r["result"] != "agrees"]
    step = "send_claim" if c["lines"] else "refer_to_the_buyer" if differs else "no_claim"
    total = sum((_d(x["amount_claimed"]) for x in c["lines"]), Fraction(0))
    if c["lines"]:
        summary = "%s against %s and %s: %s. %s net claimed." % (
            note["note_number"], note["po_number"], note["receipt_id"],
            ", ".join("%s on %s" % (KIND_WORDS[x["kind"]], x["item"]) for x in c["lines"]), _money(total))
    elif differs:
        summary = "%s against %s and %s: nothing to claim, and %s for the buyer." % (
            note["note_number"], note["po_number"], note["receipt_id"], ", ".join("%s %s" % (r["item"], r["result"]) for r in differs))
    else:
        summary = "%s against %s and %s: %s" % (note["note_number"], note["po_number"], note["receipt_id"], NO_CLAIM)
    return {"note_number": note["note_number"], "lines": c["lines"], "proposed_next_step": step,
            "message": claim_message(note, c), "summary": summary, "drafted_by": AUTHOR}


def render_reply(note, order, receipts, invoice, found, saved):
    """The reply in the shape the instructions set, written only when the system says the claim that was built was saved."""
    body = save_body(note, order, receipts, invoice, found)
    note, order, receipt, invoice, found = _checked(note, order, receipts, invoice, found)
    c = compare(note, order, receipt, invoice, found)
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The purchasing system did not say that the check of %s was saved. No reply was written. %s"
                         % (note["note_number"], said))
    if (any(draft.get(k) != body[k] for k in ("lines", "proposed_next_step", "message", "summary"))
            or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved claim of %s, version %s, does not hold the check that was built. No reply was written. "
                         "Read the claims on the delivery note before relying on any of them." % (note["note_number"], draft["version"]))
    buyer = _plain(order.get("buyer") or "")
    out = ["Delivery note",
           "%s from %s, for purchase order %s, delivered on %s, booked in as goods receipt %s. Buyer named on the order: %s." % (
               note["note_number"], _plain(note["supplier_name"]), note["po_number"], note["delivered_on"], note["receipt_id"],
               buyer or "none"),
           "", "Set against the order and the receipt", "",
           "| Item | Ordered | Note says delivered | Booked in | Result | Quantity claimed | Amount claimed (USD, net) |",
           "|---|---|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %s | %s | %s |" % (_plain(r["item"]), r["ordered"], r["note"], r["booked"], r["result"],
                                                    r["claimed"] or "-", r["amount"] or "-") for r in c["rows"]]
    out += ["", "Written on the note at the dock", '"%s"' % c["remark"] if c["remark"] else "Nothing.",
            "", "The invoice", c["invoice"],
            "", "Draft claim. Not sent."]
    out += body["message"].split("\n") if body["message"] else [NO_CLAIM]
    out += ["", "For a person to decide"]
    total = sum((_d(x["amount_claimed"]) for x in c["lines"]), Fraction(0))
    if c["lines"]:
        line = "The claim is ready for a receiving or accounts lead to send: %s net in all. The buyer named on %s is %s." % (
            _money(total), note["po_number"], buyer or "not given")
    elif body["proposed_next_step"] == "refer_to_the_buyer":
        line = "There is nothing to claim. The lines that do not agree go to the buyer named on %s, %s." % (note["po_number"], buyer or "not given")
    else:
        line = "There is nothing to claim."
    for item, q, unit in c["extra"]:
        line += " What happens to the %s of %s, which is not on the order, is for a person to decide with the buyer." % (_qty(q, unit), item)
    out += [line, "", "Draft: version %s of the claim is saved on delivery note %s. Nothing was sent." % (draft["version"], note["note_number"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py note.json order.json receipts.json invoice.json found.json     prints the body of the save
    import sys
    reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:6]]
    print(json.dumps(save_body(*reads), indent=1))
