"""Research: the ratios of a company worked out from what its filings state, and the checks of a saved report.

The ratio operation only reads. The save of a research report uses it, so a report whose figure differs from its
filing or from the ratio operation, or whose quote is not in its filing letter for letter, is refused before anything
is stored. A report saved the old way, with no line on any figure and no quote, is stored as before.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException

GROWTH = (("revenue", "revenue_growth", "Revenue"), ("operating_profit", "operating_profit_growth", "Operating profit"),
          ("profit_after_tax", "profit_after_tax_growth", "Profit after tax"), ("eps_cents", "eps_growth", "Earnings per share"),
          ("dps_cents", "dps_growth", "Dividend per share"))
LINE_WORDS = {"revenue": "revenue", "operating_profit": "operating profit", "profit_after_tax": "profit after tax",
              "eps_cents": "earnings per share", "dps_cents": "dividend per share", "net_debt": "net debt"}
CONSENSUS_LINES = {"revenue": "revenue_m", "operating_profit": "operating_profit_m", "eps_cents": "eps_cents", "dps_cents": "dps_cents",
                   "eps_low_cents": "eps_low_cents", "eps_high_cents": "eps_high_cents"}
PRICE_LINES = ("open", "high", "low", "close", "change_pct")
SPECIAL = {"eps": "earnings per share", "dps": "dividend per share", "ev": "enterprise value"}


def measure_words(measure: str) -> str:
    text = " ".join(SPECIAL.get(w, w) for w in measure.split("_"))
    return text[0].upper() + text[1:]


def one(x) -> float:
    """To one decimal place, rounded half up: 12.95 is 13.0."""
    return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def ratio(a: float, b: float) -> Decimal:
    return Decimal(str(a)) / Decimal(str(b))


def period_key(p: str) -> tuple:
    """FY2025 sorts after H1 2025 and before H1 2026."""
    p = p.strip()
    return (int(p[-4:]), 1 if p.startswith("FY") else 0)


def prior(p: str) -> str:
    return f"FY{int(p[2:]) - 1}" if p.startswith("FY") else f"H1 {int(p[-4:]) - 1}"


def company_view(data: dict, company_id: str) -> dict:
    """For each period and line, the value of the latest filing that gives it, the filing, and any earlier value it replaces."""
    rows = sorted((x for x in data["research_filing_lines"].values() if x["company_id"] == company_id), key=lambda x: (x["published"], x["filing_id"]))
    view = {}
    for x in rows:
        for period, lines in x["states"].items():
            for line, v in lines.items():
                view.setdefault(period, {})
                old = view[period].get(line)
                view[period][line] = {"value": v, "filing_id": x["filing_id"],
                                      "restated_from": ({"value": old["value"], "filing_id": old["filing_id"]} if old and old["value"] != v
                                                        else (old or {}).get("restated_from"))}
        for period, lines in x["restates"].items():
            for line, (before, after) in lines.items():
                view.setdefault(period, {})
                old = view[period].get(line)
                earlier = old["restated_from"] if old and old["filing_id"] == x["filing_id"] and old["restated_from"] else None
                view[period][line] = {"value": after, "filing_id": x["filing_id"],
                                      "restated_from": earlier or {"value": before, "filing_id": old["filing_id"] if old else x["filing_id"]}}
    return view


def stated_values(data: dict, filing_id: str, period: str, line: str) -> list:
    """Every value one filing gives for a line and a period: the figure it states, and both values of a line it restates."""
    x = data["research_filing_lines"][filing_id]
    vals = []
    if line in x["states"].get(period, {}):
        vals.append(x["states"][period][line])
    if line in x["restates"].get(period, {}):
        vals += list(x["restates"][period][line])
    return vals


def work_out_ratios(data: dict, company_id: str) -> dict:
    c = data["research_companies"][company_id]
    view = company_view(data, company_id)
    filings = sorted((x for x in data["research_filing_lines"].values() if x["company_id"] == company_id), key=lambda x: (x["published"], x["filing_id"]))
    latest_filing = filings[-1]
    periods = sorted(view, key=period_key)
    years = [p for p in periods if p.startswith("FY")]
    latest_fy = years[-1]
    px = data["research_prices"][company_id][-1]
    close, close_date = px["close"], px["date"]
    shares = c["shares_million"]
    measures, sentences = [], []

    def add(measure, period, value, unit, working, sources, reason="", restated=False, basis=""):
        m = {"measure": measure, "period": period, "value": value, "unit": unit, "meaningful": value is not None,
             "working": working, "basis": basis, "sources": sources, "uses_restated_figure": restated,
             "reason": reason or None}
        measures.append(m)
        if value is None:
            sentences.append(f"{measure_words(measure)}, {period}: no meaning. {reason}")
        else:
            word = {"percent": " percent", "times": " times", "USD million": " million"}[unit]
            pre = "USD " if unit == "USD million" else ""
            sentences.append(f"{measure_words(measure)}, {period}: {pre}{value:,.1f}{word}. Working: {working}."
                             + (" It uses a restated figure." if restated else ""))

    # growth over the same period of the year before
    for p in periods:
        q = prior(p)
        if q not in view:
            continue
        for line, name, words_ in GROWTH:
            a, b = view[p].get(line), view[q].get(line)
            if not a or not b:
                continue
            restated = bool(a["restated_from"] or b["restated_from"])
            src = sorted({a["filing_id"], b["filing_id"]})
            working = f"({a['value']} / {b['value']} - 1) x 100"
            if b["value"] <= 0 or a["value"] < 0:
                bad = b if b["value"] <= 0 else a
                add(name, p, None, "percent", working, src, f"{words_} is {'a loss' if bad['value'] < 0 else 'zero'} in {q if bad is b else p}, "
                    "so a growth rate has no meaning.", restated)
            else:
                add(name, p, one((ratio(a["value"], b["value"]) - 1) * 100), "percent", working, src, restated=restated,
                    basis=f"{words_}, {p} against {q}")
        moved = next((x["moved_in"][p] for x in filings if p in x.get("moved_in", {})), None)
        if moved and "revenue" in moved and view.get(q, {}).get("revenue"):
            a, b = view[p]["revenue"]["value"], view[q]["revenue"]["value"]
            less = float(Decimal(str(a)) - Decimal(str(moved["revenue"])))
            add("revenue_growth_without_moved_amount", p, one((ratio(less, b) - 1) * 100), "percent",
                f"(({a} - {moved['revenue']}) / {b} - 1) x 100", sorted({view[p]['revenue']['filing_id']}),
                basis=f"Revenue of {p} without the USD {moved['revenue']} million the filing moves into it")
    # operating margin of each period
    for p in periods:
        a, b = view[p].get("operating_profit"), view[p].get("revenue")
        if a and b and b["value"] > 0:
            add("operating_margin", p, one(ratio(a["value"], b["value"]) * 100), "percent", f"{a['value']} / {b['value']} x 100",
                sorted({a["filing_id"], b["filing_id"]}), restated=bool(a["restated_from"] or b["restated_from"]))
    # valuation at the latest close
    mv = one(Decimal(str(close)) * Decimal(str(shares)))
    add("market_value", close_date, mv, "USD million", f"{close:.2f} x {shares}", ["prices"])
    eps = view[latest_fy].get("eps_cents")
    if eps:
        working = f"{close:.2f} / {Decimal(str(eps['value'])) / 100}"
        if eps["value"] <= 0:
            add("price_to_earnings", latest_fy, None, "times", working, [eps["filing_id"], "prices"],
                f"Earnings per share for {latest_fy} are a loss of {abs(eps['value']):.1f} cents, so a price to earnings ratio has no meaning.",
                bool(eps["restated_from"]))
        else:
            add("price_to_earnings", latest_fy, one(ratio(close, Decimal(str(eps["value"])) / 100)), "times", working,
                [eps["filing_id"], "prices"], restated=bool(eps["restated_from"]))
    dps = view[latest_fy].get("dps_cents")
    if dps:
        add("dividend_yield", latest_fy, one(Decimal(str(dps["value"])) / 100 / Decimal(str(close)) * 100), "percent",
            f"{Decimal(str(dps['value'])) / 100} / {close:.2f} x 100", [dps["filing_id"], "prices"])
    debt_period = max((p for p in periods if "net_debt" in view[p]), key=period_key, default=None)
    if debt_period:
        debt = view[debt_period]["net_debt"]
        ev = one(Decimal(str(mv)) + Decimal(str(debt["value"])))
        add("enterprise_value", close_date, ev, "USD million", f"{mv} + {debt['value']}", [debt["filing_id"], "prices"],
            basis=f"Market value at the close of {close_date} plus net debt at the end of {debt_period}")
        op = view[latest_fy].get("operating_profit")
        if op:
            if op["value"] <= 0:
                add("ev_to_operating_profit", latest_fy, None, "times", f"{ev} / {op['value']}", [op["filing_id"], "prices"],
                    f"Operating profit for {latest_fy} is a loss of USD {abs(op['value'])} million, so this ratio has no meaning.", bool(op["restated_from"]))
            else:
                add("ev_to_operating_profit", latest_fy, one(ratio(ev, op["value"])), "times", f"{ev} / {op['value']}", [op["filing_id"], "prices"],
                    restated=bool(op["restated_from"]))
    # consensus: how it stands against the latest full year and the filing's outlook
    est = data["research_estimates"][company_id]
    stale = est["as_of"] < latest_filing["published"]
    outlook = {}
    for x in filings:
        outlook.update(x.get("outlook", {}))
    for row in est["estimates"]:
        year = row["year"]
        for line, key, name in (("revenue", "revenue_m", "consensus_revenue_growth"), ("operating_profit", "operating_profit_m", "consensus_operating_profit_growth"),
                                ("eps_cents", "eps_cents", "consensus_eps_growth")):
            if year != f"FY{int(latest_fy[2:]) + 1}" or line not in view[latest_fy]:
                continue
            base = view[latest_fy][line]
            working = f"({row[key]} / {base['value']} - 1) x 100"
            if base["value"] <= 0 or row[key] < 0:
                add(name, year, None, "percent", working, ["consensus", base["filing_id"]],
                    f"The consensus or the {latest_fy} figure is a loss, so a growth rate has no meaning.", bool(base["restated_from"]))
            else:
                add(name, year, one((ratio(row[key], base["value"]) - 1) * 100), "percent", working, ["consensus", base["filing_id"]],
                    restated=bool(base["restated_from"]), basis=f"Consensus {year} against {latest_fy}")
        for line, key in (("revenue", "revenue_m"), ("operating_profit", "operating_profit_m")):
            rng = outlook.get(year, {}).get(line)
            if rng:
                lo, hi = rng
                v = row[key]
                diff = one(Decimal(str(v)) - Decimal(str(hi))) if v > hi else one(Decimal(str(v)) - Decimal(str(lo))) if v < lo else 0.0
                where = "above the top of" if v > hi else "below the bottom of" if v < lo else "inside"
                add(f"consensus_{line}_against_outlook", year, diff, "USD million",
                    f"{v} - {hi if v > hi else lo if v < lo else v}", ["consensus", next(x['filing_id'] for x in filings if year in x.get('outlook', {}))],
                    basis=f"The consensus is {where} the filing's range of {lo} to {hi}")
        rng = outlook.get(year, {}).get("revenue_growth")
        if rng:
            g = next((m["value"] for m in measures if m["measure"] == "consensus_revenue_growth" and m["period"] == year), None)
            if g is not None:
                where = "above" if g > rng[1] else "below" if g < rng[0] else "inside"
                sentences.append(f"The consensus revenue growth for {year}, {g} percent, is {where} the filing's outlook of {rng[0]} to {rng[1]} percent.")
        eps_c = row["eps_cents"]
        working = f"{close:.2f} / {Decimal(str(eps_c)) / 100}"
        if stale:
            add("consensus_price_to_earnings", year, None, "times", working, ["consensus", "prices"],
                f"The consensus was last updated on {est['as_of']}, before the latest filing of {latest_filing['published']}, so it is not used in a measure.")
        elif eps_c <= 0:
            add("consensus_price_to_earnings", year, None, "times", working, ["consensus", "prices"],
                f"The consensus earnings per share for {year} are a loss of {abs(eps_c):.1f} cents, so a price to earnings ratio has no meaning.")
        else:
            add("consensus_price_to_earnings", year, one(ratio(close, Decimal(str(eps_c)) / 100)), "times", working, ["consensus", "prices"])
    restated = [{"period": p, "line": line, "value": v["value"], "filing_id": v["filing_id"], "first_published": v["restated_from"]}
                for p in periods for line, v in view[p].items() if v["restated_from"]]
    for r in restated:
        sentences.append(f"{LINE_WORDS[r['line']].capitalize()} for {r['period']} is {r['value']} in {r['filing_id']}, restated from "
                         f"{r['first_published']['value']} in {r['first_published']['filing_id']}. Every ratio here uses {r['value']}.")
    if not restated:
        sentences.append("No filing restates a figure of another.")
    sentences.append(f"The consensus was last updated on {est['as_of']}, " + ("before" if stale else "after")
                     + f" the latest filing, {latest_filing['filing_id']} of {latest_filing['published']}.")
    return {"company_id": company_id, "latest_close": close, "latest_close_date": close_date, "shares_million": shares,
            "latest_full_year": latest_fy, "latest_filing_id": latest_filing["filing_id"], "latest_filing_date": latest_filing["published"],
            "consensus_as_of": est["as_of"], "consensus_older_than_latest_filing": stale,
            "figures_used": {p: {line: {"value": v["value"], "filing_id": v["filing_id"], "first_published": v["restated_from"]}
                                 for line, v in view[p].items()} for p in periods},
            "restated": restated, "measures": measures, "sentences": sentences}


def norm(text: str) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').split())


def check_report(data: dict, company_id: str, figures: list, quotes: list) -> None:
    """Refuses with 422 a report whose figure differs from its filing, the ratio operation, the consensus or the prices,
    or whose quote is not in its filing letter for letter. The sentence names the figure or the quote."""
    filings = {k: v for k, v in data["research_filings"].items() if v["company_id"] == company_id}
    for k, q in enumerate(quotes, start=1):
        fid = q.source_id.strip().upper()
        if fid not in filings:
            raise HTTPException(422, f"Quote {k} names {q.source_id}, which is not a filing of {company_id}. Nothing was saved.")
        said = norm(q.words).strip(" .,;:\"'")
        if not said or said not in norm(filings[fid]["text"]):
            raise HTTPException(422, f"Quote {k}: the words {q.words!r} are not in {fid}, letter for letter. Nothing was saved.")
    ratios = None
    for k, f in enumerate(figures, start=1):
        src, line, period = f.source_id.strip(), f.line.strip(), f.period.strip()
        name = f"Figure {k} ({f.label})"
        if not line:
            raise HTTPException(422, f"{name} gives no line. When one figure of a report gives its line, every figure must. Nothing was saved.")
        if src.upper().startswith("FIL-"):
            vals = stated_values(data, src.upper(), period, line)
            if not vals:
                raise HTTPException(422, f"{name}: {src.upper()} gives no {LINE_WORDS.get(line, line)} for {period or 'the period'}. Nothing was saved.")
            if all(abs(f.value - v) > 0.0001 for v in vals):
                raise HTTPException(422, f"{name} is {f.value}, but {src.upper()} gives " + " or ".join(str(v) for v in vals)
                                         + f" for {LINE_WORDS.get(line, line)}, {period}. Nothing was saved.")
        elif src.lower() == "ratios":
            ratios = ratios or work_out_ratios(data, company_id)
            m = next((x for x in ratios["measures"] if x["measure"] == line and x["period"] == period), None)
            if not m:
                raise HTTPException(422, f"{name}: the research system works out no {line} for {period or 'that period'}. Nothing was saved.")
            if m["value"] is None:
                raise HTTPException(422, f"{name}: the research system gives no value for {line}, {period}. {m['reason']} Nothing was saved.")
            if abs(f.value - m["value"]) > 0.0001:
                raise HTTPException(422, f"{name} is {f.value}, but the research system works out {m['value']} for {line}, {period} "
                                         f"({m['working']}). Nothing was saved.")
        elif src.lower() == "consensus":
            row = next((r for r in data["research_estimates"][company_id]["estimates"] if r["year"] == period), None)
            if not row or line not in CONSENSUS_LINES:
                raise HTTPException(422, f"{name}: the consensus gives no {line} for {period or 'that year'}. Nothing was saved.")
            if abs(f.value - row[CONSENSUS_LINES[line]]) > 0.0001:
                raise HTTPException(422, f"{name} is {f.value}, but the consensus gives {row[CONSENSUS_LINES[line]]} for {line}, {period}. Nothing was saved.")
        elif src.lower() == "prices":
            day = next((r for r in data["research_prices"][company_id] if r["date"] == period), None)
            if not day or line not in PRICE_LINES:
                raise HTTPException(422, f"{name}: the prices give no {line} for {period or 'that date'}. Nothing was saved.")
            want = round(100 * (day["close"] / day["open"] - 1), 2) if line == "change_pct" else day[line]
            if abs(f.value - want) > 0.0001:
                raise HTTPException(422, f"{name} is {f.value}, but the prices give {want} for {line} on {period}. Nothing was saved.")
        else:
            raise HTTPException(422, f"{name}: the source {src} is not a filing of {company_id}, ratios, consensus or prices. Nothing was saved.")
