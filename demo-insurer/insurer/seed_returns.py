"""Seed data, regulatory returns: the returns the insurer owes its regulator, each line prepared from the records.

The figures are worked out from the policy and claims records, so they are right, except for the lines planted for the cases
of SCENARIOS.md. Every record is simulated.
"""

from __future__ import annotations

from .company import C

from datetime import date

from .seed_policy import d_ago, d_ahead

REGULATOR = C.regulator
PREMIUM_LINES = [
    ("P1", "Premium written on new business and renewals"),
    ("P2", "Premium returned on cancellations"),
    ("P3", "Premium change on other transactions"),
    ("P4", "Net premium written (P1 + P2 + P3)"),
    ("P5", "Motor policies in force at the end of the period"),
    ("P6", "Home policies in force at the end of the period"),
]
CLAIM_LINES = [
    ("C1", "Motor claims reported in the period"),
    ("C2", "Home claims reported in the period"),
    ("C3", "Claim payments issued, indemnity"),
    ("C4", "Claim payments issued, expense"),
    ("C5", "Claim payments voided or stopped in the period"),
    ("C6", "Net claims paid (C3 + C4 - C5)"),
    ("C7", "Case reserves outstanding at the end of the period"),
]


def by_the_records(data: dict, ret: dict) -> dict:
    """Each line of a return from the records as they stand: line -> {value, records}."""
    first, last = ret["period_start"], ret["period_end"]
    inside = lambda iso: iso is not None and first <= iso <= last
    out = {}

    def put(line, rows):   # rows: (record id, amount)
        out[line] = {"value": round(sum(v for _, v in rows), 2), "records": [r for r, _ in rows]}

    if ret["kind"] == "premium":
        txs = [t for t in sorted(data["policy_transactions"].values(), key=lambda t: t["transaction_id"])
               if t["status"] == "issued" and t["premium_change"] and inside(t["effective_date"])]
        put("P1", [(t["transaction_id"], t["premium_change"]) for t in txs if t["type"] in ("new_business", "renewal")])
        put("P2", [(t["transaction_id"], t["premium_change"]) for t in txs if t["type"] == "cancellation"])
        put("P3", [(t["transaction_id"], t["premium_change"]) for t in txs if t["type"] not in ("new_business", "renewal", "cancellation")])
        out["P4"] = {"value": round(out["P1"]["value"] + out["P2"]["value"] + out["P3"]["value"], 2), "records": []}
        for line, product in (("P5", "private_motor"), ("P6", "home")):
            put(line, [(p["policy_id"], 1) for p in sorted(data["policies"].values(), key=lambda p: p["policy_id"])
                       if p["product"] == product and p["status"] != "lapsed" and p["period_start"] <= last <= p["period_end"]
                       and not (p["cancelled_on"] and p["cancelled_on"] <= last)])
    else:
        product = lambda c: data["policies"].get(c["policy_id"], {}).get("product")
        claims = sorted(data["claims"].values(), key=lambda c: c["claim_id"])
        put("C1", [(c["claim_id"], 1) for c in claims if inside(c["reported_date"]) and product(c) == "private_motor"])
        put("C2", [(c["claim_id"], 1) for c in claims if inside(c["reported_date"]) and product(c) == "home"])
        money = sorted(data["claim_money"].values(), key=lambda m: m["claim_id"])
        pays = [p for m in money for p in m["payments"].values()]
        put("C3", [(p["payment_id"], p["amount"]) for p in pays if inside(p["issued_on"]) and p["cost_type"] == "indemnity"])
        put("C4", [(p["payment_id"], p["amount"]) for p in pays if inside(p["issued_on"]) and p["cost_type"] == "expense"])
        put("C5", [(p["payment_id"], p["amount"]) for p in pays if p["status"] in ("voided", "stopped") and inside(p["ended_on"])])
        out["C6"] = {"value": round(out["C3"]["value"] + out["C4"]["value"] - out["C5"]["value"], 2), "records": []}
        rows = []
        for m in money:
            latest = {}
            for t in m["transactions"]:
                if t["on"] <= last and "outstanding_after" in t and t.get("cost_type"):
                    latest[t["cost_type"]] = t["outstanding_after"]
            if sum(latest.values()):
                rows.append((m["claim_id"], sum(latest.values())))
        put("C7", rows)
    return out


def build_returns(today: date, data: dict) -> dict:
    def make(rid, kind, name, first_ago, last_ago, due_in, status, filed_ago=None):
        ret = {"return_id": rid, "kind": kind, "name": name, "regulator": REGULATOR, "period_start": d_ago(today, first_ago),
               "period_end": d_ago(today, last_ago), "due_on": d_ahead(today, due_in) if due_in >= 0 else d_ago(today, -due_in),
               "status": status, "filed_on": d_ago(today, filed_ago) if filed_ago else None, "filed_by": None,
               "lines": [], "corrections": [], "review_drafts": [], "currency": C.currency}
        figures = by_the_records(data, ret)
        ret["lines"] = [{"line": line, "label": label, "prepared": figures[line]["value"]}
                        for line, label in (PREMIUM_LINES if kind == "premium" else CLAIM_LINES)]
        return ret

    returns = {
        "RET-8800": make("RET-8800", "premium", "Half-yearly premium return", 361, 181, -150, "filed", 158),
        "RET-8801": make("RET-8801", "premium", "Half-yearly premium return", 180, 1, 6, "prepared"),
        "RET-8802": make("RET-8802", "claims", "Half-yearly claims return", 180, 1, -1, "prepared"),
    }
    line = lambda rid, code: next(l for l in returns[rid]["lines"] if l["line"] == code)
    line("RET-8801", "P4")["prepared"] = round(line("RET-8801", "P4")["prepared"] - line("RET-8801", "P2")["prepared"], 2)
    line("RET-8801", "P2")["prepared"] = 0.0                      # the cancellation was left out
    line("RET-8801", "P5")["prepared"] += 1                       # the lapsed motor policy was counted
    line("RET-8802", "C6")["prepared"] = round(line("RET-8802", "C6")["prepared"] + line("RET-8802", "C5")["prepared"], 2)
    line("RET-8802", "C5")["prepared"] = 0.0                      # the voided cheque was left in claims paid
    return {"rt_returns": returns}
