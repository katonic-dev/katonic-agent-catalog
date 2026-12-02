"""Invoice Matching, the code steps of the workflow. Plain Python, standard library only.

The purchasing system gives the invoice with its lines, the purchase order with its lines, prices and buyer, and the goods
received against the order. It does not say which line differs: that is worked out here, line by line. An invoice holds
no free text written by a person that the match needs, so the workflow has no model step, and code writes every row of
the reply.

find_invoice(message)                   the one invoice the message names, or a stop
find_order(invoice, asked)              the purchase order number printed on the invoice, or a stop
match(invoice, order, receipts)         every line of the invoice set against the order and the goods received
save_body(invoice, order, receipts, asked)   the fields of save_invoice_match
render_reply(invoice, order, receipts, saved)   the reply, in the shape the agent's instructions set

invoice is what get_supplier_invoice returns, order what get_purchase_order returns, receipts what list_goods_receipts
returns for the order and saved what save_invoice_match returns. A function that cannot go on stops with one plain
sentence (SystemExit), and the step after it does not run.

The match rules, as the agent's instructions set them. There is no tolerance: a difference of one cent is a difference.
- price: the unit price on the invoice is not the order's. The amount is the gap times the quantity invoiced.
- quantity: more is invoiced than was ordered. The amount is the extra quantity times the order's unit price.
- not received: what is invoiced is more than was received so far. The amount is the quantity not received, up to the
  quantity ordered, times the order's unit price.
- not on the order: the item is on no line of the order. The amount is the net amount of the invoice line.
"""
import json
import re
from fractions import Fraction

INVOICE_ID = r"\bINV-\d+\b"
AUTHOR = "Invoice Matching (workflow form)"
NOTHING = "Nothing was matched and nothing was saved."
NOT_MINE = r"\b(approve\w*|reject\w*|pay|paid|payment|query|queries|write|contact\w*|send|email|accept\w*|resolve\w*)\b"
CANNOT = ("Cannot approve, reject or pay an invoice, raise a query or contact a supplier. A person in accounts payable "
          "approves every invoice, and a difference goes to the buyer named on the purchase order.")
RESULTS = {"price_differs": "price differs", "quantity_differs": "quantity differs", "not_on_order": "not on the order",
           "not_received": "not received"}
HEADING = "Match prepared for accounts payable. Nothing approved."
LAST_LINE = "Nothing was approved and no query was sent to the supplier."


def _d(x):
    return Fraction(str(x))


def _money(x):
    """An amount with two decimals and a comma for thousands, such as 31,740.00 or -1,167.20."""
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


def find_invoice(message):
    """The one invoice the message names. The id is taken by its pattern from anywhere in the text, so the bare id, a
    sentence, the builder's test form, the published form as JSON and the arrival's message are all read alike. A
    message that asks to approve, reject, pay or query an invoice, or to write to a supplier, stops with the set
    sentences, and so does a message that names no invoice or two."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, re.sub(INVOICE_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(INVOICE_ID, text)))
    if len(named) != 1:
        raise SystemExit("The message must name one invoice by its number, such as INV-77102. It names %s. %s"
                         % (", ".join(named) if named else "none", NOTHING))
    return named[0]


def checked_invoice(invoice, asked=""):
    """The read of the invoice, held to the invoice asked for and to the parts the match is written from."""
    invoice = _loaded(invoice)
    if not isinstance(invoice, dict) or not invoice.get("invoice_number"):
        raise SystemExit("The read of the invoice did not come back as one invoice. %s" % NOTHING)
    if asked and invoice["invoice_number"] != asked:
        raise SystemExit("The message names %s and the invoice that was read is %s. %s" % (asked, invoice["invoice_number"], NOTHING))
    missing = [k for k in ("supplier_name", "po_number", "lines", "net", "tax", "total") if k not in invoice]
    if missing or not invoice.get("lines"):
        raise SystemExit("The read of %s lacks %s, which the match is written from. %s"
                         % (invoice["invoice_number"], ", ".join(missing) or "lines", NOTHING))
    return invoice


def find_order(invoice, asked=""):
    """The purchase order number printed on the invoice. An invoice with none has the result no purchase order found."""
    invoice = checked_invoice(invoice, asked)
    po = str(invoice.get("po_number") or "").strip()
    if not po:
        raise SystemExit("No purchase order found: invoice %s has no purchase order number printed on it. %s"
                         % (invoice["invoice_number"], NOTHING))
    return po


def _checked(invoice, order, receipts, asked=""):
    """The three reads, held to one another: the order is the one printed on the invoice, and every receipt is for it."""
    invoice = checked_invoice(invoice, asked)
    order, receipts = _loaded(order), _loaded(receipts)
    if not isinstance(order, dict) or order.get("po_number") != invoice["po_number"] or not order.get("lines"):
        raise SystemExit("The order that was read is not %s, the purchase order printed on invoice %s, or holds no line. %s"
                         % (invoice["po_number"], invoice["invoice_number"], NOTHING))
    if not isinstance(receipts, dict) or not isinstance(receipts.get("items"), list):
        raise SystemExit("The goods received against %s were not read. %s" % (order["po_number"], NOTHING))
    wrong = [r.get("receipt_id") for r in receipts["items"] if r.get("po_number") != order["po_number"]]
    if wrong:
        raise SystemExit("The read of the goods received holds %s, which is not for %s. %s" % (wrong[0], order["po_number"], NOTHING))
    return invoice, order, receipts


def match(invoice, order, receipts):
    """Every line of the invoice against the order and the goods received: the saved lines (one for each comparison),
    the result of each invoice line and the result of the invoice."""
    received = {}
    for r in receipts["items"]:
        for x in r.get("lines", []):
            received[x["item"]] = received.get(x["item"], Fraction(0)) + _d(x["quantity_received"])
    on_order = {x["item"]: x for x in order["lines"]}
    saved, rows, kinds = [], [], []
    for x in invoice["lines"]:
        item, unit, qty, price = x["item"], x["unit"], _d(x["quantity"]), _d(x["unit_price"])
        got = received.get(item, Fraction(0))
        o = on_order.get(item)
        if o is None:
            gap = _d(x["amount"])
            line = {"field": "not_on_order", "item": item, "invoice_says": "%s at %s" % (_qty(qty, unit), _money(price)),
                    "order_says": "none", "received": _qty(got, unit) if item in received else "", "mark": "not_on_order",
                    "net_difference": float(gap)}
            saved.append(line)
            rows.append({"item": item, "invoice": line["invoice_says"], "order": "not on the order",
                         "received": line["received"] or "nothing", "marks": ["not_on_order"],
                         "differences": ["not on the order, the net of the line %s" % _money(gap)], "net": gap})
            kinds.append("not_on_order")
            continue
        ordered, o_price = _d(o["quantity_ordered"]), _d(o["unit_price"])
        marks, gaps, net = [], [], Fraction(0)
        if price != o_price:
            gap = (price - o_price) * qty
            marks.append("price_differs")
            saved.append({"field": "price", "item": item, "invoice_says": "%s per %s" % (_money(price), unit),
                          "order_says": "%s per %s" % (_money(o_price), unit), "received": _qty(got, unit),
                          "mark": "price_differs", "net_difference": float(gap)})
            gaps.append("price differs by %s a unit on %s, %s net" % (_money(abs(price - o_price)), _qty(qty, unit), _money(gap)))
            net += gap
        if qty > ordered:
            gap = (qty - ordered) * o_price
            marks.append("quantity_differs")
            saved.append({"field": "quantity", "item": item, "invoice_says": _qty(qty, unit), "order_says": _qty(ordered, unit),
                          "received": _qty(got, unit), "mark": "quantity_differs", "net_difference": float(gap)})
            gaps.append("quantity differs: %s above the order at %s, %s net" % (_qty(qty - ordered, unit), _money(o_price), _money(gap)))
            net += gap
        if min(qty, ordered) > got:
            short = min(qty, ordered) - got
            gap = short * o_price
            marks.append("not_received")
            saved.append({"field": "not_received", "item": item, "invoice_says": _qty(qty, unit), "order_says": _qty(ordered, unit),
                          "received": _qty(got, unit), "mark": "not_received", "net_difference": float(gap)})
            gaps.append("not received: %s not yet received at %s, %s net" % (_qty(short, unit), _money(o_price), _money(gap)))
            net += gap
        if not marks:
            saved.append({"field": "item", "item": item, "invoice_says": "%s at %s" % (_qty(qty, unit), _money(price)),
                          "order_says": "%s at %s" % (_qty(ordered, unit), _money(o_price)), "received": _qty(got, unit),
                          "mark": "agrees", "net_difference": 0.0})
        rows.append({"item": item, "invoice": "%s at %s" % (_qty(qty, unit), _money(price)),
                     "order": "%s at %s" % (_qty(ordered, unit), _money(o_price)), "received": _qty(got, unit),
                     "marks": marks or ["agrees"], "differences": gaps, "net": net})
        kinds += marks
    found = sorted(set(kinds))
    result = "agrees" if not found else RESULTS[found[0]] if len(found) == 1 else "several differences"
    return {"lines": saved, "rows": rows, "result": result, "net_difference": sum((r["net"] for r in rows), Fraction(0))}


def save_body(invoice, order, receipts, asked=""):
    """The fields of save_invoice_match, each given to the Tool step as its own argument."""
    invoice, order, receipts = _checked(invoice, order, receipts, asked)
    m = match(invoice, order, receipts)
    step = "ready_for_approval" if m["result"] == "agrees" else "refer_to_the_buyer"
    summary = "%s against %s: %s." % (invoice["invoice_number"], order["po_number"], m["result"])
    if m["result"] != "agrees":
        summary += " Net difference %s." % _money(m["net_difference"])
    return {"invoice_number": invoice["invoice_number"], "lines": m["lines"], "proposed_next_step": step, "summary": summary,
            "drafted_by": AUTHOR}


def render_reply(invoice, order, receipts, saved):
    """The reply in the shape the instructions set, written only when the system says the match that was built was saved."""
    invoice, order, receipts = _checked(invoice, order, receipts)
    saved = _loaded(saved)
    body = save_body(invoice, order, receipts)
    m = match(invoice, order, receipts)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The purchasing system did not say that the match of %s was saved. No reply was written. %s"
                         % (invoice["invoice_number"], said))
    if (draft.get("lines") != body["lines"] or draft.get("proposed_next_step") != body["proposed_next_step"]
            or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR):
        raise SystemExit("The saved match of %s, version %s, does not hold the match that was built. No reply was written. "
                         "Read the matches on the invoice before relying on any of them." % (invoice["invoice_number"], draft["version"]))
    n = invoice["invoice_number"]
    differs = [r for r in m["rows"] if r["differences"]]
    out = ["Summary",
           "1 invoice, %s in all including value added tax, in USD." % _money(invoice["total"]),
           "%s: net %s, tax %s, total %s." % (n, _money(invoice["net"]), _money(invoice["tax"]), _money(invoice["total"])),
           "", HEADING, "",
           "| Invoice | Supplier | Purchase order | Invoice total incl. value added tax (USD) | Result | Difference |",
           "|---|---|---|---|---|---|",
           "| %s | %s | %s | %s | %s | %s |" % (n, _plain(invoice["supplier_name"]), order["po_number"], _money(invoice["total"]),
                                             m["result"], "; ".join("%s: %s" % (_plain(r["item"]), "; ".join(r["differences"]))
                                                                    for r in differs) or "-"),
           "", "Line by line", "",
           "| Line | Item | Invoice says | Order says | Received so far | Result | Net difference (USD) |",
           "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (i, _plain(r["item"]), r["invoice"], r["order"], r["received"],
                                                    ", ".join(RESULTS.get(k, k) for k in r["marks"]), _money(r["net"]))
            for i, r in enumerate(m["rows"], start=1)]
    out += ["", "For a person to decide"]
    if not differs:
        out.append("%s agrees with %s and the goods received, and is ready for the approver." % (n, order["po_number"]))
    else:
        out.append("%s goes to the buyer named on %s, %s: %s, %s net in all." % (
            n, order["po_number"], _plain(order.get("buyer") or "the buyer"),
            "; ".join("%s on %s" % (", ".join(RESULTS[k] for k in r["marks"]), _plain(r["item"])) for r in differs),
            _money(m["net_difference"])))
    out += ["", "Draft: version %s of the match is saved on invoice %s. No status was changed." % (draft["version"], n),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py invoice.json order.json receipts.json     prints the body of the save
    import sys
    reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4]]
    print(json.dumps(save_body(*reads), indent=1))
