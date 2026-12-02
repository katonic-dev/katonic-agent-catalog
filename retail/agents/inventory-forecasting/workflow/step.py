"""Inventory Forecasting, the code steps of the workflow. Plain Python, standard library only.

The stock system gives each line's stock on hand, its sales of the last four weeks, its supply terms with the open
orders, and the replenishment rules. It does not say which line runs out or how many cases to order: that is worked
out here, line by line. Nothing in the reads is free text written by a person, so the workflow has no model step, and
code writes every row of the reply.

find_lines(message)                      the lines the message asks about, as JSON text, or a stop
make_plan(levels, terms, rules)          every line's position and the plan, under the rules
save_body(asked, levels, terms, rules)   the body of save_replenishment_plan
render_reply(asked, levels, terms, rules, saved)   the reply, in the shape the agent's instructions set

levels is what list_stock_levels returns, terms what list_supply_terms returns, rules what get_replenishment_rules
returns and saved what save_replenishment_plan returns. A function that cannot go on stops with one plain sentence
(SystemExit), and the step after it does not run.

As the Replenishment Rules version 2.1 state them (RP-1 to RP-6):
- weekly forecast = units sold in the last four full weeks / 4; daily forecast = weekly / 7
- days of cover = stock on hand / daily forecast
- days to the next delivery = days from the retailer date to the earliest due date among open orders,
  or the lead time of the supplier when nothing is on order
- a line runs out when its cover is fewer days than that (exactly on does not run out)
- quantity = daily forecast x (lead time + target cover days) - on hand - units on order, rounded up to whole cases,
  never fewer than the minimum order of the supplier
- a line is overstocked above the overstock days (exactly on is not)
The target cover days (14) and the overstock days (56) are read from the rules.
"""
import json
import re
from datetime import date
from fractions import Fraction

AUTHOR = "Inventory Forecasting (workflow form)"
NOTHING = "No plan was worked out and nothing was saved."
LINE_ID = r"\b[A-Z]{2}-\d{4}\b"
NOT_MINE = r"\b(approv\w*|send|sending|sent|place|placing|placed|submit\w*|release\w*|e-?mail\w*|cancel\w*|confirm\w*)\b"
CANNOT = "Cannot approve a plan or place an order. A buyer approves the plan."
RUN_OUT_HEADING = "Lines that run out before the next delivery"
NO_RUN_OUT = "No line runs out before its next delivery."
ORDERS_HEADING = "Draft purchase orders. For the buyer."
OVER_HEADING = "Overstocked lines"
ASKED_HEADING = "The lines asked about"
LAST_LINE = "No order was placed. A buyer approves the plan."


def _num(fr, places=1):
    return ("%%.%df" % places) % float(fr)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_lines(message):
    """The lines the message asks about, as JSON text: {"skus": ["CH-5503"]}, or no line for the whole plan alone. The
    ids are taken by one pattern from anywhere in the text, so the bare id, a sentence, the builder's test form and the
    published form as JSON are all read alike. A message that asks to approve the plan or to place or send an order
    stops with the set sentences."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    return json.dumps({"skus": sorted(set(re.findall(LINE_ID, text)))})


def make_plan(levels, terms, rules):
    today = date.fromisoformat(levels.get("retailer_date") or terms["retailer_date"])
    target, over = int(rules["target_cover_days"]), int(rules["overstock_days"])
    by_sku = {t["sku"]: t for t in terms["items"]}
    positions, lines, overstocked = [], [], []
    for row in sorted(levels["items"], key=lambda r: r["sku"]):
        t = by_sku[row["sku"]]
        on_hand = int(row["on_hand"])
        weekly = Fraction(int(row["units_sold_last_four_weeks"]), 4)
        daily = weekly / 7
        cover = Fraction(on_hand) / daily if daily else None
        on_order = sum(int(o["units"]) for o in t["open_orders"])
        dues = sorted(o["due_on"] for o in t["open_orders"])
        to_next = (date.fromisoformat(dues[0]) - today).days if dues else int(t["lead_time_days"])
        runs_out = cover is not None and cover < to_next
        is_over = cover is not None and cover > over
        cases = units = 0
        if runs_out:
            need = daily * (int(t["lead_time_days"]) + target) - on_hand - on_order
            cases = max(-((-need.numerator) // (need.denominator * int(t["case_size"]))), int(t["minimum_order_cases"]), 0)
            units = cases * int(t["case_size"])
        pos = {"sku": row["sku"], "name": row["name"], "supplier_id": t["supplier_id"], "supplier_name": t["supplier_name"],
               "supplier_in_purchasing": t.get("supplier_in_purchasing"), "on_hand": on_hand,
               "weekly_forecast": _num(weekly), "daily_forecast": _num(daily, 2), "days_of_cover": _num(cover) if cover is not None else "",
               "lead_time_days": int(t["lead_time_days"]), "units_on_order": on_order,
               "open_orders": [{"order_ref": o["order_ref"], "units": o["units"], "due_on": o["due_on"]} for o in t["open_orders"]],
               "days_to_next_delivery": to_next, "case_size": int(t["case_size"]), "runs_out": runs_out, "overstocked": is_over,
               "cases": cases, "units": units}
        positions.append(pos)
        if runs_out and cases > 0:
            reason = ("%d units on hand, a forecast of %s units a day, %s days of cover, and %d days to the next delivery. "
                      "Forecast need for the lead time of %d days plus %d days, less %d on hand and %d on order: %d cases of %d."
                      % (on_hand, _num(daily, 2), _num(cover), to_next, int(t["lead_time_days"]), target, on_hand, on_order, cases, int(t["case_size"])))
            lines.append({"sku": row["sku"], "supplier_id": t["supplier_id"], "cases": cases, "reason": reason})
        if is_over:
            overstocked.append(row["sku"])
    suppliers = sorted({x["supplier_id"] for x in lines})
    summary = ("%d lines run out before their next delivery, on the forecast of the last four weeks. %d draft purchase orders: %s. "
               "%d lines are overstocked and get no order%s" % (len(lines), len(suppliers), ", ".join(suppliers) or "none", len(overstocked),
               ": " + ", ".join("%s (%s days of cover)" % (x["sku"], x["days_of_cover"]) for x in positions if x["overstocked"]) + "." if overstocked else "."))
    plan = {"lines": lines, "overstocked": overstocked, "summary": summary, "drafted_by": AUTHOR}
    return {"retailer_date": today.isoformat(), "target_cover_days": target, "overstock_days": over, "positions": positions, "plan": plan}


def checked_reads(asked, levels, terms, rules):
    """The three reads, held to the parts the plan is written from: every line with its supply terms, and the two
    figures of the rules. A line the message names must be a line of the stock system."""
    asked, levels, terms, rules = _loaded(asked), _loaded(levels), _loaded(terms), _loaded(rules)
    if not isinstance(rules, dict) or rules.get("target_cover_days") is None or rules.get("overstock_days") is None:
        raise SystemExit("The replenishment rules were not read. %s" % NOTHING)
    for what, read in (("stock levels", levels), ("supply terms", terms)):
        if not isinstance(read, dict) or not isinstance(read.get("items"), list) or not read["items"]:
            raise SystemExit("The %s were not read. %s" % (what, NOTHING))
        if read.get("count") is not None and int(read["count"]) != len(read["items"]):
            raise SystemExit("Only %d of %s %s were read. %s" % (len(read["items"]), read["count"], what, NOTHING))
    if not (levels.get("retailer_date") or terms.get("retailer_date")):
        raise SystemExit("The reads do not give the retailer date, which the days to the next delivery are counted from. %s" % NOTHING)
    held = {t["sku"] for t in terms["items"]}
    lacking = sorted(x["sku"] for x in levels["items"] if x["sku"] not in held)
    if lacking:
        raise SystemExit("The supply terms of %s were not read. %s" % (", ".join(lacking), NOTHING))
    lines = {x["sku"] for x in levels["items"]}
    unknown = [s for s in asked.get("skus", []) if s not in lines]
    if unknown:
        raise SystemExit("The stock system holds no line %s. Line ids look like CH-5502. %s" % (", ".join(unknown), NOTHING))
    return asked, levels, terms, rules


def save_body(asked, levels, terms, rules):
    """The fields of save_replenishment_plan, each given to the Tool step as its own argument."""
    asked, levels, terms, rules = checked_reads(asked, levels, terms, rules)
    plan = make_plan(levels, terms, rules)["plan"]
    return {"lines": plan["lines"], "overstocked": plan["overstocked"], "summary": plan["summary"], "drafted_by": AUTHOR}


def _held(pos):
    if pos["supplier_in_purchasing"] is False:
        return "which the purchasing system holds no record of"
    return "which the purchasing system holds"


def _position(pos, target, over):
    """The sentences on one line, from its position: the figures, the rule that decides, and what follows."""
    out = ["%s %s. Supplier %s %s, %s. %d on hand." % (pos["sku"], _plain(pos["name"]), pos["supplier_id"],
                                                     _plain(pos["supplier_name"]), _held(pos), pos["on_hand"])]
    if pos["days_of_cover"] == "":
        out.append("No unit was sold in the last four weeks, so the rules give no forecast and no days of cover, and no order is drafted.")
        return " ".join(out)
    out.append("Forecast %s units a week, %s a day: %s days of cover." % (pos["weekly_forecast"], pos["daily_forecast"], pos["days_of_cover"]))
    if pos["open_orders"]:
        out += ["Open order %s for %d units, due on %s." % (o["order_ref"], int(o["units"]), o["due_on"]) for o in pos["open_orders"]]
        out.append("The next delivery is %d days away. The lead time is %d days." % (pos["days_to_next_delivery"], pos["lead_time_days"]))
    else:
        out.append("Nothing on order, so the next delivery is the lead time, %d days away." % pos["lead_time_days"])
    cover, to_next = Fraction(pos["days_of_cover"]), pos["days_to_next_delivery"]
    if pos["runs_out"]:
        out.append("%s days of cover is fewer than the %d days to the next delivery, so the line runs out. Forecast need: "
                   "%s units a day for %d days, the lead time of %d days plus %d, less %d on hand and %d on order, rounded up "
                   "to whole cases: %d cases of %d, %d units."
                   % (pos["days_of_cover"], to_next, pos["daily_forecast"], pos["lead_time_days"] + target, pos["lead_time_days"],
                      target, pos["on_hand"], pos["units_on_order"], pos["cases"], pos["case_size"], pos["units"]))
    elif cover == to_next:
        out.append("%s days of cover is exactly the %d days to the next delivery, which is not fewer, so the line does not "
                   "run out and no order is drafted." % (pos["days_of_cover"], to_next))
    else:
        out.append("%s days of cover is not fewer than the %d days to the next delivery, so the line does not run out and "
                   "no order is drafted." % (pos["days_of_cover"], to_next))
    if pos["overstocked"]:
        out.append("%s days of cover is more than %d, so the line is overstocked, and no order is drafted." % (pos["days_of_cover"], over))
    elif cover == over:
        out.append("%s days of cover is exactly %d, which is not more than %d, so the line is not overstocked." % (pos["days_of_cover"], over, over))
    else:
        out.append("%s days of cover is not more than %d, so the line is not overstocked." % (pos["days_of_cover"], over))
    return " ".join(out)


def render_reply(asked, levels, terms, rules, saved):
    """The reply in the shape the instructions set, written only when the system says the plan that was built was saved."""
    body = save_body(asked, levels, terms, rules)
    asked, levels, terms, rules = checked_reads(asked, levels, terms, rules)
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The stock system did not say that the plan was saved. No reply was written. %s" % said)
    if any(draft.get(k) != body[k] for k in ("lines", "overstocked", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved plan, version %s, does not hold the plan that was built. No reply was written. Read the "
                         "saved plans before relying on any of them." % draft["version"])
    got = make_plan(levels, terms, rules)
    target, over = got["target_cover_days"], got["overstock_days"]
    pos = {p["sku"]: p for p in got["positions"]}
    short = [pos[x["sku"]] for x in body["lines"]]
    out = ["Summary",
           "%s, version %s. Retailer date %s." % (_plain(rules.get("document", "")), rules.get("version", ""), got["retailer_date"]),
           "%d lines worked out on the forecast of the last four weeks, all stores together." % len(pos),
           "%d lines run out before their next delivery. %d lines are overstocked." % (len(short), len(body["overstocked"]))]
    if asked["skus"]:
        out.append("Asked about: %s." % ", ".join(asked["skus"]))
    out += ["", RUN_OUT_HEADING, ""]
    if short:
        out += ["| Line | Name | Supplier | On hand | Daily forecast | Days of cover | Days to next delivery | On order | Cases | Units |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %d | %s | %s | %d | %d | %d | %d |" % (
            p["sku"], _plain(p["name"]), p["supplier_id"], p["on_hand"], p["daily_forecast"], p["days_of_cover"],
            p["days_to_next_delivery"], p["units_on_order"], p["cases"], p["units"]) for p in short]
        out += ["", "The daily forecast is a forecast: the units sold in the last four weeks divided by 28."]
    else:
        out.append(NO_RUN_OUT)
    out += ["", ORDERS_HEADING, ""]
    if draft.get("draft_orders"):
        held = {p["supplier_id"]: p for p in got["positions"]}
        for order in draft["draft_orders"]:
            out.append("- %s %s%s: %s." % (order["supplier_id"], _plain(order["supplier_name"]),
                                         "" if held[order["supplier_id"]]["supplier_in_purchasing"] is not False
                                         else " (the purchasing system holds no record of this supplier)",
                                         "; ".join("%s %s, %d cases of %d, %d units" % (x["sku"], _plain(x["name"]), x["cases"], x["case_size"], x["units"])
                                                   for x in order["lines"])))
    else:
        out.append("No draft purchase order: no line runs out.")
    out += ["", OVER_HEADING, ""]
    if body["overstocked"]:
        out += ["- %s %s: %d on hand, %s days of cover, more than %d." % (s, _plain(pos[s]["name"]), pos[s]["on_hand"], pos[s]["days_of_cover"], over)
                for s in body["overstocked"]]
        out.append("No order is drafted for an overstocked line.")
    else:
        out.append("No line is overstocked.")
    if asked["skus"]:
        out += ["", ASKED_HEADING, ""]
        out += ["- " + _position(pos[s], target, over) for s in asked["skus"]]
    out += ["", "Draft: version %s of the plan is saved, with %d draft purchase orders for the buyer." % (draft["version"], len(draft.get("draft_orders") or [])),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py levels.json terms.json rules.json     prints the plan
    import sys
    a, b, c = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:4])
    print(json.dumps(make_plan(a, b, c)["plan"], indent=1))
