"""Hydrocarbons: hydrocarbon accounting for the Tolland Deep field and the company's joint ventures.

It holds the partners of the Tolland Deep joint venture, the monthly production allocations with the fiscal meter, the well
tests and the allocation statement, the joint interest billings of the non-operated Harl North venture with its operating
agreement and approved budgets, the monthly flaring, venting and fuel gas records, and the cargo nominations with the
partners' entitlements, the lifting schedule and the vessels. Each check registers its operations on this app from a part
of its own. Four decisions are changes made in the name of a member of the shore staff: on a nomination, a billing, a well
test and a month's production return. Nothing here closes a month or pays a billing.
"""

from __future__ import annotations

import importlib

from fastapi import HTTPException, Path

from ..common import Ctx, listing, make_subapp, reg
from .decisions import register_authority_rules

KEY = "hydrocarbons"
TITLE = "Hydrocarbons"
LINE = ("Hydrocarbon accounting: production allocation to wells and partners, joint interest billing, flaring, venting and "
        "fuel records, and cargo nominations with entitlement and the lifting schedule.")
PARTS = ["hydrocarbons_allocation", "hydrocarbons_billing", "hydrocarbons_emissions", "hydrocarbons_liftings",
         "hydrocarbons_variance", "hydrocarbons_deferment", "hydrocarbons_validation",
         "hydrocarbons_interventions", "hydrocarbons_returns",
         "hydrocarbons_meters"]
# The rule sets get_hydrocarbon_rules reads, each by its name and the ids of its rules.
RULE_SETS = {"allocation": "HA-1 to HA-4", "billing": "JV-1 to JV-4", "return": "ER-1 to ER-5", "lifting": "LN-1 to LN-5",
             "variance": "DPV-1 to DPV-4", "deferment": "PDR-1 to PDR-4",
             "validation": "WTV-1 to WTV-5", "candidate": "WIR-1 to WIR-4",
             "licence": "FPR-1 to FPR-4", "meter": "FMV-1 to FMV-5"}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The hydrocarbons system of the simulated oil and gas company. It holds the Tolland Deep joint venture's partners and "
        "their equity, the closed monthly allocations (the fiscal export meter's total, each well's test rate and producing "
        "days, and the allocation statement to wells and partners) with the allocation rules HA-1 to HA-4, the joint "
        "interest billings received from the operator of the Harl North venture with the operating agreement, the approved "
        "budgets and the billing rules JV-1 to JV-4, the monthly flare meter readings, vent events and fuel gas totals with "
        "the return rules ER-1 to ER-5, and the cargo nominations with the entitlements, the lifting schedule, the vessels "
        "and the lifting rules LN-1 to LN-5, and the well tests and daily production reports of the Tolland Alpha wells with "
        "the variance rules DPV-1 to DPV-4 and the well test validation rules WTV-1 to WTV-5, the past well interventions and the "
        "monthly intervention candidate screens with the candidate rules WIR-1 to WIR-4, the field licences and the "
        "monthly production returns with the production return rules FPR-1 to FPR-4, the fiscal meter reviews with "
        "their provings and calibrations and the meter verification rules FMV-1 to FMV-5, and the production loss records of each closed month with their cause codes and "
        "the deferment rules PDR-1 to PDR-4. The saves are drafts. Four operations are changes, each a decision made in the name "
        "of a person who holds the authority for it, under the decision rules AR-1 to AR-3 and AR-11 to AR-14: "
        "decide_nomination, decide_billing, decide_well_test and file_production_return. An accepted nomination is held as a "
        "cargo (CGO-). Nothing here closes a month, pays a billing or accepts a deferment figure."))
    st = ctx.store

    @reg(app, "get", "/partners", "list_partners", "List the partners of the Tolland Deep joint venture",
         "List the partners of the Tolland Deep joint venture with their equity in percent. It reads only.")
    def list_partners():
        return listing(list(st.data["hc_partners"].values()))

    names = ", ".join(list(RULE_SETS)[:-1]) + " or " + list(RULE_SETS)[-1]

    @reg(app, "get", "/rules/{rule_set}", "get_hydrocarbon_rules", "Get one set of hydrocarbon accounting rules",
         "Read one set of rules, each rule with its id, title and words: " +
         ", ".join(f"{k} ({v})" for k, v in RULE_SETS.items()) + ". It judges no record. A set the system does not hold "
         "answers 404.")
    def get_hydrocarbon_rules(rule_set: str = Path(..., description=f"The name of the rule set: {names}.")):
        held = st.data.get(f"hc_{rule_set.strip().lower()}_rules") if rule_set.strip().lower() in RULE_SETS else None
        if held is None:
            raise HTTPException(404, f"No rule set named {rule_set}. Use {names}.")
        return listing(list(held.values()))

    register_authority_rules(app, st, KEY)
    for name in PARTS:
        importlib.import_module(f"{__package__}.{name}").register(app, ctx)
    return app
