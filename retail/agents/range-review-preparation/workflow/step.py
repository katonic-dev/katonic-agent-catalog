"""Range Review Preparation, the code steps of the workflow. Plain Python, standard library only.

The pricing system gives each line of a category with its sales, margin, facings, sales for each facing and
availability, and the thresholds with their measures and limits. The stock system gives each line's stock and recent
sales and the overstock limit. Neither says which line is below a threshold: that is worked out here, line by line.
Nothing in the reads is free text written by a person, so the workflow has no model step, and code writes every row of
the reply.

find_category(message)                          the one category the message names, as text, or a stop
below(line, thresholds)                         the thresholds one line is below, with the figure and the limit
save_body(category, thresholds, data, levels, stock_rules)   the body of save_range_review_pack
render_reply(category, thresholds, data, levels, stock_rules, saved)   the reply, in the shape the instructions set

thresholds is what get_range_review_thresholds returns, data what get_range_review_data returns for the category,
levels what list_stock_levels returns for the category, stock_rules what get_replenishment_rules returns and saved what
save_range_review_pack returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step
after it does not run.

As the Range Review Thresholds version 3.0 state them: a line is below a threshold when its figure for the measure is
lower than the limit (RT-1 sales for each facing for each week, RT-2 margin, RT-3 availability). Exactly on is not
below. The measures and the limits are read from the thresholds. Days of cover are stock on hand divided by the last
four weeks' sales over 28; a line is overstocked above the overstock days of the stock system's rules.
"""
import json
import re
from fractions import Fraction

AUTHOR = "Range Review Preparation (workflow form)"
NOTHING = "No pack was written and nothing was saved."
CATEGORIES = ("ambient_grocery", "chilled_food", "frozen_food", "bakery", "fresh_produce", "drinks", "household",
              "personal_care")
NOT_MINE = (r"\b(delist\w*|de-list\w*|discontinu\w*|drop|dropp\w*|keep|kept|replac\w*|remov\w*|reprice\w*|range out|"
            r"give the space|more space|less space|cut the range)\b")
CANNOT = "Cannot decide a listing or a delisting. The buying team decides every listing and delisting."
EVERY_HEADING = "Every line"
BELOW_HEADING = "Lines below a threshold. For the buying team."
NO_LINE = "No line of this category is below a threshold."
LAST_LINE = "Nothing was listed or delisted. The buying team decides."


def _f(x):
    return Fraction(str(x))


def _p1(x):
    return "%.1f" % float(x)


def _money(x):
    return "{:,.2f}".format(float(x))


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_category(message):
    """The one category the message names, as the system writes it: frozen_food. It is read as the system writes it or
    with a space or a hyphen between its words, from anywhere in the text, so the bare value, a sentence, the builder's
    test form and the published form as JSON are all read alike. A message that asks to list, delist, keep or replace a
    line stops with the set sentences, and so do no category and two categories."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = [c for c in CATEGORIES if re.search(r"(?<![A-Za-z])" + c.replace("_", "[ _-]") + r"(?![A-Za-z])", text, re.I)]
    if len(found) != 1:
        raise SystemExit("Please name one category, as the system writes it: %s. The message names %s. %s"
                         % (", ".join(CATEGORIES), ", ".join(found) if found else "none", NOTHING))
    return found[0]


def _figure(threshold, value):
    return _money(value) if threshold["measure"] == "sales_per_facing_per_week" else _p1(value) + " percent"


def _measure(threshold):
    return threshold["measure"].replace("_", " ").replace(" percent", "").capitalize()


def below(line, thresholds):
    """The thresholds one line is below, in their order, and the figure and the limit of each, in plain words."""
    ids, said = [], []
    for t in thresholds["thresholds"]:
        if _f(line[t["measure"]]) < _f(t["below"]):
            ids.append(t["threshold_id"])
            said.append("%s %s, below %s" % (_measure(t), _figure(t, line[t["measure"]]),
                                            _money(t["below"]) if t["measure"] == "sales_per_facing_per_week" else _p1(t["below"])))
    return ids, "; ".join(said)


def on_the_limit(line, thresholds):
    """The thresholds a line sits exactly on, and is therefore not below."""
    return [t["threshold_id"] for t in thresholds["thresholds"] if _f(line[t["measure"]]) == _f(t["below"])]


def _cover(level):
    sold = int(level["units_sold_last_four_weeks"])
    return Fraction(int(level["on_hand"]) * 28, sold) if sold else None


def checked_reads(category, thresholds, data, levels, stock_rules):
    """The four reads, held to the category asked for and to the parts the pack is written from."""
    category = str(category).strip()
    thresholds, data, levels, stock_rules = _loaded(thresholds), _loaded(data), _loaded(levels), _loaded(stock_rules)
    if not isinstance(thresholds, dict) or not thresholds.get("thresholds"):
        raise SystemExit("The thresholds were not read. %s" % NOTHING)
    if not isinstance(stock_rules, dict) or stock_rules.get("overstock_days") is None:
        raise SystemExit("The stock rules were not read. %s" % NOTHING)
    if not isinstance(data, dict) or data.get("category") != category or not isinstance(data.get("lines"), list) or not data["lines"]:
        raise SystemExit("The range review data of %s were not read. %s" % (category, NOTHING))
    if data.get("count") is not None and int(data["count"]) != len(data["lines"]):
        raise SystemExit("Only %d of %s lines of %s were read. %s" % (len(data["lines"]), data["count"], category, NOTHING))
    wrong = [x["sku"] for x in data["lines"] if x.get("category") != category]
    if wrong:
        raise SystemExit("The read of %s holds %s, which is not a line of the category. %s" % (category, wrong[0], NOTHING))
    if not isinstance(levels, dict) or not isinstance(levels.get("items"), list):
        raise SystemExit("The stock of %s was not read. %s" % (category, NOTHING))
    held = {x["sku"] for x in levels["items"]}
    lacking = [x["sku"] for x in data["lines"] if x["sku"] not in held]
    if lacking:
        raise SystemExit("The stock of %s was not read. %s" % (", ".join(lacking), NOTHING))
    return category, thresholds, data, levels, stock_rules


def _cover_text(level, over):
    cover = _cover(level)
    if cover is None:
        return "no sales in the last four weeks"
    return _p1(cover) + (", overstocked (more than %d)" % over if cover > over else "")


def save_body(category, thresholds, data, levels, stock_rules):
    """The fields of save_range_review_pack, each given to the Tool step as its own argument."""
    category, thresholds, data, levels, stock_rules = checked_reads(category, thresholds, data, levels, stock_rules)
    level = {x["sku"]: x for x in levels["items"]}
    over = int(stock_rules["overstock_days"])
    rows = []
    for x in sorted(data["lines"], key=lambda r: r["sku"]):
        ids, said = below(x, thresholds)
        if ids:
            rows.append({"sku": x["sku"], "thresholds": ids,
                         "note": "%s. Days of cover %s." % (said[0].upper() + said[1:], _cover_text(level[x["sku"]], over))})
    summary = "%d of %d lines of %s are below a threshold%s. Nothing was listed or delisted." % (
        len(rows), len(data["lines"]), category,
        ": " + ", ".join("%s (%s)" % (r["sku"], ", ".join(r["thresholds"])) for r in rows) if rows else "")
    return {"category": category, "lines_below_thresholds": rows, "summary": summary, "drafted_by": AUTHOR}


def render_reply(category, thresholds, data, levels, stock_rules, saved):
    """The reply in the shape the instructions set, written only when the system says the pack that was built was saved."""
    body = save_body(category, thresholds, data, levels, stock_rules)
    category, thresholds, data, levels, stock_rules = checked_reads(category, thresholds, data, levels, stock_rules)
    saved = _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The pricing system did not say that the pack for %s was saved. No reply was written. %s" % (category, said))
    if draft.get("lines_below_thresholds") != body["lines_below_thresholds"] or draft.get("summary") != body["summary"] or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved pack for %s, version %s, does not hold the pack that was built. No reply was written. Read "
                         "the packs of the category before relying on any of them." % (category, draft["version"]))
    level = {x["sku"]: x for x in levels["items"]}
    over = int(stock_rules["overstock_days"])
    lines = sorted(data["lines"], key=lambda r: r["sku"])
    out = ["Summary", "Category %s: %d lines." % (category, len(lines)),
           "%s, version %s." % (_plain(thresholds.get("document", "")), thresholds.get("version", ""))]
    out += ["%s: %s" % (t["threshold_id"], _plain(t["text"])) for t in thresholds["thresholds"]]
    out += ["%d of %d lines are below a threshold." % (len(body["lines_below_thresholds"]), len(lines)),
            "", EVERY_HEADING, "",
            "| Line | Name | Sales, 13 weeks (USD) | Margin | Facings | Sales per facing per week | Availability |",
            "|---|---|---|---|---|---|---|"]
    out += ["| %s | %s | %s | %s | %d | %s | %s |" % (x["sku"], _plain(x["name"]), _money(x["sales_13_weeks_value"]),
                                                    _p1(x["margin_percent"]), int(x["facings"]),
                                                    _money(x["sales_per_facing_per_week"]), _p1(x["availability_percent"]))
            for x in lines]
    out += ["", BELOW_HEADING, ""]
    by_sku = {x["sku"]: x for x in lines}
    if body["lines_below_thresholds"]:
        out += ["| Line | Name | Below | The figure and the limit | Days of cover |", "|---|---|---|---|---|"]
        for r in body["lines_below_thresholds"]:
            x = by_sku[r["sku"]]
            out.append("| %s | %s | %s | %s | %s |" % (x["sku"], _plain(x["name"]), ", ".join(r["thresholds"]),
                                                     _plain(below(x, thresholds)[1]), _cover_text(level[x["sku"]], over)))
    else:
        out.append(NO_LINE)
    exact = [(x, on_the_limit(x, thresholds)) for x in lines if on_the_limit(x, thresholds)]
    if exact:
        out += ["", "Exactly on a threshold, and so not below it: %s." % "; ".join(
            "%s %s, %s" % (x["sku"], _plain(x["name"]), ", ".join(ids)) for x, ids in exact)]
    out += ["", "Draft: version %s of the pack for %s is saved. Nothing in the range was changed." % (draft["version"], category),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py category thresholds.json data.json levels.json stock_rules.json     prints the pack
    import sys
    a, b, c, d = (json.load(open(p, encoding="utf-8")) for p in sys.argv[2:6])
    print(json.dumps(save_body(sys.argv[1], a, b, c, d), indent=1))
