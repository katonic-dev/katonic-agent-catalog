"""Payment Exception Repair, the code steps of the workflow. Plain Python, standard library only.

The bank's payments system holds the repair item (the held message, why it stopped and the rule that stopped it with
its text), the payment, a search of the payments by beneficiary name or account, a full read of one payment, the
check of an IBAN and the bank directory. Code finds the corrected value in those records, in the way the rule's text
allows, checks it, and writes every row and line of the reply from the system's fields. The one judgement code cannot
make is which purpose code of the rule's list the payment reference, written by the customer, names. A model step
gives that, and code holds its answer to the reference and to the list.

find_repair_id(message)          the one repair id in the message
checked_read(item, asked_for)    holds the read to the repair item asked for, or stops
question(item)                   what the later steps need: the search name, the bank name, and the model's question
choose_source(item, by_name)     the payment to read in full and the IBAN to check
check_answer(item, answer)       the model's purpose code, held to the reference and to the rule's list
assembled(...)                   the rows, the summary, the corrections, the explanation and the proposal
save_body(worked)                the body of propose_repair
render_reply(worked, saved)      the reply, in the shape the agent's instructions set

item is what get_repair_item returns, by_name and by_account what search_payments returns, bank what lookup_bank
returns, earlier what get_payment returns, checked what validate_iban returns and saved what propose_repair returns.
A function that cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys

REPAIR_ID = r"\bREP-\d{4}\b"
AUTHOR = "Payment Exception Repair (workflow form)"
NOTHING = "Nothing was saved."
REFER = "The repair is for a person to settle. Nothing was saved, and the payment stays held."
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
TEXT_KEYS = ("text", "result", "output", "content", "response")
IBAN_RULE = "MTB-PAY-RULE-101"
BIC_RULE = "MTB-PAY-RULE-102"
ADDRESS_RULE = "MTB-PAY-RULE-103"
PURPOSE_RULE = "MTB-PAY-RULE-104"
FIELD_OF = {IBAN_RULE: "beneficiary_iban", BIC_RULE: "beneficiary_bic", ADDRESS_RULE: "beneficiary_address", PURPOSE_RULE: "purpose_code"}
FIELD_WORDS = {"beneficiary_iban": "beneficiary IBAN", "beneficiary_bic": "beneficiary BIC", "beneficiary_address": "beneficiary address", "purpose_code": "purpose code"}
RULE_ALLOWS = {IBAN_RULE: "earlier payment to the same beneficiary", BIC_RULE: "bank directory", ADDRESS_RULE: "earlier payment to the same beneficiary", PURPOSE_RULE: "invoice or contract reference"}
CODE_CHOSEN = "a code from the rule's list"
NOT_SETTLED = "the reference does not settle it"
NOT_ASKED = "no purpose code is asked for"
ANSWER_MARKS = (CODE_CHOSEN, NOT_SETTLED, NOT_ASKED)
QUOTE_LIMIT = 200
ITEM_KEYS = ("repair_id", "payment_id", "status", "held_since", "held_message", "stop_reason", "rule_id", "iso_reason_code", "rule", "payment")
PAYMENT_KEYS = ("payment_id", "customer_id", "debit_account_id", "amount", "currency", "status", "beneficiary", "purpose_code", "reference", "timeline", "messages")


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def _same(a, b):
    return _plain(a).casefold() == _plain(b).casefold()


def when(iso):
    """2026-11-23 as 23 Nov 2026."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def money(currency, amount):
    """USD 4,200.00: two decimals and a comma between thousands, the currency before it."""
    return "%s %s" % (currency, format(float(amount), ",.2f"))


def _ids(ids):
    """PAY-6050, or PAY-6050 and PAY-6101, or none."""
    ids = list(ids)
    if not ids:
        return "none"
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def find_repair_id(message):
    """The one repair id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(REPAIR_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one repair item by its id, for example REP-7001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(item, asked_for=""):
    """The read of the repair item, held to the item asked for, to a payment still held, and to a rule this workflow
    repairs under, whose text allows the source the workflow uses."""
    item = _loaded(item)
    if not isinstance(item, dict) or not item.get("repair_id"):
        raise SystemExit("The read of the repair item did not come back as one repair item. %s" % NOTHING)
    rid = item["repair_id"]
    if asked_for and rid != asked_for:
        raise SystemExit("The message names %s and the repair item that was read is %s. %s" % (asked_for, rid, NOTHING))
    missing = [k for k in ITEM_KEYS if k not in item] + [k for k in PAYMENT_KEYS if k not in (item.get("payment") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the proposal is written from. %s" % (rid, ", ".join(missing), NOTHING))
    payment, rule = item["payment"], item["rule"] or {}
    if item["status"] != "held" or payment["status"] != "held":
        raise SystemExit("%s is %s and its payment %s is %s: only a held payment is repaired. %s"
                         % (rid, item["status"], payment["payment_id"], payment["status"], NOTHING))
    if payment["payment_id"] != item["payment_id"]:
        raise SystemExit("%s names %s and the payment read with it is %s. %s" % (rid, item["payment_id"], payment["payment_id"], NOTHING))
    if item["rule_id"] not in FIELD_OF or rule.get("rule_id") != item["rule_id"]:
        raise SystemExit("%s was stopped by %s, and no step of this workflow repairs a payment under that rule. %s"
                         % (rid, item["rule_id"], REFER))
    if RULE_ALLOWS[item["rule_id"]] not in _plain(rule.get("text")).lower():
        raise SystemExit("The text of %s does not say that the value may be taken from the %s. %s"
                         % (item["rule_id"], RULE_ALLOWS[item["rule_id"]], REFER))
    bene = payment["beneficiary"]
    if not _plain(bene.get("name")) or not _plain(bene.get("bank_name")) or not _plain(bene.get("iban")):
        raise SystemExit("%s names no beneficiary name, bank or IBAN to search by. %s" % (payment["payment_id"], REFER))
    return item


def _field(item):
    return FIELD_OF[item["rule_id"]]


def _held_value(item):
    """The held value of the field the rule stopped, as the payment holds it. An empty field is empty text."""
    payment, field = item["payment"], _field(item)
    if field == "purpose_code":
        return _plain(payment["purpose_code"])
    return _plain(payment["beneficiary"][field.split("_", 1)[1]])


def _codes(item):
    """The purpose codes the rule lists, with their meaning: GDDS (goods), SCVE (services), ..."""
    return [{"code": c, "meaning": m} for c, m in re.findall(r"\b([A-Z]{4}) \(([^)]+)\)", item["rule"].get("text", ""))]


def question(item):
    """What the later steps take: the beneficiary's name for the search, the bank's name for the directory, and the
    question for the model, which asks for a purpose code only under the purpose code rule."""
    item = checked_read(item)
    payment = item["payment"]
    asked = item["rule_id"] == PURPOSE_RULE
    codes = _codes(item) if asked else []
    if asked and not codes:
        raise SystemExit("The text of %s lists no purpose code to choose from. %s" % (item["rule_id"], REFER))
    return {"repair_id": item["repair_id"], "payment_id": payment["payment_id"], "rule_id": item["rule_id"],
            "asked": "choose a purpose code" if asked else NOT_ASKED,
            "reference": payment["reference"], "codes": codes,
            "beneficiary_name": payment["beneficiary"]["name"], "bank_name": payment["beneficiary"]["bank_name"]}


def _rows_of(listing, what):
    listing = _loaded(listing)
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The %s did not come back as a list. %s" % (what, NOTHING))
    if listing.get("total_matches", len(listing["items"])) > len(listing["items"]):
        raise SystemExit("The %s found %s payments and returned %d, so not every payment was seen. %s"
                         % (what, listing["total_matches"], len(listing["items"]), REFER))
    return listing["items"]


def _sources(item, by_name):
    """The payments of the search by name that may give a value: this customer's own, credited, to the same name at the
    same bank (the bank code inside the IBAN), and not the held payment. Under the address rule also to the same IBAN."""
    payment = item["payment"]
    bene = payment["beneficiary"]
    code = _plain(bene["iban"])[4:8]
    out = []
    for r in _rows_of(by_name, "search by the beneficiary's name"):
        account = _plain(r.get("beneficiary_account"))
        if r["payment_id"] == payment["payment_id"] or r.get("customer_id") != payment["customer_id"]:
            continue
        if r.get("status") != "credited" or not _same(r.get("beneficiary_name"), bene["name"]) or account[4:8] != code:
            continue
        if item["rule_id"] == ADDRESS_RULE and account != _plain(bene["iban"]):
            continue
        out.append(r)
    return sorted(out, key=lambda r: (r["created"], r["payment_id"]), reverse=True)


def choose_source(item, by_name):
    """The payment the next Tool step reads in full and the IBAN the system is to check. Under a rule that lets an
    earlier payment give the value it is the newest earlier payment that may give it; under the others it is the held
    payment itself and its IBAN. No such earlier payment, or earlier payments with two different IBANs, stops the run."""
    item = checked_read(item)
    payment = item["payment"]
    if item["rule_id"] not in (IBAN_RULE, ADDRESS_RULE):
        return {"payment_id": payment["payment_id"], "iban": _plain(payment["beneficiary"]["iban"])}
    found = _sources(item, by_name)
    words = FIELD_WORDS[_field(item)]
    if not found:
        raise SystemExit("No credited earlier payment of %s to %s at the same bank is in the search by the beneficiary's "
                         "name, so no record gives the %s of %s. %s" % (payment["customer_id"], payment["beneficiary"]["name"],
                                                                        words, payment["payment_id"], REFER))
    accounts = sorted({_plain(r["beneficiary_account"]) for r in found})
    if item["rule_id"] == IBAN_RULE and len(accounts) > 1:
        raise SystemExit("The earlier payments %s to %s give different IBANs (%s), so the records do not settle the %s. %s"
                         % (_ids(r["payment_id"] for r in found), payment["beneficiary"]["name"], ", ".join(accounts), words, REFER))
    iban = accounts[0] if item["rule_id"] == IBAN_RULE else _plain(payment["beneficiary"]["iban"])
    return {"payment_id": found[0]["payment_id"], "iban": iban}


def parse_answer(answer):
    """The model's reply as one JSON object. It arrives as text, or as a dict that holds the text under one key."""
    if isinstance(answer, dict) and "mark" not in answer:
        answer = next((answer[k] for k in TEXT_KEYS if isinstance(answer.get(k), (str, dict))), None)
    if isinstance(answer, str):
        start, end = answer.find("{"), answer.rfind("}")
        try:
            answer = json.loads(answer[start:end + 1]) if 0 <= start < end else None
        except ValueError:
            answer = None
    if not isinstance(answer, dict) or "mark" not in answer:
        raise SystemExit("The model's answer was not accepted: it is not one JSON object with a mark. %s" % NOTHING)
    return answer


def _bare(value):
    """A copied value compared without an end mark: a full stop copied with an id is not a difference."""
    return _plain(value).rstrip(".;,:")


def check_answer(item, answer):
    """Hold the model's answer to the question: the ids are the ones given, the mark is one of its list, the code is one
    the rule lists, and the words quoted are in the payment reference letter for letter. Any fault stops the run. A
    reference that does not settle the code stops it too, as a referral."""
    item = checked_read(item)
    answer = parse_answer(answer)
    payment = item["payment"]
    reference = _plain(payment["reference"])
    mark, code, says = answer.get("mark"), _bare(answer.get("code")), _bare(answer.get("says"))
    faults = []
    if _bare(answer.get("repair_id")) != item["repair_id"]:
        faults.append("it names repair item %s and the item read is %s" % (answer.get("repair_id"), item["repair_id"]))
    if _bare(answer.get("payment_id")) != payment["payment_id"]:
        faults.append("it names payment %s and the payment read is %s" % (answer.get("payment_id"), payment["payment_id"]))
    asked = item["rule_id"] == PURPOSE_RULE
    if mark not in ANSWER_MARKS:
        faults.append('it has the mark "%s", which is not one of: %s' % (mark, ", ".join(ANSWER_MARKS)))
    elif not asked and mark != NOT_ASKED:
        faults.append('no purpose code is asked for under %s and it has the mark "%s"' % (item["rule_id"], mark))
    elif asked and mark == NOT_ASKED:
        faults.append("a purpose code is asked for under %s and it says none is asked for" % item["rule_id"])
    elif mark != CODE_CHOSEN and (code or says):
        faults.append('it has the mark "%s" and still gives a code or quotes words' % mark)
    elif mark == CODE_CHOSEN:
        if code not in [c["code"] for c in _codes(item)]:
            faults.append("it gives the code %s, which %s does not list" % (code or "none", item["rule_id"]))
        if len(says) < 3 or len(says) > QUOTE_LIMIT:
            faults.append("it quotes fewer than 3 or more than %d characters" % QUOTE_LIMIT)
        elif says not in reference:
            faults.append("it quotes words that the reference of %s does not hold letter for letter" % payment["payment_id"])
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    if asked and mark == NOT_SETTLED:
        raise SystemExit('The reference of %s, "%s", does not settle which purpose code of %s applies. %s'
                         % (payment["payment_id"], reference, item["rule_id"], REFER))
    return {"mark": mark, "code": code if mark == CODE_CHOSEN else ""}


def _message(payment):
    """The held message of the payment: its id with its type."""
    held = [m for m in payment["messages"] if "held" in str(m.get("direction"))] or payment["messages"]
    return "%s (%s)" % (held[0]["message_id"], held[0]["type"]) if held else ""


def _credited_on(payment):
    days = [t["date"] for t in payment["timeline"] if t.get("status") == "credited"]
    return when(days[-1]) if days else ""


def _row(field, evidence, shows, rule_and_source, mark, note):
    return {"field": _plain(field), "evidence": _plain(evidence), "what_the_records_show": shows,
            "rule_and_source": rule_and_source, "mark": mark, "note": _plain(note)}


def _checked_earlier(item, chosen, earlier):
    """The full read of the payment chosen in step 7, held to it. Under the rules that take a value from an earlier
    payment it must be this customer's, credited, to the same name and bank. Otherwise it is the held payment again."""
    earlier = _loaded(earlier)
    payment = item["payment"]
    if not isinstance(earlier, dict) or earlier.get("payment_id") != chosen["payment_id"]:
        raise SystemExit("The payment read in full is %s and the payment chosen is %s. %s"
                         % ((earlier or {}).get("payment_id") if isinstance(earlier, dict) else "none", chosen["payment_id"], NOTHING))
    if item["rule_id"] not in (IBAN_RULE, ADDRESS_RULE):
        return earlier
    bene, theirs = payment["beneficiary"], earlier.get("beneficiary") or {}
    faults = []
    if earlier.get("customer_id") != payment["customer_id"]:
        faults.append("it is a payment of %s, not of %s" % (earlier.get("customer_id"), payment["customer_id"]))
    if earlier.get("status") != "credited":
        faults.append("it is %s, not credited" % earlier.get("status"))
    if not _same(theirs.get("name"), bene["name"]) or not _same(theirs.get("bank_name"), bene["bank_name"]):
        faults.append("its beneficiary is %s at %s" % (theirs.get("name"), theirs.get("bank_name")))
    if _plain(theirs.get("iban")) != chosen["iban"] and item["rule_id"] == IBAN_RULE:
        faults.append("its IBAN is %s and the search gave %s" % (theirs.get("iban"), chosen["iban"]))
    if item["rule_id"] == ADDRESS_RULE and not _plain(theirs.get("address")):
        faults.append("it holds no beneficiary address")
    if faults:
        raise SystemExit("%s cannot give the %s of %s: %s. %s" % (earlier["payment_id"], FIELD_WORDS[_field(item)],
                                                                   payment["payment_id"], "; ".join(faults), REFER))
    return earlier


def _directory_entry(item, bank):
    """The one entry of the bank directory with the bank's name as the payment gives it, active, whose bank code is the
    one inside the IBAN."""
    payment = item["payment"]
    bene = payment["beneficiary"]
    rows = [b for b in _rows_of(bank, "look-up in the bank directory") if _same(b.get("name"), bene["bank_name"])]
    if len(rows) != 1:
        raise SystemExit("The bank directory holds %d entries named %s, so it does not settle the BIC of %s. %s"
                         % (len(rows), bene["bank_name"], payment["payment_id"], REFER))
    entry = rows[0]
    if entry.get("status", "active") != "active" or entry.get("bank_code") != _plain(bene["iban"])[4:8]:
        raise SystemExit("The directory entry %s for %s is %s with the bank code %s, and the IBAN of %s holds %s. %s"
                         % (entry.get("bic"), bene["bank_name"], entry.get("status"), entry.get("bank_code"),
                            payment["payment_id"], _plain(bene["iban"])[4:8], REFER))
    return entry


def _checked_iban(chosen, checked):
    checked = _loaded(checked)
    if not isinstance(checked, dict) or _plain(checked.get("iban")) != chosen["iban"] or "valid" not in checked:
        raise SystemExit("The IBAN check did not come back for %s. %s" % (chosen["iban"], NOTHING))
    return checked


def _bank_words(bank):
    return "%s (%s)" % (bank.get("name"), bank.get("bic")) if isinstance(bank, dict) and bank.get("name") else "no bank in the directory"


def assembled(item, by_name, bank, earlier, checked, by_account, answer):
    """Everything the save and the reply are written from: the correction, the rows, the summary lines, the
    explanation and the proposal, each from the system's fields. Any read that does not settle the value stops."""
    item = checked_read(item)
    payment, rule_id = item["payment"], item["rule_id"]
    pid, bene = payment["payment_id"], payment["beneficiary"]
    field = _field(item)
    words = FIELD_WORDS[field]
    held = _held_value(item)
    judged = check_answer(item, answer)
    chosen = choose_source(item, by_name)
    earlier = _checked_earlier(item, chosen, earlier)
    checked = _checked_iban(chosen, checked)
    named = _rows_of(by_name, "search by the beneficiary's name")
    used = _rows_of(by_account, "search by the beneficiary's account")
    if any(chosen["iban"] not in _plain(r.get("beneficiary_account")) for r in used):
        raise SystemExit("The search by the account %s returned a payment to another account. %s" % (chosen["iban"], NOTHING))
    message = _message(payment)
    evidence = "%s; %s" % (pid, message) if message else pid
    rows, searches = [], ""
    others = [r["payment_id"] for r in named if r["payment_id"] != pid and r.get("customer_id") != payment["customer_id"]]
    not_source = "The held payment %s is in the search too and is not a source." % pid
    if others:
        not_source += " %s %s of another customer and not a source." % (_ids(others), "is a payment" if len(others) == 1 else "are payments")
    if rule_id in (IBAN_RULE, ADDRESS_RULE):
        src = earlier["payment_id"]
        new = _plain(earlier["beneficiary"][field.split("_", 1)[1]])
        source = "%s %s" % (src, words)
        where = "the earlier payment %s" % src
        theirs = earlier["beneficiary"]
        rows.append(_row(words[0].upper() + words[1:], evidence, "Held: %s<br>Corrected: %s" % (held or "none", new),
                         "Rule: %s<br>Source: %s" % (rule_id, source), "to correct",
                         "%s The rule allows the value of a verified earlier payment to the same beneficiary. Check the "
                         "%s against %s before approving." % (item["stop_reason"], words, src)))
        rows.append(_row("Earlier payment to the same beneficiary", src,
                         "%s to %s, %s (%s), IBAN %s, credited %s" % (earlier["customer_id"], theirs["name"], theirs["bank_name"],
                                                                     theirs.get("bic"), theirs["iban"], _credited_on(earlier)),
                         rule_id, "confirmed",
                         "Same customer, same beneficiary name and same bank as %s. %s" % (pid, not_source)))
        if rule_id == IBAN_RULE:
            if not checked["valid"] or new == held:
                raise SystemExit("The IBAN %s of %s %s. %s" % (new, src, "is the held one" if new == held else
                                 "fails the system's IBAN check: " + " ".join(checked.get("reasons") or []), REFER))
            rows.append(_row("Check of the corrected IBAN", src, "%s: valid, bank code %s, %s" % (new, new[4:8], _bank_words(checked.get("bank"))),
                             rule_id, "confirmed", "The system's IBAN check returned valid."))
        else:
            rows.append(_row("Check of the IBAN", pid, "%s: %s, bank code %s, %s" % (chosen["iban"], "valid" if checked["valid"] else "not valid",
                                                                                 chosen["iban"][4:8], _bank_words(checked.get("bank"))),
                             rule_id, "confirmed" if checked["valid"] else "unclear",
                             "The system's IBAN check returned %s." % ("valid" if checked["valid"] else
                                                                       "not valid: " + " ".join(checked.get("reasons") or []))))
        users = [r["payment_id"] for r in used]
        if src not in users:
            raise SystemExit("The search by the account %s does not find %s. %s" % (chosen["iban"], src, REFER))
        rows.append(_row("Payments that used the %s" % ("corrected IBAN" if rule_id == IBAN_RULE else "IBAN"), "; ".join(users),
                         "A search by %s finds %s" % (chosen["iban"], _ids(users)), rule_id, "confirmed",
                         "%s used it. %s" % (src, "The held payment %s is among them." % pid if pid in users else
                                             "No other payment used it." if len(users) == 1 else "")))
        searches = ('A search by the beneficiary\'s name "%s" finds %s; a search by the account %s finds %s. The held payment %s is '
                    "not a source." % (bene["name"], _ids(r["payment_id"] for r in named), chosen["iban"], _ids(users), pid))
        from_where = "from %s, credited %s" % (where, _credited_on(earlier))
    elif rule_id == BIC_RULE:
        entry = _directory_entry(item, bank)
        new = entry["bic"]
        if new == held:
            raise SystemExit("The bank directory gives %s for %s, which is the BIC held. %s" % (new, bene["bank_name"], REFER))
        source = "bank directory entry %s (%s)" % (new, entry["name"])
        rows.append(_row("Beneficiary BIC", evidence, "Held: %s<br>Corrected: %s" % (held or "none", new),
                         "Rule: %s<br>Source: %s" % (rule_id, source), "to correct",
                         "%s The rule takes the BIC from the bank directory. Check that the payment names %s before approving."
                         % (item["stop_reason"], entry["name"])))
        rows.append(_row("Bank directory entry", rule_id, "%s, %s, bank code %s, %s, %s" % (new, entry["name"], entry["bank_code"],
                                                                                        entry.get("city"), entry.get("status")),
                         rule_id, "confirmed", "Looked up by the bank's name as the payment gives it: %s." % bene["bank_name"]))
        if not checked["valid"]:
            raise SystemExit("The IBAN %s of %s fails the system's IBAN check, so the bank code inside it does not settle the BIC. %s"
                             % (chosen["iban"], pid, REFER))
        rows.append(_row("Bank code inside the IBAN", pid, "%s: valid, bank code %s, which the directory gives to %s" % (chosen["iban"], entry["bank_code"], new),
                         rule_id, "confirmed", "The corrected BIC agrees with the bank code inside the beneficiary IBAN."))
        from_where = "from the %s" % source
    else:
        new = judged["code"]
        meaning = [c["meaning"] for c in _codes(item) if c["code"] == new][0]
        reference = _plain(payment["reference"])
        source = 'payment reference "%s"' % reference
        rows.append(_row("Purpose code", evidence, "Held: %s<br>Corrected: %s" % (held or "none", new),
                         "Rule: %s<br>Source: %s" % (rule_id, source), "to correct",
                         "%s The code is chosen from the payment reference, which is the customer's own words. Confirm %s "
                         "against the invoice or contract before approving." % (item["stop_reason"], new)))
        rows.append(_row("Code in the rule's list", rule_id, "%s (%s), one of %s" % (new, meaning, ", ".join(c["code"] for c in _codes(item))),
                         rule_id, "confirmed", "%s lists the codes a payment on this corridor may carry." % rule_id))
        from_where = "chosen from the %s; the operator confirms it against the invoice or contract" % source
        new_words = "%s (%s)" % (new, meaning)
    shown = new_words if rule_id == PURPOSE_RULE else new
    reason = ("reason code %s, %s" % (item["iso_reason_code"], item["rule"].get("reason_text"))) if item["iso_reason_code"] else "no reason code given"
    lines = ["Held payment %s (repair item %s): %s from %s, account %s, to %s at %s, held since %s."
             % (pid, item["repair_id"], money(payment["currency"], payment["amount"]), payment["customer_id"],
                payment["debit_account_id"], bene["name"], bene["bank_name"], when(item["held_since"])),
             "Stopped: %s Rule %s, %s; %s." % (_plain(item["stop_reason"]), rule_id, _plain(item["rule"].get("title")), reason),
             "%s: %s to %s, %s." % (words[0].upper() + words[1:], held or "none", shown, from_where)]
    if searches:
        lines.append(searches)
    verb = "replace the %s %s with %s on %s" % (words, held, new, pid) if held else "add the %s %s to %s" % (words, new, pid)
    correction = {"field": field, "old_value": held, "new_value": new, "rule_relied_on": rule_id}
    for n, r in enumerate(rows, start=1):
        r["number"] = n
    return {"repair_id": item["repair_id"], "payment_id": pid, "corrections": [correction], "rows": rows,
            "summary": [_plain(line) for line in lines], "explanation": " ".join(_plain(line) for line in lines[1:]),
            "proposal": "approve the repair: %s. Rule: %s. Source: %s." % (verb, rule_id, source)}


def save_body(worked):
    """The fields of propose_repair, each given to the Tool step as its own argument."""
    worked = _loaded(worked)
    return {"repair_id": worked["repair_id"], "corrections": worked["corrections"], "explanation": worked["explanation"],
            "drafted_by": AUTHOR}


def render_reply(worked, saved):
    """The reply in the shape the instructions set, written only when the system says the proposal that was built was
    saved."""
    worked, saved = _loaded(worked), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payments system did not say that the proposal for %s was saved. No reply was written. %s"
                         % (worked["repair_id"], (saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""))
    if draft.get("corrections") != worked["corrections"] or draft.get("explanation") != worked["explanation"] \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved proposal for %s, version %s, does not hold the proposal that was built. No reply was "
                         "written. Read the proposals on the repair item before relying on any of them."
                         % (worked["repair_id"], draft["version"]))
    out = ["Summary"] + worked["summary"] + [
        "Saved: version %s of the repair proposal is saved as a draft. The payment stays held; nothing was released or sent."
        % draft["version"],
        "", "Draft proposal. For the payments operator. Not issued.", "",
        "| # | Field | Evidence | What the records show | Rule and source | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (r["number"], r["field"], r["evidence"], r["what_the_records_show"],
                                                    r["rule_and_source"], r["mark"], r["note"]) for r in worked["rows"]]
    return "\n".join(out + ["", "Proposal: " + worked["proposal"]])


if __name__ == "__main__":
    # python step.py item.json                         prints what the later steps take from the repair item
    # python step.py "a message that names REP-7001"   prints the repair id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(question(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_repair_id(" ".join(sys.argv[1:])))
