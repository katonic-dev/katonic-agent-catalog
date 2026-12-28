"""Sales, part 4 (group 4): account plans, discount approvals, commission statements, wins and losses, territories and
customer references.

Six agents read here: Account Plan Preparation (AN-1 to AN-9, accounts ACC-1601 to ACC-1605), Discount Approval Check
(DQ-1 to DQ-7, quotes QUO-1841 to QUO-1845), Commission Statement Check (CMN-1 to CMN-8, statements CMS-2501 to CMS-2505
under the commission plan of their year, CPN-2026), Win and Loss Review (WL-1 to WL-8, the deals closed in January to April 2026), Territory
Coverage Check (TC-1 to TC-8, territories TER-2601 to TER-2605) and Reference Customer Check (RU-1 to RU-8, references
CRF-2701 to CRF-2705 and the requests RRQ-2701 to RRQ-2705).

Every record here is new and stands beside the records of groups 1 to 3: its accounts are ACC-1601 upward, its
opportunities OPP-1601 upward, and their owners are account managers no earlier group gives an opportunity to
(EMP-3243, EMP-3244 and EMP-3056), so no stalled deal list, forecast or routing of an earlier group changes. Every
date is built from the company date: as days counted back or ahead, or, for the closed deals OPP-1621 to OPP-1627 and
OPP-1631 to OPP-1639 and the commission statements, whose cases are read by month, as a day of a month so many whole months
before the company's month (`in_month`).
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago, d_ahead

ORDERS_MONTHS = 12          # AN-3: the orders of the 12 months up to the company's date
CASES_FOR_REVIEW = 2        # AN-5
RATE = 4.0                  # CMN-2: the commission rate below the threshold
RATE_LARGE = 5.0            # CMN-2: the rate at or above the threshold
LARGE_DEAL = 50000.00       # CMN-2
LATE_REASON_DAYS = 30       # WL-5: a reason recorded more than 30 days after the close date is late
NO_ACTIVITY_DAYS = 90       # TC-3
USE_WINDOW = 90             # RU-3
USES_ALLOWED = 2            # RU-3: two uses already held in the window make a request overused
REFERENCE_KINDS = ("reference call", "site visit", "case study")
DESIGN_DATE = date(2026, 11, 30)  # the company date the days of the closed deals and the statements are written for


def in_month(today: date, written: str, days: int = 0) -> str:
    """The same day of the month as the written date, as many whole months before the company's month as the written month is
    before November 2026, and so many days after that. Every written day is one that each month holds."""
    day = date.fromisoformat(written)
    n = today.year * 12 + today.month - (DESIGN_DATE.year * 12 + DESIGN_DATE.month) + day.year * 12 + day.month - 1
    return (date(n // 12, n % 12 + 1, day.day) + timedelta(days=days)).isoformat()


RULES = [
    ("AN-1", "An account plan is prepared for an account the sales system holds, with its owner from the register."),
    ("AN-2", "The plan needs a contact in the role decision maker. An account with none is not met."),
    ("AN-3", "Orders are the orders booked on the account in the 12 months up to the company's date, each with its amount, "
             "and their total. An order booked earlier is not counted."),
    ("AN-4", "An order held with no amount: the rules hold nothing on the total. The system names the order and gives no total."),
    ("AN-5", "The support cases open on the account are named. Two or more open cases are named for review; one is not."),
    ("AN-6", "A support case closed by the account's own owner, not by customer service, is a control point, named in a row "
             "of its own."),
    ("AN-7", "The open opportunities are every opportunity on the account that is not closed won or closed lost, in order "
             "of close date, with the stage, the amount and the close date of each."),
    ("AN-8", "The plan is a draft for the account's owner; the sales director agrees it."),
    ("AN-9", "The proposal: the rules do not cover it, then a control point, then back to the owner where a row is not met, "
             "then open cases to review, else the plan is ready to agree."),
    ("DQ-1", "The discount is the list total at the price book's prices on the quote's date less the quote's total, over "
             "the list total, in exact decimals and given to one decimal, rounded half up."),
    ("DQ-2", "The approval matrix: up to and including 5.0% no approval; above 5.0% and up to and including 10.0% the deal "
             "desk manager; above 10.0% and up to and including 20.0% the sales director; above 20.0% the managing director."),
    ("DQ-3", "The approver named on the quote is the person the matrix names for the discount. Another person, or none, is "
             "not met."),
    ("DQ-4", "No one approves a quote they prepared or a deal they own. An approver named who prepared the quote or owns "
             "the opportunity is a control point."),
    ("DQ-5", "A rebate or credit promised beside the quote: the rules hold nothing on whether it counts in the discount."),
    ("DQ-6", "The check names the approver only. It asks no one to approve and approves nothing."),
    ("DQ-7", "The proposal: the rules do not cover it, then a control point, then back to the account executive where the "
             "approver named is not the one required, then the approver named is the one required, else no approval is needed."),
    ("CMN-1", "A statement covers one payee and one month: every opportunity the payee owns closed won with a close date "
              "in the month."),
    ("CMN-2", "The commission plan CPN-2026: 4.0% of a deal's amount below USD 50,000.00, and 5.0% of a deal of USD "
              "50,000.00 or more. A deal of exactly USD 50,000.00 earns 5.0%."),
    ("CMN-3", "Each line of the statement gives the commission the plan gives for its deal. A different figure differs."),
    ("CMN-4", "A deal closed won by the payee in the month and not on the statement is missing."),
    ("CMN-5", "The statement's total is the total the plan gives for every deal of the month. A different total differs."),
    ("CMN-6", "A statement prepared or last changed by its own payee is a control point, named in a row of its own."),
    ("CMN-7", "A deal whose amount is split with another owner: the plan holds nothing on a split, so the system gives the "
              "commission on the whole amount and on the payee's share."),
    ("CMN-8", "The proposal: the rules do not cover it, then a control point, then back to the sales coordinator where a "
              "line or the total differs or a deal is missing, else the statement agrees with the plan."),
    ("WL-1", "A review covers the deals closed won or closed lost with a close date in a month that has ended."),
    ("WL-2", "Each deal holds one recorded reason from the list: price, product fit, relationship, timing, a competitor, "
             "no decision."),
    ("WL-3", "The deals are grouped by outcome and reason, won first, each group with its deals and their total."),
    ("WL-4", "A deal closed in the month with no reason recorded is not met, and is listed by itself."),
    ("WL-5", "A reason recorded more than 30 days after the deal's close date is a control point. Exactly 30 days is not."),
    ("WL-6", "A deal closed in the month and reopened since: the rules hold nothing on whether it counts in the review."),
    ("WL-7", "The review names the records only. It changes no deal and no reason."),
    ("WL-8", "The proposal: the rules do not cover it, then a control point, then back to the owners where a reason is not "
             "recorded, else the review is complete."),
    ("TC-1", "A coverage check covers every account the territory holds, in order of the account's id."),
    ("TC-2", "An account with no owner is named: no owner."),
    ("TC-3", "An account whose last activity is more than 90 days before the company's date, or that holds no activity, is "
             "named: no activity. Exactly 90 days is covered."),
    ("TC-4", "An account the owner assigned to themselves in the 90 days up to the company's date is a control point."),
    ("TC-5", "An account looked after by a partner and held by no employee: the rules hold nothing on its coverage."),
    ("TC-6", "Every other account is covered."),
    ("TC-7", "The check names the records only. It assigns no account and contacts no one."),
    ("TC-8", "The proposal: the rules do not cover it, then a control point, then accounts to assign or contact where a row "
             "is no owner or no activity, else every account is covered."),
    ("RU-1", "A reference request names one reference customer the sales system holds and one kind of use."),
    ("RU-2", "The customer's consent must cover the kind of use asked for and be in force on the request's date. Consent "
             "that has ended, or that does not name the kind, is not met."),
    ("RU-3", "A reference is used at most twice in the 90 days up to the request's date: with two uses already held, the "
             "request is overused. A use exactly 90 days before counts."),
    ("RU-4", "Consent recorded by the person who now asks for the reference is a control point."),
    ("RU-5", "A consent record that names no kind of use: the rules hold nothing on what it covers."),
    ("RU-6", "The kinds of use are a reference call, a site visit and a case study."),
    ("RU-7", "The check names the records only. It asks no customer and arranges nothing."),
    ("RU-8", "The proposal: the rules do not cover it, then a control point, then back to the requester where consent is "
             "not met, then the reference is overused, else the reference may be asked."),
]


# ------------------------------------------------------------------ accounts and contacts
def account(today, aid, name, owner, town="Calder Bridge", territory=None, customer=None, partner=None, history=None):
    return {"id": aid, "name": name, "web_domain": name.lower().replace(" ", "-") + ".example",
            "registration_number": f"MR-7{aid[4:]}5", "town": town, "country": "Meridia", "owner_id": owner,
            "created_on": d_ago(today, 700), "customer_id": customer, "parent_id": None, "state": "active",
            "territory_id": territory, "partner_id": partner, "owner_history": history or []}


ACCOUNTS = [
    # account plans
    ("ACC-1601", "Harrowgate Leisure Trust", "EMP-3244"), ("ACC-1602", "Ashby Fold Schools", "EMP-3244"),
    ("ACC-1603", "Penhallow Care Homes", "EMP-3056"), ("ACC-1604", "Tregarthen Marinas", "EMP-3243"),
    ("ACC-1605", "Lanyon Water Board", "EMP-3056"),
    # quotes for the discount approval check
    ("ACC-1611", "Brightwater Lidos", "EMP-3244"), ("ACC-1612", "Kelsall Court Offices", "EMP-3244"),
    ("ACC-1613", "Morwenstow Rail Sheds", "EMP-3243"), ("ACC-1614", "Polgrean Garden Centres", "EMP-3056"),
    ("ACC-1615", "Ruthernbridge Mills", "EMP-3244"),
    # commission and win and loss deals
    ("ACC-1621", "Saltash Quay Developments", "EMP-3244"), ("ACC-1622", "Trevose Student Halls", "EMP-3243"),
    ("ACC-1623", "Hendra Cold Stores", "EMP-3056"), ("ACC-1624", "Gwithian Health Centres", "EMP-3244"),
]

CONTACTS = [
    ("CON-1601", "ACC-1601", "Rosalind Pethick", "decision maker", True), ("CON-1602", "ACC-1601", "Gideon Hocking", "buyer", False),
    ("CON-1603", "ACC-1602", "Tamsin Rowe", "buyer", False), ("CON-1604", "ACC-1602", "Edwin Kemp", "facilities manager", False),
    ("CON-1605", "ACC-1603", "Morwenna Bray", "decision maker", True), ("CON-1606", "ACC-1604", "Jago Penrose", "decision maker", True),
    ("CON-1607", "ACC-1605", "Kerensa Vosper", "decision maker", True), ("CON-1608", "ACC-1605", "Austell Retallick", "buyer", False),
]


def contacts() -> dict:
    return {cid: {"id": cid, "account_id": acc, "name": name, "role": role, "signatory": sig}
            for cid, acc, name, role, sig in CONTACTS}


# orders booked: order, account, days ago, amount (None: no amount held), what
ORDERS = [
    ("BKO-2401", "ACC-1601", 120, 12400.00, "press-fit fittings for the pool plant room"),
    ("BKO-2402", "ACC-1601", 40, 8350.00, "valves and brackets for the sports hall"),
    ("BKO-2403", "ACC-1601", 400, 21000.00, "the first plant room refit"),
    ("BKO-2404", "ACC-1602", 75, 4800.00, "brackets for two school kitchens"),
    ("BKO-2405", "ACC-1603", 60, 16200.00, "installation days at three homes"),
    ("BKO-2406", "ACC-1604", 90, 9900.00, "valves for the pontoon water supply"),
    ("BKO-2407", "ACC-1605", 150, 27500.00, "pipe support channel for the treatment works"),
    ("BKO-2408", "ACC-1605", 35, None, "commissioning visits, amount to follow"),
]

# support cases: case, account, days ago opened, about, closed (days ago, by) or None
CASES = [
    ("CASE-4601", "ACC-1601", 12, "a leaking joint in the pool plant room", None),
    ("CASE-4602", "ACC-1601", 70, "a late delivery", (60, "EMP-3043")),
    ("CASE-4603", "ACC-1603", 18, "a bracket delivered short", None),
    ("CASE-4604", "ACC-1603", 9, "an engineer who did not arrive", None),
    ("CASE-4605", "ACC-1604", 25, "a valve that sticks", (6, "EMP-3243")),
]


def orders(today: date) -> dict:
    return {oid: {"id": oid, "account_id": acc, "booked_on": d_ago(today, days), "amount": amount, "about": about,
                  "booked_by": "EMP-3356"}
            for oid, acc, days, amount, about in ORDERS}


def cases(today: date) -> dict:
    return {cid: {"id": cid, "account_id": acc, "opened_on": d_ago(today, days), "about": about,
                  "state": "closed" if closed else "open", "closed_on": d_ago(today, closed[0]) if closed else None,
                  "closed_by": closed[1] if closed else None}
            for cid, acc, days, about, closed in CASES}


# ------------------------------------------------------------------ opportunities
def opp(today, oid, acc, name, owner, stage, amount, close, product, quantity, price, state="open", reason=None,
        reopened=None, split=None):
    qualified = d_ago(today, 200) if state == "open" else d_ago(date.fromisoformat(close), 60)
    return {"id": oid, "account_id": acc, "name": name, "owner_id": owner, "stage": stage, "amount": amount,
            "close_date": close, "forecast_category": "pipeline" if state == "open" else "closed", "lead_source": "referral",
            "primary_contact_id": None, "lines": [{"product_id": product, "quantity": quantity, "unit_price": price}],
            "stage_history": [{"stage": "qualify", "on": qualified}], "close_date_history": [], "next_step": None,
            "state": state, "term_years": None, "close_reason": reason, "reopened_on": reopened, "split": split}


def reason(today, text, recorded, by, competitor=None):
    return {"reason": text, "recorded_on": recorded, "recorded_by": by, "competitor": competitor}


def opportunities(today: date) -> dict:
    o = lambda *a, **k: opp(today, *a, **k)  # noqa: E731
    w = lambda written, days=0: in_month(today, written, days)  # noqa: E731
    rows = [
        # open opportunities of the account plans
        o("OPP-1601", "ACC-1601", "Harrowgate Leisure Trust, the lido plant room", "EMP-3244", "propose", 18000.00,
          d_ahead(today, 45), "PRD-1701", 300, 60.00),
        o("OPP-1602", "ACC-1601", "Harrowgate Leisure Trust, valves for the sports hall", "EMP-3244", "qualify", 6400.00,
          d_ahead(today, 80), "PRD-1703", 320, 20.00),
        o("OPP-1603", "ACC-1602", "Ashby Fold Schools, kitchen brackets", "EMP-3244", "qualify", 3360.00,
          d_ahead(today, 60), "PRD-1704", 80, 42.00),
        o("OPP-1604", "ACC-1603", "Penhallow Care Homes, maintenance for four homes", "EMP-3056", "propose", 9600.00,
          d_ahead(today, 30), "PRD-1707", 4, 2400.00),
        # quotes of the discount approval check
        o("OPP-1611", "ACC-1611", "Brightwater Lidos, wall brackets", "EMP-3244", "propose", 7560.00, d_ahead(today, 40), "PRD-1704", 200, 37.80),
        o("OPP-1612", "ACC-1612", "Kelsall Court Offices, wall brackets", "EMP-3244", "propose", 3570.00, d_ahead(today, 40), "PRD-1704", 100, 35.70),
        o("OPP-1613", "ACC-1613", "Morwenstow Rail Sheds, wall brackets", "EMP-3243", "propose", 3696.00, d_ahead(today, 40), "PRD-1704", 100, 36.96),
        o("OPP-1614", "ACC-1614", "Polgrean Garden Centres, wall brackets", "EMP-3056", "propose", 3990.00, d_ahead(today, 40), "PRD-1704", 100, 39.90),
        o("OPP-1615", "ACC-1615", "Ruthernbridge Mills, wall brackets", "EMP-3244", "propose", 4032.00, d_ahead(today, 40), "PRD-1704", 100, 40.32),
        # closed won deals of the commission statements, June to August 2026
        o("OPP-1621", "ACC-1621", "Saltash Quay Developments, block A fittings", "EMP-3244", "closed won", 50000.00,
          w("2026-06-10"), "PRD-1701", 625, 80.00, "closed won", reason(today, "product fit", w("2026-06-10", 1), "EMP-3244")),
        o("OPP-1622", "ACC-1624", "Gwithian Health Centres, brackets", "EMP-3244", "closed won", 12500.00,
          w("2026-06-24"), "PRD-1704", 250, 50.00, "closed won", reason(today, "relationship", w("2026-06-24", 1), "EMP-3244")),
        o("OPP-1623", "ACC-1621", "Saltash Quay Developments, block B fittings", "EMP-3244", "closed won", 20000.00,
          w("2026-07-15"), "PRD-1701", 250, 80.00, "closed won", reason(today, "product fit", w("2026-07-15", 1), "EMP-3244")),
        o("OPP-1624", "ACC-1622", "Trevose Student Halls, valves", "EMP-3243", "closed won", 15000.00,
          w("2026-07-08"), "PRD-1703", 750, 20.00, "closed won", reason(today, "price", w("2026-07-08", 1), "EMP-3243")),
        o("OPP-1625", "ACC-1622", "Trevose Student Halls, commissioning", "EMP-3243", "closed won", 8400.00,
          w("2026-07-22"), "PRD-1708", 20, 420.00, "closed won", reason(today, "relationship", w("2026-07-22", 1), "EMP-3243")),
        o("OPP-1626", "ACC-1622", "Trevose Student Halls, maintenance", "EMP-3243", "closed won", 24000.00,
          w("2026-08-12"), "PRD-1707", 10, 2400.00, "closed won", reason(today, "relationship", w("2026-08-12", 1), "EMP-3243")),
        o("OPP-1627", "ACC-1623", "Hendra Cold Stores, installation", "EMP-3056", "closed won", 30000.00,
          w("2026-08-19"), "PRD-1706", 30, 1000.00, "closed won", reason(today, "timing", w("2026-08-19", 1), "EMP-3056"),
          split={"with": "EMP-3244", "share_percent": 50.0}),
        # deals closed January to April 2026, for the win and loss review
        o("OPP-1631", "ACC-1621", "Saltash Quay Developments, show flat", "EMP-3244", "closed won", 9000.00,
          w("2026-01-14"), "PRD-1704", 225, 40.00, "closed won", reason(today, "product fit", w("2026-01-14", 1), "EMP-3244")),
        o("OPP-1632", "ACC-1622", "Trevose Student Halls, phase 1", "EMP-3243", "closed won", 14000.00,
          w("2026-01-20"), "PRD-1701", 175, 80.00, "closed won", reason(today, "relationship", w("2026-01-20", 30), "EMP-3243")),
        o("OPP-1633", "ACC-1623", "Hendra Cold Stores, freezer room pipework", "EMP-3056", "closed lost", 11000.00,
          w("2026-01-27"), "PRD-1701", 125, 88.00, "closed lost",
          reason(today, "price", w("2026-01-27", 1), "EMP-3056", "Brackley Valves")),
        o("OPP-1634", "ACC-1624", "Gwithian Health Centres, surgery refit", "EMP-3244", "closed won", 7200.00,
          w("2026-02-09"), "PRD-1704", 180, 40.00, "closed won", reason(today, "relationship", w("2026-02-09", 1), "EMP-3244")),
        o("OPP-1635", "ACC-1622", "Trevose Student Halls, laundry", "EMP-3243", "closed lost", 5600.00,
          w("2026-02-18"), "PRD-1703", 280, 20.00, "closed lost", None),
        o("OPP-1636", "ACC-1621", "Saltash Quay Developments, car park drainage", "EMP-3244", "closed lost", 6000.00,
          w("2026-03-05"), "PRD-1705", 375, 16.00, "closed lost", reason(today, "timing", w("2026-03-05", 1), "EMP-3244")),
        o("OPP-1637", "ACC-1623", "Hendra Cold Stores, loading bay", "EMP-3056", "closed lost", 8800.00,
          w("2026-03-12"), "PRD-1704", 220, 40.00, "closed lost",
          reason(today, "a competitor", w("2026-03-12", 45), "EMP-3056", "Ostrell Fittings")),
        o("OPP-1638", "ACC-1624", "Gwithian Health Centres, clinic valves", "EMP-3244", "closed won", 4300.00,
          w("2026-04-07"), "PRD-1703", 215, 20.00, "closed won", reason(today, "price", w("2026-04-07", 1), "EMP-3244")),
        o("OPP-1639", "ACC-1622", "Trevose Student Halls, phase 2", "EMP-3243", "closed lost", 16000.00,
          w("2026-04-21"), "PRD-1701", 200, 80.00, "closed lost", reason(today, "no decision", w("2026-04-21", 1), "EMP-3243"),
          reopened=w("2026-04-21", 42)),
    ]
    return {r["id"]: r for r in rows}


# ------------------------------------------------------------------ quotes
def quotes(today: date) -> dict:
    def q(qid, acc, oid, preparer, approver, price, rebate=None):
        return {"id": qid, "account_id": acc, "opportunity_id": oid, "prepared_by": preparer, "approver_id": approver,
                "dated": d_ago(today, 2), "valid_until": d_ahead(today, 28), "payment_terms": "net 30", "state": "sent",
                "lines": [{"product_id": "PRD-1704", "quantity": 200 if qid == "QUO-1841" else 100, "unit_price": price,
                           "list_price_written": 42.00}],
                "document": None, "special_terms": [], "rebate": rebate}
    rows = [q("QUO-1841", "ACC-1611", "OPP-1611", "EMP-3244", "EMP-3356", 37.80),
            q("QUO-1842", "ACC-1612", "OPP-1612", "EMP-3244", "EMP-3356", 35.70),
            q("QUO-1843", "ACC-1613", "OPP-1613", "EMP-3039", "EMP-3039", 36.96),
            q("QUO-1844", "ACC-1614", "OPP-1614", "EMP-3056", None, 39.90,
              "A rebate of 3.0% of the year's orders, paid at the year's end."),
            q("QUO-1845", "ACC-1615", "OPP-1615", "EMP-3244", None, 40.32)]
    return {r["id"]: r for r in rows}


# ------------------------------------------------------------------ commission
def commission(today: date) -> tuple[dict, dict]:
    """The statements, and the commission plan of each year a statement is for."""
    prepared_on = in_month(today, "2026-09-03")

    def s(sid, payee, month, lines, prepared_by, changed=None):
        return {"id": sid, "payee_id": payee, "month": in_month(today, f"{month}-01")[:7],
                "plan_id": f"CPN-{in_month(today, f'{month}-01')[:4]}",
                "lines": [{"opportunity_id": o, "commission": v} for o, v in lines],
                "total": round(sum(v for _, v in lines), 2), "prepared_by": prepared_by, "prepared_on": prepared_on,
                "last_changed_by": changed[0] if changed else prepared_by,
                "last_changed_on": in_month(today, changed[1]) if changed else prepared_on, "state": "issued"}
    rows = [s("CMS-2501", "EMP-3244", "2026-06", [("OPP-1621", 2500.00), ("OPP-1622", 500.00)], "EMP-3042"),
            s("CMS-2502", "EMP-3244", "2026-07", [("OPP-1623", 1000.00)], "EMP-3042"),
            s("CMS-2503", "EMP-3243", "2026-07", [("OPP-1624", 600.00)], "EMP-3042"),
            s("CMS-2504", "EMP-3243", "2026-08", [("OPP-1626", 960.00)], "EMP-3042", ("EMP-3243", "2026-09-07")),
            s("CMS-2505", "EMP-3056", "2026-08", [("OPP-1627", 1200.00)], "EMP-3042")]
    plans = {r["plan_id"]: {"id": r["plan_id"], "year": int(r["month"][:4]), "rate_percent": RATE,
                            "large_rate_percent": RATE_LARGE, "large_deal_from": LARGE_DEAL,
                            "text": "4.0% of a deal's amount below USD 50,000.00; 5.0% of a deal of USD 50,000.00 or more."}
             for r in rows}
    return plans, {r["id"]: r for r in rows}


# ------------------------------------------------------------------ territories
TERRITORIES = [("TER-2601", "Calder Valley"), ("TER-2602", "Fennick Downs"), ("TER-2603", "Holloway Coast"),
               ("TER-2604", "Marrow Moor"), ("TER-2605", "Sennen Plain")]

# account, name, territory, owner, partner, activity days ago (None: none held), self-assigned days ago
TERRITORY_ACCOUNTS = [
    ("ACC-1641", "Calder Bridge Garages", "TER-2601", "EMP-3244", None, 10, None),
    ("ACC-1642", "Calder Mill Apartments", "TER-2601", "EMP-3244", None, 90, None),
    ("ACC-1643", "Fennick Downs Golf Club", "TER-2602", None, None, 20, None),
    ("ACC-1644", "Fennick Village Surgery", "TER-2602", "EMP-3056", None, 15, None),
    ("ACC-1645", "Holloway Ferry Terminal", "TER-2603", "EMP-3056", None, 91, None),
    ("ACC-1646", "Holloway Lifeboat Station", "TER-2603", "EMP-3056", None, None, None),
    ("ACC-1647", "Holloway Fish Market", "TER-2603", "EMP-3244", None, 33, None),
    ("ACC-1648", "Marrow Moor Quarries", "TER-2604", "EMP-3243", None, 8, 12),
    ("ACC-1649", "Marrow Moor Primary School", "TER-2604", "EMP-3244", None, 25, None),
    ("ACC-1650", "Sennen Plain Caravan Parks", "TER-2605", None, "PRT-2104", 14, None),
    ("ACC-1651", "Sennen Plain Fire Station", "TER-2605", "EMP-3056", None, 44, None),
]


def territories(today: date) -> tuple[dict, dict, dict]:
    ters = {tid: {"id": tid, "name": name, "region": "Meridia", "manager_id": "EMP-3039"} for tid, name in TERRITORIES}
    accs, acts = {}, {}
    for n, (aid, name, tid, owner, partner, days, self_days) in enumerate(TERRITORY_ACCOUNTS):
        history = ([{"from": "EMP-3244", "to": owner, "changed_on": d_ago(today, self_days), "changed_by": owner}]
                   if self_days is not None else [])
        accs[aid] = account(today, aid, name, owner, territory=tid, partner=partner, history=history)
        if days is not None:
            act = f"ACT-{1701 + n}"
            acts[act] = {"id": act, "account_id": aid, "opportunity_id": None, "kind": ("call", "meeting", "site visit")[n % 3],
                         "dated": d_ago(today, days), "recorded_at": at(today, days, "16:00"),
                         "recorded_by": owner or "EMP-3042"}
    return ters, accs, acts


# ------------------------------------------------------------------ references
def references(today: date) -> tuple[dict, dict, dict]:
    def ref(rid, aid, name, contact, given, ends, kinds, recorded_by, uses, note=None):
        return rid, aid, name, {"id": rid, "account_id": aid, "contact": contact,
                                "consent": {"given_on": d_ago(today, given), "ends_on": d_ahead(today, ends) if ends >= 0 else d_ago(today, -ends),
                                            "kinds": kinds, "recorded_by": recorded_by, "note": note},
                                "uses": [{"used_on": d_ago(today, u), "kind": "reference call", "for": "a prospect"} for u in uses]}
    rows = [
        ref("CRF-2701", "ACC-1661", "Corve Valley Housing", "Petroc Annear", 200, 165, list(REFERENCE_KINDS), "EMP-3350", [30, 91]),
        ref("CRF-2702", "ACC-1662", "Lostwithiel Rail Works", "Demelza Couch", 400, -10, list(REFERENCE_KINDS), "EMP-3350", [50]),
        ref("CRF-2703", "ACC-1663", "Nancledra Utilities", "Ruan Polglase", 150, 200, list(REFERENCE_KINDS), "EMP-3350", [20, 90]),
        ref("CRF-2704", "ACC-1664", "Porthcurno Hotels", "Wenna Trathen", 60, 300, ["reference call", "site visit"], "EMP-3243", [70]),
        ref("CRF-2705", "ACC-1665", "Zennor Water Mills", "Elowen Bolitho", 100, 260, [], "EMP-3350", [],
            "The customer agreed by telephone; the kinds of use were not written down."),
    ]
    accs = {aid: account(today, aid, name, "EMP-3244", customer=None) for _, aid, name, _ in rows}
    refs = {rid: rec for rid, _, _, rec in rows}

    def r(qid, rid, kind, by, prospect):
        return {"id": qid, "reference_id": rid, "kind": kind, "requested_by": by, "requested_on": d_ago(today, 0),
                "for_prospect": prospect, "state": "asked"}
    reqs = [r("RRQ-2701", "CRF-2701", "reference call", "EMP-3244", "Bodmin Moor Leisure"),
            r("RRQ-2702", "CRF-2702", "site visit", "EMP-3056", "Camelford Freight Yards"),
            r("RRQ-2703", "CRF-2703", "reference call", "EMP-3244", "Delabole Slate Works"),
            r("RRQ-2704", "CRF-2704", "site visit", "EMP-3243", "Mevagissey Harbour Trust"),
            r("RRQ-2705", "CRF-2705", "case study", "EMP-3056", "Penryn Dairy")]
    return accs, refs, {x["id"]: x for x in reqs}


def rule_key(rid: str) -> str:
    """The key of a rule in sl_rules. The people system already keys its own TC-1 to TC-4 (HR training), and an id is
    held in one record set only, so the territory coverage rules are keyed SL-TC-1 to SL-TC-8; each keeps its id TC-n."""
    return f"SL-{rid}" if rid.startswith("TC-") else rid


def build_accounts(today: date) -> dict:
    accounts = {aid: account(today, aid, name, owner) for aid, name, owner in ACCOUNTS}
    ters, ter_accs, acts = territories(today)
    ref_accs, refs, reqs = references(today)
    plan, statements = commission(today)
    named = "plans " + " and ".join(plan) if len(plan) > 1 else "plan " + "".join(plan)  # two where the statements span two years
    return {"sl_rules": {rule_key(rid): {"id": rid, "text": text.replace("plan CPN-2026", named)} for rid, text in RULES},
            "sl_accounts": {**accounts, **ter_accs, **ref_accs}, "sl_contacts": contacts(),
            "sl_opportunities": opportunities(today), "sl_activities": acts, "sl_quotes": quotes(today),
            "sl_booked_orders": orders(today), "sl_support_cases": cases(today),
            "sl_commission_plans": plan, "sl_commission_statements": statements,
            "sl_territories": ters, "sl_references": refs, "sl_reference_requests": reqs}


def counts(d: dict) -> dict:
    return {"territories": len(d.get("sl_territories", {})),
            "commission statements issued": sum(1 for x in d.get("sl_commission_statements", {}).values() if x.get("state") == "issued"),
            "reference requests asked": sum(1 for x in d.get("sl_reference_requests", {}).values() if x.get("state") == "asked")}


EVENTS: dict = {}
