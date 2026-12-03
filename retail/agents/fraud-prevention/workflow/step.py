"""Fraud Prevention, the code steps of the workflow. Plain Python, standard library only.

The orders system gives the flagged order with its device, address and card as references, each marked when it is
first seen on this order, and the customer's earlier orders with the same references, their totals, items and
delivery, the average and the highest total, any change to the account and any refund made at a till. The tills
system gives that till row. None of them says where this order departs from the pattern: that is worked out here,
point by point. Nothing in the reads is free text that a person wrote and that must be judged, so the workflow has no
model step, and code writes every row and every sentence of the reply.

find_order(message, flagged)            the one flagged order the message names, with its customer, as JSON text, or a stop
till_read(asked, order, history)        what to read from the tills system, as JSON text
compare(order, history, till)           the eight points, each with what this order and the earlier orders show
save_body(asked, order, history, till_asked, till)   the body of save_fraud_review
render_reply(asked, order, history, till_asked, till, saved)   the reply, in the shape the agent's instructions set

flagged is what list_flagged_orders returns, order what get_order returns, history what get_customer_order_history
returns, till what list_till_entries returns for the refunds of the site and month that till_read gives, and saved
what save_fraud_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The rules the instructions set, with their tie rules:
- device, delivery address, payment card: departs when first seen on this order. A new device with the address, the
  card and the value as before is explained by the history and does not depart.
- basket value: in line when an earlier order's total is at least 90 percent of this order's total; departs otherwise.
- items: departs when a line costs more than the highest earlier total and no earlier order names the item.
- delivery method: departs when no earlier order had this method and service, or another person collects.
- account change: departs when the account was changed in the 30 days up to the order.
- earlier refund: a refund at a till with an approver and a receipt number recorded is ordinary and in line.
- hold on two or more departures, hold on one with the point to look at first, release on none.
"""
import json
import re
from datetime import date

ORDER_ID = r"\bRM-\d{5}\b"
AUTHOR = "Fraud Prevention (workflow form)"
NOTHING = "No review was written and nothing was saved."
NOT_MINE = (r"\b(hold|held|release|released|cancel|cancelled|block|blocked|contact|call|ring|email|report|fraudster|"
            r"fraudsters|thief|criminal|dishonest|guilty|hacked|takeover)\b|\btaken over\b")
CANNOT = ("Cannot release, hold or cancel an order, or say whether a customer is a fraudster. A person in loss prevention "
          "decides, and the review describes the order and makes no finding about anyone.")
SIMILAR_SHARE = 0.9       # basket value: an earlier order of at least 90 percent of this total is of about this value
ACCOUNT_CHANGE_DAYS = 30  # account change: a change in the 30 days up to the order
LOOKS_ODD_TIMES = 2       # a total or a price above twice the average looks odd, and the history's explanation is given
POINTS = ["device", "delivery_address", "payment_method", "basket_value", "items", "delivery_method", "account_change",
          "earlier_refund"]
POINT_NAMES = {"device": "Device", "delivery_address": "Delivery address", "payment_method": "Payment card",
               "basket_value": "Basket value", "items": "Items", "delivery_method": "Delivery method",
               "account_change": "Account change", "earlier_refund": "Earlier refund"}
NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
           "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
LAST_LINE = "No order was released, held or cancelled, and no finding was made about the customer."


def _money(x):
    return "{:,.2f}".format(float(x))


def _count(n):
    return NUMBERS[n] if n < len(NUMBERS) else str(n)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_order(message, flagged):
    """The one flagged order the message names, with its customer, as JSON text: {"order_number": ..., "customer_id":
    ...}. The id is taken by its pattern from anywhere in the text, so the bare id, a sentence, the builder's test form,
    the published form as JSON and the message of an order's flagging are all read alike. A message that asks to
    release, hold or cancel, or for a finding about the customer, stops with the set sentences, and so does a message
    that names no order, two orders, or an order that is not flagged."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, re.sub(ORDER_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(ORDER_ID, text)))
    if len(named) != 1:
        raise SystemExit("The message must name one flagged order by its number, such as RM-58192. It names %s. %s"
                         % (", ".join(named) if named else "none", NOTHING))
    rows = [r for r in (_loaded(flagged) or {}).get("items") or [] if r.get("order_number") == named[0]]
    if not rows:
        raise SystemExit("Order %s is not flagged for a fraud review, so it is not reviewed. %s" % (named[0], NOTHING))
    return json.dumps({"order_number": named[0], "customer_id": rows[0]["customer_id"]})


def _earlier(order, history):
    """The customer's earlier orders: every order of the history that is not this one and is not flagged."""
    return [o for o in history.get("orders", []) if o.get("order_number") != order["order_number"] and not o.get("flagged")]


def till_read(asked, order, history):
    """What to read from the tills system, as JSON text: the refunds of the site and the month of the newest refund made
    at a till on an earlier order. With no such refund, the refunds of the order's own month at no site, one row at
    most, which the review does not use: a Tool step always runs."""
    asked, order, history = checked_reads(asked, order, history)
    for o in _earlier(order, history):
        refund = o.get("refund") or {}
        if refund.get("till_row_id"):
            return json.dumps({"period": str(refund["date"])[:7], "site_id": refund["site_id"], "kind": "refund", "limit": 500,
                               "till_row_id": refund["till_row_id"], "order_number": o["order_number"]})
    return json.dumps({"period": order["placed_on"][:7], "site_id": "", "kind": "refund", "limit": 1, "till_row_id": "",
                       "order_number": ""})


def checked_reads(asked, order, history):
    """The reads held to the order and the customer asked for."""
    asked, order, history = _loaded(asked), _loaded(order), _loaded(history)
    if not isinstance(order, dict) or order.get("order_number") != asked["order_number"]:
        raise SystemExit("The order that was read is not %s. %s" % (asked["order_number"], NOTHING))
    if not order.get("flag"):
        raise SystemExit("Order %s is not flagged for a fraud review, so it is not reviewed. %s" % (asked["order_number"], NOTHING))
    if not isinstance(history, dict) or history.get("customer_id") != asked["customer_id"] or order.get("customer_id") != asked["customer_id"]:
        raise SystemExit("The history that was read is not the history of %s, the customer of order %s. %s"
                         % (asked["customer_id"], asked["order_number"], NOTHING))
    if not _earlier(order, history):
        raise SystemExit("The history of %s holds no earlier order to set order %s against. A person reviews it. %s"
                         % (asked["customer_id"], asked["order_number"], NOTHING))
    return asked, order, history


def checked_till(till_asked, till):
    """The till row the review reads, held to the read: whole, of refunds, of the site and the month asked for."""
    till_asked, till = _loaded(till_asked), _loaded(till)
    if not till_asked.get("till_row_id"):
        return None
    where = "%s in %s" % (till_asked["site_id"], till_asked["period"])
    if not isinstance(till, dict) or not isinstance(till.get("items"), list):
        raise SystemExit("The refunds of %s were not read. %s" % (where, NOTHING))
    if till.get("total") is not None and int(till["total"]) != len(till["items"]):
        raise SystemExit("Only %d of %s refunds of %s were read. %s" % (len(till["items"]), till["total"], where, NOTHING))
    rows = [r for r in till["items"] if r.get("row_id") == till_asked["till_row_id"]]
    if not rows or rows[0].get("kind") != "refund" or rows[0].get("site_id") != till_asked["site_id"] \
            or not str(rows[0].get("date", "")).startswith(till_asked["period"]):
        raise SystemExit("Till row %s is not among the refunds of %s. %s" % (till_asked["till_row_id"], where, NOTHING))
    return rows[0]


def _how(method, service):
    """How an order is delivered, in words: home delivery, standard or next day, or click and collect."""
    if method == "click_and_collect":
        return "click and collect"
    return "%s, %s" % (method.replace("_", " "), service.replace("_", " "))


def _key(item):
    """An item's name as it is looked for in an earlier order: lower case, the part before the first comma."""
    return item.split(",")[0].strip().lower()


def compare(order, history, till_asked=None, till=None):
    """The eight points, in order. Each has what this order shows, what the earlier orders show, whether it departs and,
    where it looks odd and the history explains it, what explains it."""
    earlier = _earlier(order, history)
    till_asked = _loaded(till_asked) if till_asked else {}
    row = checked_till(till_asked, till) if till_asked else None
    n = _count(len(earlier))
    out = {}

    def point(name, this, before, departs, explains=""):
        out[name] = {"signal": name, "this_order": this, "earlier_orders": before, "departs": departs, "explains": explains}

    dl, pay = order["delivery"], order["payment"]
    cc = dl["method"] == "click_and_collect"
    # payment card
    cards = sorted({o["card_ref"] for o in earlier if o.get("card_ref")})
    new_card = bool(pay.get("card_first_used_on_this_order")) or pay["card_ref"] not in cards
    point("payment_method", "Card %s, %s." % (pay["card_ref"], "first used on this order" if new_card else "used before"),
          "Paid with %s." % ", ".join(cards), new_card)
    # delivery address
    addresses = sorted({o["address_ref"] for o in earlier if o.get("address_ref")})
    if cc:
        point("delivery_address", "No delivery address: collected at store %s." % dl["collect_site_id"],
              "Delivered to %s." % (", ".join(addresses) or "no address"), False)
    else:
        new_address = bool(dl.get("address_first_used_on_this_order")) or dl["address_ref"] not in addresses
        point("delivery_address", "Address %s, %s." % (dl["address_ref"], "first used on this order" if new_address else "used before"),
              "Delivered to %s." % (", ".join(addresses) or "no address"), new_address)
    # basket value
    total = float(order["total"])
    similar = [o for o in earlier if float(o["total"]) >= SIMILAR_SHARE * total]
    before = "%s earlier orders average %s, and the highest is %s." % (
        n.capitalize(), _money(history["average_total"]), _money(history["highest_total"]))
    if not similar:
        point("basket_value", "A total of %s." % _money(total), before + " None is of about this value.", True)
    else:
        if len(similar) <= 3:
            listed = "; ".join("%s on %s for %s" % (o["order_number"], o["placed_on"], _money(o["total"])) for o in similar)
            found = "%s earlier order%s of about this value or more: %s" % (
                _count(len(similar)), " is" if len(similar) == 1 else "s are", listed)
        else:
            found = "%s earlier orders are of about this value or more" % _count(len(similar))
        odd = total > LOOKS_ODD_TIMES * float(history["average_total"])
        point("basket_value", "A total of %s." % _money(total), before + " " + found[0].upper() + found[1:] + ".", False,
              found if odd else "")
    # items
    texts = [str(o.get("items", "")).lower() for o in earlier]
    highest = float(history["highest_total"])
    lines = "; ".join("%d x %s at %s" % (int(x["quantity"]), x["item"], _money(x["unit_price"])) for x in order["lines"])
    new_items = [x for x in order["lines"] if float(x["unit_price"]) > highest and not any(_key(x["item"]) in t for t in texts)]
    named = sorted({_key(x["item"]) for x in order["lines"] if any(_key(x["item"]) in t for t in texts)})
    dear = [x for x in order["lines"] if any(_key(x["item"]) in t for t in texts)
            and float(x["unit_price"]) > LOOKS_ODD_TIMES * float(history["average_total"])]
    if new_items:
        point("items", lines + ".", "No earlier order names %s, and no earlier order passed %s." % (
            " or ".join(x["item"].lower() for x in new_items), _money(highest)), True)
    elif named:
        point("items", lines + ".", "Earlier orders name %s." % ", ".join(named), False,
              "earlier orders name %s" % ", ".join(named) if dear else "")
    else:
        point("items", lines + ".", "No item costs more than the highest earlier total, %s." % _money(highest), False)
    # delivery method
    kinds = sorted({_how(o["delivery_method"], o["service"]) for o in earlier})
    this = _how(dl["method"], dl["service"])
    other_person = cc and dl.get("collector") not in ("", None, "the account holder")
    shown = this + (" at store %s, collected by %s" % (dl["collect_site_id"], dl.get("collector")) if cc else "")
    point("delivery_method", shown[0].upper() + shown[1:] + ".",
          "Earlier orders: %s." % "; ".join(kinds), this not in kinds or other_person)
    # account change
    placed = date.fromisoformat(order["placed_on"])
    recent = [c for c in history.get("account_changes", [])
              if 0 <= (placed - date.fromisoformat(c["date"])).days <= ACCOUNT_CHANGE_DAYS]
    if recent:
        point("account_change", " ".join("On %s: %s" % (c["date"], _plain(c["change"])) for c in recent),
              "No other change in the %d days before the order." % ACCOUNT_CHANGE_DAYS if len(recent) == 1 else "Changes as listed.", True)
    else:
        point("account_change", "No change to the account in the %d days before the order." % ACCOUNT_CHANGE_DAYS,
              "No change on the account." if not history.get("account_changes") else
              "%s earlier change%s on the account." % (_count(len(history["account_changes"])).capitalize(),
                                                       "" if len(history["account_changes"]) == 1 else "s"), False)
    # earlier refund
    if row:
        ordinary = bool(str(row.get("approver_id") or "").strip()) and bool(str(row.get("original_receipt") or "").strip())
        shows = "Till row %s at %s on %s: a refund of %s, reason recorded \"%s\", %s." % (
            row["row_id"], row["site_id"], row["date"], _money(row["amount"]), _plain(row.get("reason")),
            "with an approver and a receipt number recorded" if ordinary else "with %s" % " and ".join(
                w for w, v in (("no approver recorded", row.get("approver_id")), ("no receipt number recorded", row.get("original_receipt")))
                if not str(v or "").strip()))
        point("earlier_refund", "Earlier order %s was refunded in part at the till." % till_asked["order_number"],
              shows, not ordinary, "the refund on earlier order %s is till row %s, an ordinary refund with an approver and a "
                                   "receipt number recorded" % (till_asked["order_number"], row["row_id"]) if ordinary else "")
    else:
        point("earlier_refund", "No refund on an earlier order.", "No earlier order shows a refund at a till.", False)
    # device: a new device is explained when the address, the card and the value are as before
    devices = sorted({o["device_ref"] for o in earlier if o.get("device_ref")})
    new_device = bool(order.get("device_first_seen_on_this_order")) or order["device_ref"] not in devices
    others_depart = any(out[p]["departs"] for p in ("delivery_address", "payment_method", "basket_value"))
    point("device", "Device %s, %s." % (order["device_ref"], "first seen on this order" if new_device else "seen before"),
          "Came from %s." % ", ".join(devices), new_device and others_depart,
          "the device is new, and the address, the card and the value are as before" if new_device and not others_depart else "")
    return [out[p] for p in POINTS]


def _proposal(points):
    departs = [p for p in points if p["departs"]]
    if not departs:
        return "release", "Every point is in line with this customer's earlier orders, or the history explains it."
    names = ", ".join(POINT_NAMES[p["signal"]].lower() for p in departs)
    if len(departs) == 1:
        return "hold", ("This order departs from this customer's earlier orders on one point, %s, and the history does not "
                        "explain it. A person should look first at the %s." % (names, names))
    return "hold", "This order departs from this customer's earlier orders on %s points: %s." % (_count(len(departs)), names)


def _explanation(order, history, points):
    """Three to five plain sentences on where the order departs and where the history explains it, with the figures."""
    earlier = _earlier(order, history)
    departs = [p for p in points if p["departs"]]
    explained = [p["explains"] for p in points if p["explains"] and not p["departs"]]
    out = []
    if departs:
        out.append("This order departs from this customer's earlier orders on %s: %s." % (
            "one point" if len(departs) == 1 else "%s points" % _count(len(departs)),
            ", ".join(POINT_NAMES[p["signal"]].lower() for p in departs)))
    else:
        out.append("This order does not depart from this customer's earlier orders on any point.")
    out.append("Its total is %s, and the %s earlier orders average %s with a highest total of %s." % (
        _money(order["total"]), _count(len(earlier)), _money(history["average_total"]), _money(history["highest_total"])))
    if explained:
        out.append("Where it looks odd, the history explains it: %s." % "; ".join(e.rstrip(".") for e in explained))
    out.append("The record does not say why anything differs.")
    out.append("A person in loss prevention decides.")
    return " ".join(out)


def save_body(asked, order, history, till_asked, till):
    """The fields of save_fraud_review, each given to the Tool step as its own argument."""
    asked, order, history = checked_reads(asked, order, history)
    points = compare(order, history, till_asked, till)
    proposal, _ = _proposal(points)
    return {"order_number": asked["order_number"],
            "signals": [{"signal": p["signal"], "departs_from_pattern": p["departs"],
                         "what_the_record_shows": "This order: %s Earlier orders: %s" % (p["this_order"], p["earlier_orders"])}
                        for p in points],
            "proposed_decision": proposal, "explanation": _explanation(order, history, points), "drafted_by": AUTHOR}


def render_reply(asked, order, history, till_asked, till, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    asked, order, history = checked_reads(asked, order, history)
    saved = _loaded(saved)
    body = save_body(asked, order, history, till_asked, till)
    points = compare(order, history, till_asked, till)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The orders system did not say that the review of %s was saved. No reply was written. %s"
                         % (asked["order_number"], said))
    if any(draft.get(k) != body[k] for k in ("signals", "proposed_decision", "explanation")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the order before relying on any of them." % (asked["order_number"], draft["version"]))
    dl = order["delivery"]
    proposal, reason = _proposal(points)
    earlier = _earlier(order, history)
    out = ["Order",
           "Order %s, placed %s, customer %s" % (order["order_number"], order["placed_at"], order["customer_id"]),
           "Total: USD %s" % _money(order["total"]),
           "Ordered: %s" % "; ".join("%d x %s" % (int(x["quantity"]), _plain(x["item"])) for x in order["lines"]),
           "Delivery: %s%s" % (_how(dl["method"], dl["service"]),
                               " at store %s" % dl["collect_site_id"] if dl["method"] == "click_and_collect" else ""),
           "Screening reasons: %s" % "; ".join(_plain(r) for r in order["flag"].get("reasons", [])),
           "", "Set against the customer's earlier orders",
           "%s earlier orders, average total %s, highest total %s." % (
               _count(len(earlier)).capitalize(), _money(history["average_total"]), _money(history["highest_total"])),
           "", "| Point | This order | Earlier orders | Departs from the pattern |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (POINT_NAMES[p["signal"]], _plain(p["this_order"]), _plain(p["earlier_orders"]),
                                       "yes" if p["departs"] else "no") for p in points]
    out += ["", "In plain words", _plain(body["explanation"]),
            "", "Proposal. For a person to decide.", "Propose: %s. %s" % (proposal, reason),
            "", "Draft: version %s of the review is saved on order %s. No status was changed." % (draft["version"], order["order_number"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py order.json history.json [till_asked.json till.json]     prints the eight points
    import sys
    reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:5]]
    print(json.dumps(compare(*reads), indent=1))
