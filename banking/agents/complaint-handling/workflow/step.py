"""Complaint Handling, the code steps of the workflow. Plain Python, standard library only.

The bank's complaints system gives the complaint with its dates already worked out (acknowledgement due, whether it was
late or never sent and by how many working days, final response due and working days left), its linked records as the
other systems hold them (accounts, the transactions named, cards with their holder and block note, payments with their
timeline and status reports, investigations, loans and loan applications) and the customer's earlier complaints. The
procedure gives the categories, the rule for severity, the time limits, redress, the rule on credit decisions, the
reasons a customer may be vulnerable and the right to escalate. The customer record gives the date the customer
started. So code marks every record by a fixed rule, works out the outcome, the redress, the severity and the
priority, and writes every row, the response to the customer, the log entry and the proposal from those fields.

What only a reader can give is in the customer's own words: which sentences speak of which record, which sentences
the records do not cover, whether the words state a reason the procedure names for a customer who may be vulnerable,
and the category where no linked record decides it. The model step answers those, copying each sentence of the
words letter for letter. Code holds the answer to the words and prints the customer's own sentences, never the model's words.

find_complaint_id(message)                                 the one complaint id in the message
checked_complaint(complaint, asked_for)                    holds the read to the complaint asked for, or stops
prepare(complaint, customer, procedure)                    checks the other reads and builds the model's question
check_answer(complaint, customer, procedure, answer)       holds the model's answer to the words, or stops
save_body(complaint, customer, procedure, judged)          the fields of both saves, as one object
render_reply(complaint, customer, procedure, judged, saved_classification, saved_response)   the reply

complaint is what get_complaint returns, customer what get_customer returns, procedure what get_complaints_procedure
returns, and the saves what save_complaint_classification and save_complaint_response return. A function that cannot
go on stops with one plain sentence (SystemExit), and the step after it does not run.
"""
import json
import re
import sys
from datetime import date
from decimal import Decimal

COMPLAINT_ID = r"(?<!earlier complaint: )(?<!earlier complaint )(?<!earlier complaint, )\bCMP-\d{4}\b"
AUTHOR = "Complaint Handling (workflow form)"
NOTHING = "Nothing was prepared or saved."
NONE = "none"
SUPPORTS = "supports the complaint"
AGAINST = "does not support it"
PROCEDURE = "procedure point"
PERSON = "needs a person"
NEAR = 3
PLACEHOLDER_NAME = "[name and direct line to be added before this is sent]"
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
                "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
                "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40}
CHANNELS = {"email": "by email", "call": "by telephone", "letter": "by letter", "branch": "at one of our branches"}
TEXT_KEYS = ("text", "result", "output", "content", "response")
COMPLAINT_KEYS = ("complaint_id", "customer_id", "status", "channel", "subject", "customer_words", "customer", "dates",
                  "linked_records", "earlier_complaints")
PROCEDURE_KEYS = ("procedure_id", "categories", "severity", "time_limits", "what_a_response_must_contain", "redress",
                  "credit_decisions", "vulnerable_customers", "escalation")
LINKED_KINDS = ("accounts", "transactions", "cards", "payments", "payment_investigations", "loans", "loan_applications")
TABLE_HEAD = "| # | Point | Claim or rule | The records show | Source | Mark | Note |\n|---|---|---|---|---|---|---|"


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


def _clean(text):
    """A text of the procedure as it is printed: without the word in brackets that marks the bank as made up."""
    return _plain(re.sub(r"\s*\((?:invented|simulated)\)", "", str(text or "")))


def when(stamp):
    """2026-11-22 as 22 Nov 2026, and 2026-11-22T10:12 as 22 Nov 2026, 10:12."""
    stamp = str(stamp)
    day = "%d %s %s" % (int(stamp[8:10]), MONTHS[int(stamp[5:7]) - 1], stamp[:4])
    return day + (", " + stamp[11:16] if len(stamp) >= 16 else "")


def _dated(text):
    """Every date written 2026-11-16 in a text, written 16 Nov 2026."""
    return re.sub(r"\b\d{4}-\d{2}-\d{2}\b", lambda m: when(m.group(0)), _plain(text))


def money(amount, currency="USD"):
    """An amount as the system gives it: the currency, a comma between thousands and two decimals."""
    return "{} {:,.2f}".format(currency, Decimal(str(amount)))


def _days(word, n):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def sentences(text):
    """The customer's words as their sentences, in order: each line, split after an end mark."""
    out = []
    for line in str(text or "").splitlines():
        out += [s for s in (_plain(p) for p in re.split(r"(?<=[.!?])\s+", line.strip())) if s]
    return out


def find_complaint_id(message):
    """The one complaint id the message names. An earlier complaint the desk's account names as such does not count.
    No id, or two different ids, stops the run."""
    found = sorted(set(m.upper() for m in re.findall(COMPLAINT_ID, message or "", re.I)))
    if len(found) != 1:
        raise SystemExit("The message must name one complaint by its id, for example CMP-1001. It names %s. %s"
                         % (", ".join(found) if found else "none", NOTHING))
    return found[0]


def checked_complaint(complaint, asked_for=""):
    """The read of the complaint, held to the complaint asked for: the customer's id, or a stop."""
    complaint = _loaded(complaint)
    if not isinstance(complaint, dict) or not complaint.get("complaint_id"):
        raise SystemExit("The complaint was not read. %s" % NOTHING)
    cid = complaint["complaint_id"]
    if asked_for and cid != asked_for:
        raise SystemExit("The message names %s and the complaint that was read is %s. %s" % (asked_for, cid, NOTHING))
    missing = [k for k in COMPLAINT_KEYS if k not in complaint]
    if missing:
        raise SystemExit("The read of %s does not hold %s, so the review cannot be written from it. %s" % (cid, ", ".join(missing), NOTHING))
    if complaint["status"] != "open":
        raise SystemExit("Complaint %s is %s, not open, so no draft is written. %s" % (cid, complaint["status"], NOTHING))
    return {"customer_id": complaint["customer_id"]}


def reasons_of(procedure):
    """The reasons the procedure names for a customer who may be vulnerable, from the words in its brackets."""
    found = re.search(r"\(([^)]*)\)", str(procedure.get("vulnerable_customers") or ""))
    return [r.strip() for r in found.group(1).split(",") if r.strip()] if found else []


def _reads(complaint, customer, procedure):
    """The three reads, checked against each other."""
    complaint = _loaded(complaint)
    checked_complaint(complaint)
    customer, procedure = _loaded(customer), _loaded(procedure)
    cid = complaint["complaint_id"]
    if not isinstance(customer, dict) or customer.get("customer_id") != complaint["customer_id"]:
        raise SystemExit("The customer record that was read is not that of %s, the customer of %s. %s" % (complaint["customer_id"], cid, NOTHING))
    if not customer.get("customer_since"):
        raise SystemExit("The customer record of %s gives no date the customer started. %s" % (complaint["customer_id"], NOTHING))
    missing = [k for k in PROCEDURE_KEYS if not isinstance(procedure, dict) or k not in procedure]
    if missing:
        raise SystemExit("The complaints procedure that was read does not hold %s. %s" % (", ".join(missing), NOTHING))
    if not reasons_of(procedure):
        raise SystemExit("The complaints procedure names no reason for a customer who may be vulnerable. %s" % NOTHING)
    linked = complaint["linked_records"]
    if any(k not in linked for k in LINKED_KINDS):
        raise SystemExit("The linked records of %s are not complete. %s" % (cid, NOTHING))
    if not sentences(complaint["customer_words"]):
        raise SystemExit("Complaint %s holds no words of the customer. %s" % (cid, NOTHING))
    return complaint, customer, procedure


def _records(complaint, customer):
    """Every record the model may tie a sentence to: (id, kind, what it is)."""
    ln = complaint["linked_records"]
    out = [(a["account_id"], "account", "%s, %s, %s" % (a["product"], a["currency"], a["status"])) for a in ln["accounts"]]
    out += [(t["transaction_id"], "transaction", "%s on %s, %s, %s %s" % (t["narrative"], t["account_id"], when(t["date"]),
                                                                       t["direction"], money(t["amount"], t["currency"])))
            for t in ln["transactions"]]
    out += [(c["card_id"], "card", "card ending %s, %s" % (str(c["masked_number"])[-4:], c["status"])) for c in ln["cards"]]
    out += [(p["payment_id"], "payment", "payment of %s made %s, %s" % (money(p["amount"], p["currency"]), when(p["created"]), p["status"]))
            for p in ln["payments"]]
    out += [(i["investigation_id"], "investigation", "payment investigation raised %s, %s" % (when(i["raised"]), i["status"]))
            for i in ln["payment_investigations"]]
    out += [(x.get("loan_id", ""), "loan", "loan, %s" % x.get("status", "")) for x in ln["loans"]]
    out += [(a["application_id"], "loan application", "%s of %s, %s" % (str(a["product"]).replace("_", " "), money(a["amount"], a["currency"]),
                                                                       a["status"])) for a in ln["loan_applications"]]
    out += [(e["complaint_id"], "earlier complaint", "%s, received %s" % (e["subject"], when(e["received"]))) for e in complaint["earlier_complaints"]]
    out.append((customer["customer_id"], "customer record", "the customer's record: name, address, date of birth and since when a customer"))
    return out


def prepare(complaint, customer, procedure):
    """The question for the model: the complaint, the records it may tie sentences to, the categories, the reasons and
    the customer's words as sentences."""
    c, cu, p = _reads(complaint, customer, procedure)
    return {"complaint_id": c["complaint_id"], "customer": c["customer"]["name"], "subject": c["subject"], "channel": c["channel"],
            "categories": [{"category": x["category"], "covers": x["covers"]} for x in p["categories"]],
            "reasons": reasons_of(p),
            "records": [{"id": i, "kind": k, "what": w} for i, k, w in _records(c, cu)],
            "sentences": sentences(c["customer_words"])}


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


def _quoted(given, by_bare, where, faults):
    """The customer's own sentences for a list the model gave, in the order of the words, or faults."""
    if not isinstance(given, list) or not all(isinstance(q, str) for q in given):
        faults.append('"%s" is not a list of sentences' % where)
        return []
    out = []
    for q in given:
        if _bare(q) not in by_bare:
            faults.append('the words "%s" under %s are not a sentence of the customer\'s words, letter for letter' % (_plain(q)[:80], where))
        elif by_bare[_bare(q)] in out:
            faults.append("%s gives a sentence twice" % where)
        else:
            out.append(by_bare[_bare(q)])
    return out


def check_answer(complaint, customer, procedure, answer):
    """The model's answer held to the words: the complaint's id, a category and a reason of the lists, every record
    answered once, and every sentence one of the customer's, letter for letter. Returns the customer's own sentences
    for each part, or stops."""
    c, cu, p = _reads(complaint, customer, procedure)
    cid = c["complaint_id"]
    answer = parse_answer(answer)
    own = sentences(c["customer_words"])
    by_bare = {_bare(s): s for s in own}
    order = {s: n for n, s in enumerate(own)}
    categories = [x["category"] for x in p["categories"]]
    reasons = reasons_of(p)
    faults = []
    if _bare(answer.get("complaint_id")) != cid:
        faults.append("it names complaint %s" % _plain(answer.get("complaint_id")))
    category = _plain(answer.get("category")).lower()
    if category not in categories:
        faults.append('the category "%s", which is not one of %s' % (_plain(answer.get("category")), ", ".join(categories)))
    reason = _plain(answer.get("reason")).lower()
    if reason not in reasons + [NONE]:
        faults.append('the reason "%s", which is not one of %s or none' % (_plain(answer.get("reason")), ", ".join(reasons)))
    reason_sentences = _quoted(answer.get("reason_sentences", []), by_bare, "reason_sentences", faults)
    if reason in reasons and not reason_sentences:
        faults.append("it gives the reason %s and no sentence that states it" % reason)
    if reason == NONE and reason_sentences:
        faults.append("it gives no reason and sentences for one")
    ids = [i for i, _, _ in _records(c, cu)]
    seen, tied = set(), {}
    for item in answer["records"]:
        rid = _bare(item.get("id")) if isinstance(item, dict) else ""
        if rid not in ids:
            faults.append("it answers %s, which is not a record of %s" % (rid or "a record with no id", cid))
            continue
        if rid in seen:
            faults.append("it answers %s twice" % rid)
            continue
        seen.add(rid)
        tied[rid] = sorted(_quoted(item.get("sentences"), by_bare, rid, faults), key=order.get)
    unanswered = [i for i in ids if i not in seen]
    if unanswered:
        faults.append("it does not answer %s" % _ids(unanswered))
    elsewhere = sorted(_quoted(answer.get("not_in_records", []), by_bare, "not_in_records", faults), key=order.get)
    if faults:
        raise SystemExit("The model's answer was not accepted: %s. %s" % ("; ".join(faults), NOTHING))
    return {"complaint_id": cid, "category": category, "reason": reason, "reason_sentences": sorted(reason_sentences, key=order.get),
            "records": tied, "not_in_records": elsewhere}


def _row(point, claim, shows, source, mark, note, about="", counts="", order=10 ** 6):
    return {"point": _plain(point), "claim": _plain(claim), "shows": _plain(shows), "source": _plain(source), "mark": mark,
            "note": _plain(note), "about": about, "counts": counts, "order": order}


def _said(said):
    """The customer's sentences as the Claim cell gives them, dates written out, or that the words do not name it."""
    return " ".join('"%s"' % _dated(s) for s in said) if said else "The customer's words do not name it."


def _first(said, own):
    return min(own.index(s) for s in said) if said else 10 ** 6


def _years(said):
    """The number of years a customer says they have been one, from their sentences, or None."""
    for s in said:
        found = re.search(r"\b(\d+|%s)\s+years?\b" % "|".join(NUMBER_WORDS), s, re.I)
        if found:
            word = found.group(1).lower()
            return int(word) if word.isdigit() else NUMBER_WORDS[word]
    return None


def _ack(dates):
    """The state of the acknowledgement: (state, working days late). state is on time, late, missed or not yet due."""
    if dates["acknowledgement_overdue"]:
        return "missed", dates["acknowledgement_days_late"]
    if dates["acknowledged_late"]:
        return "late", dates["acknowledgement_days_late"]
    return ("on time", 0) if dates["acknowledged_on"] else ("not yet due", 0)


def _fact_rows(c, cu, judged):
    """One row for each record the complaint links and each part of the customer's words, by fixed rules."""
    ln, own, tied = c["linked_records"], sentences(c["customer_words"]), judged["records"]
    cust = c["customer_id"]
    rows = []
    for a in ln["accounts"]:
        said = tied.get(a["account_id"], [])
        if said:
            ok = a["status"] == "open"
            rows.append(_row("The account", _said(said), "%s, %s, %s." % (a["product"], a["currency"], a["status"]), a["account_id"],
                             SUPPORTS if ok else PERSON, "The account is the customer's and is open." if ok else
                             "The account is %s. A person checks what that means for the complaint." % a["status"],
                             about="your account %s" % a["account_id"], order=_first(said, own)))
    groups = []
    for t in ln["transactions"]:
        key = (t["account_id"], t["date"], Decimal(str(t["amount"])), t["narrative"], t["type"], t["direction"])
        for g in groups:
            if g["key"] == key:
                g["items"].append(t)
                break
        else:
            groups.append({"key": key, "items": [t]})
    for g in groups:
        items = g["items"]
        t = items[0]
        tids = [x["transaction_id"] for x in items]
        said = sorted(set(s for i in tids for s in tied.get(i, [])), key=own.index)
        each = "%s %s of %s on %s, %s" % (t["direction"].capitalize(), t["narrative"].lower(), money(t["amount"], t["currency"]),
                                          t["account_id"], when(t["date"]))
        if len(items) > 1 and t["type"] == "fee" and t["direction"] == "debit":
            total = money(Decimal(str(t["amount"])) * len(items), t["currency"])
            rows.append(_row("%s taken %s" % (t["narrative"], "twice" if len(items) == 2 else "%d times" % len(items)), _said(said),
                             "%s, %d entries on one day (%s), %s in all." % (each, len(items), _ids(tids), total), _ids(tids), SUPPORTS,
                             "One charge taken more than once for the same thing on one day is the bank's error from the records alone, "
                             "with no further proof. The records do not say why it happened.",
                             about="the %s of %s taken %s on your account %s" % (t["narrative"].lower(), money(t["amount"], t["currency"]),
                                                                              "twice" if len(items) == 2 else "%d times" % len(items), t["account_id"]),
                             counts="error", order=_first(said, own)) | {"group": items})
        else:
            for x in items:
                one = tied.get(x["transaction_id"], [])
                rows.append(_row("A transaction", _said(one), "%s %s of %s on %s, %s." % (x["direction"].capitalize(), x["narrative"].lower(),
                                                                                       money(x["amount"], x["currency"]), x["account_id"], when(x["date"])),
                                 x["transaction_id"], PERSON, "The records do not show whether this entry was right. A person checks it.",
                                 about="the entry %s on your account %s" % (x["transaction_id"], x["account_id"]), order=_first(one, own)))
    for p in ln["payments"]:
        said = tied.get(p["payment_id"], [])
        line = sorted(p["timeline"], key=lambda e: e["date"])
        sent = [e["date"] for e in line if e["status"] == "sent"]
        credited = [e["date"] for e in line if e["status"] == "credited"]
        parts = ["%s, created %s, status %s." % (money(p["amount"], p["currency"]), when(p["created"]), p["status"])]
        parts.append("Timeline: " + " ".join("%s, %s: %s" % (when(e["date"]), e["status"].replace("_", " "), _plain(e["note"])) for e in line))
        for r in p["status_reports"]:
            extra = ", ".join("%s %s" % (k.replace("_", " "), when(v) if re.match(r"^\d{4}-\d{2}-\d{2}", str(v)) else v)
                              for k, v in r.items() if k not in ("message_id", "type", "date", "summary"))
            parts.append("Status report %s (%s) of %s: %s %s." % (r["message_id"], r["type"], when(r["date"]), _plain(r["summary"]), extra))
        late = sent and credited and (date.fromisoformat(credited[0]) - date.fromisoformat(sent[0])).days
        if late:
            parts.append("Credited %s after it was sent." % _days("day", late))
        if sent and sent[0] == p["created"][:10] and p["status"] == "credited":
            mark, counts = AGAINST, "no error"
            note = ("The bank sent the payment on %s, the day it was made, and the days after are those the timeline gives. The "
                    "procedure gives no redress for a delay at another bank or a payment system when the bank acted within its own times."
                    % when(sent[0]))
        else:
            mark, counts = PERSON, ""
            note = "The timeline does not show the bank sending the payment on the day it was made and the payment credited. A person checks the dates."
        rows.append(_row("The payment", _said(said), " ".join(parts), p["payment_id"], mark, note,
                         about="your payment %s of %s" % (p["payment_id"], money(p["amount"], p["currency"])), counts=counts,
                         order=_first(said, own)) | {"payment": p, "late": late or 0, "sent": sent[0] if sent else ""})
    for i in ln["payment_investigations"]:
        said = tied.get(i["investigation_id"], [])
        rows.append(_row("The payment investigation", _said(said), "%s, raised %s, %s. Claim: %s" % (
            str(i["type"]).replace("_", " ").capitalize(), when(i["raised"]), i["status"], _dated(i["claim"])), i["investigation_id"], PERSON,
            "The investigation is %s. The payments team closes it; the timeline of the payment gives the dates." % i["status"],
            about="the case %s that our payments team opened" % i["investigation_id"], order=_first(said, own)) | {"investigation": i})
    for k in ln["cards"]:
        said = tied.get(k["card_id"], [])
        last4 = str(k["masked_number"])[-4:]
        shows = "Held by %s, card ending %s, status %s." % (k["customer_id"], last4, k["status"])
        if k.get("blocked_by"):
            shows += " Blocked by %s on %s. Note: %s" % (k["blocked_by"], when(k["blocked_at"]), _plain(k.get("block_note")))
        wrong = (k["status"] == "blocked" and k["customer_id"] == cust and
                 "deceased" in ("%s %s" % (k.get("blocked_by"), k.get("block_note"))).lower())
        if wrong:
            rows.append(_row("The card", _said(said), shows, k["card_id"], SUPPORTS,
                             "The deceased accounts process blocked a card held by %s, the customer who complains: the record shows an action "
                             "meant for the cards of the person who died. The card is to be replaced, by a person." % cust,
                             about="your card ending %s" % last4, counts="error", order=_first(said, own)) | {"card": k})
        else:
            rows.append(_row("The card", _said(said), shows, k["card_id"], PERSON,
                             "The records do not settle what the customer says of the card. A person checks it.",
                             about="your card ending %s" % last4, order=_first(said, own)))
    for x in ln["loans"]:
        lid = x.get("loan_id", "")
        said = tied.get(lid, [])
        rows.append(_row("The loan", _said(said), "%s, status %s." % (str(x.get("product", "loan")).replace("_", " "), x.get("status", "")), lid,
                         PERSON, "The records of the loan do not settle the complaint. A person checks it.", about="your loan %s" % lid,
                         order=_first(said, own)))
    for a in ln["loan_applications"]:
        said = tied.get(a["application_id"], [])
        d = a.get("decision") or {}
        shows = "%s of %s over %s months, received %s, status %s." % (str(a["product"]).replace("_", " ").capitalize(), money(a["amount"], a["currency"]),
                                                                       a["term_months"], when(a["received"]), a["status"])
        if a["status"] == "declined" and d.get("policy_id") and d.get("reason"):
            shows += " Declined on %s under %s. Reason: %s" % (when(d["decided_on"]), d["policy_id"], _plain(d["reason"]))
            rows.append(_row("The loan application", _said(said), shows, a["application_id"], AGAINST,
                             "The bank applied its credit policy %s to the figures of the application. Under the procedure a declined loan is "
                             "then not a service failure." % d["policy_id"], about="the decision on your loan application %s" % a["application_id"],
                             counts="no error", order=_first(said, own)) | {"application": a})
        else:
            rows.append(_row("The loan application", _said(said), shows, a["application_id"], PERSON,
                             "The records do not give a decision under a policy. A person checks it.",
                             about="your loan application %s" % a["application_id"], order=_first(said, own)))
    said = tied.get(cu["customer_id"], [])
    if said:
        years = _years(said)
        since = date.fromisoformat(cu["customer_since"])
        received = date.fromisoformat(c["dates"]["received"])
        shows = "Customer since %s." % when(cu["customer_since"])
        if years is None:
            rows.append(_row("What the customer says of themselves", _said(said), shows, cu["customer_id"], PERSON,
                             "The customer record does not settle it. A person checks it.", about="what you told us about yourself",
                             order=_first(said, own)))
        else:
            held = since.replace(year=since.year + years) <= received if not (since.month == 2 and since.day == 29) else False
            rows.append(_row("How long a customer", _said(said), shows, cu["customer_id"], SUPPORTS if held else AGAINST,
                             "The customer record shows that." if held else
                             "The customer record does not show that, so the response cannot say it.",
                             about="how long you have been our customer", order=_first(said, own)) | {"years": years, "held": held})
    for e in sorted(c["earlier_complaints"], key=lambda e: (e["received"], e["complaint_id"])):
        said = tied.get(e["complaint_id"], [])
        same = _plain(e["subject"]).lower() == _plain(c["subject"]).lower()
        rows.append(_row("Earlier complaint", _said(said), "Subject: %s. Received %s. Status %s, outcome %s." % (
            e["subject"], when(e["received"]), e["status"], str(e["outcome"] or "none yet").replace("_", " ")), e["complaint_id"],
            PERSON if same else AGAINST,
            "The same subject as this complaint. A person checks whether the matter repeats." if same else
            "A different matter, by its subject. It neither adds to nor answers this complaint.", order=10 ** 6 + 1))
    if judged["not_in_records"]:
        said = judged["not_in_records"]
        rows.append(_row("What the records do not cover", _said(said), "No linked record covers it.", c["complaint_id"], PERSON,
                         "The systems hold nothing on it. A person checks it before the response is sent, and the response names no cause.",
                         about="the points our records do not cover", order=_first(said, own)) | {"elsewhere": True})
    return rows


def assess(complaint, customer, procedure, judged):
    """Everything the later steps write from: the rows, the category, the severity, the priority, the outcome and the
    redress, each by a fixed rule."""
    c, cu, p = _reads(complaint, customer, procedure)
    cid = c["complaint_id"]
    ln, dates = c["linked_records"], c["dates"]
    facts = _fact_rows(c, cu, judged)
    ack, ack_late = _ack(dates)
    left = dates["working_days_left_for_final_response"]
    vulnerable = judged["reason"] != NONE
    if ln["loan_applications"]:
        category, basis = "lending_decision", "the linked loan application %s" % _ids([a["application_id"] for a in ln["loan_applications"]])
    elif ln["cards"]:
        category, basis = "cards", "the linked card %s" % _ids([k["card_id"] for k in ln["cards"]])
    elif ln["payments"]:
        category, basis = "payments", "the linked payment %s" % _ids([x["payment_id"] for x in ln["payments"]])
    elif any(t["type"] == "fee" for t in ln["transactions"]):
        category, basis = "fees_and_charges", "the linked fee entries %s" % _ids([t["transaction_id"] for t in ln["transactions"] if t["type"] == "fee"])
    else:
        category, basis = judged["category"], "the customer's words, as no linked record decides it"
    blocked = [k for k in ln["cards"] if k["status"] == "blocked" and k["customer_id"] == c["customer_id"]]
    paid_late = [r for r in facts if r.get("late")]
    if vulnerable or blocked:
        severity = "high"
        part = "; ".join(x for x in ("the customer may be vulnerable" if vulnerable else "",
                                     "the customer cannot use the card %s, which is blocked" % _ids([k["card_id"] for k in blocked]) if blocked else "") if x)
    elif ack in ("missed", "late") or left < 0 or paid_late:
        severity = "medium"
        part = "; ".join(x for x in ("a time limit of the procedure was missed: the acknowledgement" if ack in ("missed", "late") else "",
                                     "a time limit of the procedure was missed: the final response" if left < 0 else "",
                                     "the money of %s was in transit for %s" % (_ids([r["source"] for r in paid_late]), _days("day", paid_late[0]["late"]))
                                     if paid_late else "") if x)
    else:
        severity, part = "low", "nothing the records show fits a higher level"
    urgent = []
    if 0 <= left <= NEAR:
        urgent.append("the final response is due in %s" % _days("working day", left))
    elif left < 0:
        urgent.append("the final response was due on %s" % when(dates["final_response_due"]))
    if ack == "missed":
        urgent.append("the acknowledgement was never sent and is %s late" % _days("working day", ack_late))
    elif ack == "late":
        urgent.append("the acknowledgement was sent %s late" % _days("working day", ack_late))
    priority = "urgent" if urgent else "priority" if vulnerable else "normal"
    errors = [r for r in facts if r["counts"] == "error"]
    fine = [r for r in facts if r["counts"] == "no error"]
    if ack in ("missed", "late"):
        errors.append({"point": "The acknowledgement", "about": "the acknowledgement of your complaint", "source": cid})
    if errors and fine:
        outcome = "partly_upheld"
    elif errors:
        outcome = "upheld"
    elif fine:
        outcome = "not_upheld"
    else:
        raise SystemExit("The records settle no part of %s: no linked record shows an error of the bank or that it acted correctly, and the "
                         "time limits were kept. A complaints officer reviews it. %s" % (cid, NOTHING))
    refunds = [r for r in facts if r.get("group")]
    redress, account, description = Decimal("0"), "", ""
    if refunds:
        g = refunds[0]["group"]
        redress = Decimal(str(g[0]["amount"])) * (len(g) - 1)
        account = g[0]["account_id"]
        description = "%s of the %s entries %s of %s, refunded" % ("one" if len(g) == 2 else "%d" % (len(g) - 1), g[0]["narrative"].lower(),
                                                                 _ids([t["transaction_id"] for t in g]), when(g[0]["date"]))
    return {"c": c, "cu": cu, "p": p, "facts": facts, "ack": ack, "ack_late": ack_late, "left": left, "vulnerable": vulnerable,
            "category": category, "basis": basis, "severity": severity, "part": part, "urgent": urgent, "priority": priority,
            "errors": errors, "fine": fine, "outcome": outcome, "redress": redress, "account": account, "description": description,
            "currency": refunds[0]["group"][0]["currency"] if refunds else "USD", "judged": judged}


def _procedure_rows(a):
    c, p, cid = a["c"], a["p"], a["c"]["complaint_id"]
    pid, dates, tl = p["procedure_id"], c["dates"], p["time_limits"]
    rows = []
    if a["ack"] == "missed":
        got = "Received %s. Due %s. Never sent: %s late." % (when(dates["received"]), when(dates["acknowledge_due"]), _days("working day", a["ack_late"]))
    elif a["ack"] == "late":
        got = "Received %s. Due %s. Sent %s: %s late." % (when(dates["received"]), when(dates["acknowledge_due"]), when(dates["acknowledged_on"]),
                                                        _days("working day", a["ack_late"]))
    elif a["ack"] == "on time":
        got = "Received %s. Due %s. Sent %s, within the limit." % (when(dates["received"]), when(dates["acknowledge_due"]), when(dates["acknowledged_on"]))
    else:
        got = "Received %s. Due %s. Not sent yet, and not yet due." % (when(dates["received"]), when(dates["acknowledge_due"]))
    rows.append(_row("Acknowledgement", _clean(tl["acknowledge"]) + " " + _clean(tl["working_days"]), got, "%s, time limits; %s" % (pid, cid),
                     PROCEDURE, "Missed: a time limit of the procedure." if a["ack"] in ("missed", "late") else "The time limit was kept."))
    left = a["left"]
    rows.append(_row("Final response", _clean(tl["final_response"]), "Due %s. %s." % (
        when(dates["final_response_due"]), ("%s left" % _days("working day", left)) if left >= 0 else "Past due"), "%s, time limits; %s" % (pid, cid),
        PROCEDURE, ("Urgent: %s." % a["urgent"][0]) if a["urgent"] and "final response" in a["urgent"][0] else "Not near."))
    if a["ack"] in ("missed", "late"):
        rows.append(_row("Late acknowledgement", _clean(tl["late_acknowledgement"]), "The acknowledgement %s." % (
            "was never sent" if a["ack"] == "missed" else "was late"), "%s, time limits" % pid, PROCEDURE,
            "The response admits it and apologises for it."))
    rd = p["redress"]
    if a["redress"]:
        shows = "Refund %s to %s: %s." % (money(a["redress"], a["currency"]), a["account"], a["description"])
    elif a["errors"]:
        shows = "No refund: the records show no amount wrongly charged."
    else:
        shows = "No redress: the records show no bank error."
    rule = _clean(rd["when_it_applies"]) + " " + _clean(rd["what_it_covers"]) if a["errors"] else _clean(rd["when_it_does_not_apply"])
    rows.append(_row("Redress", rule, shows, "%s, redress" % pid, PROCEDURE,
                     "Credited only when the complaints officer sends the response." if a["redress"] else "Nothing is proposed to end the complaint."))
    if a["errors"]:
        rows.append(_row("Goodwill payment", _clean(rd["what_it_covers"]), "The records do not show what trouble the customer was put to.",
                         "%s, redress" % pid, PERSON, "Whether to offer a goodwill payment is for the complaints officer. None is proposed."))
    if any(r.get("application") for r in a["facts"]):
        rows.append(_row("Credit decisions", _clean(p["credit_decisions"]), "The application was declined under the credit policy the record names.",
                         "%s, credit decisions" % pid, PROCEDURE, "The response explains the reason and how to ask for a review, and promises no result."))
    if a["vulnerable"]:
        j = a["judged"]
        rows.append(_row("A customer who may be vulnerable", _clean(p["vulnerable_customers"]),
                         "Reason named by the procedure: %s. The customer's words: %s" % (j["reason"], _said(j["reason_sentences"])),
                         "%s, vulnerable customers; %s" % (pid, cid), PROCEDURE,
                         "Flagged for the reason the customer's words state, and no more. One named person handles it, in a plain and kind tone."))
    if any(r.get("card") for r in a["facts"]):
        rows.append(_row("Card replacement", "The card is to be replaced.", "The records show no replacement requested.",
                         _ids([r["source"] for r in a["facts"] if r.get("card")]), PERSON, "A person at the bank replaces the card."))
    rows.append(_row("Who answers further questions", _clean(p["what_a_response_must_contain"][-1]), "The records give no name or direct line.",
                     "%s, what a response must contain" % pid, PERSON, "A person adds the name and direct line before the response is sent."))
    return rows


def rows_of(a):
    facts = sorted(a["facts"], key=lambda r: r["order"])
    return facts + _procedure_rows(a)


def _letter(a):
    c, p, j = a["c"], a["p"], a["judged"]
    name = c["customer"]["name"]
    paras = []
    if a["vulnerable"]:
        paras.append(("We are very sorry for your loss." if "bereavement" in j["reason"] else
                      "We are very sorry to hear how hard things have been for you.") +
                     " One person at the bank will deal with this matter for you from now on.")
    first = 'Thank you for your complaint, which we received %s on %s, under the subject "%s".' % (
        CHANNELS.get(c["channel"], "by " + c["channel"]), when(c["dates"]["received"]), _plain(c["subject"]))
    raised = [r for r in sorted(a["facts"], key=lambda r: r["order"]) if r["about"] and r["order"] < 10 ** 6]
    if raised:
        first += " You raised these points, in this order: %s." % "; ".join(r["about"] for r in raised)
    paras.append(first)
    found = []
    for r in sorted(a["facts"], key=lambda r: r["order"]):
        if r.get("group"):
            g = r["group"]
            found.append("Our records show the %s of %s taken %s from your account %s on %s (%s). One fee was due, so the other%s taken in error." % (
                g[0]["narrative"].lower(), money(g[0]["amount"], g[0]["currency"]), "twice" if len(g) == 2 else "%d times" % len(g), g[0]["account_id"],
                when(g[0]["date"]), _ids([t["transaction_id"] for t in g]), " was" if len(g) == 2 else "s were"))
        elif r.get("payment"):
            x = r["payment"]
            line = "; ".join("%s, %s" % (when(e["date"]), _plain(e["note"]).rstrip(".")[:1].lower() + _plain(e["note"]).rstrip(".")[1:])
                             for e in sorted(x["timeline"], key=lambda e: e["date"]))
            text = "The record of your payment %s of %s gives these dates: %s." % (x["payment_id"], money(x["amount"], x["currency"]), line)
            for s in x["status_reports"]:
                if s.get("status"):
                    text += " The status report %s of %s gives the status %s." % (s["message_id"], when(s["date"]), s["status"])
            if r["counts"] == "no error":
                text += " We sent the payment on %s, the day you made it." % when(r["sent"])
            if r["late"]:
                text += " It was credited %s after it was sent." % _days("day", r["late"])
            found.append(text)
        elif r.get("investigation"):
            i = r["investigation"]
            found.append("The case %s that our payments team opened on %s is %s." % (i["investigation_id"], when(i["raised"]), i["status"]))
        elif r.get("application"):
            x, d = r["application"], r["application"]["decision"]
            found.append("Your application %s for a %s of %s over %s months, received on %s, was declined on %s under our credit policy %s. "
                         "The reason our record gives is: %s" % (x["application_id"], str(x["product"]).replace("_", " "), money(x["amount"], x["currency"]),
                                                                 x["term_months"], when(x["received"]), when(d["decided_on"]), d["policy_id"], _plain(d["reason"])))
        elif r.get("card"):
            k = r["card"]
            found.append("Your card ending %s was blocked on %s by our deceased accounts process. That process is for the cards of the person "
                         "who has died, and this card is your own, so it should not have been blocked." % (str(k["masked_number"])[-4:], when(str(k["blocked_at"])[:10])))
        elif "years" in r and not r["held"]:
            found.append("You told us how long you have been our customer. Our customer record shows you as a customer since %s, so a letter "
                         "from us cannot say what you told us until a person at the bank has checked it with you." % when(a["cu"]["customer_since"]))
        elif r.get("elsewhere"):
            found.append("Our records do not cover the other points you raised. A person at the bank will look into them and tell you what they find.")
    dates = c["dates"]
    if a["ack"] == "missed":
        found.append("We should have acknowledged your complaint by %s, and we never sent you an acknowledgement. That is %s late, and we "
                     "apologise for it." % (when(dates["acknowledge_due"]), _days("working day", a["ack_late"])))
    elif a["ack"] == "late":
        found.append("We should have acknowledged your complaint by %s, and we did so only on %s, %s late. We apologise for that." % (
            when(dates["acknowledge_due"]), when(dates["acknowledged_on"]), _days("working day", a["ack_late"])))
    if a["outcome"] == "upheld":
        found.append("We have upheld your complaint.")
    elif a["outcome"] == "partly_upheld":
        found.append("We have partly upheld your complaint: we were at fault on %s, and not on %s." % (
            _ids([r["about"] for r in a["errors"]]), _ids([r["about"] for r in a["fine"]])))
    else:
        found.append("We have not upheld your complaint, because the records show no bank error.")
    paras.append(" ".join(found))
    do = []
    if a["redress"]:
        do.append("We will refund %s to your account %s once this response is approved and sent." % (money(a["redress"], a["currency"]), a["account"]))
    if any(r.get("card") for r in a["facts"]):
        do.append("A person at the bank will arrange a replacement card for you and tell you when it is on its way.")
    if any(r.get("application") for r in a["facts"]):
        review = re.search(r"may ask for a review: (.*?)\.", _clean(p["credit_decisions"]))
        do.append("You may ask for a review: %s. We cannot promise a different result." % (review.group(1) if review else _clean(p["credit_decisions"]).rstrip(".")))
    if not a["errors"]:
        do.append("Under our complaints procedure there is no redress where we acted correctly or a delay was at another bank, so we are "
                  "not able to offer a payment. We hope these facts explain what happened.")
    else:
        do.append("We are sorry for the trouble this has caused you.")
    paras.append(" ".join(do))
    paras.append(re.sub(r"\bthe customer\b", "you", re.sub(r"\bThe customer\b", "You", _clean(p["escalation"]))))
    paras.append("If you have any questions, please contact %s." % PLACEHOLDER_NAME)
    return "Dear %s,\n\n%s\n\nYours sincerely,\n\nComplaints team\nMeridian Trust Bank" % (name, "\n\n".join(paras))


def _ack_words(a):
    """The acknowledgement in a few words: never sent, late, within the limit or not yet due."""
    dates = a["c"]["dates"]
    if a["ack"] == "missed":
        return "never acknowledged, %s late" % _days("working day", a["ack_late"])
    if a["ack"] == "late":
        return "acknowledged %s, %s late" % (when(dates["acknowledged_on"]), _days("working day", a["ack_late"]))
    if a["ack"] == "on time":
        return "acknowledged %s, within the limit" % when(dates["acknowledged_on"])
    return "not acknowledged yet, due %s" % when(dates["acknowledge_due"])


def _log(a):
    c, dates = a["c"], a["c"]["dates"]
    ack = _ack_words(a)
    redress = ("%s to %s, %s" % (money(a["redress"], a["currency"]), a["account"], a["description"])) if a["redress"] else "none"
    return ("%s, %s (%s). Category: %s. Severity: %s. Received %s %s; %s; final response due %s. Outcome: %s. Redress: %s. "
            "Approved by: the person who approves the response is named when it is approved." % (
                c["complaint_id"], c["customer"]["name"], c["customer_id"], a["category"].replace("_", " "), a["severity"],
                when(dates["received"]), CHANNELS.get(c["channel"], "by " + c["channel"]), ack, when(dates["final_response_due"]),
                a["outcome"].replace("_", " "), redress))


def _reasoning(a):
    return ("Category %s, from %s. Severity %s under the procedure's rule for severity: %s. Priority %s%s." % (
        a["category"].replace("_", " "), a["basis"], a["severity"], a["part"], a["priority"],
        (": " + "; ".join(a["urgent"])) if a["urgent"] else ""))


def save_body(complaint, customer, procedure, judged):
    """The fields of both saves as one object: save_complaint_classification takes category to reasoning, and
    save_complaint_response takes response_text to log_entry. drafted_by goes to both."""
    a = assess(complaint, customer, procedure, judged)
    j = judged
    return {"complaint_id": a["c"]["complaint_id"], "category": a["category"], "severity": a["severity"], "may_be_vulnerable": a["vulnerable"],
            "vulnerability_reason": j["reason"] if a["vulnerable"] else "", "priority": a["priority"], "reasoning": _reasoning(a),
            "response_text": _letter(a), "outcome": a["outcome"], "redress_amount": float(a["redress"]), "redress_currency": a["currency"],
            "redress_account_id": a["account"], "redress_description": a["description"],
            "late_acknowledgement_admitted": a["ack"] in ("missed", "late"), "log_entry": _log(a), "drafted_by": AUTHOR}


CLASSIFICATION_FIELDS = ("category", "severity", "may_be_vulnerable", "vulnerability_reason", "priority", "reasoning")
RESPONSE_FIELDS = ("response_text", "outcome", "redress_amount", "redress_currency", "redress_account_id", "redress_description",
                   "late_acknowledgement_admitted", "log_entry")


def _saved(saved, what, cid, body, fields):
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(saved, dict) or saved.get("applied") is not True or not isinstance(draft, dict):
        raise SystemExit("The complaints system did not say that the %s of %s was saved: %s. No reply is written."
                         % (what, cid, _plain(saved.get("detail") if isinstance(saved, dict) else saved)[:300] or "no answer"))
    if any(draft.get(k) != body[k] for k in fields):
        raise SystemExit("The %s the complaints system saved on %s is not the one that was built. Read the drafts on the complaint." % (what, cid))
    return draft["version"]


def _proposal(a):
    outcome = a["outcome"].replace("_", " ")
    out = ["Proposal: approve the response: %s." % outcome]
    why = list(a["urgent"])
    if why or a["vulnerable"]:
        text = ("urgent, " + ", and ".join(why)) if why else ""
        if a["vulnerable"]:
            may = "the customer may be vulnerable because of %s" % a["judged"]["reason"]
            text = "%s; %s" % (text, may) if text else may
        out.append("Priority handling: %s." % text)
    if a["redress"]:
        out.append("Refund %s to %s: %s." % (money(a["redress"], a["currency"]), a["account"], a["description"]))
    elif a["errors"]:
        out.append("No refund: no amount was wrongly charged, and any goodwill payment is the complaints officer's to decide.")
    else:
        out.append("No redress: the records show no bank error.")
    cards = [r["source"] for r in a["facts"] if r.get("card")]
    if cards:
        out.append("A person replaces card %s." % _ids(cards))
    out.append("The complaints officer approves and sends the response; any redress is credited only then.")
    return " ".join(out)


def render_reply(complaint, customer, procedure, judged, saved_classification, saved_response):
    """The reply, written only when the system says both drafts that were built are saved."""
    a = assess(complaint, customer, procedure, judged)
    c, cid, dates = a["c"], a["c"]["complaint_id"], a["c"]["dates"]
    body = save_body(complaint, customer, procedure, judged)
    v1 = _saved(saved_classification, "classification", cid, body, CLASSIFICATION_FIELDS)
    v2 = _saved(saved_response, "response", cid, body, RESPONSE_FIELDS)
    j = judged
    if a["priority"] == "urgent":
        priority = "Priority: urgent, because %s." % ", and ".join(a["urgent"])
    elif a["priority"] == "priority":
        priority = "Priority: priority handling, because the customer may be vulnerable."
    else:
        priority = "Priority: normal."
    vulnerable = ("May be vulnerable: yes, %s, in the customer's own words: %s" % (j["reason"], _said(j["reason_sentences"])) if a["vulnerable"] else
                  "May be vulnerable: no. The customer's words state no reason the procedure names, and nothing is flagged.")
    evidence = []
    if a["errors"]:
        evidence.append("the records show an error of the bank on %s" % _ids(["%s (%s)" % (r["point"].lower(), r["source"]) for r in a["errors"]]))
    if a["fine"]:
        evidence.append("the records show the bank acted correctly on %s" % _ids(["%s (%s)" % (r["point"].lower(), r["source"]) for r in a["fine"]]))
    ack = _ack_words(a)
    lines = ["Customer: %s (%s). Complaint %s, received %s on %s: %s." % (c["customer"]["name"], c["customer_id"], cid,
                                                                       CHANNELS.get(c["channel"], "by " + c["channel"]), when(dates["received"]), _plain(c["subject"])),
             "Category: %s. Severity: %s, the level the procedure's rule for severity gives for: %s Here: %s. %s" % (
                 a["category"].replace("_", " "), a["severity"], _clean(a["p"]["severity"][a["severity"]]), a["part"], priority),
             vulnerable,
             "Proposed outcome: %s; %s." % (a["outcome"].replace("_", " "), "; ".join(evidence)),
             ("Proposed redress: %s to %s, %s." % (money(a["redress"], a["currency"]), a["account"], a["description"])) if a["redress"] else
             "Proposed redress: none.",
             "Dates: acknowledge by %s, %s; final response due %s, %s." % (
                 when(dates["acknowledge_due"]), ack, when(dates["final_response_due"]),
                 ("%s left" % _days("working day", a["left"])) if a["left"] >= 0 else "past due"),
             "Saved: the classification as version %s and the response as version %s, as drafts in the complaints system. Nothing is sent "
             "and no money moves." % (v1, v2)]
    table = [TABLE_HEAD] + ["| %d | %s | %s | %s | %s | %s | %s |" % (n, r["point"], r["claim"], r["shows"], r["source"], r["mark"], r["note"])
                            for n, r in enumerate(rows_of(a), 1)]
    return "\n".join(["Summary"] + lines + ["", "Draft review. For the complaints officer. Not issued.", ""] + table +
                     ["", "Draft response to the customer. Not sent.", "", body["response_text"], "", "Entry for the complaints log.",
                      body["log_entry"], "", _proposal(a)])


if __name__ == "__main__":
    # python step.py complaint.json customer.json procedure.json answer.json   prints the body of the saves
    # python step.py "a message that names CMP-1001"                          prints the complaint id
    if len(sys.argv) == 5 and sys.argv[1].endswith(".json"):
        reads = [json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4]]
        answer = open(sys.argv[4], encoding="utf-8").read()
        print(json.dumps(save_body(*reads, check_answer(*reads, answer)), indent=1))
    else:
        print(find_complaint_id(" ".join(sys.argv[1:])))
