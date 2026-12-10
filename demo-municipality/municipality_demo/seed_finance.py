"""Seed of the finance system: the budget round, the bids departments make in it (BBD-), the bid rules BB-1 to BB-6 and the
pay scale the staff lines are costed from.

A bid gives the department, the title, the amount asked for, whether the cost goes on after the first year and the cost
of each year where it does, the date submitted, and its lines: each with a description, an amount, the basis of the
figure (a quote, a contract, the pay scale or an estimate), the evidence held, a pay scale point and posts for a staff
line, and any uplift for inflation. The system measures each rule and each line. Nothing here approves or cuts a bid.

The bids as the services wrote them (their business cases, cost tables and attachments), the budget guidance, the
services' budgets and outturn and the earlier bids are in seed_finance_bids, with the eight bids BBD-4511 to BBD-4518.
"""

from __future__ import annotations

from datetime import date

from . import seed_finance_bids
from .seed_common import d_ago, d_ahead

EVIDENCE_FROM_USD = 10000.0
UPLIFT_CAP_PERCENT = 3.0
PAY_SCALE = {"18": 31800.0, "22": 36400.0, "24": 41200.0, "28": 47900.0, "32": 55300.0}

BID_RULES = [
    ("BB-1", "The lines add up", "The lines of the bid add up to the amount it asks for."),
    ("BB-2", "Evidence for a large line",
     "Each line of USD 10,000.00 or more is supported by evidence: a quote, a contract, or a point of the pay scale. A line "
     "under USD 10,000.00 needs none."),
    ("BB-3", "Staff at the pay scale",
     "A staff line costs the pay scale point times the posts. A point the pay scale does not hold cannot be costed."),
    ("BB-4", "Uplift for inflation", "An uplift for inflation on a line is at most 3%."),
    ("BB-5", "The cost of the years after", "A bid for a cost that goes on states the cost of each of the two years after the first."),
    ("BB-6", "Submitted by the close", "The bid is submitted on or before the day the budget round closes."),
]


def _line(n, description, amount, basis, evidence=None, *, point=None, posts=None, uplift=None):
    return {"line": n, "description": description, "amount_usd": amount, "basis": basis, "evidence": evidence,
            "pay_point": point, "posts": posts, "uplift_percent": uplift}


def _bid(today, bid, *, department, title, asked, submitted_ago, lines, recurring=False, later_years=None, purpose=""):
    return {"id": bid, "status": "submitted", "department": department, "title": title, "purpose": purpose,
            "amount_asked_usd": asked, "recurring": recurring, "later_years_usd": later_years,
            "submitted_on": d_ago(today, submitted_ago), "lines": lines}


def bid_records(today: date) -> list[dict]:
    return [
        _bid(today, "BBD-4501", department="Parks and Open Spaces", title="New play equipment at Heron Close park",
             asked=86000.0, submitted_ago=12, purpose="To replace play equipment that failed its safety inspection.",
             lines=[_line(1, "Play equipment", 62000.0, "quote", "a quote from Harbourside Play Supply"),
                    _line(2, "Installation and safety surfacing", 18500.0, "quote",
                          "a quote from Harbourside Play Supply"),
                    _line(3, "Signs and fencing", 5500.0, "estimate")]),
        _bid(today, "BBD-4502", department="Libraries", title="Digital lending service", asked=106400.0, submitted_ago=10,
             recurring=True, later_years={"year 2": 84400.0, "year 3": 84400.0},
             purpose="To lend e-books and audio books to library members.",
             lines=[_line(1, "Lending platform licence", 48000.0, "estimate"),
                    _line(2, "Lending devices for members", 22000.0, "estimate"),
                    _line(3, "Digital library assistant", 36400.0, "pay scale", point="22", posts=1)]),
        _bid(today, "BBD-4503", department="Waste and Recycling", title="Food waste collection pilot", asked=164400.0,
             submitted_ago=8, purpose="To collect food waste from 2,000 homes in Northgate for one year.",
             lines=[_line(1, "Food waste caddies", 24000.0, "quote", "a quote from Northgate Containers"),
                    _line(2, "Hire of one collection vehicle", 57600.0, "contract", "the fleet hire contract"),
                    _line(3, "Crew of two", 72800.0, "pay scale", point="22", posts=2)]),
        _bid(today, "BBD-4504", department="Street Cleansing", title="Night cleansing crew for Old Harbour",
             asked=110600.0, submitted_ago=5, recurring=True, later_years={"year 2": 110600.0, "year 3": 110600.0},
             purpose="To clean the streets of Old Harbour after the evening trade.",
             lines=[_line(1, "Night crew supervisor", 55300.0, "pay scale", point="32", posts=1),
                    _line(2, "Night crew operatives", 55300.0, "pay scale", point="61", posts=1)]),
    ]


def build_finance(today: date) -> dict:
    bids = bid_records(today) + seed_finance_bids.new_bid_records(today)
    return {"fn_bids": {r["id"]: r for r in bids},
            "fn_rules": {i: {"id": i, "title": t, "rule": text} for i, t, text in BID_RULES},
            "fn_round": {"name": "the budget round for the coming year", "opened_on": d_ago(today, 40),
                         "closes_on": d_ahead(today, 4)},
            "fn_pay_scale": {"points": dict(PAY_SCALE)},
            **seed_finance_bids.build_written(today, bids)}  # the bids as written, the guidance and the services


def counts(d: dict) -> dict:
    return {"budget bids awaiting review": sum(1 for r in d.get("fn_bids", {}).values() if r.get("status") == "submitted")}
