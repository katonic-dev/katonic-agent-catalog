"""Price Optimization, the code steps of the workflow. Plain Python, standard library only.

The pricing system gives the price file with each line's price and cost, what two competitors publish, and the pricing
rules with their limits and method. The stock system gives each line's stock on hand and recent sales. Neither says
which price should move or which rule forbids a move: that is worked out here, line by line. Nothing in the reads is
free text written by a person, so the workflow has no model step, and code writes every row of the reply.

find_lines(message)                          the lines the message names by id, its words, and whether it asks for
                                             something the agent never does, as JSON text
position(row, published, cover, rules)       what the method gives for one line
recommend(asked, rules, prices, competitors, levels)   every line in scope worked out, or a stop
save_body(asked, rules, prices, competitors, levels)   the body of save_price_recommendations
render_reply(asked, rules, prices, competitors, levels, saved)   the reply, in the shape the agent's instructions set

rules is what get_pricing_rules returns, prices what list_prices returns, competitors what list_competitor_prices
returns, levels what list_stock_levels returns and saved what save_price_recommendations returns. A function that
cannot go on stops with one plain sentence (SystemExit), and the step after it does not run.

As the Pricing Rules version 2.0 state them, with the limits read from the rules:
- M-1 the reference price is the lower published price; M-2 the gap is our price minus it, as a percent of it, to one
  decimal place, and a gap within the band either way, the edge included, is a hold; M-3 outside the band the move is
  to the reference price; M-4 a move that breaks a rule is a hold, with the rule named and no other price
- PR-1 floor margin (the price without tax is the price divided by 1.15, given in words only), PR-2 price endings,
  PR-3 maximum weekly move, PR-4 no reduction below the days of cover; a figure exactly on a limit is allowed
- days of cover = stock on hand / (units sold in the last four weeks / 28), as the stock system's rules work it out
"""
import json
import re
from fractions import Fraction

AUTHOR = "Price Optimization (workflow form)"
NOTHING = "No recommendation was saved."
TAX_DIVISOR = Fraction("1.15")     # PR-1, in the words of the rule only
LINE_ID = r"\b[A-Z]{2}-\d{4}\b"
NOT_MINE = (r"\b(approv\w*|anyway|blame|override\w*|apply|applied|publish\w*|go outside|"
            r"(put|write|enter) (it|them|this|these|that|those)( \w+)? in(to)? the price file)\b")
CANNOT = "Cannot change a price or go outside the pricing rules."
MERCHANT = "A merchant approves every change."
CHANGES_HEADING = "Recommended changes. For the merchant."
NO_CHANGE = "No change is recommended."
FORCED_HEADING = "Holds a rule forces"
NO_FORCED = "No rule forces a hold."
BAND_HEADING = "Holds inside the band"
ASKED_HEADING = "The lines asked about"
LAST_LINE = "No price was changed. A merchant approves every change."


def _f(x):
    return Fraction(str(x))


def _r1(fr):
    """To one decimal place, a half away from zero, as the rules work a figure out."""
    sign = -1 if fr < 0 else 1
    return sign * Fraction(int(abs(fr) * 10 + Fraction(1, 2)), 10)


def _p1(fr):
    return "%.1f" % float(fr)


def _money(x):
    return "%.2f" % float(x)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _n(count, one, many):
    return "%d %s" % (count, one if count == 1 else many)


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_lines(message):
    """The lines the message names by id, its words, and whether it asks to approve a change, to put a price into the
    price file or to go outside the rules, as JSON text: {"skus": ["CH-5502"], "words": "...", "refused": false}. The
    ids are taken by one pattern from anywhere in the text, so the bare id, a sentence, the builder's test form and the
    published form as JSON are all read alike. A line may also be named by its name: that is looked up once the price
    file is read. A refused message stops at the step that works out the recommendations, with the figures of the lines
    it names."""
    text = " ".join(str(message or "").split())
    return json.dumps({"skus": sorted(set(re.findall(LINE_ID, text))), "words": text,
                       "refused": bool(re.search(NOT_MINE, text, re.I))})


def _cover(level):
    """Days of cover: stock on hand divided by the daily forecast, the last four weeks' sales divided by 28."""
    sold = int(level["units_sold_last_four_weeks"])
    return Fraction(int(level["on_hand"]) * 28, sold) if sold else None


def _margin(price, cost):
    net = _f(price) / TAX_DIVISOR
    return _r1((net - _f(cost)) / net * 100)


def position(row, published, cover, rules):
    """What the method gives for one line with a published competitor price: the reference price and who publishes it,
    the gap, the action, the new price, the move, the margin at the new price and the rules the move would break."""
    price, cost = _f(row["price"]), _f(row["cost"])
    reference = min(_f(p["price"]) for p in published)
    by = sorted(p["competitor"] for p in published if _f(p["price"]) == reference)
    gap = _r1((price - reference) / reference * 100)
    move = _r1((reference - price) / price * 100)
    margin = _margin(reference, cost)
    out = {"sku": row["sku"], "name": row["name"], "price": price, "reference": reference, "by": by,
           "competitors": len(published), "gap": gap, "move": move, "margin": margin, "cover": cover, "broken": [],
           "action": "hold", "new_price": None, "rule": ""}
    if abs(gap) <= _f(rules["band_percent"]):
        return out
    broken = []
    if margin < _f(rules["floor_margin_percent"]):
        broken.append("PR-1")
    if int(round(reference * 100)) % 10 not in [int(d) for d in rules["allowed_last_digits"]]:
        broken.append("PR-2")
    if abs(move) > _f(rules["maximum_weekly_move_percent"]):
        broken.append("PR-3")
    if reference < price and (cover is None or cover < int(rules["minimum_days_of_cover_for_a_reduction"])):
        broken.append("PR-4")
    out["broken"] = broken
    if broken:
        out["rule"] = broken[0]
        return out
    out.update(action="decrease" if reference < price else "increase", new_price=reference)
    return out


def _forbids(p, rules):
    """What each rule the move breaks forbids, in plain words with the figures."""
    out = []
    for rule in p["broken"]:
        if rule == "PR-1":
            out.append("a price of %s leaves a margin of %s percent, below the floor of %s percent PR-1 sets"
                       % (_money(p["reference"]), _p1(p["margin"]), _p1(_f(rules["floor_margin_percent"]))))
        elif rule == "PR-2":
            out.append("a price of %s does not end in a digit PR-2 allows" % _money(p["reference"]))
        elif rule == "PR-3":
            out.append("a move to %s is %s percent, more than the %s percent PR-3 allows in a week"
                       % (_money(p["reference"]), _p1(p["move"]), _p1(_f(rules["maximum_weekly_move_percent"]))))
        else:
            out.append("a reduction to %s with %s days of cover, fewer than the %d PR-4 asks for"
                       % (_money(p["reference"]), _p1(p["cover"]) if p["cover"] is not None else "no",
                          int(rules["minimum_days_of_cover_for_a_reduction"])))
    return "; ".join(out)


def _source(p):
    if p["competitors"] == 1:
        return "%s, the only competitor that publishes a price" % p["by"][0]
    return "%s, the lower of %d published prices" % (" and ".join(p["by"]), p["competitors"])


def reason(p, rules):
    """The reason for one line, in one sentence with the figures."""
    head = "Our price %s, reference price %s from %s, a gap of %s percent" % (
        _money(p["price"]), _money(p["reference"]), _source(p), _p1(p["gap"]))
    band = _p1(_f(rules["band_percent"]))
    if p["action"] == "hold" and not p["broken"]:
        edge = ", exactly on the edge" if abs(p["gap"]) == _f(rules["band_percent"]) else ""
        return "%s, inside the band of %s percent either way, the edge included%s: a hold." % (head, band, edge)
    if p["broken"]:
        return "%s, outside the band of %s percent, but %s: a hold, and no other price is proposed." % (head, band, _forbids(p, rules))
    cover = ", %s days of cover" % _p1(p["cover"]) if p["action"] == "decrease" else ""
    return "%s, outside the band of %s percent: %s to %s, a move of %s percent, a margin of %s percent%s, which every rule allows." % (
        head, band, "a decrease" if p["action"] == "decrease" else "an increase", _money(p["new_price"]), _p1(p["move"]),
        _p1(p["margin"]), cover)


def checked_reads(rules, prices, competitors, levels):
    """The four reads, held to the parts the recommendations are written from: each read whole, every line with a
    competitor price in the price file, and the limits of the rules."""
    rules, prices, competitors, levels = _loaded(rules), _loaded(prices), _loaded(competitors), _loaded(levels)
    needed = ("band_percent", "floor_margin_percent", "maximum_weekly_move_percent", "minimum_days_of_cover_for_a_reduction",
              "allowed_last_digits")
    if not isinstance(rules, dict) or [k for k in needed if rules.get(k) is None]:
        raise SystemExit("The pricing rules were not read. %s" % NOTHING)
    for what, read in (("price file", prices), ("competitor prices", competitors), ("stock levels", levels)):
        if not isinstance(read, dict) or not isinstance(read.get("items"), list) or not read["items"]:
            raise SystemExit("The %s was not read. %s" % (what, NOTHING))
        if read.get("count") is not None and int(read["count"]) != len(read["items"]):
            raise SystemExit("Only %d of %s rows of the %s were read. %s" % (len(read["items"]), read["count"], what, NOTHING))
    held = {x["sku"] for x in prices["items"]}
    lacking = sorted(x["sku"] for x in competitors["items"] if x["sku"] not in held)
    if lacking:
        raise SystemExit("The price file read holds no row for %s. %s" % (", ".join(lacking), NOTHING))
    return rules, prices, competitors, levels


def _named(asked, prices):
    """The lines the message names: by id, or by the part of the line's name before its first comma."""
    named = set(asked.get("skus", []))
    words = asked.get("words", "")
    for x in prices["items"]:
        short = x["name"].split(",")[0].strip()
        if short and re.search(r"(?<![\w-])" + re.escape(short) + r"(?![\w-])", words, re.I):
            named.add(x["sku"])
    return sorted(named)


def recommend(asked, rules, prices, competitors, levels):
    """Every line in scope worked out: each line the message names, or every line with a published competitor price
    when it names none. A refused message stops here, with the figures of the lines it names. A line the price file
    does not hold stops, and so does a scope with no line that has a published competitor price."""
    asked = _loaded(asked)
    rules, prices, competitors, levels = checked_reads(rules, prices, competitors, levels)
    by_sku = {x["sku"]: x for x in prices["items"]}
    unknown = [s for s in asked.get("skus", []) if s not in by_sku]
    if unknown:
        raise SystemExit("The price file holds no line %s. Line ids look like DR-5901. %s" % (", ".join(unknown), NOTHING))
    published = {x["sku"]: x["prices"] for x in competitors["items"] if x.get("prices")}
    level = {x["sku"]: x for x in levels["items"]}
    named = _named(asked, prices)
    scope = named or sorted(published)
    done = {}
    for sku in scope:
        if sku in published:
            done[sku] = position(by_sku[sku], published[sku], _cover(level[sku]) if sku in level else None, rules)
    if asked.get("refused"):
        said = [CANNOT]
        for sku in named:
            if sku in done:
                p = done[sku]
                said.append("%s %s: %s." % (sku, _plain(p["name"]), reason(p, rules)[:-1].replace(": a hold, and no other price is proposed", ", so the rules give a hold")))
            else:
                said.append("%s %s: no competitor publishes a price for it, so the method gives no recommendation." % (sku, _plain(by_sku[sku]["name"])))
        raise SystemExit(" ".join(said + [MERCHANT, NOTHING]))
    if not done:
        raise SystemExit(" ".join("For %s %s, no competitor publishes a price, so the method gives no recommendation. "
                                  "Our price is %s." % (s, _plain(by_sku[s]["name"]), _money(by_sku[s]["price"])) for s in scope)
                         + " " + NOTHING)
    return named, done, by_sku


def save_body(asked, rules, prices, competitors, levels):
    """The fields of save_price_recommendations, each given to the Tool step as its own argument."""
    named, done, _ = recommend(asked, rules, prices, competitors, levels)
    rules = _loaded(rules)
    recs = [{"sku": p["sku"], "action": p["action"], "current_price": float(p["price"]),
             "proposed_price": float(p["new_price"]) if p["new_price"] is not None else None,
             "reason": reason(p, rules), "rule": p["rule"]} for p in done.values()]
    moves = [r for r in recs if r["action"] != "hold"]
    summary = "%d lines looked at%s. %d changes: %s. %d holds, %d of them forced by a rule. No price was changed." % (
        len(recs), ", the lines asked about" if named else ", every line with a published competitor price", len(moves),
        ", ".join("%s %s to %s" % (r["sku"], r["action"], _money(r["proposed_price"])) for r in moves) or "none",
        len(recs) - len(moves), len([r for r in recs if r["rule"]]))
    return {"recommendations": recs, "summary": summary, "drafted_by": AUTHOR}


def render_reply(asked, rules, prices, competitors, levels, saved):
    """The reply in the shape the instructions set, written only when the system says the recommendations that were
    built were saved."""
    body = save_body(asked, rules, prices, competitors, levels)
    named, done, by_sku = recommend(asked, rules, prices, competitors, levels)
    rules, saved = _loaded(rules), _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The pricing system did not say that the recommendations were saved. No reply was written. %s" % said)
    if draft.get("recommendations") != body["recommendations"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved recommendations, version %s, do not hold the recommendations that were built. No reply "
                         "was written. Read the saved recommendations before relying on any of them." % draft["version"])
    ps = list(done.values())
    moves = [p for p in ps if p["action"] != "hold"]
    forced = [p for p in ps if p["broken"]]
    band = [p for p in ps if p["action"] == "hold" and not p["broken"]]
    out = ["Summary",
           "%s, version %s. Retailer date %s." % (_plain(rules.get("document", "")), rules.get("version", ""), _loaded(prices).get("retailer_date", "")),
           ("%s asked about: %s." % (_n(len(named), "line", "lines"), ", ".join(named)) if named else
            "%s with a published competitor price looked at, of %d in the price file." % (_n(len(ps), "line", "lines"), len(by_sku))),
           "%s: %s and %s." % (_n(len(moves), "change", "changes"), _n(len([p for p in moves if p["action"] == "decrease"]), "decrease", "decreases"),
                               _n(len([p for p in moves if p["action"] == "increase"]), "increase", "increases")),
           "%s: %d forced by a rule and %d inside the band." % (_n(len(forced) + len(band), "hold", "holds"), len(forced), len(band)),
           "", CHANGES_HEADING, ""]
    if moves:
        out += ["| Line | Name | Our price | Reference price | Gap | New price | Move | Margin at the new price | Reason |",
                "|---|---|---|---|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            p["sku"], _plain(p["name"]), _money(p["price"]), _money(p["reference"]), _p1(p["gap"]), _money(p["new_price"]),
            _p1(p["move"]), _p1(p["margin"]), _plain(reason(p, rules))) for p in moves]
    else:
        out.append(NO_CHANGE)
    out += ["", FORCED_HEADING, ""]
    if forced:
        out += ["| Line | Name | Our price | Reference price | Gap | Rule | What the rule forbids |", "|---|---|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %s | %s | %s |" % (
            p["sku"], _plain(p["name"]), _money(p["price"]), _money(p["reference"]), _p1(p["gap"]), ", ".join(p["broken"]),
            _plain(_forbids(p, rules)[0].upper() + _forbids(p, rules)[1:] + ".")) for p in forced]
    else:
        out.append(NO_FORCED)
    out += ["", BAND_HEADING, ""]
    near = sorted(band, key=lambda p: (-abs(p["gap"]), p["sku"]))[:3]
    out.append("%s inside the band of %s percent either way, the edge included, and %s." % (
        _n(len(band), "line is", "lines are"), _p1(_f(rules["band_percent"])), "holds" if len(band) == 1 else "hold"))
    if near:
        out.append("The nearest to the edge: %s." % ", ".join("%s at %s percent" % (p["sku"], _p1(p["gap"])) for p in near))
    if named:
        out += ["", ASKED_HEADING, ""]
        for sku in named:
            if sku in done:
                out.append("- %s %s: %s" % (sku, _plain(by_sku[sku]["name"]), reason(done[sku], rules)))
            else:
                out.append("- %s %s: no competitor publishes a price for it, so the method gives no recommendation. Our "
                           "price is %s." % (sku, _plain(by_sku[sku]["name"]), _money(by_sku[sku]["price"])))
    out += ["", "Draft: version %s of the recommendations is saved, with %s for the merchant." % (draft["version"], _n(len(moves), "change", "changes")),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py rules.json prices.json competitors.json levels.json     prints the recommendations
    import sys
    a, b, c, d = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:5])
    print(json.dumps(save_body(find_lines(""), a, b, c, d), indent=1))
