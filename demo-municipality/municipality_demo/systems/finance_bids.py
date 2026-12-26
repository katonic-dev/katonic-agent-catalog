"""Finance, the written part: each budget bid as the service wrote it, read raw, the budget guidance in words, the
service's budget and outturn, the earlier bids of the service, and the operation that works out the figures of a bid.
Registered on the finance app by finance.build.

A reader that reviews a bid itself reads it here, raw: the bid as submitted with the list of its parts, each part's words
(the business case, the cost table by year with its own totals, and each attachment: a supplier's quote, a usage report,
an outturn note), the guidance section by section, the service's budget for the current year and its budget and outturn
for the last three years, and the bids the service made in earlier rounds with the budget panel's outcome. None of these
marks a bid.

One operation works out the figures: given what the reader found (each cost line by year as the table states it, the
totals the table states, each figure of the business case, each saving claimed with its year), it gives the table added
up against its stated totals, each figure against the table, the bid against the service's budget and its three-year
outturn, recurring against one-off, the payback on the savings as claimed, and the recurring spend and the payback against
the guidance's limits. Sums only: it marks no rule, ranks no bid and saves nothing. The measured read of a bid stays as it
was. Nothing here approves, cuts or ranks a bid.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import usd
from ..seed_finance_bids import PAYBACK_YEARS, RECURRING_LIMIT_PERCENT
from .given_text import Figure, SignedFigure

CENT = Decimal("0.01")
YEARS = 3


def _dec(x) -> Decimal:
    return Decimal(str(x))


def _money(x: Decimal) -> float:
    return float(x.quantize(CENT, rounding=ROUND_HALF_UP))


def _flat(text) -> str:
    return " ".join(str(text or "").split())


def quote_texts(d: dict, bid: dict) -> dict:
    """The words a quote of a review row may be taken from, by id: the bid's parts (BBP-), the guidance's sections
    (BGS-) and the earlier bids of the bid's service (BBE-)."""
    file = bid_file(d, bid)
    texts = {p["part_id"]: _flat(p["text"]) for p in file["parts"]}
    texts.update({s["section_id"]: _flat(s["text"]) for s in d.get("fn_guidance", {}).values()})
    texts.update({e["id"]: _flat(e["text"]) for e in d.get("fn_earlier_bids", {}).values()
                  if e["service_id"] == file["service_id"]})
    return texts


def bid_file(d: dict, bid: dict) -> dict:
    """The service a bid is from and the parts it was written in, in their order."""
    service = next((s["id"] for s in d.get("fn_services", {}).values() if bid["id"] in s.get("bid_ids", [])), None)
    return {"service_id": service, "parts": [p for p in d.get("fn_bid_parts", {}).values() if p["bid_id"] == bid["id"]]}


class LineFound(ForgivingModel):
    line: str = Field(..., min_length=1, description="The cost line of the bid, as the table names it, for example Lockers.")
    amounts_usd: list[SignedFigure] = Field(..., description="The amount the table states for the line in year 1, 2 and 3, in USD.")


class FigureFound(ForgivingModel):
    figure: int = Field(..., ge=1, description="The figure's number, 1, 2 and on, in the order the reader gives them.")
    amount_usd: Figure = Field(..., ge=0, description="An amount the business case or an attachment gives, in USD.")


class SavingFound(ForgivingModel):
    saving: int = Field(..., ge=1, description="The saving's number, 1, 2 and on, in the order the reader gives them.")
    year: int = Field(..., ge=1, le=YEARS, description="The first year of the bid the saving is claimed for: 1, 2 or 3.")
    amount_usd: Figure = Field(..., ge=0, description="The saving claimed a year, in USD.")
    counted_again: bool = Field(False, description="True where the reader found the saving is another claimed already.")


class FiguresAsked(ForgivingModel):
    lines: list[LineFound] = Field(default_factory=list, description="Each cost line of the table with its three years.")
    stated_totals_usd: list[SignedFigure] | None = Field(None, description="The totals the table states for year 1, 2 and 3.")
    stated_overall_usd: SignedFigure | None = Field(None, description="The three-year total the table states, in USD.")
    figures: list[FigureFound] = Field(default_factory=list, description=(
        "Each amount the business case gives for the cost of the bid, and each cost an attachment gives that the reader "
        "found left out of the table."))
    savings: list[SavingFound] = Field(default_factory=list, description="Each saving the bid claims, a year.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    bid_p = Path(..., description="The bid's id, for example BBD-4501.")
    service_p = Path(..., description="The service's id, for example BSV-41.")

    def bid_or_404(bid_id: str) -> dict:
        b = d().get("fn_bids", {}).get(bid_id.strip().upper())
        if b is None:
            raise not_found("budget bid", bid_id, "The finance system holds no budget bid with that id. Nothing else was "
                                                  "looked up and nothing was saved.")
        return b

    def service_or_404(service_id: str) -> dict:
        s = d().get("fn_services", {}).get(service_id.strip().upper())
        if s is None:
            raise not_found("service", service_id, "The finance system holds no service with that id. Nothing else was "
                                                   "looked up.")
        return s

    def file_of(b: dict) -> dict:
        return bid_file(d(), b)

    def earlier_of(service_id: str, with_text: bool) -> list[dict]:
        return [{k: v for k, v in e.items() if with_text or k != "text"}
                for e in d().get("fn_earlier_bids", {}).values() if e["service_id"] == service_id]

    def guidance() -> list[dict]:
        return [dict(s) for s in d().get("fn_guidance", {}).values()]

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/bids/{bid_id}/file", "get_budget_bid_file", "Get one budget bid as written, with the list of its parts",
         "Read one budget bid as the service sent it: the bid as submitted (id, status, department, the service's id "
         "(BSV-), title, purpose, the amount asked for, whether the cost goes on, the cost of the later years, the date "
         "submitted and each line), the list of its parts, each with its id (BBP-, the bid's number and the part's place), "
         "its kind (business case, cost table, supplier quote, usage report, outturn note) and its title, and the bids the "
         "same service made in earlier rounds (BBE-) with the budget panel's outcome. The words of each part and of each "
         "earlier bid come with the read of the part, or here with with_text set to true; with with_guidance set to true "
         "the read also gives the budget guidance section by section. Nothing is worked out and no rule is measured. "
         "Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_budget_bid_file(
            bid_id: str = bid_p,
            with_text: bool = Query(False, description="True to give the words of every part and earlier bid in the same "
                                                       "read."),
            with_guidance: bool = Query(False, description="True to give the budget guidance, section by section, in the "
                                                           "same read.")):
        b = bid_or_404(bid_id)
        f = file_of(b)
        parts = [{k: v for k, v in p.items() if k != "bid_id" and (with_text or k != "text")} for p in f["parts"]]
        extra = {"guidance": guidance()} if with_guidance else {}
        return {**extra, **{k: v for k, v in b.items() if k != "review_drafts"}, "service_id": f["service_id"],
                "parts": parts, "earlier_bids": earlier_of(f["service_id"], with_text),
                "drafts_on_file": {"budget_bid_reviews": len(b.get("review_drafts", []))},
                "sentence": (f"{b['id']} as written, with {len(parts)} parts: "
                             + "; ".join(f"{p['part_id']} {p['kind']}" for p in parts) + ".")}

    @reg(app, "get", "/bid-parts/{part_id}", "get_budget_bid_part", "Get the words of one part of a budget bid",
         "Read one part of a budget bid as the service sent it: its id, the bid it belongs to, its kind (business case, "
         "cost table, supplier quote, usage report, outturn note), its title and its words as text. The words are the "
         "service's: the system reads nothing in them. A part id the system does not hold answers 404 with the id written "
         "out.")
    def get_budget_bid_part(part_id: str = Path(..., description="The part's id, for example BBP-4501-1.")):
        found = d().get("fn_bid_parts", {}).get(part_id.strip().upper())
        if found is None:
            raise not_found("part", part_id, "The finance system holds no part of a budget bid with that id. Nothing "
                                             "else was looked up.")
        return dict(found)

    @reg(app, "get", "/budget-guidance", "get_budget_guidance", "Get the budget guidance, section by section",
         "Read the budget guidance of the budget round in words, section by section, each with its id (BGS-1 to BGS-5) and "
         "heading: the purpose and scope, with the rule on a bid refused before; what a bid must contain, C1 to C6; the "
         "tests a bid is held to; the limit on recurring spend; and the rule on savings with the payback period. Raw "
         "words: no bid is judged.")
    def get_budget_guidance():
        items = guidance()
        return listing(items, sentence=f"The budget guidance, in {len(items)} sections.")

    @reg(app, "get", "/services/{service_id}/budget", "get_service_budget_history",
         "Get a service's budget and its outturn for the last three years",
         "Read one service's money as recorded: its id (BSV-), the department, the current year with its budget, and for "
         "each of the last three years the budget and the outturn (what the service spent), in USD. Raw records: "
         "differences and shares are worked out by the operation that works out the figures of a bid. An id the system "
         "does not hold answers 404.")
    def get_service_budget_history(service_id: str = service_p):
        return {k: v for k, v in service_or_404(service_id).items() if k != "bid_ids"}

    @reg(app, "get", "/services/{service_id}/earlier-bids", "list_earlier_budget_bids",
         "List the bids a service made in earlier rounds",
         "List the budget bids one service made in earlier budget rounds: id (BBE-), title, the round, the date submitted, "
         "the budget panel's outcome (funded or refused) with the panel's note and, with with_text set to true, the words "
         "of the bid. Raw records. None answers 200 with an empty list and a sentence. A service id the system does not "
         "hold answers 404.")
    def list_earlier_budget_bids(
            service_id: str = service_p,
            with_text: bool = Query(False, description="True to give the words of every earlier bid.")):
        s = service_or_404(service_id)
        items = earlier_of(s["id"], with_text)
        return listing(items, service_id=s["id"], sentence=(
            f"{s['id']}: {len(items)} earlier bid{'' if len(items) == 1 else 's'}." if items else
            f"The finance system holds no earlier bid of {s['id']}."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/bids/{bid_id}/figures", "work_out_budget_bid_figures",
         "Work out the sums of a budget bid (reads only)",
         "Given a budget bid and what a reader found in it (each cost line with the amount the table states for year 1, 2 "
         "and 3; the totals the table states; each amount the business case gives for the cost of the bid, and each cost "
         "an attachment gives that the table leaves out; each saving claimed a year, with the first year it is claimed "
         "for and whether the reader found it counted again), work out the sums. Each line added up over the three years "
         "and whether it goes on after year 1. The lines added up year by year and over three years against the totals "
         "the table states. Each figure against the table: whether it is a line's amount in a year, a line over three "
         "years, a year's sum or stated total, or the three-year sum or stated total. Recurring spend in a full year (the "
         "larger of years 2 and 3) against one-off spend. The bid's year 1 against the service's budget for the current "
         "year, and the service's budget against its outturn in each of the last three years. The savings added up year "
         "by year against the cost added up year by year, as claimed and with the savings counted again left out, and "
         "the year each pays back. The recurring spend against the guidance's limit of "
         f"{RECURRING_LIMIT_PERCENT:g}% of the service's budget, and the payback against its limit of {PAYBACK_YEARS} "
         "years. Sums only: it marks no rule, ranks no bid, saves nothing and changes nothing. A line that is not the "
         "bid's, a line or a set of totals that does not give three years, or a saving counted again with no saving "
         "before it is refused with 422. A bid id the system does not hold answers 404.")
    def work_out_budget_bid_figures(bid_id: str = bid_p, body: FiguresAsked | None = Body(None)):
        b = bid_or_404(bid_id)
        body = body or FiguresAsked()
        names = {_flat(ln["description"]).lower(): ln["description"] for ln in b["lines"]}
        faults, found = [], {}
        for x in body.lines:
            key = _flat(x.line).lower()
            if key not in names:
                faults.append(f"{x.line} is not a cost line of {b['id']}")
            elif len(x.amounts_usd) != YEARS:
                faults.append(f"the line {x.line} does not give an amount for each of the three years")
            else:
                found[key] = [_dec(a) for a in x.amounts_usd]
        if body.stated_totals_usd is not None and len(body.stated_totals_usd) != YEARS:
            faults.append("the stated totals do not give one for each of the three years")
        if body.savings and body.savings[0].counted_again:
            faults.append(f"saving {body.savings[0].saving} is counted again with no saving before it")
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults))
                                + ". Nothing was saved.")
        f = file_of(b)
        svc = d().get("fn_services", {}).get(f["service_id"] or "", None)

        # the lines and the table
        out_lines, sums = [], [Decimal(0)] * YEARS
        for ln in b["lines"]:
            key = _flat(ln["description"]).lower()
            amounts = found.get(key)
            if amounts is None:
                out_lines.append({"line": ln["description"], "amounts_usd": None, "three_years_usd": None,
                                  "recurring": None, "sentence": f"{ln['description']}: no amounts were given."})
                continue
            sums = [s + a for s, a in zip(sums, amounts)]
            three = sum(amounts, Decimal(0))
            recurring = any(a > 0 for a in amounts[1:])
            out_lines.append({"line": ln["description"], "amounts_usd": [_money(a) for a in amounts],
                              "three_years_usd": _money(three), "recurring": recurring,
                              "sentence": (f"{ln['description']}: " + "; ".join(f"year {n} {usd(a)}" for n, a in
                                                                              enumerate(amounts, start=1))
                                           + f"; {usd(three)} over three years, "
                                           + ("recurring." if recurring else "one-off."))})
        overall = sum(sums, Decimal(0))
        stated = [_dec(a) for a in body.stated_totals_usd] if body.stated_totals_usd is not None else None
        stated_all = _dec(body.stated_overall_usd) if body.stated_overall_usd is not None else None
        off = []
        if stated:
            off += [f"year {n}: the lines add up to {usd(s)}, the table states {usd(t)}, a difference of {usd(abs(s - t))}"
                    for n, (s, t) in enumerate(zip(sums, stated), start=1) if s != t]
        if stated_all is not None and stated_all != overall:
            off.append(f"three years: the lines add up to {usd(overall)}, the table states {usd(stated_all)}, a "
                       f"difference of {usd(abs(overall - stated_all))}")
        given = stated is not None or stated_all is not None
        table = {"year_sums_usd": [_money(s) for s in sums], "overall_usd": _money(overall),
                 "stated_totals_usd": [_money(s) for s in stated] if stated else None,
                 "stated_overall_usd": _money(stated_all) if stated_all is not None else None,
                 "adds_up": (not off) if given else None,
                 "sentence": ("The lines add up to " + "; ".join(f"year {n} {usd(s)}" for n, s in enumerate(sums, start=1))
                              + f"; three years {usd(overall)}"
                              + (", the totals the table states." if given and not off else
                                 ". " + "; ".join(x[:1].upper() + x[1:] for x in off) + "." if off else
                                 ". The table states no total."))}

        # recurring against one-off
        rec_lines = [x for x in out_lines if x["recurring"]]
        one_lines = [x for x in out_lines if x["recurring"] is False]
        full_year = max([sum((_dec(x["amounts_usd"][i]) for x in rec_lines), Decimal(0)) for i in (1, 2)] or [Decimal(0)])
        one_off = sum((_dec(x["amounts_usd"][0]) for x in one_lines), Decimal(0))
        recurring = {"recurring_lines": [x["line"] for x in rec_lines], "one_off_lines": [x["line"] for x in one_lines],
                     "recurring_full_year_usd": _money(full_year), "one_off_usd": _money(one_off),
                     "sentence": (f"Recurring spend in a full year: {usd(full_year)}"
                                  + (f" ({', '.join(x['line'] for x in rec_lines)})" if rec_lines else "")
                                  + f". One-off spend: {usd(one_off)}"
                                  + (f" ({', '.join(x['line'] for x in one_lines)})" if one_lines else "") + ".")}

        # each figure against the table
        places = []
        for x in out_lines:
            if x["amounts_usd"] is None:
                continue
            places += [(_dec(a), f"{x['line']}, year {n}") for n, a in enumerate(x["amounts_usd"], start=1) if a > 0]
            places.append((_dec(x["three_years_usd"]), f"{x['line']} over three years"))
        places += [(s, f"the lines of year {n} added up") for n, s in enumerate(sums, start=1) if s > 0]
        places.append((overall, "the lines over three years added up"))
        if stated:
            places += [(s, f"the total the table states for year {n}") for n, s in enumerate(stated, start=1) if s > 0]
        if stated_all is not None:
            places.append((stated_all, "the three-year total the table states"))
        figures = []
        for fig in body.figures:
            amount = _dec(fig.amount_usd)
            where = list(dict.fromkeys(name for value, name in places if value == amount))
            figures.append({"figure": fig.figure, "amount_usd": _money(amount), "in_table": bool(where), "where": where,
                            "sentence": (f"{usd(amount)} is in the cost table: {'; '.join(where)}." if where else
                                         f"{usd(amount)} is not an amount of the cost table, a sum of its lines or a total "
                                         f"it states; the lines over three years add up to {usd(overall)}.")})

        # the service's budget and outturn
        budget = None
        if svc:
            current = _dec(svc["current_budget_usd"])
            share = (sums[0] * 100 / current).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) if current else None
            years = []
            for y in svc["years"]:
                diff = _dec(y["outturn_usd"]) - _dec(y["budget_usd"])
                years.append({"year": y["year"], "budget_usd": y["budget_usd"], "outturn_usd": y["outturn_usd"],
                              "difference_usd": _money(abs(diff)), "over": diff > 0,
                              "sentence": (f"{y['year']}: budget {usd(_dec(y['budget_usd']))}, spent "
                                           f"{usd(_dec(y['outturn_usd']))}, " + (
                                               f"{usd(diff)} over." if diff > 0 else
                                               f"{usd(-diff)} under." if diff < 0 else "on budget."))})
            budget = {"service_id": svc["id"], "department": svc["department"], "current_year": svc["current_year"],
                      "current_budget_usd": svc["current_budget_usd"], "year_1_usd": _money(sums[0]),
                      "percent_of_budget": float(share) if share is not None else None, "outturn": years,
                      "sentence": (f"Year 1 of the bid, {usd(sums[0])}, is {share}% of the {svc['department']} budget for "
                                   f"{svc['current_year']}, {usd(current)}. " + " ".join(y["sentence"] for y in years))}

        # the savings and the payback
        def payback(kept) -> tuple:
            by_year = [sum((_dec(s.amount_usd) for s in kept if s.year <= n), Decimal(0)) for n in range(1, YEARS + 1)]
            cost_to, saved_to, year = Decimal(0), Decimal(0), None
            for n in range(YEARS):
                cost_to += sums[n]
                saved_to += by_year[n]
                if year is None and saved_to >= cost_to:
                    year = n + 1
            return by_year, year, saved_to

        claimed, year_claimed, total_claimed = payback(body.savings)
        once, year_once, total_once = payback([s for s in body.savings if not s.counted_again])

        def payback_words(year, total):
            return (f"they pay back the cost in year {year}" if year else
                    f"they add up to {usd(total)} by the end of year {YEARS}, short of the cost of {usd(overall)}")

        savings = {"items": [{"saving": s.saving, "year": s.year, "amount_usd": _money(_dec(s.amount_usd)),
                              "counted_again": s.counted_again,
                              "sentence": (f"Saving {s.saving}: {usd(_dec(s.amount_usd))} a year from year {s.year}"
                                           + (", counted again." if s.counted_again else "."))} for s in body.savings],
                   "by_year_as_claimed_usd": [_money(x) for x in claimed], "payback_year_as_claimed": year_claimed,
                   "by_year_counted_once_usd": [_money(x) for x in once], "payback_year_counted_once": year_once,
                   "sentence": ("No saving is claimed." if not body.savings else
                                "The savings as claimed come to " + "; ".join(
                                    f"year {n} {usd(x)}" for n, x in enumerate(claimed, start=1))
                                + f": {payback_words(year_claimed, total_claimed)}."
                                + ("" if not any(s.counted_again for s in body.savings) else
                                   " With the savings counted again left out they come to " + "; ".join(
                                       f"year {n} {usd(x)}" for n, x in enumerate(once, start=1))
                                   + f": {payback_words(year_once, total_once)}."))}

        # the guidance's limits
        percent = ((full_year * 100 / _dec(svc["current_budget_usd"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                   if svc else None)
        limit = _dec(RECURRING_LIMIT_PERCENT)
        limits = {"recurring": {"limit_percent": RECURRING_LIMIT_PERCENT,
                                "percent_of_budget": float(percent) if percent is not None else None,
                                "within": (percent <= limit) if percent is not None else None,
                                "sentence": (f"Recurring spend in a full year, {usd(full_year)}, is {percent}% of the "
                                             f"service's budget for the current year; the limit is "
                                             f"{RECURRING_LIMIT_PERCENT:g}%"
                                             + (", which it is within." if percent is not None and percent <= limit else
                                                ", which it is over.")) if svc else "The service's budget is not held."},
                  "payback": {"limit_years": PAYBACK_YEARS, "payback_year": year_claimed,
                              "within": (year_claimed is not None) if body.savings else None,
                              "sentence": ("No saving is claimed, so the payback limit does not apply." if not body.savings
                                           else f"On the savings as claimed, {payback_words(year_claimed, total_claimed)}; "
                                                f"the limit is {PAYBACK_YEARS} years.")}}
        return {"bid_id": b["id"], "service_id": f["service_id"], "lines": out_lines, "table": table,
                "recurring": recurring, "figures": figures, "budget": budget, "savings": savings, "limits": limits,
                "sentence": "Sums only. No rule is marked, no bid is ranked and nothing was saved."}
