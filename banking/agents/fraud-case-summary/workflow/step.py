"""Fraud Case Summary, the code steps of the workflow. Plain Python, standard library only.

The bank's fraud system gives the flagged payments, the channel and device details and the security events as fields.
What it cannot give is what people wrote: the notes on the case, the customer's contacts with the bank and what they
say when they are read beside the card's payments, the customer's payments, the devices on the profile and the earlier
cases. The case reader, a published model agent with the plain reads of the fraud, payments and core systems, reads
them and answers with one JSON object: its account of the case in its own words, each point with the record it rests
on, the words quoted and a mark (toward fraud, toward a genuine payment, unclear), any words aimed at an automated
reader found in a text, and questions for the fraud analyst. These functions are the controls around it: they hold the
reads to each other and the answer to the records as read, write the rows that rest on fields by fixed rules, choose
the recommendation by the bank's rules, write the account for the case file and the message to the customer, and
write the reply. Every sum, count and time between events is the bank's, from work_out_fraud_case_figures.

find_case_id(message)                                       the one fraud case id in the message
checked_case(case, asked_for)                               holds the read to the case asked for; gives the rule and
                                                            the customer to read
first_check(answer, case, rule, card_payments, payments, history, devices, figures, asked_for)
                                                            the first check: whether it passed, the faults, and the
                                                            message of the second reading
final_answer(first, second, case, rule, card_payments, payments, history, devices, figures, asked_for)
                                                            the answer the rest of the graph uses: the first where it
                                                            passed, else the second, held to the same check, or stop
checked_summary(checked)                                    what was checked, in short
save_body(checked, case, rule, card_payments, payments, history, devices, figures)
                                                            the arguments of save_fraud_case_summary, with the rows and
                                                            the lines of the reply
render_reply(case, body, saved)                             the reply, once the system says the draft was saved

case is what get_fraud_case returns, rule what get_fraud_rule returns, card_payments what list_fraud_case_card_payments
returns, payments what search_payments returns for the customer, history what list_customer_fraud_cases returns,
devices what list_customer_devices returns, figures what work_out_fraud_case_figures returns for the case's flagged
payments and saved what save_fraud_case_summary returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

The repair pass: the first check does not stop on a fault of the answer. It names the faults, and the graph hands them
to the case reader once more, with its first answer. The same check then decides on the answer it gives. A first answer
that passed is always the one used, and the second reply is then ignored.
"""
import json
import re
import sys
from datetime import datetime
from decimal import Decimal

CASE_ID = r"(?<!earlier fraud case, )(?<!earlier fraud case )\bFRD-\d{4}\b"
ID = r"\b(?:FRD-RULE-\d{3}|FRD-\d{4}|CTX-\d{4}-[A-Z0-9]+|PAY-\d{4}|CNT-\d{4}|FN-\d{4}-\d+|DEV-[0-9A-F]{5}|CRD-\d{4}|CUS-\d{4})\b"
FIGURE = r"\d+(?:[.,:]\d+)*"
ISO_DAY = r"\b\d{4}-\d{2}-\d{2}\b"
QUOTE_ENDS = " .,;:!?\"'"
HOME = "XM"
COUNTRIES = {"XM": "Meridia", "XA": "Aldoria", "XB": "Brevnia", "XQ": "Quenmark", "XR": "Rovaland", "XT": "Tessaly", "QN": "Norvania", "QP": "Kharnovia"}
TO = "points to fraud"
AWAY = "points away from fraud"
UNKNOWN = "not known"
BACKGROUND = "background"
READER_MARKS = {"toward fraud": TO, "toward a genuine payment": AWAY, "unclear": UNKNOWN}
INSTRUCTION = "instruction in a text"
AUTHOR = "Fraud Case Summary (model-led)"
NOTHING = "Nothing was saved."
DECIDES = "The fraud analyst decides."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NUMBERS = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve")
CASE_KEYS = ("case_id", "status", "customer_id", "card_id", "opened", "source", "rule_id", "priority", "flagged_items",
             "amount_at_risk", "currency", "channel_details", "security_events", "notes", "customer", "earlier_contacts",
             "earlier_fraud_cases")
AS_RAISED = ("case_id", "status", "opened", "source", "rule_id", "priority", "customer", "card_id", "flagged_items",
             "channel_details", "security_events")
LEFT = ("posted", "credited", "sent", "released", "recall_requested")
EVENTS = {"new_device_signed_in": "a new device signed in", "password_reset": "the password was reset", "payee_added": "a payee was added", "payment_made": "a payment was made"}
CHANNEL_WORDS = (("channel", "Channel"), ("card_present", "Card present"), ("merchant_country", "Merchant country"),
                 ("device_id", "Device"), ("device_model", "Device model"), ("device_seen_before", "Device seen before"),
                 ("ip_country", "Connection from"), ("usual_ip_country", "Usual connection from"),
                 ("three_d_secure", "3-D Secure"), ("session", "Session"))
KINDS = (("FRD-RULE-", "Fraud system, the rule"), ("FRD-", "Fraud system, the customer's fraud cases"),
         ("CTX-", "Cards system, the card's payment list, read through the fraud case"),
         ("PAY-", "Payments system, the customer's payments"), ("CNT-", "Core system, the customer's contacts: a record written by the bank"),
         ("FN-", "Fraud system, the notes on the case: a note written by the bank"),
         ("DEV-", "Fraud system, the devices on the customer's profile"), ("CRD-", "Cards system, the card, read through the fraud case"),
         ("CUS-", "Fraud system, the case's customer"))
FACTS = (("FRD-RULE-", "The rule"), ("FRD-", "A fraud case"), ("CTX-", "A card payment"), ("PAY-", "A payment"),
         ("CNT-", "A contact"), ("FN-", "A note on the case"), ("DEV-", "A device"), ("CRD-", "The card"), ("CUS-", "The customer"))
TABLE_HEAD = "| # | Fact | Record | What it shows | Found at | Mark | Note |\n|---|---|---|---|---|---|---|"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record writes them. Where a figure was refused, take it out of your "
          "sentence. Give the object and nothing else.")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar, plain apostrophes."""
    text = str(value if value is not None else "").replace("|", "/").replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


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


def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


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


def _reads(case, rule, card_payments, payments, history, devices, figures, asked_for=""):
    """The seven reads, checked against each other, with what every later step writes from. A read that does not fit
    stops the run: a second reading cannot mend it."""
    case = _loaded(case)
    checked_case(case, asked_for)
    rule, card_payments, payments = _loaded(rule), _loaded(card_payments), _loaded(payments)
    history, devices, figures = _loaded(history), _loaded(devices), _loaded(figures)
    cid, cus = case["case_id"], case["customer_id"]
    if not isinstance(rule, dict) or rule.get("rule_id") != case["rule_id"]:
        raise SystemExit("The rule that was read is not %s, the rule %s names. %s" % (case["rule_id"], cid, NOTHING))
    if not isinstance(card_payments, dict) or card_payments.get("case_id") != cid or card_payments.get("card_id") != case["card_id"]:
        raise SystemExit("The card payments that were read are not those of %s. %s" % (cid, NOTHING))
    if not isinstance(payments, dict) or any(p.get("customer_id") != cus for p in payments.get("items") or []):
        raise SystemExit("The payments that were read are not those of %s, the customer of %s. %s" % (cus, cid, NOTHING))
    for name, read in (("fraud cases", history), ("devices", devices)):
        if not isinstance(read, dict) or read.get("customer_id") != cus or "items" not in read:
            raise SystemExit("The %s that were read are not those of %s, the customer of %s. %s" % (name, cus, cid, NOTHING))
    if cid not in [x.get("case_id") for x in history["items"]]:
        raise SystemExit("The customer's fraud cases that were read do not hold %s. %s" % (cid, NOTHING))
    flagged_ids = [i["id"] for i in case["flagged_items"]]
    if not isinstance(figures, dict) or figures.get("case_id") != cid or \
            sorted(x.get("id") for x in figures.get("items") or []) != sorted(flagged_ids) or figures.get("not_held"):
        raise SystemExit("The figures that were read are not those of the flagged payments of %s. %s" % (cid, NOTHING))
    listed = {t["card_transaction_id"]: t for t in card_payments.get("items") or []}
    cards = [i for i in case["flagged_items"] if i["kind"] == "card_payment"]
    own = [i for i in case["flagged_items"] if i["kind"] != "card_payment"]
    absent = [i["id"] for i in cards if i["id"] not in listed]
    if absent:
        raise SystemExit("The card's payment list does not hold %s, flagged on %s. %s" % (_ids(absent), cid, NOTHING))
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
            "usual": [t for t in others if t["card_transaction_id"] not in in_same], "payees": payees, "disagree": disagree,
            "card_payments": card_payments, "payments": payments, "history": history, "devices": devices, "figures": figures}


def _texts(record):
    """Every text and figure a record holds, one by one, each on one line. An amount is also given with two decimals
    and with a comma between thousands, as a reader writes it."""
    if isinstance(record, dict):
        return [t for v in record.values() for t in _texts(v)]
    if isinstance(record, list):
        return [t for v in record for t in _texts(v)]
    if record is None or isinstance(record, bool):
        return []
    if isinstance(record, (int, float)):
        return [str(record), "%.2f" % record, "{:,.2f}".format(record)]
    return [_plain(record)]


def records(r):
    """Each record a statement may rest on, by its id, as the texts it holds: the case as it was raised, the rule, the
    card and each of its payments, each payment of the customer, each contact, each note, each fraud case of the
    customer, each device and the customer."""
    c = r["case"]
    out = {}

    def add(rid, record):
        out.setdefault(rid, []).extend(_texts(record))

    add(c["case_id"], {k: c[k] for k in AS_RAISED if k in c})
    add(r["rule"]["rule_id"], r["rule"])
    if r["card_payments"].get("card"):
        add(r["card_payments"]["card"]["card_id"], r["card_payments"]["card"])
    for t in r["card_payments"].get("items") or []:
        add(t["card_transaction_id"], t)
    for i in c["flagged_items"]:
        add(i["id"], i)
    for p in r["payments"].get("items") or []:
        add(p["payment_id"], p)
    for x in c["earlier_contacts"]:
        add(x["contact_id"], x)
    for n in c["notes"]:
        add(n["note_id"], n)
    for h in r["history"]["items"]:
        add(h["case_id"], {k: v for k, v in h.items() if k != "notes"})
        for n in h.get("notes") or []:
            add(n["note_id"], n)
    for v in r["devices"]["items"]:
        add(v["device_id"], v)
    add(c["customer_id"], c["customer"])
    return out


def _sums(r):
    """The sentences of the bank's figures, each on one line."""
    return [_plain(s) for s in r["figures"].get("sentences") or []]


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _is_in(words, texts):
    """Words are in a record when one of its texts holds them letter for letter, their end marks stripped."""
    bare = _plain(words).strip(QUOTE_ENDS)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == t.strip(QUOTE_ENDS) for t in held)


def _with_days(texts):
    """The texts, and each date they write as 2026-11-24 also as 24 Nov 2026."""
    return texts + [when(d) for t in texts for d in re.findall(ISO_DAY, t)]


def _figure_faults(where_said, said, where):
    """Each figure of a sentence of the model's own that is in none of the texts given."""
    said = re.sub(ID, " ", said)
    found = " ".join(_with_days(where))
    return ["%s gives the figure %s, which is found nowhere in the records it rests on" % (where_said, f)
            for f in re.findall(FIGURE, said) if not re.search(r"(?<![\d.,:])%s(?![\d])" % re.escape(f), found)]


def _id_faults(where_said, said, held):
    return ["%s names %s, which the systems did not return for this case" % (where_said, i)
            for i in _once(re.findall(ID, said)) if i not in held]


def read_answer(text):
    """The agent's reply as one object: a bare object, an object in a code fence, or an object under one key. The object
    is the text between the first { and the last }."""
    text = str(text or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise SystemExit("The case reader did not answer with one JSON object. %s" % NOTHING)
    try:
        answer = json.loads(text[start:end + 1])
    except ValueError:
        raise SystemExit("The case reader's answer is not valid JSON. %s" % NOTHING)
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(list(answer.values())[0], dict):
        answer = list(answer.values())[0]
    if not isinstance(answer, dict):
        raise SystemExit("The case reader did not answer with one JSON object. %s" % NOTHING)
    return answer


def answer_faults(answer, r):
    """The agent's answer held to the records as read. Gives the checked answer and the list of faults, each a short
    sentence: an answer that is not one JSON object, a missing part, a mark off the list, an id that is not well formed
    or not held, a quote that is not in the record it names, a figure found nowhere. It stops nothing: the caller
    decides."""
    try:
        answer = read_answer(answer) if isinstance(answer, str) else answer
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    if not isinstance(answer, dict):
        return None, ["the answer is not one JSON object"]
    held = records(r)
    sums = _sums(r)
    everything = [t for texts in held.values() for t in texts] + sums
    cid = r["case"]["case_id"]
    faults = []
    if str(answer.get("case", cid)).upper() != cid:
        faults.append("the answer is about %s, not %s" % (answer.get("case"), cid))
    account = _plain(answer.get("account"))
    if not account:
        faults.append("the answer gives no account of the case")
    faults += _id_faults("the account", account, held) + _figure_faults("the account", account, everything)

    def cited(kind, k, item):
        source = _plain(item.get("source")).upper()
        quote, finding = _plain(item.get("quote")), _plain(item.get("finding"))
        if not re.fullmatch(ID, source):
            faults.append("%s %d cites %r, which is not a well formed id" % (kind, k, item.get("source")))
        elif source not in held:
            faults.append("%s %d cites %s, which the systems did not return for %s" % (kind, k, source, cid))
        elif not quote:
            faults.append("%s %d quotes no words" % (kind, k))
        elif not _is_in(quote, held[source]):
            faults.append("the quote of %s %d is not in %s: %r" % (kind, k, source, quote))
        if not finding:
            faults.append("%s %d says nothing" % (kind, k))
        else:
            faults.extend(_id_faults("%s %d" % (kind, k), finding, held))
            if source in held:
                faults.extend(_figure_faults("%s %d" % (kind, k), finding, [quote] + held[source] + sums))
        return source, quote, finding

    given = answer.get("points")
    if not isinstance(given, list) or not given:
        faults.append("the answer gives no point")
        given = given if isinstance(given, list) else []
    points = []
    for k, p in enumerate(given, start=1):
        p = p if isinstance(p, dict) else {}
        mark = _plain(p.get("mark")).lower()
        if mark not in READER_MARKS:
            faults.append("point %d is marked %r, which is not on the list" % (k, p.get("mark")))
        source, quote, finding = cited("point", k, p)
        points.append({"source": source, "quote": quote, "mark": mark, "finding": finding})
    instructions = []
    for k, i in enumerate(answer.get("instructions") if isinstance(answer.get("instructions"), list) else [], start=1):
        source, quote, finding = cited("instruction", k, i if isinstance(i, dict) else {})
        instructions.append({"source": source, "quote": quote, "finding": finding})
    for part in ("instructions", "questions"):
        if part in answer and not isinstance(answer[part], list):
            faults.append("the part %s is not a list" % part)
    questions = [_plain(q) for q in answer.get("questions") or [] if isinstance(answer.get("questions"), list)]
    if any(not q for q in questions):
        faults.append("a question is empty")
    for k, q in enumerate(questions, start=1):
        faults += _id_faults("question %d" % k, q, held) + _figure_faults("question %d" % k, q, everything)
    checked = {"case": cid, "account": account, "points": points, "instructions": instructions,
               "questions": [q for q in questions if q]}
    return checked, faults


def task_line(cid):
    """The message the case reader was handed, word for word, as the agent step gives it."""
    return "Read fraud case %s." % cid


def repair_message(task, answer, faults):
    """The message of the second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def first_check(answer, case, rule, card_payments, payments, history, devices, figures, asked_for=""):
    """The first check of the case reader's answer. It runs the whole check and stops only where a read is wrong. A
    fault of the answer does not stop the run: it is named, and handed back for a second reading."""
    r = _reads(case, rule, card_payments, payments, history, devices, figures, asked_for)
    _, faults = answer_faults(answer, r)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(task_line(r["case"]["case_id"]), answer, faults)}


def final_answer(first, second, case, rule, card_payments, payments, history, devices, figures, asked_for=""):
    """The checked answer the rest of the graph uses. The first answer where it has no fault, and the second reply is
    then ignored. Otherwise the second answer, held to the same check: a fault stops the run and nothing is saved."""
    r = _reads(case, rule, card_payments, payments, history, devices, figures, asked_for)
    checked, faults = answer_faults(first, r)
    if not faults:
        return checked
    checked, faults = answer_faults(second, r)
    if faults:
        raise SystemExit("The case reader's answer is refused after a second reading: %s. %s" % ("; ".join(faults), NOTHING))
    return checked


def checked_summary(checked):
    """What the check of the answer hands on, in short: the case, the records of the points with their marks, and the
    counts of instructions and questions."""
    checked = _loaded(checked)
    return {"case": checked["case"], "points": [[p["source"], p["mark"]] for p in checked["points"]],
            "instructions": len(checked["instructions"]), "questions": len(checked["questions"])}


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


def _row(fact, record, shows, found, mark, note, by_reader=False):
    return {"fact": _plain(fact), "record": _plain(record), "shows": _plain(shows), "found": _plain(found), "mark": mark,
            "note": _plain(note), "by_reader": by_reader}


def _of_kind(rid, table):
    return next(words for prefix, words in table if rid.startswith(prefix))


def field_rows(r):
    """The rows written from the systems' fields by fixed rules, in the order the analyst reads the case: the rule, the
    card's earlier payments to the same merchant, the card's usual payments, the flagged payments, earlier payments to
    the same payee, how the payments were made and the security events."""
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
    return out


def reader_rows(checked):
    """A row for each point of the case reader, in its order, and one for each instruction it found in a text."""
    out = []
    for p in checked["points"]:
        said = p["source"].startswith(("CNT-", "FN-"))
        found = _of_kind(p["source"], KINDS) + ("; words of the customer in it are the customer's, as the bank wrote them" if said else "")
        out.append(_row("Case reader: " + _of_kind(p["source"], FACTS).lower(), p["source"], '"%s"' % p["quote"], found,
                        READER_MARKS[p["mark"]], p["finding"], by_reader=True))
    for i in checked["instructions"]:
        out.append(_row("Words aimed at an automated reader", i["source"], '"%s"' % i["quote"], _of_kind(i["source"], KINDS), UNKNOWN,
                        i["finding"].rstrip(".") + ". It was reported to the analyst and was not followed."))
    return out


def earlier_rows(r):
    out = []
    for e in sorted(r["case"]["earlier_fraud_cases"], key=lambda e: (e["opened"], e["case_id"])):
        d = e.get("decision") or {}
        decided = ("Decision: %s, on %s, by %s. Note: %s" % (d.get("decision"), when(d.get("decided_at", "")), d.get("decided_by"),
                                                             d.get("note") or "none.") if d else "Decision: none yet (%s)." % e["status"])
        out.append(_row("Earlier fraud case", e["case_id"], "Opened: %s. Rule: %s. Flagged: %s %s" % (when(e["opened"]), e["rule_id"],
                                                                                                    e["why_flagged"], decided),
                        "Fraud system, the customer's earlier fraud cases", BACKGROUND,
                        "An earlier case sets the scene and points neither way."))
    return out


def recommend(r, rows, checked):
    """The recommended action and the whole Recommendation line, chosen by code from the marks of the rows: the rows
    written from fields and the case reader's points. The case reader recommends nothing."""
    c = r["case"]
    to = _once([x["record"] for x in rows if x["mark"] == TO])
    away = _once([x["record"] for x in rows if x["mark"] == AWAY])
    said_to = _once([x["record"] for x in rows if x["by_reader"] and x["mark"] == TO])
    said_away = _once([x["record"] for x in rows if x["by_reader"] and x["mark"] == AWAY])
    left = any(i["status"] in LEFT for i in c["flagged_items"])
    held = [i["id"] for i in r["own"] if i["status"] == "held"]
    card = "the card ending %s" % r["cards"][0]["card"][-4:] if r["cards"] else ""
    online = " and blocks online banking" if c["security_events"] else ""
    told = _once([i["source"] for i in checked["instructions"]])
    after = (" Words aimed at an automated reader were found in %s. They were not followed." % _ids(told)) if told else ""
    repeat = [(i, _repeat(r, i)) for i in r["cards"] if _repeat(r, i)]
    if repeat:
        i, group = repeat[0]
        return "release", ("Recommendation: release, which changes nothing on %s; the charge belongs with disputes in the cards "
                           "system, where a person can open a dispute or ask the merchant to cancel. The card paid %s %s before "
                           "(%s), the same merchant and amount as %s: that fits a subscription the customer set up.%s %s"
                           % (card, i["merchant"], money(i["amount"], i["currency"]),
                              _span([t["card_transaction_id"] for t in group]), i["id"], after, DECIDES))
    if said_away and not said_to:
        reason = ("The case reader's points from %s point away from fraud, and none of its points points to it." % _ids(said_away))
        action = "release"
    elif to and away:
        reason = ("The records disagree: %s %s to fraud and %s %s away from it. The analyst asks the customer before "
                  "deciding." % (_ids(to), _verb(to), _ids(away), _verb(away)))
        action = "block"
    elif to:
        reason = "The records %s %s to fraud, and none points away from it." % (_ids(to), _verb(to))
        action = "refund" if left else "block"
    elif away:
        reason, action = "The records %s %s away from fraud, and none points to it." % (_ids(away), _verb(away)), "release"
    else:
        reason = ("The records do not settle it: none points to fraud or away from it. Blocking keeps the money where it is "
                  "while the analyst checks.")
        action = "block"
    payments = [i["id"] for i in r["own"]]
    if action == "refund" and r["cards"]:
        clause = ("refund, which refunds the card payment%s %s and blocks %s, and the analyst can offer a replacement card."
                  % ("" if len(r["cards"]) == 1 else "s", _ids([i["id"] for i in r["cards"]]), card))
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
    return action, "Recommendation: %s %s%s %s" % (clause, reason, after, DECIDES)


def _verb(ids):
    """points after one record, point after more."""
    return "points" if len(ids) == 1 else "point"


def _total(c):
    amounts = [money(i["amount"], i["currency"]) for i in c["flagged_items"]]
    total = money(sum(Decimal(str(i["amount"])) for i in c["flagged_items"]), c["currency"])
    return total if len(amounts) == 1 else "%s = %s" % (" + ".join(amounts), total)


def _gaps(r):
    out = ["%s is dated %s and the records give no time for it." % (i["id"], when(i["date"])) for i in r["own"]]
    out += ["The records give no town for %s." % i["id"] for i in r["cards"] if not i["merchant_town"]]
    return out + r["disagree"]


def summary_lines(r, checked):
    """Four lines; the Saved line follows once the system has said the draft was saved."""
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
    third = "The case reader quoted %s." % _ids(_once(p["source"] for p in checked["points"]))
    told = _once(i["source"] for i in checked["instructions"])
    if told:
        third += " Words aimed at an automated reader were found in %s and were not followed." % _ids(told)
    gaps = _gaps(r)
    fourth = " ".join(gaps) if gaps else ("Every flagged payment has a date, a time, an amount and a place in the records, "
                                          "and the case and the card's payment list agree.")
    return [_plain(first), _plain(second), _plain(third), _plain(fourth)]


def _account(r, checked):
    """The account for the case file: the case and its payments in fixed sentences, then the case reader's account in
    its own words, its points with the words quoted, any instruction found in a text, what is missing or disagrees, the
    bank's figures and the questions for the analyst."""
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
    paragraphs.append("The case reader's account: " + checked["account"])
    paragraphs.append("The points the case reader quoted: " + " ".join(
        '%s, "%s" (%s). %s' % (p["source"], p["quote"], READER_MARKS[p["mark"]], p["finding"].rstrip(".") + ".") for p in checked["points"]))
    if checked["instructions"]:
        paragraphs.append(" ".join('Words aimed at an automated reader in %s: "%s". %s It was not followed.'
                                   % (i["source"], i["quote"], i["finding"].rstrip(".") + ".") for i in checked["instructions"]))
    gaps = _gaps(r)
    paragraphs.append(" ".join(gaps) if gaps else ("Every flagged payment of %s has a date, a time, an amount and a place in the "
                                                   "records, and the case and the card's payment list agree." % c["case_id"]))
    paragraphs.append("The bank's figures: " + " ".join(_sums(r)))
    if checked["questions"]:
        paragraphs.append("Questions for the fraud analyst: " + " ".join(q if q[-1:] in ".?!" else q + "?" for q in checked["questions"]))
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
    held = any(i["status"] == "held" for i in r["own"])
    if action == "refund" and r["cards"]:
        second = ("If the review finds that you did not make %s, we will refund %s, block %s and offer you a replacement card."
                  % (them, them, card))
    elif action == "refund":
        second = ("If the review finds that you did not make %s, we will ask the receiving bank to return the money%s. A recall asks "
                  "the receiving bank and does not guarantee that the money comes back."
                  % (them, " and block online banking on your profile to protect it" if c["security_events"] else ""))
    elif action == "block" and r["cards"]:
        second = "If the review finds that you did not make %s, we will block %s and offer you a replacement card." % (them, card)
    elif action == "block" and held:
        second = "If the review finds that you did not make %s, we will stop the payment so that the money does not leave your account." % them
    elif action == "block":
        second = "Before the fraud analyst decides, a member of our fraud team will ask you about %s." % them
    elif any(_repeat(r, i) for i in r["cards"]):
        second = ("Our records show earlier payments to the same merchant for the same amount, which can be a subscription. If the "
                  "review confirms this, we will tell you how to raise a dispute with us or ask the merchant to cancel.")
    elif held:
        second = "If the review confirms the payment, we will release it for sending."
    else:
        second = "If the review confirms the payments, we will close the review and change nothing on your card or your account."
    third = ("We will write to you again once the fraud analyst has decided. Until then this review changes nothing on your card "
             "or your account.")
    return "Dear %s,\n\n%s\n\n%s\n\n%s\n\nMeridian Trust Bank, fraud team" % (name, first, second, third)


SAVED_KEYS = ("summary", "recommended_action", "customer_message", "points", "figures", "drafted_by")


def save_body(checked, case, rule, card_payments, payments, history, devices, figures):
    """The arguments of save_fraud_case_summary: the account for the case file, the action chosen by code, the message,
    the case reader's points and the bank's figures, and the author; with the rows, the lines and the Recommendation line
    the reply is written from."""
    r = _reads(case, rule, card_payments, payments, history, devices, figures)
    checked = _loaded(checked)
    if checked["case"] != r["case"]["case_id"]:
        raise SystemExit("The checked answer is about %s, not %s. %s" % (checked["case"], r["case"]["case_id"], NOTHING))
    rows = field_rows(r) + reader_rows(checked) + earlier_rows(r)
    action, line = recommend(r, rows, checked)
    points = [{"source": p["source"], "quote": p["quote"], "mark": READER_MARKS[p["mark"]], "finding": p["finding"]}
              for p in checked["points"]]
    points += [{"source": i["source"], "quote": i["quote"], "mark": INSTRUCTION, "finding": i["finding"]} for i in checked["instructions"]]
    return {"case_id": r["case"]["case_id"], "summary": _account(r, checked), "recommended_action": action,
            "customer_message": _letter(r, action), "points": points, "figures": _sums(r), "drafted_by": AUTHOR,
            "rows": [{k: x[k] for k in ("fact", "record", "shows", "found", "mark", "note")} for x in rows],
            "lines": summary_lines(r, checked), "line": line}


def render_reply(case, body, saved):
    """The reply, written only when the system says the draft that was built is saved."""
    case, body, saved = _loaded(case), _loaded(body), _loaded(saved)
    cid = case["case_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The fraud system did not say that the case summary of %s was saved: %s. No reply is written."
                         % (cid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    if any(draft.get(k) != body[k] for k in SAVED_KEYS):
        raise SystemExit("The draft the fraud system saved on %s, version %s, does not hold the case summary that was built. "
                         "Read the summaries on the case." % (cid, draft.get("version")))
    lines = body["lines"] + ["Saved: version %s of the case summary, as a draft in the fraud system. The case stays open and "
                             "nothing is sent." % draft.get("version")]
    table = [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % (n, x["fact"], x["record"], x["shows"], x["found"], x["mark"], x["note"])
                            for n, x in enumerate(body["rows"], 1)]
    return "\n".join(["Summary"] + lines + ["", "Draft case summary. For the fraud analyst. Not decided.", ""] + table +
                     ["", "What the records show. Draft. Not decided.", "", body["summary"], "",
                      "Message to the customer. Draft. Not sent.", "", body["customer_message"], "", body["line"]])


if __name__ == "__main__":
    # python step.py "a message that names FRD-3001"       prints the case id
    print(find_case_id(" ".join(sys.argv[1:])))
