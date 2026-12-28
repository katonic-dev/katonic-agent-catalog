"""Procurement, the raw reads of a tender and its bids and the sums an evaluation turns on. Registered on the procurement
app by procurement.build.

A reader that reads the bids itself reads them here: the tender as published with the list of its lots and bids, one bid
with the list of its papers, one paper's words, the evaluators' marks as recorded and the tender's timetable. None of these
reads scores, ranks or flags a bid. One operation works out the figures: given the facts read off the bids (each price as
each paper states it, each validity, each time received), it gives each bid's weighted score and rank from the evaluators'
marks (by each price where a bid's papers give two), the spread of the marks, each price against the mean and the second
lowest, identical prices, each validity against what the tender asks, each time received against the end of the tender
period, and the marks missing. Sums and comparisons only: it marks no rule and names no winner.
"""

from __future__ import annotations

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time, minutes_between, usd
from ..seed_procurement_bids import (KINDS, criterion_ids, paper_of, papers_of, requirement_ids, tender_text)
from ..seed_registry import business_of
from .given_text import Figure
from .licensing_inspections import read_date

VALIDITY_DAYS = 90
SPREAD_LIMIT = 3
BELOW_MEAN = Fraction(20, 100)
BELOW_SECOND = Fraction(15, 100)


class PaperPrice(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper that states the price, for example BDP-9201-1.")
    amount_usd: Figure = Field(..., gt=0, description="The price as the paper states it, in USD.")


class BidFacts(ForgivingModel):
    bid_id: str = Field(..., min_length=1, description="The bid's id, for example BID-9201.")
    prices: list[PaperPrice] = Field(default_factory=list, description=(
        "The price as each paper of the bid states it: the form of tender and the total of the pricing schedule."))
    valid_until: str | None = Field(None, description="The date the bid is open for acceptance until, as written, for "
                                                      "example 20 March 2027 or 2027-03-20.")
    received_at: str | None = Field(None, description="The date and time the bid was received, as stamped, for example "
                                                      "20 November 2026 at 12:04 or 2026-11-20T12:04.")


class FiguresAsked(ForgivingModel):
    bids: list[BidFacts] = Field(default_factory=list, description="The facts read off each bid of the tender.")


def _two(x: Fraction) -> float:
    q = Decimal(x.numerator) / Decimal(x.denominator)
    return float(q.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _pct(x: Fraction) -> str:
    return f"{_two(x * 100):.2f}%"


def read_time(text: str | None) -> str | None:
    """2026-11-20T12:04, 20 November 2026 at 12:04 or 20 Nov 2026 12:04 as 2026-11-20T12:04; None when unreadable."""
    text = " ".join((text or "").replace(",", " ").split())
    try:
        return datetime.fromisoformat(text).isoformat(timespec="minutes")
    except ValueError:
        pass
    parts = text.replace(" at ", " ").split()
    if len(parts) == 4 and ":" in parts[3]:
        day = read_date(" ".join(parts[:3]))
        hour, _, minute = parts[3].partition(":")
        if day and hour.isdigit() and minute.isdigit() and int(hour) < 24 and int(minute) < 60:
            return f"{day}T{int(hour):02d}:{int(minute):02d}"
    return None


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today():
        return st.settings.municipality_today

    def tender(tender_id: str) -> dict:
        return app.state.tender_or_404(tender_id)

    def bids_of(t: dict) -> list[dict]:
        return [b for b in d().get("pr_bids", {}).values() if b.get("tender_id") == t["id"]]

    def bid_or_404(bid_id: str) -> dict:
        b = d().get("pr_bids", {}).get((bid_id or "").strip().upper())
        if b is None:
            raise not_found("bid", bid_id, "The procurement system holds no bid with that id. Nothing else was looked up.")
        return b

    def staff_name(sid: str | None) -> str | None:
        return d().get("rg_staff", {}).get(sid or "", {}).get("name")

    def tenderer_name(b: dict) -> str | None:
        return (business_of(d(), b.get("tenderer", {}).get("id")) or {}).get("trading_name")

    def bid_view(b: dict, with_text: bool) -> dict:
        papers = [{k: v for k, v in p.items() if k != "bid_id" and (with_text or k != "text")}
                  for p in papers_of(d(), b, today())]
        held = {p["kind"] for p in papers}
        return {"bid_id": b["id"], "tender_id": b["tender_id"], "lot_id": b["relatedLots"][0],
                "tenderer_id": b["tenderer"]["id"], "tenderer_name": tenderer_name(b),
                "variant_of": b.get("variant_of"), "status": b.get("status"), "papers": papers,
                "kinds_not_held": [k for k in KINDS if k not in held]}

    def committee(t: dict) -> list[dict]:
        com = t.get("evaluation_committee") or {}
        return ([{"staff_id": com.get("chair"), "name": staff_name(com.get("chair")), "role": "chair"}]
                + [{"staff_id": s, "name": staff_name(s), "role": "evaluator"} for s in com.get("members", [])])

    # ------------------------------------------------------------ the tender and its bids, raw
    @reg(app, "get", "/tenders/{tender_id}/as-published", "get_tender_as_published",
         "Get a tender as published, with the list of its lots and bids",
         "Read one tender as the authority published it: its id, title, buyer, procedure and status, the words of the "
         "invitation to tender (the timetable, what a bid must contain, and for each lot the requirements a bid must meet, "
         "RQ-, and the award criteria with their weights, AC-), the lots with their requirement and criterion ids, the "
         "evaluation committee by name, and the list of its bids, each with its tenderer (a business of the registry, by "
         "id and trading name), its lot, whether it is a variant and of which bid, its status, and the list of its papers "
         "(BDP-: the form of tender, the pricing schedule, the method statement, the public liability insurance "
         "certificate and the tax clearance certificate). The words of each paper come with the read of the paper, or "
         "here with with_text set to true. Nothing is worked out: no score, no rank and no flag. Saved summaries are not "
         "part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_tender_as_published(
            tender_id: str = Path(..., description="The tender's id, for example TND-9101."),
            with_text: bool = Query(False, description="True to give the words of every paper of every bid in the same read.")):
        t = tender(tender_id)
        reqs, crits = requirement_ids(t), criterion_ids(t)
        lots = [{"lot_id": lot["id"], "title": lot["title"],
                 "fixed_price_usd": lot["award_criteria"].get("fixed_price_usd"),
                 "requirements": reqs[lot["id"]], "award_criteria": crits[lot["id"]]} for lot in t.get("lots", [])]
        bids = [bid_view(b, with_text) for b in bids_of(t)]
        return {"id": t["id"], "title": t["title"], "buyer": t.get("buyer"),
                "procedure": t.get("procurementMethodDetails"), "status": t.get("status"),
                "text": tender_text(d(), t), "lots": lots, "evaluation_committee": committee(t), "bids": bids,
                "drafts_on_file": {"evaluation_summaries": len(t.get("summary_drafts", []))},
                "sentence": (f"{t['id']} as published, with {len(lots)} lot{'' if len(lots) == 1 else 's'} and "
                             f"{len(bids)} bid{'' if len(bids) == 1 else 's'}: "
                             + "; ".join(f"{b['bid_id']} on {b['lot_id']}" for b in bids) + ".")}

    @reg(app, "get", "/bids/{bid_id}/papers", "get_bid_papers", "Get one bid with the list of its papers",
         "Read one bid as received: its id, its tender and lot, its tenderer (a business of the registry, by id and trading "
         "name), whether it is a variant and of which bid, its status (pending until the committee decides) and the list "
         "of its papers, each with its id, kind and title. The price, the validity and the time received are in the "
         "papers' words. The words of each paper come with the read of the paper, or here with with_text set to true. It "
         "reads only. An id the system does not hold answers 404 with the id written out.")
    def get_bid_papers(bid_id: str = Path(..., description="The bid's id, for example BID-9201."),
                       with_text: bool = Query(False, description="True to give the words of every paper in the same read.")):
        return bid_view(bid_or_404(bid_id), with_text)

    @reg(app, "get", "/bid-papers/{paper_id}", "get_bid_paper", "Get the words of one paper of a bid",
         "Read one paper of a bid, as the tenderer sent it: its id, the bid it belongs to, its kind (form of tender, "
         "pricing schedule, method statement, public liability insurance certificate, tax clearance certificate), its "
         "title and its words as text. The words are the tenderer's, with the stamp of the procurement office on the form "
         "of tender: the system reads nothing in them. A paper id the system does not hold answers 404 with the id written "
         "out.")
    def get_bid_paper(paper_id: str = Path(..., description="The paper's id, for example BDP-9201-1.")):
        p = paper_of(d(), paper_id, today())
        if p is None:
            raise not_found("paper", paper_id, "The procurement system holds no paper of a bid with that id. Nothing else "
                                               "was looked up.")
        return p

    @reg(app, "get", "/tenders/{tender_id}/marks", "list_evaluation_marks", "List the evaluators' marks as recorded",
         "List the marks the evaluators recorded on a tender, lot by lot: the lot's evaluators by id and name, its quality "
         "criteria, and for each bid the mark from 0 to 10 each evaluator gave on each quality criterion. A mark not given "
         "is not in the list. Raw records: no mean, no spread, no score and no rank. An id the system does not hold answers "
         "404 with the id written out.")
    def list_evaluation_marks(tender_id: str = Path(..., description="The tender's id, for example TND-9101.")):
        t = tender(tender_id)
        lots = []
        for lot in t.get("lots", []):
            quality = [c["name"] for c in lot["award_criteria"]["criteria"] if c["type"] == "quality"]
            lots.append({"lot_id": lot["id"], "evaluators": [{"staff_id": e, "name": staff_name(e)} for e in lot["evaluators"]],
                         "quality_criteria": quality,
                         "bids": [{"bid_id": b["id"], "marks": [{"criterion": c, "staff_id": e, "mark": v}
                                                               for c in quality for e, v in (b.get("marks", {}).get(c) or {}).items()]}
                                  for b in bids_of(t) if lot["id"] in b.get("relatedLots", [])]})
        return listing(lots, tender_id=t["id"], sentence=f"The evaluators' marks on {t['id']}, as recorded.")

    @reg(app, "get", "/tenders/{tender_id}/timetable", "get_tender_timetable", "Get the timetable of a tender",
         "Read the timetable of one tender: the start and the end of the tender period (date and time), each written out, "
         "the minimum bid validity in days, and the day of the evaluation. Nothing is measured. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_tender_timetable(tender_id: str = Path(..., description="The tender's id, for example TND-9101.")):
        t = tender(tender_id)
        p = t["tenderPeriod"]
        return {"tender_id": t["id"], "start": p["startDate"], "start_written_out": long_time(p["startDate"]),
                "end": p["endDate"], "end_written_out": long_time(p["endDate"]),
                "minimum_bid_validity_days": t.get("minimum_bid_validity_days"),
                "day_of_the_evaluation": long_date(today().isoformat()),
                "sentence": f"The tender period of {t['id']} ran from {long_time(p['startDate'])} to {long_time(p['endDate'])}."}

    # ------------------------------------------------------------ the sums
    @reg(app, "post", "/tenders/{tender_id}/figures", "work_out_tender_figures",
         "Work out the figures of a tender's evaluation from the facts read off its bids (reads only)",
         "Given a tender and the facts read off its bids (each price as each paper states it, the date each bid is open "
         "for acceptance until, the date and time each was received as stamped), work out the figures the evaluation "
         "rules turn on, lot by lot. Each time received against the end of the tender period, in minutes (a bid received "
         "at the closing time exactly is not after it). Each validity in days after the end of the tender period, against "
         "the days the tender asks. The bids worked out: those received by the end of the tender period and not a variant "
         "bid of the register. For each, the spread of the evaluators' marks on each quality criterion and whether it is "
         "more than 3, and the marks missing. The weighted score of each bid with every mark in, to two decimals, rounded "
         "half up from exact figures, and the rank (highest first; equal totals share a rank), once for each price where "
         "a bid's papers give two. Each price against the mean of the on-time prices and the lowest against the second "
         "lowest, with whether it is more than 20% below the mean or more than 15% below the second lowest, and identical "
         "prices; none of these on a lot whose price the buyer fixed. Sums and comparisons only: it marks no rule, names "
         "no winner, saves nothing and changes nothing. A bid or a paper that is not of the tender, or a date it cannot "
         "read, is refused with 422. An id the system does not hold answers 404.")
    def work_out_tender_figures(tender_id: str = Path(..., description="The tender's id, for example TND-9101."),
                                body: FiguresAsked | None = Body(None)):
        t = tender(tender_id)
        body = body or FiguresAsked()
        held = {b["id"]: b for b in bids_of(t)}
        faults, given = [], {}
        for x in body.bids:
            bid = x.bid_id.strip().upper()
            if bid not in held:
                faults.append(f"{bid} is not a bid of {t['id']}")
                continue
            papers = {p["paper_id"]: p["kind"] for p in papers_of(d(), held[bid], today())}
            prices = []
            for p in x.prices:
                pid = p.paper_id.strip().upper()
                if pid not in papers:
                    faults.append(f"{pid} is not a paper of {bid}")
                prices.append((pid, papers.get(pid, ""), Fraction(str(p.amount_usd))))
            valid = read_date(x.valid_until) if x.valid_until else None
            if x.valid_until and valid is None:
                faults.append(f"the validity given for {bid} is not a date the system can read")
            received = read_time(x.received_at) if x.received_at else None
            if x.received_at and received is None:
                faults.append(f"the time received given for {bid} is not a date and time the system can read")
            given[bid] = {"prices": prices, "valid_until": valid, "received_at": received}
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults)) + ". Nothing was saved.")
        end = t["tenderPeriod"]["endDate"]
        lots = [lot_figures(t, lot, held, given, end) for lot in t.get("lots", [])]
        return {"tender_id": t["id"], "end_of_the_tender_period": end, "end_written_out": long_time(end),
                "minimum_bid_validity_days": t.get("minimum_bid_validity_days", VALIDITY_DAYS),
                "variant_bids_allowed": t.get("variant_bids_allowed"), "day_of_the_evaluation": long_date(today().isoformat()),
                "lots": lots,
                "sentence": "Sums and comparisons only, from the facts given. No rule is marked, no winner is named and "
                            "nothing was saved."}

    def lot_figures(t: dict, lot: dict, held: dict, given: dict, end: str) -> dict:
        crit = lot["award_criteria"]["criteria"]
        quality = [c for c in crit if c["type"] == "quality"]
        fixed = lot["award_criteria"].get("fixed_price_usd")
        asked = t.get("minimum_bid_validity_days", VALIDITY_DAYS)
        rows, scored = [], []
        for b in [x for x in held.values() if lot["id"] in x.get("relatedLots", [])]:
            g = given.get(b["id"])
            row = {"bid_id": b["id"], "tenderer_id": b["tenderer"]["id"], "variant_of": b.get("variant_of"),
                   "facts_given": g is not None}
            if g is None:
                row.update(worked_out=False, sentence=f"No facts were given for {b['id']}, so nothing is worked out for it.")
                rows.append(row)
                continue
            parts = []
            if g["received_at"]:
                after = minutes_between(end, g["received_at"])
                row.update(received_at=g["received_at"], received_written_out=long_time(g["received_at"]),
                           minutes_after_the_end=max(0, after), received_after_the_end=after > 0)
                parts.append(f"received {long_time(g['received_at'])}, " + (
                    f"{after} minute{'' if after == 1 else 's'} after the end of the tender period at {long_time(end)}"
                    if after > 0 else "at the closing time exactly" if after == 0 else
                    f"before the end of the tender period at {long_time(end)}"))
            else:
                row.update(received_at=None, received_after_the_end=None)
                parts.append("no time received was given")
            if g["valid_until"]:
                days = days_between(end, g["valid_until"])
                row.update(valid_until=g["valid_until"], valid_until_written_out=long_date(g["valid_until"]),
                           validity_days=days, validity_days_asked=asked, validity_at_least_asked=days >= asked)
                parts.append(f"open for acceptance until {long_date(g['valid_until'])}, {days} days after the end of the "
                             f"tender period, against the {asked} the tender asks")
            else:
                row.update(valid_until=None, validity_at_least_asked=None)
                parts.append("no validity was given")
            amounts = []
            for pid, kind, amount in g["prices"]:
                if all(a != amount for _, _, a in amounts):
                    amounts.append((pid, kind, amount))
            row["prices"] = [{"paper_id": pid, "kind": kind, "amount_usd": float(a)} for pid, kind, a in g["prices"]]
            row["two_prices"] = len(amounts) > 1
            if row["two_prices"]:
                parts.append("its papers give two prices: " + "; ".join(f"{usd(float(a))} by the {k} {p}" for p, k, a in amounts))
            late = row.get("received_after_the_end") is True
            if b.get("variant"):
                parts.append(f"a variant of {b.get('variant_of')} in the register, not worked out")
            elif late:
                parts.append("received after the end of the tender period, not worked out")
            elif g["received_at"] is None:
                parts.append("no time received was given, so it is not worked out")
            spreads, missing, means = [], [], {}
            for c in quality:
                marks = b.get("marks", {}).get(c["name"]) or {}
                for e in lot["evaluators"]:
                    if e not in marks:
                        missing.append({"staff_id": e, "name": staff_name(e), "criterion": c["name"]})
                if marks:
                    spread = max(marks.values()) - min(marks.values())
                    spreads.append({"criterion": c["name"], "marks": dict(marks), "spread": spread,
                                    "more_than_3": spread > SPREAD_LIMIT})
                if len(marks) == len(lot["evaluators"]):
                    means[c["name"]] = Fraction(sum(marks.values()), len(marks))
            row.update(spreads=spreads, marks_missing=missing)
            row["worked_out"] = not b.get("variant") and not late and g["received_at"] is not None
            if row["worked_out"]:
                if spreads:
                    parts.append("spreads " + "; ".join(f"{s['criterion']} {s['spread']}" for s in spreads))
                if missing:
                    parts.append("marks missing: " + "; ".join(f"{m['staff_id']} {m['name']}, {m['criterion']}" for m in missing))
                scored.append((b, row, amounts, means))
            row["sentence"] = f"{b['id']}: " + "; ".join(parts) + "."
            rows.append(row)
        two = [r["bid_id"] for _, r, amounts, _ in scored if len(amounts) > 1]
        n = max([len(a) for _, _, a, _ in scored] or [1])
        scenarios = []
        for k in range(n):
            label = ""
            if n > 1:
                who = next(a for _, _, a, _ in scored if len(a) > 1)
                label = f"by the {who[k][1]}"
            price = {b["id"]: a[min(k, len(a) - 1)][2] for b, _, a, _ in scored if a}
            lowest = min(price.values()) if price else None
            ranking = []
            can_tell = all(not r["marks_missing"] for _, r, _, _ in scored) and all(price.get(b["id"]) for b, *_ in scored)
            totals = {}
            for b, r, a, means in scored:
                if r["marks_missing"] or (fixed is None and b["id"] not in price):
                    continue
                total = Fraction(0)
                for c in crit:
                    total += (Fraction(c["weight"]) * lowest / price[b["id"]] if c["type"] == "price"
                              else Fraction(c["weight"]) * means[c["name"]] / 10)
                totals[b["id"]] = _two(total)
            order = sorted(totals, key=lambda i: -totals[i])
            ranking = [{"bid_id": i, "weighted_score": totals[i], "rank": 1 + sum(1 for j in totals if totals[j] > totals[i])}
                       for i in order]
            measures, identical, mean = [], [], None
            if fixed is None and price:
                mean = sum(price.values()) / len(price)
                ordered = sorted(price.values())
                for i, p in price.items():
                    below_mean = (mean - p) / mean
                    m = {"bid_id": i, "price_usd": float(p), "percent_below_mean": _two(below_mean * 100),
                         "more_than_20_percent_below_the_mean": below_mean > BELOW_MEAN,
                         "exactly_20_percent_below_the_mean": below_mean == BELOW_MEAN}
                    text = f"{i} at {usd(float(p))} is {_pct(below_mean)} below the mean of {usd(_two(mean))}"
                    if p == ordered[0] and len(ordered) > 1 and ordered[1] != p:
                        below_second = (ordered[1] - p) / ordered[1]
                        m.update(second_lowest_usd=float(ordered[1]), percent_below_second_lowest=_two(below_second * 100),
                                 more_than_15_percent_below_the_second_lowest=below_second > BELOW_SECOND,
                                 exactly_15_percent_below_the_second_lowest=below_second == BELOW_SECOND)
                        text += f" and {_pct(below_second)} below the second lowest, {usd(float(ordered[1]))}"
                    m["sentence"] = text + "."
                    measures.append(m)
                same: dict = {}
                for b, *_ in scored:
                    if b["id"] in price:
                        same.setdefault(price[b["id"]], []).append(b)
                for p, xs in same.items():
                    if len({x["tenderer"]["id"] for x in xs}) > 1:
                        identical.append({"price_usd": float(p), "bid_ids": [x["id"] for x in xs],
                                          "sentence": f"{', '.join(x['id'] for x in xs)} give the same price, {usd(float(p))}."})
            ranks = "; ".join(f"{r['rank']} {r['bid_id']} {r['weighted_score']:.2f}" for r in ranking)
            scenarios.append({"account": label, "prices_usd": {i: float(p) for i, p in price.items()},
                              "mean_on_time_price_usd": _two(mean) if mean is not None else None, "ranking": ranking,
                              "ranking_can_be_told": can_tell, "price_measures": measures, "identical_prices": identical,
                              "sentence": ((label[0].upper() + label[1:] + ": ") if label else "") + (
                                  f"weighted scores and ranks: {ranks}." if can_tell else
                                  f"a mark is missing, so the lot's ranking cannot be told; worked out so far: "
                                  + "; ".join(f"{r['bid_id']} {r['weighted_score']:.2f}" for r in ranking) + ".")})
        return {"lot_id": lot["id"], "title": lot["title"], "fixed_price_usd": fixed,
                "evaluators": [{"staff_id": e, "name": staff_name(e)} for e in lot["evaluators"]],
                "award_criteria": [{"name": c["name"], "weight": c["weight"], "type": c["type"]} for c in crit],
                "bids": rows, "bids_with_two_prices": two, "scenarios": scenarios,
                "sentence": (f"The buyer fixed the price of {lot['id']} at {usd(fixed)} a year: no price is compared."
                             if fixed is not None else " ".join(s["sentence"] for s in scenarios))}
