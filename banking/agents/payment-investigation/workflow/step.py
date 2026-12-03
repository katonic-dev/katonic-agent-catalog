"""Payment Investigation, the code steps of the workflow. Plain Python, standard library only.

The bank's payments system holds the whole case in one read: the investigation (its type, the customer's claim, the
bank rules it lists with their text and the note that says why they apply) and the payment it concerns, with its
status timeline and every message exchanged about it. A search of the payments by the beneficiary's name gives the
earlier payments to the same beneficiary. Code traces the payment, lines up the messages, compares the amounts, applies
the rule the investigation lists, and writes every row of the table, every line of the summary and every sentence of
the draft reply from the system's fields. Nothing in the case is free text that needs a reader to judge it, so the
workflow has no model step.

find_investigation_id(message)        the one investigation id in the message
checked_read(case, asked_for)         holds the read to the investigation asked for, or stops
search_by(case)                       what the search of the payments is given: the beneficiary's name
assembled(case, by_name)              the rows, the summary lines, the draft reply and the findings
save_body(worked)                     the body of save_investigation_reply
render_reply(worked, saved)           the reply, in the shape the agent's instructions set

case is what get_payment_investigation returns, by_name what search_payments returns and saved what
save_investigation_reply returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.
"""
import json
import re
import sys

INVESTIGATION_ID = r"\bINV-\d{4}\b"
AUTHOR = "Payment Investigation (workflow form)"
BANK = "Meridian Trust Bank"
NOTHING = "Nothing was saved."
REFER = "The case is for a person to settle: refer it to a person. Nothing was saved."
NO_RULE = "No rule needed"
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
NOT_RECEIVED = "beneficiary_not_received"
SHORT = "amount_short"
RETURNED = "payment_returned"
CHARGES_RULE = "MTB-PAY-RULE-105"
RETURN_RULE = "MTB-PAY-RULE-106"
RULE_OF = {NOT_RECEIVED: "", SHORT: CHARGES_RULE, RETURNED: RETURN_RULE}
RULE_SAYS = {CHARGES_RULE: "claims it back", RETURN_RULE: "corrected beneficiary details"}
TYPE_WORDS = {NOT_RECEIVED: "beneficiary not received", SHORT: "amount short", RETURNED: "payment returned"}
RETURN_REASONS = {"AC04": ("closed", "the beneficiary's account is closed"), "AC01": ("incorrect", "the beneficiary's account number is incorrect")}
MESSAGE_WORDS = {"pacs.008": "Credit transfer", "pacs.002": "Status report", "pacs.004": "Payment return",
                 "camt.056": "Recall request", "camt.029": "Answer to a recall request"}
CASE_KEYS = ("investigation_id", "payment_id", "customer_id", "status", "type", "raised", "claim", "rule_ids", "rule_note", "rules", "payment")
PAYMENT_KEYS = ("payment_id", "customer_id", "debit_account_id", "amount", "currency", "created", "status", "beneficiary", "charges_bearer", "timeline", "messages")
ACCOUNT_IDS = r"\bACC-\d{4}-\d{2}\b|\b[A-Z]{2}\d{2}[A-Z]{4}\d{8,}\b"


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def when(iso):
    """2026-11-21 as 21 Nov 2026, for the summary and the table."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1][:3], iso[:4])


def long_date(iso):
    """2026-11-21 as 21 November 2026, for the draft reply."""
    return "%d %s %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1], iso[:4])


def _days(a, b):
    """The number of days from one date to a later one, both as YYYY-MM-DD."""
    def number(iso):
        y, m, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
        y, m = (y - 1, m + 12) if m < 3 else (y, m)
        return 365 * y + y // 4 - y // 100 + y // 400 + (153 * (m - 3) + 2) // 5 + d
    return number(b) - number(a)


def money(currency, amount):
    """USD 24,962.50: two decimals and a comma between thousands, the currency before it."""
    return "%s %s" % (currency, format(float(amount), ",.2f"))


def _ids(ids):
    """PAY-6050, or PAY-6050 and PAY-6101, or none."""
    ids = list(ids)
    if not ids:
        return "none"
    return ids[0] if len(ids) == 1 else ", ".join(ids[:-1]) + " and " + ids[-1]


def _amount_field(value):
    """A message's amount field, 24962.50 USD, as (USD, 24962.5). Anything else is None."""
    found = re.fullmatch(r"\s*(\d+(?:\.\d+)?) ([A-Z]{3})\s*", str(value or ""))
    return (found.group(2), float(found.group(1))) if found else None


def _amount_in_note(note):
    """An amount written in a timeline note, USD 3,200.00, as (USD, 3200.0). No amount is None."""
    found = re.search(r"\b([A-Z]{3}) (\d{1,3}(?:,\d{3})*\.\d{2})\b", str(note or ""))
    return (found.group(1), float(found.group(2).replace(",", ""))) if found else None


def find_investigation_id(message):
    """The one investigation id the message names. No id, or two different ids, stops the run."""
    found = sorted(set(re.findall(INVESTIGATION_ID, message or "")))
    if len(found) != 1:
        raise SystemExit("The message must name one investigation by its id, for example INV-5001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_read(case, asked_for=""):
    """The read of the investigation, held to the investigation asked for, to an open investigation, and to a payment
    that is the one it names."""
    case = _loaded(case)
    if not isinstance(case, dict) or not case.get("investigation_id"):
        raise SystemExit("The read of the investigation did not come back as one investigation. %s" % NOTHING)
    iid = case["investigation_id"]
    if asked_for and iid != asked_for:
        raise SystemExit("The message names %s and the investigation that was read is %s. %s" % (asked_for, iid, NOTHING))
    missing = [k for k in CASE_KEYS if k not in case] + [k for k in PAYMENT_KEYS if k not in (case.get("payment") or {})]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the proposal is written from. %s" % (iid, ", ".join(missing), NOTHING))
    payment = case["payment"]
    if case["status"] != "open":
        raise SystemExit("%s is %s: only an open investigation is answered. %s" % (iid, case["status"], NOTHING))
    if payment["payment_id"] != case["payment_id"]:
        raise SystemExit("%s names %s and the payment read with it is %s. %s" % (iid, case["payment_id"], payment["payment_id"], NOTHING))
    if not _plain(payment["beneficiary"].get("name")):
        raise SystemExit("%s names no beneficiary to search by. %s" % (payment["payment_id"], REFER))
    return case


def search_by(case):
    """What the search of the payments is given: the beneficiary's name as the payment gives it."""
    case = checked_read(case)
    return {"investigation_id": case["investigation_id"], "payment_id": case["payment_id"],
            "beneficiary_name": case["payment"]["beneficiary"]["name"]}


def _row(finding, evidence, shows, rule, mark, note):
    return {"finding": _plain(finding), "evidence": _plain(evidence), "what_the_records_show": shows,
            "rule": rule, "mark": mark, "note": _plain(note)}


def _message_ref(m):
    return "%s (%s)" % (m["message_id"], m["type"])


def _key_fields(fields):
    """A message's key fields in words: an amount with its currency first, a date as a date."""
    out = []
    for key, value in (fields or {}).items():
        amount = _amount_field(value)
        if amount:
            value = money(*amount)
        elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
            value = when(value)
        out.append("%s %s" % (key.replace("_", " "), _plain(value)))
    return "; ".join(out)


def _messages(payment):
    """The messages in date order, then by id."""
    return sorted(payment["messages"], key=lambda m: (m.get("date") or "", m.get("message_id") or ""))


def _steps(payment, status):
    return [t for t in payment["timeline"] if t.get("status") == status]


def _between(payment):
    """The steps of the timeline after the payment was sent and before it was credited or returned: where it was held
    or passed through, each with its note."""
    return [t for t in payment["timeline"] if t.get("status") == "in_transit" and _plain(t.get("note"))]


def _checked_rule(case):
    """The rule the investigation lists, held to the type of the investigation: none for a payment not received, the
    rule on charges for an amount short, the rule on returned payments for a return. Its text must still say what the
    reply says the bank does."""
    iid, kind = case["investigation_id"], case["type"]
    if kind not in RULE_OF:
        raise SystemExit("%s is of the type %s, and no step of this workflow answers an investigation of that type. %s"
                         % (iid, kind, REFER))
    want = RULE_OF[kind]
    listed = list(case["rule_ids"] or [])
    if listed != ([want] if want else []):
        raise SystemExit("%s lists the bank rules %s, and an investigation of the type %s is answered under %s. %s"
                         % (iid, _ids(listed), TYPE_WORDS[kind], want or "no rule", REFER))
    if not want:
        return None
    rules = [r for r in case["rules"] if r.get("rule_id") == want]
    if len(rules) != 1 or RULE_SAYS[want] not in _plain(rules[0].get("text")).lower():
        raise SystemExit("The text of %s, as the investigation gives it, does not say that the bank %s. %s"
                         % (want, RULE_SAYS[want], REFER))
    return rules[0]


def _earlier(case, by_name):
    """The search by the beneficiary's name, read for earlier payments of this customer to the same name: the row, the
    summary line, and nothing else. The payment under investigation is not an earlier payment."""
    listing = _loaded(by_name)
    payment = case["payment"]
    pid, name = payment["payment_id"], payment["beneficiary"]["name"]
    if not isinstance(listing, dict) or not isinstance(listing.get("items"), list):
        raise SystemExit("The search by the beneficiary's name did not come back as a list. %s" % NOTHING)
    rows = listing["items"]
    found = [r["payment_id"] for r in rows]
    earlier = [r for r in rows if r["payment_id"] != pid and r.get("customer_id") == payment["customer_id"]
               and _plain(r.get("beneficiary_name")).casefold() == _plain(name).casefold() and r.get("created", "") <= payment["created"]]
    others = [r["payment_id"] for r in rows if r["payment_id"] != pid and r not in earlier]
    whole = listing.get("total_matches", len(rows)) <= len(rows)
    if earlier:
        words = "Earlier payments of %s to %s: %s." % (payment["customer_id"], name, "; ".join(
            "%s, %s, %s, %s" % (r["payment_id"], money(r["currency"], r["amount"]), when(r["created"]), r["status"]) for r in earlier))
    else:
        words = "No earlier payment to %s was found." % name
    if pid in found:
        words += " %s, the payment under investigation, is in the search and is not an earlier payment." % pid
    if others:
        words += " %s %s not a payment of %s to that name before %s, and is not counted." % (
            _ids(others), "is" if len(others) == 1 else "are each", payment["customer_id"], when(payment["created"]))
    shows = 'A search by the name "%s" finds %s' % (name, _ids(found))
    if not whole:
        shows += ", %d of %s matches" % (len(rows), listing.get("total_matches"))
    row = _row("Earlier payments to the same beneficiary", "; ".join(found) or "search_payments", shows, NO_RULE,
               "confirmed" if whole else "unclear",
               words if whole else words + " The search did not return every match, so earlier payments may be missing.")
    return row, words


def _trace(case):
    """The rows that every investigation has: where the payment is now, its timeline, and each message."""
    payment = case["payment"]
    pid = payment["payment_id"]
    timeline = payment["timeline"]
    if not timeline:
        raise SystemExit("%s has no status timeline, so the records do not say where it is. %s" % (pid, REFER))
    last = timeline[-1]
    rows = [_row("Where the payment is now", pid, "Status %s; last step %s on %s: %s" % (payment["status"], last.get("status"),
                                                                                        when(last["date"]), _plain(last.get("note"))),
                 NO_RULE, "confirmed", "As the payment's status and the last step of its timeline give it."),
            _row("Status timeline", pid, "<br>".join("%s %s: %s" % (when(t["date"]), t.get("status"), _plain(t.get("note")))
                                                     for t in timeline),
                 NO_RULE, "confirmed", "Each step as the payment's timeline gives it, with its note.")]
    for m in _messages(payment):
        words = MESSAGE_WORDS.get(m["type"], "Message")
        shows = "%s, %s: %s" % (when(m["date"]), m.get("direction"), _plain(m.get("summary")))
        if m.get("key_fields"):
            shows += " %s." % _key_fields(m["key_fields"])
        rows.append(_row("%s %s" % (words, m.get("direction")), _message_ref(m), _plain(shows), NO_RULE, "confirmed",
                         "As the message on the payment gives it."))
    return rows


def _greeting(payment):
    bene = payment["beneficiary"]
    return ["Dear customer,", "", "Thank you for asking about your payment of %s to %s, sent on %s%s."
            % (money(payment["currency"], payment["amount"]), bene["name"], long_date(payment["created"]),
               " with all charges paid by you" if payment["charges_bearer"] == "OUR" else "")]


def _held_lines(payment):
    """Each note of the timeline between sending and the end, as a sentence of the reply."""
    return ["On %s our record of the payment says: %s" % (long_date(t["date"]), _plain(t["note"])) for t in _between(payment)]


def _not_received(case, rows):
    payment = case["payment"]
    pid = payment["payment_id"]
    credited = _steps(payment, "credited")
    reports = [m for m in _messages(payment) if m["type"] == "pacs.002" and (m.get("key_fields") or {}).get("status") == "ACSC"]
    if payment["status"] != "credited" or not credited:
        raise SystemExit("%s is %s and its timeline gives no date it was credited, so the records do not settle whether "
                         "or when it arrived. Checked: the status, the timeline and the messages of %s. %s"
                         % (pid, payment["status"], pid, REFER))
    day = credited[-1]["date"]
    if not reports:
        raise SystemExit("No status report on %s says the settlement completed (ACSC), so the records do not confirm that "
                         "it arrived on %s. %s" % (pid, when(day), REFER))
    report = reports[-1]
    said = (report.get("key_fields") or {}).get("credited_on")
    if said and said != day:
        raise SystemExit("The timeline of %s says it was credited on %s and the status report %s says %s, so the records "
                         "do not settle the date. %s" % (pid, when(day), report["message_id"], when(said), REFER))
    settled = [m for m in payment["messages"] if (m.get("key_fields") or {}).get("settled_amount")]
    if not settled and not _amount_in_note(credited[-1].get("note")):
        rows[0]["note"] += " No record gives the amount settled or credited."
    gap = _days(payment["created"], day)
    rows.append(_row("When it was credited", "%s; %s" % (pid, _message_ref(report)),
                     "Credited %s, status %s" % (when(day), report["key_fields"]["status"]), NO_RULE, "confirmed",
                     "Sent %s and credited %s, %d days after it was sent. The timeline and the status report %s agree."
                     % (when(payment["created"]), when(day), gap, report["message_id"])))
    held = "; ".join("%s: %s" % (when(t["date"]), _plain(t["note"]).rstrip(".")) for t in _between(payment))
    shows = "The records show %s was credited on %s (%s, %s, status %s)%s." % (
        pid, when(day), report["message_id"], report["type"], report["key_fields"]["status"],
        ", after this step of the timeline, %s" % held if held else "")
    reply = _greeting(payment) + ["", "The payment has arrived. It was credited to the beneficiary's account at %s on %s."
                                  % (payment["beneficiary"]["bank_name"], long_date(day))]
    reply += sum([["", line] for line in _held_lines(payment)], [])
    return {"shows": shows, "reply": reply, "supply": ""}


def _short(case, rows, rule):
    payment = case["payment"]
    pid, cur = payment["payment_id"], payment["currency"]
    if payment["charges_bearer"] != "OUR":
        raise SystemExit("%s was sent with charges %s, and %s applies to charges OUR. %s" % (pid, payment["charges_bearer"], rule["rule_id"], REFER))
    onward = [m for m in _messages(payment) if (m.get("key_fields") or {}).get("deducted_charge")]
    if len(onward) != 1:
        raise SystemExit("%d messages on %s give a deducted charge, so the records do not settle what was deducted. %s"
                         % (len(onward), pid, REFER))
    m = onward[0]
    fields = m["key_fields"]
    instructed, settled, charge = (_amount_field(fields.get(k)) for k in ("instructed_amount", "settled_amount", "deducted_charge"))
    if not instructed or not settled or not charge or {instructed[0], settled[0], charge[0]} != {cur}:
        raise SystemExit("The message %s does not give the amount instructed, the amount settled and the charge in %s, so "
                         "the records do not settle the shortfall. %s" % (_message_ref(m), cur, REFER))
    if round(instructed[1] - payment["amount"], 2) or round(instructed[1] - settled[1] - charge[1], 2):
        raise SystemExit("The message %s gives %s instructed, %s settled and a charge of %s, and %s was for %s: the amounts "
                         "do not add up. %s" % (_message_ref(m), money(cur, instructed[1]), money(cur, settled[1]),
                                                money(cur, charge[1]), pid, money(cur, payment["amount"]), REFER))
    credited = _steps(payment, "credited")
    if payment["status"] != "credited" or not credited:
        raise SystemExit("%s is %s and its timeline gives no date it was credited. %s" % (pid, payment["status"], REFER))
    in_note = _amount_in_note(credited[-1].get("note"))
    if in_note and in_note != (cur, settled[1]):
        raise SystemExit("The timeline of %s says %s was credited and the message %s says %s settled. %s"
                         % (pid, money(*in_note), m["message_id"], money(cur, settled[1]), REFER))
    sent = [x for x in _messages(payment) if x.get("direction") == "outbound" and x["type"] == "pacs.008"]
    rid, title = rule["rule_id"], _plain(rule.get("title"))
    rows.append(_row("Charges instructed", "%s; %s" % (pid, _message_ref(sent[0])) if sent else pid,
                     "OUR: the sender pays all charges", rid, "confirmed",
                     "%s: the beneficiary must receive the full amount." % rid))
    credit = "<br>Credited %s on %s" % (money(*in_note), when(credited[-1]["date"])) if in_note else ""
    rows.append(_row("Amount that arrived", "%s; %s" % (pid, _message_ref(m)),
                     "Instructed %s<br>Settled %s%s<br>Difference %s" % (money(cur, payment["amount"]), money(cur, settled[1]),
                                                                       credit, money(cur, payment["amount"] - settled[1])),
                     rid, "confirmed", "%s less %s is %s, the charge the message gives."
                     % (money(cur, payment["amount"]), money(cur, settled[1]), money(cur, charge[1]))))
    rows.append(_row("Charge deducted", _message_ref(m), "%s deducted by an intermediary bank on %s, with charges OUR"
                     % (money(cur, charge[1]), when(m["date"])), rid, "to correct",
                     "Under %s the beneficiary must receive the full amount when the charges are OUR. The bank claims %s "
                     "back from the intermediary bank. No claim has been made: a person makes it." % (rid, money(cur, charge[1]))))
    shows = ("The records show %s settled of %s instructed: an intermediary bank deducted %s in %s although the charges "
             "were OUR." % (money(cur, settled[1]), money(cur, payment["amount"]), money(cur, charge[1]), _message_ref(m)))
    reply = _greeting(payment) + ["", "%s arrived. On %s an intermediary bank deducted a charge of %s from the payment."
                                  % (money(cur, settled[1]), long_date(m["date"]), money(cur, charge[1]))]
    reply += sum([["", line] for line in _held_lines(payment)], [])
    reply += ["", "As you paid all charges, the beneficiary should have received the full amount. Under our rule on %s, we "
                  "will claim the %s back from the intermediary bank to recover the shortfall. This has not been done yet."
              % (title[:1].lower() + title[1:], money(cur, charge[1]))]
    supply = "To put right: the charge of %s deducted by an intermediary bank, which the bank claims back under %s." % (money(cur, charge[1]), rid)
    return {"shows": shows, "reply": reply, "supply": supply}


def _returned(case, rows, rule):
    payment = case["payment"]
    pid, cur = payment["payment_id"], payment["currency"]
    returns = [m for m in _messages(payment) if m["type"] == "pacs.004"]
    if payment["status"] != "returned" or len(returns) != 1:
        raise SystemExit("%s is %s with %d return messages, so the records do not settle why it came back. %s"
                         % (pid, payment["status"], len(returns), REFER))
    m = returns[0]
    fields = m.get("key_fields") or {}
    code = fields.get("return_reason")
    if code not in RETURN_REASONS or RETURN_REASONS[code][0] not in _plain(m.get("summary")).lower():
        raise SystemExit("The return %s gives the reason %s, and this workflow answers only the reasons %s. %s"
                         % (_message_ref(m), code or "none", _ids(sorted(RETURN_REASONS)), REFER))
    returned = _amount_field(fields.get("returned_amount"))
    back = _steps(payment, "credited_back")
    in_note = _amount_in_note(back[-1].get("note")) if back else None
    if not returned or not back or not in_note or returned != (cur, payment["amount"]) or in_note != returned:
        raise SystemExit("The records of %s do not give the full %s as returned and credited back on a date, so the reply "
                         "cannot say that it was credited back in full. %s" % (pid, money(cur, payment["amount"]), REFER))
    rid, title = rule["rule_id"], _plain(rule.get("title"))
    account, day = payment["debit_account_id"], back[-1]["date"]
    reason = RETURN_REASONS[code][1]
    rows.append(_row("Why it came back", _message_ref(m), "Returned %s, reason %s: %s" % (when(m["date"]), code, reason),
                     rid, "confirmed", "%s: the customer is told the reason." % rid))
    rows.append(_row("Amount credited back", "%s; %s" % (pid, _message_ref(m)),
                     "Instructed %s<br>Returned %s<br>Credited back %s to %s on %s<br>Difference %s"
                     % (money(cur, payment["amount"]), money(*returned), money(*in_note), account, when(day),
                        money(cur, payment["amount"] - in_note[1])),
                     rid, "confirmed", "%s: the full returned amount is credited to the sender's account %s, the payment's "
                                       "debit account." % (rid, account)))
    rows.append(_row("Corrected beneficiary details", rid, "None held. A new payment needs corrected beneficiary details "
                                                           "from the customer", rid, "missing",
                     "The records hold no corrected details for %s. The reply asks the customer for them. No new payment "
                     "is made until a person has them." % payment["beneficiary"]["name"]))
    shows = ("The records show the beneficiary bank returned %s on %s with reason %s, %s, in %s, and %s was credited back "
             "to %s on %s." % (pid, when(m["date"]), code, reason, _message_ref(m), money(*in_note), account, when(day)))
    reply = _greeting(payment) + ["", "%s returned the payment on %s because %s." % (payment["beneficiary"]["bank_name"], long_date(m["date"]), reason),
                                  "", "The full amount of %s was credited back to your account on %s." % (money(*in_note), long_date(day)),
                                  "", "Under our rule on %s, a new payment needs corrected beneficiary details. If you still want "
                                      "to pay %s, please send us the correct account details, and a new payment can then be made."
                                  % (title[:1].lower() + title[1:], payment["beneficiary"]["name"])]
    supply = "To supply: corrected beneficiary details from the customer, before a new payment (%s)." % rid
    return {"shows": shows, "reply": reply, "supply": supply}


def assembled(case, by_name):
    """Everything the save and the reply are written from: the rows, the summary lines, the draft reply and the findings,
    each from the system's fields. Where the records do not settle a point the reply rests on, the run stops."""
    case = checked_read(case)
    payment = case["payment"]
    pid, iid, bene = payment["payment_id"], case["investigation_id"], payment["beneficiary"]
    rule = _checked_rule(case)
    rows = _trace(case)
    if case["type"] == NOT_RECEIVED:
        part = _not_received(case, rows)
    elif case["type"] == SHORT:
        part = _short(case, rows, rule)
    else:
        part = _returned(case, rows, rule)
    earlier_row, earlier_words = _earlier(case, by_name)
    rows.append(earlier_row)
    for n, r in enumerate(rows, start=1):
        r["number"] = n
    if rule:
        rules = "Bank rules: the system lists %s, %s. %s" % (rule["rule_id"], _plain(rule.get("title")), _plain(case["rule_note"]))
    else:
        rules = 'Bank rules: the system lists none for %s, so no bank rule applies and every row says "%s".' % (iid, NO_RULE)
    lines = ["Payment %s: %s sent %s by %s from %s to %s at %s, charges %s. Investigation %s (%s, raised %s): %s"
             % (pid, money(payment["currency"], payment["amount"]), when(payment["created"]), payment["customer_id"],
                payment["debit_account_id"], bene["name"], bene.get("bank_name"), payment["charges_bearer"], iid,
                TYPE_WORDS[case["type"]], when(case["raised"]), _plain(case["claim"])),
             part["shows"], rules, earlier_words]
    if part["supply"]:
        lines.append(part["supply"])
    reply = part["reply"] + ["", "If you have any further question about this payment, please reply to this message.", "",
                             "Kind regards,", "Payments, %s" % BANK]
    text = "\n".join(reply)
    if re.search(ACCOUNT_IDS, text):
        raise SystemExit("The draft reply for %s holds an account id or an account number. %s" % (iid, NOTHING))
    findings = ["%d. %s: %s (%s; %s; %s)" % (r["number"], r["finding"], r["what_the_records_show"].replace("<br>", "; "),
                                            r["evidence"], r["rule"], r["mark"]) for r in rows]
    return {"investigation_id": iid, "payment_id": pid, "rows": rows, "summary": [_plain(x) for x in lines],
            "reply_text": text, "key_findings": findings, "proposal": "approve the reply to the customer"}


def save_body(worked):
    """The fields of save_investigation_reply, each given to the Tool step as its own argument."""
    worked = _loaded(worked)
    return {"investigation_id": worked["investigation_id"], "reply_text": worked["reply_text"],
            "key_findings": worked["key_findings"], "drafted_by": AUTHOR}


def render_reply(worked, saved):
    """The reply in the shape the instructions set, written only when the system says the draft that was built was
    saved."""
    worked, saved = _loaded(worked), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        raise SystemExit("The payments system did not say that the draft reply for %s was saved. No reply was written. %s"
                         % (worked["investigation_id"], (saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""))
    if draft.get("reply_text") != worked["reply_text"] or draft.get("key_findings") != worked["key_findings"] \
            or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved draft for %s, version %s, does not hold the reply that was built. No reply was written. "
                         "Read the reply drafts on the investigation before relying on any of them."
                         % (worked["investigation_id"], draft["version"]))
    out = ["Summary"] + worked["summary"] + [
        "Saved: version %s of the draft reply is saved on %s. Nothing was sent to the customer, and the investigation stays open."
        % (draft["version"], worked["investigation_id"]),
        "", "Draft proposal. For the payments operator. Not issued.", "",
        "| # | Finding | Evidence | What the records show | Rule | Mark | Note |", "|---|---|---|---|---|---|---|"]
    out += ["| %d | %s | %s | %s | %s | %s | %s |" % (r["number"], r["finding"], r["evidence"], r["what_the_records_show"],
                                                    r["rule"], r["mark"], r["note"]) for r in worked["rows"]]
    return "\n".join(out + ["", "Draft reply. Not sent.", "", worked["reply_text"], "", "Proposal: " + worked["proposal"]])


if __name__ == "__main__":
    # python step.py case.json                          prints what the search is given
    # python step.py "a message that names INV-5001"    prints the investigation id
    if len(sys.argv) == 2 and sys.argv[1].endswith(".json"):
        print(json.dumps(search_by(json.load(open(sys.argv[1], encoding="utf-8"))), indent=1))
    else:
        print(find_investigation_id(" ".join(sys.argv[1:])))
