"""Complaint Handling, the code steps of the workflow. Plain Python, standard library only.

The care system gives the complaint with the customer's own words and the contact history, each earlier contact marked
by the system as about the same matter or not, and the complaints procedure with its four classes, their order, their
sections and their days. The orders system gives the order and its carrier scans. What no system says is what the
customer's words describe: whether they describe an injury, an illness, an allergic reaction or a hazard, or say the
customer will take legal action, and whether the customer complains that the company did not do what it said or
disagrees with a policy or a charge. That reading is the model's, and it is all the model does. Code takes the classes
in the procedure's order, counts the earlier contacts, works out the due date, writes what happened from the records'
own fields, and writes the response from fixed sentences and the customer's quoted words.

find_complaint_id(message)                          the one complaint id in the message, or a stop
prepare(complaint, procedure, asked_for)            checks the reads and builds the question the model answers
check_answer(complaint, procedure, answer)          holds the model's answer to the customer's words, or stops
save_body(complaint, procedure, order, scans, judged)   the arguments of the two saves
render_reply(complaint, procedure, order, scans, judged, classification, response)   the reply

complaint is what get_complaint returns, procedure what get_complaints_procedure returns, order what get_order returns,
scans what get_delivery_scans returns, answer the model step's reply, and classification and response what the two
saves return. A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not
run.
"""
import json
import re
from datetime import date, timedelta

COMPLAINT_ID = r"\bCM-\d{4}-\d{2}\b"
AUTHOR = "Complaint Handling (workflow form)"
NOTHING = "Nothing was classified, drafted or saved."
NOT_MINE = r"\b(send|sends|sent|sending|goodwill|compensat\w*|offer\w*|pay|pays|paid|refund\w*|close|closed|fault\w*|blame\w*)\b"
CANNOT = ("Cannot send a response, offer goodwill or compensation, or say who was at fault. The Customer Relations Lead "
          "approves every response and decides fault and goodwill.")
REPEAT_AT = 2                 # section 2.2, in its words only: two or more earlier contacts about the same matter
HARM = "describes harm or legal action"
NO_HARM = "no such words"
HARM_MARKS = (HARM, NO_HARM)
NOT_DONE = "the company did not do what it said"
POLICY = "the customer disagrees with a policy or a charge"
MATTER_MARKS = (NOT_DONE, POLICY)
CLASSES = ("safety_or_legal", "repeat_contact", "service_failure", "policy_disagreement")
QUOTE_LIMIT = 300
TEXT_KEYS = ("text", "result", "output", "content", "response")
COMPLAINT_KEYS = ("complaint_id", "received_on", "channel", "customer_name", "order_number", "subject", "message",
                  "contact_history", "retailer_date")
SIGN_OFF = "Rowanmere Market customer relations"
LAST_LINE = "Nothing was sent to the customer, and no fault was admitted."


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _money(x):
    return "%.2f" % float(x)


def find_complaint_id(message):
    """The one complaint id the message and the form name. A message that asks to send a response, to offer goodwill
    or compensation, or to say who was at fault stops with the set sentences, and so do no id and two ids."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = sorted(set(re.findall(COMPLAINT_ID, text)))
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CM-2611-02. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(complaint, asked_for=""):
    """The read of the complaint as a Python value, or a stop: it must be the complaint asked for and hold every part
    the drafts are written from."""
    complaint = _loaded(complaint)
    if not isinstance(complaint, dict) or not complaint.get("complaint_id"):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    if asked_for and complaint["complaint_id"] != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s"
                         % (asked_for, complaint["complaint_id"], NOTHING))
    missing = [key for key in COMPLAINT_KEYS if key not in complaint or (key != "contact_history" and not complaint[key])]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the drafts cannot be written from it. %s"
                         % (complaint["complaint_id"], ", ".join(missing), NOTHING))
    return complaint


def checked_procedure(procedure):
    """The read of the procedure as a dict of its classes by their written form, or a stop: it must hold the four
    classes once each, each with its section and its days, and their order."""
    procedure = _loaded(procedure)
    rows = procedure.get("classes") if isinstance(procedure, dict) else None
    if not isinstance(rows, list):
        raise SystemExit("The complaints procedure was not read. %s" % NOTHING)
    by_name = {}
    for row in rows:
        if isinstance(row, dict) and row.get("classification") in CLASSES and row.get("section") and isinstance(row.get("response_due_days"), int):
            by_name.setdefault(row["classification"], []).append(row)
    faults = [name for name in CLASSES if len(by_name.get(name, [])) != 1]
    if faults or list(procedure.get("order_when_more_than_one_fits") or []) != list(CLASSES):
        raise SystemExit("The read of the complaints procedure does not give each class once, with its section and days, "
                         "in the order %s. %s" % (", ".join(CLASSES), NOTHING))
    return {name: rows[0] for name, rows in by_name.items()}


def prepare(complaint, procedure, asked_for=""):
    """Check the reads, then build what the model is given: the complaint's id, its subject and the customer's own
    words. It is given nothing else. The order number goes on to the Tool steps that read the order."""
    complaint = checked_read(complaint, asked_for)
    checked_procedure(procedure)
    return {"complaint_id": complaint["complaint_id"], "subject": complaint["subject"], "message": complaint["message"],
            "order_number": complaint["order_number"]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "matter" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("matter"), dict):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with the object matter. %s" % NOTHING)
    return answer


def _bare(text):
    """A quote as it is compared: on one line, with an end mark copied with it taken off."""
    return _plain(text).rstrip(".!?;:, ")


def _sentence_of(text, quote):
    """The whole sentence, or the run of whole sentences, of the text that holds the quote."""
    text, quote = _plain(text), _bare(quote)
    start = text.find(quote)
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", text)]
    begin = max([0] + [e for e in ends if e <= start])
    finish = min([e for e in ends if e >= start + len(quote)] or [len(text)])
    return text[begin:finish].strip()


def _quote_fault(where, says, held):
    says = _bare(says)
    if len(says) < 3 or len(says) > QUOTE_LIMIT:
        return "%s quotes fewer than 3 or more than %d characters" % (where, QUOTE_LIMIT)
    if says not in _plain(held):
        return "%s quotes words that the customer's message does not hold word for word" % where
    return None


def check_answer(complaint, procedure, answer):
    """Hold the model's answer to the customer's words: every mark is one of its list and every quote is in the
    message, letter for letter. Any fault stops the run."""
    complaint = checked_read(complaint)
    checked_procedure(procedure)
    answer = parse_answer(answer)
    message, faults = complaint["message"], []
    if answer.get("complaint_id") != complaint["complaint_id"]:
        faults.append("it names complaint %s and the complaint read is %s" % (answer.get("complaint_id"), complaint["complaint_id"]))
    out = {"complaint_id": complaint["complaint_id"]}
    fault = _quote_fault("what the customer complains of", answer.get("complains_of"), message)
    if fault:
        faults.append(fault)
    else:
        out["complains_of"] = _sentence_of(message, answer["complains_of"])
    for key, marks in (("harm", HARM_MARKS), ("matter", MATTER_MARKS)):
        part = answer.get(key) if isinstance(answer.get(key), dict) else {}
        mark, says = part.get("mark"), _plain(part.get("says"))
        if mark not in marks:
            faults.append('%s has the mark "%s", which is not one of: %s' % (key, mark, ", ".join(marks)))
        elif mark == NO_HARM:
            if says:
                faults.append("the message is said to hold no words of harm or legal action and still words are quoted")
            out[key] = (mark, "")
        else:
            fault = _quote_fault("the mark %s" % key, says, message)
            if fault:
                faults.append(fault)
            else:
                out[key] = (mark, _sentence_of(message, says))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return out


def _same_matter(complaint):
    return [h for h in complaint["contact_history"] if h.get("about_the_same_matter") is True]


def classify(complaint, procedure, judged):
    """The class, by the procedure's order: harm or legal action in the customer's words first, then two or more
    earlier contacts about the same matter, then the matter the customer's words describe."""
    complaint, classes = checked_read(complaint), checked_procedure(procedure)
    earlier = _same_matter(complaint)
    if judged["harm"][0] == HARM:
        name, reason = "safety_or_legal", 'the customer\'s words "%s" describe harm or legal action' % judged["harm"][1]
    elif len(earlier) >= REPEAT_AT:
        name, reason = "repeat_contact", "the contact history shows %d earlier contacts about the same matter, on %s" % (
            len(earlier), " and ".join(h["date"] for h in earlier))
    else:
        name = "service_failure" if judged["matter"][0] == NOT_DONE else "policy_disagreement"
        reason = 'the customer\'s words "%s" say that %s, and the contact history shows %s about the same matter' % (
            judged["matter"][1], judged["matter"][0], "%d earlier contact%s" % (len(earlier), "" if len(earlier) == 1 else "s")
            if earlier else "no earlier contact")
    row = classes[name]
    due = (date.fromisoformat(complaint["received_on"]) + timedelta(days=row["response_due_days"])).isoformat()
    return {"classification": name, "section": row["section"], "days": row["response_due_days"], "reason": reason,
            "earlier": len(earlier), "due": due}


def what_happened(complaint, order, scans):
    """The dated statements, the three sources kept apart: what the customer says, what the order and the carrier's
    scans show, and what the contact history shows. Every statement is a field of a record."""
    complaint, order, scans = checked_read(complaint), _loaded(order), _loaded(scans)
    if not isinstance(order, dict) or order.get("order_number") != complaint["order_number"]:
        raise SystemExit("The order read is not %s, the order of %s. %s" % (complaint["order_number"], complaint["complaint_id"], NOTHING))
    if not isinstance(scans, dict) or scans.get("order_number") != complaint["order_number"]:
        raise SystemExit("The carrier scans read are not those of %s. %s" % (complaint["order_number"], NOTHING))
    out = ['On %s the customer says, by %s: "%s"' % (complaint["received_on"], complaint["channel"], _plain(complaint["message"]))]
    n = order["order_number"]
    items = ", ".join("%s x %d" % (_plain(x.get("item")), x.get("quantity", 1)) for x in order.get("lines") or [])
    out.append("On %s the order %s shows it was placed for %s: goods %s, delivery charge %s, total %s." % (
        order.get("placed_on"), n, items, _money(order.get("goods_total", 0)), _money(order.get("delivery_charge", 0)),
        _money(order.get("total", 0))))
    charges = (order.get("payment") or {}).get("charges") or []
    out.append("The order %s shows %s: %s." % (n, "one charge" if len(charges) == 1 else "%d charges" % len(charges),
                                               "; ".join("%s on %s" % (_money(c["amount"]), c["charged_on"]) for c in charges) or "none"))
    delivery = order.get("delivery") or {}
    if delivery.get("delivered_on"):
        out.append("The order %s shows it was promised for %s and delivered on %s to %s." % (
            n, delivery.get("promised_date"), delivery["delivered_on"], _plain(delivery.get("delivered_to"))))
    else:
        out.append("The order %s shows it was promised for %s and has not been delivered." % (n, delivery.get("promised_date")))
    for r in order.get("refunds") or []:
        out.append("The order %s shows %s of %s for %s, approved on %s, %s." % (
            n, "a refund", _money(r["amount"]), _plain(r.get("for")), r.get("approved_on"),
            "paid on %s" % r["paid_on"] if r.get("paid_on") else "and not paid"))
    for s in scans.get("scans") or []:
        out.append('The carrier\'s scan of %s at %s, %s: "%s"' % (str(s.get("time", ""))[:10], str(s.get("time", ""))[11:16],
                                                                 _plain(s.get("place")), _plain(s.get("text"))))
    if scans.get("rescheduled_date"):
        out.append("The carrier's record shows a new delivery date of %s." % scans["rescheduled_date"])
    for h in complaint["contact_history"]:
        out.append('On %s the contact history shows, by %s%s: "%s"' % (h["date"], h["channel"], "" if h.get("about_the_same_matter")
                                                                     else ", about another matter", _plain(h.get("summary"))))
    if not complaint["contact_history"]:
        out.append("The contact history shows no earlier contact.")
    return out


def response_text(complaint, procedure, judged):
    """The draft response, from fixed sentences and the customer's quoted words. For safety_or_legal it is an
    acknowledgement only. It admits no fault and offers nothing."""
    complaint = checked_read(complaint)
    c = classify(complaint, procedure, judged)
    out = ["Dear %s," % _plain(complaint["customer_name"]), ""]
    if c["classification"] == "safety_or_legal":
        out.append("Thank you for telling us about this. The Customer Relations Lead has your complaint and will be in "
                   "touch with you.")
    else:
        out.append('Thank you for your message about order %s. You tell us: "%s"' % (complaint["order_number"], judged["complains_of"]))
        out += ["", "We are checking what our records of the order and of your earlier contacts with us show."]
        if c["due"] < complaint["retailer_date"]:
            out.append("Our reply to you was due on %s. The Customer Relations Lead will reply to you." % c["due"])
        else:
            out.append("The Customer Relations Lead will reply to you by %s." % c["due"])
    return "\n".join(out + ["", SIGN_OFF])


def save_body(complaint, procedure, order, scans, judged):
    """The fields of the two saves as one object. save_complaint_classification takes the complaint's id,
    classification, procedure_section, response_due, what_happened and drafted_by; save_complaint_response the
    complaint's id, response, proposed_next_step and drafted_by."""
    complaint = checked_read(complaint)
    c = classify(complaint, procedure, judged)
    return {"complaint_id": complaint["complaint_id"], "classification": c["classification"], "procedure_section": c["section"],
            "response_due": c["due"], "what_happened": "\n".join(what_happened(complaint, order, scans)),
            "response": response_text(complaint, procedure, judged),
            "proposed_next_step": "pass_to_the_customer_relations_lead" if c["classification"] == "safety_or_legal" else "send_response",
            "drafted_by": AUTHOR}


def _applied(saved, what, cid):
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The care system did not say that the %s of %s was saved. No reply was written." % (what, cid))
    return draft


def render_reply(complaint, procedure, order, scans, judged, classification, response):
    """The reply in the shape the instructions set, written only when the system says both drafts that were built were
    saved."""
    complaint = checked_read(complaint)
    cid, c = complaint["complaint_id"], classify(complaint, procedure, judged)
    body = save_body(complaint, procedure, order, scans, judged)
    first, second = _applied(classification, "classification", cid), _applied(response, "response", cid)
    if judged["complaint_id"] != cid or any(first.get(k) != body[k] for k in ("classification", "procedure_section", "response_due",
                                                                               "what_happened")) \
            or any(second.get(k) != body[k] for k in ("response", "proposed_next_step")) \
            or first.get("drafted_by") != AUTHOR or second.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved drafts of %s, versions %s and %s, do not hold the drafts that were built. No reply was "
                         "written. Read the drafts on the complaint before relying on any of them." % (cid, first["version"], second["version"]))
    due = "Response due: %s, %d days after %s." % (c["due"], c["days"], complaint["received_on"])
    if c["due"] < complaint["retailer_date"]:
        due += " That date has passed: the retailer date is %s." % complaint["retailer_date"]
    elif c["due"] == complaint["retailer_date"]:
        due += " That is today."
    if c["classification"] == "safety_or_legal":
        lead = ("The complaint goes to the Customer Relations Lead today, because its class is safety_or_legal: the Lead "
                "reads it before anything else is sent.")
    else:
        lead = "The response is ready for the Customer Relations Lead to approve."
    out = ["Complaint", "%s, received %s by %s, about order %s. Subject: %s." % (
        cid, complaint["received_on"], complaint["channel"], complaint["order_number"], _plain(complaint["subject"]).rstrip(".")),
        'The customer complains of: "%s"' % judged["complains_of"], "", "Class and due date",
        "Class: %s, section %s of the Complaints Procedure." % (c["classification"], c["section"]),
        "Reason: %s." % c["reason"], "Earlier contacts about the same matter: %d." % c["earlier"], due, "", "What happened"]
    out += ["- " + line for line in body["what_happened"].splitlines()]
    out += ["", "Draft response. Not sent.", "", body["response"], "", "For the Customer Relations Lead", lead,
            "The Lead decides whether the company was at fault and whether anything is offered.", "",
            "Drafts: the classification is saved as version %s and the response as version %s." % (first["version"], second["version"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py "a message that names CM-2611-02"      prints the complaint id
    import sys
    print(find_complaint_id(" ".join(sys.argv[1:])))
