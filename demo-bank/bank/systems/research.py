"""Research: filings, prices and consensus estimates of simulated listed companies, for equity research."""

from __future__ import annotations

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..fields import FiniteNumber, NameOrAgent, a_date
from .research_ratios import check_report, work_out_ratios
from .research_rates import register as register_rate_decisions

KEY = "research"
TITLE = "Equity research data"
LINE = ("Filings, share prices and consensus estimates of simulated listed companies on a simulated exchange, and the "
        "simulated central bank's rate decisions with the treasury's rate view.")


class SourcedFigure(BaseModel):
    label: str = Field(..., min_length=1, description="What the figure is, for example Revenue FY2025 (restated).")
    value: FiniteNumber = Field(..., description="The figure as a number.")
    unit: str = Field("USD million", description="The unit, for example USD million, cents or percent.")
    source_id: str = Field(..., min_length=1, description="Where it came from: a filing id such as FIL-6104, or consensus, or prices.")
    source_note: str = Field("", description="Where in the source, for example the restatement table in the half-year results.")
    line: str = Field("", description="Optional. Which figure of the source it is, so that the system can check it: for a filing or the "
                      "consensus one of revenue, operating_profit, profit_after_tax, eps_cents, dps_cents, net_debt (consensus also "
                      "eps_low_cents, eps_high_cents); for ratios a measure as work_out_research_ratios names it, for example "
                      "revenue_growth or price_to_earnings; for prices one of open, high, low, close, change_pct.")
    period: str = Field("", description="With line: the period, for example FY2025 or H1 2026, or for prices the date, YYYY-MM-DD.")


class Quote(BaseModel):
    source_id: str = Field(..., min_length=1, description="The filing the words are from, for example FIL-6104.")
    words: str = Field(..., min_length=1, description="The words, exactly as the filing gives them.")


class Report(BaseModel):
    title: str = Field(..., min_length=1, description="The title of the report.")
    report: str = Field(..., min_length=1, description="The report, in plain sentences.")
    figures: list[SourcedFigure] = Field(default_factory=list, description="Every figure used in the report, each with its source.")
    points_to_check: list[str] = Field(..., min_length=1, description="What the analyst must check before the report is used, each in one plain sentence.")
    quotes: list[Quote] = Field(default_factory=list, description="Optional. The words of the filings the report quotes, each with its filing.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds filings, share prices and consensus estimates of simulated listed companies, so that research reports can be drafted. "
                                  "It also holds the rate decisions of the simulated central bank, with the treasury's rate view and positions, so that "
                                  "decision briefs can be drafted. "
                                  "A report or a brief is a draft for a person to check. Nothing is published or traded.")
    st = ctx.store
    d = lambda: st.data
    co_p = Path(..., description="Company id, for example RSC-6001.")

    def co_or_404(i):
        c = d()["research_companies"].get(i)
        if not c:
            raise not_found("company", i, "Use list_research_companies to find ids.")
        return c

    def filings_of(cid):
        rows = [f for f in d()["research_filings"].values() if f["company_id"] == cid]
        rows.sort(key=lambda f: (f["published"], f["filing_id"]))
        return rows

    @reg(app, "get", "/companies", "list_research_companies", "List the listed companies",
         "List the companies: company_id, name, ticker, the exchange, sector, the latest close and its date, and the date of the latest filing. "
         "Read the filings of one with list_company_filings.")
    def list_research_companies():
        rows = []
        for c in d()["research_companies"].values():
            px = d()["research_prices"][c["company_id"]][-1]
            fl = filings_of(c["company_id"])
            rows.append({k: c[k] for k in ("company_id", "name", "ticker", "exchange", "sector", "currency")} |
                        {"latest_close": px["close"], "latest_close_date": px["date"], "latest_filing_id": fl[-1]["filing_id"], "latest_filing_date": fl[-1]["published"]})
        return listing(rows)

    @reg(app, "get", "/companies/{company_id}/filings", "list_company_filings", "List a company's filings",
         "List the filings of one company, oldest first: filing_id, type (annual or half_year), the period, the date published and the title. "
         "Read one in full with get_company_filing. A later filing may restate a figure of an earlier one.")
    def list_company_filings(company_id: str = co_p):
        co_or_404(company_id)
        return listing([{k: f[k] for k in ("filing_id", "type", "period", "published", "title")} for f in filings_of(company_id)])

    @reg(app, "get", "/companies/{company_id}/filings/{filing_id}", "get_company_filing", "Get one filing",
         "Read one filing as text with its figures: the headlines, a summary income statement and balance sheet, the dividend, the outlook where there is "
         "one, and the notes. Read the notes and any restatement section with care: a later filing can restate figures of an earlier year, and the "
         "restated figure is then the one to use.")
    def get_company_filing(company_id: str = co_p, filing_id: str = Path(..., description="Filing id, for example FIL-6101.")):
        co_or_404(company_id)
        f = d()["research_filings"].get(filing_id)
        if not f or f["company_id"] != company_id:
            raise not_found("filing", filing_id, "Use list_company_filings to find ids.")
        return f

    @reg(app, "get", "/companies/{company_id}/prices", "get_price_history", "Get the price history",
         "Read the daily share prices of one company: date, open, high, low, close and volume, oldest first, for about the last 26 weeks of trading days. "
         "Filter with date_from and date_to (YYYY-MM-DD). Also the first and last date and the change over the period.")
    def get_price_history(company_id: str = co_p,
                          date_from: str = Query("", description="First date to include, YYYY-MM-DD. Leave empty for no limit."),
                          date_to: str = Query("", description="Last date to include, YYYY-MM-DD. Leave empty for no limit.")):
        c = co_or_404(company_id)
        date_from, date_to = a_date(date_from, "date_from"), a_date(date_to, "date_to")
        rows = [r for r in d()["research_prices"][company_id] if (not date_from or r["date"] >= date_from) and (not date_to or r["date"] <= date_to)]
        change = round(100 * (rows[-1]["close"] / rows[0]["open"] - 1), 2) if rows else 0.0
        return {"company_id": company_id, "ticker": c["ticker"], "currency": c["currency"], "count": len(rows),
                "first_date": rows[0]["date"] if rows else "", "last_date": rows[-1]["date"] if rows else "", "change_pct_over_period": change, "items": rows}

    @reg(app, "get", "/companies/{company_id}/estimates", "get_consensus_estimates", "Get consensus estimates",
         "Read the consensus estimates for one company: the date they were last updated, the number of analysts, and for each year the mean revenue, operating "
         "profit, earnings per share and dividend, and the low and high earnings per share. Compare the date with the date of the latest filing: an estimate "
         "older than a filing may not reflect it.")
    def get_consensus_estimates(company_id: str = co_p):
        co_or_404(company_id)
        return d()["research_estimates"][company_id]

    @reg(app, "get", "/companies/{company_id}/ratios", "work_out_research_ratios", "Work out a company's ratios (reads only)",
         "Work out the ratios of one company from what its filings state, so that no ratio is worked out by hand. For each period, "
         "each figure is the one of the latest filing that gives it, so a restated figure replaces the one first published "
         "(figures_used gives both, and restated lists each). measures gives, each with its period, value, unit, working and "
         "sources: the growth of revenue, operating profit, profit after tax, earnings per share and dividend per share over the "
         "same period of the year before; revenue growth without an amount a filing moves into a period; the operating margin of "
         "each period; at the latest close the market value, the price to earnings and the dividend yield of the latest full year, "
         "the enterprise value (with the net debt of the latest date a filing gives) and enterprise value to operating profit; and "
         "for the consensus the growth it implies over the latest full year, how far it lies from a filing's outlook range, and "
         "the price to earnings on its earnings per share. Percentages and ratios are to one decimal place, rounded half up. A "
         "measure that has no meaning, such as a price to earnings on a loss or on a consensus older than the latest filing, has "
         "value null and a reason. sentences says the same in plain words. It reads only and changes nothing.")
    def work_out_research_ratios(company_id: str = co_p):
        co_or_404(company_id)
        return work_out_ratios(d(), company_id)

    @reg(app, "post", "/companies/{company_id}/report", "save_research_report", "Save a research report (draft)",
         "Save your research report on a company: the report, every figure used with its source, and the points the analyst must check. At least one point "
         "to check is required. A source that names a filing must be a filing of this company. This is a draft: stored with who wrote it, a timestamp and a "
         "version number, earlier versions kept. Nothing is published. When a figure gives its line and period, every figure must, and each is "
         "checked: a filing's figure against what that filing gives, a ratio against work_out_research_ratios, a consensus figure against the "
         "consensus and a price against the prices. Each quote must be in its filing letter for letter. A figure or a quote that fails is "
         "refused with 422 and a sentence that names it, and nothing is saved.")
    def save_research_report(body: Report, company_id: str = co_p):
        c = co_or_404(company_id)
        for fig in body.figures:
            if fig.source_id.upper().startswith("FIL-"):
                f = d()["research_filings"].get(fig.source_id.upper())
                if not f or f["company_id"] != company_id:
                    raise HTTPException(422, f"Source {fig.source_id} is not a filing of {company_id}. Use list_company_filings to find the ids.")
        checked = bool(body.quotes) or any(fig.line.strip() for fig in body.figures)
        if checked:
            check_report(d(), company_id, body.figures, body.quotes)
        payload = {k: val for k, val in body.model_dump().items() if k not in ("drafted_by", "quotes")}
        if checked:
            payload["quotes"] = [q.model_dump() for q in body.quotes]
        else:
            payload["figures"] = [{k: val for k, val in fig.items() if k not in ("line", "period")} for fig in payload["figures"]]
        v = st.add_draft(c, "reports", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "company_id": company_id, "draft": v}

    register_rate_decisions(app, ctx)
    return app
