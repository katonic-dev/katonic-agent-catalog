"""Marketing, part 4: the results of the campaigns, registered on the marketing app.

The campaigns (`list_campaigns`), one campaign whole with its figures by month, the figures worked out from them, the
deals the records link to it and the cautions (`get_campaign`), every campaign with figures rolled up by channel and by
month (`get_campaign_totals`), and the summaries written for a campaign (`save_campaign_summary`, a draft kept with the
figures as they stood, and `list_campaign_summaries`). A lead is a company that enquired, counted; no person is named.
The deals are opportunities of the sales system, read through the store and not changed. Every sum is done here, in
code. Nothing here publishes, posts, schedules or sends anything, and nothing changes a budget.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_marketing_campaigns import DAYS_BEFORE_DEALS_ARE_JUDGED
from .marketing_shared import (NOTHING_SENT, Author, NeededText, days_between, flat, found, long_date, looked_for,
                               named, one, pct1, plural, product_label, upper)

CLOSED = {"closed won": "won", "closed lost": "lost"}


def usd(amount) -> str:
    return f"USD {amount:,.2f}"


def each(spend, leads):
    """The cost for each lead: spend over leads, to two decimals, rounded half up. None when the leads are nought."""
    if not leads:
        return None
    return float((Decimal(str(spend)) / Decimal(leads)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def total(rows: list, field: str):
    return round(float(sum(r.get(field) or 0 for r in rows)), 2)


def deal_of(d: dict, oid: str) -> dict:
    """An opportunity of the sales system as it stands, read through the store: won, lost or open."""
    o = d.get("sl_opportunities", {}).get(oid)
    if o is None:
        return {"opportunity_id": oid, "held": False, "result": "not held", "amount": None,
                "sentence": f"{oid} is not held by the sales system."}
    acc = d.get("sl_accounts", {}).get(o["account_id"]) or {}
    result = CLOSED.get(o.get("stage"), "open")
    return {"opportunity_id": oid, "held": True, "held_by": "the sales system", "account_id": o["account_id"],
            "customer": acc.get("name"), "stage": o["stage"], "result": result, "amount": o["amount"],
            "close_date": o.get("close_date"), "products": sorted({ln["product_id"] for ln in o.get("lines", [])}),
            "sentence": f"{oid}: {result}, {usd(o['amount'])}, "
                        + ("closed " if result != "open" else f"at {o['stage']}, close date ")
                        + f"{long_date(o['close_date'])}."}


def deals_by_result(deals: list) -> dict:
    out = {}
    for result in ("won", "lost", "open"):
        rows = [x for x in deals if x["result"] == result]
        out[result] = {"deals": len(rows), "amount": total(rows, "amount")}
    return out


def lead_counts(c: dict) -> dict:
    """The leads as the channel reported them and, where the sales system gave a count, the leads as it counts them."""
    rows = c["monthly"]
    second = [m for m in rows if m.get("leads_sales_count") is not None]
    channel = sum(m["leads"] for m in rows)
    if not second:
        return {"channel_count": channel, "sales_system_count": None, "disagree": False, "difference": None,
                "sentence": f"The channel reported {plural(channel, 'lead')}; the sales system gave no count."}
    sales = sum(m["leads_sales_count"] for m in second)
    over_same_months = sum(m["leads"] for m in second)
    diff = over_same_months - sales
    return {"channel_count": channel, "sales_system_count": sales, "months_with_both_counts": [m["month"] for m in second],
            "disagree": diff != 0, "difference": abs(diff),
            "sentence": (f"The channel reported {plural(over_same_months, 'lead')} and the sales system counts {sales}, a "
                         f"difference of {abs(diff)}." if diff else
                         f"The channel and the sales system both count {plural(sales, 'lead')}.")}


def campaign_read(d: dict, c: dict, today: str) -> dict:
    """One campaign with every figure worked out: the totals, the spend against the budget, the cost for each lead, the
    deals by result, the days since it ended and the cautions."""
    rows = c["monthly"]
    spend = total(rows, "spend")
    leads = lead_counts(c)
    budget = c["budget"]
    over_by = round(max(0.0, spend - budget), 2)
    against = {"budget": budget, "spend": spend, "left": round(max(0.0, budget - spend), 2), "over_by": over_by,
               "percent_of_budget": pct1(Decimal(str(spend)), Decimal(str(budget))), "over_budget": spend > budget}
    deals = [deal_of(d, oid) for oid in c.get("source_of_opportunities", [])]
    by_result = deals_by_result(deals)
    finished, running, planned = (c["status"] == s for s in ("finished", "running", "planned"))
    since_end = days_between(c["ends_on"], today) if finished else None
    mess = next((m for m in d.get("mk_product_messaging", {}).values() if m["product_id"] == c["product_id"]), None)
    cautions = []
    if planned:
        cautions.append(f"{c['id']} is planned to start on {long_date(c['starts_on'])}"
                        + (" and holds no figures; there is no result to report." if not rows else "."))
    if running:
        cautions.append(f"{c['id']} is running to {long_date(c['ends_on'])}; its figures are not final (CPR-2).")
    if against["over_budget"]:
        cautions.append(f"Spend of {usd(spend)} is {usd(over_by)} over the budget of {usd(budget)} "
                        f"({against['percent_of_budget']}% of the budget).")
    if spend and not leads["channel_count"]:
        cautions.append(f"{usd(spend)} was spent and no lead was counted; no cost for each lead is given (CPR-4).")
    if leads["disagree"]:
        cautions.append(leads["sentence"][:-1] + "; both are given and neither is chosen (CPR-5).")
    if finished and since_end < DAYS_BEFORE_DEALS_ARE_JUDGED:
        cautions.append(f"{c['id']} ended on {long_date(c['ends_on'])}, {plural(since_end, 'day')} before the company "
                        f"date; it is not judged on deals before {DAYS_BEFORE_DEALS_ARE_JUDGED} days after it ended "
                        "(CPR-6).")
    if mess is not None and not mess.get("promoted"):
        cautions.append(f"{c['product_id']} is not promoted: the brand guide does not name it (BRW-5) and no content is "
                        "written for it (CNR-3).")
    cautions += [x["sentence"] for x in deals if not x["held"]]
    cost = each(spend, leads["channel_count"])
    figures = {"months_held": len(rows), "spend_total": spend, "spend_against_budget": against,
               "leads_total": leads["channel_count"], "lead_counts": leads, "cost_per_lead": cost,
               "cost_per_lead_by_the_sales_system_count": (each(spend, leads["sales_system_count"])
                                                           if leads["disagree"] else None),
               "deals_won": by_result["won"], "deals_lost": by_result["lost"], "deals_open": by_result["open"],
               "days_since_ended": since_end, "days_to_end": days_between(today, c["ends_on"]) if running else None,
               "days_to_start": days_between(today, c["starts_on"]) if planned else None,
               "figures_final": finished}
    if not rows:
        words = "No figures are held."
    else:
        words = (f"Spend {usd(spend)} of a budget of {usd(budget)} ({against['percent_of_budget']}%); "
                 f"{plural(leads['channel_count'], 'lead')}; "
                 + (f"cost for each lead {usd(cost)}" if cost is not None else "no cost for each lead")
                 + f"; deals the records link to it: {by_result['won']['deals']} won ({usd(by_result['won']['amount'])}), "
                 f"{by_result['lost']['deals']} lost ({usd(by_result['lost']['amount'])}), {by_result['open']['deals']} "
                 f"open ({usd(by_result['open']['amount'])}).")
    return {**c, "product": product_label(d, c["product_id"]), "owner_named": named(d, c["owner"]),
            "worked_out": figures, "deals": deals, "cautions": cautions,
            "sentence": f"{c['id']}, {c['name']}: {c['status']}. {words} "
                        + (f"{plural(len(cautions), 'caution')}." if cautions else "No caution.")
                        + " A result is what was counted, not what caused it (CPR-1)."}


def rolled_up(rows: list) -> dict:
    spend, leads = total(rows, "spend"), sum(r["leads"] for r in rows)
    return {"spend": spend, "leads": leads, "cost_per_lead": each(spend, leads)}


def totals(d: dict, today: str) -> dict:
    held = sorted(d.get("mk_campaigns", {}).values(), key=lambda c: c["id"])
    with_figures = [c for c in held if c["monthly"]]
    reads = [campaign_read(d, c, today) for c in with_figures]
    by_channel = []
    for channel in sorted({c["channel"] for c in with_figures}):
        mine = [c for c in with_figures if c["channel"] == channel]
        by_channel.append({"channel": channel, "campaigns": [c["id"] for c in mine], "budget": total(mine, "budget"),
                           **rolled_up([m for c in mine for m in c["monthly"]])})
    by_month = []
    for month in sorted({m["month"] for c in with_figures for m in c["monthly"]}):
        rows = [(c["id"], m) for c in with_figures for m in c["monthly"] if m["month"] == month]
        by_month.append({"month": month, "campaigns": [cid for cid, _ in rows], **rolled_up([m for _, m in rows])})
    every = rolled_up([m for c in with_figures for m in c["monthly"]])
    budget = total(with_figures, "budget")
    deals = deals_by_result([x for r in reads for x in r["deals"]])
    not_final = [c["id"] for c in with_figures if c["status"] != "finished"]
    second = [{"campaign_id": r["id"], "channel_count": r["worked_out"]["lead_counts"]["channel_count"],
               "sales_system_count": r["worked_out"]["lead_counts"]["sales_system_count"]}
              for r in reads if r["worked_out"]["lead_counts"]["disagree"]]
    return {"campaigns_with_figures": [c["id"] for c in with_figures],
            "campaigns_without_figures": [c["id"] for c in held if not c["monthly"]],
            "by_channel": by_channel, "by_month": by_month,
            "totals": {"campaigns": len(with_figures), "budget": budget, **every,
                       "percent_of_budget": pct1(Decimal(str(every["spend"])), Decimal(str(budget))),
                       "deals_won": deals["won"], "deals_lost": deals["lost"], "deals_open": deals["open"]},
            "figures_not_final": not_final, "lead_counts_that_disagree": second,
            "sentence": f"{plural(len(with_figures), 'campaign')} with figures: spend {usd(every['spend'])} of budgets of "
                        f"{usd(budget)}; {plural(every['leads'], 'lead')} as the channels reported them; "
                        + (f"cost for each lead {usd(every['cost_per_lead'])}" if every["cost_per_lead"] is not None
                           else "no cost for each lead")
                        + f"; deals the records link to them: {deals['won']['deals']} won ({usd(deals['won']['amount'])}), "
                        f"{deals['lost']['deals']} lost ({usd(deals['lost']['amount'])}), {deals['open']['deals']} open "
                        f"({usd(deals['open']['amount'])})."
                        + (f" Not final (CPR-2): {', '.join(not_final)}." if not_final else "")
                        + (f" The sales system counts differently (CPR-5): {', '.join(x['campaign_id'] for x in second)}."
                           if second else "")
                        + " A result is what was counted, not what caused it (CPR-1)."}


class SummaryBody(ForgivingModel):
    text: NeededText = Field(..., min_length=1, description="The whole text of the summary as written.")
    title: str = Field("", description="The summary's title. May be empty.")
    drafted_by: Author = Field("agent", description="Who or what wrote the summary.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def summaries_of(cid: str) -> list:
        return d().get("mk_campaign_summaries", {}).get(cid, {}).get("drafts", [])

    @reg(app, "get", "/campaigns", "list_campaigns", "List the campaigns",
         "List the campaigns (CMP-7901 to CMP-7912), each with its name, channel, product, owner, start and end dates, "
         "budget in USD, status (finished, running, planned) and purpose, and, worked out in code: the total spend, the "
         "spend as a percentage of the budget, the leads (companies that enquired, counted, as the channel reported "
         "them), the cost for each lead to two decimals (null where there is no lead), the deals of the sales system "
         "the records link to it counted as won, lost and open, the days since it ended and the cautions as sentences. "
         "No campaign holds a target. Filters, all optional: a status, a channel and a product. It reads only.")
    def list_campaigns(status: str | None = Query(None, description="finished, running or planned."),
                       channel: str | None = Query(None, description="The channel, for example paid search, trade show, "
                                                                     "webinar, email newsletter or social post."),
                       product_id: str | None = Query(None, description="Only campaigns for this product, for example "
                                                                        "PRD-1704.")):
        items = []
        for c in sorted(d().get("mk_campaigns", {}).values(), key=lambda c: c["id"]):
            if ((status and flat(status) != flat(c["status"])) or (channel and flat(channel) != flat(c["channel"]))
                    or (product_id and upper(product_id) != c["product_id"])):
                continue
            x = campaign_read(d(), c, today())
            w = x["worked_out"]
            items.append({**{k: v for k, v in c.items() if k not in ("monthly", "source_of_opportunities")},
                          "product": x["product"], "owner_named": x["owner_named"], "months_held": w["months_held"],
                          "spend_total": w["spend_total"],
                          "percent_of_budget": w["spend_against_budget"]["percent_of_budget"],
                          "over_budget": w["spend_against_budget"]["over_budget"], "leads_total": w["leads_total"],
                          "cost_per_lead": w["cost_per_lead"], "deals_won": w["deals_won"]["deals"],
                          "deals_lost": w["deals_lost"]["deals"], "deals_open": w["deals_open"]["deals"],
                          "days_since_ended": w["days_since_ended"], "figures_final": w["figures_final"],
                          "cautions": x["cautions"], "summaries_on_file": len(summaries_of(c["id"]))})
        return found(items, looked_for(status=status, channel=channel, product=product_id), "campaign")

    @reg(app, "get", "/campaign-totals", "get_campaign_totals", "Get the campaign figures rolled up by channel and by month",
         "Roll up every campaign that holds figures: by channel (the campaigns, their budgets, the spend, the leads and "
         "the cost for each lead) and by month for the six months ended before the company date's month (the campaigns "
         "with figures in the month, the spend, the leads and the cost for each lead), and the totals with the spend as "
         "a percentage of the budgets and the deals of the sales system the records link to the campaigns, counted as "
         "won, lost and open with their amounts in USD. The leads are the channels' counts; the campaigns for which the "
         "sales system counts differently are listed with both counts, the running campaigns whose figures are not "
         "final are listed, and so are the campaigns that hold no figures. The cost for each lead is null where there "
         "is no lead. Every sum is done in code. It reads only.")
    def get_campaign_totals():
        return totals(d(), today())

    @reg(app, "get", "/campaigns/{campaign_id}", "get_campaign", "Get a campaign with its figures, deals and cautions",
         "Read one campaign whole: the record as held (name, channel, product, owner, dates, budget, status, purpose), "
         "its spend and leads for each month it holds figures for, with the sales system's count of leads beside the "
         "channel's where one was given, and the opportunities of the sales system the records link to it, each read "
         "through the store with its customer, stage, amount, close date and whether it is won, lost or open. Under "
         "worked_out: the total spend, the spend against the budget (amount left or over, and the percentage), the "
         "leads, both lead counts where they disagree, the cost for each lead to two decimals (null where there is no "
         "lead), the deals won, lost and open with their amounts, and the days since it ended. Under cautions, in "
         "sentences: a planned campaign with no figures, a running campaign whose figures are not final (CPR-2), spend "
         "over the budget, spend with no lead (CPR-4), two lead counts that disagree (CPR-5), a campaign ended fewer "
         "than 90 days before the company date (CPR-6) and a product that is not promoted. A lead is a company, counted; "
         "no person is named. A result is what was counted, not what caused it (CPR-1). A campaign not held answers 404 "
         "with the id written out. It reads only.")
    def get_campaign(campaign_id: str = Path(..., description="The campaign's id, for example CMP-7901.")):
        c = one(d(), "mk_campaigns", "campaign", campaign_id)
        out = campaign_read(d(), c, today())
        out["summaries_on_file"] = len(summaries_of(c["id"]))
        return out

    @reg(app, "get", "/campaigns/{campaign_id}/summaries", "list_campaign_summaries",
         "List the summaries written for a campaign",
         "Read every summary saved for one campaign, oldest first, each with its version, who wrote it and when, its "
         "title and text, and the worked-out figures and the cautions as they stood when it was saved. With none saved "
         "the list is empty and a sentence says so. A campaign not held answers 404 with the id written out. It reads "
         "only.")
    def list_campaign_summaries(campaign_id: str = Path(..., description="The campaign's id, for example CMP-7901.")):
        c = one(d(), "mk_campaigns", "campaign", campaign_id)
        items = summaries_of(c["id"])
        return {"count": len(items), "items": items, "campaign_id": c["id"],
                "sentence": f"{plural(len(items), 'summary draft')} saved for {c['id']}." if items else
                f"No summary is saved for {c['id']}."}

    @reg(app, "post", "/campaigns/{campaign_id}/summaries", "save_campaign_summary",
         "Save a summary of a campaign's results (draft)",
         "Save the text of a summary of one campaign's results as a draft. The worked-out figures of the campaign and "
         "its cautions, as they stand when the summary is saved, are kept beside the text, so a reader can set the "
         "summary against them. This is a draft, kept with who wrote it, a time and a version number; nothing is "
         "published, posted, scheduled or sent, and no budget and no campaign record is changed. Refused with 409, and "
         "nothing saved, for a planned campaign that holds no figures; 404 for a campaign not held.")
    def save_campaign_summary(body: SummaryBody, campaign_id: str = Path(..., description="The campaign's id, for example "
                                                                                          "CMP-7901.")):
        c = one(d(), "mk_campaigns", "campaign", campaign_id)
        if c["status"] == "planned" and not c["monthly"]:
            raise HTTPException(409, f"{c['id']} is planned and holds no figures; there is no result to summarise. "
                                     "Nothing was saved.")
        payload = body.model_dump()
        drafted_by = payload.pop("drafted_by")
        read = campaign_read(d(), c, today())
        holder = d().setdefault("mk_campaign_summaries", {}).setdefault(c["id"], {"id": c["id"]})
        v = st.add_draft(holder, "drafts", {"campaign_id": c["id"], **payload, "figures_when_saved": read["worked_out"],
                                            "cautions_when_saved": read["cautions"]}, drafted_by)
        return {"applied": True, "kind": "draft", "id": c["id"], "draft": v, "cautions": read["cautions"],
                "message": f"Version {v['version']} of the summary for {c['id']} is saved as a draft"
                           + (f", with {plural(len(read['cautions']), 'caution')} on the campaign" if read["cautions"]
                              else "") + ". " + NOTHING_SENT}


__all__ = ["register", "campaign_read", "totals", "deal_of", "lead_counts", "each"]
