"""Seed data, producers and commissions: the one register of the agencies and the brokers that bring the business in, their
licences, the policies each one holds, the commission plan and the statements. Servicing reads its brokers from here.

The agencies' statements are prepared almost right: three lines differ from the plan and one line is missing, each for a
case of SCENARIOS.md. The brokers' statements agree with the plan. Every record is simulated.
"""

from __future__ import annotations

from .company import C

from datetime import date

from .seed_policy import d_ago, d_ahead

LINE_OF = {"private_motor": "motor", "home": "home"}
RATES = {"private_motor": 0.10, "home": 0.15}
RULES = [
    ("CP-1", "Commission on a policy transaction is its premium change multiplied by the rate of the product."),
    ("CP-2", "A transaction that returns premium, such as a cancellation, is charged back at the same rate."),
    ("CP-3", "A transaction is paid once. A line already on another statement is not paid again."),
    ("CP-4", "No commission is paid on a transaction that took effect on a date when the producer held no licence in "
             "force for that line. The line is held and the producer's licence is checked."),
    ("CP-5", "A producer is paid only on the policies assigned to it."),
]
PRODUCERS = [
    ("PRD-7101", "Harrowgate & Finch Insurance Agents", "HF-0417", "Lucasta Finch", 900, {"motor": 410, "home": 410}),
    ("PRD-7102", "Saltmarsh Cover Ltd", "SC-0388", "Osric Saltmarsh", 700, {"motor": 300, "home": 300}),
    ("PRD-7103", "Ilvane Family Insurance", "IF-0502", "Marigold Trevanion", 600, {"motor": 250, "home": -170}),
]
FIRST_DAY, LAST_DAY, EARLIER_DAY = 199, 15, 400


def licence_in_force(producer: dict, line: str, on_iso: str) -> bool:
    return any(l["line"] == line and l["valid_from"] <= on_iso <= l["expires_on"] for l in producer["licences"])


def commission(tx: dict, product: str) -> float:
    return round(tx["premium_change"] * RATES[product], 2)


# The brokers. A broker places a policy for its client and is asked for by servicing; it is on the same register as the
# agencies, and a policy has one of them or none.
BROKERS = [
    ("BRK-7501", "Pennywhistle & Crane Insurance Brokers", "PC-0611", "Aurelia Crane", "2 Chandlers Quay, Port Ilvane", 820),
    ("BRK-7502", "Marlow Lantern Brokers Ltd", "ML-0574", "Ignace Bellwether", "17 Lamplighter Street, Marlow Reach", 760),
    ("BRK-7503", "Thistle & Wren Broking", "TW-0629", "Rosamund Wren", "4 Drovers Cross, Tallowby", 540),
]
# The policy a broker places. POL-2018 is billed through Pennywhistle & Crane (BA-9113), so it is in that broker's book.
PLACED_BY = {"POL-2009": "BRK-7501", "POL-2010": "BRK-7501", "POL-2018": "BRK-7501", "POL-2811": "BRK-7501", "POL-2812": "BRK-7502",
             "POL-2813": "BRK-7502", "POL-2814": "BRK-7503", "POL-2822": "BRK-7503"}
# Five of the policies of the servicing cases, and the thirty policies of the investigations cases (POL-2701 to POL-2708,
# POL-2711 to POL-2718 and POL-2721 to POL-2734), were sold direct: no agency and no broker.
SOLD_DIRECT = frozenset({"POL-2801", "POL-2802", "POL-2803", "POL-2821", "POL-2823"}
                        | {f"POL-{n}" for n in (*range(2701, 2709), *range(2711, 2719), *range(2721, 2735))})


def broker_of(data: dict, policy_id: str) -> str | None:
    """The broker that places a policy, from the one register. None for a policy an agency sold or that was sold direct."""
    return next((p["producer_id"] for p in data["pd_producers"].values() if p["kind"] == "broker" and policy_id in p["policies"]), None)


def book_of_producer(data: dict, producer_id: str) -> list:
    return list(data["pd_producers"][producer_id]["policies"])


def build_producers(today: date, policies: dict, transactions: dict) -> dict:
    producers = {}
    for pid, name, code, contact, appointed_ago, licences in PRODUCERS:
        producers[pid] = {"producer_id": pid, "kind": "agency", "name": name, "producer_code": code, "contact": contact,
                          "appointment": {"status": "appointed", "since": d_ago(today, appointed_ago)},
                          "licences": [{"line": line, "valid_from": d_ago(today, appointed_ago),
                                        "expires_on": d_ahead(today, days) if days >= 0 else d_ago(today, -days)}
                                       for line, days in licences.items()],
                          "policies": [], "currency": C.currency}
    ids = list(producers)
    for n, policy_id in enumerate(policies):   # in the order the policy system lists them
        if policy_id in PLACED_BY or policy_id in SOLD_DIRECT:
            continue
        if policy_id == "POL-2013":
            producers["PRD-7101"]["policies"].append(policy_id)
        elif n % 4:
            producers[ids[n % 4 - 1]]["policies"].append(policy_id)   # every fourth policy is sold direct
    for bid, name, code, contact, address, appointed_ago in BROKERS:
        producers[bid] = {"producer_id": bid, "kind": "broker", "name": name, "producer_code": code, "contact": contact,
                          "address": f"{address}, {C.country}",
                          "appointment": {"status": "appointed", "since": d_ago(today, appointed_ago)},
                          "licences": [{"line": line, "valid_from": d_ago(today, appointed_ago), "expires_on": d_ahead(today, 365)}
                                       for line in ("motor", "home")],
                          "policies": sorted(pid for pid, broker in PLACED_BY.items() if broker == bid and pid in policies),
                          "currency": C.currency}

    def lines_for(producer: dict, first: str, last: str) -> list:
        out = []
        for tx in sorted(transactions.values(), key=lambda t: t["transaction_id"]):
            if (tx["policy_id"] in producer["policies"] and tx["status"] == "issued" and tx["premium_change"]
                    and first <= tx["effective_date"] <= last):
                product = policies[tx["policy_id"]]["product"]
                out.append({"transaction_id": tx["transaction_id"], "policy_id": tx["policy_id"], "product": product,
                            "type": "commission" if tx["premium_change"] > 0 else "chargeback",
                            "commissionable_premium": tx["premium_change"], "rate": RATES[product], "amount": commission(tx, product)})
        return out

    def statement(sid: str, producer_id: str, first: str, last: str, status: str, lines: list) -> dict:
        for n, line in enumerate(lines, 1):
            line["line_id"] = f"{sid}-{n:02d}"
        return {"statement_id": sid, "producer_id": producer_id, "period_start": first, "period_end": last, "status": status,
                "lines": lines, "total": round(sum(l["amount"] for l in lines), 2), "review_drafts": [], "status_history": [],
                "currency": C.currency}

    first, last = d_ago(today, FIRST_DAY), d_ago(today, LAST_DAY)
    early_first, early_last = d_ago(today, EARLIER_DAY), d_ago(today, FIRST_DAY + 1)
    statements = {}
    earlier = lines_for(producers["PRD-7101"], early_first, early_last)
    statements["CST-7200"] = statement("CST-7200", "PRD-7101", early_first, early_last, "paid", earlier)
    for n, pid in enumerate(ids, 1):
        lines = lines_for(producers[pid], first, last)
        if pid == "PRD-7101":
            lines = [l for l in lines if l["type"] != "chargeback"]          # the chargeback on the cancellation was left off
            lines.append({k: v for k, v in earlier[0].items() if k != "line_id"})   # a line of the statement before, paid again
        if pid == "PRD-7102":
            motor = next(l for l in lines if l["product"] == "private_motor")   # a motor policy paid at the home rate
            motor["rate"], motor["amount"] = RATES["home"], round(motor["commissionable_premium"] * RATES["home"], 2)
        statements[f"CST-720{n}"] = statement(f"CST-720{n}", pid, first, last, "prepared", lines)
    for n, (bid, *_rest) in enumerate(BROKERS, len(ids) + 1):   # the brokers' statements agree with the plan
        statements[f"CST-720{n}"] = statement(f"CST-720{n}", bid, first, last, "prepared", lines_for(producers[bid], first, last))
    plan = {"plan_id": "TMI-COM-CP-1", "title": "Commission plan, personal lines", "rates": dict(RATES),
            "rules": [{"rule": r, "text": t} for r, t in RULES], "statement_statuses": ["prepared", "held", "approved", "paid"]}
    return {"pd_plan": {"TMI-COM-CP-1": plan}, "pd_producers": producers, "pd_statements": statements}
