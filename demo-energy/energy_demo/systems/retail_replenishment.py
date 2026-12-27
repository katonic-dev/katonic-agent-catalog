"""Retail, part 2: the replenishment proposal for a service station's tanks against the replenishment rules FRP-1 to FRP-4
(Fuel Tank Replenishment Proposal).

For a station's stock position the system works out each tank's average daily sales over the last 7 days, its days of
cover and its run-out date, counts the deliveries already booked, and proposes an order for each tank short within 3
days, filled to 95% of its capacity. A booked delivery that would overfill a tank is named. The check places no
order and changes no booking: retail_orders does, in the name of a supply planner.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_retail_replenishment import FILL_PERCENT, SALES_DAYS, WINDOW_DAYS
from .shared import Check, measure, num, register_check

SILENT = "for the supply planner, the replenishment rules are silent"
BOOKING = "for the supply planner, a booked delivery to check"
ORDERS = "for the supply planner, orders to place"
NONE = "for the supply planner, no order needed"
MARKS = ("no order needed", "order proposed", "covered by booking", "booking over capacity", "rules silent")


def booked(n: int) -> str:
    return f"{n} booked {'delivery' if n == 1 else 'deliveries'}"


def plus(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def build(d: dict, r: dict, today: str) -> dict:
    site = d["rt_sites"].get(r["site_id"], {})
    ms = []
    for t in r["tanks"]:
        item = f"tank {t['tank']} {t['product']}"
        sales = t["sales_litres_by_day"]
        if len(sales) < SALES_DAYS:
            ms.append(measure(item, "FRP-4", "rules silent", f"Only {len(sales)} days of sales are recorded for the tank, fewer "
                              f"than {SALES_DAYS}: the rules give no average daily sales and no days of cover, so whether an "
                              f"order is needed cannot be told. The dip is {num(t['dip_litres'])} litres.", r["id"],
                              days_of_sales=len(sales)))
            continue
        avg = int((Decimal(sum(sales)) / SALES_DAYS).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        cover = (t["dip_litres"] - t["safety_litres"]) // avg
        fill = t["capacity_litres"] * FILL_PERCENT // 100
        base = (f"Dip {num(t['dip_litres'])} litres, safety stock {num(t['safety_litres'])} litres, average sales "
                f"{num(avg)} litres a day over {SALES_DAYS} days: {cover} days of cover, run-out on "
                f"{long_date(plus(r['as_of'], cover))}")
        books = [b for b in r["booked_deliveries"] if b["tank"] == t["tank"]]
        if books:
            b = books[0]
            ahead = days_between(r["as_of"], b["due_on"])
            on_day = t["dip_litres"] - avg * ahead
            after = on_day + b["litres"]
            if after > fill:
                ms.append(measure(item, "FRP-3", "booking over capacity", f"{base}. Booked delivery {b['delivery']} of "
                                  f"{num(b['litres'])} litres due on {long_date(b['due_on'])} meets about {num(on_day)} litres "
                                  f"in the tank and would take it to {num(after)} litres, over the {FILL_PERCENT}% fill limit of "
                                  f"{num(fill)} litres.", f"{r['id']}; {b['delivery']}", after=after, fill=fill))
                continue
            new_cover = (after - t["safety_litres"]) // avg + ahead
            if new_cover > WINDOW_DAYS:
                ms.append(measure(item, "FRP-3", "covered by booking", f"{base}. Booked delivery {b['delivery']} of "
                                  f"{num(b['litres'])} litres due on {long_date(b['due_on'])} takes the tank to {num(after)} "
                                  f"litres, {new_cover} days of cover from the position: no further order is needed.",
                                  f"{r['id']}; {b['delivery']}", cover=new_cover))
                continue
            cover = new_cover
        if cover <= WINDOW_DAYS:
            expected = t["dip_litres"] - avg
            qty = (fill - expected) // 1000 * 1000
            exact = f" Exactly {WINDOW_DAYS} days of cover is within the window." if cover == WINDOW_DAYS else ""
            ms.append(measure(item, "FRP-2", "order proposed", f"{base}, within the {WINDOW_DAYS}-day window.{exact} Proposed: "
                              f"{num(qty)} litres for delivery on {long_date(plus(r['as_of'], 1))}, filling the tank from about "
                              f"{num(expected)} litres to the {FILL_PERCENT}% fill limit of {num(fill)} litres.", r["id"],
                              litres=qty))
        else:
            ms.append(measure(item, "FRP-1", "no order needed", f"{base}, beyond the {WINDOW_DAYS}-day window.", r["id"],
                              cover=cover))
    headline = (f"{r['id']}: the stock position of {site.get('name', r['site_id'])} ({r['site_id']}) on {long_date(r['as_of'])}; "
                f"{len(r['tanks'])} tanks and {booked(len(r['booked_deliveries']))}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="replenishment proposal", op="replenishment_proposal", records="rt_stock_positions",
    path="/stock-positions/{position_id}/replenishment", id_param="position_id", id_example="TSP-8501",
    kind="stock position", system_words="retail system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (BOOKING, ("booking over capacity",)), (ORDERS, ("order proposed",))),
    default=NONE, unchanged="No order was placed and no booking was changed.", build=build,
    case_description=("for each tank its dip, safety stock, average daily sales over the last 7 days, days of cover and run-out "
                      "date, any booked delivery and what it does to the tank, and the order the rules give"),
    who="the supply planner", rules_words="the replenishment rules FRP-1 to FRP-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/replenishment-rules", "get_replenishment_rules", "Get the replenishment rules FRP-1 to FRP-4",
         "Read the replenishment rules FRP-1 to FRP-4, each with its id, title and words. It judges no tank: the "
         "replenishment read of a stock position does that.")
    def get_replenishment_rules():
        return listing(list(st.data["rt_replenishment_rules"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
