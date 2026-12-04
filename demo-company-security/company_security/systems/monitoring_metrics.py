"""Security monitoring, the metrics part: the metric rules SE-OM-1 to SE-OM-5, the case log and the reporting periods.
One read works out the operational metrics of a period from the case log: volume, dispositions, time to triage, time to
close and the backlog, each reported or measured against its target. Nothing here changes a case or a target.
"""

from statistics import median

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, one_place, percent
from ..seed_monitoring_metrics import AGED_DAYS, CLOSE_TARGET_HOURS, TRIAGE_TARGET_MINUTES
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("target missed", "target met", "reported")
PROPOSALS = (
    "for the security operations lead, say what is done about each metric marked target missed before the report goes "
    "out",
    "for the security operations lead, send the report: every target is met")
DRAFTS = {"report_drafts": "metrics_reports"}
ORDER = ("true positive", "benign", "false positive")


def number(value) -> str:
    v = one_place(value)
    return str(int(v)) if v == int(v) else str(v)


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def period_or_404(ident: str) -> dict:
        r = d().get("mo_metric_periods", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("reporting period", ident.strip().upper(),
                            "Security monitoring holds no reporting period with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def whole(p: dict) -> dict:
        log = sorted(d()["mo_case_log"].values(), key=lambda c: (c["opened_on"], int(c["id"].split("-")[1])))
        start, end = p["from_on"], p["to_on"]
        mine = [c for c in log if start <= c["opened_on"] <= end]
        closed = [c for c in mine if c["closed_on"] is not None and c["closed_on"] <= end]
        backlog = [c for c in log if c["opened_on"] <= end and (c["closed_on"] is None or c["closed_on"] > end)]
        src = f"{mine[0]['id']} to {mine[-1]['id']}" if mine else p["id"]
        rows = [measure("SE-OM-1", "Volume", "reported",
                        f"{plural(len(mine), 'case')} opened in the period, {len(closed)} of them closed and "
                        f"{len(mine) - len(closed)} still open at its end.", src, opened=len(mine))]
        if closed:
            parts = [f"{n} {name} ({number(percent(n, len(closed)))}%)"
                     for name in ORDER if (n := sum(1 for c in closed if c["disposition"] == name))]
            rows.append(measure("SE-OM-2", "Dispositions", "reported",
                                f"Of {plural(len(closed), 'closed case')}: {join(parts)}.", src))
        else:
            rows.append(measure("SE-OM-2", "Dispositions", "reported", "No case of the period is closed.", src))
        if mine:
            mid = median(c["minutes_to_triage"] for c in mine)
            edge = ", exactly the target" if mid == TRIAGE_TARGET_MINUTES else ""
            ok = mid <= TRIAGE_TARGET_MINUTES
            rows.append(measure("SE-OM-3", "Time to triage", "target met" if ok else "target missed",
                                f"The median time from alert to triage is {number(mid)} minutes over "
                                f"{plural(len(mine), 'case')}{edge}; the target is {TRIAGE_TARGET_MINUTES} minutes. "
                                f"The longest was {max(c['minutes_to_triage'] for c in mine)} minutes.", src,
                                median_minutes=mid))
        if closed:
            mid = median(c["hours_to_close"] for c in closed)
            edge = ", exactly the target" if mid == CLOSE_TARGET_HOURS else ""
            ok = mid <= CLOSE_TARGET_HOURS
            rows.append(measure("SE-OM-4", "Time to close", "target met" if ok else "target missed",
                                f"The median time from opening to closing is {number(mid)} hours over "
                                f"{plural(len(closed), 'closed case')}{edge}; the target is {CLOSE_TARGET_HOURS} "
                                f"hours. The longest was {max(c['hours_to_close'] for c in closed)} hours.", src,
                                median_hours=mid))
        aged = [c for c in backlog if days_between(c["opened_on"], end) > AGED_DAYS]
        on_edge = [c for c in backlog if days_between(c["opened_on"], end) == AGED_DAYS]
        if not backlog:
            rows.append(measure("SE-OM-5", "Backlog", "target met",
                                "No case is open at the end of the period.", p["id"], open=0, aged=0))
        else:
            def age(c):
                n = days_between(c["opened_on"], end)
                return f"{plural(n, 'day')} before the end" if n else "the last day of the period"

            listed = join(f"{c['id']} (opened {long_date(c['opened_on'])}, {age(c)})" for c in backlog)
            edge = (f" {join(c['id'] for c in on_edge)} {'was' if len(on_edge) == 1 else 'were'} opened exactly "
                    f"{AGED_DAYS} days before the end, which is not older." if on_edge else "")
            tail = (f"{plural(len(aged), 'case')} older than {AGED_DAYS} days: {join(c['id'] for c in aged)}."
                    if aged else f"None is older than {AGED_DAYS} days.")
            rows.append(measure("SE-OM-5", "Backlog", "target missed" if aged else "target met",
                                f"{plural(len(backlog), 'case')} open at the end of the period: {listed}. {tail}{edge}",
                                join(c["id"] for c in backlog), open=len(backlog), aged=len(aged)))
        facts = [("period", f"{long_date(start)} to {long_date(end)}"), ("cases opened", str(len(mine))),
                 ("targets missed", str(sum(1 for m in rows if m["standing"] == "target missed")))]
        return {**received_only(p, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system changes no case and no target: the security operations lead decides what the "
                          "report says is done.")}

    @reg(app, "get", "/metric-periods/rules", "get_metric_rules", "Get the operational metric rules",
         "Read the metric rules SE-OM-1 to SE-OM-5 of the security operations standard, each with its id, title and "
         "words, with the targets for time to triage, time to close and the age of the backlog. It works out no "
         "metric.")
    def get_metric_rules():
        return listing(list(d().get("mo_metric_rules", {}).values()),
                       triage_target_minutes=TRIAGE_TARGET_MINUTES, close_target_hours=CLOSE_TARGET_HOURS,
                       aged_days=AGED_DAYS,
                       sentence="The metric rules are SE-OM-1 to SE-OM-5: triage in 30 minutes, close in 24 hours, "
                                "no open case older than 7 days.")

    pid_p = Path(..., description="The reporting period's id, for example SEMP-9951.")

    @reg(app, "get", "/metric-periods/{period_id}/metrics", "get_period_metrics",
         "Get one reporting period with each operational metric worked out",
         "Read one reporting period whole, in one call, with each operational metric worked out from the case log. "
         "First the period as held: its first and last day. Then, under added_by_the_company: the day of the review; "
         "the facts the reply opens with (period, cases opened, targets missed); and measures, one for each metric "
         "SE-OM-1 to SE-OM-5 (volume, dispositions, time to triage, time to close, backlog), each with a standing in "
         "the words of the marks (target missed, target met, reported), a sentence with the figures, a source and the "
         "facts. A median exactly at its target meets it, and a case opened exactly 7 days before the end of the "
         "period is not older than 7 days. The read changes nothing. An id the system does not hold answers 404 with "
         "the id written out.")
    def get_period_metrics(period_id: str = pid_p):
        return whole(period_or_404(period_id))

    draft_operations(app, st, path="/metric-periods/{period_id}/reports", id_name="period_id",
                     id_example="SEMP-9951", record_or_404=period_or_404, field="report_drafts",
                     label="metrics_reports", what="metrics report", list_op="list_metrics_reports",
                     save_op="save_metrics_report", for_whom="security operations lead", marks=MARKS,
                     proposals=PROPOSALS, item_words="a metric", model_name="MetricsReport",
                     unchanged="The period and the case log are unchanged; no case and no target is changed.")
