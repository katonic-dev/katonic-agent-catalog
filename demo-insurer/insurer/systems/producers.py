"""Producers and commissions: the agencies and brokers that bring the business in, their licences, the commission plan, and statements checked against it."""

from __future__ import annotations

from ..company import C

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..seed_producers import LINE_OF, commission, licence_in_force

KEY = "producers"
TITLE = "Producers and commissions"
LINE = ("The agencies and brokers that bring in the insurer's policies, their licences and appointments, the commission plan, and the "
        "commission statements, each checked line by line against the policy transactions.")

STATEMENT = Path(..., description="Statement id, for example CST-7201.")


class Review(ForgivingModel):
    finding: str = Field(..., min_length=1, description="What the check found, with the line ids and transaction ids.")
    recommendation: str = Field("", description="What a person should do: approve, hold, or correct named lines.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class Status(ForgivingModel):
    status: Literal["approved", "held"] = Field(..., description="approved: the statement may be paid. held: it may not, until it is corrected.")
    reason: str = Field(..., min_length=1, description="Why, in a sentence.")
    decided_by: str = Field(..., min_length=1, description="The person who decides.")


def check(data: dict, st: dict) -> dict:
    producer = data["pd_producers"][st["producer_id"]]
    txs, policies = data["policy_transactions"], data["policies"]
    elsewhere = {l["transaction_id"]: s["statement_id"] for s in data["pd_statements"].values()
                 if s["statement_id"] < st["statement_id"] for l in s["lines"]}
    findings, by_plan = [], 0.0

    def add(kind, rule, line, should_be, said):
        findings.append({"kind": kind, "rule": rule, "line_id": line and line["line_id"], "transaction_id": line and line["transaction_id"],
                         "amount_on_the_statement": line["amount"] if line else 0.0, "amount_by_the_plan": should_be,
                         "difference": round((line["amount"] if line else 0.0) - should_be, 2), "sentence": said})

    for line in st["lines"]:
        tx = txs.get(line["transaction_id"])
        if not tx:
            add("no_such_transaction", "CP-1", line, 0.0, f"The policy system holds no transaction {line['transaction_id']}.")
            continue
        product = policies[tx["policy_id"]]["product"]
        right = commission(tx, product)
        if tx["policy_id"] not in producer["policies"]:
            add("not_this_producers_policy", "CP-5", line, 0.0, f"{tx['policy_id']} is not assigned to {producer['name']}.")
        elif line["transaction_id"] in elsewhere:
            add("paid_before", "CP-3", line, 0.0, f"{line['transaction_id']} is already on statement {elsewhere[line['transaction_id']]}.")
        elif not licence_in_force(producer, LINE_OF[product], tx["effective_date"]):
            add("licence_not_in_force", "CP-4", line, 0.0,
                f"{producer['name']} held no {LINE_OF[product]} licence in force on {tx['effective_date']}, when {tx['transaction_id']} took effect.")
        else:
            by_plan += right
            if line["amount"] != right:
                add("amount_differs", "CP-1", line, right,
                    f"{line['transaction_id']}: premium change {C.n(tx['premium_change'], 2)} at the plan rate gives {C.n(right, 2)}; the statement pays {C.n(line['amount'], 2)} at a rate of {line['rate']}.")
    on_any = {l["transaction_id"] for s in data["pd_statements"].values() for l in s["lines"]}
    for tx in sorted(txs.values(), key=lambda t: t["transaction_id"]):
        if (tx["policy_id"] in producer["policies"] and tx["status"] == "issued" and tx["premium_change"]
                and st["period_start"] <= tx["effective_date"] <= st["period_end"] and tx["transaction_id"] not in on_any):
            product = policies[tx["policy_id"]]["product"]
            if licence_in_force(producer, LINE_OF[product], tx["effective_date"]):
                right = commission(tx, product)
                by_plan += right
                findings.append({"kind": "line_missing", "rule": "CP-2" if right < 0 else "CP-1", "line_id": None,
                                 "transaction_id": tx["transaction_id"], "amount_on_the_statement": 0.0, "amount_by_the_plan": right,
                                 "difference": round(-right, 2),
                                 "sentence": f"{tx['transaction_id']} ({tx['type']} on {tx['policy_id']}, premium change {C.n(tx['premium_change'], 2)}) has no line. The plan gives {C.n(right, 2)}."})
    by_plan = round(by_plan, 2)
    return {"statement_id": st["statement_id"], "producer_id": producer["producer_id"], "lines_checked": len(st["lines"]),
            "findings": findings, "statement_total": st["total"], "total_by_the_plan": by_plan,
            "overpaid_by": round(st["total"] - by_plan, 2), "agrees_with_the_plan": not findings}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description=f"Simulated. The agencies and brokers that bring in the personal lines policies of {C.name}, on one register: "
                                  "who they are, the licences they hold, the policies assigned to them, the commission plan, and "
                                  "the commission statements. The system checks a statement line by line against the policy "
                                  "transactions and does every sum. A review is a draft; approving or holding a statement is a "
                                  "change for a named person.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today.isoformat()

    def statement(statement_id: str) -> dict:
        s = d()["pd_statements"].get(statement_id)
        if not s:
            raise not_found("commission statement", statement_id, "Use list_commission_statements to find ids.")
        return s

    def with_licences(p: dict) -> dict:
        return {**p, "licences": [{**l, "in_force_today": l["valid_from"] <= today() <= l["expires_on"]} for l in p["licences"]],
                "policy_count": len(p["policies"])}

    @reg(app, "get", "/plan", "get_commission_plan", "Get the commission plan",
         "Read the commission plan: the rate for each product and the rules CP-1 to CP-5 that say what is paid, what is charged "
         "back, and what is held. check_commission_statement applies these rules; quote the rule number it gives.")
    def get_commission_plan():
        return d()["pd_plan"]["TMI-COM-CP-1"]

    @reg(app, "get", "/producers", "list_producers", "List the producers",
         "List the agencies and the brokers that bring in the insurer's policies, on one register: the id, the kind (agency or broker), "
         "the name, the producer code, the appointment, each licence "
         "with its line and dates and whether it is in force on the insurer date, and how many policies are assigned.")
    def list_producers():
        return listing([{k: v for k, v in with_licences(p).items() if k != "policies"} for p in d()["pd_producers"].values()])

    @reg(app, "get", "/producers/{producer_id}", "get_producer", "Get one producer",
         "Read one producer: the name, the code, the contact, the appointment, each licence with its line, the dates it is valid "
         "between and whether it is in force on the insurer date, and the ids of the policies assigned to it.")
    def get_producer(producer_id: str = Path(..., description="Producer id, for example PRD-7101.")):
        p = d()["pd_producers"].get(producer_id)
        if not p:
            raise not_found("producer", producer_id, "Use list_producers to find ids.")
        return with_licences(p)

    @reg(app, "get", "/statements", "list_commission_statements", "List the commission statements",
         "List the commission statements: the id, the producer, the period, the status (prepared, held, approved or paid), the "
         "number of lines and the total. A prepared statement waits for a person to approve it or hold it.")
    def list_commission_statements():
        return listing([{k: v for k, v in s.items() if k not in ("lines", "review_drafts", "status_history")} | {"line_count": len(s["lines"])}
                        for s in d()["pd_statements"].values()])

    @reg(app, "get", "/statements/{statement_id}", "get_commission_statement", "Get one commission statement",
         "Read one commission statement: the producer, the period, the status and every line with its policy transaction, the "
         "product, the type (commission or chargeback), the premium it is paid on, the rate, and the amount.")
    def get_commission_statement(statement_id: str = STATEMENT):
        return statement(statement_id)

    @reg(app, "get", "/statements/{statement_id}/check", "check_commission_statement", "Check a commission statement against the plan",
         "Set one statement beside the policy transactions, the commission plan and the producer's licences as they stand now. "
         "The system works out every line again and lists each finding with its kind (amount_differs, paid_before, "
         "licence_not_in_force, not_this_producers_policy, no_such_transaction or line_missing), the rule of the plan, the amount "
         "on the statement, the amount by the plan, the difference and a sentence. It gives the statement total, the total by the "
         "plan and the amount overpaid. Use these figures and work out nothing yourself. It saves nothing and changes nothing.")
    def check_commission_statement(statement_id: str = STATEMENT):
        return {**check(d(), statement(statement_id)), "as_at": today(), "saved": False}

    @reg(app, "get", "/statements/{statement_id}/reviews", "list_commission_review_drafts", "List the reviews saved on a commission statement",
         "Read every review saved on one commission statement, each with its version number, who wrote it and when. A review is "
         "somebody's draft and changes nothing on the statement.")
    def list_commission_review_drafts(statement_id: str = STATEMENT):
        return listing(statement(statement_id)["review_drafts"])

    @reg(app, "post", "/statements/{statement_id}/reviews", "save_commission_review", "Save a review of a commission statement (draft)",
         "Save a review of one commission statement: the finding and what a person should do. This is a draft: stored with who "
         "wrote it, a time and a version number, earlier versions kept. It does not approve, hold or pay the statement.")
    def save_commission_review(body: Review, statement_id: str = STATEMENT):
        s = statement(statement_id)
        with st.lock:
            v = st.add_draft(s, "review_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/statements/{statement_id}/status", "set_commission_statement_status", "Approve or hold a commission statement (change)",
         "Approve a prepared or held statement for payment, or hold it. This is a change and needs the name of the person who "
         "decides. Refused with 409 when the statement is already approved or paid, and when it is to be approved while "
         "check_commission_statement still has findings: the answer names how many. Holding is always allowed on a prepared "
         "statement.")
    def set_commission_statement_status(body: Status, statement_id: str = STATEMENT):
        s = statement(statement_id)
        if s["status"] in ("approved", "paid"):
            raise conflict(f"Statement {statement_id} is already {s['status']}. Nothing was changed.")
        if body.status == s["status"]:
            raise conflict(f"Statement {statement_id} is already {s['status']}. Nothing was changed.")
        if body.status == "approved":
            found = check(d(), s)
            if found["findings"]:
                raise conflict(f"Statement {statement_id} has {len(found['findings'])} findings against the plan and is overpaid by "
                               f"{C.n(found['overpaid_by'], 2)}. It cannot be approved. Nothing was changed.")
        with st.lock:
            s["status_history"].append({"from": s["status"], "to": body.status, "reason": body.reason, "by": {"name": body.decided_by}, "on": today()})
            s["status"] = body.status
            st.save()
        return {"applied": True, "kind": "change", "statement_id": statement_id, "status": s["status"]}

    return app
