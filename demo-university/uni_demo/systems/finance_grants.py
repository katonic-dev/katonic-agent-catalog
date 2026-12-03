"""Finance, the grants part: the funders' terms with the grant rules GB-1 to GB-6, and the research grants with their
approved budgets and the transactions charged to them. One read measures every rule for one grant. Nothing here moves,
charges or refuses a cost.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_grants import EXCLUDED, HEADINGS, TOLERANCE
from ..seed_records import staff_of
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("within budget", "within tolerance", "over budget", "allowed", "not allowed", "cannot tell", "rules silent")
PROPOSALS = ("for the research finance officer, the funder's terms do not cover it",
             "for the research finance officer, a cost the terms do not allow",
             "for the research finance officer, a heading over budget",
             "for the research finance officer, transactions to complete",
             "for the research finance officer, within the tolerance",
             "for the research finance officer, within budget")
DRAFTS = {"check_drafts": "grant_budget_checks"}
HEADING_RULE = {"staff": "GB-1", "equipment": "GB-2", "travel": "GB-3", "consumables": "GB-4"}


def _pct(x: float) -> str:
    return f"{x:.1f}%"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def grt_or_404(ident: str) -> dict:
        g = d().get("fn_grants", {}).get(ident.strip().upper())
        if g is None:
            raise not_found("grant", ident.strip().upper(), "The finance system holds no grant with that id. Nothing "
                                                            "else was looked up and nothing was saved.")
        return g

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["fn_grant_rules"][rid]["title"], standing, sentence, source, **facts)

    def heading(g, h):
        rid = HEADING_RULE[h]
        budget = g["budget"][h]
        lines = [t for t in g["transactions"] if t["category"] == h]
        spent = round(sum(t["amount"] for t in lines), 2)
        src = ", ".join(t["id"] for t in lines) or g["id"]
        said = f"Spend on {h} on {g['id']} is {usd(spent)} against an approved budget of {usd(budget)}"
        if spent <= budget:
            return m(rid, "within budget", f"{said}, {usd(budget - spent)} under it.", src, spent=spent, budget=budget)
        over = round(100.0 * (spent - budget) / budget, 6)
        if over == TOLERANCE:
            return m(rid, "within tolerance", f"{said}, {usd(spent - budget)} over it, exactly {_pct(over)}, which the "
                                              "funder's tolerance of 10% allows.", src, spent=spent, budget=budget)
        if over < TOLERANCE:
            return m(rid, "within tolerance", f"{said}, {usd(spent - budget)} over it, {_pct(over)}, within the funder's "
                                              "tolerance of 10%.", src, spent=spent, budget=budget)
        return m(rid, "over budget", f"{said}, {usd(spent - budget)} over it, {_pct(over)}, beyond the funder's "
                                     "tolerance of 10%.", src, spent=spent, budget=budget)

    def gb5(g):
        def line(t):
            return (f"{t['id']} for {usd(t['amount'])} on {long_date(t['dated'])}, "
                    f"{t['description'][:1].lower()}{t['description'][1:]}")
        excluded = [t for t in g["transactions"] if t["category"] in EXCLUDED]
        silent = [t for t in g["transactions"] if t["category"] and t["category"] not in HEADINGS + EXCLUDED]
        blank = [t for t in g["transactions"] if not t["category"]]
        if excluded:
            return m("GB-5", "not allowed", f"{join(line(t) + ', is ' + t['category'] for t in excluded)}, which the "
                                            "funder's terms exclude.", ", ".join(t["id"] for t in excluded))
        if silent:
            return m("GB-5", "rules silent", f"{join(line(t) + ', is ' + t['category'] for t in silent)}. The funder's "
                                             "terms allow staff, equipment, travel and consumables, exclude hospitality "
                                             "and say nothing of this category, so they hold nothing for the case.",
                     ", ".join(t["id"] for t in silent))
        if blank:
            return m("GB-5", "cannot tell", f"{join(line(t) for t in blank)}, has no cost category, so whether the terms "
                                            "allow it cannot be told.", ", ".join(t["id"] for t in blank))
        return m("GB-5", "allowed", f"Every transaction on {g['id']} is of a category the funder's terms allow.", g["id"])

    def gb6(g):
        out = [t for t in g["transactions"] if not g["starts_on"] <= t["dated"] <= g["ends_on"]]
        period = f"{long_date(g['starts_on'])} to {long_date(g['ends_on'])}"
        if out:
            return m("GB-6", "not allowed", f"{join(t['id'] + ' is dated ' + long_date(t['dated']) for t in out)}, outside "
                                            f"the grant period of {period}.", ", ".join(t["id"] for t in out))
        return m("GB-6", "allowed", f"Every transaction on {g['id']} is dated within the grant period of {period}.", g["id"])

    def whole(g: dict) -> dict:
        pi = staff_of(d(), g["principal_investigator_id"]) or {}
        measures = [heading(g, h) for h in HEADINGS] + [gb5(g), gb6(g)]
        facts = [("grant", f"{g['id']} {g['title']}"), ("funder", g["funder"]),
                 ("principal investigator", f"{pi.get('id')} {pi.get('name')}"),
                 ("period", f"{long_date(g['starts_on'])} to {long_date(g['ends_on'])}"), ("status:", g["status"])]
        return {**received_only(g, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system moves no cost and refuses none: the research finance officer decides.")}

    @reg(app, "get", "/grants/rules", "get_grant_rules", "Get the grant rules",
         "Read the grant rules GB-1 to GB-6 of the funders' terms, each with its id, title and words, the budget "
         "headings, the categories the terms exclude and the tolerance over a heading. It judges no grant.")
    def get_grant_rules():
        return listing(list(d().get("fn_grant_rules", {}).values()), headings=list(HEADINGS), excluded=list(EXCLUDED),
                       tolerance_percent=TOLERANCE, sentence="The grant rules are GB-1 to GB-6.")

    grt_p = Path(..., description="The grant's id, for example GRT-5901.")

    @reg(app, "get", "/grants/{grant_id}/review", "get_grant_budget_review", "Get one grant with every rule measured",
         "Read one research grant whole, in one call, with each of GB-1 to GB-6 measured. First the grant as held: its "
         "title, funder, principal investigator, period, the approved budget by heading and every transaction charged, "
         "with its id, date, cost category, amount and description. Then, under added_by_the_university: the day of the "
         "review; the facts the reply opens with (grant, funder, principal investigator, period, status); and measures, "
         "one for each rule with a standing in the words of the marks (within budget, within tolerance, over budget, "
         "allowed, not allowed, cannot tell, rules silent), a sentence with every amount and share, and a source. "
         "Exactly 10% over a heading is within the tolerance. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_grant_budget_review(grant_id: str = grt_p):
        return whole(grt_or_404(grant_id))

    draft_operations(app, st, path="/grants/{grant_id}/checks", id_name="grant_id", id_example="GRT-5901",
                     record_or_404=grt_or_404, field="check_drafts", label="grant_budget_checks",
                     what="grant budget check", list_op="list_grant_budget_checks", save_op="save_grant_budget_check",
                     for_whom="research finance officer", marks=MARKS, proposals=PROPOSALS, item_words="a grant rule",
                     model_name="GrantBudgetCheck",
                     unchanged="The grant is unchanged; no cost is moved, charged or refused.")
