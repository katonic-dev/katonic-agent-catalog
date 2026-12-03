"""Fraud Case Summary, the code steps of the workflow. Plain Python, standard library only.

The bank's fraud system gives nearly everything as fields: the flagged card payments or payment with amount, merchant
or payee, country, town and whether the card was present, the channel and device details, the security events in
time order, the rule that flagged the case, and the customer's earlier fraud cases with their decisions. The card's
other payments come from the fraud system's read of the case's card, and the customer's other payments from the
payments system. So code writes every row of the table, every line of the summary, the account for the case file, the
message to the customer and the recommendation from those fields, and no model writes any of it.

What only a reader can give is what people wrote: the customer's earlier contacts and the notes on the case are text.
The model step reads them, gives each one a mark from a closed list, and sorts each sentence into what the bank did or
found and what the customer said, copying the sentences letter for letter. Code holds that answer to the records and
prints the records' own sentences, never the model's words.

find_case_id(message)                                          the one fraud case id in the message
checked_case(case, asked_for)                                  holds the read to the case asked for, or stops
prepare(case, rule, card_payments, payments)                   checks the other reads and builds the model's question
check_answer(case, rule, card_payments, payments, answer)      holds the model's answer to the records, or stops
save_body(case, rule, card_payments, payments, judged)         the fields of save_fraud_case_summary
render_reply(case, rule, card_payments, payments, judged, saved)   the reply, in the shape the instructions set

case is what get_fraud_case returns, rule what get_fraud_rule returns, card_payments what list_fraud_case_card_payments
returns, payments what search_payments returns for the customer and saved what save_fraud_case_summary returns. A
function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import datetime
from decimal import Decimal

CASE_ID = r"(?<!earlier fraud case, )(?<!earlier fraud case )\bFRD-\d{4}\b"
HOME = "XM"
COUNTRIES = {"XM": "Meridia", "XA": "Aldoria", "XB": "Brevnia", "XQ": "Quenmark", "XR": "Rovaland", "XT": "Tessaly", "QN": "Norvania", "QP": "Kharnovia"}
TO = "points to fraud"
AWAY = "points away from fraud"
UNKNOWN = "not known"
BACKGROUND = "background"
MARKS = (TO, AWAY, UNKNOWN, BACKGROUND)
AUTHOR = "Fraud Case Summary (workflow form)"
NOTHING = "Nothing was prepared or saved."
DECIDES = "The fraud analyst decides."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NUMBERS = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve")
TEXT_KEYS = ("text", "result", "output", "content", "response")
CASE_KEYS = ("case_id", "status", "customer_id", "card_id", "opened", "source", "rule_id", "priority", "flagged_items",
             "amount_at_risk", "currency", "channel_details", "security_events", "notes", "customer", "earlier_contacts",
             "earlier_fraud_cases")
LEFT = ("posted", "credited", "sent", "released", "recall_requested")
EVENTS = {"new_device_signed_in": "a new device signed in", "password_reset": "the password was reset", "payee_added": "a payee was added", "payment_made": "a payment was made"}
CHANNEL_WORDS = (("channel", "Channel"), ("card_present", "Card present"), ("merchant_country", "Merchant country"),
                 ("device_id", "Device"), ("device_model", "Device model"), ("device_seen_before", "Device seen before"),
                 ("ip_country", "Connection from"), ("usual_ip_country", "Usual connection from"),
                 ("three_d_secure", "3-D Secure"), ("session", "Session"))
TABLE_HEAD = "| # | Fact | Record | What it shows | Found at | Mark | Note |\n|---|---|---|---|---|---|---|"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _bare(sentence):
    """A sentence as it is compared: no space at the ends and no end mark, which a model may add or drop."""
    return _plain(sentence).rstrip(".!?").strip()


def _ids(ids):
    """A, B and C."""
    ids = list(ids)
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def _once(ids):
    """The ids in their order, each once."""
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out


def _span(ids):
    """The first and last of a list of ids, oldest first: A to B, or A alone."""
    return ids[0] if len(ids) == 1 else "%s to %s" % (ids[0], ids[-1])


def when(stamp):
    """2026-11-22 as 22 Nov 2026, and 2026-11-22 02:14 (or 2026-11-22T02:14) as 22 Nov 2026, 02:14."""
    stamp = str(stamp)
    day = "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])
    return day + (", " + stamp[11:16] if len(stamp) >= 16 else "")


def money(amount, currency="USD"):
    """An amount as the system gives it: the currency, a comma between thousands and two decimals."""
    return "{} {:,.2f}".format(currency, Decimal(str(amount)))


def country(code):
    return "%s (%s)" % (COUNTRIES.get(code, code), code)


def sentences(text):
    """A record's text as its sentences, in order."""
    return [s for s in (_plain(part) for part in re.split(r"(?<=[.!?])\s+", str(text or "").strip())) if s]


def find_case_id(message):
    """The one fraud case id the message names. An earlier case the desk's account names as such does not count. No
    id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(CASE_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one fraud case by its id, for example FRD-3001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_case(case, asked_for=""):
    """The read of the case, held to the case asked for: the ids the next reads take, or a stop."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("case_id"):
        raise SystemExit("The fraud case was not read. %s" % NOTHING)
    if asked_for and case["case_id"] != asked_for:
        raise SystemExit("The message names %s and the fraud case that was read is %s. %s" % (asked_for, case["case_id"], NOTHING))
    missing = [key for key in CASE_KEYS if key not in case]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the summary cannot be written from it. %s"
                         % (case["case_id"], ", ".join(missing), NOTHING))
    if not case["flagged_items"]:
        raise SystemExit("The fraud system gives no flagged payment on %s, so there is nothing to summarise. %s" % (case["case_id"], NOTHING))
    return {"rule_id": case["rule_id"], "customer_id": case["customer_id"]}


def _reads(case, rule, card_payments, payments):
    """The four reads, checked against each other, with what every later step writes from."""
    case = _loaded(case)
    checked_case(case)
    rule, card_payments, payments = _loaded(rule), _loaded(card_payments), _loaded(payments)
    cid = case["case_id"]
    if not isinstance(rule, dict) or rule.get("rule_id") != case["rule_id"]:
        raise SystemExit("The rule that was read is not %s, the rule %s names. %s" % (case["rule_id"], cid, NOTHING))
    if not isinstance(card_payments, dict) or card_payments.get("case_id") != cid or card_payments.get("card_id") != case["card_id"]:
        raise SystemExit("The card payments that were read are not those of %s. %s" % (cid, NOTHING))
    if not isinstance(payments, dict) or any(p.get("customer_id") != case["customer_id"] for p in payments.get("items") or []):
        raise SystemExit("The payments that were read are not those of %s, the customer of %s. %s" % (case["customer_id"], cid, NOTHING))
    listed = {t["card_transaction_id"]: t for t in card_payments.get("items") or []}
    cards = [i for i in case["flagged_items"] if i["kind"] == "card_payment"]
    own = [i for i in case["flagged_items"] if i["kind"] != "card_payment"]
    absent = [i["id"] for i in cards if i["id"] not in listed]
    if absent:
        raise SystemExit("The card's payment list does not hold %s, flagged on %s. %s" % (_ids(absent), cid, NOTHING))
    flagged_ids = [i["id"] for i in case["flagged_items"]]
    others = sorted((t for t in listed.values() if t["card_transaction_id"] not in flagged_ids),
                    key=lambda t: (t["date"], t["time"], t["card_transaction_id"]))
    cards.sort(key=lambda i: (i["date"], i["time"], i["id"]))
    disagree = []
    for i in cards:
        t = listed[i["id"]]
        pairs = (("amount", "amount"), ("date", "date"), ("time", "time"), ("merchant", "merchant"),
                 ("merchant_country", "country"), ("merchant_town", "town"), ("card_present", "card_present"))
        differ = [mine for mine, theirs in pairs if i.get(mine) != t.get(theirs)]
        if differ:
            disagree.append("The case and the card's payment list disagree on the %s of %s." % (", ".join(differ).replace("_", " "), i["id"]))
    total = sum(Decimal(str(i["amount"])) for i in case["flagged_items"])
    if total != Decimal(str(case["amount_at_risk"])):
        disagree.append("The flagged payments of %s add up to %s and the case gives %s at risk."
                        % (cid, money(total, case["currency"]), money(case["amount_at_risk"], case["currency"])))
    same = {}
    for i in cards:
        same[i["id"]] = [t for t in others if t["merchant"] == i["merchant"]]
    in_same = {t["card_transaction_id"] for group in same.values() for t in group}
    payees = {}
    for i in own:
        payees[i["id"]] = sorted((p for p in payments.get("items") or [] if p["payment_id"] != i["id"]
                                  and p["beneficiary_name"].lower() == i["beneficiary_name"].lower()),
                                 key=lambda p: (p["created"], p["payment_id"]))
    return {"case": case, "rule": rule, "cards": cards, "own": own, "others": others, "same": same,
            "usual": [t for t in others if t["card_transaction_id"] not in in_same], "payees": payees, "disagree": disagree}


def _records(case):
    """The contacts, earliest first, then the notes on the case, each with its sentences."""
    out = []
    for c in sorted(case["earlier_contacts"], key=lambda c: (c["date"], c["contact_id"])):
        out.append({"id": c["contact_id"], "kind": "contact", "date": c["date"], "written_by": c.get("recorded_by", ""),
                    "subject": c.get("subject", ""), "channel": c.get("channel", ""), "direction": c.get("direction", ""),
                    "sentences": sentences(c.get("summary"))})
    for n in sorted(case["notes"], key=lambda n: (n["date"], n["note_id"])):
        out.append({"id": n["note_id"], "kind": "note", "date": n["date"], "written_by": n.get("author", ""), "subject": "",
                    "channel": "", "direction": "", "sentences": sentences(n.get("text"))})
    return out


def _flagged_short(i):
    if i["kind"] == "card_payment":
        return {"id": i["id"], "when": when("%s %s" % (i["date"], i["time"])), "amount": money(i["amount"], i["currency"]),
                "where": "%s, %s, %s" % (i["merchant"], i["merchant_town"], country(i["merchant_country"]))}
    return {"id": i["id"], "when": when(i["date"]), "amount": money(i["amount"], i["currency"]),
            "where": "%s, %s, %s" % (i["beneficiary_name"], country(i["beneficiary_country"]), i["beneficiary_bank"])}


def prepare(case, rule, card_payments, payments):
    """The question for the model: the case id, the customer's name, the flagged payments and the records people wrote."""
    r = _reads(case, rule, card_payments, payments)
    c = r["case"]
    return {"case_id": c["case_id"], "customer": c["customer"]["name"], "flagged": [_flagged_short(i) for i in c["flagged_items"]],
            "records": [{k: x[k] for k in ("id", "kind", "date", "written_by", "subject", "sentences")} for x in _records(c)]}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "records" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("records"), list):
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a list of records. %s" % NOTHING)
    return answer


def check_answer(case, rule, card_payments, payments, answer):
    """The model's answer held to the records: every record answered once with a mark of the list, and every sentence of
    each record sorted once, letter for letter. Returns each record's mark and its own sentences, or stops."""
    r = _reads(case, rule, card_payments, payments)
    cid = r["case"]["case_id"]
    answer = parse_answer(answer)
    records = {x["id"]: x for x in _records(r["case"])}
    faults, seen, judged = [], set(), {}
    if _bare(answer.get("case_id")) != cid:
        faults.append("it names case %s" % _plain(answer.get("case_id")))
    for item in answer["records"]:
        rid = _bare(item.get("id")) if isinstance(item, dict) else ""
        if rid not in records:
            faults.append("it answers %s, which is not a contact or a note of %s" % (rid or "a record with no id", cid))
            continue
        if rid in seen:
            faults.append("it answers %s twice" % rid)
            continue
        seen.add(rid)
        mark = _plain(item.get("mark")).lower()
        if mark not in MARKS:
            faults.append('the mark "%s" for %s, which is not one of %s' % (_plain(item.get("mark")), rid, ", ".join(MARKS)))
        own = records[rid]["sentences"]
        by_bare = {_bare(s): s for s in own}
        given = {}
        for side in ("bank", "customer"):
            quoted = item.get(side)
            if not isinstance(quoted, list) or not all(isinstance(q, str) for q in quoted):
                faults.append('"%s" of %s is not a list of sentences' % (side, rid))
                continue
            for q in quoted:
                if _bare(q) not in by_bare:
                    faults.append('the words "%s" for %s are not a sentence of the record, letter for letter' % (_plain(q)[:80], rid))
                elif _bare(q) in given:
                    faults.append("%s gives a sentence twice" % rid)
                else:
                    given[_bare(q)] = side
        left_out = [s for s in own if _bare(s) not in given]
        if left_out:
            faults.append('%s leaves out "%s"' % (rid, left_out[0][:80]))
        judged[rid] = {"mark": mark, "bank": [s for s in own if given.get(_bare(s)) == "bank"],
                       "customer": [s for s in own if given.get(_bare(s)) == "customer"]}
    unanswered = [rid for rid in records if rid not in seen]
    if unanswered:
        faults.append("it does not answer %s" % _ids(unanswered))
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"case_id": cid, "records": judged}


def _card_line(t):
    """22 Nov 2026, 02:14, USD 640.00, Silverkeld Gadget Mart, Silverkeld, Norvania (QN), online, card not present"""
    return "%s, %s, %s, %s, %s, %s, %s" % (when("%s %s" % (t["date"], t["time"])), money(t["amount"], t["currency"]), t["merchant"],
                                           t["town"] or "town not given", country(t["country"]), t["channel"],
                                           "card present" if t["card_present"] else "card not present")


def _as_listed(i):
    """A flagged card payment of the case with the names the card's payment list gives its fields."""
    return {"date": i["date"], "time": i["time"], "amount": i["amount"], "currency": i["currency"], "merchant": i["merchant"],
            "town": i["merchant_town"], "country": i["merchant_country"], "channel": i["channel"], "card_present": i["card_present"]}


def _at_home(t):
    return t["card_present"] and t["country"] == HOME


def _pattern(r):
    """Every other payment of the card was made in person at home, and every flagged one online in another country."""
    return bool(r["cards"]) and bool(r["others"]) and all(_at_home(t) for t in r["others"]) and \
        all(not i["card_present"] and i["merchant_country"] != HOME for i in r["cards"])


def _repeat(r, i):
    """The earlier payments to the same merchant as flagged card payment i, when every one is for the same amount."""
    group = r["same"][i["id"]]
    return group if group and all(Decimal(str(t["amount"])) == Decimal(str(i["amount"])) for t in group) else []


def _takeover(events):
    kinds = [e["event"] for e in events]
    return "new_device_signed_in" in kinds and "payment_made" in kinds and kinds.index("new_device_signed_in") < kinds.index("payment_made")


def _minutes(first, later):
    return int((datetime.strptime(later[:16], "%Y-%m-%d %H:%M") - datetime.strptime(first[:16], "%Y-%m-%d %H:%M")).total_seconds() // 60)


def _row(fact, record, shows, found, mark, note, by_model=False):
    return {"fact": _plain(fact), "record": _plain(record), "shows": _plain(shows), "found": _plain(found), "mark": mark,
            "note": _plain(note), "by_model": by_model}


def rows_of(r, judged):
    """Every row of the table, in the order the analyst reads the case."""
    c, rule = r["case"], r["rule"]
    out = [_row("The rule that flagged the case", rule["rule_id"], "%s. %s" % (rule["title"], rule["text"]),
                "Fraud system, the rule (%s)" % rule["rule_id"], BACKGROUND,
                "The rule is what raised %s. It is the trigger and points neither way." % c["case_id"])]
    for i in r["cards"]:
        group = r["same"][i["id"]]
        if group:
            ids = [t["card_transaction_id"] for t in group]
            word = NUMBERS[len(group)] if len(group) < len(NUMBERS) else str(len(group))
            fact = "%s earlier payment%s to the same merchant" % (word, "" if len(group) == 1 else "s")
            if _repeat(r, i):
                mark = AWAY
                note = ("The same merchant and the same amount as %s, %s: that fits a repeated payment the customer set up, "
                        "such as a subscription. Check with the customer what it is for." % (i["id"], money(i["amount"], i["currency"])))
            else:
                mark = UNKNOWN
                note = "The same merchant as %s, for other amounts. It does not settle whether the customer made %s." % (i["id"], i["id"])
            out.append(_row(fact, _span(ids), "; ".join(_card_line(t) for t in group) + ".",
                            "Cards system, the card's payment list, read through the fraud case", mark, note))
    if r["usual"]:
        ids = [t["card_transaction_id"] for t in r["usual"]]
        if _pattern(r):
            note = ("Every one was made in person in %s, card present, and the flagged payments were not: that fits a pattern of "
                    "rule %s and does not say who made the payments." % (country(HOME), rule["rule_id"]))
        elif all(_at_home(t) for t in r["usual"]):
            note = "Every one was made in person in %s, card present. They set the scene and point neither way." % country(HOME)
        else:
            note = "Where and how each was made is as the card's list gives it. They set the scene and point neither way."
        out.append(_row("The card's usual payments", _span(ids), "; ".join(_card_line(t) for t in r["usual"]) + ".",
                        "Cards system, the card's payment list, read through the fraud case", BACKGROUND, note))
    for i in r["cards"]:
        shows = "When: %s. Amount: %s. Where: %s, %s, %s. Card: %s, %s." % (
            when("%s %s" % (i["date"], i["time"])), money(i["amount"], i["currency"]), i["merchant"],
            i["merchant_town"] or "town not given", country(i["merchant_country"]), i["channel"],
            "card present" if i["card_present"] else "card not present")
        repeat = _repeat(r, i)
        if repeat:
            mark = AWAY
            note = ("The card paid %s %s before (%s): that fits a payment the customer set up. Check what it is for."
                    % (i["merchant"], money(i["amount"], i["currency"]), _span([t["card_transaction_id"] for t in repeat])))
        elif _pattern(r):
            mark = TO
            note = ("Online, card not present, in %s, while every other payment of the card was made in person in %s: that fits "
                    "a pattern of rule %s and does not say who made it. Check the customer's contacts."
                    % (country(i["merchant_country"]), COUNTRIES[HOME], rule["rule_id"]))
        else:
            mark = UNKNOWN
            note = "The card's other payments do not settle whether the customer made it. Check the customer's contacts."
        out.append(_row("Flagged card payment", i["id"], shows, "Fraud system, the case's flagged payments; the card's payment list",
                        mark, note))
    for i in r["own"]:
        shows = "When: %s. Amount: %s. To: %s, %s, %s. Reference: %s. Status: %s." % (
            when(i["date"]), money(i["amount"], i["currency"]), i["beneficiary_name"], country(i["beneficiary_country"]),
            i["beneficiary_bank"], i["reference"], i["status"])
        out.append(_row("Flagged payment", i["id"], shows, "Fraud system, the case's flagged payments", UNKNOWN,
                        "The payment's record does not say who made it. The channel details, the security events and what "
                        "the customer said bear on that."))
        earlier = r["payees"][i["id"]]
        if earlier:
            shows = "; ".join("%s, %s, %s, reference %s, %s" % (when(p["created"]), money(p["amount"], p["currency"]),
                                                               p["beneficiary_name"], p["reference"], p["status"]) for p in earlier) + "."
            out.append(_row("Earlier payments to the same payee", _span([p["payment_id"] for p in earlier]), shows,
                            "Payments system, the customer's payments", AWAY,
                            "The customer has paid %s before: that fits a payee the customer knows." % i["beneficiary_name"]))
        else:
            out.append(_row("Earlier payments to the same payee", i["id"],
                            "The payments system lists no other payment of %s to %s." % (c["customer_id"], i["beneficiary_name"]),
                            "Payments system, the customer's payments", BACKGROUND,
                            "A first payment to this payee. It is what the rule looks at and points neither way."))
    ch = c["channel_details"] or {}
    if ch:
        parts = []
        for key, label in CHANNEL_WORDS:
            if key in ch:
                value = ch[key]
                if isinstance(value, bool):
                    value = "yes" if value else "no"
                elif key.endswith("country"):
                    value = country(value)
                parts.append("%s: %s." % (label, value))
        parts += ["%s: %s." % (key.replace("_", " ").capitalize(), ch[key]) for key in ch if key not in dict(CHANNEL_WORDS)]
        unseen = ch.get("device_seen_before") is False
        abroad = bool(ch.get("ip_country")) and ch.get("ip_country") != HOME
        if unseen or abroad:
            mark = TO
            seen = " and ".join(x for x in ("a device not seen before" if unseen else "",
                                            "a connection from outside %s" % COUNTRIES[HOME] if abroad else "") if x)
            note = "%s: that fits a pattern of rule %s and does not say who used it." % (seen[:1].upper() + seen[1:], rule["rule_id"])
        elif ch.get("device_seen_before") is True and ch.get("ip_country") == HOME:
            mark, note = AWAY, "The usual device, connected from %s: that fits the customer's own use." % COUNTRIES[HOME]
        else:
            mark, note = UNKNOWN, "The details do not settle who made the payments."
        out.append(_row("How the payments were made", ch.get("device_id") or c["case_id"], " ".join(parts),
                        "Fraud system, the case's channel and device details", mark, note))
    events = sorted(c["security_events"], key=lambda e: e["time"])
    takeover = _takeover(events)
    for n, e in enumerate(events):
        if n == 0:
            note = "The first security event of the case."
        else:
            note = "%d minutes after the first event (%s)." % (_minutes(events[0]["time"], e["time"]), events[0]["time"][11:16])
        note += (" A new device, then a payment, in one run: that fits a pattern of rule %s and does not say who acted." % rule["rule_id"]
                 if takeover else " It does not settle by itself who acted.")
        out.append(_row("Security event: %s" % EVENTS.get(e["event"], e["event"].replace("_", " ")), c["case_id"],
                        "When: %s. Event: %s" % (when(e["time"]), e["detail"]), "Fraud system, the case's security events",
                        TO if takeover else UNKNOWN, note))
    for x in _records(c):
        j = judged["records"][x["id"]]
        said = bool(j["customer"])
        parts = ["When: %s." % when(x["date"])]
        if j["bank"]:
            parts.append("Bank: " + " ".join(j["bank"]))
        elif x["kind"] == "contact":
            parts.append("Contact: %s %s, recorded by %s." % (x["channel"], "from the customer" if x["direction"] == "inbound"
                                                              else "from the bank", x["written_by"]))
        if said:
            parts.append("Customer: " + " ".join(j["customer"]))
        if x["kind"] == "contact":
            fact = ("Customer says: " if said else "Contact: ") + (x["subject"] or "a contact")
            found = "Fraud system, the customer's earlier contacts: a record written by %s" % x["written_by"]
        else:
            fact = "Customer says: case note" if said else "Case note"
            found = "Fraud system, the case's notes: a note written by %s" % x["written_by"]
        if said:
            found += "; the words under Customer are the customer's, as the bank wrote them"
        note = {TO: "The customer's account, as the bank recorded it, fits payments the customer did not make or agree to. "
                    "Check it against the records above.",
                AWAY: "The customer's account, as the bank recorded it, fits payments the customer made or agreed to. "
                      "Check it against the records above.",
                UNKNOWN: "The other records do not settle it.",
                BACKGROUND: "It adds nothing on who made the flagged payments."}[j["mark"]]
        out.append(_row(fact, x["id"], " ".join(parts), found, j["mark"], note, by_model=True))
    for e in sorted(c["earlier_fraud_cases"], key=lambda e: (e["opened"], e["case_id"])):
        d = e.get("decision") or {}
        decided = ("Decision: %s, on %s, by %s. Note: %s" % (d.get("decision"), when(d.get("decided_at", "")), d.get("decided_by"),
                                                             d.get("note") or "none.") if d else "Decision: none yet (%s)." % e["status"])
        out.append(_row("Earlier fraud case", e["case_id"], "Opened: %s. Rule: %s. Flagged: %s %s" % (when(e["opened"]), e["rule_id"],
                                                                                                    e["why_flagged"], decided),
                        "Fraud system, the customer's earlier fraud cases", BACKGROUND,
                        "An earlier case sets the scene and points neither way."))
    return out


def recommend(r, rows):
    """The recommended action and the whole Recommendation line, from the marks and the records."""
    c = r["case"]
    to = _once([x["record"] for x in rows if x["mark"] == TO])
    away = _once([x["record"] for x in rows if x["mark"] == AWAY])
    said_to = [x["record"] for x in rows if x["by_model"] and x["mark"] == TO]
    said_away = [x["record"] for x in rows if x["by_model"] and x["mark"] == AWAY]
    left = any(i["status"] in LEFT for i in c["flagged_items"])
    held = [i["id"] for i in r["own"] if i["status"] == "held"]
    card = "the card ending %s" % r["cards"][0]["card"][-4:] if r["cards"] else ""
    online = " and blocks online banking" if c["security_events"] else ""
    repeat = [(i, _repeat(r, i)) for i in r["cards"] if _repeat(r, i)]
    if repeat:
        i, group = repeat[0]
        return "release", ("Recommendation: release, which changes nothing on %s; the charge belongs with disputes in the cards "
                           "system, where a person can open a dispute or ask the merchant to cancel. The card paid %s %s before "
                           "(%s), the same merchant and amount as %s: that fits a subscription the customer set up. %s"
                           % (card, i["merchant"], money(i["amount"], i["currency"]),
                              _span([t["card_transaction_id"] for t in group]), i["id"], DECIDES))
    if said_away and not said_to:
        reason = ("What the customer said, as the bank recorded it (%s), points away from fraud, and nothing the customer said "
                  "points to it." % _ids(said_away))
        action = "release"
    elif to:
        reason = "The records %s point to fraud, and %s." % (_ids(to), "%s point away from it" % _ids(away) if away else "none points away from it")
        action = "refund" if left else "block"
    elif away:
        reason, action = "The records %s point away from fraud, and none points to it." % _ids(away), "release"
    else:
        reason = ("The records do not settle it: none points to fraud or away from it. Blocking keeps the money where it is "
                  "while the analyst checks.")
        action = "block"
    payments = [i["id"] for i in r["own"]]
    if action == "refund" and r["cards"]:
        clause = ("refund, which refunds the card payments %s and blocks %s, and the analyst can offer a replacement card."
                  % (_ids([i["id"] for i in r["cards"]]), card))
    elif action == "refund":
        clause = ("refund, which recalls the payment %s%s. A recall asks the receiving bank and does not guarantee the money "
                  "comes back." % (_ids(payments), online))
    elif action == "block" and r["cards"]:
        clause = "block, which blocks %s." % card
    elif action == "block":
        clause = "block, which %s%s." % ("cancels the held payment %s" % _ids(held) if held else "keeps the payment %s as it is" % _ids(payments),
                                         online)
    elif held:
        clause = "release, which releases the held payment %s for sending." % _ids(held)
    else:
        clause = "release, which closes the case and changes nothing on the card or the payments."
    return action, "Recommendation: %s %s %s" % (clause, reason, DECIDES)


def _total(c):
    amounts = [money(i["amount"], i["currency"]) for i in c["flagged_items"]]
    total = money(sum(Decimal(str(i["amount"])) for i in c["flagged_items"]), c["currency"])
    return total if len(amounts) == 1 else "%s = %s" % (" + ".join(amounts), total)


def _gaps(r):
    out = ["%s is dated %s and the records give no time for it." % (i["id"], when(i["date"])) for i in r["own"]]
    out += ["The records give no town for %s." % i["id"] for i in r["cards"] if not i["merchant_town"]]
    return out + r["disagree"]


def _summary_lines(r, judged):
    c = r["case"]
    raised = "raised by rule %s (%s)%s" % (r["rule"]["rule_id"], r["rule"]["title"], " after a customer report" if c["source"] == "customer report" else "")
    first = "Case %s for %s (%s), opened %s with priority %s, %s." % (c["case_id"], c["customer"]["name"], c["customer_id"],
                                                                       when(c["opened"]), c["priority"], raised)
    if r["cards"]:
        second = "Flagged on the card ending %s: %s; at stake %s." % (
            r["cards"][0]["card"][-4:], "; ".join("%s (%s, %s)" % (i["id"], when("%s %s" % (i["date"], i["time"])),
                                                                    money(i["amount"], i["currency"])) for i in r["cards"]), _total(c))
    else:
        second = "Flagged: %s; at stake %s." % ("; ".join("%s (%s, %s to %s, %s)" % (i["id"], when(i["date"]), money(i["amount"], i["currency"]),
                                                                                       i["beneficiary_name"], i["status"]) for i in r["own"]), _total(c))
    said = [x for x in _records(c) if judged["records"][x["id"]]["customer"]]
    third = ("What the customer said, as the bank recorded it: %s." % _ids(["%s (%s)" % (x["id"], when(x["date"])) for x in said])
             if said else "The case holds no words of the customer.")
    gaps = _gaps(r)
    fourth = " ".join(gaps) if gaps else ("Every flagged payment has a date, a time, an amount and a place in the records, "
                                          "and the case and the card's payment list agree.")
    return [first, second, third, fourth]


def _account(r, judged):
    """The account for the case file: short paragraphs of fixed sentences, each naming the ids it rests on."""
    c, rule = r["case"], r["rule"]
    paragraphs = ["Case %s concerns %s (%s). It was opened on %s with priority %s, raised by rule %s (%s)%s." % (
        c["case_id"], c["customer"]["name"], c["customer_id"], when(c["opened"]), c["priority"], rule["rule_id"], rule["title"],
        " after a customer report" if c["source"] == "customer report" else "")]
    pay = []
    if r["cards"]:
        card = "The card ending %s (%s)" % (r["cards"][0]["card"][-4:], c["card_id"])
        for i in r["cards"]:
            group = r["same"][i["id"]]
            if group:
                pay.append("%s paid %s before %s: %s (%s)." % (card, i["merchant"], i["id"], "; ".join(_card_line(t) for t in group),
                                                               _span([t["card_transaction_id"] for t in group])))
        if r["usual"]:
            pay.append("%s made these other payments: %s (%s)." % (card, "; ".join(_card_line(t) for t in r["usual"]),
                                                             _span([t["card_transaction_id"] for t in r["usual"]])))
        pay.append("The flagged payment%s %s." % ("s were" if len(r["cards"]) > 1 else " was",
                                                  "; ".join("%s, %s" % (i["id"], _card_line(_as_listed(i))) for i in r["cards"])))
        if _pattern(r):
            pay.append("Every other payment of %s was made in person in %s and the flagged ones were not: that fits a pattern of "
                       "rule %s and does not say who made the payments." % (c["card_id"], COUNTRIES[HOME], rule["rule_id"]))
    for i in r["own"]:
        pay.append('%s of %s to %s, %s, at %s, reference "%s", was made on %s and its status is %s.' % (
            i["id"], money(i["amount"], i["currency"]), i["beneficiary_name"], country(i["beneficiary_country"]),
            i["beneficiary_bank"], i["reference"], when(i["date"]), i["status"]))
        earlier = r["payees"][i["id"]]
        pay.append("The payments system lists %s of %s to %s%s." % (
            "earlier payments" if earlier else "no other payment", c["customer_id"], i["beneficiary_name"],
            " (%s)" % _ids([p["payment_id"] for p in earlier]) if earlier else ""))
    events = sorted(c["security_events"], key=lambda e: e["time"])
    if events:
        pay.append("The security events of %s were: %s; the last came %d minutes after the first." % (
            c["case_id"], "; ".join("%s, %s" % (when(e["time"]), EVENTS.get(e["event"], e["event"].replace("_", " "))) for e in events),
            _minutes(events[0]["time"], events[-1]["time"])))
    paragraphs.append(" ".join(pay))
    said = []
    for x in _records(c):
        j = judged["records"][x["id"]]
        if j["customer"]:
            bank = (" The bank recorded in %s: %s" % (x["id"], " ".join(j["bank"]))) if j["bank"] else ""
            said.append("On %s the bank wrote down in %s the customer's account: %s%s" % (when(x["date"]), x["id"], " ".join(j["customer"]), bank))
    paragraphs.append(" ".join(said) if said else "The case %s holds no words of the customer." % c["case_id"])
    gaps = _gaps(r)
    paragraphs.append(" ".join(gaps) if gaps else ("Every flagged payment of %s has a date, a time, an amount and a place in the "
                                                   "records, and the case and the card's payment list agree." % c["case_id"]))
    return "\n\n".join(paragraphs)


def _letter(r, action):
    c = r["case"]
    name = c["customer"]["name"]
    if r["cards"]:
        merchants = _ids(sorted(set(i["merchant"] for i in r["cards"]), key=[i["merchant"] for i in r["cards"]].index))
        days = _ids(sorted(set(when(i["date"]) for i in r["cards"])))
        what = ("%s made with your card ending %s on %s, %s%s, at %s" % (
            "the payment" if len(r["cards"]) == 1 else "%s payments" % NUMBERS[len(r["cards"])].lower() if len(r["cards"]) < len(NUMBERS) else "the payments",
            r["cards"][0]["card"][-4:], days, money(sum(Decimal(str(i["amount"])) for i in r["cards"]), c["currency"]),
            "" if len(r["cards"]) == 1 else " in all", merchants))
        them = "it" if len(r["cards"]) == 1 else "them"
    else:
        what = _ids(["your payment of %s to %s of %s" % (money(i["amount"], i["currency"]), i["beneficiary_name"], when(i["date"])) for i in r["own"]])
        them = "it" if len(r["own"]) == 1 else "them"
    first = "We are reviewing %s. A member of our fraud team is looking at %s, and no decision is taken yet." % (what, them)
    card = "your card ending %s" % r["cards"][0]["card"][-4:] if r["cards"] else ""
    if action == "refund" and r["cards"]:
        second = ("If the review finds that you did not make %s, we will refund %s, block %s and offer you a replacement card."
                  % (them, them, card))
    elif action == "refund":
        second = ("If the review finds that you did not make %s, we will ask the receiving bank to return the money%s. A recall asks "
                  "the receiving bank and does not guarantee that the money comes back."
                  % (them, " and block online banking on your profile to protect it" if c["security_events"] else ""))
    elif action == "block" and r["cards"]:
        second = "If the review finds that you did not make %s, we will block %s and offer you a replacement card." % (them, card)
    elif action == "block":
        second = "If the review finds that you did not make %s, we will stop the payment so that the money does not leave your account." % them
    elif any(_repeat(r, i) for i in r["cards"]):
        second = ("Our records show earlier payments to the same merchant for the same amount, which can be a subscription. If the "
                  "review confirms this, we will tell you how to raise a dispute with us or ask the merchant to cancel.")
    elif any(i["status"] == "held" for i in r["own"]):
        second = "If the review confirms the payment, we will release it for sending."
    else:
        second = "If the review confirms the payments, we will close the review and change nothing on your card or your account."
    third = ("We will write to you again once the fraud analyst has decided. Until then this review changes nothing on your card "
             "or your account.")
    return "Dear %s,\n\n%s\n\n%s\n\n%s\n\nMeridian Trust Bank, fraud team" % (name, first, second, third)


def _built(case, rule, card_payments, payments, judged):
    r = _reads(case, rule, card_payments, payments)
    rows = rows_of(r, judged)
    action, line = recommend(r, rows)
    return {"r": r, "rows": rows, "action": action, "line": line, "summary": _account(r, judged), "letter": _letter(r, action)}


def save_body(case, rule, card_payments, payments, judged):
    """The fields of save_fraud_case_summary: the account for the case file, the action, the message and the author."""
    b = _built(case, rule, card_payments, payments, judged)
    return {"case_id": b["r"]["case"]["case_id"], "summary": b["summary"], "recommended_action": b["action"],
            "customer_message": b["letter"], "drafted_by": AUTHOR}


def render_reply(case, rule, card_payments, payments, judged, saved):
    """The reply, written only when the system says the draft that was built is saved."""
    b = _built(case, rule, card_payments, payments, judged)
    cid = b["r"]["case"]["case_id"]
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The fraud system did not say that the case summary of %s was saved: %s. No reply is written."
                         % (cid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    body = save_body(case, rule, card_payments, payments, judged)
    if any(draft.get(k) != body[k] for k in ("summary", "recommended_action", "customer_message")):
        raise SystemExit("The draft the fraud system saved on %s does not hold the case summary that was built. Read the summaries "
                         "on the case." % cid)
    lines = _summary_lines(b["r"], judged)
    lines.append("Saved: version %s of the case summary, as a draft in the fraud system. The case stays open and nothing is sent."
                 % draft.get("version"))
    table = [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % (n, x["fact"], x["record"], x["shows"], x["found"], x["mark"], x["note"])
                            for n, x in enumerate(b["rows"], 1)]
    return "\n".join(["Summary"] + lines + ["", "Draft case summary. For the fraud analyst. Not decided.", ""] + table +
                     ["", "What the records show. Draft. Not decided.", "", b["summary"], "",
                      "Message to the customer. Draft. Not sent.", "", b["letter"], "", b["line"]])


if __name__ == "__main__":
    # python step.py case.json rule.json card_payments.json payments.json answer.json   prints the body of the save
    # python step.py "a message that names FRD-3001"                                     prints the case id
    if len(sys.argv) == 6 and sys.argv[1].endswith(".json"):
        reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:5]]
        answer = open(sys.argv[5], encoding="utf-8").read()
        print(json.dumps(save_body(*reads, check_answer(*reads, answer)), indent=1))
    else:
        print(find_case_id(" ".join(sys.argv[1:])))
