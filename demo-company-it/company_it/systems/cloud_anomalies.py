"""Cloud, the cost anomalies part: the cost anomaly rules IT-CA-1 to IT-CA-4, the daily cost lines, the deployments
and tag changes, and the daily cost reports, one for one cloud account and one day. One read measures every cost line
a report lists. Nothing here changes a resource or a tag, or tells anyone.
"""

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_cloud_anomalies import ABOVE_PERCENT, ABOVE_USD, DEPLOY_DAYS, TAG_DAYS, WINDOW, costs_of, days_before
from ..seed_cloud_rightsizing import resource_of
from ..seed_common import days_between, long_date, usd
from ..seed_register import cost_centre_of, named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("matched", "no match", "within range", "rules silent")
PROPOSALS = ("for the IT manager, the rules do not cover a cost",
             "for the cloud cost lead, a cost broke its range and nothing on record matches it",
             "for the cloud cost lead, each cost that broke its range has a deployment or a tag change that matches it",
             "for the cloud cost lead, every cost is within its range")
DRAFTS = {"anomaly_note_drafts": "anomaly_notes"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def report_or_404(ident: str) -> dict:
        r = d().get("cl_cost_reports", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("daily cost report", ident.strip().upper(),
                            "The cloud system holds no daily cost report with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def today() -> str:
        return st.settings.company_today.isoformat()

    def account_words(account_id) -> str:
        account = d().get("cl_accounts", {}).get(account_id)
        return f"{account_id} {account['name']}" if account else str(account_id)

    def money(value: Decimal) -> str:
        return usd(float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))

    def before(day: str, when: str) -> str:
        """'on the day', 'the day before' or '3 days before'."""
        n = days_between(when, day)
        return "on the day" if n == 0 else ("the day before" if n == 1 else f"{plural(n, 'day')} before")

    def line_measure(r: dict, lid: str) -> dict:
        line = d().get("cl_cost_lines", {}).get(lid)
        if line is None:
            return measure(lid, "no record", "rules silent",
                           f"The report lists {lid}, which the cost records do not hold. The rules read the cost lines on "
                           "record and say nothing of one the records do not hold.", lid)
        day, account_id = r["day"], line["cloud_account_id"]
        account = d().get("cl_accounts", {}).get(account_id, {})
        tag = line.get("cost_centre_id")
        centre = cost_centre_of(d(), tag) if tag else None
        title = f"{tag} {centre['name']}" if centre else (str(tag) if tag else "no cost centre tag")
        label = f"{tag} {centre['name']}" if centre else (f"The cost tagged {tag}" if tag else "The cost with no cost "
                                                          "centre tag")
        costs = costs_of(line)
        if day not in costs:
            return measure(lid, title, "rules silent",
                           f"{label} in {account_words(account_id)} has no cost on record for {long_date(day)}. The rules "
                           "measure the cost of the day and say nothing of a line without one.", lid)
        cost = Decimal(str(costs[day]))
        opening = f"{label} in {account_words(account_id)} cost {money(cost)} on {long_date(day)}"
        have = [Decimal(str(costs[x])) for x in days_before(day, WINDOW) if x in costs]
        if len(have) < WINDOW:
            return measure(lid, title, "rules silent",
                           f"{opening}. It has a cost on {len(have)} of the {WINDOW} days before. The rules take the "
                           f"average of the {WINDOW} days before, and say nothing of a line with fewer.", lid)
        average = sum(have) / WINDOW
        above = cost - average
        percent = (above * 100 / average).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        opening = f"{opening}, against an average of {money(average)} on the {WINDOW} days before"
        over_percent = above * 100 > average * ABOVE_PERCENT
        if not over_percent:
            how = (f"exactly {percent}% above, which is within the range, as only more than {ABOVE_PERCENT}% breaks it"
                   if above * 100 == average * ABOVE_PERCENT else f"{percent}% above, {ABOVE_PERCENT} or less")
            return measure(lid, title, "within range", f"{opening}: {how} (IT-CA-1).", lid)
        if above < ABOVE_USD:
            return measure(lid, title, "within range",
                           f"{opening}: {percent}% above, but {money(above)} above, less than USD {ABOVE_USD}, so it is "
                           "within its range (IT-CA-1).", lid)
        if above == ABOVE_USD:
            broke = (f"{opening}: {percent}% and exactly {money(above)} above, which counts as USD {ABOVE_USD} or more, so "
                     "it breaks its range (IT-CA-1).")
        else:
            broke = (f"{opening}: {percent}% and {money(above)} above, more than {ABOVE_PERCENT}% and USD {ABOVE_USD} or "
                     "more, so it breaks its range (IT-CA-1).")
        if centre:
            owner_id = centre.get("manager_id")
            owner = f"The note goes to {named(d(), owner_id)}, who manages {tag} (IT-CA-4)."
        else:
            owner_id = account.get("owner_id")
            why = (f"{tag} is not a cost centre of the register" if tag else "The line carries no cost centre tag")
            owner = (f"{why}, so the note goes to the owner of {account_words(account_id)}, {named(d(), owner_id)} "
                     "(IT-CA-4).")
        matches, misses = [], []
        for dep in sorted(d().get("cl_deployments", {}).values(), key=lambda x: (x["made_on"], x["id"]), reverse=True):
            if dep["cloud_account_id"] != account_id or dep["made_on"] > day:
                continue
            n = days_between(dep["made_on"], day)
            if tag and tag in dep["cost_centre_ids"]:
                if n <= DEPLOY_DAYS:
                    when = (f"exactly {DEPLOY_DAYS} days before, which is within the {DEPLOY_DAYS}" if n == DEPLOY_DAYS
                            else before(day, dep["made_on"]))
                    matches.append((dep["id"], f"{dep['id']}, {dep['what']}, was made on {long_date(dep['made_on'])}, "
                                               f"{when} (IT-CA-2)."))
                elif n <= WINDOW:
                    misses.append(f"{dep['id']} was made on {long_date(dep['made_on'])}, {n} days before, more than "
                                  f"{DEPLOY_DAYS} (IT-CA-2)")
            elif n <= DEPLOY_DAYS:
                misses.append(f"{dep['id']} was made {before(day, dep['made_on'])}, for resources tagged "
                              f"{join(dep['cost_centre_ids'])}, not for this line (IT-CA-2)")
        for change in sorted(d().get("cl_tag_changes", {}).values(), key=lambda x: (x["changed_on"], x["id"]),
                             reverse=True):
            resource = resource_of(d(), change["resource_id"]) or {}
            if resource.get("cloud_account_id") != account_id or change["changed_on"] > day or not tag \
                    or change["now"] != tag:
                continue
            n = days_between(change["changed_on"], day)
            what = (f"{change['id']} set the cost centre tag of {change['resource_id']} {resource.get('name', '')}".strip()
                    + f" to {tag} on {long_date(change['changed_on'])}")
            if n <= TAG_DAYS:
                when = "the day before, which counts" if n == TAG_DAYS else "on the day"
                matches.append((change["id"], f"{what}, {when} (IT-CA-3)."))
            elif n <= WINDOW:
                misses.append(f"{what}, {n} days before, more than {TAG_DAYS} (IT-CA-3)")
        if matches:
            return measure(lid, title, "matched", f"{broke} {' '.join(m[1] for m in matches)} {owner}",
                           "; ".join(m[0] for m in matches), goes_to=owner_id, above=float(above))
        nothing = "No deployment and no tag change on record matches it"
        nothing = f"{nothing}: {'; '.join(misses)}." if misses else f"{nothing}."
        return measure(lid, title, "no match", f"{broke} {nothing} {owner}", lid, goes_to=owner_id, above=float(above))

    def whole(r: dict) -> dict:
        measures = [line_measure(r, i) for i in r.get("lines_listed", [])]
        count = {mark: len([m for m in measures if m["standing"] == mark]) for mark in MARKS}
        account = account_words(r["cloud_account_id"])
        facts = [("account", account), ("day", long_date(r["day"])), ("cost lines the report lists", str(len(measures))),
                 ("broke their range", str(count["matched"] + count["no match"])), ("matched", str(count["matched"])),
                 ("no match", str(count["no match"])), ("within range", str(count["within range"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, measures, account=account,
            decision_note="The system changes no resource and no tag and tells no one: the cloud cost lead decides.")}

    @reg(app, "get", "/cost-anomalies/rules", "get_anomaly_rules", "Get the cost anomaly rules",
         "Read the cost anomaly rules IT-CA-1 to IT-CA-4, each with its id, title and words and the clause of the IT "
         "policy it comes from, the days the average is taken over, the percent and the USD above the average that break "
         "the range, and the days in which a deployment and a tag change match. It judges no cost.")
    def get_anomaly_rules():
        return listing(list(d().get("cl_anomaly_rules", {}).values()), average_days=WINDOW,
                       above_percent=ABOVE_PERCENT, above_usd=ABOVE_USD, deployment_days=DEPLOY_DAYS,
                       tag_change_days=TAG_DAYS, sentence="The cost anomaly rules are IT-CA-1 to IT-CA-4.")

    @reg(app, "get", "/cost-lines", "list_cost_lines", "List the daily cost lines",
         "List the daily cost lines: id, cloud_account_id, cost_centre_id (null where the resources carry no cost centre "
         "tag) and the cost of each day kept, the newest first, in USD. No filter. It reads only.")
    def list_cost_lines():
        items = list(d().get("cl_cost_lines", {}).values())
        return listing(items, sentence=f"{len(items)} daily cost lines are on record.")

    @reg(app, "get", "/deployments", "list_cloud_deployments", "List the deployments and the tag changes",
         "List the deployments to the cloud accounts (id, cloud_account_id, the day, who made it, what it was and the "
         "cost centres of the resources it touched) and, under tag_changes, the changes of a resource's cost centre tag "
         "(id, resource_id, the tag before and after, the day and who changed it). No filter. It reads only.")
    def list_cloud_deployments():
        items = [{**x, "made_by_name": named(d(), x["made_by"])} for x in d().get("cl_deployments", {}).values()]
        changes = [{**x, "changed_by_name": named(d(), x["changed_by"])} for x in d().get("cl_tag_changes", {}).values()]
        return listing(items, tag_changes=changes,
                       sentence=f"{plural(len(items), 'deployment')} and {plural(len(changes), 'tag change')} are on "
                                "record.")

    rid_p = Path(..., description="The daily cost report's id, for example CDR-8701.")

    @reg(app, "get", "/cost-reports/{cost_report_id}/review", "get_cost_report_review",
         "Get one daily cost report with every cost line it lists measured",
         "Read one daily cost report whole, in one call, with each cost line it lists measured. First the report as "
         "written: the cloud account, the day and the ids of the cost lines it lists. Then, under added_by_the_company: "
         "the day of the review; the facts the reply opens with (account, day, cost lines the report lists, broke their "
         "range, matched, no match, within range, status); and measures, one for each cost line in the report's order, "
         "with its cost centre, a standing in the words of the marks (matched, no match, within range, rules silent), a "
         "sentence that gives the cost, the average of the 14 days before, how far above it is, the deployment or tag "
         "change that matches and who the note goes to, and a source. A cost exactly 25% above its average is within "
         "its range; one exactly USD 20 above breaks it; a deployment made exactly 2 days before matches; a line with a "
         "cost on fewer than 14 of the days before is a case the rules hold nothing for. The read changes nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_cost_report_review(cost_report_id: str = rid_p):
        return whole(report_or_404(cost_report_id))

    draft_operations(app, st, path="/cost-reports/{cost_report_id}/notes", id_name="cost_report_id",
                     id_example="CDR-8701", record_or_404=report_or_404, field="anomaly_note_drafts",
                     label="anomaly_notes", what="cost anomaly note", list_op="list_anomaly_notes",
                     save_op="save_anomaly_note", for_whom="cloud cost lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a cost line the report lists", model_name="AnomalyNote",
                     unchanged="The report, the costs, the resources and the tags are unchanged; nothing is resized or "
                               "stopped and no one is told.")
