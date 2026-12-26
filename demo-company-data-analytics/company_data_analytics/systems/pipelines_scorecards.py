"""Pipelines and data quality, the scorecards part: the scorecard rules DT-QS-1 to DT-QS-4, the monthly check tallies
and the scorecard requests. One read gives the whole scorecard of a domain's month: each quality dimension's pass rate
against the target and its trend against the quarter before, and each quality incident of the domain still open with
its age. Nothing here changes a check, a threshold or an incident.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time, month_name, one_place, percent
from ..seed_register import named
from ..seed_pipelines_scorecards import DIMENSIONS, TARGET
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("meets target", "below target", "no checks", "open incident")
PROPOSALS = ("for the domain owner and the chief data officer, review each dimension below its target",
             "for the domain owner and the chief data officer, name the checks a dimension with none should have",
             "for the domain owner and the chief data officer, follow up each open incident with the data engineer",
             "for the domain owner and the chief data officer, review the scorecard: every dimension meets its target "
             "and no incident is open")
DRAFTS = {"scorecard_drafts": "quality_scorecards"}


def _points(v: float) -> str:
    return f"{v:.1f} point" + ("" if v == 1.0 else "s")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def scorecard_or_404(ident: str) -> dict:
        s = d().get("pi_scorecards", {}).get(ident.strip().upper())
        if s is None:
            raise not_found("quality scorecard", ident.strip().upper(),
                            "The pipelines and data quality system holds no quality scorecard with that id. Nothing "
                            "else was looked up and nothing was saved.")
        return s

    def quarter_of(period: str) -> list:
        y, m = (int(x) for x in period.split("-"))
        out = []
        for _ in range(3):
            m -= 1
            if m < 1:
                y, m = y - 1, 12
            out.append(f"{y:04d}-{m:02d}")
        return out

    def domain_of_incident(i: dict) -> str:
        m = d()["pi_monitors"][i["monitor_id"]]
        return d()["ca_tables"][m["table_id"]]["domain_id"]

    def whole(s: dict) -> dict:
        tallies = [t for t in d().get("pi_check_tallies", {}).values() if t["domain_id"] == s["domain_id"]]
        quarter = quarter_of(s["period"])
        rows = []
        for dim in DIMENSIONS:
            month = [t for t in tallies if t["dimension"] == dim and t["period"] == s["period"]]
            before = [t for t in tallies if t["dimension"] == dim and t["period"] in quarter]
            runs, passed = sum(t["runs"] for t in month), sum(t["passed"] for t in month)
            q_runs, q_passed = sum(t["runs"] for t in before), sum(t["passed"] for t in before)
            ids = join(t["id"] for t in month + before)
            item, title = dim[0].upper() + dim[1:], "pass rate"
            if not runs:
                rows.append(measure(item, title, "no checks",
                                    f"No {dim} check ran in {month_name(s['period'])}, so the dimension has no pass "
                                    f"rate.", ids))
                continue
            rate = percent(passed, runs)
            standing = "meets target" if rate >= TARGET else "below target"
            exact = ", exactly on the target, which meets it" if rate == TARGET else ""
            if q_runs:
                q_rate = percent(q_passed, q_runs)
                move = one_place(rate - q_rate)
                trend = "up" if move >= 1.0 else "down" if move <= -1.0 else "steady"
                against = (f"Against {q_rate:.1f}% ({q_passed:,} of {q_runs:,}) over {month_name(quarter[2])} to "
                           f"{month_name(quarter[0])}, it is {trend}"
                           + (f", {_points(abs(move))} {'higher' if move > 0 else 'lower'}" if move else
                              ", with no change") + ".")
            else:
                trend, against = "not set", "No check ran in the quarter before, so there is no trend."
            rows.append(measure(item, title, standing,
                                f"{passed:,} of {runs:,} {dim} check runs passed in {month_name(s['period'])}: "
                                f"{rate:.1f}% against a target of {TARGET:.1f}%{exact}. {against}", ids,
                                rate=rate, trend=trend))
        incidents = sorted((i for i in d().get("pi_quality_incidents", {}).values()
                            if domain_of_incident(i) == s["domain_id"] and i["status"].startswith("open")),
                           key=lambda i: i["opened_at"])
        today = st.settings.company_today.isoformat()
        for i in incidents:
            m = d()["pi_monitors"][i["monitor_id"]]
            age = days_between(i["opened_at"], today)
            rows.append(measure(i["id"], f"from {m['id']}", "open incident",
                                f"{i['id']}, from the monitor {m['id']} on {m['table_id']}, was opened "
                                f"{long_time(i['opened_at'])} and is {i['status']}: " + (
                                    "opened on the day of the scorecard." if age == 0 else
                                    f"{age} day{'' if age == 1 else 's'} old on the day of the scorecard."),
                                i["id"], age=age))
        dom = d()["ca_domains"][s["domain_id"]]
        facts = [("domain", f"{dom['id']} {dom['name']}"), ("domain owner", named(d(), dom["owner_id"])),
                 ("month", month_name(s["period"])),
                 ("quarter before", f"{month_name(quarter[2])} to {month_name(quarter[0])}"),
                 ("open incidents", str(len(incidents))), ("opened", long_time(s["opened_at"])),
                 ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(today), facts, rows,
            decision_note="The system changes no check, threshold or incident: the domain owner and the chief data "
                          "officer review.")}

    @reg(app, "get", "/quality-scorecards/rules", "get_scorecard_rules", "Get the rules of a data quality scorecard",
         "Read the rules of a data quality scorecard, DT-QS-1 to DT-QS-4, each with its id, title and words: pass rate, "
         "trend, no checks and open incidents. It judges no scorecard.")
    def get_scorecard_rules():
        return listing(list(d().get("pi_scorecard_rules", {}).values()),
                       sentence="The rules of a data quality scorecard are DT-QS-1 to DT-QS-4.")

    @reg(app, "get", "/check-tallies", "list_check_tallies", "List the monthly tallies of the quality checks",
         "List the monthly tallies of the quality checks: id, domain_id, dimension (completeness, validity, uniqueness, "
         "timeliness), period (YYYY-MM), runs and passed. No filter. It reads only.")
    def list_check_tallies():
        items = list(d().get("pi_check_tallies", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} monthly check tallies.")

    sid_p = Path(..., description="The quality scorecard's id, for example DTSC-801.")

    @reg(app, "get", "/quality-scorecards/{scorecard_id}/review", "get_quality_scorecard_review",
         "Get one quality scorecard with each dimension and each open incident measured",
         "Read one data quality scorecard whole, in one call, with each quality dimension of its domain's month and each "
         "open quality incident measured. First the scorecard as opened: the domain, the month, when and its status. "
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (domain, domain owner, "
         "month, quarter before, open incidents, opened, status); and measures, first one for each quality dimension "
         "(completeness, validity, uniqueness, timeliness), then one for each open incident, oldest first, each with "
         "the dimension or the incident as the item, a title, a standing in the words of the marks (meets target, below "
         "target, no checks, open incident), a sentence and a source. A pass rate exactly on the target of 98.0% meets "
         "it; a move of exactly 1.0 point is a trend. The read changes nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_quality_scorecard_review(scorecard_id: str = sid_p):
        return whole(scorecard_or_404(scorecard_id))

    draft_operations(app, st, path="/quality-scorecards/{scorecard_id}/drafts", id_name="scorecard_id",
                     id_example="DTSC-801", record_or_404=scorecard_or_404, review_of=whole, field="scorecard_drafts",
                     label="quality_scorecards", what="data quality scorecard", list_op="list_quality_scorecards",
                     save_op="save_quality_scorecard", for_whom="domain owner and the chief data officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a quality dimension or an open incident",
                     model_name="QualityScorecard",
                     unchanged="Every check, threshold and incident is unchanged.")
