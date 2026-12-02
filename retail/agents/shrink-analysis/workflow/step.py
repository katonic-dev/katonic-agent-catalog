"""Shrink Analysis, the code steps of the workflow. Plain Python, standard library only.

The stock system gives each store's and each line's loss for a period, with its loss percent, and the tolerance. It
does not say which store or line is beyond tolerance, nor where the loss of a store sits: that is worked out here. The
till rows are added up by store and kind as figures only. A till row holds one field of free text, the reason a
colleague typed, but the analysis gives no reason and no cause, so nothing a person wrote needs reading: the workflow
has no model step, and code writes every row of the reply.

find_period(message, today)                 the period and the store, if any, the message names, as JSON text, or a stop
pick_stores(asked, tolerance, by_store)     the stores whose rows are read, as a JSON list for the Loop
analyse(by_store, by_line, tolerance, tills)   every store and line set against the tolerance, as the save takes it
save_body(asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts)   the body of save_shrink_analysis
render_reply(asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts, saved)   the reply

tolerance is what get_shrink_tolerance returns, by_store and by_line what list_stock_counts returns with those views,
store_rows the list of what list_stock_counts returns with the view rows, one read for each store pick_stores names,
refunds, voids and discounts what list_till_entries returns for the period with that kind, and saved what
save_shrink_analysis returns. A function that cannot go on stops with one plain sentence (SystemExit), and the step after
it does not run.

As the Stock Loss Tolerance version 1.4 states it:
- SL-1: a store is beyond tolerance when its loss value is more than the store tolerance (1.5 percent) of its sales value
- SL-2: a line, all counted stores together, when its loss value is more than the line tolerance (2.5 percent)
- exactly on the tolerance is within it
Both tolerances are read from get_shrink_tolerance. The loss percent saved is the one the count gives.
No cashier id and no approver id leaves this code.
"""
import json
import re
from datetime import date
from fractions import Fraction

AUTHOR = "Shrink Analysis (workflow form)"
NOTHING = "No analysis was written and nothing was saved."
MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december")
SITE_ID = r"\b[RS]-\d{3}\b"
LAST_MONTH = r"\b(last|previous)\s+(complete\s+|full\s+)?month\b"
NOT_MINE = (r"\b(steal\w*|stole\w*|theft\w*|thief|thieves|shoplift\w*|culprit\w*|blame\w*|fault\w*|guilty|who|whom|whose|"
            r"why|cause\w*|because|cashier\w*|approver\w*|camera\w*|footage|cctv|suspend\w*|dismiss\w*|sack\w*|fire|"
            r"interview\w*|search\w*|warn\w*|punish\w*|discipline\w*|investigat\w*)\b")
CANNOT = ("Cannot give a cause or name anyone. A count does not say why stock is missing, and the loss prevention lead "
          "decides what to look into.")
KINDS = ("refund", "void", "discount")
STORES_HEADING = "Stores beyond tolerance. For the loss prevention lead."
LINES_HEADING = "Lines beyond tolerance, all stores together"
TILLS_HEADING = "What the tills hold"
NO_STORE = "No store is beyond tolerance."
NO_LINE = "No line is beyond tolerance."
NO_LINE_TIE = "A till row carries no line, so none of these can be tied to a line that lost stock."
LAST_LINE = "No cause was given and no person was named. The loss prevention lead decides what to look into."


def _f(x):
    return Fraction(str(x))


def _money(x):
    return "{:,.2f}".format(float(x))


def _pct(x):
    return "%.2f" % float(x)


def _loaded(value):
    """A step's output as a Python value. Some steps hand it on as JSON text."""
    return json.loads(value) if isinstance(value, str) else value


def _plain(value):
    """One line of text: no line break, no run of spaces, no vertical bar."""
    return " ".join(str(value if value is not None else "").replace("|", "/").split())


def find_period(message, today=""):
    """The one period and the store, if any, that the message names, as JSON text: {"period": "2026-10", "site_id": ""}.
    A period is read as 2026-10, as October 2026, or as the words last month (the month before today). The period and
    the store are taken by their patterns from anywhere in the text, so the bare value, a sentence, the builder's test
    form and the published form as JSON are all read alike. A message that asks for a cause, for a person or for a step
    against anyone stops with the set sentences, and so do no period, two periods and two stores."""
    text = " ".join(str(message or "").split())
    if re.search(NOT_MINE, text, re.I):
        raise SystemExit("%s %s" % (CANNOT, NOTHING))
    found = set("%s-%s" % (y, m) for y, m in re.findall(r"\b(20\d\d)-(0[1-9]|1[0-2])\b", text))
    for name, year in re.findall(r"\b(" + "|".join(MONTH_NAMES) + r")\s+(20\d\d)\b", text, re.I):
        found.add("%s-%02d" % (year, MONTH_NAMES.index(name.lower()) + 1))
    if re.search(LAST_MONTH, text, re.I) and today:
        day = date.fromisoformat(str(today)[:10])
        found.add("%d-%02d" % (day.year - 1, 12) if day.month == 1 else "%d-%02d" % (day.year, day.month - 1))
    if len(found) != 1:
        raise SystemExit("Please name the period, as year and month, for example 2026-10. The message names %s. %s"
                         % (", ".join(sorted(found)) if found else "none", NOTHING))
    sites = sorted(set(re.findall(SITE_ID, text)))
    if len(sites) > 1:
        raise SystemExit("The message must name one store or none, and it names %s. %s" % (", ".join(sites), NOTHING))
    return json.dumps({"period": found.pop(), "site_id": sites[0] if sites else ""})


def _beyond(row, tol):
    """Beyond tolerance: the loss value is more than the tolerance, as a percent of the sales value. Exactly on is within."""
    return _f(row["loss_value"]) * 100 > _f(tol) * _f(row["sales_value"])


def _till_figures(tills):
    """The till rows added up by store and kind: {site: {kind: [count, total]}}. Figures only."""
    held = {}
    for r in (tills or {}).get("items", []):
        d = held.setdefault(r["site_id"], {"refund": [0, Fraction(0)], "void": [0, Fraction(0)], "discount": [0, Fraction(0)]})
        if r["kind"] in d:
            d[r["kind"]][0] += 1
            d[r["kind"]][1] += _f(r["amount"])
    return held


def _till_line(t):
    return "%d refunds (%s), %d voids (%s), %d discounts (%s)" % (
        t["refund"][0], _money(t["refund"][1]), t["void"][0], _money(t["void"][1]), t["discount"][0], _money(t["discount"][1]))


def analyse(by_store, by_line, tolerance, tills=None):
    store_tol, line_tol = tolerance["store_tolerance_percent"], tolerance["line_tolerance_percent"]
    period = by_store.get("period", "")
    if tills and tills.get("total") is not None and int(tills["total"]) > len(tills.get("items", [])):
        raise SystemExit("Only %d of %s till rows of the period were read. Nothing was analysed." % (len(tills.get("items", [])), tills["total"]))
    held = _till_figures(tills)

    stores = sorted((r for r in by_store["items"] if _beyond(r, store_tol)), key=lambda r: (-_f(r["loss_percent"]), r["site_id"]))
    within = sorted((r for r in by_store["items"] if not _beyond(r, store_tol)), key=lambda r: (-_f(r["loss_percent"]), r["site_id"]))
    lines = sorted((r for r in by_line["items"] if _beyond(r, line_tol)), key=lambda r: (-_f(r["loss_percent"]), r["sku"]))
    next_line = sorted((r for r in by_line["items"] if not _beyond(r, line_tol)), key=lambda r: (-_f(r["loss_percent"]), r["sku"]))

    out_stores = []
    for r in stores:
        note = "Loss of %s on sales of %s, %.2f percent, %d units. The store tolerance is %s percent." % (
            _money(r["loss_value"]), _money(r["sales_value"]), float(r["loss_percent"]), r["loss_units"], store_tol)
        t = held.get(r["site_id"])
        if t:
            note += " The tills hold for the period: %s. A till row carries no line." % _till_line(t)
        out_stores.append({"site_id": r["site_id"], "loss_percent": r["loss_percent"], "note": note})
    out_lines = [{"sku": r["sku"], "loss_percent": r["loss_percent"],
                  "note": "%s: %d units lost, loss of %s on sales of %s, %.2f percent, %d stores counted. The line tolerance is %s percent." % (
                      r["name"], r["loss_units"], _money(r["loss_value"]), _money(r["sales_value"]), float(r["loss_percent"]),
                      r.get("stores_counted", 0), line_tol)} for r in lines]
    summary = "Period %s. %d of %d stores are beyond the store tolerance of %s percent: %s." % (
        period, len(stores), len(by_store["items"]), store_tol,
        ", ".join("%s (%.2f percent)" % (r["site_id"], float(r["loss_percent"])) for r in stores) or "none")
    if within:
        summary += " The nearest of the others is %s at %.2f percent, within tolerance." % (within[0]["site_id"], float(within[0]["loss_percent"]))
    summary += " %d of %d lines are beyond the line tolerance of %s percent: %s." % (
        len(lines), len(by_line["items"]), line_tol,
        ", ".join("%s (%.2f percent)" % (r["sku"], float(r["loss_percent"])) for r in lines) or "none")
    if next_line:
        summary += " The next line is %s at %.2f percent, within tolerance." % (next_line[0]["sku"], float(next_line[0]["loss_percent"]))
    summary += " These are figures. They say nothing about why stock was lost."
    return {"stores_beyond_tolerance": out_stores, "lines_beyond_tolerance": out_lines, "summary": summary,
            "drafted_by": AUTHOR}


def checked_counts(asked, tolerance, by_store, by_line=None):
    """The reads of the tolerance and of the counts, held to the period asked for and to the parts the analysis is
    written from. Each read of the counts must be whole and of the period. A store the message names must be counted."""
    asked, tolerance, by_store = _loaded(asked), _loaded(tolerance), _loaded(by_store)
    period = asked["period"]
    if not isinstance(tolerance, dict) or tolerance.get("store_tolerance_percent") is None or tolerance.get("line_tolerance_percent") is None:
        raise SystemExit("The tolerance was not read. %s" % NOTHING)
    reads = [("by store", by_store)] + ([("by line", _loaded(by_line))] if by_line is not None else [])
    for view, read in reads:
        if not isinstance(read, dict) or not isinstance(read.get("items"), list) or not read["items"]:
            raise SystemExit("The counts of %s %s were not read. %s" % (period, view, NOTHING))
        if read.get("period") != period:
            raise SystemExit("The message names %s and the counts read %s are of %s. %s" % (period, view, read.get("period"), NOTHING))
        if read.get("total") is not None and int(read["total"]) != len(read["items"]):
            raise SystemExit("Only %d of %s counts of %s %s were read. %s" % (len(read["items"]), read["total"], period, view, NOTHING))
    site = asked.get("site_id") or ""
    if site and site not in [r["site_id"] for r in by_store["items"]]:
        raise SystemExit("The stock counts of %s hold no count for %s. The stores counted are %s. %s"
                         % (period, site, ", ".join(sorted(r["site_id"] for r in by_store["items"])), NOTHING))
    return asked, tolerance, by_store, _loaded(by_line)


def pick_stores(asked, tolerance, by_store):
    """The stores whose rows the Loop reads, as JSON text: each store beyond tolerance, highest percent first, and the
    store the message names. Each entry holds the period and the store, for the arguments of the read."""
    asked, tolerance, by_store, _ = checked_counts(asked, tolerance, by_store)
    beyond = sorted((r for r in by_store["items"] if _beyond(r, tolerance["store_tolerance_percent"])),
                    key=lambda r: (-_f(r["loss_percent"]), r["site_id"]))
    sites = [r["site_id"] for r in beyond]
    if asked.get("site_id") and asked["site_id"] not in sites:
        sites.append(asked["site_id"])
    return json.dumps([{"period": asked["period"], "site_id": s} for s in sites])


def checked_store_rows(asked, sites, store_rows):
    """The rows of each store picked, from the reads of the Loop: each read whole, of the period and of one store. A store
    whose rows were not read stops the run, so a short Loop cannot pass as a whole analysis."""
    period, by_site = _loaded(asked)["period"], {}
    for read in _loaded(store_rows) or []:
        read = _loaded(read)
        items = read.get("items") if isinstance(read, dict) else None
        if not isinstance(items, list) or not items:
            continue
        if read.get("total") is not None and int(read["total"]) != len(items):
            raise SystemExit("Only %d of %s rows of %s in %s were read. %s" % (len(items), read["total"], items[0]["site_id"], period, NOTHING))
        if read.get("period") != period or len({r["site_id"] for r in items}) != 1:
            raise SystemExit("A read of the rows is not of one store in %s. %s" % (period, NOTHING))
        by_site[items[0]["site_id"]] = items
    missing = [s for s in sites if s not in by_site]
    if missing:
        raise SystemExit("The rows of %s in %s were not read. %s" % (", ".join(missing), period, NOTHING))
    return by_site


def top_lines(items):
    """The three lines with the most loss value in one store's rows, highest first. A line with no loss is not one."""
    lost = sorted((r for r in items if _f(r["loss_value"]) > 0), key=lambda r: (-_f(r["loss_value"]), r["sku"]))
    return [(r["sku"], _money(r["loss_value"])) for r in lost[:3]]


def _top_text(items):
    return ", ".join("%s (%s)" % pair for pair in top_lines(items)) or "no line lost stock"


def checked_tills(asked, refunds, voids, discounts):
    """The three reads of the till rows put together as one read of the period: each whole, of its own kind and of the period."""
    period, items = _loaded(asked)["period"], []
    for kind, tills in zip(KINDS, (refunds, voids, discounts)):
        tills = _loaded(tills)
        if not isinstance(tills, dict) or not isinstance(tills.get("items"), list):
            raise SystemExit("The %s rows of %s were not read. %s" % (kind, period, NOTHING))
        if tills.get("total") is not None and int(tills["total"]) != len(tills["items"]):
            raise SystemExit("Only %d of %s %s rows of %s were read. %s" % (len(tills["items"]), tills["total"], kind, period, NOTHING))
        wrong = [r["row_id"] for r in tills["items"] if r.get("kind") != kind or not str(r.get("date", "")).startswith(period)]
        if wrong:
            raise SystemExit("The read of the %s rows holds %s, which is not a %s row of %s. %s" % (kind, wrong[0], kind, period, NOTHING))
        items += tills["items"]
    return {"items": items, "total": len(items)}


def save_body(asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts):
    """The fields of save_shrink_analysis, each given to the Tool step as its own argument. Each store's note ends with
    the three lines with the most loss there."""
    asked, tolerance, by_store, by_line = checked_counts(asked, tolerance, by_store, by_line)
    rows = checked_store_rows(asked, [x["site_id"] for x in json.loads(pick_stores(asked, tolerance, by_store))], store_rows)
    body = analyse(by_store, by_line, tolerance, checked_tills(asked, refunds, voids, discounts))
    for x in body["stores_beyond_tolerance"]:
        x["note"] += " The three lines with the most loss value there: %s." % _top_text(rows[x["site_id"]])
    return {"period": asked["period"], "stores_beyond_tolerance": body["stores_beyond_tolerance"],
            "lines_beyond_tolerance": body["lines_beyond_tolerance"], "summary": body["summary"], "drafted_by": AUTHOR}


def _rule_id(tolerance, applies_to):
    found = [r["rule_id"] for r in tolerance.get("rules", []) if r.get("applies_to") == applies_to]
    return found[0] if found else ""


def render_reply(asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts, saved):
    """The reply in the shape the instructions set, written only when the system says the analysis that was built was saved."""
    body = save_body(asked, tolerance, by_store, by_line, store_rows, refunds, voids, discounts)
    asked, tolerance, by_store, by_line = checked_counts(asked, tolerance, by_store, by_line)
    rows = checked_store_rows(asked, [x["site_id"] for x in json.loads(pick_stores(asked, tolerance, by_store))], store_rows)
    held = _till_figures(checked_tills(asked, refunds, voids, discounts))
    period, saved = asked["period"], _loaded(saved)
    draft = saved.get("draft") if isinstance(saved, dict) else None
    if not isinstance(draft, dict) or saved.get("applied") is not True or not draft.get("version"):
        said = _plain(saved.get("detail") or saved.get("message") or "") if isinstance(saved, dict) else ""
        raise SystemExit("The stock system did not say that the analysis of %s was saved. No reply was written. %s" % (period, said))
    if any(draft.get(k) != body[k] for k in ("stores_beyond_tolerance", "lines_beyond_tolerance", "summary")) or draft.get("drafted_by") != AUTHOR:
        raise SystemExit("The saved analysis of %s, version %s, does not hold the analysis that was built. No reply was written. "
                         "Read the analyses of the period before relying on any of them." % (period, draft["version"]))
    store_tol, line_tol = tolerance["store_tolerance_percent"], tolerance["line_tolerance_percent"]
    stores = {r["site_id"]: r for r in by_store["items"]}
    lines = {r["sku"]: r for r in by_line["items"]}
    beyond = [stores[x["site_id"]] for x in body["stores_beyond_tolerance"]]
    beyond_lines = [lines[x["sku"]] for x in body["lines_beyond_tolerance"]]
    out = ["Summary",
           "Period %s. %d stores and %d lines counted." % (period, len(stores), len(lines)),
           "Store tolerance %s percent of sales value (%s). Line tolerance %s percent, all stores together (%s). Exactly on "
           "a tolerance is within it. A tolerance is a percent of sales value, not a number of units."
           % (store_tol, _rule_id(tolerance, "store"), line_tol, _rule_id(tolerance, "line")),
           "%d of %d stores and %d of %d lines are beyond tolerance." % (len(beyond), len(stores), len(beyond_lines), len(lines))]
    site = asked.get("site_id") or ""
    if site:
        r = stores[site]
        out += ["Store %s is %s tolerance: a loss of %s on sales of %s is %s percent, %d units, and the store tolerance is %s percent."
                % (site, "beyond" if _beyond(r, store_tol) else "within", _money(r["loss_value"]), _money(r["sales_value"]),
                   _pct(r["loss_percent"]), r["loss_units"], store_tol),
                "The three lines with the most loss value at %s: %s." % (site, _top_text(rows[site]))]
    out += ["", STORES_HEADING, ""]
    if beyond:
        out += ["| Store | Sales value (USD) | Loss units | Loss value (USD) | Loss percent | The three lines with the most loss there |",
                "|---|---|---|---|---|---|"]
        out += ["| %s | %s | %d | %s | %s | %s |" % (r["site_id"], _money(r["sales_value"]), r["loss_units"], _money(r["loss_value"]),
                                                    _pct(r["loss_percent"]), _top_text(rows[r["site_id"]])) for r in beyond]
    else:
        out.append(NO_STORE)
    within = sorted((r for r in by_store["items"] if not _beyond(r, store_tol)), key=lambda r: (-_f(r["loss_percent"]), r["site_id"]))
    if within:
        out += ["", "The nearest of the other stores is %s at %s percent, within tolerance." % (within[0]["site_id"], _pct(within[0]["loss_percent"]))]
    out += ["", LINES_HEADING, ""]
    if beyond_lines:
        out += ["| Line | Name | Units sold | Loss units | Loss value (USD) | Loss percent |", "|---|---|---|---|---|---|"]
        out += ["| %s | %s | %d | %d | %s | %s |" % (r["sku"], _plain(r["name"]), r["units_sold"], r["loss_units"],
                                                    _money(r["loss_value"]), _pct(r["loss_percent"])) for r in beyond_lines]
    else:
        out.append(NO_LINE)
    others = sorted((r for r in by_line["items"] if not _beyond(r, line_tol)), key=lambda r: (-_f(r["loss_percent"]), r["sku"]))
    if others:
        out += ["", "The next line is %s at %s percent, within tolerance." % (others[0]["sku"], _pct(others[0]["loss_percent"]))]
    out += ["", TILLS_HEADING]
    if beyond:
        empty = {k: [0, Fraction(0)] for k in KINDS}
        out += ["%s: %s in %s." % (r["site_id"], _till_line(held.get(r["site_id"], empty)), period) for r in beyond]
    else:
        out.append("No store is beyond tolerance, so no till row was added up.")
    out += [NO_LINE_TIE, "",
            "Draft: version %s of the analysis of %s is saved. No count was changed." % (draft["version"], period),
            LAST_LINE]
    return "\n".join(out)


if __name__ == "__main__":
    # python step.py by_store.json by_line.json tolerance.json tills.json     prints the analysis
    import sys
    a, b, c, d = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:5])
    print(json.dumps(analyse(a, b, c, d), indent=1))
