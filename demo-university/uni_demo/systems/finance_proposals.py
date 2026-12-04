"""Finance, the research proposals part: the costing rules RPR-1 to RPR-4, the staff hourly rates and the grant
proposals. One read costs every budget line of a proposal to the rules, with the difference. Nothing here submits a
proposal or changes a line: the research office decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_proposals import ELIGIBLE, EXCLUDED, OVERHEAD
from ..seed_records import staff_of
from .shared import draft_operations, measure, received_only, worked

MARKS = ("costed to the rules", "not costed to the rules", "not eligible", "cannot tell")
PROPOSALS = ("for the research office, lines to correct",
             "for the research office, costs the funder does not allow",
             "for the research office, rates to confirm",
             "for the research office, every line costed to the rules")
DRAFTS = {"check_drafts": "proposal_costing_checks"}


def cents(x: float) -> float:
    return round(x + 1e-9, 2)


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def rpp_or_404(ident: str) -> dict:
        p = d().get("fn_grant_proposals", {}).get(ident.strip().upper())
        if p is None:
            raise not_found("grant proposal", ident.strip().upper(),
                            "The finance system holds no grant proposal with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return p

    def compare(line, should, how):
        entered = line["amount"]
        head = f"{line['line']} {line['category']}, {line['words']}: {usd(entered)} entered"
        if cents(entered) == cents(should):
            return measure(line["line"], line["words"], "costed to the rules", f"{head}; {how} is {usd(should)}, which "
                                                                               "it matches.", line["line"])
        diff = cents(should - entered)
        return measure(line["line"], line["words"], "not costed to the rules",
                       f"{head}; {how} is {usd(should)}, so the line is {usd(abs(diff))} "
                       f"{'under' if diff > 0 else 'over'}.", line["line"])

    def whole(p: dict) -> dict:
        rates = d()["fn_staff_rates"]
        measures, staff_total, unknown = [], 0.0, []
        for line in p["lines"]:
            if line["category"] != "staff":
                continue
            s = staff_of(d(), line["staff_id"]) or {}
            rate = rates.get(f"rate of {line['staff_id']}")
            if rate is None:
                unknown.append(line["line"])
                continue
            staff_total += cents(rate["hourly_rate"] * line["hours"])
        for line in p["lines"]:
            c = line["category"]
            if c == "staff":
                s = staff_of(d(), line["staff_id"]) or {}
                who = f"{line['staff_id']} {s.get('name', '')}".strip() if line["staff_id"] else "a post with no member of staff named"
                rate = rates.get(f"rate of {line['staff_id']}")
                if rate is None:
                    measures.append(measure(line["line"], line["words"], "cannot tell",
                                            f"{line['line']} staff, {line['words']}: {usd(line['amount'])} entered for "
                                            f"{line['hours']} hours of {who}; the finance system holds no rate for "
                                            f"{line['staff_id'] or 'it'}, so the line cannot be costed under RPR-4.",
                                            line["line"]))
                    continue
                should = cents(rate["hourly_rate"] * line["hours"])
                measures.append(compare(line, should, f"{line['hours']} hours of {who} at {usd(rate['hourly_rate'])} an "
                                                      "hour under RPR-1"))
            elif c == "indirect costs":
                if unknown:
                    measures.append(measure(line["line"], line["words"], "cannot tell",
                                            f"{line['line']} indirect costs: {usd(line['amount'])} entered; it rests on "
                                            f"the staff costs, and {', '.join(unknown)} cannot be costed, so neither "
                                            "can this line under RPR-4.", line["line"]))
                    continue
                measures.append(compare(line, cents(OVERHEAD * staff_total),
                                        f"{int(OVERHEAD * 100)}% of the staff costs of {usd(staff_total)} under RPR-2"))
            elif c in EXCLUDED or c not in ELIGIBLE:
                measures.append(measure(line["line"], line["words"], "not eligible",
                                        f"{line['line']} {c}, {line['words']}: {usd(line['amount'])} entered; the funder "
                                        f"does not allow {c} under RPR-3.", line["line"]))
            else:
                measures.append(measure(line["line"], line["words"], "costed to the rules",
                                        f"{line['line']} {c}, {line['words']}: {usd(line['amount'])} entered, a cost the "
                                        "funder allows under RPR-3.", line["line"]))
        pi = staff_of(d(), p["principal_investigator_id"]) or {}
        facts = [("proposal", f"{p['id']} {p['title']}"), ("funder", p["funder"]),
                 ("principal investigator", f"{p['principal_investigator_id']} {pi.get('name')}"),
                 ("total entered", usd(sum(x["amount"] for x in p["lines"]))), ("status:", p["status"])]
        return {**received_only(p, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            rates=[rates[f"rate of {x['staff_id']}"] for x in p["lines"]
                   if x["category"] == "staff" and f"rate of {x['staff_id']}" in rates],
            decision_note="The system submits no proposal and changes no line: the research office decides.")}

    @reg(app, "get", "/proposals/rules", "get_costing_rules", "Get the proposal costing rules",
         "Read the costing rules RPR-1 to RPR-4, each with its id, title and words. It judges no proposal.")
    def get_costing_rules():
        return listing(list(d().get("fn_costing_rules", {}).values()),
                       sentence="The proposal costing rules are RPR-1 to RPR-4.")

    rpp_p = Path(..., description="The grant proposal's id, for example RPP-7701.")

    @reg(app, "get", "/proposals/{proposal_id}/review", "get_proposal_costing_review",
         "Get one grant proposal with every line costed to the rules",
         "Read one grant proposal whole, in one call. First the proposal as held: the title, the funder, the principal "
         "investigator and the budget lines as entered, each with its category, the member of staff and hours for a "
         "staff line, and the amount. Then, under added_by_the_university: the day of the review; the facts the reply "
         "opens with (proposal, funder, principal investigator, total entered, status); the staff rates used; and "
         "measures, one for each line in order, each with a standing in the words of the marks (costed to the rules, not "
         "costed to the rules, not eligible, cannot tell), a sentence with the amount entered, the amount the rules give "
         "and the difference, and a source. Amounts are to the cent. The read changes nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_proposal_costing_review(proposal_id: str = rpp_p):
        return whole(rpp_or_404(proposal_id))

    draft_operations(app, st, path="/proposals/{proposal_id}/checks", id_name="proposal_id", id_example="RPP-7701",
                     record_or_404=rpp_or_404, field="check_drafts", label="proposal_costing_checks",
                     what="proposal costing check", list_op="list_proposal_costing_checks",
                     save_op="save_proposal_costing_check", for_whom="research office", marks=MARKS,
                     proposals=PROPOSALS, item_words="a budget line", model_name="ProposalCostingCheck",
                     unchanged="The proposal is unchanged; no line is changed and nothing is submitted.")
