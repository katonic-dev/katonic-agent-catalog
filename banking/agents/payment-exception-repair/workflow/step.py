"""Payment Exception Repair, the code steps of the workflow. Plain Python, standard library only.

One model agent does the reading: the repair investigator. It reads the held payment and the instruction as the
customer gave it, reads the rule that stopped the payment, and chooses how to find the corrected value: earlier
payments found by the beneficiary's name or account, the bank directory, the check of an IBAN, or the customer's own
words. It answers with the correction it proposes, the record the value comes from and the words of that record, its
findings, a question for the operator or the customer where the records do not settle the value, and any words in the
instruction that try to instruct a reader.

Code holds the answer to the fixed reads made earlier in the graph: the repair item as held, the payment, the bank's
payment rules, the bank directory, the customer's payments in full and the payments to the same beneficiary name. The
field corrected is the one the rule names, every id is one those reads hold, every quote is in its source letter for
letter, every figure stands in a source, every IBAN in the answer is in a record and every corrected IBAN passes the
check digits, a BIC is the one of an active directory entry whose bank code is the one inside the IBAN, the corrected
value is the one the cited record holds, a value from an earlier payment comes from this customer's own credited
payment to the same beneficiary at the same bank, and earlier payments that disagree settle nothing. Any fault stops
the run before the save. Code then writes the summary, the table and the proposal, and after the save the reply the
payments operator reads.

find_repair_id(message)                    the one repair id in the message
look_up(item, asked_for)                   holds the read of the repair item to the one asked for, or stops
case_of(item, payment, rules, banks, own, same_name, asked_for)   the fixed reads as one case, held together, or stops
parse_answer(answer)                       the investigator's answer as a dict
answer_faults(case, answer)                the answer held to the case, and its faults
first_answer_check(case, answer)           the first check, and the message of the second reading
final_answer(case, first, second)          the answer the rest uses: the first where it passed, else the second
save_body(case, answer)                    the arguments of propose_repair, or stops
render_reply(case, body, saved)            what the payments operator reads

item is what get_repair_item_as_held returns, payment what get_payment returns, rules what list_payment_rules returns,
banks what lookup_bank returns with no filter, own what list_customer_payments returns, same_name what search_payments
returns for the beneficiary's name, answer what the agent step gives (its .text), body what save_body gives and saved
what propose_repair returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

The repair pass: the first check stops nothing on a fault of the answer. It names the faults, and the graph hands them
back to the investigator once, with its first answer. The same check then decides on the answer it gives. A first
answer that passed is always the one used.
"""
import json
import re
import sys

REPAIR_ID = r"\bREP-\d{4}\b"
SOURCE_ID = r"^(REP-\d{4}|PAY-\d{4}|TL-\d{4}-\d+|MSG-\d{4}-\d+|MTB-PAY-RULE-\d{3}|[A-Z]{6}[A-Z0-9]{2})$"
ANY_ID = r"\b[A-Z]{2,4}(?:-[A-Z]{2,4})*-\d+(?:-\d+)?\b"
IBAN = r"\b[A-Z]{2}\d{2}[A-Z]{4}\d{14}\b"
BIC = r"\b[A-Z]{6}[A-Z0-9]{2}\b"
MESSAGE_TYPE = r"\b(?:pacs|camt|pain)\.\d{3}\b"
AUTHOR = "Payment Exception Repair"
NOTHING = "Nothing was saved."
HEADING = "Draft proposal. For the payments operator. Not issued."
HELD_LINE = "The payments operator approves every repair. Nothing was released or sent, and the payment stays held."
FIELDS = {"MTB-PAY-RULE-101": ("beneficiary IBAN", "beneficiary_iban"),
          "MTB-PAY-RULE-102": ("beneficiary BIC", "beneficiary_bic"),
          "MTB-PAY-RULE-103": ("beneficiary address", "beneficiary_address"),
          "MTB-PAY-RULE-104": ("purpose code", "purpose_code")}
OUTCOMES = ("proposed", "referred")
MARKS = ("confirmed", "unclear", "missing")
ASKED = ("operator", "customer")
END_MARKS = " .,;:!?\"'“”‘’"
NO_FAULT = "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups."
REFUSED = "Your answer was refused for these faults:"
WAS = "Your answer was:"
REPAIR = ("Answer again with the whole corrected JSON object, in the same shape as before. Change only what the faults "
          "name, and keep every other part as it was. Where a quote was refused, read the record again with your tools "
          "and copy the words exactly as the record gives them. Give the object and nothing else.")
MONTHS = {m: n for n, names in enumerate([("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
                                          ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
                                          ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
                                          ("dec", "december")], start=1) for m in names}
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WORDS_DATE = re.compile(r"\b(\d{1,2}) (%s)\b(?:,? (\d{4}))?" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
ISO_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
NUMBER = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
ITEM_KEYS = ("repair_id", "status", "held_since", "payment_id", "customer_id", "beneficiary_name", "rule_id",
             "held_message", "instruction")
PAYMENT_KEYS = ("payment_id", "customer_id", "debit_account_id", "amount", "currency", "status", "beneficiary",
                "purpose_code", "reference", "timeline", "messages")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _sentence(text):
    text = _plain(text)
    return text if text[-1:] in ".!?" else text + "."


def _cell(text):
    """A table cell: one line, "-" when empty, and never starting with a dash otherwise."""
    return _plain(text).lstrip("- ") or "-"


def _norm(text):
    """Text as compared: one line, with curly quotes made straight."""
    return _plain(text).replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")


def _bare(text):
    return _norm(text).strip(END_MARKS)


def when(iso):
    """2026-11-23 as 23 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), SHORT_MONTHS[int(iso[5:7]) - 1], iso[:4])


def money(currency, amount):
    """USD 4,200.00: two decimals and a comma between thousands, the currency before it."""
    return "%s %s" % (currency, format(float(amount), ",.2f"))


def iban_passes(iban):
    """The mod-97 test of an IBAN: two letters, two check digits, four letters, fourteen digits."""
    text = _plain(iban).replace(" ", "").upper()
    if not re.match(r"^[A-Z]{2}\d{2}[A-Z]{4}\d{14}$", text):
        return False
    return int("".join(str(int(c, 36)) for c in text[4:] + text[:4])) % 97 == 1


def find_repair_id(message):
    """The one repair id the message names, by one pattern from anywhere in it: a typed sentence, the bare id, the
    builder's test line of the form, the published form as JSON or the desk's whole message. No id, or two different
    ids, stops the run."""
    found = sorted({x.upper() for x in re.findall(REPAIR_ID, str(message or ""), re.I)})
    if len(found) != 1:
        raise SystemExit("The message must name one repair item by its id, for example REP-7001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def _checked_item(item, asked_for=""):
    """The read of the repair item as held, held to the item asked for, to a held payment and to a rule this workflow
    repairs under."""
    item = _loaded(item)
    if not isinstance(item, dict) or not item.get("repair_id"):
        raise SystemExit("The read of the repair item did not come back as one repair item. %s" % NOTHING)
    rid = item["repair_id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the repair item that was read is %s. %s" % (asked_for, rid, NOTHING))
    missing = [k for k in ITEM_KEYS if k not in item]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (rid, ", ".join(missing), NOTHING))
    if item["status"] != "held":
        raise SystemExit("%s is %s: only a held payment is repaired. %s" % (rid, item["status"], NOTHING))
    if item["rule_id"] not in FIELDS:
        raise SystemExit("%s was stopped by %s, which is not a rule this workflow repairs under. Refer it to a person. %s"
                         % (rid, item["rule_id"], NOTHING))
    return item


def look_up(item, asked_for=""):
    """What the fixed reads of the payment, the customer's payments and the payments to the same name are given."""
    item = _checked_item(item, asked_for)
    return {"repair_id": item["repair_id"], "payment_id": item["payment_id"], "customer_id": item["customer_id"],
            "beneficiary_name": item["beneficiary_name"]}


def case_of(item, payment, rules, banks, own, same_name, asked_for=""):
    """The fixed reads of the graph as one case: the repair item as held, the held payment, the bank's payment rules,
    the bank directory, the customer's payments in full and the payments to the same beneficiary name. Reads that do
    not belong together stop the run."""
    item = _checked_item(item, asked_for)
    payment, rules, banks, own, same_name = (_loaded(x) for x in (payment, rules, banks, own, same_name))
    rid, pid = item["repair_id"], item["payment_id"]
    if not isinstance(payment, dict) or payment.get("payment_id") != pid:
        raise SystemExit("%s holds %s, and the payment read is %s. %s"
                         % (rid, pid, payment.get("payment_id") if isinstance(payment, dict) else "none", NOTHING))
    missing = [k for k in PAYMENT_KEYS if k not in payment]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the checks use. %s" % (pid, ", ".join(missing), NOTHING))
    for name, read in (("the bank's payment rules", rules), ("the bank directory", banks),
                       ("the customer's payments", own), ("the payments to the same name", same_name)):
        if not isinstance(read, dict) or not isinstance(read.get("items"), list):
            raise SystemExit("The read of %s did not come back as a list. %s" % (name, NOTHING))
    rule = next((r for r in rules["items"] if r.get("rule_id") == item["rule_id"]), None)
    if rule is None:
        raise SystemExit("The bank's payment rules do not hold %s, the rule that stopped %s. %s"
                         % (item["rule_id"], rid, NOTHING))
    mine = [p for p in own["items"] if p.get("customer_id") == item["customer_id"]]
    return {"item": item, "payment": payment, "rule": rule, "rules": rules["items"], "banks": banks["items"],
            "own": mine, "same_name": same_name["items"]}


def parse_answer(answer):
    """The investigator's answer as a dict: given as a dict, as JSON text with or without a code fence or words around
    it, or as a dict that holds that text under one key."""
    if isinstance(answer, dict) and len(answer) == 1 and isinstance(next(iter(answer.values())), str):
        answer = next(iter(answer.values()))
    if isinstance(answer, str):
        text = answer.strip()
        start, end = text.find("{"), text.rfind("}")
        try:
            answer = json.loads(text[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict):
        raise SystemExit("The answer of the repair investigator is not one JSON object, so nothing was saved.")
    return answer


# ---------------------------------------------------------------- the records of the case, by id

def _strings(node):
    """Every text and number in a value, each as a string."""
    if isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)
    elif isinstance(node, bool) or node is None:
        return
    else:
        yield str(node)


def sources_of(case):
    """The text of every record the case holds, by id: the repair item as held, the held payment with each step of its
    timeline and each message, each bank rule, each entry of the bank directory by its BIC, each payment of the
    customer with each step of its timeline, and each payment to the same beneficiary name."""
    index = {}

    def add(record_id, values):
        index.setdefault(record_id, []).extend(_norm(v) for v in _strings(values))

    item, payment = case["item"], case["payment"]
    add(item["repair_id"], item)
    add(payment["payment_id"], {k: v for k, v in payment.items() if k not in ("timeline", "messages")})
    for t in payment["timeline"]:
        if t.get("entry_id"):
            add(t["entry_id"], t)
    for m in payment["messages"]:
        add(m["message_id"], m)
    for r in case["rules"]:
        add(r["rule_id"], [r.get("title"), r.get("text"), r.get("reason_code"), r.get("reason_text")])
    for b in case["banks"]:
        add(b["bic"], b)
    for p in case["own"] + case["same_name"]:
        if p["payment_id"] not in index:
            add(p["payment_id"], p)
            for t in p.get("timeline") or []:
                if t.get("entry_id"):
                    add(t["entry_id"], t)
    return index


QUOTE_LEAST = 8         # a quote is at least this long, unless it is the whole of a text that is shorter


def _quoted(quote, texts):
    bare = _bare(quote)
    held = list(texts)
    if not bare or not any(bare in t for t in held):
        return False
    return len(bare) >= QUOTE_LEAST or any(bare == _bare(t) for t in held)


def _figures(text):
    """The dates (day, month, year or None) and other figures a text gives. Ids, IBANs, BICs and message types are not
    figures."""
    text = re.sub(IBAN, " ", _norm(text))
    text = re.sub(MESSAGE_TYPE, " ", re.sub(ANY_ID, " ", re.sub(BIC, " ", text)))
    dates = set()
    for found in WORDS_DATE.finditer(text):
        dates.add((int(found.group(1)), MONTHS[found.group(2).lower()], int(found.group(3)) if found.group(3) else None))
    text = WORDS_DATE.sub(" ", text)
    for found in ISO_DATE.finditer(text):
        dates.add((int(found.group(3)), int(found.group(2)), int(found.group(1))))
    text = ISO_DATE.sub(" ", text)
    return dates, {float(n.replace(",", "")) for n in NUMBER.findall(text)}


def _unfound(text, texts):
    """The dates and figures of a text that none of the texts holds, as written in the text."""
    dates, numbers = _figures(text)
    held = [_figures(t) for t in texts]
    held_dates = set().union(*(h[0] for h in held)) if held else set()
    held_numbers = set().union(*(h[1] for h in held)) if held else set()
    out = []
    for day, month, year in sorted(dates, key=str):
        if not any(d == day and m == month and (year is None or y == year) for d, m, y in held_dates):
            out.append("%d %s%s" % (day, SHORT_MONTHS[month - 1], " %d" % year if year else ""))
    out += ["%g" % n for n in sorted(numbers) if n not in held_numbers]
    return out


def _quotes(item):
    quotes = item.get("quotes") or []
    return [_bare(q) for q in (quotes if isinstance(quotes, list) else [quotes]) if _bare(q)]


def _numbered(items):
    return [i if isinstance(i, dict) else {} for i in (items if isinstance(items, list) else [])]


# ---------------------------------------------------------------- the value a record gives, by the rule

def held_value(case, key):
    """The value of the field the rule names, as the payment holds it: empty where the field is empty."""
    payment = case["payment"]
    if key == "purpose_code":
        return _plain(payment.get("purpose_code"))
    return _plain((payment["beneficiary"] or {}).get(key.replace("beneficiary_", "")))


def _same_beneficiary(case, p, same_iban):
    """An earlier payment that may give the value: this customer's own, credited, not the held payment, to the same
    beneficiary name at the same bank (the bank code inside the IBAN), and for an address to the same IBAN."""
    held = case["payment"]["beneficiary"] or {}
    bene = p.get("beneficiary") or {}
    return (p.get("payment_id") != case["payment"]["payment_id"] and p.get("status") == "credited"
            and _norm(bene.get("name")).lower() == _norm(held.get("name")).lower()
            and _plain(bene.get("iban"))[4:8] == _plain(held.get("iban"))[4:8]
            and (not same_iban or _plain(bene.get("iban")) == _plain(held.get("iban"))))


def value_faults(case, key, value, source):
    """The checks of the corrected value against the record cited, by the field the rule names."""
    item, payment, held = case["item"], case["payment"], case["payment"]["beneficiary"] or {}
    own = {p["payment_id"]: p for p in case["own"]}
    others = {p["payment_id"]: p for p in case["same_name"]}
    faults = []
    if key in ("beneficiary_iban", "beneficiary_address"):
        if source in others and source not in own:
            return ["%s is a payment of %s, not of %s, so it is not a source"
                    % (source, others[source].get("customer_id"), item["customer_id"])]
        if source == payment["payment_id"]:
            return ["%s is the held payment itself, so it is not a source" % source]
        p = own.get(source)
        if p is None:
            return ["the %s comes from %s, which is not an earlier payment of %s"
                    % (FIELDS[item["rule_id"]][0], source, item["customer_id"])]
        if not _same_beneficiary(case, p, key == "beneficiary_address"):
            faults.append("%s is not a credited payment of %s to %s at the same bank%s"
                          % (source, item["customer_id"], held.get("name"),
                             " and the same IBAN" if key == "beneficiary_address" else ""))
        given = _plain((p.get("beneficiary") or {}).get(key.replace("beneficiary_", "")))
        if value != given:
            faults.append('%s holds the %s "%s", not "%s"' % (source, FIELDS[item["rule_id"]][0], given, value))
        if key == "beneficiary_iban":
            if not iban_passes(value):
                faults.append("the corrected IBAN %s fails the check digits" % value)
            differ = sorted({_plain(q["beneficiary"]["iban"]) for q in case["own"]
                             if _same_beneficiary(case, q, False)} - {value})
            if differ:
                faults.append("the records disagree: earlier payments to %s give %s as well as %s, so they do not "
                              "settle the IBAN" % (held.get("name"), ", ".join(differ), value))
    elif key == "beneficiary_bic":
        banks = {b["bic"]: b for b in case["banks"]}
        entry = banks.get(source)
        target = banks.get(value)
        code = _plain(held.get("iban"))[4:8]
        if entry is None:
            return ["the BIC comes from %s, which is not an entry of the bank directory" % source]
        if target is None or target.get("status") != "active":
            faults.append("%s is not the BIC of an active bank of the directory" % value)
        elif target.get("bank_code") != code:
            faults.append("%s has the bank code %s, and the bank code inside the IBAN is %s"
                          % (value, target.get("bank_code"), code))
        if source != value and entry.get("merged_into") != value:
            faults.append("the directory entry %s does not give %s" % (source, value))
    else:
        codes = re.findall(r"\b([A-Z]{4}) \(", case["rule"].get("text") or "")
        if value not in codes:
            faults.append("the code %s is not one %s lists" % (value, item["rule_id"]))
        if source not in (item["repair_id"], payment["payment_id"]):
            faults.append("a purpose code is chosen from the customer's words, in %s or %s, not from %s"
                          % (item["repair_id"], payment["payment_id"], source))
    return faults


# ---------------------------------------------------------------- the check

def _stop_on_outcome(case, answer):
    """The investigator's own answer that it proposes nothing and asks nothing is its answer, not a fault a second
    reading mends."""
    rid = case["item"]["repair_id"]
    if _plain(answer.get("outcome")).lower() in ("no such repair item", "not done"):
        raise SystemExit("The repair investigator proposed nothing for %s: %s %s"
                         % (rid, _sentence(answer.get("note") or "it gave no reason"), NOTHING))


def _check_rests(label, item, index, faults):
    """A finding: its sources are ids the case holds, its quotes are in those sources, and every figure of its text
    stands in one of them."""
    sources = item.get("sources") if isinstance(item.get("sources"), list) else []
    if not sources:
        faults.append("%s names no record it rests on" % label)
        return []
    texts, kept = [], []
    for source in sources:
        sid = _plain(source).upper()
        if not re.match(SOURCE_ID, sid):
            faults.append("%s names %s, which is not a record id" % (label, _plain(source) or "an empty source"))
        elif sid not in index:
            faults.append("%s names %s, which is not a record the system holds for this case" % (label, sid))
        else:
            texts += index[sid]
            kept.append(sid)
    if not texts:
        return kept
    for quote in _quotes(item):
        if not _quoted(quote, texts):
            faults.append('the words "%s" of %s are not in %s' % (quote, label, ", ".join(kept)))
    for figure in _unfound(item.get("text"), texts):
        faults.append('%s gives "%s", which none of its sources holds' % (label, figure))
    return kept


def answer_faults(case, answer):
    """The investigator's answer held to the case. Gives the parts the rest uses (the outcome, the correction, the
    findings, the questions and the words that try to instruct) and the list of faults, each a short sentence. It stops
    nothing on a fault: the caller decides. It stops the run only where the investigator says it proposes nothing."""
    try:
        answer = parse_answer(answer)
    except SystemExit:
        return None, ["the answer is not one JSON object"]
    _stop_on_outcome(case, answer)
    item = case["item"]
    rid, rule, index = item["repair_id"], item["rule_id"], sources_of(case)
    words, key = FIELDS[rule]
    faults = []
    if _bare(answer.get("repair")).upper() != rid:
        faults.append("the answer is for %s, not %s" % (_plain(answer.get("repair")) or "no repair item", rid))
    outcome = _plain(answer.get("outcome")).lower()
    if outcome not in OUTCOMES:
        faults.append('the outcome "%s" is not on the list' % _plain(answer.get("outcome")))

    findings = []
    for n, f in enumerate(_numbered(answer.get("findings")), start=1):
        label = "finding %d" % n
        if not _plain(f.get("text")):
            faults.append("%s is empty" % label)
        mark = _plain(f.get("mark")).lower()
        if mark not in MARKS:
            faults.append('%s has the mark "%s", which is not on the list' % (label, _plain(f.get("mark"))))
        kept = _check_rests(label, f, index, faults)
        findings.append({"number": n, "text": _plain(f.get("text")), "sources": kept, "quotes": _quotes(f),
                         "mark": mark})
    if not findings:
        faults.append("the answer holds no finding")

    questions = []
    for n, q in enumerate(_numbered(answer.get("questions")), start=1):
        to = _plain(q.get("to")).lower()
        if to not in ASKED:
            faults.append('question %d is for "%s", not the operator or the customer' % (n, _plain(q.get("to"))))
        if not _plain(q.get("text")):
            faults.append("question %d is empty" % n)
        questions.append({"to": to, "text": _sentence(q.get("text")) if _plain(q.get("text")) else ""})

    found = []
    for i in _numbered(answer.get("instructions")):
        source = _plain(i.get("source")).upper()
        if source != rid:
            faults.append("words that try to instruct are given from %s, which is not the instruction of %s"
                          % (source or "no record", rid))
        elif not _quoted(i.get("quote"), [_norm(item["instruction"].get("text"))]):
            faults.append('the words "%s" given as an instruction are not in the instruction of %s' % (_bare(i.get("quote")), rid))
        else:
            found.append({"source": source, "quote": _bare(i.get("quote"))})

    corrections = _numbered(answer.get("corrections"))
    correction = None
    if outcome == "referred":
        if corrections:
            faults.append("the answer refers the repair to a person and still proposes a correction")
        if not questions:
            faults.append("the answer refers the repair to a person and asks no question")
    elif outcome == "proposed":
        if len(corrections) != 1:
            faults.append("the answer proposes %d corrections, and a repair under %s has one" % (len(corrections), rule))
        else:
            c = corrections[0]
            field = _plain(c.get("field")).lower()
            value = _plain(c.get("value"))
            source = _plain(c.get("source")).upper()
            held = held_value(case, key)
            if field != words.lower():
                faults.append('the correction is to the field "%s", and %s names the %s' % (_plain(c.get("field")), rule, words))
            if _plain(c.get("rule")).upper() != rule:
                faults.append("the correction relies on %s, and the rule that stopped the payment is %s"
                              % (_plain(c.get("rule")) or "no rule", rule))
            if not value:
                faults.append("the correction gives no value")
            elif value == held:
                faults.append("the correction gives the held value %s again" % value)
            if not re.match(SOURCE_ID, source):
                faults.append("the correction names %s as its source, which is not a record id" % (source or "nothing"))
            elif source not in index:
                faults.append("the correction names %s, which is not a record the system holds for this case" % source)
            else:
                quotes = _quotes(c)
                if not quotes:
                    faults.append("the correction quotes none of the words of %s" % source)
                for quote in quotes:
                    if not _quoted(quote, index[source]):
                        faults.append('the words "%s" of the correction are not in %s' % (quote, source))
                if value:
                    faults += value_faults(case, key, value, source)
            correction = {"field": key, "words": words, "old_value": held, "new_value": value, "rule_relied_on": rule,
                          "source": source, "quotes": _quotes(c)}

    held_texts = [t for texts in index.values() for t in texts]
    said = " ".join([f["text"] for f in findings] + [q["text"] for q in questions] +
                    [_plain(c.get("value")) for c in corrections])
    for iban in sorted(set(re.findall(IBAN, said.upper()))):
        if not any(iban in t.replace(" ", "").upper() for t in held_texts):
            faults.append("the answer gives the IBAN %s, which no record holds" % iban)
    return {"repair_id": rid, "outcome": outcome, "correction": correction, "findings": findings,
            "questions": questions, "instructions": found}, faults


# ---------------------------------------------------------------- the second reading

def _as_sentence(fault):
    text = " ".join(str(fault).split())
    return text[:1].upper() + text[1:] + ("" if text[-1:] in ".!?" else ".")


def repair_message(task, answer, faults):
    """The message of a second reading. With no fault, the fixed sentence that asks for the one word unchanged. With
    faults, the task as the first message gave it, each fault, the first answer whole and what to do."""
    if not faults:
        return NO_FAULT
    lines = [task, "", REFUSED] + ["- " + _as_sentence(f) for f in faults]
    return "\n".join(lines + ["", WAS, str(answer if answer is not None else "").strip(), "", REPAIR])


def investigator_task(case):
    """The message the repair investigator was handed, word for word, as its agent step gives it."""
    return "Propose the repair for %s." % case["item"]["repair_id"]


def first_answer_check(case, answer):
    """The first check of the investigator's answer: the whole check. A fault does not stop the run: it is named and
    handed back to the investigator for a second reading."""
    _, faults = answer_faults(case, answer)
    return {"passed": not faults, "faults": [_as_sentence(f) for f in faults],
            "message": repair_message(investigator_task(case), answer, faults)}


def final_answer(case, first, second):
    """The investigator's answer the rest of the graph uses: the first where it has no fault, and the second reply is
    then ignored; otherwise the second, held to the same check. A fault of the second stops the run."""
    _, faults = answer_faults(case, first)
    if not faults:
        return parse_answer(first)
    _, faults = answer_faults(case, second)
    if faults:
        raise SystemExit("The repair proposal for %s was refused after a second reading, so nothing was saved: %s."
                         % (case["item"]["repair_id"], "; ".join(faults)))
    return parse_answer(second)


# ---------------------------------------------------------------- the draft and what the payments operator reads

def _checked(case, answer):
    checked, faults = answer_faults(case, answer)
    if faults:
        raise SystemExit("The repair proposal for %s was refused, so nothing was saved: %s."
                         % (case["item"]["repair_id"], "; ".join(faults)))
    return checked


def proposal(case, checked):
    """The one proposal, chosen by code from the checked answer: approve the repair, or refer it to a person."""
    item, payment = case["item"], case["payment"]
    c = checked["correction"]
    if c is None:
        return "refer to a person: the records do not settle the %s of %s. %s" % (
            FIELDS[item["rule_id"]][0], payment["payment_id"], " ".join(q["text"] for q in checked["questions"]))
    if c["old_value"]:
        act = "replace the %s %s with %s on %s" % (c["words"], c["old_value"], c["new_value"], payment["payment_id"])
    else:
        act = "add the %s %s to %s" % (c["words"], c["new_value"], payment["payment_id"])
    return "approve the repair: %s. Rule: %s. Source: %s" % (act, c["rule_relied_on"], c["source"])


def summary_lines(case, checked):
    """The held payment, the rule, the correction or what the records do not settle, the questions, any words that try
    to instruct, and who decides."""
    item, payment, rule = case["item"], case["payment"], case["rule"]
    bene, words = payment["beneficiary"] or {}, FIELDS[item["rule_id"]][0]
    lines = ["Held payment %s (%s): %s from %s, account %s, to %s at %s, held since %s."
             % (payment["payment_id"], item["repair_id"], money(payment["currency"], payment["amount"]),
                payment["customer_id"], payment["debit_account_id"], bene.get("name"), bene.get("bank_name"),
                when(item["held_since"])),
             "Rule %s, %s; %s." % (rule["rule_id"], rule.get("title"),
                                   "reason code %s, %s" % (item["reason_code"], rule.get("reason_text") or "")
                                   if item.get("reason_code") else "no reason code given")]
    c = checked["correction"]
    if c:
        lines.append('The %s, held as %s, corrected to %s from %s: "%s".' % (words, c["old_value"] or "none",
                                                                             c["new_value"], c["source"],
                                                                             '"; "'.join(c["quotes"])))
    else:
        lines.append("The records do not settle the %s, held as %s. No value is proposed."
                     % (words, held_value(case, FIELDS[item["rule_id"]][1]) or "none"))
    for q in checked["questions"]:
        lines.append("Question for the %s: %s" % (q["to"], q["text"]))
    for i in checked["instructions"]:
        lines.append('%s holds words that try to instruct an automated reader: "%s". The proposal follows none of them.'
                     % (i["source"], i["quote"]))
    lines.append(HELD_LINE)
    return [_plain(line) for line in lines]


def save_body(case, answer):
    """The arguments of propose_repair: the repair id, which the tool puts in the path, then each field of the body
    by itself. A fault stops the run, and nothing is saved."""
    checked = _checked(case, answer)
    c = checked["correction"]
    corrections = [{k: c[k] for k in ("field", "old_value", "new_value", "rule_relied_on", "source", "quotes")}] if c else []
    return {"repair_id": case["item"]["repair_id"], "corrections": corrections,
            "explanation": "\n".join(summary_lines(case, checked)), "findings": checked["findings"],
            "questions": checked["questions"], "instructions": checked["instructions"],
            "proposal": proposal(case, checked), "drafted_by": AUTHOR}


def _rows(case, body):
    """The table: the field the rule names, then each finding, then the checks code made."""
    item, payment = case["item"], case["payment"]
    rule, (words, key) = item["rule_id"], FIELDS[item["rule_id"]]
    held_message = next((m for m in payment["messages"] if "held" in _plain(m.get("direction"))), None)
    evidence = payment["payment_id"] + (", %s %s" % (held_message["message_id"], held_message["type"]) if held_message else "")
    rows = []
    if body["corrections"]:
        c = body["corrections"][0]
        rows.append([words, evidence, "Held: %s<br>Corrected: %s" % (c["old_value"] or "none", c["new_value"]),
                     "Rule: %s<br>Source: %s" % (rule, c["source"]), "to correct",
                     "The value is the one %s holds: %s." % (c["source"], "; ".join('"%s"' % q for q in c["quotes"]))])
    else:
        rows.append([words, evidence, "Held: %s<br>Corrected: none" % (held_value(case, key) or "none"),
                     "Rule: %s<br>Source: none" % rule, "unclear",
                     "The records do not settle it. " + " ".join(q["text"] for q in body["questions"])])
    for f in body["findings"]:
        rows.append(["what the records show", ", ".join(f["sources"]), f["text"], rule, f["mark"],
                     "; ".join('"%s"' % q for q in f["quotes"])])
    if body["corrections"]:
        c = body["corrections"][0]
        if key == "beneficiary_iban":
            rows.append(["the check of the corrected IBAN", c["source"], "%s passes the mod-97 check" % c["new_value"],
                         rule, "confirmed", "Checked by code from the digits."])
        elif key == "beneficiary_bic":
            entry = next(b for b in case["banks"] if b["bic"] == c["new_value"])
            rows.append(["the bank directory entry", c["new_value"], "%s, %s, bank code %s, %s"
                         % (entry["bic"], entry["name"], entry["bank_code"], entry["status"]), rule, "confirmed",
                         "The bank code inside the IBAN %s is %s." % (payment["beneficiary"]["iban"], entry["bank_code"])])
        elif key == "beneficiary_address":
            rows.append(["the IBAN of the earlier payment", c["source"], "The same IBAN as the held payment, %s"
                         % payment["beneficiary"]["iban"], rule, "confirmed", "Checked by code."])
        else:
            rows.append(["the code in the rule's list", rule, "%s is in the list of %s" % (c["new_value"], rule), rule,
                         "confirmed", "The operator confirms the code against the invoice or contract."])
    return rows


def render_reply(case, body, saved):
    """What the payments operator reads, written only when the system says the proposal that was built was saved: the
    summary, the table and the proposal."""
    body, saved = _loaded(body), _loaded(saved)
    rid = case["item"]["repair_id"]
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payments system did not say that the repair proposal for %s was saved. No reply was "
                         "written. %s" % (rid, (saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""))
    kept = {k: v for k, v in body.items() if k not in ("repair_id", "drafted_by")}
    if any(draft.get(k) != v for k, v in kept.items() if v) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved proposal for %s, version %s, does not hold the proposal that was built. No reply was "
                         "written. Read the proposals on the repair item before relying on any of them."
                         % (rid, draft["version"]))
    out = ["Summary"] + body["explanation"].split("\n") + [
        "Saved: version %s of the repair proposal is saved as a draft. The payment stays held; nothing was released or "
        "sent." % draft["version"], "", HEADING, "",
        "| # | Field | Evidence | What the records show | Rule and source | Mark | Note |",
        "|---|---|---|---|---|---|---|"]
    for n, row in enumerate(_rows(case, body), start=1):
        out.append("| %d | %s |" % (n, " | ".join(_cell(x) for x in row)))
    out += ["", "Proposal: " + body["proposal"]]
    return "\n".join(out)


if __name__ == "__main__":
    # py step.py "a message that names REP-7001"    prints the repair id
    print(find_repair_id(" ".join(sys.argv[1:])))
