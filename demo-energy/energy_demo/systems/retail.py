"""Retail: the fuel retail network. The sites, their weekly wet stock reconciliations (tank dips, deliveries and pump
sales), the depot's dispatch notes, and the reconciliation of a site's week against the wet stock rules WS-1 to WS-4 (Fuel
Retail Site Reconciliation).

For a site's week the system works out each tank's book stock from the opening dip, the deliveries and the pump sales,
measures the closing dip against it within 0.5% of the week's sales, names a tank with a dip missing, matches each
delivery to the depot's dispatch note, and names a product the tolerance does not cover. It writes off no loss and
adjusts no stock.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path

from ..common import Ctx, listing, make_subapp, reg
from ..seed_common import long_date
from ..seed_retail import PRODUCTS, TOLERANCE_PERCENT
from . import retail_orders, retail_prices, retail_replenishment
from .shared import Check, join, measure, num, register_check

KEY = "retail"
TITLE = "Retail"
LINE = ("Fuel retail: the service stations, their weekly wet stock reconciliations with tank dips, deliveries and pump "
        "sales, and the depot's dispatch notes.")

SILENT = "for the area manager, the wet stock rules are silent"
OPEN = "for the area manager, points to look into"
READY = "for the area manager, ready to review"
MARKS = ("within tolerance", "outside tolerance", "missing", "matched", "query", "rules silent")


def litres(n) -> str:
    return f"{num(n)} L"


def build_check(d: dict, r: dict, today: str) -> dict:
    ms = []
    tol = Decimal(TOLERANCE_PERCENT)
    for t in r["tanks"]:
        name = f"Tank {t['tank']}, {t['product']}"
        if t["product"] not in PRODUCTS:
            ms.append(measure(name, "WS-4", "rules silent", f"{t['tank']} holds {t['product']}. The tolerance covers "
                              f"{join(PRODUCTS)} only, so whether its dips agree with its book stock cannot be told from "
                              "the rules.", t["tank"]))
            continue
        gone = [w for w, v in (("opening", t["opening_dip"]), ("closing", t["closing_dip"])) if v is None]
        if gone:
            ms.append(measure(name, "WS-1", "missing", f"No {join(gone)} dip is recorded for {t['tank']} for the week to "
                              f"{long_date(r['week_to'])}, so its book stock cannot be compared with a dip.", t["tank"],
                              missing=gone))
            continue
        delivered = sum(x["litres"] for x in r["deliveries"] if x["tank"] == t["tank"])
        book = t["opening_dip"] + delivered - t["pump_sales"]
        diff = t["closing_dip"] - book
        allowed = (Decimal(t["pump_sales"]) * tol / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        share = (Decimal(abs(diff)) * 100 / Decimal(t["pump_sales"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        way = "short" if diff < 0 else "over"
        said = (f"Opening dip {litres(t['opening_dip'])}, deliveries {litres(delivered)}, pump sales "
                f"{litres(t['pump_sales'])}: book stock {litres(book)}; closing dip {litres(t['closing_dip'])}")
        if diff == 0:
            said += ", the same as the book stock."
        else:
            said += f": {litres(abs(diff))} {way}, {share}% of the week's pump sales"
        if abs(diff) <= allowed:
            if diff != 0:
                exact = "; exactly the tolerance is within it" if abs(diff) == allowed else ""
                said += f", within the {TOLERANCE_PERCENT}% tolerance of {litres(allowed)}{exact}."
            ms.append(measure(name, "WS-3", "within tolerance", said, t["tank"], book=book, difference=diff))
        else:
            said += f", outside the {TOLERANCE_PERCENT}% tolerance of {litres(allowed)}."
            ms.append(measure(name, "WS-3", "outside tolerance", said, t["tank"], book=book, difference=diff))
    product_of = {t["tank"]: t["product"] for t in r["tanks"]}
    for x in r["deliveries"]:
        item = f"Delivery {x['delivery']}"
        head = f"{x['delivery']} into {x['tank']}, {litres(x['litres'])} of {product_of.get(x['tank'], 'an unknown product')}"
        note = d["rt_dispatches"].get(x.get("dispatch_note") or "")
        if not x.get("dispatch_note"):
            ms.append(measure(item, "WS-2", "query", f"{head}, names no depot dispatch note.", x["delivery"]))
        elif note is None:
            ms.append(measure(item, "WS-2", "query", f"{head}, names dispatch note {x['dispatch_note']}, which the depot's "
                              "dispatch records do not hold.", x["delivery"]))
        elif (note["site_id"], note["product"], note["litres"]) != (r["site_id"], product_of.get(x["tank"]), x["litres"]):
            ms.append(measure(item, "WS-2", "query", f"{head}; dispatch note {note['id']} is for {litres(note['litres'])} of "
                              f"{note['product']} to {note['site_id']}, which differs.", note["id"]))
        else:
            ms.append(measure(item, "WS-2", "matched", f"{head}, matches dispatch note {note['id']} of {note['depot']}, "
                              f"{litres(note['litres'])} of {note['product']}, dispatched {long_date(note['dispatched_on'])}.",
                              note["id"]))
    headline = (f"{r['id']}: the wet stock reconciliation of {r['site_id']} {r['site']} for the week "
                f"{long_date(r['week_from'])} to {long_date(r['week_to'])}; area manager {r['area_manager']}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="site reconciliation", op="site_reconciliation", records="rt_reconciliations",
    path="/reconciliations/{reconciliation_id}/check", id_param="reconciliation_id", id_example="FRS-8101",
    kind="site reconciliation", system_words="retail system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (OPEN, ("outside tolerance", "missing", "query"))), default=READY,
    unchanged="The reconciliation is unchanged: no loss was written off and no stock was adjusted.", build=build_check,
    case_description=("each tank's book stock from the opening dip, the deliveries and the pump sales against its closing "
                      "dip within 0.5% of the week's sales, any tank with a dip missing, each delivery against the depot's "
                      "dispatch note, and any product the tolerance does not cover"),
    who="the area manager", rules_words="the wet stock rules WS-1 to WS-4")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The retail system of the simulated oil, gas and energy company. It holds the service stations of its fuel retail "
        "network, each with its area manager; each site's weekly wet stock reconciliation with every tank's opening and "
        "closing dip and pump sales and every delivery received with the dispatch note it names; the depot's dispatch "
        "notes; the wet stock rules WS-1 to WS-4; each site's tank stock position with capacities, safety stock, dips, "
        "sales and booked deliveries; the replenishment rules FRP-1 to FRP-4; the price checks of each approved price file against the "
        "prices each station's pumps and price sign show; and the price rules PPR-1 to PPR-4. The saves are drafts. Two "
        "operations change a record, each in the name of a supply planner and held to the decision rules AR-1, AR-2, AR-3 and "
        "AR-16: one places an order the rules propose, one reduces a booked delivery that would overfill its tank. Nothing here "
        "writes off a loss, adjusts stock, changes a price or raises a claim with a haulier."))
    st = ctx.store

    @reg(app, "get", "/sites", "list_sites", "List the fuel retail sites",
         "List every service station with its id, name, area and area manager. It reads only.")
    def list_sites():
        return listing(list(st.data["rt_sites"].values()))

    @reg(app, "get", "/reconciliations/{reconciliation_id}", "get_site_reconciliation", "Get one site reconciliation as held",
         "Read one site's weekly wet stock reconciliation as held: the site, the week, each tank with its product, opening "
         "dip, closing dip and pump sales in litres (a dip not taken is empty), and each delivery with its tank, litres, "
         "the dispatch note it names and the day received. An id the system does not hold answers 404. It reads only.")
    def get_site_reconciliation(reconciliation_id: str = Path(..., description="The reconciliation's id, for example FRS-8101.")):
        r = st.data["rt_reconciliations"].get(reconciliation_id.strip().upper())
        if r is None:
            raise HTTPException(404, f"No site reconciliation with id {reconciliation_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/dispatches/{dispatch_id}", "get_dispatch_note", "Get one dispatch note of the depot",
         "Read one dispatch note of the depot as held: the site it was sent to, the product, the litres, the day dispatched "
         "and the depot. An id the depot does not hold answers 404. It reads only.")
    def get_dispatch_note(dispatch_id: str = Path(..., description="The dispatch note's id, for example DSP-8301.")):
        x = st.data["rt_dispatches"].get(dispatch_id.strip().upper())
        if x is None:
            raise HTTPException(404, f"No dispatch note with id {dispatch_id.strip().upper()}. Nothing was saved.")
        return x

    @reg(app, "get", "/wet-stock-rules", "get_wet_stock_rules", "Get the wet stock rules WS-1 to WS-4",
         "Read the wet stock rules WS-1 to WS-4, each with its id, title and words. It judges no reconciliation.")
    def get_wet_stock_rules():
        return listing(list(st.data["rt_wet_stock_rules"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
    retail_replenishment.register(app, ctx)
    retail_prices.register(app, ctx)
    retail_orders.register(app, ctx)
    return app

