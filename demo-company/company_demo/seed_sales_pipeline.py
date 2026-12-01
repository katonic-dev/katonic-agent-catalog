"""Sales, part 3 (group 3, sales/spec/03-pipeline-forecast-and-renewals.md): pipeline, forecast and renewals, and the policy.

The activities of every open opportunity of the five account owners and the calendar's meeting record CAL-4412, the
opportunities this group adds (OPP-1551, a three-year deal; OPP-1561 and OPP-1563 to OPP-1566, closed won in the quarter;
OPP-1562, best case), the quotas QTA-<owner>-<quarter> with the quota letter of EMP-3352, the forecast calls, the maintenance
subscriptions SUB-2301 to SUB-2305 with their accounts ACC-1261 to ACC-1266, usage records, price index records and support
cases, the rules SD-, FO- and RW-, and the sales policy SLP-1 to SLP-40. Every date is built from the company date: days
counted back, and the written dates of the area file as the same number of days from the company date as they are from
30 Nov 2026 (`on`). The quarter is the quarter the company date falls in.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_sales_deals import RULES as DEAL_RULES
from .seed_sales_leads import RULES as LEAD_RULES

DESIGN_DATE = date(2026, 11, 30)
STAGE_DAYS = {"qualify": 21, "propose": 14, "negotiate": 10}   # SD-3
LATE_RECORD_DAYS = 7                                          # SD-5
CALL_PERCENT = 10.0                                            # FO-6
NOTICE_WINDOW = 90                                             # RW-1
LOW_USE = 50.0                                                 # RW-3
UPLIFT_CAP = 5.0                                               # RW-4
CASES_FOR_REVIEW = 2                                           # RW-5


def on(today: date, written: str) -> str:
    return (today + (date.fromisoformat(written) - DESIGN_DATE)).isoformat()


def quarter_of(day: date) -> str:
    return f"{day.year}-Q{(day.month - 1) // 3 + 1}"


RULES = [
    ("SD-1", "The list covers the owner's open opportunities: every stage but closed won and closed lost."),
    ("SD-2", "The last activity is the latest activity of the opportunity dated on or before the company's date. A planned "
             "activity ahead does not count."),
    ("SD-3", "Each stage has a limit of days since the last activity: qualify 21, propose 14, negotiate 10. More than the "
             "limit is stalled; exactly the limit is not."),
    ("SD-4", "A close date before the company's date is passed; the row is marked so, whatever the days."),
    ("SD-5", "An activity recorded more than 7 days after its own date is a control point, named in a row of its own. It "
             "does not change the days."),
    ("SD-6", "Where the opportunity's activities and the calendar's meeting record give a different last date, both stand, "
             "and the system gives the days each way."),
    ("SD-7", "An opportunity on hold at the customer's request: the rules hold nothing on its days."),
    ("SD-8", "The rows go in order of close date, the earliest first."),
    ("SD-9", "The list is for the company's date only."),
    ("FO-1", "The quota is the quarter's quota record."),
    ("FO-2", "Closed won is the total of the owner's opportunities closed won with a close date in the quarter."),
    ("FO-3", "Commit is the total of the open opportunities in the category commit with a close date in the quarter. Each "
             "must be at negotiate; one at an earlier stage is not met."),
    ("FO-4", "Best case and pipeline are the totals of the open opportunities in those categories closing in the quarter."),
    ("FO-5", "The forecast is closed won plus commit; the gap is the quota less the forecast."),
    ("FO-6", "The owner's call differs when it is more than 10.0% above or below the forecast, as a share of the forecast. "
             "Exactly 10.0% does not differ."),
    ("FO-7", "The call is submitted by the owner. A call submitted by another person is a control point."),
    ("FO-8", "Where the quota record and the quota letter give a different quota, both stand, and the gap is given each way."),
    ("FO-9", "A deal that runs over several years: the rules hold nothing on whether its whole value or its first year "
             "counts; the system gives both."),
    ("RW-1", "The notice date is the term's end less the notice period, in calendar days. A renewal is prepared when its "
             "notice date falls in the next 90 days; a notice date of today is in time."),
    ("RW-2", "A subscription renews itself for 12 months unless notice is given, or ends, as its renewal type says."),
    ("RW-3", "Usage is the visits used over the visits included in the last 12 months. Below 50.0% is low use; exactly 50.0% "
             "is not."),
    ("RW-4", "The yearly price rises by the price index's change, capped at 5.0%. The system gives the new price."),
    ("RW-5", "Two or more support cases open on the account are named for review."),
    ("RW-6", "A usage record changed by the account's owner after the year it counts has closed is a control point."),
    ("RW-7", "Where the subscription record and the signed contract give a different end date or notice period, both stand, "
             "and the system gives the notice date each way."),
    ("RW-8", "The proposal is renew as it stands, unless a row is low use or two or more cases are open, when it is renew "
             "with a review."),
    ("RW-9", "A subscription running month to month after its term with no new term: the rules hold nothing on it."),
]


# ------------------------------------------------------------------ activities
# activity, opportunity, kind, days ago, days ago recorded
ACTIVITIES = [
    ("ACT-1601", "OPP-1514", "call", 10, 10), ("ACT-1602", "OPP-1541", "meeting", 2, 2), ("ACT-1603", "OPP-1562", "call", 4, 4),
    ("ACT-1604", "OPP-1502", "call", 20, 20), ("ACT-1605", "OPP-1542", "meeting", 12, 12), ("ACT-1606", "OPP-1545", "call", 1, 1),
    ("ACT-1607", "OPP-1511", "meeting", 3, 3), ("ACT-1608", "OPP-1501", "meeting", 1, 1), ("ACT-1609", "OPP-1504", "call", 2, 2),
    ("ACT-1610", "OPP-1512", "call", 13, 13), ("ACT-1611", "OPP-1515", "call", 5, 5), ("ACT-1612", "OPP-1544", "meeting", 3, 3),
    ("ACT-1613", "OPP-1505", "call", 40, 40), ("ACT-1614", "OPP-1513", "meeting", 6, 6), ("ACT-1615", "OPP-1543", "call", 2, 2),
    ("ACT-1616", "OPP-1551", "meeting", 4, 4), ("ACT-1617", "OPP-1514", "email", 15, 15), ("ACT-1618", "OPP-1503", "meeting", 30, 30),
    ("ACT-1621", "OPP-1503", "call", 12, 1), ("ACT-1622", "OPP-1511", "site visit", -4, 5),
]


def activities(today: date, owners: dict) -> dict:
    out = {}
    for aid, oid, kind, days, recorded in ACTIVITIES:
        out[aid] = {"id": aid, "opportunity_id": oid, "account_id": None, "kind": kind if days >= 0 else f"{kind}, planned",
                    "dated": d_ago(today, days), "recorded_at": at(today, recorded, "17:30"), "recorded_by": owners.get(oid)}
    return out


def opportunities(today: date) -> dict:
    def o(oid, acc, name, owner, stage, amount, close, category, lines, state="open", years=None):
        return {"id": oid, "account_id": acc, "name": name, "owner_id": owner, "stage": stage, "amount": amount,
                "close_date": d_ago(today, close), "forecast_category": category, "lead_source": "web form",
                "primary_contact_id": None, "lines": lines,
                "stage_history": [{"stage": "qualify", "on": d_ago(today, 90)}, {"stage": "propose", "on": d_ago(today, 70)},
                                  {"stage": "negotiate", "on": d_ago(today, 50)}]
                + ([{"stage": "closed won", "on": d_ago(today, close)}] if state == "closed won" else []),
                "close_date_history": [], "next_step": None, "state": state, "term_years": years}
    rows = [
        o("OPP-1551", "ACC-1266", "Wrenfield Housing Association, planned maintenance for 12 sites, three years", "EMP-3353",
          "negotiate", 86400.00, -10, "commit", [{"product_id": "PRD-1707", "quantity": 36, "unit_price": 2400.00}], years=3),
        o("OPP-1561", "ACC-1231", "Kettleby Homes, phase 1", "EMP-3040", "closed won", 61176.00, 40, "closed",
          [{"product_id": "PRD-1704", "quantity": 1456, "unit_price": 42.00}], state="closed won"),
        o("OPP-1562", "ACC-1244", "Dunstan Marine Yards, valves for the slipway", "EMP-3040", "negotiate", 25000.00, -20,
          "best case", [{"product_id": "PRD-1703", "quantity": 1250, "unit_price": 20.00}]),
        o("OPP-1563", "ACC-1252", "Pickering Vale Contractors, phase 1", "EMP-3041", "closed won", 40000.00, 30, "closed",
          [{"product_id": "PRD-1705", "quantity": 2500, "unit_price": 16.00}], state="closed won"),
        o("OPP-1564", "ACC-1241", "Stannard Hospitals Estate, phase 1", "EMP-3351", "closed won", 50000.00, 45, "closed",
          [{"product_id": "PRD-1704", "quantity": 1250, "unit_price": 40.00}], state="closed won"),
        o("OPP-1565", "ACC-1254", "Corrin Building Supplies, autumn order", "EMP-3352", "closed won", 70000.00, 20, "closed",
          [{"product_id": "PRD-1701", "quantity": 1250, "unit_price": 56.00}], state="closed won"),
        o("OPP-1566", "ACC-1253", "Jessop and Wray Builders, autumn order", "EMP-3353", "closed won", 20000.00, 35, "closed",
          [{"product_id": "PRD-1704", "quantity": 500, "unit_price": 40.00}], state="closed won"),
    ]
    return {r["id"]: r for r in rows}


QUOTAS = [("EMP-3040", 150000.00, None), ("EMP-3041", 120000.00, None), ("EMP-3351", 120000.00, None),
          ("EMP-3352", 140000.00, ("QLT-3352", 160000.00)), ("EMP-3353", 100000.00, None)]
CALLS = [("EMP-3040", 118800.00, "EMP-3040", 3), ("EMP-3041", 80000.00, "EMP-3041", 3), ("EMP-3351", 76880.00, "EMP-3350", 2),
         ("EMP-3352", 125000.00, "EMP-3352", 3), ("EMP-3353", 90000.00, "EMP-3353", 3)]


def quotas_and_calls(today: date) -> tuple[dict, dict]:
    q = quarter_of(today)
    quotas = {f"QTA-{owner}-{q}": {"id": f"QTA-{owner}-{q}", "owner_id": owner, "quarter": q, "amount": amount,
                                   "letter": ({"id": f"{letter[0]}-{q}", "amount": letter[1]} if letter else None)}
              for owner, amount, letter in QUOTAS}
    calls = {f"CALL-{owner}-{q}": {"id": f"CALL-{owner}-{q}", "owner_id": owner, "quarter": q, "amount": amount,
                                   "submitted_by": by, "submitted_at": at(today, days, "16:00")}
             for owner, amount, by, days in CALLS}
    return quotas, calls


# ------------------------------------------------------------------ subscriptions
SUB_ACCOUNTS = [("ACC-1261", "Hollybank Care Estates", "CUS-607", "EMP-3352"), ("ACC-1262", "Kilnmoor Water Company", "CUS-610", "EMP-3351"),
                ("ACC-1263", "Easterby Housing Trust", "CUS-604", "EMP-3353"), ("ACC-1264", "Quenby Industrial Estates", "CUS-616", "EMP-3040"),
                ("ACC-1265", "Millbeck Retail Parks", "CUS-612", "EMP-3041"),
                ("ACC-1266", "Wrenfield Housing Association", None, "EMP-3353")]


def sub_accounts(today: date) -> dict:
    return {aid: {"id": aid, "name": name, "web_domain": name.lower().replace(" ", "-") + ".example",
                  "registration_number": f"MR-8{aid[4:]}0", "town": "Port Ilvane", "country": "Meridia", "owner_id": owner,
                  "created_on": d_ago(today, 900), "customer_id": cus, "parent_id": None, "state": "active"}
            for aid, name, cus, owner in SUB_ACCOUNTS}


def subscription(today, sid, acc, cus, sites, price, start, end, notice, used, included, index, cases, clause=None,
                 change=None, month_to_month=False):
    sub = {"id": sid, "account_id": acc, "customer_id": cus, "product_id": "PRD-1707", "sites": sites, "yearly_price": price,
           "term_start": on(today, start), "term_end": on(today, end), "notice_days": notice,
           "renewal": "renews itself for 12 months unless notice is given", "running_month_to_month": month_to_month,
           "signed_contract": ({"clause": clause[0], "term_end": on(today, clause[1]), "notice_days": clause[2]} if clause else None),
           "usage": {"from": d_ago(today, 395), "to": d_ago(today, 31), "closed_on": d_ago(today, 30),
                     "visits_included": included, "visits_used": used,
                     "changes": ([{"by": change[0], "on": d_ago(today, change[1]), "from": change[2], "to": change[3]}]
                                 if change else [])},
           "price_index": {"id": f"IDX-{sid[4:]}", "change_percent": index, "published_on": d_ago(today, 25)},
           "state": "active"}
    return sub, [{"id": f"CASE-{4500 + int(sid[4:]) * 10 % 1000 + k}", "account_id": acc, "opened_on": d_ago(today, 10 + k * 7),
                  "about": ("a missed planned visit", "a valve replaced twice", "a late report")[k % 3], "state": "open"}
                 for k in range(cases)]


def subscriptions(today: date) -> tuple[dict, dict]:
    subs, cases = {}, {}
    for args in [
        ("SUB-2301", "ACC-1261", "CUS-607", 12, 28800.00, "2026-02-01", "2027-01-31", 60, 24, 48, 3.2, 1),
        ("SUB-2302", "ACC-1262", "CUS-610", 8, 19200.00, "2026-03-01", "2027-02-28", 90, 10, 32, 6.4, 2),
        ("SUB-2303", "ACC-1263", "CUS-604", 20, 48000.00, "2026-02-16", "2027-02-15", 60, 42, 80, 2.0, 0),
        ("SUB-2304", "ACC-1264", "CUS-616", 10, 24000.00, "2026-04-01", "2027-03-31", 90, 30, 40, 3.0, 0),
        ("SUB-2305", "ACC-1265", "CUS-612", 6, 14400.00, "2025-07-01", "2026-06-30", 60, 18, 24, 3.0, 0),
    ]:
        kw = {}
        if args[0] == "SUB-2303":
            kw["change"] = ("EMP-3353", 5, 36, 42)
        if args[0] == "SUB-2304":
            kw["clause"] = ("clause 4", "2027-02-28", 90)
        if args[0] == "SUB-2305":
            kw["month_to_month"] = True
        sub, cs = subscription(today, *args, **kw)
        subs[sub["id"]] = sub
        cases.update({c["id"]: c for c in cs})
    return subs, cases


# ------------------------------------------------------------------ the sales policy
RULE_TEXT = dict(LEAD_RULES + DEAL_RULES + RULES)
TITLE_ONLY = "This section is held by its title only. It gives no rule."
COPIES = {"SLP-4": ["QL-2", "QL-3", "QL-4", "QL-5"], "SLP-5": ["QL-9"], "SLP-6": ["RT-1", "RT-4"],
          "SLP-8": ["DU-2", "DU-3", "DU-4"], "SLP-10": ["QC-4"], "SLP-11": ["QC-5"], "SLP-12": ["QC-6"], "SLP-13": ["QC-7"],
          "SLP-14": ["DA-3", "DA-4"], "SLP-16": ["OFC-3", "OFC-4", "OFC-7"], "SLP-20": ["PD-1", "PD-2"],
          "SLP-21": ["PD-3", "PD-4"], "SLP-22": ["PD-8"], "SLP-24": ["SD-3"], "SLP-26": ["FO-6"], "SLP-28": ["RW-1", "RW-4"]}


def copied(sid: str) -> str:
    return " ".join(f"{rid}: {RULE_TEXT[rid]}" for rid in COPIES.get(sid, []))


def policy_sections() -> list[tuple[str, str, str]]:
    return [
        ("SLP-1", "About this policy",
         "This policy sets the selling rules of Tarnwell Group for the sales team of Tarnwell Distribution and the service "
         "sales of Tarnwell Services, and the facts of the product range the team sells. Each section has a number; quote it "
         "when you ask a question. The company's systems apply the rules the sections give. A question about one lead, deal, "
         "quote, order form or renewal goes to the person the section names."),
        ("SLP-2", "Who decides",
         "The sales development lead decides on an inbound lead. The sales operations manager decides a lead's routing, a "
         "merge of two records and a record to complete. The partner manager decides a partner's deal registration. The deal "
         "desk manager decides on a quote and on an order form before it is booked. The approver the discount matrix names "
         "approves a discount (SLP-10). The sales director decides on the team's stalled deals and forecast. The renewals "
         "manager decides on the renewal of a maintenance subscription. No one approves their own quote or deal."),
        ("SLP-3", "Leads",
         "Every enquiry is entered as a lead before anyone contacts it, with where it came from."),
        ("SLP-4", "Inbound leads",
         "A lead is checked before it is contacted. " + copied("SLP-4")),
        ("SLP-5", "The fit score", "Each lead is given a fit score. " + copied("SLP-5")),
        ("SLP-6", "Routing leads", "A sales-ready lead is routed to one owner. " + copied("SLP-6")),
        ("SLP-7", "Enquiries from competitors",
         "An enquiry from a company on the competitor list is looked at by the sales development lead before anyone replies."),
        ("SLP-8", "Duplicate records",
         "Keep one record for each company. Before a merge the sales operations manager looks at the candidates. "
         + copied("SLP-8")),
        ("SLP-9", "Opportunity records",
         "Keep each opportunity's stage, amount, close date and next step true to the deal."),
        ("SLP-10", "Discounts and who approves them",
         "A discount is the list total at the price book's prices less the quote's total, over the list total. "
         + copied("SLP-10")),
        ("SLP-11", "Margin", "Every quote keeps the margin floor. " + copied("SLP-11")),
        ("SLP-12", "Quote validity", "A quote states the date until which it stands. " + copied("SLP-12")),
        ("SLP-13", "Payment terms", "A quote gives the payment terms the customer holds. " + copied("SLP-13")),
        ("SLP-14", "Deal approval",
         "A deal whose quote needs a discount approval goes to the approver with an approval pack, and the approval is "
         "recorded before the order form is booked. " + copied("SLP-14")),
        ("SLP-15", "Approving your own deal",
         "No one approves a quote they prepared or a deal they own; the next approver the matrix names approves it."),
        ("SLP-16", "Order forms",
         "A customer accepts a quote by signing the order form. The deal desk manager checks it before the order is booked. "
         + copied("SLP-16")),
        ("SLP-17", "Booking an order",
         "An order is booked by the deal desk manager in the sales system, once the order form is checked."),
        ("SLP-18", "Price book changes",
         "The price book may change at any time. Prices on a quote are held for 45 days from the quote's date, whatever the "
         "price book says later."),
        ("SLP-19", "Working with partners",
         "Partners install and resell the company's goods under an agreement with the partner manager."),
        ("SLP-20", "Partner agreements and tiers", "Each partner holds a tier. " + copied("SLP-20")),
        ("SLP-21", "Registered deals", "A partner registers a deal before it works on it. " + copied("SLP-21")),
        ("SLP-22", "How long a registration runs", copied("SLP-22")),
        ("SLP-23", "Activities and meetings",
         "Record each call, meeting and visit with its own date, on the day or soon after."),
        ("SLP-24", "Stalled deals", "The sales director reviews the stalled deals each week. " + copied("SLP-24")),
        ("SLP-25", "Forecast categories",
         "Each open opportunity holds one forecast category: commit, best case or pipeline."),
        ("SLP-26", "Forecast calls",
         "Each owner submits a call for the quarter each week, and the sales director reviews it. " + copied("SLP-26")),
        ("SLP-27", "Quotas", "Each owner's quota for the quarter is set by the sales director and held as a quota record."),
        ("SLP-28", "Renewals",
         "The renewals manager prepares each maintenance subscription's renewal before its notice date. " + copied("SLP-28")),
        ("SLP-29", "Maintenance usage",
         "The visits used under a maintenance subscription are recorded each year, and the record is closed at the year's end."),
        ("SLP-30", "Customer complaints",
         "A complaint from a customer is opened as a support case and stays open until the customer is told the outcome."),
        ("SLP-31", "Press-fit fittings",
         "The press-fit elbows and tees come in boxes of 50, for 22 mm copper pipe. Each carries a ten-year warranty against "
         "leaks at a joint made to the fitting guide."),
        ("SLP-32", "Valves",
         "The isolation valves are for 22 mm pipe. Each carries a five-year warranty."),
        ("SLP-33", "Brackets and supports",
         "The heavy wall brackets come in boxes of 20, and the pipe support channel in 3 m lengths."),
        ("SLP-34", "Installation and commissioning",
         "Installation is sold by the day of a two-person crew, and commissioning by the visit."),
        ("SLP-35", "Planned maintenance",
         "Planned maintenance is sold by the site and the year, with the visits included stated on the subscription."),
        ("SLP-36", "Gifts and hospitality", TITLE_ONLY),
        ("SLP-37", "Customer data", TITLE_ONLY),
        ("SLP-38", "Records and retention", TITLE_ONLY),
        ("SLP-39", "Breaches of this policy", "Report a breach to the sales director."),
        ("SLP-40", "Changes to this policy", TITLE_ONLY),
    ]


def build_policy() -> dict:
    return {sid: {"id": sid, "title": title, "text": text, "written_in_full": text != TITLE_ONLY,
                  "restates": COPIES.get(sid, [])} for sid, title, text in policy_sections()}


def build_pipeline(today: date) -> dict:
    from .seed_sales_deals import opportunities as deal_opps
    from .seed_sales_leads import opportunities as lead_opps
    opps = opportunities(today)
    owners = {k: v["owner_id"] for k, v in {**lead_opps(today)[0], **deal_opps(today), **opps}.items()}
    quotas, calls = quotas_and_calls(today)
    subs, cases = subscriptions(today)
    return {"sl_rules": {rid: {"id": rid, "text": text} for rid, text in RULES}, "sl_opportunities": opps,
            "sl_activities": activities(today, owners),
            "sl_calendar_meetings": {"CAL-4412": {"id": "CAL-4412", "opportunity_id": "OPP-1512", "dated": d_ago(today, 4),
                                                  "with": "Idris Hallam (CON-1342)", "about": "the channel for the pump houses"}},
            "sl_accounts": sub_accounts(today), "sl_quotas": quotas, "sl_forecast_calls": calls,
            "sl_subscriptions": subs, "sl_support_cases": cases, "sl_policy": build_policy()}


def counts(d: dict) -> dict:
    return {"subscriptions active": sum(1 for x in d.get("sl_subscriptions", {}).values() if x.get("state") == "active"),
            "support cases open": sum(1 for x in d.get("sl_support_cases", {}).values() if x.get("state") == "open")}


EVENTS: dict = {}
