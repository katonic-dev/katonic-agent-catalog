"""Promotion Review, the code steps of the workflow. Plain Python, standard library only.

The pricing system gives a promotion with its plan, its result, the 14 days before, its neighbouring lines, its costs and
the sentence that says how a review adds up. It gives no net effect and no verdict: the figures are worked out here, in
the order that sentence sets. The till records give the discounts rung by hand, with no line on a row. Nothing in the
records is free text a person wrote that the review needs, so the workflow has no model step, and code writes every
figure of the reply.

find_promotion(message, promotions)      the one finished promotion the message names, and the months to read, or a stop
review(promotion, first, last)           every figure of the review, from the promotion and the two reads of the tills
save_body(promotion, first, last, asked) the fields of save_promotion_review
render_reply(promotion, first, last, asked, saved)   the reply, in the shape the agent's instructions set

promotions is what list_promotions returns, promotion what get_promotion returns, first and last what list_till_entries
returns for the discounts of the promotion's first and last month (the same month twice when it lies in one), and saved
what save_promotion_review returns. A function that cannot go on stops with one plain sentence (SystemExit), and the
step after it does not run.

How the review adds up, as the record says: the line's profit in the promotion, minus its profit in the 14 days before,
minus the profit lost on each neighbouring line whose units fell (units lost times its profit a unit, to the cent), minus
the display and leaflet cost, plus the supplier's funding. Units against plan is units sold over planned units, as a
percent to one decimal place, a half rounded up.
"""
import json
import re
from fractions import Fraction

PROMOTION_ID = r"\bPM-\d+\b"
AUTHOR = "Promotion Review (workflow form)"
NOTHING = "No review was written and nothing was saved."
NOT_MINE = r"\b(cancel\w*|again|repeat\w*|success\w*|fail\w*|worked|should|recommend\w*|stop|change)\b"
CANNOT = ("Cannot draw a conclusion about a promotion, say whether to run it again, or cancel or change one. The category "
          "manager draws the conclusions.")
NO_NEIGHBOUR = "No neighbouring line lost units."
NO_TILL_LINE = "A till row carries no line, so none of them can be tied to the promoted line."
LAST_LINE = "The figures are set out. The category manager draws the conclusions."


def _d(x):
    return Fraction(str(x))


def _money(x):
    """An amount with two decimals and a comma for thousands, such as -1,167.20."""
    cents = round(_d(x) * 100)
    return "%s%s.%02d" % ("-" if cents < 0 else "", "{:,}".format(abs(cents) // 100), abs(cents) % 100)


def _cents(x):
    return Fraction(round(_d(x) * 100), 100)


def _units(x):
    return "{:,}".format(int(x))


def _percent(part, whole):
    """part over whole as a percent to one decimal place, a half rounded up."""
    tenths = (Fraction(part) * 1000 / Fraction(whole) + Fraction(1, 2)).__floor__()
    return "%d.%d" % (tenths // 10, tenths % 10)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_promotion(message, promotions):
    """The one promotion the message names, with the first and the last month of its days, as JSON text. The id is taken
    by its pattern from anywhere in the text, so the bare id, a sentence, the builder's test form, the published form as
    JSON and the arrival's message are all read alike. A message that asks for a conclusion or to cancel or change a
    promotion stops with the set sentences. A message that names no promotion lists the finished ones and asks which,
    and a promotion that is still running stops with the day it ends."""
    text = " ".join(str(message or "").split())
    rows = (_loaded(promotions) or {}).get("items") or []
    if re.search(NOT_MINE, re.sub(PROMOTION_ID, " ", text), re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    named = sorted(set(re.findall(PROMOTION_ID, text)))
    if len(named) != 1:
        done = sorted((r for r in rows if r.get("status") == "finished"), key=lambda r: r["promotion_id"])
        raise SystemExit("Which promotion is meant? The message must name one, and it names %s. The finished promotions: %s. %s"
                         % (", ".join(named) if named else "none",
                            "; ".join("%s, %s %s, %s to %s" % (r["promotion_id"], r["sku"], _plain(r["name"]), r["start_date"],
                                                               r["end_date"]) for r in done) or "none", NOTHING))
    row = [r for r in rows if r.get("promotion_id") == named[0]]
    if not row:
        raise SystemExit("The pricing system holds no promotion %s. %s" % (named[0], NOTHING))
    if row[0].get("status") != "finished":
        raise SystemExit("Promotion %s is still running until %s and has no result to review. %s" % (named[0], row[0]["end_date"], NOTHING))
    return json.dumps({"promotion_id": named[0], "first_month": row[0]["start_date"][:7], "last_month": row[0]["end_date"][:7]})


def checked_promotion(promotion, asked=""):
    """The read of the promotion, held to the promotion asked for and to the parts the review is written from."""
    promotion = _loaded(promotion)
    asked = _loaded(asked)["promotion_id"] if asked else ""
    if not isinstance(promotion, dict) or not promotion.get("promotion_id"):
        raise SystemExit("The read of the promotion did not come back as one promotion. %s" % NOTHING)
    if asked and promotion["promotion_id"] != asked:
        raise SystemExit("The message names %s and the promotion that was read is %s. %s" % (asked, promotion["promotion_id"], NOTHING))
    if promotion.get("status") != "finished" or not promotion.get("result"):
        raise SystemExit("Promotion %s is still running until %s and has no result to review. %s"
                         % (promotion["promotion_id"], promotion.get("end_date"), NOTHING))
    missing = [k for k in ("plan", "the_14_days_before", "neighbouring_lines", "display_and_leaflet_cost", "supplier_funding",
                           "start_date", "end_date") if k not in promotion]
    if missing:
        raise SystemExit("The read of %s lacks %s, which the review is written from. %s"
                         % (promotion["promotion_id"], ", ".join(missing), NOTHING))
    return promotion


def till_discounts(promotion, first, last):
    """The discounts rung by hand at a store (a site whose id starts with S) on a day of the promotion. Each read must be
    whole and hold discounts only."""
    rows = {}
    for read in (first, last):
        read = _loaded(read)
        if not isinstance(read, dict) or not isinstance(read.get("items"), list):
            raise SystemExit("The discounts in the till records were not read. %s" % NOTHING)
        if read.get("total") is not None and int(read["total"]) != len(read["items"]):
            raise SystemExit("Only %d of %s discounts of a month were read. %s" % (len(read["items"]), read["total"], NOTHING))
        if any(r.get("kind") != "discount" for r in read["items"]):
            raise SystemExit("The read of the till records holds a row that is not a discount. %s" % NOTHING)
        rows.update({r["row_id"]: r for r in read["items"]})
    return [r for _, r in sorted(rows.items())
            if str(r.get("site_id", "")).startswith("S") and promotion["start_date"] <= r["date"] <= promotion["end_date"]]


def review(promotion, first, last):
    """Every figure of the review, in the order the record says it adds up."""
    p = promotion
    sold, planned, before = int(p["result"]["units"]), int(p["plan"]["units"]), int(p["the_14_days_before"]["units"])
    displaced = []
    for n in p["neighbouring_lines"]:
        lost = int(n["units_in_the_14_days_before"]) - int(n["units_in_the_promotion"])
        if lost > 0:
            displaced.append({"sku": n["sku"], "name": n["name"], "before": int(n["units_in_the_14_days_before"]),
                              "during": int(n["units_in_the_promotion"]), "units_lost": lost,
                              "profit_lost": _cents(lost * _d(n["profit_a_unit"]))})
    lost_profit = sum((x["profit_lost"] for x in displaced), Fraction(0))
    profit, profit_before = _d(p["result"]["profit"]), _d(p["the_14_days_before"]["profit"])
    display, funding = _d(p["display_and_leaflet_cost"]), _d(p["supplier_funding"])
    net = profit - profit_before - lost_profit - display + funding
    tills = till_discounts(p, first, last)
    return {"sold": sold, "planned": planned, "before": before, "percent": _percent(sold, planned), "displaced": displaced,
            "profit": profit, "profit_before": profit_before, "lost_profit": lost_profit, "display": display,
            "funding": funding, "net": net, "till_count": len(tills),
            "till_total": sum((_d(r["amount"]) for r in tills), Fraction(0))}


def _sum_line(r):
    return "%s (%s - %s - %s - %s + %s)" % (_money(r["net"]), _money(r["profit"]), _money(r["profit_before"]),
                                           _money(r["lost_profit"]), _money(r["display"]), _money(r["funding"]))


def _direction(net):
    return ("The promotion took from profit." if net < 0 else "The promotion added to profit." if net > 0
            else "The promotion left profit where it was.")


def _tills_sentence(p, r):
    return "%d discounts were rung by hand at the stores from %s to %s, %s in all. %s" % (
        r["till_count"], p["start_date"], p["end_date"], _money(r["till_total"]), NO_TILL_LINE)


def save_body(promotion, first, last, asked=""):
    """The fields of save_promotion_review, each given to the Tool step as its own argument."""
    p = checked_promotion(promotion, asked)
    r = review(p, first, last)
    findings = ["%s sold %s units against a plan of %s, %s percent, and %s in the 14 days before." % (
        p["sku"], _units(r["sold"]), _units(r["planned"]), r["percent"], _units(r["before"]))]
    findings += ["%s %s sold %s units against %s in the 14 days before: %s units and %s of profit lost." % (
        x["sku"], _plain(x["name"]), _units(x["during"]), _units(x["before"]), _units(x["units_lost"]), _money(x["profit_lost"]))
        for x in r["displaced"]] or [NO_NEIGHBOUR]
    findings.append("Net effect on profit %s. %s" % (_sum_line(r), _direction(r["net"])))
    findings.append(_tills_sentence(p, r))
    return {"promotion_id": p["promotion_id"], "units_sold": r["sold"], "units_planned": r["planned"],
            "displaced": [{"sku": x["sku"], "units_lost": x["units_lost"]} for x in r["displaced"]],
            "net_effect_on_profit": float(_cents(r["net"])), "findings": findings,
            "summary": "%s on %s: net effect on profit %s." % (p["promotion_id"], p["sku"], _money(r["net"])),
            "drafted_by": AUTHOR}


def render_reply(promotion, first, last, asked, saved):
    """The reply in the shape the instructions set, written only when the system says the review that was built was saved."""
    body = save_body(promotion, first, last, asked)
    p, saved = checked_promotion(promotion), _loaded(saved)
    r = review(p, first, last)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The pricing system did not say that the review of %s was saved. No reply was written. %s"
                         % (p["promotion_id"], said))
    keys = ("units_sold", "units_planned", "displaced", "net_effect_on_profit", "findings", "summary")
    if any(draft.get(k) != body[k] for k in keys) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved review of %s, version %s, does not hold the review that was built. No reply was written. "
                         "Read the reviews on the promotion before relying on any of them." % (p["promotion_id"], draft["version"]))
    out = ["Summary",
           "%s: %s %s, %s." % (p["promotion_id"], p["sku"], _plain(p["name"]), _plain(p["mechanic"])),
           "From %s to %s, %s days. Normal price %s, promotion price %s." % (
               p["start_date"], p["end_date"], p.get("days", ""), _money(p["normal_price"]), _money(p["promotion_price"])),
           "", "Against the plan",
           "Planned units: %s" % _units(r["planned"]),
           "Units sold: %s, %s percent of the plan" % (_units(r["sold"]), r["percent"]),
           "Units in the 14 days before: %s, so the promotion sold %s %s" % (
               _units(r["before"]), _units(abs(r["sold"] - r["before"])), "more" if r["sold"] >= r["before"] else "fewer"),
           "", "What it displaced"]
    if r["displaced"]:
        out += ["", "| Line | Name | Units before | Units in the promotion | Units lost | Profit lost (USD) |",
                "|---|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %s | %s |" % (x["sku"], _plain(x["name"]), _units(x["before"]), _units(x["during"]),
                                                   _units(x["units_lost"]), _money(x["profit_lost"])) for x in r["displaced"]]
        out.append("")
    else:
        out += [NO_NEIGHBOUR, ""]
    out += ["What it did to profit",
            "Profit in the promotion: %s" % _money(r["profit"]),
            "Profit in the 14 days before: %s" % _money(r["profit_before"]),
            "Profit lost on neighbouring lines: %s" % _money(r["lost_profit"]),
            "Display and leaflet cost: %s" % _money(r["display"]),
            "Supplier funding: %s" % _money(r["funding"]),
            "Net effect on profit: %s" % _sum_line(r),
            _direction(r["net"]),
            "", "What the tills hold", _tills_sentence(p, r),
            "", "Draft: version %s of the review is saved on promotion %s. Nothing was changed." % (draft["version"], p["promotion_id"]),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py promotion.json first_month.json last_month.json     prints the body of the save
    import sys
    reads = [json.load(open(x, encoding="utf-8")) for x in sys.argv[1:4]]
    print(json.dumps(save_body(*reads), indent=1))
