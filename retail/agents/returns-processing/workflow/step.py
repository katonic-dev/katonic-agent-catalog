"""Returns Processing, the code steps of the workflow. Plain Python, standard library only.

The orders system gives the request with every field the returns policy decides on: the item and its category, the
quantity, the reason, the condition reported, whether a photograph is attached and the days since delivery. It gives
the order with its lines and the policy with its conditions. It does not say which condition decides: that is worked
out here, in the policy's own order. The customer's own words are copied into the reply as the request gives them and
decide nothing: the policy decides on the fields, and the agent doubts no customer. So the workflow has no model step,
and code writes every row of the reply and the draft message to the customer.

find_request(message, requests)          the one request the message names, with its order, as JSON text, or a stop
assess(request, order, policy)           each condition checked, the proposal, the deciding condition and the refund
save_body(asked, request, order, policy) the body of save_return_assessment
render_reply(asked, request, order, policy, saved)   the reply, in the shape the agent's instructions set

requests is what list_return_requests returns, request what get_return_request returns, order what get_order returns,
policy what get_returns_policy returns and saved what save_return_assessment returns. A function that cannot go on
stops with one plain sentence (SystemExit), and the step after it does not run.

As the Returns Policy version 3.0 states it, checked in this order:
- 4.1 the item is a line of the order and the quantity is not more than the quantity bought
- section 5 for a damaged or faulty item: 5.1 damage within 7 days with a photograph, 5.2 a fault within 30 days,
  5.3 damage after day 7 is not decided by the policy and goes to the Customer Care Team Leader
- 1.1 and 1.2 the window of 30 days, day 30 inside it, for a change of mind
- 3.1 to 3.4 the categories not taken back for a change of mind (5.2 leaves section 3 in force, 5.1 overrides it)
- 2.1 and 2.2 unused or opened for a change of mind; 2.3 clothing and footwear tried on with the labels attached
The window and the damage days are read from the policy. Which category falls under which condition of section 3 is
given only in the words of the conditions, so it stands in the code, and the code stops if the policy's list of
excluded categories is not the one it knows.
"""
import json
import re
from fractions import Fraction

REQUEST_ID = r"\bRR-\d{4}-\d{2}\b"
AUTHOR = "Returns Processing (workflow form)"
NOTHING = "No assessment was written and nothing was saved."
NOT_MINE = (r"\b(approve|approved|approving|refuse|refused|refusing|pay|paid|paying|issue|issued|exception|goodwill|"
            r"send|sent|cancel|cancelled)\b")
CANNOT = ("Cannot approve or refuse a return, pay a refund or make an exception. A person in the care team approves or "
          "refuses, and anything outside the policy is for the Customer Care Team Leader.")
# Section 3, in the words of its conditions: the category of an item, as the orders system writes it, and the condition
# that does not take it back for a change of mind.
EXCLUDED_UNDER = {"chilled_food": "3.1", "frozen_food": "3.1", "fresh_produce": "3.1", "bakery": "3.1",
                  "personal_care": "3.2", "gift_cards": "3.3", "made_to_order": "3.4"}
TRIED_ON = ("clothing",)       # 2.3: clothing and footwear. Footwear is in the category clothing.
REASONS = ("changed_mind", "faulty", "damaged_on_arrival")
RESULT_WORDS = {"met": "met", "not_met": "not met", "does_not_apply": "does not apply"}
PROPOSAL_WORDS = {"approve": "approve", "refuse": "refuse", "refer_to_a_person": "refer to a person"}
LAST_LINE = "Nothing was approved or refused, and no refund was issued."


def _f(x):
    return Fraction(str(x))


def _money(x):
    return "%.2f" % float(x)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_request(message, requests):
    """The one return request the message names, with its order, as JSON text: {"request_id": ..., "order_number": ...}.
    The id is taken by its pattern from anywhere in the text, so the bare id, a sentence, the builder's test form, the
    published form as JSON and the message of a new request's arrival are all read alike. A message that asks to approve,
    refuse or pay stops with the set sentences, and so does a message that names no request, two requests, or a request
    the orders system does not list."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, re.sub(REQUEST_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(REQUEST_ID, text)))
    if len(named) != 1:
        raise SystemExit("The message must name one return request by its number, such as RR-2611-01. It names %s. %s"
                         % (", ".join(named) if named else "none", NOTHING))
    rows = [r for r in (_loaded(requests) or {}).get("items") or [] if r.get("request_id") == named[0]]
    if not rows:
        raise SystemExit("The orders system holds no return request %s. %s" % (named[0], NOTHING))
    return json.dumps({"request_id": named[0], "order_number": rows[0]["order_number"]})


def _conditions(policy):
    """Each condition of the policy by its number, with its words."""
    return {c["condition"]: c["text"] for s in policy.get("sections", []) for c in s.get("conditions", [])}


def assess(request, order, policy):
    """Every condition checked, in the policy's order, with its result and what the request shows; the proposal; the
    condition that decides it; and the refund. The first condition that is not met decides a refusal."""
    words = _conditions(policy)
    window, damage_days = int(policy["window_days"]), int(policy["damage_report_days"])
    if sorted(policy.get("excluded_categories") or []) != sorted(EXCLUDED_UNDER):
        raise SystemExit("The returns policy lists the excluded categories %s, and this workflow knows %s. %s"
                         % (", ".join(policy.get("excluded_categories") or []) or "none", ", ".join(sorted(EXCLUDED_UNDER)), NOTHING))
    if request["reason"] not in REASONS:
        raise SystemExit("Return request %s gives the reason %s, which this workflow does not read. %s"
                         % (request["request_id"], request["reason"], NOTHING))
    rows = []

    def row(condition, result, shows):
        if condition not in words:
            raise SystemExit("The returns policy has no condition %s. %s" % (condition, NOTHING))
        rows.append({"condition": condition, "result": result, "note": shows})

    day, category, reason = int(request["days_since_delivery"]), request["category"], request["reason"]
    opened = request["condition_reported"] == "opened"
    deciding = None

    def decide(proposal, condition):
        nonlocal deciding
        if deciding is None:
            deciding = (proposal, condition)

    # 4.1 the order
    bought = sum(int(x["quantity"]) for x in order.get("lines", []) if x.get("sku") == request["sku"])
    on_order = bought > 0 and order.get("order_number") == request["order_number"]
    if on_order and int(request["quantity"]) <= bought:
        row("4.1", "met", "%s is a line of order %s: %d asked for, %d bought." % (request["item"], request["order_number"], int(request["quantity"]), bought))
    else:
        row("4.1", "not_met", "%s is %s of order %s: %d asked for, %d bought." % (
            request["item"], "a line" if on_order else "not a line", request["order_number"], int(request["quantity"]), bought))
        decide("refuse", "4.1")

    seen = "Asked for on %s, day %d after delivery on %s" % (request["requested_on"], day, request["delivered_on"])
    if reason == "damaged_on_arrival":
        photo = "a photograph attached" if request.get("photo_attached") else "no photograph attached"
        if day <= damage_days:
            met = bool(request.get("photo_attached"))
            row("5.1", "met" if met else "not_met", "Damage on arrival reported on day %d, with %s." % (day, photo))
            decide("approve" if met else "refuse", "5.1")
        else:
            row("5.1", "not_met", "Damage on arrival reported on day %d, after day %d, with %s." % (day, damage_days, photo))
            row("5.3", "met", "Damage reported on day %d, after day %d: the policy does not decide it." % (day, damage_days))
            decide("refer_to_a_person", "5.3")
    elif reason == "faulty":
        met = day <= window
        row("5.2", "met" if met else "not_met", "A fault reported on day %d, the item %s." % (day, request["condition_reported"]))
        if not met:
            decide("refuse", "5.2")
    else:
        if day <= window:
            row("1.1", "met", "%s: inside the window of %d days." % (seen, window))
        else:
            row("1.2", "not_met", "%s: after day %d." % (seen, window))
            decide("refuse", "1.2")

    if reason != "damaged_on_arrival":
        for condition in ("3.1", "3.2", "3.3", "3.4"):
            if EXCLUDED_UNDER.get(category) == condition:
                row(condition, "not_met", "The category is %s, returned %s." % (
                    category, "with a fault" if reason == "faulty" else "for a change of mind"))
                decide("refuse", condition)
            else:
                row(condition, "does_not_apply", "The category is %s." % category)

    if reason == "changed_mind":
        if not opened:
            row("2.1", "met", "The request reports the item %s." % request["condition_reported"])
        elif category in TRIED_ON:
            row("2.2", "does_not_apply", "The request reports the item opened. It is clothing or footwear, so condition 2.3 decides.")
            row("2.3", "does_not_apply", "Whether it was only tried on indoors with the labels attached rests on the customer's words, which a person reads.")
            decide("refer_to_a_person", "2.3")
        else:
            row("2.2", "not_met", "The request reports the item opened, for a change of mind, with no fault reported.")
            decide("refuse", "2.2")
    elif reason == "faulty":
        decide("approve", "5.2")

    if deciding is None:
        decide("approve", "1.1")
    proposal, condition = deciding
    refund = Fraction(0)
    if proposal == "approve":
        refund = _f(request["unit_price"]) * int(request["quantity"])
        row("4.2", "met", "%d x %s at %s: a refund of %s." % (int(request["quantity"]), request["item"], _money(request["unit_price"]), _money(refund)))
    return {"conditions": rows, "proposed_decision": proposal, "deciding_condition": condition,
            "refund_amount": float(_money(refund))}


def _message(request, found, words):
    """The draft message to the customer, in plain words, with no promise of a date."""
    start = "Thank you for your return request %s for the %s." % (request["request_id"], request["item"])
    c = found["deciding_condition"]
    if found["proposed_decision"] == "approve":
        return ("%s It meets our Returns Policy under condition %s. Once a colleague in our care team has approved it, the "
                "refund of USD %s goes back to the payment method used for the order." % (start, c, _money(found["refund_amount"])))
    if found["proposed_decision"] == "refuse":
        shows = next(r["note"] for r in found["conditions"] if r["condition"] == c)
        return ("%s Our Returns Policy does not take this item back under condition %s, which says: %s What the request "
                "shows: %s" % (start, c, words[c], shows))
    return "%s A colleague is looking at your request and will be in touch." % start


def checked_reads(asked, request, order, policy):
    """The reads held to the request asked for and to the fields the assessment is written from."""
    asked, request, order, policy = _loaded(asked), _loaded(request), _loaded(order), _loaded(policy)
    if not isinstance(request, dict) or request.get("request_id") != asked["request_id"]:
        raise SystemExit("The request that was read is not %s. %s" % (asked["request_id"], NOTHING))
    if not isinstance(order, dict) or order.get("order_number") != asked["order_number"]:
        raise SystemExit("The order that was read is not %s, the order of request %s. %s" % (asked["order_number"], asked["request_id"], NOTHING))
    missing = [k for k in ("order_number", "requested_on", "sku", "item", "category", "quantity", "unit_price", "reason",
                           "condition_reported", "delivered_on", "days_since_delivery") if request.get(k) in (None, "")]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the assessment is written from. %s" % (asked["request_id"], ", ".join(missing), NOTHING))
    if not isinstance(policy, dict) or not policy.get("sections") or "window_days" not in policy:
        raise SystemExit("The returns policy was not read. %s" % NOTHING)
    return asked, request, order, policy


def save_body(asked, request, order, policy):
    """The fields of save_return_assessment, each given to the Tool step as its own argument."""
    asked, request, order, policy = checked_reads(asked, request, order, policy)
    found = assess(request, order, policy)
    summary = "Proposal: %s under condition %s%s. %d conditions checked." % (
        PROPOSAL_WORDS[found["proposed_decision"]], found["deciding_condition"],
        ", refund %s" % _money(found["refund_amount"]) if found["proposed_decision"] == "approve" else ", no refund",
        len(found["conditions"]))
    return {"request_id": asked["request_id"], "conditions": found["conditions"], "proposed_decision": found["proposed_decision"],
            "refund_amount": found["refund_amount"], "customer_message": _message(request, found, _conditions(policy)),
            "summary": summary, "drafted_by": AUTHOR}


def render_reply(asked, request, order, policy, saved):
    """The reply in the shape the instructions set, written only when the system says the assessment that was built was
    saved."""
    asked, request, order, policy = checked_reads(asked, request, order, policy)
    saved = _loaded(saved)
    body = save_body(asked, request, order, policy)
    found = assess(request, order, policy)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The orders system did not say that the assessment of %s was saved. No reply was written. %s"
                         % (asked["request_id"], said))
    if any(draft.get(k) != body[k] for k in ("conditions", "proposed_decision", "refund_amount", "customer_message", "summary")) \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved assessment of %s, version %s, does not hold the assessment that was built. No reply was "
                         "written. Read the assessments on the request before relying on any of them."
                         % (asked["request_id"], draft["version"]))
    words = _conditions(policy)
    c = found["deciding_condition"]
    if found["proposed_decision"] == "approve":
        proposal = "Propose: approve under condition %s, with a refund of USD %s." % (c, _money(found["refund_amount"]))
    elif found["proposed_decision"] == "refuse":
        proposal = "Propose: refuse under condition %s, with no refund." % c
    else:
        proposal = "Propose: refer to a person under condition %s. %s No refund is proposed." % (
            c, "The Customer Care Team Leader decides." if c == "5.3" else "A person in the care team decides.")
    out = ["Request",
           "Request %s, order %s" % (request["request_id"], request["order_number"]),
           "Item: %s (%s), quantity %d" % (_plain(request["item"]), request["category"], int(request["quantity"])),
           "Delivered %s, return asked for %s: day %d" % (request["delivered_on"], request["requested_on"], int(request["days_since_delivery"])),
           "Reason: %s. Condition reported: %s. Photograph attached: %s." % (
               request["reason"], request["condition_reported"], "yes" if request.get("photo_attached") else "no"),
           "The customer wrote: \"%s\"" % _plain(request.get("customer_statement")),
           "", "Checked against the Returns Policy", "",
           "| Condition | What the policy says | What the request shows | Result |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (r["condition"], _plain(words[r["condition"]]), _plain(r["note"]), RESULT_WORDS[r["result"]])
            for r in found["conditions"]]
    out += ["", "Proposal. For a person to decide.", proposal,
            "", "Draft message to the customer. Not sent.", _plain(body["customer_message"]),
            "", "Draft: version %s of the assessment is saved on request %s. No status was changed." % (draft["version"], request["request_id"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py request.json order.json policy.json     prints the assessment
    import sys
    reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4]]
    print(json.dumps(assess(*reads), indent=1))
