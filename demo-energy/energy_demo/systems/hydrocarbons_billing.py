"""Hydrocarbons, part 2: the check of a joint interest billing against the operating agreement and the approved budgets, the
billing rules JV-1 to JV-4 (Joint Venture Billing Check).

For a billing received from the operator of the Harl North venture the system reads each line's category against the
agreement and its amount against what is left of its approved budget, works out the overhead at the agreed rate and the
company's share of the whole, and gives every difference in dollars. It pays, accepts and disputes nothing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import long_date, usd
from .shared import Check, join, measure, register_check

SILENT = "for the joint venture accountant, the operating agreement is silent"
QUERY = "for the joint venture accountant, charges to query with the operator"
CLEAR = "for the joint venture accountant, nothing to query"
MARKS = ("met", "query", "not met", "rules silent")
LINE_RULES = "JV-1, JV-2"


def cents(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def build(d: dict, b: dict, today: str) -> dict:
    ms, ag = [], d["hc_agreement"]
    used = {k: Decimal(str(v["billed_before"])) for k, v in d["hc_budgets"].items()}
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
                f"{b['operator']}, received {long_date(b['received_on'])}; {len(b['lines'])} lines; {usd(billed)} billed to "
                "Varrowby Energy.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="billing check", op="billing_check", records="hc_billings", path="/billings/{billing_id}/check",
    id_param="billing_id", id_example="JIB-5101", kind="joint interest billing", system_words="hydrocarbons system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (QUERY, ("query", "not met"))), default=CLEAR,
    unchanged="The billing is unchanged: nothing was paid, accepted or disputed.", build=build,
    case_description=("each line's category against the operating agreement and its amount against what is left of its "
                      "approved budget; the overhead at the agreed rate; and Varrowby Energy's share of the whole, each "
                      "difference in dollars"),
    who="the joint venture accountant", rules_words="the billing rules JV-1 to JV-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/billings/{billing_id}", "get_billing", "Get one joint interest billing as held",
         "Read one joint interest billing as held: id, venture, operator, period, the date it was received, each line with "
         "its description, category, approved budget (AFE) and gross amount, the overhead charged and the amount billed to "
         "Varrowby Energy. An id the system does not hold answers 404. It reads only.")
    def get_billing(billing_id: str = Path(..., description="The billing's id, for example JIB-5101.")):
        b = st.data["hc_billings"].get(billing_id.strip().upper())
        if b is None:
            raise HTTPException(404, f"No joint interest billing with id {billing_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in b.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/budgets", "list_budgets", "List the approved budgets of the Harl North venture",
         "List the approved budgets (AFE) with their approved gross amount and what was billed against each before the "
         "billings held, with the operating agreement's chargeable categories and overhead rate. It reads only.")
    def list_budgets():
        return {"count": len(st.data["hc_budgets"]), "items": list(st.data["hc_budgets"].values()),
                "agreement": st.data["hc_agreement"]}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
