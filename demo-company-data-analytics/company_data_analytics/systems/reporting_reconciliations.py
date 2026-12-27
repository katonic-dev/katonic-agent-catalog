"""Reporting and metrics, the reconciliations part: the reconciliation rules DT-RC-1 to DT-RC-6 and the reconciliation
requests. One read gives the gap between two reports' figures for the same measure split into its parts: filters,
timing, date basis, source table and definition, each with its size as the warehouse measured it, and what is left
unexplained. Nothing here rules which figure is right or changes a report.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time, month_name, usd
from ..seed_register import named
from ..seed_reporting_reconciliations import CAUSES, TOLERANCE
from .shared import draft_operations, measure, received_only, worked

MARKS = ("same", "differs", "explained", "unexplained")
PROPOSALS = ("for the analyst, part of the gap is not explained by any listed cause: trace it before ruling which "
             "figure is right",
             "for the analyst, rule which figure is right from the parts set out")
DRAFTS = {"reconciliation_drafts": "reconciliations"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("rp_reconciliations", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("reconciliation request", ident.strip().upper(),
                            "The reporting and metrics system holds no reconciliation request with that id. Nothing "
                            "else was looked up and nothing was saved.")
        return r

    def signed(v: float) -> str:
        return ("+" if v > 0 else "-" if v < 0 else "") + usd(abs(v))

    def words(key: str, h: dict) -> str:
        if key == "filters":
            return f"with the filter {', '.join(h['filters'])}" if h["filters"] else "with no filter"
        if key == "table":
            return f"from {table_words(d(), h['table'])}"
        if key == "date_basis":
            return f"by {h['date_basis']}"
        if key == "expression":
            return f"as {h['expression']}"
        return h[key]

    def whole(r: dict) -> dict:
        a, b = r["report_a"], r["report_b"]
        na, nb = (d()["rp_dashboards"][x["dashboard_id"]] for x in (a, b))
        gap = round(b["figure"] - a["figure"], 2)
        rows, explained = [], 0.0
        for rule, title, key in CAUSES:
            if words(key, a) == words(key, b):
                rows.append(measure(rule, title, "same", f"Both reports read the measure {words(key, a)}.", r["id"]))
                continue
            part = r["effects"].get(key, 0.0)
            explained += part
            rows.append(measure(rule, title, "differs",
                                f"{a['dashboard_id']} reads the measure {words(key, a)}, and {b['dashboard_id']} "
                                f"{words(key, b)}: a part of {signed(part)} of the gap, as the warehouse measured it.",
                                r["id"], part=part))
        left = round(gap - explained, 2)
        if abs(left) <= TOLERANCE:
            exact = f", exactly the USD {TOLERANCE:.2f} allowed, which is explained" if abs(left) == TOLERANCE else ""
            rows.append(measure("DT-RC-6", "Unexplained", "explained",
                                f"The parts come to {signed(explained)} of a gap of {signed(gap)}, leaving "
                                f"{signed(left)}{exact}.", r["id"], left=left))
        else:
            rows.append(measure("DT-RC-6", "Unexplained", "unexplained",
                                f"The parts come to {signed(explained)} of a gap of {signed(gap)}, leaving "
                                f"{signed(left)} that no listed cause explains.", r["id"], left=left))
        m = d()["rp_metrics"][r["measure"]]
        facts = [("measure", f"{m['id']} {m['name']}, {month_name(r['month'])}"),
                 ("report A", f"{a['dashboard_id']} {na['name']}: {usd(a['figure'])}"),
                 ("report B", f"{b['dashboard_id']} {nb['name']}: {usd(b['figure'])}"),
                 ("gap", f"{signed(gap)}, B less A"), ("asked by", named(d(), r["asked_by"])),
                 ("asked", long_time(r["asked_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system rules on neither figure and changes no report: the analyst rules.")}

    @reg(app, "get", "/reconciliations/rules", "get_reconciliation_rules", "Get the rules of a report reconciliation",
         "Read the rules of a report figure reconciliation, DT-RC-1 to DT-RC-6, each with its id, title and words: "
         "filters, timing, date basis, source table, definition and unexplained. It judges no request.")
    def get_reconciliation_rules():
        return listing(list(d().get("rp_reconciliation_rules", {}).values()),
                       sentence="The rules of a report figure reconciliation are DT-RC-1 to DT-RC-6.")

    rid_p = Path(..., description="The reconciliation request's id, for example DTRC-501.")

    @reg(app, "get", "/reconciliations/{reconciliation_id}/review", "get_reconciliation_review",
         "Get one reconciliation request with its gap split into parts",
         "Read one reconciliation request whole, in one call, with its gap split into parts. First the request as "
         "raised: the measure, the month, the two reports, how each reads the measure (table, expression, filters, "
         "timing, date basis) and its figure, and the effect of each difference as the warehouse measured it. Then, "
         "under added_by_the_company: the day of the review; the facts the reply opens with (measure, report A, report "
         "B, gap, asked by, asked, status); and measures, one for each rule DT-RC-1 to DT-RC-6 in order, each with a "
         "standing in the words of the marks (same, differs, explained, unexplained), a sentence and a source. What is "
         "left of the gap within USD 1.00 either way, exactly that included, is explained. The read rules on neither "
         "figure. An id the system does not hold answers 404 with the id written out.")
    def get_reconciliation_review(reconciliation_id: str = rid_p):
        return whole(request_or_404(reconciliation_id))

    draft_operations(app, st, path="/reconciliations/{reconciliation_id}/drafts", id_name="reconciliation_id",
                     id_example="DTRC-501", record_or_404=request_or_404, review_of=whole,
                     field="reconciliation_drafts",
                     label="reconciliations", what="report figure reconciliation", list_op="list_reconciliations",
                     save_op="save_reconciliation", for_whom="analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a rule of the reconciliation", model_name="Reconciliation",
                     unchanged="Both reports are unchanged, and neither figure is ruled right.")
