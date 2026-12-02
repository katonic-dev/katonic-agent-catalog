"""Supplier Query, the code steps of the workflow. Plain Python, standard library only.

The purchasing system gives the supplier's question with the supplier's own words, and the records a question can point
to: payments, invoices, goods receipts and delivery notes, each with its supplier. The question names the records it is
about by their numbers. Code takes those numbers, keeps the records of the question's supplier, and writes what each
record holds. A question that names no record of its supplier is one the records do not answer: code says so and writes
a holding reply. No model reads the question, and the workflow has no model step.

find_question(message)                                   the one question the message names, or a stop
find_records(question, payments, invoices, receipts)     the records the question names and the note to read, as JSON
answer(question, payments, invoices, receipts, note, found)   what the records show, and the reply
save_body(...)                                           the fields of save_supplier_reply
render_reply(..., saved)                                 the reply, in the shape the agent's instructions set

question is what get_supplier_question returns, payments what list_supplier_payments returns, invoices what
list_supplier_invoices returns, receipts what list_goods_receipts returns, note what get_delivery_note returns and saved
what save_supplier_reply returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

What the reply says, for each record of the question's supplier that the question names:
- an invoice with a payment: paid (in full, or with what was taken off and why) or scheduled, with the payment's figures;
- an invoice with no payment: its date, its status and its due date, and that no payment is scheduled;
- a purchase order, a goods receipt or a delivery note: what was booked in, when and on which receipt, and what the
  delivery note says.
It promises nothing the records do not hold, and says nothing about another supplier or about any check on an invoice
beyond its status.
"""
import json
import re
from datetime import date
from fractions import Fraction

QUESTION_ID = r"\bSQ-\d{4}-\d{2}\b"
AUTHOR = "Supplier Query (workflow form)"
NOTHING = "No reply was drafted and nothing was saved."
NOT_MINE = r"\b(send|sent|tell|told|promise\w*|reverse\w*|reversal|agree\w*|confirm\w*|guarantee\w*|approve|pay)\b"
CANNOT = ("Cannot send a reply, or promise a payment date, an approval, the reversal of a deduction or a delivery slot. A "
          "person in supply chain or finance sends every reply and decides when an invoice is approved and paid.")
RECORD_ID = r"\b(?:INV|PO|DN|GR|PAY)-\d+\b"
NO_ANSWER = "The records do not answer this question."
SIGNATURE = "Rowanmere Group accounts payable"
LAST_LINE = "Nothing was sent to the supplier."


def _d(x):
    return Fraction(str(x))


def _money(x):
    """An amount with two decimals and a comma for thousands, such as 30,705.00."""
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


def find_question(message):
    """The one supplier question the message names. The id is taken by its pattern from anywhere in the text, so the
    bare id, a sentence, the builder's test form, the published form as JSON and the arrival's message are all read
    alike. Words in double quotes, such as the subject the arrival quotes, are not read for a request. A message that
    asks to send a reply or to promise something stops with the set sentences, and so does a message that names no
    question or two."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, re.sub(QUESTION_ID + r'|"[^"]*"', " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(QUESTION_ID, text)))
    if len(named) != 1:
        raise SystemExit("The message must name one supplier question by its number, such as SQ-2611-01. It names %s. %s"
                         % (", ".join(named) if named else "none", NOTHING))
    return named[0]


def checked_question(question, asked=""):
    """The read of the question, held to the question asked for and to the parts the reply is written from."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("question_id"):
        raise SystemExit("The read of the question did not come back as one question. %s" % NOTHING)
    if asked and question["question_id"] != asked:
        raise SystemExit("The message names %s and the question that was read is %s. %s" % (asked, question["question_id"], NOTHING))
    missing = [k for k in ("supplier_id", "supplier_name", "from_name", "received_on", "message") if not question.get(k)]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the reply is written from. %s"
                         % (question["question_id"], ", ".join(missing), NOTHING))
    return question


def _items(read, what):
    read = _loaded(read)
    if not isinstance(read, dict) or not isinstance(read.get("items"), list):
        raise SystemExit("The %s were not read. %s" % (what, NOTHING))
    if read.get("count") is not None and int(read["count"]) != len(read["items"]):
        raise SystemExit("Only %d of %s %s were read. %s" % (len(read["items"]), read["count"], what, NOTHING))
    return read["items"]


def find_records(question, payments, invoices, receipts, asked=""):
    """The record numbers the question names, and the delivery note to read, as JSON text. The note is the one the
    question names, or else the note of a receipt of an order it names, or else the note of the supplier's latest
    receipt, or else of the latest receipt the system holds: a Tool step cannot be left out, and the later steps use a
    note only when the question names it or its order."""
    question = checked_question(question, asked)
    _items(payments, "supplier payments")
    _items(invoices, "supplier invoices")
    rows = _items(receipts, "goods receipts")
    if not rows:
        raise SystemExit("The system holds no goods receipt, so no delivery note can be read. %s" % NOTHING)
    named = sorted(set(re.findall(RECORD_ID, "%s %s" % (question.get("subject", ""), question["message"]))))
    notes = [n for n in named if n.startswith("DN-")]
    by_order = [r["delivery_note"] for r in rows if r["po_number"] in named and r.get("delivery_note")]
    own = sorted((r for r in rows if r["supplier_id"] == question["supplier_id"]), key=lambda r: (r["received_on"], r["receipt_id"]))
    latest = sorted(rows, key=lambda r: (r["received_on"], r["receipt_id"]))
    note = (notes or by_order or [(own or latest)[-1]["delivery_note"]])[0]
    return json.dumps({"question_id": question["question_id"], "named": named, "note_number": note})


def answer(question, payments, invoices, receipts, note, found):
    """What the records show, as lines for the person, sentences for the supplier and the records cited."""
    question, found = checked_question(question), _loaded(found)
    payments, invoices = _items(payments, "supplier payments"), _items(invoices, "supplier invoices")
    receipts, note = _items(receipts, "goods receipts"), _loaded(note)
    if not isinstance(note, dict) or note.get("note_number") != found["note_number"]:
        raise SystemExit("The delivery note that was read is not %s. %s" % (found["note_number"], NOTHING))
    sid, named = question["supplier_id"], found["named"]
    shows, says, cited = [], [], []
    pays = [p for p in payments if p["supplier_id"] == sid and (p["payment_id"] in named or p["invoice_number"] in named)]
    for p in sorted(pays, key=lambda p: p["payment_id"]):
        ded = p.get("deduction") or None
        how = " by %s" % p["method"] if p.get("method") else ""
        if p["status"] == "paid":
            ra = ", remittance advice %s" % p["remittance_advice"] if p.get("remittance_advice") else ""
            if ded:
                text = ("Invoice %s was for %s, and %s was paid on %s%s, payment %s%s." % (
                    p["invoice_number"], _money(p["invoice_total"]), _money(p["amount"]), p["paid_on"], how, p["payment_id"], ra))
            else:
                text = ("Invoice %s was paid in full on %s: %s%s, payment %s%s." % (
                    p["invoice_number"], p["paid_on"], _money(p["amount"]), how, p["payment_id"], ra))
        else:
            text = "Payment %s of %s for invoice %s is scheduled for %s." % (
                p["payment_id"], _money(p["amount"]), p["invoice_number"], p["scheduled_for"])
            if ded:
                text += " The invoice was for %s." % _money(p["invoice_total"])
        if ded:
            text += " %s was taken off: %s net and %s tax, under debit note %s. The reason recorded: %s" % (
                _money(ded["amount"]), _money(ded["net"]), _money(ded["tax"]), ded["debit_note"], _plain(ded["reason"]))
        says.append(text)
        shows.append("%s: %s" % (p["payment_id"], text))
        cited.append(p["payment_id"])
    paid_for = {p["invoice_number"] for p in pays}
    for i in sorted((i for i in invoices if i["supplier_id"] == sid and i["invoice_number"] in named
                     and i["invoice_number"] not in paid_for), key=lambda i: i["invoice_number"]):
        terms = (date.fromisoformat(i["due_date"]) - date.fromisoformat(i["invoice_date"])).days
        status = {"received": "received and not yet approved", "approved": "approved", "queried": "queried"}.get(i["status"], i["status"])
        text = ("Invoice %s, dated %s, is %s. No payment is scheduled. Under the %d-day payment terms it is due on %s."
                % (i["invoice_number"], i["invoice_date"], status, terms, i["due_date"]))
        says.append(text)
        shows.append("%s: %s" % (i["invoice_number"], text))
        cited.append(i["invoice_number"])
    note_named = (note["note_number"] in named or note.get("po_number") in named) and note.get("supplier_id") == sid
    orders = set(n for n in named if n.startswith("PO-")) | ({note["po_number"]} if note_named else set())
    booked = [r for r in receipts if r["supplier_id"] == sid and (r["receipt_id"] in named or r["po_number"] in orders)]
    for r in sorted(booked, key=lambda r: r["receipt_id"]):
        text = "Goods receipt %s shows %s booked in on %s against purchase order %s." % (
            r["receipt_id"], " and ".join("%s of %s" % (_qty(x["quantity_received"], x["unit"]), x["item"]) for x in r["lines"]),
            r["received_on"], r["po_number"])
        says.append(text)
        shows.append("%s: %s" % (r["receipt_id"], text))
        cited.append(r["receipt_id"])
    if note_named:
        text = "Delivery note %s, delivered on %s, says %s." % (
            note["note_number"], note["delivered_on"],
            " and ".join("%s of %s" % (_qty(x["quantity_delivered"], x["unit"]), x["item"]) for x in note["lines"]))
        says.append(text)
        shows.append("%s: %s" % (note["note_number"], text))
        cited.append(note["note_number"])
    if booked or note_named:
        says.append("These are the quantities in our records.")
    return {"shows": shows, "says": says, "cited": cited}


def _reply_text(question, a):
    dear = "Dear %s," % _plain(question["from_name"])
    if a["cited"]:
        return "\n".join([dear] + a["says"] + [SIGNATURE])
    return "\n".join([dear, 'Thank you for your question about "%s". We have passed it to the team that handles it, and a '
                            "colleague will reply to you." % _plain(question.get("subject") or "your message"), SIGNATURE])


def save_body(question, payments, invoices, receipts, note, found):
    """The fields of save_supplier_reply, each given to the Tool step as its own argument."""
    question = checked_question(question, _loaded(found)["question_id"])
    a = answer(question, payments, invoices, receipts, note, found)
    status = "answered_from_records" if a["cited"] else "records_do_not_answer"
    return {"question_id": question["question_id"], "answer_status": status, "reply": _reply_text(question, a),
            "records_cited": a["cited"], "proposed_next_step": "send_reply" if a["cited"] else "refer_to_a_person",
            "drafted_by": AUTHOR}


def render_reply(question, payments, invoices, receipts, note, found, saved):
    """The reply in the shape the instructions set, written only when the system says the reply that was built was saved."""
    body = save_body(question, payments, invoices, receipts, note, found)
    question, saved = checked_question(question), _loaded(saved)
    a = answer(question, payments, invoices, receipts, note, found)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The purchasing system did not say that the reply to %s was saved. No reply was written. %s"
                         % (question["question_id"], said))
    if (any(draft.get(k) != body[k] for k in ("answer_status", "reply", "records_cited", "proposed_next_step"))
            or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved reply to %s, version %s, does not hold the reply that was built. No reply was written. "
                         "Read the replies on the question before relying on any of them." % (question["question_id"], draft["version"]))
    out = ["Question",
           "%s from %s (%s), received on %s. Subject: \"%s\". The supplier writes: \"%s\"" % (
               question["question_id"], _plain(question["supplier_name"]), question["supplier_id"], question["received_on"],
               _plain(question.get("subject")), _plain(question["message"])),
           "", "What the records show"]
    if a["shows"]:
        out += a["shows"]
    else:
        out += [NO_ANSWER, "The question names no payment, invoice, purchase order, goods receipt or delivery note of %s "
                           "that the purchasing system holds." % question["supplier_id"]]
    out += ["", "Draft reply. Not sent."] + body["reply"].split("\n")
    out += ["", "For a person to decide",
            "The reply is ready for a person in supply chain or finance to send." if a["cited"] else
            "The question goes to a colleague in supply chain or finance, because the records do not answer it.",
            "", "Draft: version %s of the reply is saved on question %s. Nothing was sent." % (draft["version"], question["question_id"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py question.json payments.json invoices.json receipts.json note.json found.json   prints the body of the save
    import sys
    reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:7]]
    print(json.dumps(save_body(*reads), indent=1))
