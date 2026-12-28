"""Sales, part 2: the deal desk (sales/spec/02-deals-and-quotes.md).

Four agents read here: Record Check (RC-1 to RC-9), Quote Check (QC-1 to QC-9), Deal Approval Pack (DA-1 to DA-9, and the
one change of the pack, record_deal_approval, for the approver the matrix names after approval) and Order Form Check (OFC-1
to OFC-9). For each case one read works out every rule; each check is saved as a draft on its record. Nothing here changes a
stage, sends a quote, approves a discount without the approver, signs or books an order.
"""

from __future__ import annotations

from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_registry import customer_of, employee_of, named
from ..seed_sales_deals import (APPROVERS, COUNTERSIGNERS, DESK_LIMIT, DIRECTOR_LIMIT, FINANCE_CONTROLLER, MARGIN_FLOOR,
                                NO_APPROVAL, STAGES, VALID_DAYS)
from ..store import now_iso
from .sales_leads import NAMES, by_way, cap
from .sales_shared import (blank_or_hyphen, amt, c, case_operations, cents_of, days_between, dec, flat, found, join, long_date, long_time,
                           looked_for, measure, money, money_c, one, pct, plural, proposal_of, upper)

# ------------------------------------------------------------------ words of the area file
RC_MARKS = ("met", "not met", "nothing found", "does not apply", "control point", "disagree", "rules silent")
RC_DONE = "for the sales operations manager, the record is complete"
RC_BACK = "back to the owner, fields to complete"
RC_CONTROL = "for the sales operations manager, a control point first"
RC_DISAGREE = "for the sales operations manager, the records disagree"
RC_SILENT = "for the sales operations manager, the rules do not cover it"
RC_PROPOSALS = (RC_DONE, RC_BACK, RC_CONTROL, RC_DISAGREE, RC_SILENT)

QC_MARKS = ("met", "not met", "within", "approval needed", "does not apply", "control point", "disagree", "rules silent")
QC_OK = "for the deal desk manager, the quote follows the rules"
QC_APPROVAL = "for the deal desk manager, discount approval needed"
QC_BACK = "back to the account executive for corrections"
QC_CONTROL = "for the deal desk manager, a control point first"
QC_DISAGREE = "for the deal desk manager, the records disagree"
QC_SILENT = "for the deal desk manager, the rules do not cover it"
QC_PROPOSALS = (QC_OK, QC_APPROVAL, QC_BACK, QC_CONTROL, QC_DISAGREE, QC_SILENT)

DA_MARKS = ("met", "not met", "within", "approval needed", "nothing found", "does not apply", "control point", "disagree",
            "rules silent")
DA_PACK = "for the approver to decide, a pack is drafted"
DA_BACK = "back to the account executive, the quote is not ready"
DA_CONTROL = "for the approver, a control point first"
DA_DISAGREE = "for the approver, the records disagree"
DA_SILENT = "for the approver, the rules do not cover it"
DA_PROPOSALS = (DA_PACK, DA_BACK, DA_CONTROL, DA_DISAGREE, DA_SILENT)

OF_MARKS = ("met", "not met", "nothing found", "does not apply", "control point", "disagree", "rules silent")
OF_READY = "for the deal desk manager, ready to book"
OF_BACK = "back to the account executive for corrections"
OF_CONTROL = "for the deal desk manager, a control point first"
OF_DISAGREE = "for the deal desk manager, the records disagree"
OF_SILENT = "for the deal desk manager, the rules do not cover it"
OF_PROPOSALS = (OF_READY, OF_BACK, OF_CONTROL, OF_DISAGREE, OF_SILENT)


# ------------------------------------------------------------------ prices, discounts and margins, worked out once
def price_in_force(d: dict, pid: str, on: str):
    for x in d.get("sl_price_book", {}).values():
        if x["product_id"] == pid and x["valid_from"] <= on and (x["valid_to"] is None or on <= x["valid_to"]):
            return x
    return None


def item_of(d: dict, pid: str) -> str:
    return (d.get("sl_products", {}).get(pid) or {}).get("item", pid)


def level_of(percent) -> str | None:
    p = dec(percent)
    if p <= dec(NO_APPROVAL):
        return None
    if p <= dec(DESK_LIMIT):
        return "deal desk manager"
    if p <= dec(DIRECTOR_LIMIT):
        return "sales director"
    return "managing director"


def figures(d: dict, lines: list, on: str) -> dict:
    """List total at the price book's prices on the date, the total, the discount and the margin, in exact cents."""
    list_c = total_c = cost_c = 0
    for x in lines:
        pb = price_in_force(d, x["product_id"], on)
        list_c += cents_of(x["quantity"], pb["list_price"] if pb else 0)
        total_c += cents_of(x["quantity"], x["unit_price"])
        cost_c += cents_of(x["quantity"], (d.get("sl_products", {}).get(x["product_id"]) or {}).get("cost", 0))
    disc = pct(list_c - total_c, list_c) if list_c else 0.0
    margin = pct(total_c - cost_c, total_c) if total_c else None
    return {"list_total": amt(list_c), "total": amt(total_c), "discount_amount": amt(list_c - total_c),
            "discount_percent": disc, "cost": amt(cost_c), "margin_percent": margin, "approval_level": level_of(disc),
            "approver_id": APPROVERS.get(level_of(disc)) if level_of(disc) else None}


def ways_of(q: dict) -> tuple[dict, str]:
    """The ways a quote's figures are worked out: the record alone; the record and the document sent where they differ
    (disagree); counting and leaving out a line at no charge (rules silent)."""
    free = [x for x in q["lines"] if c(x["unit_price"]) == 0]
    if free:
        return {"counting the line at no charge": q["lines"],
                "leaving it out": [x for x in q["lines"] if c(x["unit_price"]) != 0]}, "rules silent"
    doc = q.get("document")
    if doc and [(x["product_id"], x["quantity"], c(x["unit_price"])) for x in doc["lines"]] != \
            [(x["product_id"], x["quantity"], c(x["unit_price"])) for x in q["lines"]]:
        return {"the quote record": q["lines"], doc["id"]: doc["lines"]}, "disagree"
    return {"the quote": q["lines"]}, ""


def terms_days(text) -> int:
    try:
        return int(str(text).split()[-1])
    except (ValueError, IndexError):
        return 0


def customer_terms(d: dict, acc: dict) -> tuple[str, str]:
    cus = customer_of(d, acc.get("customer_id")) if acc.get("customer_id") else None
    return (cus["terms"], f"the terms of the customer {named(d, cus['id'])} in the register") if cus else \
        ("net 30", "net 30, the terms for a prospect")


def merge_marks(marks: dict, kind: str) -> str:
    """One mark from the marks each way: the mark when every way agrees, else the kind (disagree or rules silent)."""
    vals = set(marks.values())
    return vals.pop() if len(vals) == 1 else kind


def say_ways(parts: dict) -> str:
    if len(parts) == 1:
        return list(parts.values())[0]
    return "; ".join(f"{k}: {v}" for k, v in parts.items())


def role_named(d: dict, level) -> str:
    return f"the {level}, {named(d, APPROVERS[level])}" if level else "no approval"


# ================================================================== agent 1: record check
def latest_sent_quote(d: dict, oid: str):
    qs = [q for q in d.get("sl_quotes", {}).values() if q.get("opportunity_id") == oid and q.get("state") in ("sent", "accepted")]
    return sorted(qs, key=lambda q: (q["dated"], q["id"]))[-1] if qs else None


def record_check(d: dict, o: dict, today: str) -> dict:
    rows = []
    acc = d.get("sl_accounts", {}).get(o["account_id"]) or {}
    contacts = [x for x in d.get("sl_contacts", {}).values() if x.get("account_id") == o["account_id"]]
    quote = latest_sent_quote(d, o["id"])
    if o["stage"] not in STAGES:
        rows.append(measure("Stage fields", "RC-9", "rules silent",
                            f"The stage is \"{o['stage']}\", which the stage table does not hold; the rules hold nothing on "
                            "its fields.", "the opportunity"))
    else:
        need = ["account", "primary contact", "lead source"]
        if o["stage"] in ("propose", "negotiate", "closed won"):
            need += ["amount", "close date", "product lines"]
        if o["stage"] in ("negotiate", "closed won"):
            need += ["quote sent", "decision maker", "next step"]
        have = {"account": bool(acc), "primary contact": bool(o.get("primary_contact_id")), "lead source": bool(o.get("lead_source")),
                "amount": o.get("amount") is not None, "close date": bool(o.get("close_date")), "product lines": bool(o.get("lines")),
                "quote sent": bool(quote), "decision maker": any(x["role"] == "decision maker" for x in contacts),
                "next step": bool(o.get("next_step"))}
        missing = [f for f in need if not have[f]]
        rows.append(measure("Stage fields", "RC-1", "not met" if missing else "met",
                            f"At {o['stage']} the record needs {join(need)}; "
                            + (f"missing: {join(missing)}." if missing else "each is held."), "the opportunity",
                            missing=missing))
    past = o["close_date"] < today
    rows.append(measure("Close date", "RC-2", "not met" if past else "met",
                        f"{long_date(o['close_date'])}" + (" has passed." if past else
                                                           (", today, which is not past." if o["close_date"] == today else ", ahead.")),
                        "the opportunity"))
    lines_c = sum(cents_of(x["quantity"], x["unit_price"]) for x in o.get("lines", []))
    if not o.get("lines"):
        rows.append(measure("Amount", "RC-3", "not met", f"{money(o['amount'])} with no product line to equal.", "the opportunity"))
    else:
        by_lines = lines_c == c(o["amount"])
        q_total = sum(cents_of(x["quantity"], x["unit_price"]) for x in quote["lines"]) if quote else None
        if quote and q_total != c(o["amount"]) and by_lines:
            rows.append(measure("Amount", "RC-3, RC-8", "disagree",
                                f"By the product lines {money_c(lines_c)}, equal to the amount {money(o['amount'])}, met; by "
                                f"{quote['id']}, sent on {long_date(quote['dated'])}, {money_c(q_total)}. Neither is chosen.",
                                "the opportunity and the quote", quote_total=amt(q_total)))
        else:
            rows.append(measure("Amount", "RC-3", "met" if by_lines else "not met",
                                f"The product lines add up to {money_c(lines_c)}; the amount is {money(o['amount'])}"
                                + (", equal." if by_lines else ", not equal."), "the opportunity"))
    hist = [h["stage"] for h in o.get("stage_history", []) if h["stage"] in STAGES]
    order = [STAGES.index(s) for s in hist]
    skipped = [STAGES[i] for a, b in zip(order, order[1:]) for i in range(a + 1, b) if b <= 2]
    ok = order == sorted(order) and not skipped and (not order or order[0] == 0)
    rows.append(measure("Stage history", "RC-4", "met" if ok else "not met",
                        "; ".join(f"{h['stage']} on {long_date(h['on'])}" for h in o.get("stage_history", []))
                        + ("; in order." if ok else f"; skipped: {join(skipped) or 'the order'}."), "the stage history"))
    if o["stage"] == "negotiate":
        ns = o.get("next_step")
        good = bool(ns) and ns["on"] >= today
        rows.append(measure("Next step", "RC-5", "met" if good else "not met",
                            f"\"{ns['text']}\" on {long_date(ns['on'])}" + (", on or after today." if good else ", passed.")
                            if ns else "No next step is held.", "the opportunity"))
    else:
        rows.append(measure("Next step", "RC-5", "does not apply", f"At {o['stage']} no next step date is needed.",
                            "the opportunity"))
    emp = employee_of(d, o["owner_id"]) or {}
    good = emp.get("department_id") in ("DEP-20", "DEP-24")
    rows.append(measure("Owner", "RC-6", "met" if good else "not met",
                        f"{named(d, o['owner_id'])}, {emp.get('title')}, " + ("in the sales department." if emp.get(
                            "department_id") == "DEP-20" else ("in service planning." if good else
                                                               "not in sales or service planning.")), "the register"))
    later = [m for m in o.get("close_date_history", []) if m["to"] > m["from"] and 0 <= days_between(m["changed_on"], today) <= 90]
    if len(later) >= 3:
        rows.append(measure("Close date moves", "RC-7", "control point",
                            "Moved later " + plural(len(later), "time") + " in the 90 days: "
                            + "; ".join(f"on {long_date(m['changed_on'])} from {long_date(m['from'])} to {long_date(m['to'])}"
                                        for m in later) + f". {NAMES}", "the close date history"))
    else:
        rows.append(measure("Close date moves", "RC-7", "nothing found",
                            (f"Moved later {plural(len(later), 'time')} in the 90 days up to {long_date(today)}, fewer than three." if later else f"Not moved later in the 90 days up to {long_date(today)}."),
                            "the close date history"))
    proposal = proposal_of(rows, [(("rules silent",), RC_SILENT), (("disagree",), RC_DISAGREE),
                                  (("control point",), RC_CONTROL), (("not met",), RC_BACK)], RC_DONE)
    return {"rows": rows, "proposal": proposal, "latest_sent_quote": quote["id"] if quote else None}


# ================================================================== agent 2: quote check
def quote_rows(d: dict, q: dict, today: str) -> tuple[list, dict]:
    rows = []
    acc = d.get("sl_accounts", {}).get(q["account_id"]) or {}
    ways, kind = ways_of(q)
    figs = {k: figures(d, v, q["dated"]) for k, v in ways.items()}
    doc = q.get("document")
    for i, x in enumerate(q["lines"], start=1):
        pb = price_in_force(d, x["product_id"], q["dated"])
        prod = d.get("sl_products", {}).get(x["product_id"]) or {}
        label = f"Line {i}, {prod.get('item', x['product_id'])}"
        gone = prod.get("discontinued_from") and prod["discontinued_from"] <= q["dated"]
        written = x.get("list_price_written")
        head = f"{x['quantity']:,} {x['product_id']}"
        if c(x["unit_price"]) == 0:
            rows.append(measure(label, "QC-9", "rules silent",
                                f"{head} at no charge ({x.get('note', 'no charge')}); the price book gives "
                                f"{money(pb['list_price'])}; the rules hold nothing on whether a line at no charge counts.",
                                "the quote and the price book"))
            continue
        if gone:
            rows.append(measure(label, "QC-2", "not met", f"{head} at {money(x['unit_price'])}: {x['product_id']} is "
                                f"discontinued from {long_date(prod['discontinued_from'])}.", "the quote and the products"))
            continue
        if written is not None and c(written) != c(pb["list_price"]):
            rows.append(measure(label, "QC-1", "not met",
                                f"{head} at {money(x['unit_price'])}, list written {money(written)}; the price book gives "
                                f"{money(pb['list_price'])} from {long_date(pb['valid_from'])}.", "the quote and the price book"))
            continue
        other = next((y for y in (doc or {}).get("lines", []) if y["product_id"] == x["product_id"]), None)
        if other and c(other["unit_price"]) != c(x["unit_price"]):
            rows.append(measure(label, "QC-1, QC-8", "disagree",
                                f"{head}: by the quote record {money(x['unit_price'])} each, by {doc['id']} sent on "
                                f"{long_date(doc['sent_on'])} {money(other['unit_price'])} each; the list price "
                                f"{money(pb['list_price'])} is the price book's. Neither is chosen.", "the quote and the document sent"))
            continue
        rows.append(measure(label, "QC-1, QC-2", "met", f"{head} at {money(x['unit_price'])}; the list price "
                            f"{money(pb['list_price'])} is the price book's on {long_date(q['dated'])}.", "the quote and the price book"))
    # discount
    marks, parts = {}, {}
    for k, f in figs.items():
        lvl = f["approval_level"]
        marks[k] = "approval needed" if lvl else "within"
        parts[k] = (f"{money(f['discount_amount'])} on a list of {money(f['list_total'])}, {f['discount_percent']:.1f}%, "
                    + (f"{role_named(d, lvl)} approves" if lvl else
                       ("exactly 5.0%, which needs no approval" if dec(f["discount_percent"]) == dec(NO_APPROVAL) else "no approval needed")))
    if len({f["approval_level"] for f in figs.values()}) > 1:
        marks = {k: k for k in marks}
    rows.append(measure("Discount", "QC-3, QC-4", merge_marks(marks, kind or "disagree"), cap(say_ways(parts)) + ".", "the quote",
                        by_way=figs))
    # margin
    marks, parts = {}, {}
    for k, f in figs.items():
        m = f["margin_percent"]
        ok = m is not None and dec(m) >= dec(MARGIN_FLOOR)
        marks[k] = "met" if ok else "not met"
        parts[k] = f"total {money(f['total'])}, cost {money(f['cost'])}, margin {m:.1f}%, " + ("met" if ok else "below 30.0%, not met")
    rows.append(measure("Margin", "QC-5", merge_marks(marks, kind or "disagree"), cap(say_ways(parts)) + ".", "the quote and the costs"))
    days = days_between(q["dated"], q["valid_until"])
    rows.append(measure("Validity", "QC-6", "met" if days <= VALID_DAYS else "not met",
                        f"Dated {long_date(q['dated'])}, valid until {long_date(q['valid_until'])}, {days} days"
                        + (", exactly 30, which is met." if days == VALID_DAYS else (", met." if days < VALID_DAYS else
                                                                                    ", more than 30, not met.")), "the quote"))
    terms, whose = customer_terms(d, acc)
    ok = terms_days(q["payment_terms"]) <= terms_days(terms)
    rows.append(measure("Payment terms", "QC-7", "met" if ok else "not met",
                        f"The quote gives {q['payment_terms']}; {whose} is {terms}" if "customer" in whose else
                        f"The quote gives {q['payment_terms']}; the account is a prospect, so {whose}"
                        + "" , "the quote and the register"))
    rows[-1]["sentence"] += ", met." if ok else ", not met."
    marks, parts = {}, {}
    for k, f in figs.items():
        lvl = f["approval_level"]
        if not lvl:
            marks[k], parts[k] = "does not apply", "no approval is needed"
        elif q.get("approver_id") and q["approver_id"] == q["prepared_by"]:
            marks[k], parts[k] = "control point", (f"the approver named, {named(d, q['approver_id'])}, prepared the quote; "
                                                    f"the matrix names {role_named(d, lvl)}")
        elif q.get("approver_id") == APPROVERS[lvl]:
            marks[k], parts[k] = "met", f"the approver named, {named(d, q['approver_id'])}, is {role_named(d, lvl)}"
        else:
            marks[k], parts[k] = "not met", (f"the approver named is {named(d, q['approver_id']) if q.get('approver_id') else 'none'}; "
                                              f"the matrix names {role_named(d, lvl)}")
    sentence = cap(say_ways(parts)) + "." + (f" {NAMES}" if "control point" in marks.values() else "")
    rows.append(measure("Approver", "QC-4, QC-8", merge_marks(marks, kind or "disagree"), sentence, "the quote and the matrix"))
    return rows, figs


def quote_check(d: dict, q: dict, today: str) -> dict:
    rows, figs = quote_rows(d, q, today)
    proposal = proposal_of(rows, [(("rules silent",), QC_SILENT), (("disagree",), QC_DISAGREE),
                                  (("control point",), QC_CONTROL), (("not met",), QC_BACK),
                                  (("approval needed",), QC_APPROVAL)], QC_OK)
    return {"rows": rows, "proposal": proposal, "figures_by_way": figs}


# ================================================================== agent 3: deal approval pack
def latest_quote_any(d: dict, oid: str):
    qs = [q for q in d.get("sl_quotes", {}).values() if q.get("opportunity_id") == oid]
    return sorted(qs, key=lambda q: (q["dated"], q["id"]))[-1] if qs else None


def approval_held(d: dict, qid) -> dict | None:
    return next((a for a in d.get("sl_deal_approvals", {}).values() if a["quote_id"] == qid), None)


def not_yet_approved(d: dict, o: dict, body, today: str) -> None:
    held = approval_held(d, (latest_sent_quote(d, o["id"]) or {}).get("id"))
    if held:
        raise HTTPException(409, f"{held['quote_id']} was approved on {long_date(held['approved_on'])}. Nothing was saved.")


def deal_approval(d: dict, o: dict, today: str) -> dict:
    rows = []
    acc = d.get("sl_accounts", {}).get(o["account_id"]) or {}
    q = latest_sent_quote(d, o["id"])
    pack = None
    if not q:
        draft = latest_quote_any(d, o["id"])
        rows.append(measure("Quote", "DA-1", "not met",
                            (f"No quote is sent on {o['id']}; the latest, {draft['id']}, is still a {draft['state']}." if draft
                             else f"No quote is held on {o['id']}."), "the quotes"))
        for name, rule in (("Discount", "DA-2"), ("Margin", "DA-3"), ("Payment terms", "DA-4"), ("Terms added", "DA-9"),
                           ("Approver", "DA-2"), ("Independence", "DA-5")):
            rows.append(measure(name, rule, "does not apply", "No quote is sent, so there is nothing to measure.", "the quotes"))
        proposal = proposal_of(rows, [], DA_BACK)
        return {"rows": rows, "proposal": DA_BACK, "pack": None}
    ways, kind = ways_of(q)
    figs = {k: figures(d, v, q["dated"]) for k, v in ways.items()}
    held = approval_held(d, q["id"])
    earlier = [a for a in d.get("sl_deal_approvals", {}).values() if a.get("opportunity_id") == o["id"] and a["quote_id"] != q["id"]]
    rows.append(measure("Quote", "DA-1, DA-6", "met",
                        f"{q['id']}, sent on {long_date(q['dated'])} by {named(d, q['prepared_by'])}, the latest quote sent"
                        + (f"; it was approved by {named(d, held['approved_by'])} on {long_date(held['approved_on'])} "
                           f"({held['id']})" if held else "")
                        + (f"; the approval {', '.join(a['id'] for a in earlier)} of an earlier quote counts for nothing" if earlier else "")
                        + ".", "the quotes"))
    marks, parts, approvers = {}, {}, {}
    for k, f in figs.items():
        lvl = f["approval_level"]
        marks[k] = "approval needed" if lvl else "within"
        exact = dec(f["discount_percent"]) in (dec(NO_APPROVAL), dec(DESK_LIMIT), dec(DIRECTOR_LIMIT))
        parts[k] = (f"{money(f['discount_amount'])} on a list of {money(f['list_total'])}, {f['discount_percent']:.1f}%"
                    + (", exactly the limit," if exact else ",") + (f" {role_named(d, lvl)} approves" if lvl else " no approval needed"))
    if len({f["approval_level"] for f in figs.values()}) > 1:
        marks = {k: k for k in marks}
    rows.append(measure("Discount", "DA-2", merge_marks(marks, kind or "disagree"), cap(say_ways(parts)) + ".", "the quote",
                        by_way=figs))
    marks, parts = {}, {}
    for k, f in figs.items():
        ok = dec(f["margin_percent"]) >= dec(MARGIN_FLOOR)
        marks[k] = "met" if ok else "approval needed"
        parts[k] = (f"margin {f['margin_percent']:.1f}% on {money(f['total'])}, "
                    + ("met" if ok else f"below 30.0%, {role_named(d, 'managing director')} approves as well"))
    rows.append(measure("Margin", "DA-3", merge_marks(marks, kind or "disagree"), cap(say_ways(parts)) + ".", "the quote and the costs"))
    terms, whose = customer_terms(d, acc)
    longer = terms_days(q["payment_terms"]) > terms_days(terms)
    rows.append(measure("Payment terms", "DA-4", "approval needed" if longer else "met",
                        f"The quote gives {q['payment_terms']}; {whose}" + (f" is {terms}" if "customer" in whose else "")
                        + (f"; longer, so {named(d, FINANCE_CONTROLLER)}, the finance controller, approves as well." if longer else "; met."),
                        "the quote and the register"))
    if q.get("special_terms"):
        rows.append(measure("Terms added", "DA-9", "rules silent",
                            f"{q['id']} adds: \"{' '.join(q['special_terms'])}\" The rules hold nothing on who approves it.",
                            "the quote"))
    else:
        rows.append(measure("Terms added", "DA-9", "nothing found", f"{q['id']} adds no term to the standard terms.", "the quote"))
    marks, parts = {}, {}
    for k, f in figs.items():
        names = [APPROVERS[f["approval_level"]]] if f["approval_level"] else []
        if dec(f["margin_percent"]) < dec(MARGIN_FLOOR) and APPROVERS["managing director"] not in names:
            names.append(APPROVERS["managing director"])
        if longer:
            names.append(FINANCE_CONTROLLER)
        approvers[k] = names
        marks[k] = "met" if names else "does not apply"
        parts[k] = (join(named(d, x) for x in names) + (" approves" if len(names) == 1 else " approve")) if names else "no approval is needed"
    if len({tuple(v) for v in approvers.values()}) > 1:
        marks = {k: k for k in marks}
    rows.append(measure("Approver", "DA-2, DA-3, DA-4", merge_marks(marks, kind or "disagree"), cap(say_ways(parts)) + ".",
                        "the matrix", approvers_by_way=approvers))
    clash = sorted({x for names in approvers.values() for x in names if x in (o["owner_id"], q["prepared_by"])})
    if clash:
        rows.append(measure("Independence", "DA-5", "control point",
                            "; ".join(f"{named(d, x)} is named to approve and "
                                      + ("is the opportunity's owner" if x == o["owner_id"] else "prepared the quote")
                                      for x in clash) + f". {NAMES}", "the opportunity and the quote"))
    else:
        rows.append(measure("Independence", "DA-5", "met",
                            f"No approver named is the owner {named(d, o['owner_id'])} or the preparer "
                            f"{named(d, q['prepared_by'])}.", "the opportunity and the quote"))
    proposal = proposal_of(rows, [(("rules silent",), DA_SILENT), (("disagree",), DA_DISAGREE),
                                  (("control point",), DA_CONTROL), (("not met",), DA_BACK)], DA_PACK)
    if proposal == DA_PACK:
        f = list(figs.values())[0]
        pack = {"opportunity_id": o["id"], "opportunity": o["name"], "account": f"{acc.get('name')} ({o['account_id']})",
                "owner": named(d, o["owner_id"]), "quote_id": q["id"], "quote_dated": long_date(q["dated"]),
                "list_total": f["list_total"], "total": f["total"], "discount_amount": f["discount_amount"],
                "discount_percent": f["discount_percent"], "margin_percent": f["margin_percent"],
                "payment_terms": q["payment_terms"], "approvers": [named(d, x) for x in list(approvers.values())[0]],
                "approver_id": list(approvers.values())[0][0] if list(approvers.values())[0] else None}
    return {"rows": rows, "proposal": proposal, "pack": pack, "quote_id": q["id"]}


# ================================================================== agent 4: order form check
def order_form_check(d: dict, f: dict, today: str) -> dict:
    rows = []
    q = d.get("sl_quotes", {}).get(f["quote_id"]) or {}
    acc = d.get("sl_accounts", {}).get(f["account_id"]) or {}
    o = d.get("sl_opportunities", {}).get(q.get("opportunity_id") or "") or {}
    same = [(x["product_id"], x["quantity"], c(x["unit_price"])) for x in f["lines"]] == \
           [(x["product_id"], x["quantity"], c(x["unit_price"])) for x in q.get("lines", [])]
    q_total = sum(cents_of(x["quantity"], x["unit_price"]) for x in q.get("lines", []))
    totals = f["total_by_record"]
    lines_text = "; ".join(f"{x['quantity']:,} {x['product_id']} at {money(x['unit_price'])}" for x in f["lines"])
    if len(set(c(v) for v in totals.values())) > 1:
        rows.append(measure("Lines", "OFC-1, OFC-8", "disagree",
                            f"{lines_text}; {q['id']} totals {money_c(q_total)}; "
                            + "; ".join(f"{k} gives {money(v)}" for k, v in totals.items()) + ". Neither is chosen.",
                            "the order form and the quote", total_by_record=totals))
    else:
        ok = same and c(list(totals.values())[0]) == q_total
        rows.append(measure("Lines", "OFC-1", "met" if ok else "not met",
                            f"{lines_text}, {money(list(totals.values())[0])}; {q['id']} totals {money_c(q_total)}"
                            + (", the same lines and prices." if ok else ", not the same."), "the order form and the quote"))
    cus = customer_of(d, acc.get("customer_id")) if acc.get("customer_id") else None
    want = cus["name"] if cus else acc.get("name")
    ok = flat(f["customer_name_written"]) == flat(want)
    rows.append(measure("Customer name", "OFC-2", "met" if ok else "not met",
                        f"The form names \"{f['customer_name_written']}\"; the register gives {want}"
                        + (f" ({cus['id']})" if cus else "") + (", the same." if ok else ", not the same."),
                        "the order form and the register"))
    signer = d.get("sl_contacts", {}).get(f["signed_by_contact_id"]) or {}
    sigs = [x for x in d.get("sl_contacts", {}).values() if x.get("account_id") == f["account_id"] and x.get("signatory")]
    ok = signer.get("account_id") == f["account_id"] and signer.get("signatory")
    rows.append(measure("Signatory", "OFC-3", "met" if ok else "not met",
                        f"Signed by {signer.get('name')} ({f['signed_by_contact_id']}), {signer.get('role')}, "
                        + ("a signatory the account names." if ok else
                           "not a signatory the account names; the account names " + join(f"{x['name']} ({x['id']})" for x in sigs) + "."),
                        "the order form and the account"))
    ok = f["signed_on"] <= q["valid_until"]
    rows.append(measure("Signed date", "OFC-4", "met" if ok else "not met",
                        f"Signed on {long_date(f['signed_on'])}; {q['id']} is valid until {long_date(q['valid_until'])}"
                        + (", the valid-until date itself, which is in time." if f["signed_on"] == q["valid_until"] else
                           (", in time." if ok else ", after it.")), "the order form and the quote"))
    ok = f["payment_terms"] == q["payment_terms"]
    rows.append(measure("Payment terms", "OFC-5", "met" if ok else "not met",
                        f"The form gives {f['payment_terms']}; {q['id']} gives {q['payment_terms']}"
                        + (", the same." if ok else ", not the same."), "the order form and the quote"))
    fig = figures(d, q.get("lines", []), q["dated"])
    if not fig["approval_level"]:
        rows.append(measure("Deal approval", "OFC-6", "does not apply",
                            f"{q['id']}'s discount is {fig['discount_percent']:.1f}%, needing no approval.", "the quote"))
    else:
        ap = [a for a in d.get("sl_deal_approvals", {}).values() if a["quote_id"] == q["id"]]
        rows.append(measure("Deal approval", "OFC-6", "met" if ap else "not met",
                            f"{q['id']}'s discount is {fig['discount_percent']:.1f}%; "
                            + (f"{ap[0]['id']} approved by {named(d, ap[0]['approved_by'])} on {long_date(ap[0]['approved_on'])}."
                               if ap else "no deal approval is recorded for it."), "the deal approvals"))
    by = f.get("countersigned_by")
    if by and by == o.get("owner_id"):
        rows.append(measure("Countersignature", "OFC-7", "control point",
                            f"Countersigned for the company by {named(d, by)}, the owner of {o['id']}; the deal desk manager "
                            f"or the sales director countersigns. {NAMES}", "the order form"))
    else:
        ok = by in COUNTERSIGNERS
        rows.append(measure("Countersignature", "OFC-7", "met" if ok else "not met",
                            f"Countersigned for the company by {named(d, by) if by else 'no one'}"
                            + (", who may countersign." if ok else "; the deal desk manager or the sales director countersigns."),
                            "the order form"))
    if f.get("handwritten_clauses"):
        rows.append(measure("Clauses added", "OFC-9", "rules silent",
                            "Written by hand on the form: \"" + "; ".join(f["handwritten_clauses"]) + "\". The rules hold "
                            "nothing on it.", "the order form"))
    else:
        rows.append(measure("Clauses added", "OFC-9", "nothing found", "No clause is added by hand on the form.", "the order form"))
    proposal = proposal_of(rows, [(("rules silent",), OF_SILENT), (("disagree",), OF_DISAGREE),
                                  (("control point",), OF_CONTROL), (("not met",), OF_BACK)], OF_READY)
    return {"rows": rows, "proposal": proposal}


# ------------------------------------------------------------------ registration
class ApprovalBody(ForgivingModel):
    approved_by: str = Field("", description=(
        "The name or employee id of the approver the matrix names for the deal, who approved it at the approval step, for "
        "example Saskia Brandreth. Any other name, or none, is refused with 409 and nothing is recorded."))
    draft_version: int | None = Field(None, description="The version of the saved pack to record. Leave it out for the latest.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d():
        return st.data

    def today():
        return st.settings.company_today.isoformat()

    opp_find = lambda data, ident, t: one(data, "sl_opportunities", "opportunity", ident)  # noqa: E731

    case_operations(
        app, ctx, base="/opportunities", param="opportunity_id", example="OPP-1501", what="opportunity", find=opp_find,
        check=record_check, drafts=("record_drafts", "record_checks"), name="RecordCheck", name_field="check",
        name_help="The check the row is about: Stage fields, Close date, Amount, Stage history, Next step, Owner, Close date moves.",
        marks=RC_MARKS, proposals=RC_PROPOSALS, ops=("get_record_check", "list_record_checks", "save_record_check"),
        read_path="record", drafts_path="records",
        read_help="Read one opportunity whole for its record check, in one call: the opportunity with its account, owner, "
                  "stage, amount, close date, product lines, stage history, next step, the close date's history; under "
                  "added_by_the_company rule_measures, one row each for the stage fields (RC-1; a stage the table does not "
                  "hold, RC-9), the close date (RC-2, today is not past), the amount against the lines (RC-3) and the latest "
                  "sent quote (RC-8), the stage history (RC-4), the next step (RC-5), the owner (RC-6) and the close date "
                  "moves (RC-7, three later moves in 90 days a control point); then proposal_the_rules_give.",
        save_help="Save the record check of one opportunity for the sales operations manager: one row for each measure the "
                  "read gives, then the proposal. It changes no field and no stage.",
        decider="The sales operations manager decides, and the owner completes the record.")

    case_operations(
        app, ctx, base="/quotes", param="quote_id", example="QUO-1801", what="quote",
        find=lambda data, ident, t: one(data, "sl_quotes", "quote", ident), check=quote_check,
        drafts=("check_drafts", "quote_checks"), name="QuoteCheck", name_field="line_or_check",
        name_help="The line or check the row is about: Line 1, Line 2 and so on, then Discount, Margin, Validity, Payment "
                  "terms, Approver.", marks=QC_MARKS, proposals=QC_PROPOSALS,
        ops=("get_quote_check", "list_quote_checks", "save_quote_check"),
        read_help="Read one quote whole, in one call: the quote with its account, preparer, approver named, date, valid-until "
                  "date, payment terms, each line with the product, quantity, the list price written and the unit price, and "
                  "the quote document sent where one is held; under added_by_the_company the figures each way (the list total "
                  "at the price book's prices on the quote's date, the total, the discount and the approver it needs, the "
                  "cost and the margin) and rule_measures: one row per line (QC-1, QC-2; a line at no charge QC-9), then "
                  "discount (QC-3, QC-4: up to and including 5.0% no approval, to 10.0% the deal desk manager, to 20.0% the "
                  "sales director, above the managing director), margin (QC-5, at least 30.0%), validity (QC-6, at most 30 "
                  "days), payment terms (QC-7) and approver (QC-8, the preparer a control point); then proposal_the_rules_give.",
        save_help="Save the check of one quote for the deal desk manager: one row for each measure the read gives, then the "
                  "proposal. It approves no discount and sends nothing.",
        decider="The deal desk manager decides, and the approver the matrix names approves a discount.")

    case_operations(
        app, ctx, base="/opportunities", param="opportunity_id", example="OPP-1511", what="opportunity for approval",
        find=opp_find, check=deal_approval, drafts=("pack_drafts", "deal_approval_packs"), name="DealApprovalPack",
        name_field="check", name_help="The check the row is about: Quote, Discount, Margin, Payment terms, Terms added, "
                                      "Approver, Independence.", marks=DA_MARKS, proposals=DA_PROPOSALS,
        ops=("get_deal_approval", "list_deal_approval_packs", "save_deal_approval_pack"),
        read_path="approval", drafts_path="approval-packs", save_check=not_yet_approved,
        extra_fields={"pack": (str, Field("", description=(
            "Only when the proposal is the pack: the approval pack as written under the heading The approval pack. Leave it "
            "empty otherwise.")))},
        read_help="Read one opportunity whole for its deal approval, in one call: the opportunity, its owner, the latest quote "
                  "sent with its lines and any quote document sent, earlier approvals; under added_by_the_company "
                  "rule_measures, one row each for the quote (DA-1, DA-6, with the approval recorded for it, if any), the discount (DA-2, by the matrix), the margin "
                  "(DA-3, below 30.0% the managing director as well), the payment terms (DA-4, longer than the customer's "
                  "the finance controller as well), the terms added (DA-9), the approver and the independence (DA-5, an "
                  "approver who owns the deal or prepared the quote is a control point); then proposal_the_rules_give and, "
                  "only where a pack is drafted, its figures under pack.",
        save_help="Save the deal approval pack of one opportunity for the approver: one row for each measure the read gives, "
                  "the proposal and, only when the proposal is the pack, the pack's text. It approves nothing. "
                  "Refused with 409, and nothing saved, when the latest quote sent is already approved.",
        decider="The approver the matrix names approves the deal.")

    case_operations(
        app, ctx, base="/order-forms", param="order_form_id", example="ORF-1901", what="order form",
        find=lambda data, ident, t: one(data, "sl_order_forms", "order form", ident), check=order_form_check,
        drafts=("check_drafts", "order_form_checks"), name="OrderFormCheck", name_field="check",
        name_help="The check the row is about: Lines, Customer name, Signatory, Signed date, Payment terms, Deal approval, "
                  "Countersignature, Clauses added.", marks=OF_MARKS, proposals=OF_PROPOSALS,
        ops=("get_order_form_check", "list_order_form_checks", "save_order_form_check"),
        read_help="Read one order form whole, in one call: the form as received (the lines, the customer's name as written, "
                  "who signed and when, the terms, the totals by the scanned form and any e-signature record, the "
                  "countersignature, any clause added by hand), the quote it accepts and the account; under "
                  "added_by_the_company rule_measures, one row each for the lines (OFC-1, OFC-8), the customer name (OFC-2), "
                  "the signatory (OFC-3), the signed date (OFC-4, the valid-until date itself is in time), the payment terms "
                  "(OFC-5), the deal approval (OFC-6), the countersignature (OFC-7, the deal's owner a control point) and the "
                  "clauses added (OFC-9); then proposal_the_rules_give.",
        save_help="Save the check of one order form for the deal desk manager: one row for each measure the read gives, then "
                  "the proposal. It books nothing.",
        decider="The deal desk manager decides whether the order is booked.")

    @reg(app, "post", "/opportunities/{opportunity_id}/approval/record", "record_deal_approval",
         "Record a deal approval after the approver approved it (change)",
         "Record the approval of the latest saved deal approval pack of one opportunity, for its quote, in the name of the "
         "approver the matrix names, on the company's date. For the step after the approval step of Deal Approval Pack's "
         "workflow; no agent holds it. Refused with 409, and nothing recorded, when no pack is saved for the opportunity, "
         "when the latest saved draft holds no pack, when the quote is already approved, or when approved_by is not the "
         "approver the matrix names. It sends nothing to the customer and changes no stage.")
    def record_deal_approval(body: ApprovalBody, opportunity_id: str = Path(
            ..., description="The opportunity, by id, for example OPP-1601.")):
        o = opp_find(d(), opportunity_id, today())
        drafts = o.get("pack_drafts", [])
        if not drafts:
            raise HTTPException(409, f"No deal approval pack is saved for {o['id']}. Nothing was recorded.")
        draft = drafts[-1] if body.draft_version is None else next((x for x in drafts if x["version"] == body.draft_version), None)
        if draft is None:
            raise HTTPException(409, f"No version {body.draft_version} of the pack is saved for {o['id']}. Nothing was recorded.")
        if draft["proposal"] != DA_PACK or blank_or_hyphen(draft.get("pack")):
            raise HTTPException(409, f"The latest draft for {o['id']} holds no approval pack. Nothing was recorded.")
        now = deal_approval(d(), o, today())
        q_id = now.get("quote_id")
        held = approval_held(d(), q_id)
        if held:
            raise HTTPException(409, f"{q_id} was approved on {long_date(held['approved_on'])}. Nothing was recorded.")
        if now["proposal"] != DA_PACK or not now["pack"] or not now["pack"]["approver_id"]:
            raise HTTPException(409, f"The records of {o['id']} no longer give an approval pack. Nothing was recorded.")
        who = now["pack"]["approver_id"]
        emp = employee_of(d(), who) or {}
        if flat(body.approved_by) not in (flat(emp.get("name")), flat(who)):
            role = next(k for k, v in APPROVERS.items() if v == who) if who in APPROVERS.values() else "approver"
            raise HTTPException(409, f"The {role} approves {o['id']}. Nothing was recorded.")
        fig = figures(d(), d()["sl_quotes"][q_id]["lines"], d()["sl_quotes"][q_id]["dated"])
        rec = {"id": f"DAP-{q_id[4:]}", "quote_id": q_id, "opportunity_id": o["id"], "approved_by": who,
               "approved_on": today(), "recorded_at": now_iso(), "discount_percent": fig["discount_percent"],
               "from_draft_version": draft["version"]}
        with st.lock:
            d().setdefault("sl_deal_approvals", {})[rec["id"]] = rec
            st.save()
        return {"applied": True, "kind": "change", "approval": rec,
                "message": f"{q_id} on {o['id']} is recorded as approved by {named(d(), who)} on {long_date(today())}. "
                           "Nothing was sent to the customer."}

    @reg(app, "get", "/opportunities", "list_opportunities", "List or find opportunities",
         "List the opportunities (OPP-) as held, each with its account, owner, stage, amount, close date, forecast category "
         "and state (open, closed won, closed lost). Filters, all optional: an owner, a stage and a state. It reads only.")
    def list_opportunities(owner_id: str | None = Query(None, description="Only this owner's, for example EMP-3351."),
                           stage: str | None = Query(None, description="qualify, propose, negotiate, closed won, closed lost."),
                           state: str | None = Query(None, description="open, closed won or closed lost.")):
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in d().get("sl_opportunities", {}).values()
                 if (not owner_id or x["owner_id"] == upper(owner_id)) and (not stage or flat(x["stage"]) == flat(stage))
                 and (not state or flat(x["state"]) == flat(state))]
        return found(items, looked_for(owner=owner_id, stage=stage, state=state), "opportunity")

    @reg(app, "get", "/quotes", "list_quotes", "List or find quotes",
         "List the quotes (QUO-) as held, each with its account, opportunity, preparer, approver named, date, valid-until "
         "date, terms, state (draft, sent, accepted) and lines. Filters, all optional: an account and a state. It reads only.")
    def list_quotes(account_id: str | None = Query(None, description="Only this account's, for example ACC-1231."),
                    state: str | None = Query(None, description="draft, sent or accepted.")):
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in d().get("sl_quotes", {}).values()
                 if (not account_id or x["account_id"] == upper(account_id)) and (not state or flat(x["state"]) == flat(state))]
        return found(items, looked_for(account=account_id, state=state), "quote")

    @reg(app, "get", "/order-forms", "list_order_forms", "List the order forms",
         "List the order forms (ORF-) as received, each with its quote, account, signer, date signed and state. It reads only.")
    def list_order_forms():
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in d().get("sl_order_forms", {}).values()]
        return found(items, "everything", "order form")

    @reg(app, "get", "/products", "list_products", "List the products and the price book",
         "List the products (PRD-) with their item, kind (goods or service), cost and the date discontinued, if any, and "
         "every price book line with its list price and the dates it is in force. It reads only.")
    def list_products():
        items = [{**p, "price_book": [x for x in d().get("sl_price_book", {}).values() if x["product_id"] == p["id"]]}
                 for p in d().get("sl_products", {}).values()]
        return found(items, "everything", "product")
