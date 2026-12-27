"""Data warehouse, the costs part: the breakdown rules DT-CB-1 to DT-CB-5, the billing months, the compute usage of the
query history and the scheduled dashboard refreshes. One read gives the whole breakdown of a month: spend by team and by
workload, the top cost drivers, the change from the month before and the savings options. Nothing here resizes or
suspends a pool, or changes a refresh.
"""

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, month_name, percent, usd
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("attributed", "not attributed", "listed", "steady", "risen", "options found", "none found")
PROPOSALS = ("for the data platform owner, spend on an account with no team on file: name its team before the breakdown "
             "is shared",
             "for the data platform owner, weigh the savings options",
             "for the data platform owner, look into the spend that rose",
             "for the data platform owner, nothing in the month's spend to act on")
DRAFTS = {"breakdown_drafts": "cost_breakdowns"}


NUMBERS = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")


def counted(n: int, one: str, many: str) -> str:
    """A count that opens a sentence: One line, Two lines."""
    return f"{NUMBERS[n] if n < len(NUMBERS) else n} {one if n == 1 else many}"


def upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def cents(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def month_or_404(ident: str) -> dict:
        b = d().get("wh_billing_months", {}).get(ident.strip().upper())
        if b is None:
            raise not_found("billing month", ident.strip().upper(),
                            "The data warehouse holds no billing month with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return b

    def pool_words(pid) -> str:
        p = d().get("wh_pools", {}).get(pid)
        return f"{pid} {p['name']}" if p else str(pid)

    def usage_of(month: str) -> list:
        return [u for u in d().get("wh_usage", {}).values() if u["month"] == month]

    def key(u: dict) -> tuple:
        return (u["team_id"], u["account"], u["workload"], u["pool_id"])

    def team_words(u: dict) -> str:
        if u["team_id"]:
            return named(d(), u["team_id"])
        return f"the account {u['account']}, which has no team on file,"

    def line_words(u: dict) -> str:
        if u["workload"] == "idle time":
            return f"the idle time of {pool_words(u['pool_id'])}"
        who = named(d(), u["team_id"]) if u["team_id"] else f"the account {u['account']}"
        return f"{who}, {u['workload']} on {pool_words(u['pool_id'])}"

    def money(credits, price) -> Decimal:
        return cents(Decimal(str(credits)) * Decimal(str(price)))

    def share(part, whole) -> str:
        return f"{percent(part, whole)}%"

    def by_team(lines: list, price, total) -> dict:
        teams: dict = {}
        for u in lines:
            if u["workload"] == "idle time":
                continue
            k = u["team_id"] or ("account", u["account"])
            teams.setdefault(k, {"words": team_words(u), "credits": 0, "none": not u["team_id"]})
            teams[k]["credits"] += u["credits"]
        idle = sum(u["credits"] for u in lines if u["workload"] == "idle time")
        rows = sorted(teams.values(), key=lambda t: -t["credits"])
        said = [f"{t['words']} {usd(money(t['credits'], price))} ({share(t['credits'], total)})" for t in rows]
        said.append(f"the idle time of the pools, which no team ran, {usd(money(idle, price))} ({share(idle, total)})")
        missing = [t for t in rows if t["none"]]
        return measure("DT-CB-1", "Spend by team", "not attributed" if missing else "attributed",
                       "; ".join(said) + "." + ("" if missing else " Every query was run by an account with a team on "
                                                                     "file."), "the query history")

    def by_workload(lines: list, price, total) -> dict:
        work: dict = {}
        for u in lines:
            work[u["workload"]] = work.get(u["workload"], 0) + u["credits"]
        said = [f"{w} {usd(money(c, price))} ({share(c, total)})" for w, c in sorted(work.items(), key=lambda x: -x[1])]
        return measure("DT-CB-2", "Spend by workload", "listed", upper_first("; ".join(said)) + ".", "the query history")

    def drivers(lines: list, price, total) -> dict:
        top = sorted(lines, key=lambda u: -u["credits"])[:3]
        said = [f"{line_words(u)}, {usd(money(u['credits'], price))} ({share(u['credits'], total)})" for u in top]
        return measure("DT-CB-3", "The top cost drivers", "listed",
                       "The three costliest lines of the month: " + "; ".join(said) + ".", "the query history")

    def change(b: dict, lines: list, before: list, price) -> dict:
        now_c = sum(u["credits"] for u in lines)
        was_c = sum(u["credits"] for u in before)
        prev = month_name(period_before(b["month"]))
        change_pct = percent(now_c - was_c, was_c)
        opening = (f"The compute spend of {month_name(b['month'])} was {usd(money(now_c, price))}, against "
                   f"{usd(money(was_c, price))} in {prev}, a change of {'+' if change_pct >= 0 else ''}{change_pct}%.")
        was = {key(u): u["credits"] for u in before}
        risen, exactly = [], []
        for u in lines:
            old = was.get(key(u), 0)
            rise = money(u["credits"] - old, price)
            if not old:
                if money(u["credits"], price) > 250:
                    risen.append(f"{line_words(u)}, new in the month, {usd(money(u['credits'], price))}")
                continue
            more = 4 * (u["credits"] - old) > old
            if more and rise > 250:
                risen.append(f"{line_words(u)}, from {usd(money(old, price))} to {usd(money(u['credits'], price))} "
                             f"(+{percent(u['credits'] - old, old)}%)")
            elif 4 * (u["credits"] - old) == old and rise > 0:
                exactly.append(f"{line_words(u)} rose by exactly 25 percent, from {usd(money(old, price))} to "
                               f"{usd(money(u['credits'], price))}, which does not count")
        said = [opening]
        if risen:
            said.append(f"{counted(len(risen), 'line', 'lines')} rose by more than 25 percent and by more than USD 250: "
                        + "; ".join(risen) + ".")
        else:
            said.append("No line rose by more than 25 percent and by more than USD 250.")
        if exactly:
            said.append(upper_first("; ".join(exactly)) + ".")
        return measure("DT-CB-4", "The change from last month", "risen" if risen else "steady", " ".join(said),
                       f"the query history of {month_name(b['month'])} and {prev}")

    def options(b: dict, lines: list, price) -> dict:
        found, saving, notes = [], Decimal("0"), []
        for u in sorted((u for u in lines if u["workload"] == "idle time"), key=lambda u: u["pool_id"]):
            pool_total = sum(x["credits"] for x in lines if x["pool_id"] == u["pool_id"])
            if u["credits"] * 10 > pool_total:
                save = cents((Decimal(u["credits"]) - Decimal(pool_total) / 10) * Decimal(str(price)))
                saving += save
                found.append(f"the idle time of {pool_words(u['pool_id'])} cost {usd(money(u['credits'], price))}, "
                             f"{share(u['credits'], pool_total)} of the pool's cost of {usd(money(pool_total, price))}, "
                             f"above 10 percent, with its auto-suspend set to {u['auto_suspend_minutes']} minutes: "
                             f"shortening the auto-suspend would save up to {usd(save)}, the idle cost above 10 percent "
                             "of the pool's cost")
            elif u["credits"] * 10 == pool_total:
                notes.append(f"The idle time of {pool_words(u['pool_id'])} cost exactly 10 percent of the pool's cost, "
                             f"{usd(money(u['credits'], price))} of {usd(money(pool_total, price))}, which does not "
                             "count.")
        for h in sorted((h for h in d().get("wh_refreshes", {}).values() if h["month"] == b["month"]),
                        key=lambda h: h["dashboard_id"]):
            if h["every_minutes"] < 60 and h["opens"] < h["refreshes"]:
                save = cents(money(h["credits"], price) * (1 - Decimal(h["every_minutes"]) / 60))
                saving += save
                board = d().get("rp_dashboards", {}).get(h["dashboard_id"], {})
                found.append(f"{h['dashboard_id']} {board.get('name', '')} was refreshed every {h['every_minutes']} "
                             f"minutes, {h['refreshes']:,} times in the month, and opened {h['opens']} times, at a cost of "
                             f"{usd(money(h['credits'], price))}: refreshing it once an hour would save {usd(save)}")
        if found:
            text = (f"{counted(len(found), 'option', 'options')}, {usd(saving)} in all: " + "; ".join(found) + ".")
            return measure("DT-CB-5", "The savings options", "options found", " ".join([text] + notes),
                           "the warehouse settings and the dashboard refreshes", saving=float(saving))
        return measure("DT-CB-5", "The savings options", "none found",
                       " ".join(notes + ["No pool's idle time cost more than 10 percent of the pool's cost, and no "
                                         "dashboard was refreshed more often than once an hour: no option is found."]),
                       "the warehouse settings and the dashboard refreshes")

    def period_before(month: str) -> str:
        year, m = (int(x) for x in month.split("-"))
        return f"{year - 1:04d}-12" if m == 1 else f"{year:04d}-{m - 1:02d}"

    def whole(b: dict) -> dict:
        price = b["price_per_credit"]
        lines = usage_of(b["month"])
        before = usage_of(period_before(b["month"]))
        total = sum(u["credits"] for u in lines)
        rows = [by_team(lines, price, total), by_workload(lines, price, total), drivers(lines, price, total),
                change(b, lines, before, price), options(b, lines, price)]
        facts = [("month", month_name(b["month"])),
                 ("compute spend", f"{usd(money(total, price))} for {total:,} credits at {usd(price)} a credit"),
                 ("bill closed", long_time(b["closed_at"])), ("status", b["status"])]
        return {**received_only(b, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system resizes no pool, suspends nothing and changes no refresh: the data platform "
                          "owner decides.")}

    @reg(app, "get", "/cost-breakdown/rules", "get_cost_breakdown_rules", "Get the rules of a cost breakdown",
         "Read the rules of a monthly cost breakdown, DT-CB-1 to DT-CB-5, each with its id, title and words: spend by "
         "team, spend by workload, the top cost drivers, the change from last month and the savings options. It judges "
         "no month.")
    def get_cost_breakdown_rules():
        return listing(list(d().get("wh_cost_rules", {}).values()),
                       sentence="The rules of a cost breakdown are DT-CB-1 to DT-CB-5.")

    @reg(app, "get", "/billing-months", "list_billing_months", "List the billing months",
         "List the billing months opened for review: id, month (as year and month), price_per_credit, closed_at and "
         "status. No filter. It reads only.")
    def list_billing_months():
        items = list(d().get("wh_billing_months", {}).values())
        return listing([{k: v for k, v in b.items() if not k.endswith("_drafts")} for b in items],
                       sentence=f"The warehouse holds {len(items)} billing months.")

    @reg(app, "get", "/compute-usage", "list_compute_usage", "List the compute usage of the query history",
         "List the compute usage of the query history by month: id, month, team_id (a department, or null), account (an "
         "account with no team on file, or null), workload (pipeline load, dashboard refresh, ad hoc query, model "
         "training or idle time), pool_id, credits, and auto_suspend_minutes, the pool's setting of the month, on the "
         "idle time lines. No filter. It reads only.")
    def list_compute_usage():
        items = list(d().get("wh_usage", {}).values())
        return listing(items, sentence=f"The query history holds {len(items)} lines of usage.")

    @reg(app, "get", "/dashboard-refreshes", "list_dashboard_refreshes", "List the scheduled dashboard refreshes",
         "List the scheduled dashboard refreshes by month: id, month, dashboard_id, every_minutes, refreshes (how many "
         "times it was refreshed in the month), opens (how many times it was opened) and credits. No filter. It reads "
         "only.")
    def list_dashboard_refreshes():
        items = list(d().get("wh_refreshes", {}).values())
        return listing(items, sentence=f"The warehouse holds {len(items)} lines of scheduled refreshes.")

    bid_p = Path(..., description="The billing month's id, for example DTC-310.")

    @reg(app, "get", "/billing-months/{billing_month_id}/review", "get_billing_month_review",
         "Get one billing month with its cost breakdown worked out",
         "Read one billing month whole, in one call, with its cost breakdown worked out. First the billing month as "
         "closed: the month, the price per credit, when the bill was closed and its status. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (month, compute spend, bill "
         "closed, status); and measures, one for each rule DT-CB-1 to DT-CB-5 in order, each with a standing in the words "
         "of the marks (attributed, not attributed, listed, steady, risen, options found, none found), a sentence and a "
         "source: spend by team and by workload, the top cost drivers, the change from the month before and the savings "
         "options. A rise of exactly 25 percent and an idle cost of exactly 10 percent do not count. The read resizes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_billing_month_review(billing_month_id: str = bid_p):
        return whole(month_or_404(billing_month_id))

    draft_operations(app, st, path="/billing-months/{billing_month_id}/breakdowns", id_name="billing_month_id",
                     id_example="DTC-310", record_or_404=month_or_404, review_of=whole, field="breakdown_drafts",
                     label="cost_breakdowns", what="cost breakdown", list_op="list_cost_breakdowns",
                     save_op="save_cost_breakdown", for_whom="data platform owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a rule of the breakdown", model_name="CostBreakdown",
                     unchanged="The bill, the pools and their settings are unchanged; nothing is resized, suspended or "
                               "rescheduled.")
