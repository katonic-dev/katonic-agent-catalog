"""Cloud, the showback part: the showback rules IT-SB-1 to IT-SB-4, the provider's bill lines, and the showback runs,
the monthly run of one cloud account. One read gives the whole allocation: one line for each cost centre, and the
untagged cost and the cost with a tag that is not valid each on a line of its own. Nothing here signs a report off,
changes a tag or moves a cost.
"""

from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_cloud_rightsizing import resource_of
from ..seed_cloud_showback import UNTAGGED_PERCENT
from ..seed_common import long_date, month_name, usd
from ..seed_register import cost_centre_of, named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("allocated", "untagged", "untagged above the limit", "tag not valid", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a cost",
             "for the IT finance manager, not ready to sign off until the tag that is not valid is put right",
             "for the IT finance manager, ready to sign off, with untagged cost above the limit for the owner of the "
             "account to tag",
             "for the IT finance manager, ready to sign off")
DRAFTS = {"showback_drafts": "showback_reports"}
CENT = Decimal("0.01")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def run_or_404(ident: str) -> dict:
        r = d().get("cl_showback_runs", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("showback run", ident.strip().upper(),
                            "The cloud system holds no showback run with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def account_words(account_id) -> str:
        account = d().get("cl_accounts", {}).get(account_id)
        return f"{account_id} {account['name']}" if account else str(account_id)

    def money(value: Decimal) -> str:
        return usd(float(value.quantize(CENT, rounding=ROUND_HALF_UP)))

    def one_place(part: Decimal, whole: Decimal) -> str:
        return str((part * 100 / whole).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) if whole else "0.0"

    def resources_words(lines: list) -> str:
        return join(f"{x['resource_id']} {(resource_of(d(), x['resource_id']) or {}).get('name', '')}".strip()
                    for x in lines)

    def allocation(r: dict) -> tuple:
        """The lines of the allocation, as measures, with the totals."""
        account_id = r["cloud_account_id"]
        account = d().get("cl_accounts", {}).get(account_id, {})
        held = [d().get("cl_bill_lines", {}).get(i) for i in r.get("bill_lines", [])]
        held = [x for x in held if x]
        tagged, untagged, not_valid, unknown, shared = {}, [], {}, [], []
        for x in held:
            if not x.get("resource_id"):
                shared.append(x)
                continue
            resource = resource_of(d(), x["resource_id"])
            if resource is None:
                unknown.append(x)
                continue
            tag = resource["tags"].get("cost_centre_id")
            if not tag:
                untagged.append(x)
            elif cost_centre_of(d(), tag):
                tagged.setdefault(tag, []).append(x)
            else:
                not_valid.setdefault(tag, []).append(x)

        def total(lines: list) -> Decimal:
            return sum((Decimal(str(x["cost"])) for x in lines), Decimal("0"))

        bill = total(held)
        own = {tag: total(lines) for tag, lines in tagged.items()}
        allocated = sum(own.values(), Decimal("0"))
        to_share = total(shared)
        shares = {tag: (to_share * cost / allocated).quantize(CENT, rounding=ROUND_DOWN) for tag, cost in own.items()} \
            if allocated else {}
        left = to_share - sum(shares.values(), Decimal("0")) if shares else Decimal("0")
        largest = min(own, key=lambda tag: (-own[tag], tag)) if own else None
        if largest:
            shares[largest] += left
        charges = join(x["charge"] for x in shared) if shared else ""
        measures = []
        for tag in sorted(tagged):
            centre = cost_centre_of(d(), tag)
            line = own[tag] + shares.get(tag, Decimal("0"))
            text = f"{money(own[tag])} from {plural(len(tagged[tag]), 'resource')} tagged {tag} (IT-SB-1)"
            if to_share:
                cents = int(left * 100)
                over = f", the {plural(cents, 'cent')} left over included" if tag == largest and cents else ""
                text += (f", and {money(shares[tag])} of the account's shared charges of {money(to_share)} ({charges})"
                         f"{over} (IT-SB-2): {money(line)} in all")
            text += f", {one_place(line, bill)}% of the bill. Managed by {named(d(), centre['manager_id'])}."
            measures.append(measure(tag, centre["name"], "allocated", text, join(x["id"] for x in tagged[tag]),
                                    cost=float(line), goes_to=centre["manager_id"]))
        if untagged:
            cost = total(untagged)
            text = (f"{money(cost)} from {plural(len(untagged), 'resource')} with no cost centre tag, "
                    f"{resources_words(untagged)}. It is shown on its own line and takes no share (IT-SB-3). ")
            if cost * 100 > bill * UNTAGGED_PERCENT:
                measures.append(measure("Untagged", "cost", "untagged above the limit",
                                        f"{text}It is {one_place(cost, bill)}% of the bill of {money(bill)}, more than "
                                        f"{UNTAGGED_PERCENT}%, so the owner of {account_words(account_id)}, "
                                        f"{named(d(), account.get('owner_id'))}, tags the resources before the next "
                                        "report (IT-SB-3).", join(x["id"] for x in untagged), cost=float(cost)))
            else:
                share = (f"exactly {UNTAGGED_PERCENT}.0% of the bill of {money(bill)}, which is within the "
                         f"{UNTAGGED_PERCENT}%" if cost * 100 == bill * UNTAGGED_PERCENT
                         else f"{one_place(cost, bill)}% of the bill of {money(bill)}, {UNTAGGED_PERCENT}% or less")
                measures.append(measure("Untagged", "cost", "untagged", f"{text}It is {share}.",
                                        join(x["id"] for x in untagged), cost=float(cost)))
        for tag in sorted(not_valid):
            cost = total(not_valid[tag])
            measures.append(measure(tag, "not a cost centre of the register", "tag not valid",
                                    f"{money(cost)} from {plural(len(not_valid[tag]), 'resource')} tagged {tag}, "
                                    f"{resources_words(not_valid[tag])}. {tag} is not a cost centre of the register, so the "
                                    "cost is shown on its own line and the report is not signed off until the tag is put "
                                    "right (IT-SB-4).", join(x["id"] for x in not_valid[tag]), cost=float(cost)))
        for x in unknown:
            measures.append(measure(x["resource_id"], "not on record", "rules silent",
                                    f"{money(Decimal(str(x['cost'])))} is billed for {x['resource_id']}, which the resource "
                                    "records do not hold. The rules send a cost where its resource's tag names, and say "
                                    "nothing of a resource that is not on record.", x["id"], cost=x["cost"]))
        if to_share and not own:
            measures.append(measure("Shared", "charges of the account", "rules silent",
                                    f"The account's shared charges of {money(to_share)} ({charges}) have no cost centre to "
                                    "go to. The rules share them in proportion to the cost that goes to each cost centre, "
                                    "and say nothing of an account where none does.", join(x["id"] for x in shared),
                                    cost=float(to_share)))
        totals = {"bill": bill, "to_cost_centres": allocated + (to_share if own else Decimal("0")),
                  "shared": to_share, "untagged": total(untagged),
                  "not_valid": sum((total(v) for v in not_valid.values()), Decimal("0"))}
        return measures, totals

    def whole(r: dict) -> dict:
        measures, totals = allocation(r)
        account = account_words(r["cloud_account_id"])
        facts = [("account", account), ("month", month_name(r["period"])), ("bill", money(totals["bill"])),
                 ("to cost centres", money(totals["to_cost_centres"])),
                 ("of it shared charges", money(totals["shared"]) if totals["shared"] else "none"),
                 ("untagged", money(totals["untagged"]) if totals["untagged"] else "none"),
                 ("tag not valid", money(totals["not_valid"]) if totals["not_valid"] else "none"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, account=account, month=month_name(r["period"]),
            bill=float(totals["bill"]),
            decision_note="The system signs nothing off and changes no tag: the IT finance manager decides.")}

    @reg(app, "get", "/showback/rules", "get_showback_rules", "Get the showback rules",
         "Read the showback rules IT-SB-1 to IT-SB-4, each with its id, title and words and the clause of the IT policy "
         "it comes from, and the percent of an account's bill above which untagged cost is for the owner of the account "
         "to tag. It judges no cost.")
    def get_showback_rules():
        return listing(list(d().get("cl_showback_rules", {}).values()), untagged_percent=UNTAGGED_PERCENT,
                       sentence="The showback rules are IT-SB-1 to IT-SB-4.")

    @reg(app, "get", "/bill-lines", "list_bill_lines", "List the provider's bill lines",
         "List the provider's bill lines: id, cloud_account_id, the month as YYYY-MM, resource_id (null where the charge "
         "belongs to no resource), what the charge is where it belongs to no resource, and the cost in USD. No filter. "
         "It reads only.")
    def list_bill_lines():
        items = list(d().get("cl_bill_lines", {}).values())
        return listing(items, sentence=f"{len(items)} bill lines are on record.")

    rid_p = Path(..., description="The showback run's id, for example CSB-8801.")

    @reg(app, "get", "/showback-runs/{showback_run_id}/review", "get_showback_run_review",
         "Get one showback run with the whole allocation",
         "Read one showback run whole, in one call, with the allocation worked out. First the run as made: the cloud "
         "account, the month and the ids of the bill lines. Then, under added_by_the_company: the day of the review; the "
         "facts the reply opens with (account, month, bill, to cost centres, of it shared charges, untagged, tag not "
         "valid, status); and measures, one for each line of the allocation: each cost centre in order, then the untagged "
         "cost, then each tag that names no cost centre, then each resource that is not on record, with a standing in "
         "the words of the marks (allocated, untagged, untagged above the limit, tag not valid, rules silent), a sentence "
         "that gives the cost, the share of the shared charges, the percent of the bill and the manager, and the bill "
         "lines as the source. The lines add up to the bill. Untagged cost of exactly 5% of the bill is within the "
         "limit; a cost billed for a resource that is not on record is a case the rules hold nothing for. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_showback_run_review(showback_run_id: str = rid_p):
        return whole(run_or_404(showback_run_id))

    draft_operations(app, st, path="/showback-runs/{showback_run_id}/reports", id_name="showback_run_id",
                     id_example="CSB-8801", record_or_404=run_or_404, field="showback_drafts",
                     label="showback_reports", what="showback report", list_op="list_showback_reports",
                     save_op="save_showback_report", for_whom="IT finance manager", marks=MARKS, proposals=PROPOSALS,
                     item_words="a line of the allocation", model_name="ShowbackReport",
                     unchanged="The run, the bill and the tags are unchanged; nothing is signed off, no cost is moved "
                               "and no one is told.")
