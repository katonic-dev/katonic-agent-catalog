"""Seed of the marketing system, part 4: the results of the campaigns.

The campaigns CMP-7901 to CMP-7912 (name, channel, product, owner, start and end dates, budget, status and purpose), the
spend and the leads of each for each of the six months ended before the company date's month, for some a second count of
leads as the sales system counts them, the opportunities of the sales system a campaign is recorded as the source of
(held here as ids; the sales system's records are read through the store and not changed), and the campaign rules CPR-1
to CPR-6. A lead is a company that enquired, counted; no person and no contact detail is held. No campaign holds a
target or a promised result.

Planted: CMP-7901 is an ordinary finished campaign with leads and won deals; CMP-7902 spent more than its budget;
CMP-7903 has spend and no lead; CMP-7904 is running; CMP-7905 ended fewer than 90 days before the company date; CMP-7906
has two lead counts that disagree; CMP-7907 is planned and holds no figures; CMP-7908 is for PRD-1709, which is not
promoted.

Every date moves with the company date. A campaign holds figures only for months it ran in: where its moved dates touch
fewer months than its rows of figures, the rows that fall in one month are added together, so its totals stay the same.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_marketing_content import months_ended
from .seed_registry import written_to_date

DAYS_BEFORE_DEALS_ARE_JUDGED = 90
EXTRA_CHANNELS = ("trade show", "paid search", "webinar", "email newsletter")

CAMPAIGN_RULES = [
    ("CPR-1", "A result is what was counted, not what caused it. A deal a campaign is recorded as the source of is a deal "
              "the records link to it; no record says the campaign won it."),
    ("CPR-2", "The figures of a running campaign are not final, and are named as such wherever they are given."),
    ("CPR-3", "A lead is a company that enquired, counted once for each month it enquired in. No person is named and no "
              "contact detail is held with a campaign."),
    ("CPR-4", "The cost for each lead is the spend divided by the leads, to two decimals. It is not given where the leads "
              "are nought."),
    ("CPR-5", "Where the channel's count of leads and the sales system's count disagree, both are given and neither is "
              "chosen."),
    ("CPR-6", "No campaign is judged on deals before 90 days after it ended."),
]

# id, name, channel, product, owner, start, end, budget in USD, status, purpose
CAMPAIGNS = [
    ("CMP-7901", "Heavy wall bracket search advertisements", "paid search", "PRD-1704", "EMP-3471", "1 May 2026",
     "31 Jul 2026", 24000.00, "finished",
     "Put the heavy wall bracket in front of contractors searching for brackets for filled pipework."),
    ("CMP-7902", "Press-fit stand at the building services trade show", "trade show", "PRD-1701", "EMP-3470",
     "18 May 2026", "11 Jun 2026", 30000.00, "finished",
     "Show press-fit joints being made to installers and specifiers at the trade show."),
    ("CMP-7903", "Pipe support channel in the trade press", "trade press advertisement", "PRD-1705", "EMP-3471",
     "1 Jun 2026", "31 Jul 2026", 9000.00, "finished",
     "Tell mechanical contractors that the channel is cut to length on site."),
    ("CMP-7904", "Planned maintenance webinars", "webinar", "PRD-1707", "EMP-3470", "1 Sep 2026", "31 Dec 2026", 12000.00,
     "running", "Explain planned maintenance across many sites to estates teams, one webinar a month."),
    ("CMP-7905", "Isolation valve email newsletters", "email newsletter", "PRD-1703", "EMP-3471", "1 Aug 2026",
     "30 Sep 2026", 6000.00, "finished",
     "Tell facilities managers who look after plant rooms about the quarter-turn isolation valve."),
    ("CMP-7906", "Press-fit tee social posts", "social post", "PRD-1702", "EMP-3471", "1 May 2026", "30 Jun 2026", 5000.00,
     "finished", "Show installers the press-fit tee in short posts with a link to the product sheet."),
    ("CMP-7907", "Commissioning visit webinar", "webinar", "PRD-1708", "EMP-3470", "1 Feb 2027", "28 Feb 2027", 7500.00,
     "planned", "Explain what a commissioning visit records to contractors handing over a building."),
    ("CMP-7908", "Legacy valve reminder to repair customers", "email newsletter", "PRD-1709", "EMP-3471", "1 Jul 2026",
     "31 Jul 2026", 1500.00, "finished", "Remind customers repairing older installations that the valve is available."),
    ("CMP-7909", "Installation case study to housing providers", "case study", "PRD-1706", "EMP-3471", "1 Jun 2026",
     "31 Aug 2026", 8000.00, "finished",
     "Send the installation case study to housing providers planning work on several blocks."),
    ("CMP-7910", "Pipe support channel search advertisements", "paid search", "PRD-1705", "EMP-3471", "1 Oct 2026",
     "31 Dec 2026", 10000.00, "running",
     "Put the pipe support channel in front of contractors searching for supports for long pipe routes."),
    ("CMP-7911", "Press-fit stand at the spring trade show", "trade show", "PRD-1701", "EMP-3470", "9 Mar 2027",
     "11 Mar 2027", 32000.00, "planned", "Show the press-fit range to installers and specifiers at the spring trade show."),
    ("CMP-7912", "Commissioning records blog series", "blog post", "PRD-1708", "EMP-3472", "1 Jul 2026", "15 Aug 2026",
     3000.00, "finished", "Explain in three blog posts how commissioning records speed up sign-off."),
]

# The dates of a campaign whose pace is planted move with the end of the newest month ended, 31 Oct 2026 as written, and
# not with the company date: its spend is then always set against the same number of days, 31 of 92.
MOVES_WITH_THE_MONTH_END = ("CMP-7910",)

# For each campaign, the months it holds figures for, counted from the oldest of the six months (0) to the newest (5):
# (month, spend in USD, leads as the channel reported them).
FIGURES = {
    "CMP-7901": [(0, 8000.00, 9), (1, 8000.00, 12), (2, 7400.00, 8)],
    "CMP-7902": [(0, 6000.00, 0), (1, 27500.00, 34)],
    "CMP-7903": [(1, 4200.00, 0), (2, 4300.00, 0)],
    "CMP-7904": [(4, 2500.00, 7), (5, 3000.00, 9)],
    "CMP-7905": [(3, 2800.00, 11), (4, 2900.00, 14)],
    "CMP-7906": [(0, 2400.00, 22), (1, 2300.00, 18)],
    "CMP-7908": [(2, 1200.00, 4)],
    "CMP-7909": [(1, 2500.00, 5), (2, 2600.00, 6), (3, 2400.00, 4)],
    "CMP-7910": [(5, 3400.00, 8)],
    "CMP-7912": [(2, 1500.00, 4), (3, 1400.00, 2)],
}
# The leads of a month as the sales system counts them, where it was asked for a count: month -> leads.
SALES_COUNTS = {"CMP-7906": {0: 13, 1: 10}}
# The opportunities of the sales system each campaign is recorded as the source of. An opportunity has one campaign.
DEALS = {
    "CMP-7901": ["OPP-1511", "OPP-1564", "OPP-1566"],
    "CMP-7902": ["OPP-1502"],
    "CMP-7904": ["OPP-1551"],
    "CMP-7905": ["OPP-1531"],
    "CMP-7906": ["OPP-1501"],
    "CMP-7910": ["OPP-1512"],
}


def dates_of(today: date, cid: str) -> tuple[str, str]:
    """The start and the end date of a campaign on the company date."""
    start, end = next((c[5], c[6]) for c in CAMPAIGNS if c[0] == cid)
    if cid in MOVES_WITH_THE_MONTH_END:
        today = date.fromisoformat(months_ended(today)[-1][2]) + timedelta(days=30)
    return written_to_date(today, start), written_to_date(today, end)


def months_of(today: date, cid: str) -> list[str]:
    """The month of each row of a campaign's figures, oldest first: the month of the row's place among the six, moved so
    that it falls within the campaign's dates. Two rows share a month where the dates touch fewer months than the rows."""
    places = [k for k, _spend, _leads in FIGURES.get(cid, [])]
    if not places:
        return []
    starts, ends = dates_of(today, cid)
    months = months_ended(today)
    ran = [k for k, (_month, first, last) in enumerate(months) if first <= ends and last >= starts]
    move = max(0, ran[0] - places[0]) - max(0, places[-1] - ran[-1])
    return [months[min(max(k + move, ran[0]), ran[-1])][0] for k in places]


def by_month(rows: list[dict]) -> list[dict]:
    """The rows of figures, those of one month added together."""
    out: dict = {}
    for row in rows:
        held = out.setdefault(row["month"], {"month": row["month"]})
        for name, figure in row.items():
            if name != "month":
                held[name] = round(held.get(name, 0) + figure, 2)
    return list(out.values())


def campaigns(today: date) -> dict:
    linked = [oid for ids in DEALS.values() for oid in ids]
    twice = sorted({oid for oid in linked if linked.count(oid) > 1})
    if twice:
        raise ValueError(f"an opportunity is recorded against two campaigns: {twice}")
    out = {}
    for cid, name, channel, pid, owner, _start, _end, budget, status, purpose in CAMPAIGNS:
        starts, ends = dates_of(today, cid)
        sales = SALES_COUNTS.get(cid, {})
        monthly = []
        for month, (k, spend, leads) in zip(months_of(today, cid), FIGURES.get(cid, [])):
            row = {"month": month, "spend": spend, "leads": leads}
            if k in sales:
                row["leads_sales_count"] = sales[k]
            monthly.append(row)
        out[cid] = {"id": cid, "name": name, "channel": channel, "product_id": pid, "owner": owner,
                    "starts_on": starts, "ends_on": ends, "budget": budget,
                    "currency": "USD", "status": status, "purpose": purpose, "monthly": by_month(monthly),
                    "source_of_opportunities": list(DEALS.get(cid, []))}
    return out


def build_campaigns(today: date) -> dict:
    return {"mk_rules": {rid: {"id": rid, "kind": "campaign", "text": text} for rid, text in CAMPAIGN_RULES},
            "mk_campaigns": campaigns(today), "mk_campaign_summaries": {}}


def counts(d: dict) -> dict:
    return {"marketing campaigns running": sum(1 for c in d.get("mk_campaigns", {}).values() if c["status"] == "running")}
