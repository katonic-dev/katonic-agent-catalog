"""Retail, part 4: what follows a replenishment proposal. A named supply planner places an order the rules propose, or reduces
a booked delivery that would overfill its tank.

Both rest on a saved replenishment proposal and are held to the replenishment check read again (FRP-1 to FRP-4), and to the
decision rules AR-1, AR-2, AR-3 and AR-16. No figure is worked out here: the litres of an order are the ones the check
proposes, and a reduced booking is put to the check before it is written.
"""

from __future__ import annotations

import copy

from fastapi import HTTPException, Path
from pydantic import Field

from ..common import ForgivingModel, reg
from ..seed_common import long_date
from .decisions import (PersonId, Text, Whole, applied, held_or_404, holder_for, refusal, register_authority_rules,
                        saved_draft, signed, still_true)
from .retail_replenishment import CHECK, plus
from .shared import join, num, who

NOT_ORDERED = "Nothing was ordered."
NOT_CHANGED = "Nothing was changed."
PLANNER = "supply planner"


class OrderBody(ForgivingModel):
    tank: Text = Field(..., description="The tank to fill, for example T1.")
    litres: Whole = Field(..., ge=1, description="The litres to order: the litres the replenishment case proposes for the tank.")
    placed_by: PersonId = Field(..., description="The id of the supply planner who places the order, for example PER-3106.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved replenishment proposal the order rests on, for "
                                                        "example 1.")


class BookingBody(ForgivingModel):
    litres: Whole = Field(..., ge=1, description="The litres the delivery is reduced to, in whole 1,000 litres, for example 11000.")
    changed_by: PersonId = Field(..., description="The id of the supply planner who changes it, for example PER-3106.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved replenishment proposal the change rests on, for "
                                                        "example 1.")


def tank_row(d: dict, r: dict, tank: str, today: str) -> dict:
    """The replenishment check's measure of one tank. The check gives one for each tank, in the position's order."""
    rows = CHECK.build(d, r, today)["rule_measures"]
    return rows[[t["tank"] for t in r["tanks"]].index(tank)]


def register(app, ctx) -> None:
    st = ctx.store
    id_p = Path(..., description="The stock position's id, for example TSP-8502.")

    def position(ident: str) -> dict:
        return held_or_404(st.data, "rt_stock_positions", ident, "stock position", "retail system")

    @reg(app, "post", "/stock-positions/{position_id}/orders", "place_fuel_order",
         "Place an order for a tank with the depot (change)",
         "Place the order the replenishment rules propose for one tank of a stock position, in the name of the supply planner. It "
         "adds a booked delivery for the day after the position to the stock position, with who placed it, and the replenishment "
         "case then counts it. Refused with 409, the reason and the rule, and nothing ordered, when: the person is not held or is "
         "not a supply planner; the rules propose no order for the tank, because it has more than 3 days of cover, a booked "
         "delivery covers it or is to be checked, or it has too few days of sales; no replenishment proposal with this version is "
         "saved on the position; the saved proposal is not the one the rules give; or the litres are not the litres the rules "
         "propose. A stock position the system does not hold and a tank the position does not hold answer 404. A blank tank or "
         "person, or litres or a version that is not a whole number of 1 or more, answers 422.")
    def place_fuel_order(body: OrderBody, position_id: str = id_p):
        with st.lock:
            d, today = st.data, st.settings.energy_today.isoformat()
            r = position(position_id)
            tank, tanks = body.tank.upper(), [t["tank"] for t in r["tanks"]]
            if tank not in tanks:
                raise HTTPException(404, f"{r['id']} holds no tank {tank}: its tanks are {join(tanks)}. {NOT_ORDERED}")
            holder_for(d, body.placed_by, PLANNER, NOT_ORDERED)
            row = tank_row(d, r, tank, today)
            if row["standing"] != "order proposed":
                raise refusal(f"The rules propose no order for tank {tank} of {r['id']}: {row['standing']}. {row['sentence']}",
                              (row["rule"], "AR-16"), NOT_ORDERED)
            draft = saved_draft(r, CHECK, body.draft_version, NOT_ORDERED)
            still_true(d, CHECK, r, draft, today, NOT_ORDERED)
            if body.litres != row["facts"]["litres"]:
                raise refusal(f"The rules propose {num(row['facts']['litres'])} litres for tank {tank} of {r['id']}, and this is "
                              f"{num(body.litres)} litres.", (row["rule"], "AR-16"), NOT_ORDERED)
            taken = {b["delivery"] for p in d["rt_stock_positions"].values() for b in p["booked_deliveries"]}
            due = plus(r["as_of"], 1)
            booking = {"delivery": st.next_free("BKD", 8670, taken, lambda n: f"BKD-{n}"), "tank": tank, "litres": body.litres,
                       "due_on": due, "order": signed("placed", body.placed_by, today, draft_version=draft["version"])}
            r["booked_deliveries"].append(booking)
            st.save()
            return applied("position_id", r["id"], "stock_position", r, (
                f"An order for {num(body.litres)} litres into tank {tank} of {r['id']} is placed with the depot by "
                f"{who(d, body.placed_by)}: booked delivery {booking['delivery']}, due on {long_date(due)}."))

    @reg(app, "post", "/stock-positions/{position_id}/booked-deliveries/{delivery_id}/change", "change_booked_delivery",
         "Reduce a booked delivery that would overfill its tank (change)",
         "Reduce a booked delivery of a stock position to litres that fit its tank, in the name of the supply planner. The "
         "delivery keeps its id and its due day, and holds the litres it was booked for with who changed it. Refused with 409, "
         "the reason and the rule, and nothing changed, when: the person is not held or is not a supply planner; the delivery "
         "fits its tank as booked; no replenishment proposal with this version is saved on the position; the saved proposal is "
         "not the one the rules give; the litres are not in whole 1,000; or the tank would still be filled over 95% of its "
         "capacity on the due day. Exactly 95% fits. A stock position the system does not hold and a delivery the position does "
         "not hold answer 404. A blank person, or litres or a version that is not a whole number of 1 or more, answers 422.")
    def change_booked_delivery(body: BookingBody, position_id: str = id_p,
                               delivery_id: str = Path(..., description="The booked delivery's id, for example BKD-8621.")):
        with st.lock:
            d, today = st.data, st.settings.energy_today.isoformat()
            r = position(position_id)
            key = delivery_id.strip().upper()
            at = next((n for n, b in enumerate(r["booked_deliveries"]) if b["delivery"] == key), None)
            if at is None:
                raise HTTPException(404, f"{r['id']} holds no booked delivery {key}: it holds "
                                         f"{join(b['delivery'] for b in r['booked_deliveries'])}. {NOT_CHANGED}")
            booking = r["booked_deliveries"][at]
            holder_for(d, body.changed_by, PLANNER, NOT_CHANGED)
            row = tank_row(d, r, booking["tank"], today)
            if row["standing"] != "booking over capacity":
                raise refusal(f"{key} fits its tank as booked, so it is not changed. {row['sentence']}", ("FRP-3", "AR-16"),
                              NOT_CHANGED)
            draft = saved_draft(r, CHECK, body.draft_version, NOT_CHANGED)
            still_true(d, CHECK, r, draft, today, NOT_CHANGED)
            if body.litres % 1000:
                raise refusal(f"A delivery is in whole 1,000 litres, and this is {num(body.litres)} litres.", ("FRP-2", "AR-16"),
                              NOT_CHANGED)
            trial = copy.deepcopy(r)
            trial["booked_deliveries"][at]["litres"] = body.litres
            then = tank_row(d, trial, booking["tank"], today)
            if then["standing"] == "booking over capacity":
                raise refusal(f"At {num(body.litres)} litres {key} still overfills tank {booking['tank']} of {r['id']}: the tank would "
                              f"hold {num(then['facts']['after'])} litres, over the fill limit of {num(then['facts']['fill'])} litres.",
                              ("FRP-3", "AR-16"), NOT_CHANGED)
            was, booking["litres"] = booking["litres"], body.litres
            booking["change"] = signed("reduced", body.changed_by, today, draft_version=draft["version"], litres_booked=was)
            st.save()
            return applied("position_id", r["id"], "stock_position", r, (
                f"Booked delivery {key} into tank {booking['tank']} of {r['id']} is reduced from {num(was)} to {num(body.litres)} "
                f"litres by {who(d, body.changed_by)}. It is due on {long_date(booking['due_on'])}, as before."))

    register_authority_rules(app, st, "retail")
