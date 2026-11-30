"""Receivables, part 1: customer invoices and credit notes SI-, sales orders SO-, customer receipts RCT-, payment history
lines, customer credit records and credit limit requests with the credit rules CR-1 to CR-9, and the arrival of a credit
limit request.

Cases (finance/spec/03-receivables-and-planning.md, agents 1 and 2): SI-9101 to SI-9130, SO-9301 to SO-9306, RCT-9401 to
RCT-9407 and the receipts of the case invoices paid RCT-9411 to RCT-9415, the credit limit requests CLR-9501 to CLR-9505
(one for each of CUS-601 to CUS-605). Plain records: SI-9131 to SI-9160 for CUS-608, CUS-613, CUS-614 and CUS-619, each
paid on or before its due date or not yet due, with their receipts from RCT-9431; the arrival customers' invoices SI-9161
to SI-9165; closed requests CLR-9511 to CLR-9514; the credit record of every customer. Arrivals take CLR-9540 and SO-9370
upward. A due date is the invoice date plus the customer's terms in the register; a written opening date moves with the
company date as the register's start dates do.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago
from .seed_registry import CUSTOMER_PARTS, read_terms, written_to_date

ACCOUNT_OF_ENTITY = {"ENT-1": "1015", "ENT-2": "1030", "ENT-3": "1040"}


def _customers() -> dict:
    return {cid: {"name": name, "entity": ent, "terms": terms} for rows in CUSTOMER_PARTS
            for cid, name, ent, _, terms in rows}


# invoice, customer, dated (days ago), amount, paid (days ago, receipt) or None, extras
CASE_INVOICES = [
    ("SI-9101", "CUS-601", 20, 18400.00, None, {}),
    ("SI-9102", "CUS-601", 10, 12600.00, None, {}),
    ("SI-9113", "CUS-601", 60, 37000.00, (31, "RCT-9411"), {}),
    ("SI-9103", "CUS-602", 95, 22000.00, None, {}),
    ("SI-9104", "CUS-602", 48, 14500.00, None, {}),
    ("SI-9105", "CUS-602", 10, 19500.00, None, {}),
    ("SI-9106", "CUS-602", 70, 8000.00, (31, "RCT-9412"), {}),
    ("SI-9128", "CUS-602", 34, 36412.50, (4, "RCT-9404"), {}),
    ("SI-9107", "CUS-603", 105, 9800.00, None, {}),
    ("SI-9108", "CUS-603", 31, 21200.00, None, {}),
    ("SI-9109", "CUS-603", 75, 12880.00, (3, "RCT-9405"), {}),
    ("SI-9130", "CUS-603", 62, 12420.00, (17, "RCT-9413"), {}),
    ("SI-9110", "CUS-604", 25, 12000.00, None, {}),
    ("SI-9111", "CUS-604", 20, 9500.00, None, {}),
    ("SI-9112", "CUS-604", 70, 26500.00, (38, "RCT-9414"), {}),
    ("SI-9126", "CUS-605", 18, 8600.00, None, {}),
    ("SI-9127", "CUS-605", 60, 11400.00, (26, "RCT-9415"), {}),
    ("SI-9114", "CUS-606", 75, 8400.00, None, {"dispute": ("whole", None, "40 radiator valves short on delivery", 20)}),
    ("SI-9115", "CUS-607", 90, 31200.00, None, {"promise": ("EMP-3012", 4, -3)}),
    ("SI-9116", "CUS-609", 70, 11750.00, None, {}),
    ("SI-9117", "CUS-611", 48, 6480.00, (18, "RCT-9403"), {"paid_amount": 6475.00}),
    ("SI-9129", "CUS-611", 35, 4500.00, (5, "RCT-9407"), {}),
    ("SI-9118", "CUS-612", 48, 15600.00, None, {}),
    ("SI-9119", "CUS-615", 59, 4950.00, None, {"promise": ("EMP-3012", 27, 21)}),
    ("SI-9120", "CUS-620", 130, 3200.00, None, {}),
    ("SI-9121", "CUS-610", 52, 27300.00, None, {"printed_terms": "net 30"}),
    ("SI-9122", "CUS-616", 80, 18900.00, None, {}),
    ("SI-9123", "CUS-616", 6, -6300.00, None, {"corrects": "SI-9122", "raised_by": "EMP-3056",
                                                "text": "goodwill credit for the delayed installation"}),
    ("SI-9124", "CUS-617", 140, 24000.00, None, {"dispute": ("part", 9500.00, "the freight line, charged twice", 25)}),
    ("SI-9125", "CUS-618", 59, 12400.00, None, {}),
]
# receipts the cases fix: receipt, customer (None: named by its payer), bank account, days ago, amount, payer, reference,
# invoice, order, the ledger's bank line
CASE_RECEIPTS = [
    ("RCT-9401", "CUS-601", "1030", 3, 12000.00, "Brightwell Plumbing Merchants", "BPM-SO-9302", None, "SO-9302", None),
    ("RCT-9402", None, "1030", 3, 11750.00, "Jessop and Wray Builders", "JWB SI 9116", None, None, None),
    ("RCT-9403", "CUS-611", "1015", 18, 6475.00, "Lowther Fire Systems", "LFS-0389", "SI-9117", None, None),
    ("RCT-9404", "CUS-602", "1030", 4, 36412.50, "Corrin Building Supplies", "CBS-RA-2211", "SI-9128", None, "BSL-8222"),
    ("RCT-9405", "CUS-603", "1040", 3, 12880.00, "Dellow Construction", "DCX-5521", "SI-9109", None, "BSL-8241"),
    ("RCT-9406", "CUS-608", "1015", 3, 18960.00, "Inchbrook Shipyard Services", "ISS-7781", "SI-9131", None, "BSL-8232"),
    ("RCT-9407", "CUS-611", "1015", 5, 4500.00, "Lowther Fire Systems", "LFS-0412", "SI-9129", None, "BSL-8231"),
]
ORDERS = [("SO-9301", "CUS-601", 26000.00, 3), ("SO-9302", "CUS-601", 12000.00, 3), ("SO-9303", "CUS-602", 16000.00, 4),
          ("SO-9304", "CUS-603", 40000.00, 3), ("SO-9305", "CUS-604", 15000.00, 5), ("SO-9306", "CUS-605", 30000.00, 0)]
# late payment history lines: customer, paid (days ago), days late; and a few paid on time
HISTORY = [("CUS-601", 140, 4), ("CUS-601", 210, 2), ("CUS-602", 150, 12), ("CUS-602", 200, 6), ("CUS-602", 262, 21),
           ("CUS-603", 180, 5), ("CUS-610", 122, 8), ("CUS-610", 192, 15), ("CUS-610", 300, 4),
           ("CUS-601", 175, 0), ("CUS-604", 120, 0), ("CUS-608", 130, 0), ("CUS-612", 160, 0), ("CUS-618", 110, 0)]
HISTORY_AMOUNTS = (14250.00, 9870.40, 21300.00, 6540.75, 17800.00, 11025.00, 8460.00, 25110.00, 4380.25, 12990.00, 7315.50,
                   16720.00, 9930.00, 13350.00)
# credit records: customer -> (limit, opened as written or days ago, insurance cap or None)
CREDIT = {"CUS-601": (40000.00, "14 Mar 2019", 75000.00), "CUS-602": (50000.00, "2 May 2016", 75000.00),
          "CUS-603": (30000.00, "9 Feb 2021", None), "CUS-604": (25000.00, "30 May 2026", 50000.00),
          "CUS-605": (20000.00, "12 Jul 2026", None),
          "CUS-640": (20000.00, "3 Mar 2022", None), "CUS-641": (40000.00, "3 Mar 2022", None),
          "CUS-642": (None, 60, None), "CUS-643": (20000.00, "3 Mar 2022", None), "CUS-644": (40000.00, "3 Mar 2022", None)}
PLAIN_LIMITS = (25000.00, 35000.00, 50000.00, 60000.00, 30000.00, 45000.00)
PLAIN_OPENED = ("11 Apr 2017", "23 Sep 2018", "5 Jun 2015", "17 Jan 2020", "29 Oct 2014", "8 Aug 2019", "2 Feb 2018")
INSURER = "VEN-523"

# the open requests: customer, request id, days ago, time, asked by, kind, limit asked, period (days), reason, approver,
# a statement of account attached or None
REQUESTS = [
    ("CUS-601", "CLR-9501", 3, "10:20", "EMP-3041", "standing", 60000.00, None, "new branch at Northgate", "EMP-3002", None),
    ("CUS-602", "CLR-9502", 4, "11:05", "EMP-3040", "standing", 80000.00, None, "larger winter orders", "EMP-3002", None),
    ("CUS-603", "CLR-9503", 3, "14:40", "EMP-3056", "standing", 90000.00, None, "school installation programme",
     "EMP-3012", None),
    ("CUS-604", "CLR-9504", 4, "09:35", "EMP-3056", "standing", 40000.00, None, "more housing repair contracts", "EMP-3002",
     {"dated_days_ago": 5, "open_balance": 12000.00, "says_paid": [("SI-9111", 6, "EHT-5521")]}),
    ("CUS-605", "CLR-9505", 0, "09:10", "EMP-3041", "temporary", 45000.00, 60,
     "a temporary limit of USD 45,000.00 for 60 days for the boiler-room refit order, then back to USD 20,000.00",
     "EMP-3002", None),
]
CLOSED_REQUESTS = [("CLR-9511", "CUS-608", 140, "EMP-3040", 50000.00, 60000.00, "EMP-3002", "approved"),
                   ("CLR-9512", "CUS-612", 110, "EMP-3056", 20000.00, 30000.00, "EMP-3012", "approved"),
                   ("CLR-9513", "CUS-618", 75, "EMP-3040", 30000.00, 45000.00, "EMP-3002", "approved"),
                   ("CLR-9514", "CUS-619", 50, "EMP-3056", 15000.00, 25000.00, "EMP-3012", "declined")]


def _invoice(today, iid, cust, customers, day, amount, paid, extra) -> dict:
    c = customers[cust]
    terms = read_terms(c["terms"])["net_days"]
    issued = d_ago(today, day)
    due = (date.fromisoformat(issued) + timedelta(days=terms)).isoformat() if amount > 0 else None
    printed = extra.get("printed_terms") or c["terms"]
    printed_due = ((date.fromisoformat(issued) + timedelta(days=read_terms(printed)["net_days"])).isoformat()
                   if amount > 0 else None)
    inv = {"id": iid, "kind": "invoice" if amount > 0 else "credit note", "customer_id": cust, "entity_id": c["entity"],
           "issued_on": issued, "terms_printed": printed if amount > 0 else None, "due_date": due,
           "due_date_printed": printed_due if printed != c["terms"] else None, "amount": amount, "balance": amount,
           "dispute": None, "promise": None, "receipt_ids": [], "paid_on": None}
    if paid:
        p_day, rid = paid
        inv["receipt_ids"] = [rid]
        got = extra.get("paid_amount", amount)
        inv["balance"] = round(amount - got, 2)
        inv["paid_on"] = d_ago(today, p_day) if inv["balance"] == 0 else None
        inv["last_receipt_on"] = d_ago(today, p_day)
    if "dispute" in extra:
        kind, part, reason, day_rec = extra["dispute"]
        inv["dispute"] = {"kind": kind, "amount": part if kind == "part" else amount, "reason": reason,
                          "recorded_on": d_ago(today, day_rec), "recorded_by": "EMP-3012"}
    if "promise" in extra:
        who, rec_day, promise_day = extra["promise"]
        inv["promise"] = {"recorded_by": who, "recorded_on": d_ago(today, rec_day), "promise_date": d_ago(today, promise_day),
                          "amount": amount}
    if amount < 0:
        inv.update({"corrects": extra.get("corrects"), "raised_by": extra.get("raised_by"), "approved_by": None,
                    "approved_on": None, "text": extra.get("text")})
    return inv


def _plain_invoices(today, customers) -> tuple[dict, dict]:
    invs, rcts = {}, {}
    plain_customers = ("CUS-608", "CUS-613", "CUS-614", "CUS-619")
    rno = 9431
    for i, n in enumerate(range(9131, 9161)):
        iid = f"SI-{n}"
        cust = plain_customers[i % 4]
        terms = read_terms(customers[cust]["terms"])["net_days"]
        if iid == "SI-9131":
            day, amount = 63, 18960.00
        else:
            day = 4 + (i * 7) % 82
            amount = round(2400 + (i * 1373) % 21000 + (i % 7) * 0.25, 2)
        due_day = day - terms
        inv = _invoice(today, iid, cust, customers, day, amount, None, {})
        if iid == "SI-9131":
            inv.update({"receipt_ids": ["RCT-9406"], "balance": 0.0, "paid_on": d_ago(today, 3), "last_receipt_on": d_ago(today, 3)})
        elif due_day > 0 or i % 3 == 0:
            pay_day = max(due_day, 0) + (i % 3)
            pay_day = min(pay_day, day - 1)
            if pay_day >= 0 and pay_day >= due_day:
                rid = f"RCT-{rno}"
                rno += 1
                ent = customers[cust]["entity"]
                rcts[rid] = {"id": rid, "customer_id": cust, "bank_account": ACCOUNT_OF_ENTITY[ent], "received_on":
                             d_ago(today, pay_day), "amount": amount, "payer": customers[cust]["name"],
                             "reference": f"{cust[4:]}-{n}", "invoice_id": iid, "order_id": None, "bank_line_id": None,
                             "matched_at": at(today, pay_day, "07:30") if pay_day > 0 else at(today, 0, "07:30")}
                inv.update({"receipt_ids": [rid], "balance": 0.0, "paid_on": d_ago(today, pay_day),
                            "last_receipt_on": d_ago(today, pay_day)})
        invs[iid] = inv
    return invs, rcts


def build_invoices(today: date) -> dict:
    customers = _customers()
    invs = {}
    for iid, cust, day, amount, paid, extra in CASE_INVOICES:
        invs[iid] = _invoice(today, iid, cust, customers, day, amount, paid, extra)
    plain, plain_rcts = _plain_invoices(today, customers)
    invs.update(plain)
    for k, cust in enumerate(("CUS-640", "CUS-641", "CUS-642", "CUS-643", "CUS-644")):
        iid = f"SI-{9161 + k}"
        invs[iid] = _invoice(today, iid, cust, customers, 40, 9000.00, (10, f"RCT-{9480 + k}"), {})
        ent = customers[cust]["entity"]
        plain_rcts[f"RCT-{9480 + k}"] = {"id": f"RCT-{9480 + k}", "customer_id": cust, "bank_account": ACCOUNT_OF_ENTITY[ent],
                                         "received_on": d_ago(today, 10), "amount": 9000.00, "payer": customers[cust]["name"],
                                         "reference": f"{cust[4:]}-{9161 + k}", "invoice_id": iid, "order_id": None,
                                         "bank_line_id": None, "matched_at": at(today, 10, "07:30")}
    rcts = {}
    for rid, cust, acct, day, amount, payer, ref, inv, order, line in CASE_RECEIPTS:
        rcts[rid] = {"id": rid, "customer_id": cust, "bank_account": acct, "received_on": d_ago(today, day), "amount": amount,
                     "payer": payer, "reference": ref, "invoice_id": inv, "order_id": order, "bank_line_id": line,
                     "matched_at": at(today, day, "07:30") if (inv or order) else None}
    for iid, cust, day, amount, paid, extra in CASE_INVOICES:
        if paid and paid[1] not in rcts:
            ent = customers[cust]["entity"]
            rcts[paid[1]] = {"id": paid[1], "customer_id": cust, "bank_account": ACCOUNT_OF_ENTITY[ent],
                             "received_on": d_ago(today, paid[0]), "amount": amount, "payer": customers[cust]["name"],
                             "reference": f"{cust[4:]}-{iid[3:]}", "invoice_id": iid, "order_id": None, "bank_line_id": None,
                             "matched_at": at(today, paid[0], "07:30")}
    rcts.update(plain_rcts)
    orders = {}
    for oid, cust, amount, day in ORDERS:
        orders[oid] = {"id": oid, "customer_id": cust, "amount": amount, "accepted_on": d_ago(today, day), "invoiced": False,
                       "prepayment_receipt_ids": [r["id"] for r in rcts.values() if r.get("order_id") == oid]}
    history = {}
    for k, (cust, paid_day, late) in enumerate(HISTORY):
        terms = read_terms(customers[cust]["terms"])["net_days"]
        due_day = paid_day + late
        hid = f"PHL-{k + 1:04d}"
        history[hid] = {"id": hid, "customer_id": cust, "invoice_date": d_ago(today, due_day + terms),
                        "due_date": d_ago(today, due_day), "paid_on": d_ago(today, paid_day), "amount": HISTORY_AMOUNTS[k],
                        "invoice_number": f"H-{cust[4:]}-{k + 1:02d}"}
    credit = {}
    for k, cust in enumerate(customers):
        if cust in CREDIT:
            limit, opened, cap = CREDIT[cust]
        else:
            limit, opened, cap = PLAIN_LIMITS[k % len(PLAIN_LIMITS)], PLAIN_OPENED[k % len(PLAIN_OPENED)], None
        opened_on = d_ago(today, opened) if isinstance(opened, int) else written_to_date(today, opened)
        crd = f"CRD-{cust[4:]}"
        credit[crd] = {"id": crd, "customer_id": cust, "limit": limit, "opened_on": opened_on,
                       "insurance": {"insurer_id": INSURER, "cap": cap} if cap else None}
    requests = {}
    for cust, rid, day, clock, who, kind, asked, period, reason, approver, statement in REQUESTS:
        crd = credit[f"CRD-{cust[4:]}"]
        req = {"id": rid, "customer_id": cust, "state": "open", "requested_at": at(today, day, clock), "asked_by": who,
               "kind": kind, "limit_on_file": crd["limit"], "limit_asked": asked, "period_days": period,
               "back_to_after_period": crd["limit"] if kind == "temporary" else None, "reason": reason,
               "approver_id": approver, "statement_attached": None, "added_by_arrival": False}
        if statement:
            req["statement_attached"] = {"dated": d_ago(today, statement["dated_days_ago"]),
                                         "open_balance": statement["open_balance"],
                                         "says_paid": [{"invoice_id": i, "paid_on": d_ago(today, p), "reference": r}
                                                       for i, p, r in statement["says_paid"]]}
        requests[rid] = req
    for rid, cust, day, who, on_file, asked, approver, outcome in CLOSED_REQUESTS:
        requests[rid] = {"id": rid, "customer_id": cust, "state": outcome, "requested_at": at(today, day, "10:00"),
                         "asked_by": who, "kind": "standing", "limit_on_file": on_file, "limit_asked": asked,
                         "period_days": None, "back_to_after_period": None, "reason": "more orders", "approver_id": approver,
                         "statement_attached": None, "decided_by": approver, "decided_at": at(today, day - 2, "15:00"),
                         "added_by_arrival": False}
    return {"ar_invoices": dict(sorted(invs.items())), "ar_receipts": dict(sorted(rcts.items())), "ar_orders": orders,
            "ar_history": history, "ar_credit": credit, "ar_credit_requests": requests}


# ------------------------------------------------------------------ the arrival
# customer -> (limit asked, approver, asked by)
ARRIVAL = {"CUS-640": (35000.00, "EMP-3002", "EMP-3040"), "CUS-641": (70000.00, "EMP-3012", "EMP-3041"),
           "CUS-642": (30000.00, "EMP-3012", "EMP-3056"), "CUS-643": (35000.00, "EMP-3002", "EMP-3041"),
           "CUS-644": (70000.00, "EMP-3012", "EMP-3056")}
ARRIVAL_ORDER = ("CUS-640", "CUS-641", "CUS-642", "CUS-643", "CUS-644")


def credit_limit_request(store, n: int):
    today = store.settings.company_today
    d = store.data
    reqs = d.setdefault("ar_credit_requests", {})
    orders = d.setdefault("ar_orders", {})
    cust = ARRIVAL_ORDER[n % len(ARRIVAL_ORDER)]
    for rid in [r for r, x in reqs.items() if x.get("customer_id") == cust and x.get("added_by_arrival")]:
        old = reqs.pop(rid)
        for oid in old.get("order_ids", []):
            orders.pop(oid, None)
    asked, approver, who = ARRIVAL[cust]
    crd = d.get("ar_credit", {}).get(f"CRD-{cust[4:]}", {})
    rid = store.next_free("credit-limit-request", 9540, reqs, lambda k: f"CLR-{k}")
    oid = store.next_free("sales-order", 9370, orders, lambda k: f"SO-{k}")
    orders[oid] = {"id": oid, "customer_id": cust, "amount": 10000.00, "accepted_on": today.isoformat(), "invoiced": False,
                   "prepayment_receipt_ids": []}
    first = crd.get("limit") is None
    reqs[rid] = {"id": rid, "customer_id": cust, "state": "open", "requested_at": at(today, 0, "11:30"), "asked_by": who,
                 "kind": "standing", "limit_on_file": crd.get("limit"), "limit_asked": asked, "period_days": None,
                 "back_to_after_period": None, "reason": "a first credit limit" if first else "more orders expected",
                 "approver_id": approver, "statement_attached": None, "added_by_arrival": True, "order_ids": [oid]}
    return rid, f"A credit limit request was logged: {rid} for {cust}. Review credit limit request for {cust}."
