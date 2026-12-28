"""Sales, part 3: the pipeline desk (sales/spec/03-pipeline-forecast-and-renewals.md).

Three agents read here, each started on a clock: Stalled Deal List (SD-1 to SD-9, an owner on the company's date, saved as
STL-<owner>-<date>), Forecast Preparation (FO-1 to FO-9, an owner and the quarter running, saved as FCS-<owner>-<quarter>)
and Renewal Preparation (RW-1 to RW-9, a maintenance subscription). For each case one read works out every rule; each is
saved as a draft. Nothing here contacts an owner or a customer, submits a forecast, changes a price or renews anything.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import HTTPException, Query

from ..common import Ctx, reg
from ..seed_registry import employee_of, named
from ..seed_sales_pipeline import (CALL_PERCENT, CASES_FOR_REVIEW, LATE_RECORD_DAYS, LOW_USE, NOTICE_WINDOW, STAGE_DAYS,
                                   UPLIFT_CAP, quarter_of)
from .sales_leads import NAMES, cap
from .sales_shared import (amt, c, case_operations, cents_of, days_between, dec, found, holder_in, join, long_date,
                           long_time, looked_for, measure, money, money_c, one, pct, plural, proposal_of, upper)

SD_MARKS = ("active", "stalled", "close date passed", "nothing found", "control point", "disagree", "rules silent")
SD_NONE = "for the sales director, nothing stalled"
SD_FOLLOW = "for the sales director, deals to follow up"
SD_CONTROL = "for the sales director, a control point first"
SD_DISAGREE = "for the sales director, the records disagree"
SD_SILENT = "for the sales director, the rules do not cover it"
SD_PROPOSALS = (SD_NONE, SD_FOLLOW, SD_CONTROL, SD_DISAGREE, SD_SILENT)

FO_MARKS = ("given", "met", "not met", "stands", "differs", "control point", "disagree", "rules silent")
FO_STANDS = "for the sales director, the call stands on the records"
FO_BACK = "back to the owner, the call differs from the records"
FO_CONTROL = "for the sales director, a control point first"
FO_DISAGREE = "for the sales director, the records disagree"
FO_SILENT = "for the sales director, the rules do not cover it"
FO_PROPOSALS = (FO_STANDS, FO_BACK, FO_CONTROL, FO_DISAGREE, FO_SILENT)

RW_MARKS = ("met", "within", "passed", "low use", "capped", "review", "nothing found", "control point", "disagree",
            "rules silent")
RW_AS_IS = "for the renewals manager, renew as it stands"
RW_REVIEW = "for the renewals manager, renew with a review"
RW_CONTROL = "for the renewals manager, a control point first"
RW_DISAGREE = "for the renewals manager, the records disagree"
RW_SILENT = "for the renewals manager, the rules do not cover it"
RW_PROPOSALS = (RW_AS_IS, RW_REVIEW, RW_CONTROL, RW_DISAGREE, RW_SILENT)


def owner_of(d: dict, ident) -> dict:
    eid = upper(ident)
    emp = employee_of(d, eid)
    if emp is None:
        raise HTTPException(404, f"No employee with id {eid}. The register holds no such owner. Nothing else was looked up "
                                 "and nothing was saved.")
    return emp


# ================================================================== agent 1: stalled deal list
def stalled_case(d: dict, ident, today: str) -> dict:
    text = upper(ident)
    m = re.fullmatch(r"(?:STL-)?(EMP-[0-9]{4})(?:-([0-9]{4}-[0-9]{2}-[0-9]{2}))?", text)
    emp = owner_of(d, m[1] if m else text)
    if m and m[2] and m[2] != today:
        raise HTTPException(409, f"A stalled deal list is prepared for the company's date, {today}; {m[2]} is not it. "
                                 "Nothing was read or saved.")
    return {"id": f"STL-{emp['id']}-{today}", "owner_id": emp["id"], "owner": named(d, emp["id"]), "date": today,
            "date_written_out": long_date(today)}


def stalled_deals(d: dict, case: dict, today: str) -> dict:
    rows = []
    opps = sorted((o for o in d.get("sl_opportunities", {}).values() if o["owner_id"] == case["owner_id"] and o["state"] == "open"),
                  key=lambda o: (o["close_date"], o["id"]))
    acts = list(d.get("sl_activities", {}).values())
    cal = list(d.get("sl_calendar_meetings", {}).values())
    listed = []
    for o in opps:
        acc = (d.get("sl_accounts", {}).get(o["account_id"]) or {}).get("name", o["account_id"])
        label = f"{o['id']}, {acc}"
        mine = sorted((a for a in acts if a.get("opportunity_id") == o["id"] and a["dated"] <= today), key=lambda a: a["dated"])
        last = mine[-1] if mine else None
        late = [a for a in mine if days_between(a["dated"], a["recorded_at"]) > LATE_RECORD_DAYS]
        meet = sorted((m for m in cal if m["opportunity_id"] == o["id"] and m["dated"] <= today), key=lambda m: m["dated"])
        limit = STAGE_DAYS.get(o["stage"])
        days = days_between(last["dated"], today) if last else None
        listed.append({"id": o["id"], "stage": o["stage"], "close_date": o["close_date"], "last_activity": last["id"] if last else None,
                       "days_since": days})
        head = f"{o['stage']}, close date {long_date(o['close_date'])}"
        if last:
            act = f"last activity {last['id']}, a {last['kind']}, on {long_date(last['dated'])}, {plural(days, 'day')} since"
        else:
            act = "no activity held"
        if limit is None:
            rows.append(measure(label, "SD-7", "rules silent",
                                f"{head}; {act}. The opportunity is {o['stage']} at the customer's request, and the rules hold "
                                "nothing on its days.", "the opportunity and its activities"))
            continue
        if late:
            a = late[-1]
            rows.append(measure(label, "SD-5", "control point",
                                f"{head}; {act}, against {limit} for {o['stage']}. {a['id']}, a {a['kind']} dated "
                                f"{long_date(a['dated'])}, was recorded on {long_time(a['recorded_at'])}, "
                                f"{plural(days_between(a['dated'], a['recorded_at']), 'day')} after its date. {NAMES}",
                                "the activities"))
            continue
        if meet and last and meet[-1]["dated"] != last["dated"]:
            m = meet[-1]
            dm = days_between(m["dated"], today)
            way = lambda n: "stalled" if n > limit else ("active, exactly the limit" if n == limit else "active")  # noqa: E731
            rows.append(measure(label, "SD-2, SD-6", "disagree",
                                f"{head}; by the activities {last['id']} on {long_date(last['dated'])}, {plural(days, 'day')}, "
                                f"{way(days)}; by the calendar's {m['id']} on {long_date(m['dated'])}, {plural(dm, 'day')}, "
                                f"{way(dm)}; the limit for {o['stage']} is {limit}. Neither is chosen.",
                                "the activities and the calendar"))
            continue
        if o["close_date"] < today:
            rows.append(measure(label, "SD-4", "close date passed",
                                f"{head}, which has passed; {act}, against {limit} for {o['stage']}.", "the opportunity"))
        elif days is None or days > limit:
            rows.append(measure(label, "SD-3", "stalled",
                                f"{head}; {act}, more than the limit of {limit} for {o['stage']}.", "the activities"))
        else:
            rows.append(measure(label, "SD-3", "active",
                                f"{head}; {act}" + (f", exactly the limit of {limit} for {o['stage']}, which is not stalled."
                                                    if days == limit else f", within the limit of {limit} for {o['stage']}."),
                                "the activities"))
    if not opps:
        rows.append(measure("Open opportunities", "SD-1", "nothing found",
                            f"{case['owner']} holds no open opportunity on {long_date(today)}.", "the opportunities"))
    proposal = proposal_of(rows, [(("rules silent",), SD_SILENT), (("disagree",), SD_DISAGREE),
                                  (("control point",), SD_CONTROL), (("stalled", "close date passed"), SD_FOLLOW)], SD_NONE)
    return {"rows": rows, "proposal": proposal, "opportunities": listed}


# ================================================================== agent 2: forecast preparation
def quarter_bounds(q: str) -> tuple[str, str]:
    year, n = int(q[:4]), int(q[-1])
    start = date(year, 3 * (n - 1) + 1, 1)
    end = (date(year + (n == 4), (3 * n) % 12 + 1, 1) - timedelta(days=1))
    return start.isoformat(), end.isoformat()


def forecast_case(d: dict, ident, today: str) -> dict:
    text = str(ident).strip().upper()
    body = text[4:] if text.startswith("FCS-") else text
    owner = body[:8]
    q = body[9:] if len(body) > 9 else ""
    running = quarter_of(date.fromisoformat(today))
    emp = owner_of(d, owner)
    if q in ("", "TODAY", "-"):
        q = running
    if q != running:
        raise HTTPException(409, f"A forecast is prepared for the quarter running, {running}; {q} is not it. Nothing was "
                                 "read or saved.")
    start, end = quarter_bounds(q)
    return {"id": f"FCS-{emp['id']}-{q}", "owner_id": emp["id"], "owner": named(d, emp["id"]), "quarter": q,
            "quarter_from": long_date(start), "quarter_to": long_date(end)}


def forecast(d: dict, case: dict, today: str) -> dict:
    rows = []
    start, end = quarter_bounds(case["quarter"])
    opps = [o for o in d.get("sl_opportunities", {}).values()
            if o["owner_id"] == case["owner_id"] and start <= o["close_date"] <= end]
    quota = d.get("sl_quotas", {}).get(f"QTA-{case['owner_id']}-{case['quarter']}")
    call = d.get("sl_forecast_calls", {}).get(f"CALL-{case['owner_id']}-{case['quarter']}")
    quotas = {}
    if quota:
        quotas[quota["id"]] = quota["amount"]
        if quota.get("letter") and c(quota["letter"]["amount"]) != c(quota["amount"]):
            quotas[quota["letter"]["id"]] = quota["letter"]["amount"]
    if not quotas:
        rows.append(measure("Quota", "FO-1", "not met", f"No quota record is held for {case['quarter']}.", "the quotas"))
    elif len(quotas) > 1:
        rows.append(measure("Quota", "FO-1, FO-8", "disagree",
                            "; ".join(f"by {k} {money(v)}" for k, v in quotas.items()).replace("by ", "By ", 1)
                            + ". Neither is chosen.", "the quota record and the quota letter"))
    else:
        rows.append(measure("Quota", "FO-1", "given", f"{list(quotas)[0]}: {money(list(quotas.values())[0])}.", "the quota record"))
    won = sorted((o for o in opps if o["state"] == "closed won"), key=lambda o: o["id"])
    won_c = sum(c(o["amount"]) for o in won)
    rows.append(measure("Closed won", "FO-2", "given",
                        (join(f"{o['id']} {money(o['amount'])}" for o in won) + f": {money_c(won_c)}.") if won else
                        "Nothing closed won in the quarter: USD 0.00.", "the opportunities"))
    commit = sorted((o for o in opps if o["state"] == "open" and o["forecast_category"] == "commit"), key=lambda o: o["id"])
    multi = [o for o in commit if (o.get("term_years") or 1) > 1]
    ways = {"whole": sum(c(o["amount"]) for o in commit)}
    if multi:
        ways["first year"] = sum(c(o["amount"]) // (o.get("term_years") or 1) if o in multi else c(o["amount"]) for o in commit)
    listing_text = join(f"{o['id']} {money(o['amount'])}" + (f" over {o['term_years']} years, {money_c(c(o['amount']) // o['term_years'])} "
                                                             "the first year" if o in multi else "") for o in commit)
    if multi:
        rows.append(measure("Commit", "FO-3, FO-9", "rules silent",
                            f"{listing_text}. {join(o['id'] for o in multi)} runs over several years, and the rules hold nothing "
                            f"on which value counts: the whole value {money_c(ways['whole'])}; the first year "
                            f"{money_c(ways['first year'])}.", "the opportunities"))
    else:
        rows.append(measure("Commit", "FO-3", "given", f"{listing_text or 'none'}: {money_c(ways['whole'])}.", "the opportunities"))
    early = [o for o in commit if o["stage"] != "negotiate"]
    rows.append(measure("Commit stages", "FO-3", "not met" if early else "met",
                        ("; ".join(f"{o['id']} is in commit at {o['stage']}, not negotiate" for o in early) + ".") if early else
                        "Every committed opportunity is at negotiate.", "the opportunities"))
    best = [o for o in opps if o["state"] == "open" and o["forecast_category"] == "best case"]
    pipe = [o for o in opps if o["state"] == "open" and o["forecast_category"] == "pipeline"]
    rows.append(measure("Best case and pipeline", "FO-4", "given",
                        f"Best case {money_c(sum(c(o['amount']) for o in best))}"
                        + (f" ({join(o['id'] for o in sorted(best, key=lambda o: o['id']))})" if best else "")
                        + f"; pipeline {money_c(sum(c(o['amount']) for o in pipe))}"
                        + (f" ({join(o['id'] for o in sorted(pipe, key=lambda o: o['id']))})" if pipe else "") + ".",
                        "the opportunities"))
    fc = {k: won_c + v for k, v in ways.items()}
    parts, marks = [], set()
    for wk, f in fc.items():
        for qk, qv in quotas.items():
            gap = c(qv) - f
            label = []
            if len(fc) > 1:
                label.append(f"the {wk} value")
            if len(quotas) > 1:
                label.append(f"by {qk}")
            pre = ((("with " + label[0]) if len(fc) > 1 else label[0]) + (" and " + label[1] if len(label) > 1 else "") + ": ") if label else ""
            parts.append(pre + f"forecast {money_c(f)}, " + (f"gap to the quota {money_c(gap)}" if gap >= 0 else
                                                              f"{money_c(-gap)} above the quota"))
    mark = "rules silent" if len(fc) > 1 else ("disagree" if len(quotas) > 1 else "given")
    rows.append(measure("Forecast and gap", "FO-5" + (", FO-9" if len(fc) > 1 else (", FO-8" if len(quotas) > 1 else "")), mark,
                        cap("; ".join(parts)) + ".", "the system's figures", forecast_by_way={k: amt(v) for k, v in fc.items()}))
    if not call:
        rows.append(measure("Call", "FO-6", "not met", f"No call is submitted for {case['quarter']}.", "the forecast calls"))
    else:
        res = {}
        for wk, f in fc.items():
            diff = c(call["amount"]) - f
            share = pct(abs(diff), f) if f else None
            res[wk] = ("differs" if share is None or dec(share) > dec(CALL_PERCENT) else "stands", diff, share)
        txt = "; ".join((f"against the {wk} value " if len(fc) > 1 else "against the forecast ")
                        + f"{money_c(fc[wk])}: {money_c(abs(diff))} {'above' if diff >= 0 else 'below'}, {share:.1f}%, "
                        + (f"exactly {CALL_PERCENT:.1f}%, which " if dec(share) == dec(CALL_PERCENT) else "") + r
                        for wk, (r, diff, share) in res.items())
        head = f"{call['id']}: {money(call['amount'])}, submitted on {long_time(call['submitted_at'])} by {named(d, call['submitted_by'])}; "
        if len({r for r, _, _ in res.values()}) > 1:
            rows.append(measure("Call", "FO-6, FO-9", "rules silent", head + txt + ".", "the forecast call"))
        elif call["submitted_by"] != case["owner_id"]:
            rows.append(measure("Call", "FO-6, FO-7", "control point",
                                head + txt + f"; the call was submitted by {named(d, call['submitted_by'])}, not the owner. {NAMES}",
                                "the forecast call"))
        else:
            rows.append(measure("Call", "FO-6", list(res.values())[0][0], head + txt + ".", "the forecast call"))
    proposal = proposal_of(rows, [(("rules silent",), FO_SILENT), (("disagree",), FO_DISAGREE),
                                  (("control point",), FO_CONTROL), (("not met", "differs"), FO_BACK)], FO_STANDS)
    return {"rows": rows, "proposal": proposal, "forecast_by_way": {k: amt(v) for k, v in fc.items()},
            "closed_won": amt(won_c), "quota_by_record": quotas}


# ================================================================== agent 3: renewal preparation
def notice_date(end: str, days: int) -> str:
    return (date.fromisoformat(end) - timedelta(days=days)).isoformat()


def renewal(d: dict, s: dict, today: str) -> dict:
    rows = []
    acc = d.get("sl_accounts", {}).get(s["account_id"]) or {}
    if s.get("running_month_to_month"):
        rows.append(measure("Term and notice", "RW-9", "rules silent",
                            f"The term ended on {long_date(s['term_end'])}, and the subscription has run month to month since, "
                            "with no new term; the rules hold nothing on it.", "the subscription"))
    else:
        ways = {"the subscription record": (s["term_end"], s["notice_days"])}
        sc = s.get("signed_contract")
        if sc and (sc["term_end"], sc["notice_days"]) != (s["term_end"], s["notice_days"]):
            ways[f"the signed contract's {sc['clause']}"] = (sc["term_end"], sc["notice_days"])
        res, parts = {}, []
        for k, (end, n) in ways.items():
            nd = notice_date(end, n)
            ahead = days_between(today, nd)
            res[k] = "passed" if ahead < 0 else ("within" if ahead <= NOTICE_WINDOW else "met")
            parts.append((f"by {k}: " if len(ways) > 1 else "") + f"ends {long_date(end)}, notice {n} days, notice date "
                         f"{long_date(nd)}" + (", today, in time" if ahead == 0 else
                                               (f", {ahead} days ahead, in the next 90 days" if 0 < ahead <= NOTICE_WINDOW else
                                                (f", {ahead} days ahead" if ahead > 0 else ", passed"))))
        mark = list(res.values())[0] if len(set(res.values())) == 1 and len(ways) == 1 else "disagree"
        rows.append(measure("Term and notice", "RW-1" + (", RW-7" if len(ways) > 1 else ""), mark,
                            cap("; ".join(parts)) + (". Neither is chosen." if len(ways) > 1 else "."), "the subscription"))
    rows.append(measure("Renewal type", "RW-2", "met", f"The subscription {s['renewal']}.", "the subscription"))
    u = s["usage"]
    rate = pct(u["visits_used"] * 100, u["visits_included"] * 100)
    low = dec(rate) < dec(LOW_USE)
    rows.append(measure("Usage", "RW-3", "low use" if low else "within",
                        f"{u['visits_used']} of {u['visits_included']} visits from {long_date(u['from'])} to {long_date(u['to'])}, "
                        f"{rate:.1f}%" + (", below 50.0%, low use." if low else
                                          (", exactly 50.0%, which is not low use." if dec(rate) == dec(LOW_USE) else "."))
                        , "the usage record"))
    ix = s["price_index"]
    capped = dec(ix["change_percent"]) > dec(UPLIFT_CAP)
    rise = UPLIFT_CAP if capped else ix["change_percent"]
    new_c = c(dec(s["yearly_price"]) * (1 + dec(rise) / 100))
    rows.append(measure("Price", "RW-4", "capped" if capped else "within",
                        f"{money(s['yearly_price'])} a year for {s['sites']} sites; the price index {ix['id']} gives "
                        f"{ix['change_percent']:.1f}%" + (f", capped at {UPLIFT_CAP:.1f}%" if capped else ", within the cap of 5.0%")
                        + f"; the new price {money_c(new_c)}.", "the subscription and the price index", new_price=amt(new_c)))
    cases = sorted((x for x in d.get("sl_support_cases", {}).values() if x["account_id"] == s["account_id"] and x["state"] == "open"),
                   key=lambda x: x["id"])
    mark = "review" if len(cases) >= CASES_FOR_REVIEW else ("met" if cases else "nothing found")
    rows.append(measure("Support cases", "RW-5", mark,
                        (f"{plural(len(cases), 'case')} open: " + "; ".join(f"{x['id']}, {x['about']}, opened {long_date(x['opened_on'])}"
                                                                         for x in cases)
                         + (", two or more, for review." if len(cases) >= CASES_FOR_REVIEW else ".")) if cases else
                        f"No support case is open on {acc.get('name')} ({s['account_id']}).", "the support cases"))
    late = [ch for ch in u.get("changes", []) if ch["by"] == acc.get("owner_id") and ch["on"] > u["closed_on"]]
    if late:
        ch = late[-1]
        rows.append(measure("Usage record", "RW-6", "control point",
                            f"The usage record closed on {long_date(u['closed_on'])}; {named(d, ch['by'])}, the account's owner, "
                            f"changed the visits used from {ch['from']} to {ch['to']} on {long_date(ch['on'])}. {NAMES}",
                            "the usage record"))
    else:
        rows.append(measure("Usage record", "RW-6", "nothing found",
                            f"No change to the usage record after it closed on {long_date(u['closed_on'])}.", "the usage record"))
    proposal = proposal_of(rows, [(("rules silent",), RW_SILENT), (("disagree",), RW_DISAGREE),
                                  (("control point",), RW_CONTROL), (("low use", "review"), RW_REVIEW)], RW_AS_IS)
    return {"rows": rows, "proposal": proposal, "usage_percent": rate, "new_price": amt(new_c)}


# ------------------------------------------------------------------ registration
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    case_operations(
        app, ctx, base="/owners", param="owner_id", example="EMP-3040", what="owner's stalled deal list",
        find=stalled_case, check=stalled_deals, drafts=("list_drafts", "stalled_deal_lists"), name="StalledDealList",
        name_field="opportunity", name_help="The opportunity the row is about, as the read names it: OPP-0000, the account; "
                                            "or Open opportunities where the owner holds none.",
        marks=SD_MARKS, proposals=SD_PROPOSALS, ops=("get_stalled_deals", "list_stalled_deal_lists", "save_stalled_deal_list"),
        read_path="stalled-deals", drafts_path="stalled-deal-lists", holder=holder_in("sl_stalled_lists"),
        read_help="Read one owner's open opportunities on the company's date, in one call, as the list STL-<owner>-<date>: "
                  "the owner from the register; under added_by_the_company each open opportunity in order of close date "
                  "with its stage, close date, last activity and the days since it, and rule_measures, one row for each "
                  "(SD-3: more than the stage's limit, qualify 21, propose 14, negotiate 10, is stalled, exactly the limit "
                  "is not; SD-4 a close date passed; SD-5 an activity recorded more than 7 days after its date, a control "
                  "point; SD-6 the activities and the calendar each way; SD-7 on hold, rules silent); then "
                  "proposal_the_rules_give. An owner not held answers 404; a list named for another date is refused with 409.",
        save_help="Save the stalled deal list of one owner for the sales director, as STL-<owner>-<date>: one row for each "
                  "measure the read gives, then the proposal. It contacts no one and changes no deal.",
        decider="The sales director decides what is followed up.")

    case_operations(
        app, ctx, base="/forecasts", param="forecast_id", example="FCS-EMP-3040-2026-Q4", what="forecast",
        find=forecast_case, check=forecast, drafts=("forecast_drafts", "forecast_preparations"), name="ForecastPreparation",
        name_field="figure_or_check", name_help="The figure or check the row is about: Quota, Closed won, Commit, Commit "
                                                "stages, Best case and pipeline, Forecast and gap, Call.",
        marks=FO_MARKS, proposals=FO_PROPOSALS,
        ops=("get_forecast_preparation", "list_forecast_preparations", "save_forecast_preparation"),
        read_path="preparation", drafts_path="preparations", holder=holder_in("sl_forecasts"),
        read_help="Read one owner's forecast for the quarter running, in one call, by its id FCS-<owner>-<quarter> (for "
                  "example FCS-EMP-3040-2026-Q4; FCS-<owner> alone, today or a hyphen for the quarter is the quarter "
                  "running): under added_by_the_company the quota by each record, closed won, commit each way, the forecast "
                  "each way, and rule_measures, one row each for the quota (FO-1, FO-8), closed won (FO-2), commit (FO-3, "
                  "FO-9), commit stages (FO-3), best case and pipeline (FO-4), forecast and gap (FO-5) and the call (FO-6: "
                  "more than 10.0% above or below the forecast differs, exactly 10.0% stands; FO-7 submitted by another "
                  "person, a control point); then proposal_the_rules_give. Another quarter is refused with 409.",
        save_help="Save the forecast preparation of one owner for the sales director, as FCS-<owner>-<quarter>: one row for "
                  "each measure the read gives, then the proposal. It submits and changes no call.",
        decider="The sales director decides the team's forecast.")

    case_operations(
        app, ctx, base="/subscriptions", param="subscription_id", example="SUB-2301", what="subscription",
        find=lambda data, ident, t: one(data, "sl_subscriptions", "subscription", ident), check=renewal,
        drafts=("renewal_drafts", "renewal_preparations"), name="RenewalPreparation", name_field="check",
        name_help="The check the row is about: Term and notice, Renewal type, Usage, Price, Support cases, Usage record.",
        marks=RW_MARKS, proposals=RW_PROPOSALS,
        ops=("get_renewal_preparation", "list_renewal_preparations", "save_renewal_preparation"),
        read_path="renewal", drafts_path="renewals",
        read_help="Read one maintenance subscription whole for its renewal, in one call: the subscription with its account, "
                  "customer, sites, yearly price, term, notice period, renewal type, the signed contract's clause where "
                  "held, the usage record with any change to it, the price index record; under added_by_the_company "
                  "rule_measures, one row each for the term and notice (RW-1: the end less the notice period, in the next 90 "
                  "days, today in time; RW-7 each way; RW-9 month to month, rules silent), the renewal type (RW-2), the usage "
                  "(RW-3, below 50.0% low use, exactly 50.0% not), the price (RW-4, the index capped at 5.0%), the support "
                  "cases (RW-5, two or more for review) and the usage record (RW-6, changed by the account's owner after it "
                  "closed, a control point); then proposal_the_rules_give.",
        save_help="Save the renewal preparation of one subscription for the renewals manager: one row for each measure the "
                  "read gives, then the proposal. It renews nothing and changes no price.",
        decider="The renewals manager decides the renewal.")

    @reg(app, "get", "/subscriptions", "list_subscriptions", "List the maintenance subscriptions",
         "List the maintenance subscriptions (SUB-) as held, each with its account, customer, sites, yearly price, term, "
         "notice period and renewal type. It reads only.")
    def list_subscriptions():
        items = [{k: v for k, v in x.items() if not k.endswith("_drafts")} for x in st.data.get("sl_subscriptions", {}).values()]
        return found(items, "everything", "subscription")
