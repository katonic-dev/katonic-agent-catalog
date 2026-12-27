"""Reporting and metrics, the retirement part: the retirement rules DT-DR-1 to DT-DR-3, the view logs and the retirement
reviews. One read gives every dashboard of a review's workspace measured: its owner, its last view and its views in
the window, and the tables it reads, marked in use, unused or owner missing. The part reporting_decisions retires
or keeps a dashboard; nothing here retires, hides or deletes one.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import days_between, long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("in use", "unused", "owner missing")
PROPOSALS = ("for the BI lead, decide which unused dashboards to retire, and ask each owner to confirm",
             "for the BI lead, find an owner for each dashboard marked owner missing, or decide on its retirement",
             "for the BI lead, nothing to retire: every dashboard was viewed in the window")
DRAFTS = {"retirement_drafts": "retirement_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("rp_retirement_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("retirement review", ident.strip().upper(),
                            "The reporting and metrics system holds no retirement review with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def log_of(bid: str) -> dict:
        return next(v for v in d().get("rp_view_logs", {}).values() if v["dashboard_id"] == bid)

    def whole(r: dict) -> dict:
        today = st.settings.company_today.isoformat()
        rows = []
        for bid in r["dashboards"]:
            b = d()["rp_dashboards"][bid]
            log = log_of(bid)
            reads = join(table_words(d(), t) for t in b["reads"])
            if log["last_viewed_on"] is None:
                use = (f"never viewed since it was published on {long_date(log['published_on'])}", False)
            else:
                age = days_between(log["last_viewed_on"], today)
                when = "on the day of the review" if age == 0 else f"{plural(age, 'day')} before the review"
                exact = f", exactly the {r['window_days']} days of the window, which is within it" \
                    if age == r["window_days"] else ""
                use = (f"last viewed on {long_date(log['last_viewed_on'])}, {when}{exact}, with "
                       f"{log['views_90_days']:,} {'view' if log['views_90_days'] == 1 else 'views'} in the last {r['window_days']} days",
                       age <= r["window_days"])
            owner = f"owned by {named(d(), b['owner_id'])}" if b["owner_id"] else "with no owner on file"
            sentence = f"{b['name']}, {owner}: {use[0]}. It reads {reads}."
            if not b["owner_id"]:
                mark = "owner missing"
            else:
                mark = "in use" if use[1] else "unused"
            rows.append(measure(bid, b["name"], mark, sentence, log["id"], reads=list(b["reads"])))
        facts = [("workspace", r["workspace"]), ("window", f"the {r['window_days']} days before the review"),
                 ("dashboards", str(len(r["dashboards"]))), ("opened", long_time(r["opened_at"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today), facts, rows,
            decision_note="The system retires nothing and deletes nothing: the BI lead decides and the owners confirm.")}

    @reg(app, "get", "/retirement-reviews/rules", "get_retirement_rules", "Get the rules of a dashboard retirement review",
         "Read the rules of a dashboard retirement review, DT-DR-1 to DT-DR-3, each with its id, title and words: use, "
         "owner and data sets. It judges no dashboard.")
    def get_retirement_rules():
        return listing(list(d().get("rp_retirement_rules", {}).values()),
                       sentence="The rules of a dashboard retirement review are DT-DR-1 to DT-DR-3.")

    @reg(app, "get", "/view-logs", "list_view_logs", "List the view logs of the dashboards",
         "List the view log of each dashboard: id, dashboard_id, published_on, last_viewed_on (null where never viewed) "
         "and views_90_days. No filter. It reads only.")
    def list_view_logs():
        items = list(d().get("rp_view_logs", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} view logs.")

    rid_p = Path(..., description="The retirement review's id, for example DTRV-301.")

    @reg(app, "get", "/retirement-reviews/{retirement_review_id}/review", "get_retirement_review",
         "Get one retirement review with every dashboard of its workspace measured",
         "Read one retirement review whole, in one call, with every dashboard of its workspace measured. First the "
         "review as opened: the workspace, its dashboards, the window in days, when, its status and, once "
         "decided on, approvals (the BI lead's, each waiting for the owner) and dashboard_decisions. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (workspace, window, dashboards, "
         "opened, status); and measures, one for each dashboard in the order of the workspace, each with the "
         "dashboard's id as the item, its name as the title, a standing in the words of the marks (in use, unused, "
         "owner missing), a sentence with its owner, its last view, its views and the tables it reads, and its view log "
         "as the source. A last view exactly at the end of the window is within it. The read deletes nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_retirement_review(retirement_review_id: str = rid_p):
        return whole(review_or_404(retirement_review_id))

    draft_operations(app, st, path="/retirement-reviews/{retirement_review_id}/retirement-lists",
                     id_name="retirement_review_id", id_example="DTRV-301",
                     record_or_404=review_or_404, review_of=whole,
                     field="retirement_drafts", label="retirement_lists", what="dashboard retirement list",
                     list_op="list_retirement_lists", save_op="save_retirement_list", for_whom="BI lead",
                     marks=MARKS, proposals=PROPOSALS, item_words="a dashboard", model_name="RetirementList",
                     unchanged="Every dashboard is unchanged; nothing is retired, hidden or deleted, and no owner is "
                               "written to.")
