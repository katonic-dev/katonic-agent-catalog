"""Sales, part 4: account plans, discount approvals, commission statements, wins and losses, territories and references.

Six agents read here, each started by hand or on a clock: Account Plan Preparation (AN-1 to AN-9, an account), Discount
Approval Check (DQ-1 to DQ-7, a quote), Commission Statement Check (CMN-1 to CMN-8, a statement), Win and Loss Review
(WL-1 to WL-8, a month that has ended, saved as WLR-<month>), Territory Coverage Check (TC-1 to TC-8, a territory) and
Reference Customer Check (RU-1 to RU-8, a reference request). For each case one read works out every rule; each is saved
as a draft. Nothing here contacts a customer, approves a discount, pays a commission, changes a reason, assigns an account
or arranges a reference.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import HTTPException

from ..common import Ctx
from ..seed_registry import named
from ..seed_sales_accounts import (CASES_FOR_REVIEW, LARGE_DEAL, LATE_REASON_DAYS, NO_ACTIVITY_DAYS, ORDERS_MONTHS, RATE,
                                   RATE_LARGE, USE_WINDOW, USES_ALLOWED)
from ..seed_sales_deals import APPROVERS, NO_APPROVAL
from .sales_deals import figures, role_named, say_ways, ways_of
from .sales_leads import NAMES, cap
from .sales_shared import (c, case_operations, days_between, dec, holder_in, join, long_date, measure, money,
                           money_c, one, plural, proposal_of)

FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")

AN_MARKS = ("given", "met", "not met", "review", "nothing found", "control point", "rules silent")
AN_READY = "for the sales director, the plan is ready to agree"
AN_BACK = "back to the account owner, the record is incomplete"
AN_REVIEW = "for the sales director, open cases to review first"
AN_CONTROL = "for the sales director, a control point first"
AN_SILENT = "for the sales director, the rules do not cover it"
AN_PROPOSALS = (AN_READY, AN_BACK, AN_REVIEW, AN_CONTROL, AN_SILENT)

DQ_MARKS = ("within", "approval needed", "met", "not met", "does not apply", "nothing found", "control point", "rules silent")
DQ_NAMED = "for the deal desk manager, the approver named is the one the matrix requires"
DQ_NONE = "for the deal desk manager, no approval is needed"
DQ_BACK = "back to the account executive, name the approver the matrix requires"
DQ_CONTROL = "for the deal desk manager, a control point first"
DQ_SILENT = "for the deal desk manager, the rules do not cover it"
DQ_PROPOSALS = (DQ_NAMED, DQ_NONE, DQ_BACK, DQ_CONTROL, DQ_SILENT)

CM_MARKS = ("agrees", "differs", "missing", "met", "control point", "rules silent")
CM_AGREES = "for the sales director, the statement agrees with the plan"
CM_BACK = "back to the sales coordinator, the statement differs from the plan"
CM_CONTROL = "for the sales director, a control point first"
CM_SILENT = "for the sales director, the rules do not cover it"
CM_PROPOSALS = (CM_AGREES, CM_BACK, CM_CONTROL, CM_SILENT)

WL_MARKS = ("given", "not met", "nothing found", "control point", "rules silent")
WL_DONE = "for the sales director, the review is complete"
WL_BACK = "back to the owners, reasons to record"
WL_CONTROL = "for the sales director, a control point first"
WL_SILENT = "for the sales director, the rules do not cover it"
WL_PROPOSALS = (WL_DONE, WL_BACK, WL_CONTROL, WL_SILENT)

TC_MARKS = ("covered", "no owner", "no activity", "control point", "rules silent")
TC_COVERED = "for the sales director, every account is covered"
TC_ACT = "for the sales director, accounts to assign or contact"
TC_CONTROL = "for the sales director, a control point first"
TC_SILENT = "for the sales director, the rules do not cover it"
TC_PROPOSALS = (TC_COVERED, TC_ACT, TC_CONTROL, TC_SILENT)

RU_MARKS = ("given", "met", "not met", "within", "overused", "control point", "rules silent")
RU_ASK = "for the sales operations manager, the reference may be asked"
RU_BACK = "back to the requester, consent is not held for this use"
RU_OVER = "for the sales operations manager, the reference is overused"
RU_CONTROL = "for the sales operations manager, a control point first"
RU_SILENT = "for the sales operations manager, the rules do not cover it"
RU_PROPOSALS = (RU_ASK, RU_BACK, RU_OVER, RU_CONTROL, RU_SILENT)


def month_words(month: str) -> str:
    return f"{FULL_MONTHS[int(month[5:7]) - 1]} {month[:4]}"


def acc_named(d: dict, aid) -> str:
    acc = d.get("sl_accounts", {}).get(aid) or {}
    return f"{acc.get('name', aid)} ({aid})"


# ================================================================== agent 1: account plan preparation
def account_plan(d: dict, acc: dict, today: str) -> dict:
    rows = []
    aid = acc["id"]
    owner = named(d, acc["owner_id"]) if acc.get("owner_id") else "no owner"
    rows.append(measure("Account", "AN-1", "given",
                        f"{acc['name']} ({aid}), {acc.get('town')}, owner {owner}.", "the account and the register"))
    people = sorted((x for x in d.get("sl_contacts", {}).values() if x.get("account_id") == aid), key=lambda x: x["id"])
    listing = join(f"{x['name']} ({x['id']}), {x['role']}" for x in people)
    deciders = [x for x in people if x["role"] == "decision maker"]
    rows.append(measure("Contacts", "AN-2", "met" if deciders else "not met",
                        (f"{listing}; " if people else "No contact is held; ")
                        + (f"the decision maker is {deciders[0]['name']} ({deciders[0]['id']})." if deciders else
                           "no contact holds the role decision maker."), "the contacts"))
    since = (date.fromisoformat(today) - timedelta(days=365)).isoformat()
    booked = sorted((x for x in d.get("sl_booked_orders", {}).values() if x["account_id"] == aid), key=lambda x: (x["booked_on"], x["id"]))
    inside = [x for x in booked if since < x["booked_on"] <= today]
    older = [x for x in booked if x["booked_on"] <= since]
    head = (f"Booked in the {ORDERS_MONTHS} months up to {long_date(today)}: "
            + "; ".join(f"{x['id']} on {long_date(x['booked_on'])}, {x['about']}, "
                        + (money(x["amount"]) if x["amount"] is not None else "no amount held") for x in inside))
    tail = (f" Not counted, booked before the 12 months: {join(x['id'] + ' on ' + long_date(x['booked_on']) for x in older)}."
            if older else "")
    blank = [x for x in inside if x["amount"] is None]
    if not inside:
        rows.append(measure("Orders", "AN-3", "nothing found",
                            f"No order is booked on the account in the {ORDERS_MONTHS} months up to {long_date(today)}." + tail,
                            "the booked orders"))
    elif blank:
        rows.append(measure("Orders", "AN-3, AN-4", "rules silent",
                            head + f". {join(x['id'] for x in blank)} holds no amount, and the rules hold nothing on the "
                            "total, so no total is given." + tail, "the booked orders"))
    else:
        total = sum(c(x["amount"]) for x in inside)
        rows.append(measure("Orders", "AN-3", "given", head + f"; total {money_c(total)}." + tail, "the booked orders",
                            total=total / 100))
    mine = sorted((x for x in d.get("sl_support_cases", {}).values() if x["account_id"] == aid), key=lambda x: x["id"])
    open_ = [x for x in mine if x["state"] == "open"]
    text = "; ".join(f"{x['id']}, {x['about']}, opened {long_date(x['opened_on'])}" for x in open_)
    if not open_:
        rows.append(measure("Support cases", "AN-5", "nothing found", f"No support case is open on {acc['name']} ({aid}).",
                            "the support cases"))
    elif len(open_) >= CASES_FOR_REVIEW:
        rows.append(measure("Support cases", "AN-5", "review", f"{plural(len(open_), 'case')} open: {text}; two or more, for review.",
                            "the support cases"))
    else:
        rows.append(measure("Support cases", "AN-5", "met", f"1 case open: {text}; one case is not for review.",
                            "the support cases"))
    by_owner = [x for x in mine if x["state"] == "closed" and acc.get("owner_id") and x.get("closed_by") == acc["owner_id"]]
    if by_owner:
        rows.append(measure("Case closures", "AN-6", "control point",
                            "; ".join(f"{x['id']}, {x['about']}, opened {long_date(x['opened_on'])}, was closed on "
                                      f"{long_date(x['closed_on'])} by {named(d, x['closed_by'])}, the account's owner"
                                      for x in by_owner) + f". {NAMES}", "the support cases"))
    else:
        closed = [x for x in mine if x["state"] == "closed"]
        rows.append(measure("Case closures", "AN-6", "nothing found",
                            ("No support case on the account was closed by its owner; "
                             + "; ".join(f"{x['id']} was closed by {named(d, x['closed_by'])}" for x in closed) + ".")
                            if closed else "No support case on the account was closed by its owner.", "the support cases"))
    opps = sorted((o for o in d.get("sl_opportunities", {}).values() if o["account_id"] == aid and o["state"] == "open"),
                  key=lambda o: (o["close_date"], o["id"]))
    if opps:
        total = sum(c(o["amount"]) for o in opps)
        rows.append(measure("Open opportunities", "AN-7", "given",
                            "; ".join(f"{o['id']}, {o['name']}, {o['stage']}, {money(o['amount'])}, close date "
                                      f"{long_date(o['close_date'])}" for o in opps) + f"; together {money_c(total)}.",
                            "the opportunities", opportunities=[o["id"] for o in opps]))
    else:
        rows.append(measure("Open opportunities", "AN-7", "nothing found", f"No open opportunity is held on {acc['name']} ({aid}).",
                            "the opportunities", opportunities=[]))
    proposal = proposal_of(rows, [(("rules silent",), AN_SILENT), (("control point",), AN_CONTROL), (("not met",), AN_BACK),
                                  (("review",), AN_REVIEW)], AN_READY)
    return {"rows": rows, "proposal": proposal, "open_opportunities": [o["id"] for o in opps]}


# ================================================================== agent 2: discount approval check
def quote_for_discount(d: dict, ident, today: str) -> dict:
    """The quote, or a 409 where the ways of its discount (the document sent, a line at no charge) need different approvers."""
    q = one(d, "sl_quotes", "quote", ident)
    figs = {k: figures(d, lines, q["dated"]) for k, lines in ways_of(q)[0].items()}
    if len({f["approval_level"] for f in figs.values()}) > 1:
        ways = say_ways({k: f"{f['discount_percent']:.1f}%, {role_named(d, f['approval_level'])}" for k, f in figs.items()})
        raise HTTPException(409, f"{q['id']} has two discounts that differ on the approval: {ways}. The quote check gives "
                                 "both in full, and the quote is settled there first. Nothing was read or saved.")
    return q


def discount_approval(d: dict, q: dict, today: str) -> dict:
    rows = []
    f = figures(d, q["lines"], q["dated"])
    level = f["approval_level"]
    opp_ = d.get("sl_opportunities", {}).get(q.get("opportunity_id") or "") or {}
    exact = dec(f["discount_percent"]) in (dec(NO_APPROVAL), dec(10.0), dec(20.0))
    rows.append(measure("Discount", "DQ-1, DQ-2", "approval needed" if level else "within",
                        f"{money(f['discount_amount'])} on a list of {money(f['list_total'])}, {f['discount_percent']:.1f}%"
                        + (", exactly the limit" if exact else "")
                        + (f"; the matrix names {role_named(d, level)}." if level else "; no approval is needed."),
                        "the quote and the price book", **{k: f[k] for k in ("list_total", "total", "discount_percent")}))
    named_id = q.get("approver_id")
    if not level:
        rows.append(measure("Approver named", "DQ-3", "does not apply",
                            "No approval is needed, " + (f"and the quote names {named(d, named_id)}." if named_id else
                                                         "and the quote names no approver."), "the quote"))
    elif named_id == APPROVERS[level]:
        rows.append(measure("Approver named", "DQ-3", "met",
                            f"The quote names {named(d, named_id)}; the matrix requires {role_named(d, level)}, the same person.",
                            "the quote and the matrix"))
    else:
        rows.append(measure("Approver named", "DQ-3", "not met",
                            f"The quote names {named(d, named_id) if named_id else 'no approver'}; the matrix requires "
                            f"{role_named(d, level)}.", "the quote and the matrix"))
    clash = []
    if level and named_id:
        if named_id == q["prepared_by"]:
            clash.append(f"{named(d, named_id)} is named to approve and prepared the quote")
        if named_id == opp_.get("owner_id"):
            clash.append(f"{named(d, named_id)} is named to approve and owns {opp_['id']}")
    if clash:
        rows.append(measure("Independence", "DQ-4", "control point", "; ".join(clash) + f". {NAMES}", "the quote and the opportunity"))
    elif level and named_id:
        rows.append(measure("Independence", "DQ-4", "met",
                            f"The approver named is not the preparer {named(d, q['prepared_by'])}"
                            + (f" or the owner {named(d, opp_['owner_id'])}." if opp_.get("owner_id") else
                               "; the quote belongs to no opportunity."), "the quote and the opportunity"))
    elif level:
        rows.append(measure("Independence", "DQ-4", "does not apply", "The quote names no approver, so no approver is measured.",
                            "the quote"))
    else:
        rows.append(measure("Independence", "DQ-4", "does not apply", "No approval is needed, so no approver is measured.",
                            "the quote"))
    if q.get("rebate"):
        rows.append(measure("Rebate", "DQ-5", "rules silent",
                            f"Beside the quote: \"{q['rebate']}\" The rules hold nothing on whether a rebate counts in the "
                            "discount.", "the quote"))
    else:
        rows.append(measure("Rebate", "DQ-5", "nothing found", "No rebate or credit is promised beside the quote.", "the quote"))
    proposal = proposal_of(rows, [(("rules silent",), DQ_SILENT), (("control point",), DQ_CONTROL), (("not met",), DQ_BACK),
                                  (("approval needed",), DQ_NAMED)], DQ_NONE)
    return {"rows": rows, "proposal": proposal, "approver_required": APPROVERS[level] if level else None}


# ================================================================== agent 3: commission statement check
def plan_rate(amount) -> float:
    return RATE_LARGE if c(amount) >= c(LARGE_DEAL) else RATE


def commission_of(amount) -> int:
    return c(dec(amount) * dec(plan_rate(amount)) / 100)


def statement_month_bounds(month: str) -> tuple[str, str]:
    year, m = int(month[:4]), int(month[5:7])
    first = date(year, m, 1)
    last = date(year + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return first.isoformat(), last.isoformat()


def commission_check(d: dict, s: dict, today: str) -> dict:
    rows = []
    first, last = statement_month_bounds(s["month"])
    opps = d.get("sl_opportunities", {})
    on_statement = {x["opportunity_id"]: x["commission"] for x in s["lines"]}
    won = {o["id"] for o in opps.values() if o["owner_id"] == s["payee_id"] and o["state"] == "closed won"
           and first <= o["close_date"] <= last}
    ids = sorted(set(on_statement) | won, key=lambda i: ((opps.get(i) or {}).get("close_date", ""), i))
    plan_total = {"whole": 0, "share": 0}
    split_seen = False
    for oid in ids:
        o = opps.get(oid) or {}
        label = f"{oid}, {(d.get('sl_accounts', {}).get(o.get('account_id')) or {}).get('name', o.get('account_id'))}"
        due = commission_of(o["amount"])
        head = (f"Closed won on {long_date(o['close_date'])}, {money(o['amount'])}; the plan gives "
                f"{plan_rate(o['amount']):.1f}%" + (", the deal being USD 50,000.00 or more" if c(o["amount"]) >= c(LARGE_DEAL) else "")
                + f", {money_c(due)}")
        if o.get("split"):
            split_seen = True
            share = c(dec(due / 100) * dec(o["split"]["share_percent"]) / 100)
            plan_total["whole"] += due
            plan_total["share"] += share
            rows.append(measure(label, "CMN-3, CMN-7", "rules silent",
                                f"{head} on the whole amount; the amount is split with {named(d, o['split']['with'])}, "
                                f"{o['split']['share_percent']:.1f}% each, and the plan holds nothing on a split: on the "
                                f"payee's share {money_c(share)}; the statement gives "
                                f"{money(on_statement[oid]) if oid in on_statement else 'nothing'}.", "the statement and the plan"))
            continue
        plan_total["whole"] += due
        plan_total["share"] += due
        if oid not in on_statement:
            rows.append(measure(label, "CMN-4", "missing", f"{head}; the deal is not on the statement.", "the opportunities"))
        elif c(on_statement[oid]) == due:
            rows.append(measure(label, "CMN-3", "agrees", f"{head}; the statement gives {money(on_statement[oid])}, the same.",
                                "the statement and the plan"))
        else:
            gap = c(on_statement[oid]) - due
            rows.append(measure(label, "CMN-3", "differs",
                                f"{head}; the statement gives {money(on_statement[oid])}, {money_c(abs(gap))} "
                                + ("more." if gap > 0 else "less."), "the statement and the plan"))
    stated = c(s["total"])
    if split_seen:
        rows.append(measure("Total", "CMN-5, CMN-7", "rules silent",
                            f"The statement gives {money_c(stated)}; the plan gives {money_c(plan_total['whole'])} counting "
                            f"each split deal whole and {money_c(plan_total['share'])} counting the payee's share; the plan "
                            "holds nothing on a split. Neither is chosen.", "the statement and the plan"))
    else:
        same = stated == plan_total["whole"]
        rows.append(measure("Total", "CMN-5", "agrees" if same else "differs",
                            f"The statement gives {money_c(stated)}; the plan gives {money_c(plan_total['whole'])}"
                            + (", the same." if same else f", {money_c(abs(stated - plan_total['whole']))} "
                               + ("more." if stated > plan_total["whole"] else "less.")), "the statement and the plan"))
    by_payee = s["prepared_by"] == s["payee_id"] or s["last_changed_by"] == s["payee_id"]
    who = (f"Prepared by {named(d, s['prepared_by'])} on {long_date(s['prepared_on'])}; last changed by "
           f"{named(d, s['last_changed_by'])} on {long_date(s['last_changed_on'])}")
    rows.append(measure("Prepared by", "CMN-6", "control point" if by_payee else "met",
                        who + (f"; {named(d, s['payee_id'])} is the statement's own payee. {NAMES}" if by_payee else
                               "; neither is the payee."), "the statement"))
    proposal = proposal_of(rows, [(("rules silent",), CM_SILENT), (("control point",), CM_CONTROL),
                                  (("differs", "missing"), CM_BACK)], CM_AGREES)
    return {"rows": rows, "proposal": proposal, "deals": ids, "plan_total": plan_total["whole"] / 100}


# ================================================================== agent 4: win and loss review
def month_of(text, today: str) -> str:
    raw = str(text).strip().upper()
    body = raw[4:] if raw.startswith("WLR-") else raw
    body = body.replace(" ", "-").replace("_", "-")
    t = date.fromisoformat(today)
    if body in ("LAST-MONTH", "LAST", "-", ""):
        prev = date(t.year, t.month, 1) - timedelta(days=1)
        return f"{prev.year}-{prev.month:02d}"
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", body) or not 1 <= int(body[:4]) <= 9998:
        raise HTTPException(404, f"No month {raw}. A review names a month as the year, a hyphen and the month's two "
                                 "digits, for example 2026-03. Nothing was read or saved.")
    return body


def review_case(d: dict, ident, today: str) -> dict:
    month = month_of(ident, today)
    first, last = statement_month_bounds(month)
    if last >= today:
        raise HTTPException(409, f"A review is prepared for a month that has ended; {month_words(month)} has not. Nothing "
                                 "was read or saved.")
    return {"id": f"WLR-{month}", "month": month, "month_written_out": month_words(month), "first_day": long_date(first),
            "last_day": long_date(last)}


def win_loss(d: dict, case: dict, today: str) -> dict:
    rows = []
    first, last = statement_month_bounds(case["month"])
    deals = sorted((o for o in d.get("sl_opportunities", {}).values()
                    if o["state"] in ("closed won", "closed lost") and first <= o["close_date"] <= last),
                   key=lambda o: (o["close_date"], o["id"]))
    won = [o for o in deals if o["state"] == "closed won"]
    lost = [o for o in deals if o["state"] == "closed lost"]
    if deals:
        rows.append(measure("Closed deals", "WL-1", "given",
                            f"{plural(len(deals), 'deal')} closed in {case['month_written_out']}: {len(won)} won, "
                            f"{money_c(sum(c(o['amount']) for o in won))}; {len(lost)} lost, "
                            f"{money_c(sum(c(o['amount']) for o in lost))}.", "the opportunities"))
    else:
        rows.append(measure("Closed deals", "WL-1", "nothing found", f"No deal closed in {case['month_written_out']}.",
                            "the opportunities"))
    groups: dict = {}
    for o in deals:
        if o.get("close_reason"):
            groups.setdefault(("Won" if o["state"] == "closed won" else "Lost", o["close_reason"]["reason"]), []).append(o)
    order = sorted(groups, key=lambda k: (k[0] != "Won", k[1]))
    for outcome, why in order:
        mine = groups[(outcome, why)]
        rows.append(measure(f"{outcome}, {why}", "WL-2, WL-3", "given",
                            "; ".join(f"{o['id']}, {acc_named(d, o['account_id'])}, {money(o['amount'])}, closed "
                                      f"{long_date(o['close_date'])}, owner {named(d, o['owner_id'])}"
                                      + (f", against {o['close_reason']['competitor']}" if o["close_reason"].get("competitor") else "")
                                      for o in mine) + f"; {plural(len(mine), 'deal')}, {money_c(sum(c(o['amount']) for o in mine))}.",
                            "the opportunities"))
    blank = [o for o in deals if not o.get("close_reason")]
    rows.append(measure("No reason recorded", "WL-4", "not met" if blank else "nothing found",
                        ("; ".join(f"{o['id']}, {acc_named(d, o['account_id'])}, {o['state']} on {long_date(o['close_date'])}, "
                                   f"owner {named(d, o['owner_id'])}, holds no reason" for o in blank) + ".") if blank else
                        f"Every deal closed in {case['month_written_out']} holds a reason.", "the opportunities"))
    timed = [(o, days_between(o["close_date"], o["close_reason"]["recorded_on"])) for o in deals if o.get("close_reason")]
    late = [(o, n) for o, n in timed if n > LATE_REASON_DAYS]
    edge = [(o, n) for o, n in timed if n == LATE_REASON_DAYS]
    if late:
        rows.append(measure("Reasons recorded late", "WL-5", "control point",
                            cap("; ".join(f"the reason of {o['id']}, closed on {long_date(o['close_date'])}, was recorded on "
                                      f"{long_date(o['close_reason']['recorded_on'])} by {named(d, o['close_reason']['recorded_by'])}, "
                                      f"{n} days after the close" for o, n in late)) + f". {NAMES}", "the opportunities"))
    else:
        rows.append(measure("Reasons recorded late", "WL-5", "nothing found",
                            "No reason was recorded more than 30 days after its deal's close"
                            + ("; " + "; ".join(f"the reason of {o['id']} was recorded {n} days after, exactly 30, which is "
                                                "not late" for o, n in edge) if edge else "") + ".", "the opportunities"))
    back = [o for o in deals if o.get("reopened_on")]
    if back:
        rows.append(measure("Deals reopened", "WL-6", "rules silent",
                            "; ".join(f"{o['id']}, {o['state']} on {long_date(o['close_date'])}, was reopened on "
                                      f"{long_date(o['reopened_on'])}" for o in back)
                            + ". The rules hold nothing on whether a deal reopened since counts in the review.",
                            "the opportunities"))
    else:
        rows.append(measure("Deals reopened", "WL-6", "nothing found",
                            f"No deal closed in {case['month_written_out']} was reopened since.", "the opportunities"))
    proposal = proposal_of(rows, [(("rules silent",), WL_SILENT), (("control point",), WL_CONTROL), (("not met",), WL_BACK)],
                           WL_DONE)
    return {"rows": rows, "proposal": proposal, "deals": [o["id"] for o in deals],
            "groups": [f"{a}, {b}" for a, b in order]}


# ================================================================== agent 5: territory coverage check
def coverage(d: dict, t: dict, today: str) -> dict:
    rows = []
    accs = sorted((a for a in d.get("sl_accounts", {}).values() if a.get("territory_id") == t["id"]), key=lambda a: a["id"])
    acts = list(d.get("sl_activities", {}).values())
    opps = d.get("sl_opportunities", {})
    for a in accs:
        label = f"{a['id']}, {a['name']}"
        mine = sorted((x for x in acts if x["dated"] <= today and (x.get("account_id") == a["id"] or
                       (opps.get(x.get("opportunity_id") or "") or {}).get("account_id") == a["id"])), key=lambda x: (x["dated"], x["id"]))
        last = mine[-1] if mine else None
        days = days_between(last["dated"], today) if last else None
        act = (f"last activity {last['id']}, a {last['kind']}, on {long_date(last['dated'])}, {plural(days, 'day')} since"
               if last else "no activity held")
        owner = f"owner {named(d, a['owner_id'])}" if a.get("owner_id") else "no owner"
        selfs = [h for h in a.get("owner_history", []) if h["changed_by"] == h["to"] and 0 <= days_between(h["changed_on"], today) <= NO_ACTIVITY_DAYS]
        if a.get("partner_id") and not a.get("owner_id"):
            p = (d.get("sl_partners", {}).get(a["partner_id"]) or {}).get("name", a["partner_id"])
            rows.append(measure(label, "TC-5", "rules silent",
                                f"No employee owns it; it is looked after by the partner {p} ({a['partner_id']}); {act}. The "
                                "rules hold nothing on the coverage of an account a partner looks after.", "the account"))
        elif selfs:
            h = selfs[-1]
            rows.append(measure(label, "TC-4", "control point",
                                f"{cap(owner)}; {act}. On {long_date(h['changed_on'])} {named(d, h['changed_by'])} assigned "
                                f"the account to themselves, from {named(d, h['from'])}. {NAMES}",
                                "the account's owner history"))
        elif not a.get("owner_id"):
            rows.append(measure(label, "TC-2", "no owner", f"No owner; {act}.", "the account"))
        elif days is None or days > NO_ACTIVITY_DAYS:
            rows.append(measure(label, "TC-3", "no activity",
                                f"{cap(owner)}; {act}" + (", more than 90." if last else ".") , "the activities"))
        else:
            rows.append(measure(label, "TC-6", "covered",
                                f"{cap(owner)}; {act}" + (", exactly 90, which is covered." if days == NO_ACTIVITY_DAYS else "."),
                                "the account and the activities"))
    if not accs:
        rows.append(measure("Accounts", "TC-1", "covered", f"The territory {t['name']} holds no account.", "the accounts"))
    proposal = proposal_of(rows, [(("rules silent",), TC_SILENT), (("control point",), TC_CONTROL),
                                  (("no owner", "no activity"), TC_ACT)], TC_COVERED)
    return {"rows": rows, "proposal": proposal, "accounts": [a["id"] for a in accs]}


# ================================================================== agent 6: reference customer check
def reference_check(d: dict, r: dict, today: str) -> dict:
    rows = []
    ref = d.get("sl_references", {}).get(r["reference_id"]) or {}
    cons = ref.get("consent") or {}
    on = r["requested_on"]
    rows.append(measure("Reference", "RU-1", "given",
                        f"{ref.get('id')}, {acc_named(d, ref.get('account_id'))}, contact {ref.get('contact')}; asked for a "
                        f"{r['kind']} for {r['for_prospect']} by {named(d, r['requested_by'])} on {long_date(on)}.",
                        "the request and the reference"))
    span = f"Consent given on {long_date(cons['given_on'])}, ending on {long_date(cons['ends_on'])}"
    if not cons.get("kinds"):
        rows.append(measure("Consent", "RU-2, RU-5", "rules silent",
                            f"{span}; it names no kind of use: \"{cons.get('note')}\" The rules hold nothing on what it covers.",
                            "the consent record"))
    else:
        ended = cons["ends_on"] < on
        covers = r["kind"] in cons["kinds"]
        rows.append(measure("Consent", "RU-2", "met" if covers and not ended else "not met",
                            f"{span}, for {join(cons['kinds'])}; "
                            + ("it ended before the request's date." if ended else
                               (f"in force on {long_date(on)} and covering a {r['kind']}." if covers else
                                f"it does not name a {r['kind']}.")), "the consent record"))
    start = (date.fromisoformat(on) - timedelta(days=USE_WINDOW)).isoformat()
    uses = sorted(ref.get("uses", []), key=lambda u: u["used_on"])
    inside = [u for u in uses if start <= u["used_on"] < on]
    outside = [u for u in uses if u["used_on"] < start]
    text = (f"{plural(len(inside), 'use')} in the 90 days up to {long_date(on)}"
            + (": " + "; ".join(f"a {u['kind']} on {long_date(u['used_on'])}"
                                + (", exactly 90 days before, which counts" if days_between(u["used_on"], on) == USE_WINDOW else "")
                                for u in inside) if inside else "")
            + (f"; not counted, {join(long_date(u['used_on']) for u in outside)}, more than 90 days before" if outside else ""))
    over = len(inside) >= USES_ALLOWED
    rows.append(measure("Recent use", "RU-3", "overused" if over else "within",
                        text + (f"; with {USES_ALLOWED} uses already held, this request is overused." if over else
                                "; fewer than two, within."), "the reference's uses"))
    mine = cons.get("recorded_by") == r["requested_by"]
    rows.append(measure("Consent recorded by", "RU-4", "control point" if mine else "met",
                        f"The consent was recorded by {named(d, cons.get('recorded_by'))}"
                        + (f", who now asks for the reference. {NAMES}" if mine else
                           f"; the request is by {named(d, r['requested_by'])}, another person."), "the consent record"))
    proposal = proposal_of(rows, [(("rules silent",), RU_SILENT), (("control point",), RU_CONTROL), (("not met",), RU_BACK),
                                  (("overused",), RU_OVER)], RU_ASK)
    return {"rows": rows, "proposal": proposal, "uses_in_window": len(inside)}


# ------------------------------------------------------------------ registration
def register(app, ctx: Ctx) -> None:
    case_operations(
        app, ctx, base="/accounts", param="account_id", example="ACC-1601", what="account plan",
        find=lambda data, ident, t: one(data, "sl_accounts", "account", ident),
        check=account_plan, drafts=("plan_drafts", "account_plans"), name="AccountPlan", name_field="section",
        name_help="The section the row is about: Account, Contacts, Orders, Support cases, Case closures, Open opportunities.",
        marks=AN_MARKS, proposals=AN_PROPOSALS, ops=("get_account_plan", "list_account_plans", "save_account_plan"),
        read_path="plan", drafts_path="plans",
        read_help="Read one account whole for its account plan, in one call: the account with its owner; under "
                  "added_by_the_company rule_measures, one row each for the account (AN-1), the contacts (AN-2, a decision "
                  "maker needed), the orders booked in the 12 months up to the company's date with their total (AN-3; an "
                  "order with no amount, rules silent, AN-4), the support cases open (AN-5, two or more for review), the "
                  "cases closed by the account's own owner (AN-6, a control point) and the open opportunities in order of "
                  "close date (AN-7); then proposal_the_rules_give.",
        save_help="Save the account plan of one account for the sales director: one row for each measure the read gives, "
                  "then the proposal. It contacts no customer and changes no record.",
        decider="The account's owner keeps the plan, and the sales director agrees it.")

    case_operations(
        app, ctx, base="/quotes", param="quote_id", example="QUO-1841", what="quote's discount approval",
        find=quote_for_discount, check=discount_approval,
        drafts=("discount_drafts", "discount_approval_checks"), name="DiscountApprovalCheck", name_field="check",
        name_help="The check the row is about: Discount, Approver named, Independence, Rebate.",
        marks=DQ_MARKS, proposals=DQ_PROPOSALS,
        ops=("get_discount_approval_check", "list_discount_approval_checks", "save_discount_approval_check"),
        read_path="discount-approval", drafts_path="discount-approval-checks",
        read_help="Read one quote's discount against the approval matrix, in one call: the quote with its preparer, the "
                  "approver named, its lines and any rebate; under added_by_the_company rule_measures, one row each for the "
                  "discount (DQ-1, DQ-2: up to and including 5.0% no approval, to 10.0% the deal desk manager, to 20.0% the "
                  "sales director, above the managing director), the approver named (DQ-3), the independence (DQ-4, an "
                  "approver who prepared the quote or owns the deal is a control point) and any rebate (DQ-5, rules "
                  "silent); then proposal_the_rules_give. A quote whose document sent, or whose line at no charge, gives a "
                  "second discount that needs another approver is refused with 409 and a sentence that gives both: "
                  "get_quote_check reads it.",
        save_help="Save the discount approval check of one quote for the deal desk manager: one row for each measure the "
                  "read gives, then the proposal. It asks no one to approve and approves nothing.",
        decider="The deal desk manager decides, and the approver the matrix names approves the discount.")

    case_operations(
        app, ctx, base="/commission-statements", param="statement_id", example="CMS-2501", what="commission statement",
        find=lambda data, ident, t: one(data, "sl_commission_statements", "commission statement", ident),
        check=commission_check, drafts=("check_drafts", "commission_statement_checks"), name="CommissionStatementCheck",
        name_field="line_or_check", name_help="The line or check the row is about: OPP-0000, the account, for each deal, "
                                              "then Total and Prepared by.",
        marks=CM_MARKS, proposals=CM_PROPOSALS,
        ops=("get_commission_statement_check", "list_commission_statement_checks", "save_commission_statement_check"),
        read_path="check", drafts_path="checks",
        context=lambda data, rec: {"plan": data.get("sl_commission_plans", {}).get(rec["plan_id"])},
        read_help="Read one commission statement whole against the commission plan, in one call: the statement with its "
                  "payee, month, lines, total, who prepared and last changed it, and the plan; under added_by_the_company "
                  "rule_measures, one row for each deal on the statement or closed won by the payee in the month, in order "
                  "of close date (CMN-3: 4.0% below USD 50,000.00, 5.0% at or above, a different figure differs; CMN-4 a "
                  "deal not on the statement is missing; CMN-7 a split deal, rules silent), then the total (CMN-5) and who "
                  "prepared it (CMN-6, the payee a control point); then proposal_the_rules_give.",
        save_help="Save the check of one commission statement for the sales director: one row for each measure the read "
                  "gives, then the proposal. It pays nothing and changes no statement.",
        decider="The sales director decides, and the sales coordinator corrects a statement.")

    case_operations(
        app, ctx, base="/win-loss", param="review_id", example="WLR-2026-01", what="win and loss review",
        find=review_case, check=win_loss, drafts=("review_drafts", "win_loss_reviews"), name="WinLossReview",
        name_field="group_or_check", name_help="The group or check the row is about: Closed deals, then Won, <reason> and "
                                               "Lost, <reason> for each group, then No reason recorded, Reasons recorded "
                                               "late, Deals reopened.",
        marks=WL_MARKS, proposals=WL_PROPOSALS, ops=("get_win_loss_review", "list_win_loss_reviews", "save_win_loss_review"),
        read_path="review", drafts_path="reviews", holder=holder_in("sl_win_loss_reviews"),
        read_help="Read the deals closed in one month that has ended, in one call, as the review WLR-<month> (for "
                  "example WLR-2026-01; the month alone, 2026-01, is read the same, and last-month is the month before the "
                  "company's date); under added_by_the_company the deals and the groups, and rule_measures: the closed "
                  "deals (WL-1), one row for each group of outcome and reason, won first (WL-2, WL-3), then the deals with "
                  "no reason (WL-4, not met), the reasons recorded more than 30 days after the close (WL-5, a control "
                  "point; exactly 30 is not) and the deals reopened since (WL-6, rules silent); then "
                  "proposal_the_rules_give. A month that has not ended is refused with 409.",
        save_help="Save the win and loss review of one month for the sales director, as WLR-<month>: one row for each "
                  "measure the read gives, then the proposal. It changes no deal and no reason.",
        decider="The sales director decides, and each owner records a missing reason.")

    case_operations(
        app, ctx, base="/territories", param="territory_id", example="TER-2601", what="territory",
        find=lambda data, ident, t: one(data, "sl_territories", "territory", ident), check=coverage,
        drafts=("coverage_drafts", "territory_coverage_checks"), name="TerritoryCoverageCheck", name_field="account",
        name_help="The account the row is about, as the read names it: ACC-0000, the name.",
        marks=TC_MARKS, proposals=TC_PROPOSALS,
        ops=("get_territory_coverage", "list_territory_coverage_checks", "save_territory_coverage_check"),
        read_path="coverage", drafts_path="coverage-checks",
        read_help="Read one territory's accounts against their owners and activities, in one call: the territory; under "
                  "added_by_the_company the accounts and rule_measures, one row for each account in order of its id: no "
                  "owner (TC-2), no activity in the 90 days up to the company's date (TC-3, exactly 90 is covered), assigned "
                  "by its owner to themselves in the 90 days (TC-4, a control point), looked after by a partner (TC-5, rules "
                  "silent), or covered (TC-6); then proposal_the_rules_give.",
        save_help="Save the coverage check of one territory for the sales director: one row for each measure the read "
                  "gives, then the proposal. It assigns no account and contacts no one.",
        decider="The sales director decides who takes an account.")

    case_operations(
        app, ctx, base="/reference-requests", param="request_id", example="RRQ-2701", what="reference request",
        find=lambda data, ident, t: one(data, "sl_reference_requests", "reference request", ident), check=reference_check,
        drafts=("check_drafts", "reference_checks"), name="ReferenceCheck", name_field="check",
        name_help="The check the row is about: Reference, Consent, Recent use, Consent recorded by.",
        marks=RU_MARKS, proposals=RU_PROPOSALS,
        ops=("get_reference_check", "list_reference_checks", "save_reference_check"),
        read_path="check", drafts_path="checks",
        context=lambda data, rec: {"reference": data.get("sl_references", {}).get(rec["reference_id"])},
        read_help="Read one reference request whole, in one call: the request, the reference customer with its consent and "
                  "its uses; under added_by_the_company rule_measures, one row each for the reference (RU-1), the consent "
                  "(RU-2: in force and naming the kind; RU-5 naming no kind, rules silent), the recent use (RU-3: two uses "
                  "already in the 90 days make it overused, a use exactly 90 days before counts) and who recorded the "
                  "consent (RU-4, the requester a control point); then proposal_the_rules_give.",
        save_help="Save the check of one reference request for the sales operations manager: one row for each measure the "
                  "read gives, then the proposal. It asks no customer and arranges nothing.",
        decider="The sales operations manager decides whether the reference is asked.")
