"""Hydrocarbons, part 2: the check of a joint interest billing against the operating agreement and the approved budgets, the
billing rules JV-1 to JV-4 (Joint Venture Billing Check).

For a billing received from the operator of the Harl North venture the system reads each line's category against the
agreement and its amount against what is left of its approved budget, works out the overhead at the agreed rate and the
company's share of the whole, and gives every difference in dollars. The check pays, accepts and disputes nothing.
decide_billing records the decision on it: an approved billing's lines use up their budgets for every other billing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field

from ..common import ForgivingModel, reg
from ..seed_common import long_date, usd
from .decisions import (OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal, refuse_open_rows,
                        saved_draft, signed, still_true)
from .shared import Check, join, measure, plural, register_check, who

SILENT = "for the joint venture accountant, the operating agreement is silent"
QUERY = "for the joint venture accountant, charges to query with the operator"
CLEAR = "for the joint venture accountant, nothing to query"
MARKS = ("met", "query", "not met", "rules silent")
LINE_RULES = "JV-1, JV-2"
NOTHING = "Nothing was approved, queried or paid."


def cents(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def approved_billings(d: dict, before: int | None = None) -> list[dict]:
    """The approved billings in the order they were approved, or those approved before the one with this number."""
    held = [x for x in d["hc_billings"].values() if x.get("decision", {}).get("decision") == "approved"]
    held.sort(key=lambda x: x["decision"]["approval_number"])
    return held if before is None else [x for x in held if x["decision"]["approval_number"] < before]


def approved_on(billings: list[dict], afe: str) -> list[tuple[str, Decimal]]:
    """What the approved billings charge to one budget: each billing's id and its gross amount."""
    out = [(x["id"], sum((cents(ln["gross"]) for ln in x["lines"] if ln["afe"] == afe), Decimal("0"))) for x in billings]
    return [(bid, gross) for bid, gross in out if gross]


def build(d: dict, b: dict, today: str) -> dict:
    ms, ag = [], d["hc_agreement"]
    # An approved billing is read as it stood when it was approved: the billings approved after it do not count.
    others = approved_billings(d, b.get("decision", {}).get("approval_number"))
    charged_to = {k: approved_on(others, k) for k in d["hc_budgets"]}
    used = {k: Decimal(str(v["billed_before"])) + sum(g for _, g in charged_to[k]) for k, v in d["hc_budgets"].items()}
    direct = Decimal("0")
    for ln in b["lines"]:
        item = f"{ln['line']} {ln['description']}"
        gross = cents(ln["gross"])
        if ln["category"] in ag["not_chargeable"]:
            ms.append(measure(item, "JV-1", "query", f"{usd(gross)} charged as {ln['category']}, which the operating agreement "
                              "makes not chargeable to the venture.", ln["line"]))
            continue
        if ln["category"] not in ag["chargeable"]:
            ms.append(measure(item, "JV-1", "rules silent", f"{usd(gross)} charged as {ln['category']}, a category the "
                              f"operating agreement does not name ({join(ag['chargeable'])} are chargeable; "
                              f"{join(ag['not_chargeable'])} are not): whether it is chargeable cannot be told.", ln["line"]))
            continue
        direct += gross
        afe = d["hc_budgets"][ln["afe"]]
        left = cents(afe["approved_gross"]) - used[ln["afe"]]
        used[ln["afe"]] += gross
        base = (f"{usd(gross)}, {ln['category']}, against {afe['id']} {afe['title']}: approved {usd(afe['approved_gross'])}, "
                f"{usd(left)} left before this line")
        if charged_to[ln["afe"]]:
            base += " (" + join(f"{usd(g)} was approved on {bid}" for bid, g in charged_to[ln["afe"]]) + ")"
        if gross > left:
            ms.append(measure(item, "JV-2", "query", f"{base}; the line is {usd(gross - left)} over what is left.", afe["id"]))
        else:
            exact = "; the line is exactly what is left, which fits" if gross == left else "; it fits"
            ms.append(measure(item, LINE_RULES, "met", f"{base}{exact}. The category is chargeable.", afe["id"]))
    overhead = (direct * ag["overhead_percent"] / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    charged = cents(b["overhead_gross"])
    if charged == overhead:
        ms.append(measure("Overhead", "JV-3", "met", f"{usd(charged)} charged: {ag['overhead_percent']}% of the chargeable "
                          f"direct costs of {usd(direct)}.", b["id"]))
    else:
        ms.append(measure("Overhead", "JV-3", "not met", f"{usd(charged)} charged; {ag['overhead_percent']}% of the chargeable "
                          f"direct costs of {usd(direct)} is {usd(overhead)}, a difference of {usd(charged - overhead)}.",
                          b["id"]))
    gross_all = sum(cents(x["gross"]) for x in b["lines"]) + charged
    share = (gross_all * ag["our_share_percent"] / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    billed = cents(b["billed_to_varrowby"])
    sentence = (f"{usd(billed)} billed to Varrowby Energy; {ag['our_share_percent']}% of the gross charges and overhead of "
                f"{usd(gross_all)} is {usd(share)}")
    if billed == share:
        ms.append(measure("Varrowby Energy's share", "JV-4", "met", sentence + ".", b["id"]))
    else:
        ms.append(measure("Varrowby Energy's share", "JV-4", "not met", f"{sentence}, a difference of {usd(billed - share)}.",
                          b["id"]))
    headline = (f"{b['id']}: joint interest billing of the {b['venture']} for {b['period']}, from the operator "
                f"{b['operator']}, received {long_date(b['received_on'])}; {plural(len(b['lines']), 'line')}; {usd(billed)} billed to "
                f"Varrowby Energy.{decided_words(d, b)}")
    return {"headline": headline, "rule_measures": ms}


def decided_words(d: dict, b: dict) -> str:
    x = b.get("decision")
    if not x:
        return ""
    what = "queried with the operator" if x["decision"] == "queried" else "approved for payment"
    return f" It was {what} by {who(d, x['by'])} on {long_date(x['on'])}."


CHECK = Check(
    name="billing check", op="billing_check", records="hc_billings", path="/billings/{billing_id}/check",
    id_param="billing_id", id_example="JIB-5101", kind="joint interest billing", system_words="hydrocarbons system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (QUERY, ("query", "not met"))), default=CLEAR,
    unchanged="The billing is unchanged: nothing was paid, accepted or disputed.", build=build,
    case_description=("each line's category against the operating agreement and its amount against what is left of its "
                      "approved budget; the overhead at the agreed rate; and Varrowby Energy's share of the whole, each "
                      "difference in dollars"),
    who="the joint venture accountant", rules_words="the billing rules JV-1 to JV-4")


class BillingDecision(ForgivingModel):
    decision: Literal["approve", "query"] = Field(..., description="approve or query.")
    decided_by: PersonId = Field(..., description="The id of the joint venture accountant or the finance manager who decides, for "
                                                  "example PER-3101.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved billing check the decision rests on.")
    note: OptionalText = Field(None, description="Words to keep with the decision, for example what the operator is asked. May be "
                                                 "left out.")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/billings/{billing_id}", "get_billing", "Get one joint interest billing as held",
         "Read one joint interest billing as held: id, venture, operator, period, the date it was received, each line with "
         "its description, category, approved budget (AFE) and gross amount, the overhead charged and the amount billed to "
         "Varrowby Energy, and, once it is decided, the decision with who made it and when. An id the system does not hold "
         "answers 404. It reads only.")
    def get_billing(billing_id: str = Path(..., description="The billing's id, for example JIB-5101.")):
        b = st.data["hc_billings"].get(billing_id.strip().upper())
        if b is None:
            raise HTTPException(404, f"No joint interest billing with id {billing_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in b.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/budgets", "list_budgets", "List the approved budgets of the Harl North venture",
         "List the approved budgets (AFE) with their approved gross amount and what was billed against each before the "
         "billings held, with the operating agreement's chargeable categories and overhead rate. A budget that approved billings "
         "are charged to also gives the gross amount of each and what is left after them. It reads only.")
    def list_budgets():
        approved, items = approved_billings(st.data), []
        for afe in st.data["hc_budgets"].values():
            charged = approved_on(approved, afe["id"])
            left = cents(afe["approved_gross"]) - cents(afe["billed_before"]) - sum(g for _, g in charged)
            items.append({**afe, **({"approved_billings": [{"billing": bid, "gross": float(g)} for bid, g in charged],
                                     "left": float(left)} if charged else {})})
        return {"count": len(items), "items": items, "agreement": st.data["hc_agreement"]}

    @reg(app, "post", "/billings/{billing_id}/decision", "decide_billing",
         "Approve a joint interest billing or query it with the operator (change)",
         "Record the decision on one joint interest billing. Approve records the amount billed to Varrowby Energy as approved for "
         "payment and uses up the budget of each line for every other billing; it pays nothing. Query records the rows in question, "
         "taken from the check; it sends nothing to the operator. The rules are JV-1 to JV-4, AR-1 to AR-3 and AR-13. Refused with "
         "409, and nothing changed, when a decision is already recorded on the billing; the person is not held or holds neither the "
         "authority of the joint venture accountant nor that of the finance manager; to approve, the amount billed is over the "
         "person's limit (USD 150,000 for the accountant, exactly that included); no billing check is saved with that version; the "
         "saved check proposes something else than the rules give when read again; to approve, any row of the check is query, not "
         "met or rules silent; or, to query, every row is met. An id the system does not hold answers 404. A blank name, a version "
         "that is not a whole number from 1, or another word than approve or query answers 422.")
    def decide_billing(body: BillingDecision,
                       billing_id: str = Path(..., description="The billing's id, for example JIB-5101.")):
        d, today = st.data, st.settings.energy_today.isoformat()
        with st.lock:
            b = held_or_404(d, "hc_billings", billing_id, "joint interest billing", "hydrocarbons system")
            once(d, b, "decision", NOTHING)
            approve = body.decision == "approve"
            holder_for(d, body.decided_by, ("joint venture accountant", "finance manager"), NOTHING,
                       amount=b["billed_to_varrowby"] if approve else None)
            draft = saved_draft(b, CHECK, body.draft_version, NOTHING)
            measures = still_true(d, CHECK, b, draft, today, NOTHING)
            more = {"draft_version": draft["version"], **({"note": body.note} if body.note else {})}
            if approve:
                refuse_open_rows(b["id"], measures, ("met",), NOTHING, also="AR-13")
                b["decision"] = signed("approved", body.decided_by, today, **more, approved_usd=b["billed_to_varrowby"],
                                       approval_number=len(approved_billings(d)) + 1)
                st.save()
                return applied("billing_id", b["id"], "billing", b, f"{b['id']} is approved for payment, "
                               f"{usd(b['billed_to_varrowby'])}. Its lines use up their budgets for every other billing. Nothing "
                               "was paid.")
            rows = [{k: m[k] for k in ("item", "rule", "standing", "sentence")} for m in measures if m["standing"] != "met"]
            if not rows:
                raise refusal(f"Every row of the check of {b['id']} is met, so there is nothing to query with the operator.",
                              "AR-13", NOTHING)
            b["decision"] = signed("queried", body.decided_by, today, **more, rows=rows)
            st.save()
            return applied("billing_id", b["id"], "billing", b, f"{b['id']} is recorded as queried on {plural(len(rows), 'row')}: "
                           f"{join(r['item'] for r in rows)}. Nothing was paid, and nothing was sent to the operator.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
