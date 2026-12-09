"""Events: simulate new items and tell subscribers with a plain-language message."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request

from .ibanutil import make_iban
from .seed_base import BANK_BY_CODE, d_ago
from .seed_cmp import sim_complaint
from .seed_crm import sim_meeting
from .seed_col import sim_call
from .seed_funds import sim_batch
from .seed_itops import sim_incident
from .seed_lend import installment
from .seed_onb import sim_application as sim_onboarding, sim_review
from .seed_pay import NO_RULE_NOTE, RULE_NOTES, _bene
from .seed_recon import sim_break
from .seed_reg import sim_publication
from .seed_scen1 import alert_priority
from .store import Store, now_iso
from .webhook_check import refuse_reason

KINDS = ["screening-alert", "payment-repair", "payment-investigation", "loan-application", "fraud-case",
         "reconciliation-break", "regulator-publication", "onboarding-application", "kyc-review", "complaint",
         "collections-call", "incident", "contribution-batch", "client-meeting", "monitoring-alert"]
SYSTEM_OF = {"screening-alert": "screening", "payment-repair": "payments", "payment-investigation": "payments",
             "loan-application": "lending", "fraud-case": "fraud", "reconciliation-break": "recon",
             "regulator-publication": "regulator", "onboarding-application": "onboarding", "kyc-review": "onboarding",
             "complaint": "complaints", "collections-call": "collections", "incident": "itops",
             "contribution-batch": "funds", "client-meeting": "crm", "monitoring-alert": "aml"}
TIMEOUT = 10


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is not followed: it could lead from an allowed address to one that is not."""

    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


# ----------------------------------------------------------------- sending

def _post(store: Store, sub: dict, payload: dict, event_id: str) -> None:
    started = now_iso()
    outcome = {"event_id": event_id, "subscription_id": sub["subscription_id"], "url": sub["url"],
               "sent_at": started, "status": "failed", "http_status": None, "error": ""}
    reason = refuse_reason(sub["url"], store.settings.webhook_hosts, store.settings.on_cluster, resolve=True)
    if reason:
        outcome["error"] = f"Not sent. {reason}"
        with store.lock:
            store.events.append(outcome)
        return
    try:
        headers = {"Content-Type": "application/json"}
        if sub.get("header_name"):
            headers[sub["header_name"]] = sub.get("secret_value", "")
        req = urllib.request.Request(sub["url"], data=json.dumps(payload).encode(), headers=headers, method="POST")
        with _OPENER.open(req, timeout=TIMEOUT) as resp:
            outcome["http_status"] = resp.status
            outcome["status"] = "delivered" if 200 <= resp.status < 300 else "failed"
    except urllib.error.HTTPError as exc:
        outcome["http_status"] = exc.code
        outcome["error"] = f"HTTP {exc.code}"
    except Exception as exc:  # never fails the caller
        outcome["error"] = f"{type(exc).__name__}: {exc}"
    with store.lock:
        store.events.append(outcome)


def dispatch(store: Store, kind: str, item_id: str, message: str, wait: bool = False) -> list[dict]:
    """Send to every matching subscription in the background. Returns what was queued."""
    event_id = f"EVT-{store.next_number('event', 1):04d}"
    payload = {"message": message, "event_type": kind, "item_id": item_id, "system": SYSTEM_OF[kind], "demo_data": True}
    queued, threads = [], []
    with store.lock:
        subs = [s for s in store.subscriptions if s["event_kind"] in ("*", kind)]
        store.events.append({"event_id": event_id, "subscription_id": None, "url": None, "sent_at": now_iso(),
                             "status": "created", "http_status": None, "error": "", "event_type": kind,
                             "item_id": item_id, "subscribers": len(subs)})
    for s in subs:
        t = threading.Thread(target=_post, args=(store, s, payload, event_id), daemon=True)
        t.start()
        threads.append(t)
        queued.append({"subscription_id": s["subscription_id"], "status": "queued"})
    if wait:
        for t in threads:
            t.join(TIMEOUT + 2)
    return queued


# ----------------------------------------------------------------- simulate

def _screening(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today
    templates = [
        ("CUS-1001", dict(name="Ilvana Marrowitz", dob="1957-06-06", nat="XA", idn="ALD-770112", category="sanctions",
                                          pob="Velmora, Aldoria", addr="Harbour Steps 2, Velmora, Aldoria"), 77),
        ("CUS-1011", dict(name="Tobias Wrenfeld", dob=None, nat=None, idn="", category="sanctions", pob="",
                                          addr="Millrace Walk 70, Tallowby, Meridia"), 83),
        ("CUS-1013", dict(name="Cassius Dunmoor", dob="1965-09-04", nat="XM", idn="", category="pep", pob="Port Ilvane, Meridia",
                                          addr=""), 90),
        ("CUS-1016", dict(name="Isolda Pennywhistle-Rae", dob="1999-11-22", nat="XM", idn=d["customers"]["CUS-1016"]["id_number"],
                          category="sanctions", pob="Port Ilvane, Meridia", addr=""), 97),
    ]
    cid, e, score = templates[n % 4]
    eid = f"WL-{9500 + store.next_number('sim_wl', 1)}"
    d["watchlist"][eid] = {"entry_id": eid, "list_name": "Meridia Consolidated Demonstration List (simulated)",
                           "category": e["category"], "name": e["name"], "aliases": [], "date_of_birth": e["dob"],
                           "year_of_birth": int(e["dob"][:4]) if e["dob"] else None,
                           "place_of_birth": e["pob"], "address": e["addr"], "nationality": e["nat"],
                           "nationality_name": None, "id_number": e["idn"], "listed_on": d_ago(today, 20),
                           "reason": "Simulated example entry.", "related_persons": [],
                           "remarks": ""}
    aid = f"SCR-{2100 + store.next_number('sim_scr', 1)}"
    d["screening_alerts"][aid] = {"alert_id": aid, "status": "open", "created": today.isoformat(), "customer_id": cid,
                                  "entry_id": eid, "match_score": score, "matched_fields": ["name (similar)"],
                                  "earlier_alert_ids": [], "screening_type": "periodic rescreen",
                                  "recommendations": [], "closure": None}
    name = d["customers"][cid]["name"]
    return aid, (f"A new screening alert {aid} has arrived in the screening system. It compares customer {cid} ({name}) "
                 f"with list entry {eid} ({e['name']}) and has a match score of {score}. It is open and needs a recommendation. "
                 f"Read it with get_screening_alert in the screening system.")


def _new_payment(store: Store, num: int, amount: float, bene: dict, status: str, bearer="SHA", purpose="", reference="",
                 messages=None, timeline=None) -> dict:
    d, today = store.data, store.settings.bank_today
    pid = store.next_free("sim_pay", 1, d["payments"], lambda n: f"PAY-{6300 + n}")
    acc = d["accounts"][f"ACC-{num}-01"]
    d["payments"][pid] = {"payment_id": pid, "customer_id": f"CUS-{num}", "debit_account_id": acc["account_id"],
                          "amount": amount, "currency": "USD", "created": today.isoformat(), "status": status,
                          "beneficiary": bene, "charges_bearer": bearer, "purpose_code": purpose, "reference": reference,
                          "narrative": reference, "corridor": f"XM->{bene['country']}",
                          "timeline": timeline or [{"date": today.isoformat(), "status": "submitted", "note": "Submitted."}],
                          "messages": [], "recall": None, "repair_id": None}
    p = d["payments"][pid]
    for i, (mtype, direction, summary, key) in enumerate(messages or [], start=1):
        p["messages"].append({"message_id": f"MSG-{pid[4:]}-{i}", "type": mtype, "direction": direction,
                              "date": today.isoformat(), "summary": summary, "key_fields": key})
    return p


def _repair(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today
    kind = n % 4
    if kind == 0:
        good = make_iban("XT", "TESL", "61000330001118")
        b = _bene("Ambrel Tile Merchants", "TESL", "61000330001118", "Kiln Row 5", "Ambrel, Tessaly", "XT")
        b["iban"] = good[:-1] + str((int(good[-1]) + 1) % 10)
        rule, code, why, fields = "MTB-PAY-RULE-101", "AC01", "The beneficiary IBAN fails the check-digit test.", {"beneficiary_iban": b["iban"]}
    elif kind == 1:
        b = _bene("Duskmere Timber Yard", "ROVA", "30770440002290", "Saw Lane 9", "Duskmere, Rovaland", "XR")
        b["bic"] = "ALDBXAA1"
        rule, code, why, fields = "MTB-PAY-RULE-102", "RC01", "The BIC does not match the bank named in the payment.", {"beneficiary_bic": "ALDBXAA1"}
    elif kind == 2:
        b = _bene("Brevnia Cable Supply", "BRVN", "40550770003345", "", "", "XB", address=False)
        rule, code, why, fields = "MTB-PAY-RULE-103", "BE04", "Cross-border payment with no beneficiary address.", {"beneficiary_address": "(missing)"}
    else:
        b = _bene("Rovaland Lab Equipment", "ROVA", "30770550004471", "Test Street 2", "Duskmere, Rovaland", "XR")
        rule, code, why, fields = "MTB-PAY-RULE-104", None, "No purpose code for the Meridia to Rovaland corridor.", {"purpose_code": "(missing)"}
    num = [1011, 1013, 1018, 1024][kind]
    p = _new_payment(store, num, 2100.0 + 350 * kind, b, "held", reference=f"Invoice SIM-{kind + 1}",
                     messages=[("pacs.008", "outbound (held)", "Customer credit transfer, not yet sent.",
                                {"beneficiary_name": b["name"], **fields})],
                     timeline=[{"date": today.isoformat(), "status": "submitted", "note": "Customer submitted the payment."},
                               {"date": today.isoformat(), "status": "held", "note": f"Held: {why}"}])
    rid = f"REP-{7100 + store.next_number('sim_rep', 1)}"
    p["repair_id"] = rid
    m = p["messages"][0]
    d["repairs"][rid] = {"repair_id": rid, "payment_id": p["payment_id"], "status": "held", "held_since": today.isoformat(),
                         "held_message": {"type": m["type"], "summary": m["summary"], "key_fields": m["key_fields"]},
                         "stop_reason": why, "rule_id": rule, "iso_reason_code": code, "proposals": [], "release": None}
    return rid, (f"A payment of USD {p['amount']:.2f} ({p['payment_id']}) from customer {p['customer_id']} was held and is now "
                 f"repair item {rid} in the payments system. It stopped because: {why} The bank rule is {rule}. "
                 f"Read it with get_repair_item and propose a correction.")


def _investigation(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today
    kind = n % 4
    bene = _bene("Velmora Garden Centre", "ALDB", "55210440005512", "Market Street 3", "Velmora, Aldoria", "XA")
    specs = [
        ("beneficiary_not_received", "SHA", "The customer says the beneficiary has not received the payment.",
         [("pacs.008", "outbound", "Customer credit transfer sent.", {}),
          ("pacs.002", "inbound", "Settlement completed.", {"status": "ACSC"})]),
        ("amount_short", "OUR", "The beneficiary says the amount received was lower than the amount sent.",
         [("pacs.008", "outbound", "Sent with charges OUR.", {"charges": "OUR"}),
          ("pacs.008", "inbound", "Intermediary onward message with a deducted charge.", {"deducted_charge": "25.00 USD"})]),
        ("payment_returned", "SHA", "The customer sees the money back and asks why.",
         [("pacs.008", "outbound", "Customer credit transfer sent.", {}),
          ("pacs.004", "inbound", "Payment return. The account number is closed.", {"return_reason": "AC04"})]),
        ("payment_returned", "SHA", "The customer sees the money back and asks why.",
         [("pacs.008", "outbound", "Customer credit transfer sent.", {}),
          ("pacs.004", "inbound", "Payment return. The account number is incorrect.", {"return_reason": "AC01"})]),
    ]
    typ, bearer, claim, msgs = specs[kind]
    rule_ids = [[], ["MTB-PAY-RULE-105"], ["MTB-PAY-RULE-106"], ["MTB-PAY-RULE-106"]][kind]
    num = [1014, 1018, 1006, 1016][kind]
    p = _new_payment(store, num, 1500.0 + 200 * kind, bene, "returned" if typ == "payment_returned" else "credited",
                     bearer=bearer, reference=f"Invoice SIM-I{kind + 1}", messages=msgs)
    iid = f"INV-{5100 + store.next_number('sim_inv', 1)}"
    d["investigations"][iid] = {"investigation_id": iid, "payment_id": p["payment_id"], "customer_id": p["customer_id"],
                                "status": "open", "type": typ, "raised": today.isoformat(), "raised_by": "Contact centre",
                                "claim": claim, "rule_ids": rule_ids, "rule_note": RULE_NOTES.get(rule_ids[0], NO_RULE_NOTE) if rule_ids else NO_RULE_NOTE,
                                "reply_drafts": []}
    name = d["customers"][p["customer_id"]]["name"]
    amount = f"USD {p['amount']:,.2f}"
    words = [f"I sent {amount} to {bene['name']} and they tell me it has not arrived. Please find out where it is. {name}",
             f"{bene['name']} says that less than the {amount} I sent arrived. I paid all the charges. Why is it short? {name}",
             f"I can see {amount} back in my account. It was my payment to {bene['name']}. Why did it come back? {name}",
             f"My payment of {amount} to {bene['name']} is back in my account. What went wrong, and what do I do now? {name}"][kind]
    d["investigations"][iid]["as_raised"] = {
        "from": {"kind": "customer", "customer_id": p["customer_id"], "name": name},
        "channel": "Secure message in online banking", "text": words}
    return iid, (f"A new payment investigation {iid} has arrived in the payments system for payment {p['payment_id']} "
                 f"(customer {p['customer_id']}). Claim: {claim} Read it with get_payment_investigation and draft a reply.")


def _application(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today
    kind = n % 4
    aid = f"LAP-{8100 + store.next_number('sim_lap', 1)}"
    specs = [
        (1014, "personal_loan", 9000.0, 24, 9.5, "Car purchase", ["identity_document", "payslips_3_months",
                                                                "bank_statements_3_months", "employment_letter"]),
        (1024, "business_loan_small", 40000.0, 36, 10.5, "New dental scanner", ["company_registration", "financial_statements"]),
        (1016, "personal_loan", 5000.0, 18, 9.5, "Laptop and desk", ["identity_document", "payslips_3_months",
                                                                    "bank_statements_3_months"]),
        (1017, "business_loan_small", 25000.0, 24, 10.5, "Cold-room repairs", ["company_registration", "financial_statements",
                                                                              "bank_statements_6_months", "tax_return",
                                                                              "ownership_declaration", "directors_identity"]),
    ]
    num, product, amount, term, apr, purpose, have = specs[kind]
    cust = d["customers"][f"CUS-{num}"]
    app = {"application_id": aid, "status": "received", "customer_id": cust["customer_id"], "applicant": cust["name"],
           "product": product, "amount": amount, "currency": "USD", "term_months": term, "indicative_apr_pct": apr,
           "purpose": purpose, "received": today.isoformat(),
           "form_fields": {"note": "Simulated application."}, "missing_items_drafts": [], "credit_memo_drafts": []}
    if product == "personal_loan":
        app["indicative_monthly_installment"] = installment(amount, apr, term)
    d["applications"][aid] = app
    d["application_docs"][aid] = {}
    for i, t in enumerate(have, start=1):
        did = f"DOC-{aid[4:]}{i:02d}"
        d["application_docs"][aid][did] = {"document_id": did, "application_id": aid, "doc_type": t, "title": t.replace("_", " ").title(),
                                           "received": today.isoformat(), "format": "extracted text",
                                           "text": f"Simulated {t.replace('_', ' ')} for {cust['name']}. Summary page only."}
    return aid, (f"A new loan application {aid} has arrived in the lending system from {cust['name']} ({cust['customer_id']}): "
                 f"a {product.replace('_', ' ')} of USD {amount:,.0f} for {purpose.lower()}. Read it with get_loan_application, "
                 f"check which required documents are missing and draft the missing items.")



def _contact_note(store: Store, cid: str, channel: str, ago: int, direction: str, subject: str, summary: str, by: str) -> str:
    d, today = store.data, store.settings.bank_today
    key = store.next_free("contact", 5100, d["contacts"], lambda n: f"CNT-{n}")
    d["contacts"][key] = {"contact_id": key, "customer_id": cid, "channel": channel, "date": d_ago(today, ago),
                          "direction": direction, "subject": subject, "summary": summary, "recorded_by": by,
                          "drafted_by": by, "version": 1}
    return key


TOWN_OF_COUNTRY = {"XM": "Port Ilvane", "QN": "Silverkeld"}


def _sim_card_tx(store: Store, card_id: str, ago: int, hour: str, amount: float, merchant: str, country: str = "XM",
                 card_present: bool = False) -> str:
    d, today = store.data, store.settings.bank_today
    tid = f"CTX-{card_id[4:]}-X{store.next_number('sim_ctx', 1):03d}"
    d["card_transactions"][tid] = {"card_transaction_id": tid, "card_id": card_id, "date": d_ago(today, ago), "time": hour,
                                   "amount": float(amount), "currency": "USD", "merchant": merchant,
                                   "channel": "chip" if card_present else "online", "status": "posted", "disputed": False,
                                   "country": country, "town": TOWN_OF_COUNTRY[country], "card_present": card_present}
    return tid


def _fraud(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today
    kind = n % 4
    fid = f"FRD-{3100 + store.next_number('sim_frd', 1)}"
    card, events, notes, priority = "", [], [], "medium"
    if kind == 0:
        num, rule, source, card = 1011, "FRD-RULE-001", "rule", "CRD-2007"
        items = [("card_payment", _sim_card_tx(store, card, 1, "01:50", 215.00, "Kaldmoor Travel Gear", "QN")),
                 ("card_payment", _sim_card_tx(store, card, 1, "02:10", 380.00, "Silverkeld Gadget Mart", "QN"))]
        amount = 595.00
        why = "Two online purchases in Norvania at 01:50 and 02:10 local time, total USD 595.00."
        channel = {"channel": "online card payment", "card_present": False, "merchant_country": "QN", "ip_country": "QN",
                   "device_seen_before": True, "three_d_secure": "not used"}
        _contact_note(store, "CUS-1011", "call", 4, "inbound", "Travelling for work",
                      "Customer phoned from Silverkeld, Norvania. He is there for work until the end of the week and asked "
                      "the bank not to block his card.", "Contact centre")
    elif kind == 1:
        num, rule, source = 1016, "FRD-RULE-003", "rule"
        b = _bene("Kellmoor Currency Desk", "NRVA", "12090550002214", "Dock Lane 4", "Silverkeld, Norvania", "QN")
        p = _new_payment(store, num, 5200.00, b, "credited", reference="Transfer")
        items, amount = [("payment", p["payment_id"])], 5200.00
        why = "A new device signed in, the password was reset, a payee was added and USD 5,200 was paid, all within 45 minutes."
        channel = {"channel": "mobile app", "device_id": "DEV-91C3E", "device_seen_before": False, "ip_country": "XB",
                   "usual_ip_country": "XM"}
        day = today.isoformat()
        events = [{"time": f"{day} 09:05", "event": "new_device_signed_in", "detail": "Sign-in from device DEV-91C3E, never seen."},
                  {"time": f"{day} 09:12", "event": "password_reset", "detail": "Password reset with a code sent by text message."},
                  {"time": f"{day} 09:20", "event": "payee_added", "detail": "New payee added: Kellmoor Currency Desk."},
                  {"time": f"{day} 09:50", "event": "payment_made", "detail": f"{p['payment_id']}, USD 5,200.00, to the new payee."}]
        priority = "high"
    elif kind == 2:
        num, rule, source, card = 1013, "FRD-RULE-004", "customer report", "CRD-2009"
        for ago in (91, 61, 31):
            _sim_card_tx(store, card, ago, "04:00", 7.99, "Pagewise Audio Club")
        items = [("card_payment", _sim_card_tx(store, card, 1, "04:00", 7.99, "Pagewise Audio Club"))]
        amount = 7.99
        why = "The customer reports one card payment of USD 7.99 to Pagewise Audio Club as fraud."
        channel = {"channel": "online card payment", "card_present": False, "merchant_country": "XM", "ip_country": "XM",
                   "device_seen_before": True}
        _contact_note(store, "CUS-1013", "call", 1, "inbound", "Card charge not recognised",
                      "Customer says the USD 7.99 charge from Pagewise Audio Club is fraud and wants it refunded.",
                      "Contact centre")
        priority = "low"
    else:
        num, rule, source = 1019, "FRD-RULE-002", "rule"
        b = _bene("Duskmere Plant Hire", "ROVA", "30770990005512", "Yard 3", "Duskmere, Rovaland", "XR")
        p = _new_payment(store, num, 22000.00, b, "held", reference="Equipment hire",
                         timeline=[{"date": today.isoformat(), "status": "submitted", "note": "Submitted in online banking."},
                                   {"date": today.isoformat(), "status": "held", "note": "Held by the fraud check."}])
        items, amount = [("payment", p["payment_id"])], 22000.00
        why = "Payment of USD 22,000 to Duskmere Plant Hire in Rovaland. It is the customer's first payment to this payee."
        channel = {"channel": "online banking (web)", "device_seen_before": True, "ip_country": "XM"}
        _contact_note(store, "CUS-1019", "call", 0, "outbound", f"Call-back about payment {p['payment_id']}",
                      "The fraud team phoned the registered contact number. The owner says he did not make this payment and "
                      "has never heard of the payee.", "Fraud team")
    cid = f"CUS-{num}"
    acc = d["cards"][card]["account_id"] if card else f"ACC-{num}-01"
    d["fraud_cases"][fid] = {"case_id": fid, "status": "open", "customer_id": cid, "card_id": card, "account_id": acc,
                             "opened": today.isoformat(), "source": source, "rule_id": rule, "priority": priority,
                             "why_flagged": why, "flagged_items": [{"kind": k, "id": i} for k, i in items],
                             "amount_at_risk": amount, "currency": "USD", "channel_details": channel,
                             "security_events": events, "notes": notes, "summaries": [], "decision": None}
    return fid, (f"A new fraud case {fid} has arrived in the fraud system for customer {cid} ({d['customers'][cid]['name']}). "
                 f"{why} It is open and needs a decision. Read it with get_fraud_case in the fraud system.")


def _recon(store: Store, n: int) -> tuple[str, str]:
    return sim_break(store.data, store.settings.bank_today, n % 4, store.next_number("sim_brk", 1))


def _regulator(store: Store, n: int) -> tuple[str, str]:
    return sim_publication(store.data, store.settings.bank_today, n, store.next_number("sim_reg", 46))


def _onboarding(store: Store, n: int) -> tuple[str, str]:
    return sim_onboarding(store.data, store.settings.bank_today, n % 4, store.next_number("sim_onb", 1))


def _kyc(store: Store, n: int) -> tuple[str, str]:
    return sim_review(store.data, store.settings.bank_today, n % 4, store.next_number("sim_kyr", 1))


def _complaint(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today

    def add_tx(acc, days_ago, amount, direction, ttype, counterparty, narrative):
        tid = f"TXN-{acc['account_id'].replace('ACC-', '').replace('-', '')}-S{store.next_number('sim_txn', 1):03d}"
        d["transactions"][tid] = {"transaction_id": tid, "account_id": acc["account_id"], "date": d_ago(today, days_ago),
                                  "amount": round(float(amount), 2), "currency": acc["currency"], "direction": direction, "type": ttype,
                                  "counterparty": counterparty, "counterparty_id": "", "counterparty_country": "XM", "narrative": narrative}
        acc["balance"] = round(acc["balance"] - amount, 2)
        return tid

    return sim_complaint(d, today, add_tx, n % 4, store.next_number("sim_cmp", 1))


def _call(store: Store, n: int) -> tuple[str, str]:
    return sim_call(store.data, store.settings.bank_today, n % 4, store.next_number("sim_cal", 1))


def _incident(store: Store, n: int) -> tuple[str, str]:
    return sim_incident(store.data, store.settings.bank_today, n % 4, store.next_number("sim_inc", 1))


def _batch(store: Store, n: int) -> tuple[str, str]:
    return sim_batch(store.data, store.settings.bank_today, n % 4, store.next_number("sim_bat", 1))


def _meeting(store: Store, n: int) -> tuple[str, str]:
    return sim_meeting(store.data, store.settings.bank_today, n % 4, store.next_number("sim_mtg", 1))


def _monitoring(store: Store, n: int) -> tuple[str, str]:
    d, today = store.data, store.settings.bank_today
    kind = n % 4
    aid = f"TMA-{3100 + store.next_number('sim_tma', 1)}"
    num, rule = [1017, 1019, 1024, 1018][kind], ["MTB-AML-RULE-001", "MTB-AML-RULE-002", "MTB-AML-RULE-003", "MTB-AML-RULE-004"][kind]
    cid, acc = f"CUS-{num}", d["accounts"][f"ACC-{num}-01"]
    ids: list[str] = []

    def add(ago, amount, direction, ttype, party, narrative, country="XM"):
        tid = f"TXN-S{aid[4:]}-{len(ids) + 1:02d}"
        d["transactions"][tid] = {"transaction_id": tid, "account_id": acc["account_id"], "date": d_ago(today, ago),
                                  "amount": round(float(amount), 2), "currency": acc["currency"], "direction": direction,
                                  "type": ttype, "counterparty": party, "counterparty_id": "", "counterparty_country": country,
                                  "narrative": narrative}
        ids.append(tid)

    if kind == 0:
        for ago, amount in [(6, 9250), (5, 9600), (3, 9450), (1, 9700)]:
            add(ago, amount, "credit", "cash_deposit", "Cash", "Cash deposit")
        summary, days = "Four cash deposits between USD 9,250 and USD 9,700 in 6 days, total USD 38,000.", (7, 1)
        score = 84
    elif kind == 1:
        for ago, amount, back in [(20, 26000, 25700), (12, 31500, 31100), (5, 28000, 27700)]:
            add(ago, amount, "credit", "transfer_in", "Brackenmere Holdings", "Consulting fee", "XA")
            add(ago - 1, back, "debit", "transfer_out", "Vantor Trading", "Services", "XB")
        summary, days = "Three credits of USD 26,000 to 31,500 each left the account the next day, keeping about 1.17 percent.", (21, 4)
        score = 80
    elif kind == 2:
        for ago, amount in [(20, 7200), (12, 7200), (4, 7200)]:
            add(ago, amount, "debit", "transfer_out", "Gallowmere Dental Supply", "Dental consumables", "QP")
        _contact_note(store, cid, "email", 9, "inbound", "Supply contract",
                      "Customer sent the supply contract and the three invoices for the dental supplier in Kharnovia.", "Business banking")
        summary, days = "Three payments of USD 7,200 to one counterparty in Kharnovia, total USD 21,600 in 16 days.", (24, 3)
        score = 58
    else:
        for i in range(13):
            add(2, 1200 + 40 * i, "debit", "transfer_out", f"Supplier {chr(65 + i)}", "Supplier payment")
        _contact_note(store, cid, "call", 20, "inbound", "Supplier payment runs",
                      "The finance director said suppliers are now paid every month instead of every quarter.", "Business banking")
        summary, days = "13 outgoing payments this month against an average of 8.", (7, 1)
        score = 46
    d["monitoring_alerts"][aid] = {"alert_id": aid, "status": "open", "customer_id": cid, "account_id": acc["account_id"],
                                   "rule_id": rule, "period_start": d_ago(today, days[0]), "period_end": d_ago(today, days[1]),
                                   "created": d_ago(today, max(days[1] - 1, 0)), "transaction_ids": ids, "summary": summary,
                                   "risk_score": score, "priority": alert_priority(score), "case_id": None, "closure": None,
                                   "investigation_drafts": []}
    return aid, (f"A new monitoring alert {aid} has arrived in the aml system for customer {cid} ({d['customers'][cid]['name']}). "
                 f"The rule {rule} fired: {summary} It is open and needs an investigation. "
                 f"Read it with get_monitoring_alert in the aml system.")


MAKERS = {"screening-alert": _screening, "payment-repair": _repair, "payment-investigation": _investigation,
          "loan-application": _application, "fraud-case": _fraud, "reconciliation-break": _recon,
          "regulator-publication": _regulator, "onboarding-application": _onboarding, "kyc-review": _kyc,
          "complaint": _complaint, "collections-call": _call, "incident": _incident,
          "contribution-batch": _batch, "client-meeting": _meeting, "monitoring-alert": _monitoring}


def simulate(store: Store, kind: str, wait: bool = False) -> dict:
    with store.lock:
        n = store.simulated.get(kind, 0)
        store.simulated[kind] = n + 1
        item_id, message = MAKERS[kind](store, n)
        store.save()
    queued = dispatch(store, kind, item_id, message, wait=wait)
    return {"event_type": kind, "item_id": item_id, "system": SYSTEM_OF[kind], "message": message, "deliveries": queued}
