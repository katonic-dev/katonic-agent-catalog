"""Cloud, the commitment part: the commitment rules IT-CM-1 to IT-CM-5, the commitments the company holds, and the
commitment proposals, each for one size in one cloud account. One read measures every rule for one proposal: the steady
use, what the rightsizing list leaves out, the commitments held, the cost and the break-even, and who approves. Nothing
here buys, renews or cancels a commitment.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_cloud_commitments import BELOW_PERCENT, CFO, CFO_FROM, ENDS_DAYS, HOURS, MONTHS, STEADY_DAYS
from ..seed_cloud_rightsizing import LOW, resource_of
from ..seed_common import days_between, long_date, usd
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("in order", "not counted", "nothing to commit", "for the chief financial officer", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover it",
             "for the IT finance manager and the chief financial officer, approve the commitment proposed",
             "for the IT finance manager, nothing to commit",
             "for the IT finance manager, approve the commitment proposed")
DRAFTS = {"commitment_brief_drafts": "commitment_purchase_briefs"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def proposal_or_404(ident: str) -> dict:
        r = d().get("cl_commitment_proposals", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("commitment proposal", ident.strip().upper(),
                            "The cloud system holds no commitment proposal with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["cl_commitment_rules"][rid]["title"], standing, sentence, source, **facts)

    def account_words(account_id) -> str:
        account = d().get("cl_accounts", {}).get(account_id)
        return f"{account_id} {account['name']}" if account else str(account_id)

    def ran(x: dict) -> int:
        return days_between(x["started_on"], today())

    def hourly(price: float) -> str:
        return f"USD {price:.3f}"

    def count(n: int, one: str) -> str:
        return f"no {one}" if n == 0 else plural(n, one)

    def name_of(x: dict) -> str:
        return f"{x['id']} {x['name']}"

    def cm1(r, mine, steady, young):
        if not mine:
            return m("IT-CM-1", "not counted", "The account runs no resource of the size, so there is no steady use.",
                     r["id"], steady=0)
        notes = [f"{name_of(x)} has run for exactly {STEADY_DAYS} days, which counts." for x in steady
                 if ran(x) == STEADY_DAYS]
        if not young:
            if len(mine) == 1 and notes:
                return m("IT-CM-1", "in order", f"The 1 resource of the size, {name_of(mine[0])}, has run for exactly "
                                                f"{STEADY_DAYS} days, which counts.", mine[0]["id"], steady=1)
            start = (f"The 1 resource of the size, {name_of(mine[0])}, has run for {ran(mine[0])} days, {STEADY_DAYS} or "
                     "more." if len(mine) == 1 else
                     f"Each of the {plural(len(mine), 'resource')} of the size has run for {STEADY_DAYS} days or more: "
                     f"{join(f'{name_of(x)} for {ran(x)} days' for x in mine)}.")
            return m("IT-CM-1", "in order", " ".join([start] + notes), join(x["id"] for x in mine), steady=len(steady))
        said = [f"{name_of(x)} has run for {plural(ran(x), 'day')}, fewer than {STEADY_DAYS}, and is not counted."
                for x in young]
        return m("IT-CM-1", "not counted",
                 f"{len(steady)} of the {plural(len(mine), 'resource')} of the size {'has' if len(steady) == 1 else 'have'} "
                 f"run for {STEADY_DAYS} days or more. {' '.join(said + notes)}", join(x["id"] for x in young),
                 steady=len(steady), not_counted=[x["id"] for x in young])

    def cm2(r, steady, listed, counted):
        if not steady:
            return m("IT-CM-2", "in order", "No resource is steady use, so none is left to check against the rightsizing "
                                            "list.", r["id"], counted=0)
        if not listed and len(steady) == 1:
            x = steady[0]
            return m("IT-CM-2", "in order",
                     f"The 1 resource in steady use, {name_of(x)}, is not on the rightsizing list: its highest processor "
                     f"use in the 14 days was {x['use']['highest_processor_percent']}%, more than {LOW}.", x["id"],
                     counted=1)
        if not listed:
            return m("IT-CM-2", "in order",
                     f"None of the {plural(len(steady), 'resource')} in steady use is on the rightsizing list: the highest "
                     f"processor use in the 14 days was {join(str(x['use']['highest_processor_percent']) + '% for ' + x['id'] for x in steady)}, "
                     f"more than {LOW}.", join(x["id"] for x in steady), counted=len(counted))
        said = []
        for x in listed:
            use = x["use"]["highest_processor_percent"]
            how = f"exactly {LOW}%, which is on the list" if use == LOW else f"{use}%, {LOW} or lower"
            said.append(f"{name_of(x)} is on the rightsizing list, with a highest processor use in the 14 days of {how}, "
                        "so it is not counted until its owner has decided.")
        return m("IT-CM-2", "not counted",
                 f"{' '.join(said)} {count(len(counted), 'resource').capitalize()} "
                 f"{'are' if len(counted) > 1 else 'is'} counted.", join(x["id"] for x in listed), counted=len(counted),
                 not_counted=[x["id"] for x in listed])

    def cm3(r, held, counted: int):
        if not held:
            return m("IT-CM-3", "in order", "The account holds no commitment for the size, so nothing is taken off.",
                     r["id"], units_held=0), 0
        said, live = [], 0
        for c in held:
            left = days_between(today(), c["ends_on"])
            words = f"{c['id']} covers {plural(c['units'], 'unit')}"
            when = long_date(c["ends_on"])
            if left <= 0:
                said.append(f"{words} and ended on {when}, so it is not taken off.")
            elif left == ENDS_DAYS:
                said.append(f"{words} and ends on {when}, exactly {ENDS_DAYS} days after the proposal, which counts as "
                            "ended, so it is not taken off.")
            elif left < ENDS_DAYS:
                said.append(f"{words} and ends on {when}, {plural(left, 'day')} after the proposal, {ENDS_DAYS} or fewer, "
                            "so it counts as ended and is not taken off.")
            else:
                said.append(f"{words} until {when}, {left} days after the proposal, more than {ENDS_DAYS}, so it is taken "
                            "off.")
                live += c["units"]
        source = join(c["id"] for c in held)
        if live > counted:
            return m("IT-CM-3", "rules silent",
                     f"{' '.join(said)} {plural(live, 'unit')} {'is' if live == 1 else 'are'} held and "
                     f"{count(counted, 'resource')} {'are' if counted > 1 else 'is'} counted as steady use. The rules "
                     "take the units held off the steady use, and say nothing of an account that holds more than its "
                     "steady use.", source, units_held=live), live
        return m("IT-CM-3", "in order", " ".join(said), source, units_held=live), live

    def cm4(r, price, counted: int, live: int, units: int, cost: float, listed: float):
        if units <= 0:
            return m("IT-CM-4", "nothing to commit",
                     f"No unit is left to commit: {count(counted, 'resource')} counted as steady use and "
                     f"{count(live, 'unit')} under a commitment held.", r["id"], units_to_commit=0)
        return m("IT-CM-4", "in order",
                 f"{plural(units, 'unit')} of {r['size']} for {MONTHS} months, paid at the start at {BELOW_PERCENT}% below "
                 f"the price list of {hourly(price)} an hour, costs {usd(cost)}, against {usd(listed)} at the price list: "
                 f"{usd(round(listed - cost, 2))} less. It breaks even after 8.4 months of full use.", r["size"],
                 units_to_commit=units, cost=cost, saving=round(listed - cost, 2))

    def cm5(r, units: int, cost: float):
        if units <= 0:
            return m("IT-CM-5", "in order", "Nothing is proposed, so there is nothing to approve.", r["id"])
        if cost >= CFO_FROM:
            how = "exactly USD 10,000, which counts as USD 10,000 or more" if cost == CFO_FROM else "USD 10,000 or more"
            return m("IT-CM-5", "for the chief financial officer",
                     f"At {usd(cost)} the commitment is {how}, so the chief financial officer, {named(d(), CFO)}, approves "
                     "it as well as the IT finance manager.", r["id"], approver_id=CFO)
        return m("IT-CM-5", "in order",
                 f"At {usd(cost)} the commitment is below USD 10,000: the cloud cost lead proposes it and the IT finance "
                 "manager approves it.", r["id"])

    def whole(r: dict) -> dict:
        price_row = d().get("cl_prices", {}).get(r["size"])
        if price_row is None:
            raise not_found("size", r["size"], f"{r['id']} names a size the price list does not hold. Nothing was saved.")
        price = price_row["price_per_hour"]
        mine = [x for x in (resource_of(d(), i) for i in r.get("resources", [])) if x]
        steady = [x for x in mine if ran(x) >= STEADY_DAYS]
        young = [x for x in mine if ran(x) < STEADY_DAYS]
        listed = [x for x in steady if x["use"]["highest_processor_percent"] <= LOW]
        counted = [x for x in steady if x["use"]["highest_processor_percent"] > LOW]
        held = sorted((c for c in d().get("cl_commitments", {}).values()
                       if c["cloud_account_id"] == r["cloud_account_id"] and c["size"] == r["size"]),
                      key=lambda c: c["id"])
        third, live = cm3(r, held, len(counted))
        units = max(len(counted) - live, 0)
        at_list = round(units * price * HOURS * MONTHS, 2)
        cost = round(units * price * HOURS * MONTHS * (100 - BELOW_PERCENT) / 100, 2)
        measures = [cm1(r, mine, steady, young), cm2(r, steady, listed, counted), third,
                    cm4(r, price, len(counted), live, units, cost, at_list), cm5(r, units, cost)]
        facts = [("account", account_words(r["cloud_account_id"])), ("size", f"{r['size']}, {hourly(price)} an hour"),
                 ("resources of the size", str(len(mine))), ("counted as steady use", str(len(counted))),
                 ("under a commitment held", str(live)), ("units to commit", str(units)),
                 ("cost of the commitment", usd(cost) if units else "none"),
                 ("saving over the 12 months", usd(round(at_list - cost, 2)) if units else "none"),
                 ("breaks even after", "8.4 months of full use" if units else "nothing to commit"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, account=account_words(r["cloud_account_id"]), size=r["size"],
            units_to_commit=units, cost=cost,
            decision_note="The system buys nothing: the IT finance manager decides.")}

    @reg(app, "get", "/commitments/rules", "get_commitment_rules", "Get the commitment rules",
         "Read the commitment rules IT-CM-1 to IT-CM-5, each with its id, title and words and the clause of the IT policy "
         "it comes from, with the days a resource must have run to be steady use, the days before its end in which a "
         "commitment counts as ended, the term in months and the percent below the price list. It judges no proposal.")
    def get_commitment_rules():
        return listing(list(d().get("cl_commitment_rules", {}).values()), steady_days=STEADY_DAYS, ends_days=ENDS_DAYS,
                       term_months=MONTHS, below_percent=BELOW_PERCENT,
                       sentence="The commitment rules are IT-CM-1 to IT-CM-5.")

    @reg(app, "get", "/commitments", "list_cloud_commitments", "List the commitments held",
         "List the commitments the company holds: id, cloud_account_id, size, units, the term in months, the day it "
         "started and the day it ends. No filter. It reads only.")
    def list_cloud_commitments():
        items = list(d().get("cl_commitments", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'commitment')} {'is' if len(items) == 1 else 'are'} held.")

    pid_p = Path(..., description="The commitment proposal's id, for example CCP-8601.")

    @reg(app, "get", "/commitment-proposals/{commitment_proposal_id}/review", "get_commitment_proposal_review",
         "Get one commitment proposal with every commitment rule measured",
         "Read one commitment proposal whole, in one call, with each of IT-CM-1 to IT-CM-5 measured. First the proposal "
         "as raised: the cloud account, the size, the term in months and the ids of the resources of the size the "
         "account runs. Then, under added_by_the_company: the day of the brief; the facts the reply opens with (account, "
         "size, resources of the size, counted as steady use, under a commitment held, units to commit, cost of the "
         "commitment, saving over the 12 months, breaks even after, status); and measures, one for each rule with a "
         "standing in the words of the marks (in order, not counted, nothing to commit, for the chief financial officer, "
         "rules silent), a sentence, a source and the facts. A resource that has run for exactly 90 days is steady use; "
         "one whose highest processor use was 40% or lower is on the rightsizing list and is not counted; a commitment "
         "that ends in exactly 30 days counts as ended. The read buys nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_commitment_proposal_review(commitment_proposal_id: str = pid_p):
        return whole(proposal_or_404(commitment_proposal_id))

    draft_operations(app, st, path="/commitment-proposals/{commitment_proposal_id}/briefs",
                     id_name="commitment_proposal_id", id_example="CCP-8601", record_or_404=proposal_or_404,
                     field="commitment_brief_drafts", label="commitment_purchase_briefs",
                     what="commitment purchase brief", list_op="list_commitment_purchase_briefs",
                     save_op="save_commitment_purchase_brief", for_whom="IT finance manager", marks=MARKS,
                     proposals=PROPOSALS, item_words="a commitment rule", model_name="CommitmentPurchaseBrief",
                     unchanged="The proposal, the commitments held and the resources are unchanged; nothing is bought, "
                               "renewed or cancelled and no one is told.")
