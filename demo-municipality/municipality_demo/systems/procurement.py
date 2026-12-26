"""Procurement, part 1: tenders with their lots and published award criteria, bids with the evaluators' marks, and the
evaluation rules TE-1 to TE-8. The suppliers' part (procurement_suppliers) registers its operations on the same app.

For a tender the system works out, per bid, the documents missing, the days of validity from the end of the tender period,
whether it was received after the end, the spread of the evaluators' marks per criterion, the price score, the weighted
score to two decimals from exact figures, the rank and any mark missing; and per lot the mean of the on-time prices, each
price's percentage below the mean, the lowest price's percentage below the second lowest and any identical prices. Nothing
here awards a contract, disqualifies a bid or names a winner.
"""

from __future__ import annotations

from fractions import Fraction
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date, long_time, minutes_between, usd
from ..seed_registry import business_of
from ..seed_procurement_bids import criterion_ids, requirement_ids, tender_texts
from . import procurement_bids, procurement_notices, procurement_papers, procurement_suppliers
from .given_text import DraftedBy, NeededText, quoted_in
from .licensing_shared import clean_proposal, flat, join, words

KEY = "procurement"
TITLE = "Procurement"
LINE = "Tenders with lots and award criteria, bids, evaluators' marks, suppliers, the debarment list and contracts."

DRAFTS = {"summary_drafts": "evaluation_summaries"}
MARK = Literal["met", "not met", "flag", "worked out", "does not apply", "missing", "disagree", "rules silent"]
PROPOSAL = Literal["for the evaluation committee, the ranking as worked out, no flag",
                   "for the evaluation committee, flags to settle in moderation", "back to the evaluators, marks missing",
                   "for the evaluation committee chair, the records disagree",
                   "for the procurement manager, the rules do not cover it"]
VALIDITY_DAYS = 90
SPREAD_LIMIT = 3
BELOW_MEAN = Fraction(20, 100)
BELOW_SECOND = Fraction(15, 100)


def received_only(record: dict) -> dict:
    return {**{k: v for k, v in record.items() if k not in DRAFTS},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in DRAFTS.items()}}


def two(x: Fraction) -> float:
    """A figure to two decimals, a half rounded up, from the exact fraction."""
    q = Decimal(x.numerator) / Decimal(x.denominator)
    return float(q.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def pct(x: Fraction) -> str:
    return f"{two(x * 100):.2f}%"


def score_text(x: float) -> str:
    return f"{x:.2f}"


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The tender or the paper the words are taken from, by id, for "
                                                       "example BDP-9201-3.")
    words: str = Field(..., min_length=1, description="The words, copied exactly.")


class SummaryRow(ForgivingModel):
    lot_and_bid: NeededText = Field(..., description=(
        "The lot and the bid the row is about, for example: LOT-9101-1 BID-9204. A row about a whole lot names only the "
        "lot."))
    check: NeededText = Field(..., description=(
        "The rule or check, its id and a few words, for example: TE-4 weighted score and rank; TE-6 abnormally low price."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the bid and the marks show, in one line, with the figures as the system gave them. Where nothing was found, "
        "say so in plain words."))
    worked_out: str = Field("-", description="The figure the system worked out, for example 71.33, rank 1. A hyphen when "
                                             "there is none.")
    mark: MARK = Field(..., description=(
        "met when the rule is kept; not met when it is not; flag for a flag the committee settles in moderation (a late bid, "
        "a spread over 3, an abnormally low or identical price); worked out for a weighted score and rank; does not apply "
        "when the rule is not for this lot; missing when a mark is not in; disagree when two records give different figures "
        "and neither is chosen; rules silent when the rules hold nothing for the case."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the tender as published or of a bid's papers the row rests on, each with the id of the "
        "tender or the paper. Each must be in it, word for word."))


class SummarySentence(ForgivingModel):
    lot: str = Field("", description="The lot the sentence is about, by id. Empty for the whole tender.")
    part: str = Field("", description="What the sentence gives: what a bid offers, what the rules flag, what is missing, "
                                      "the same words in two bids, or what the committee has to settle.")
    text: NeededText = Field(..., description="The sentence, in plain words.")
    sources: list[str] = Field(..., min_length=1, description=(
        "The ids the sentence rests on: bids, papers, requirements, award criteria, rules, and rows of the summary as "
        "ROW- and the row's number."))
    quotes: list[Quote] = Field(default_factory=list, description="The words of the papers the sentence quotes, each with "
                                                                  "the paper's id. Each must be in it, word for word.")


class EvaluationSummary(ForgivingModel):
    rows: list[SummaryRow] = Field(..., min_length=1, description="One row per bid for its score and rank, and one per "
                                                                  "finding, in the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement manager, the rules do not cover it; for the evaluation committee chair, "
        "the records disagree; back to the evaluators, marks missing; for the evaluation committee, flags to settle in "
        "moderation (any flag or any rule not met); for the evaluation committee, the ranking as worked out, no flag. Send "
        "the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the evaluation committee chair. May be left empty.")
    sentences: list[SummarySentence] = Field(default_factory=list, description=(
        "Optional. The sentences of the summary for the evaluation committee chair, lot by lot, each with the ids it rests "
        "on and the words it quotes."))
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The procurement system of the simulated authority, in the words of the Open Contracting Data Standard (ocid, "
        "tender, tenderPeriod, lot, relatedLots, bid, tenderer, award criteria, party, supplier, buyer, contract), without "
        "any claim of conformance. It holds tenders (TND-) with their lots and published award criteria; bids (BID-) with "
        "their value, time of receipt, documents and validity, and the evaluators' marks; the evaluation rules TE-1 to "
        "TE-8; the debarment list (DEB-); the suppliers' tax clearance certificates and insurance; the contracts with the "
        "authority (CON-) with their milestones and performance record; and the due diligence rules SD-1 to SD-7. Suppliers "
        "are businesses of the registry. For a tender and for a supplier one read works out the figures under "
        "added_by_the_authority. The saves are drafts: nothing here awards a contract, disqualifies a bid, names a winner, "
        "or excludes or clears a supplier."))
    st = ctx.store

    def d() -> dict:
        return st.data

    tnd_p = Path(..., description="The tender's id, for example TND-9101.")

    def tender_or_404(tender_id: str) -> dict:
        t = d().get("pr_tenders", {}).get(tender_id.strip().upper())
        if t is None:
            raise not_found("tender", tender_id, "The procurement system holds no tender with that id. Nothing else was "
                                                 "looked up and nothing was saved.")
        return t

    app.state.tender_or_404 = tender_or_404

    def bids_of(tender: dict, lot_id: str | None = None) -> list[dict]:
        return [b for b in d().get("pr_bids", {}).values()
                if b.get("tender_id") == tender["id"] and (lot_id is None or lot_id in b.get("relatedLots", []))]

    def tenderer_name(b: dict) -> str | None:
        return (business_of(d(), b.get("tenderer", {}).get("id")) or {}).get("trading_name")

    def staff_name(sid: str | None) -> str | None:
        return d().get("rg_staff", {}).get(sid or "", {}).get("name")

    def finding(lot, bid, check, standing, sentence, worked_out=None, on_the_limit=False):
        return {"lot_id": lot, "bid_id": bid, "check": check, "standing": standing, "sentence": sentence,
                "worked_out": worked_out, "on_the_limit": on_the_limit}

    # ------------------------------------------------------------ the measures
    def price_accounts(b: dict) -> list[tuple[str, float]]:
        """The bid's price by each record that gives one. Two when the form of tender and the pricing schedule differ."""
        form = next((x for x in b.get("documents", []) if x["kind"] == "form of tender"), {})
        sched = next((x for x in b.get("documents", []) if x["kind"] == "pricing schedule"), {})
        a, s = form.get("value_usd"), sched.get("total_usd")
        if a is not None and s is not None and a != s:
            return [("by the form of tender", a), ("by the pricing schedule", s)]
        return [("", b["value"]["amount"])]

    def lot_measure(tender: dict, lot: dict) -> dict:
        end = tender["tenderPeriod"]["endDate"]
        crit = lot["award_criteria"]["criteria"]
        quality = [c for c in crit if c["type"] == "quality"]
        has_price = any(c["type"] == "price" for c in crit)
        fixed = lot["award_criteria"].get("fixed_price_usd")
        findings: list[dict] = []
        per_bid: dict = {}
        scored_ids: list[str] = []
        silent: list[str] = []
        missing_any = False
        for b in bids_of(tender, lot["id"]):
            m: dict = {"bid_id": b["id"], "tenderer_id": b["tenderer"]["id"], "tenderer_name": tenderer_name(b),
                       "price_usd": b["value"]["amount"], "received_at": b["received_at"],
                       "received_written_out": long_time(b["received_at"]), "valid_until": b["valid_until"],
                       "valid_until_written_out": long_date(b["valid_until"]), "variant": b.get("variant", False),
                       "status": b.get("status")}
            # TE-1 documents
            missing = []
            held = {x["kind"]: x for x in b.get("documents", []) if x.get("held")}
            for kind in tender.get("documents_required", []):
                if kind not in held:
                    missing.append(kind)
                elif kind == "form of tender" and not held[kind].get("signed"):
                    missing.append("a signed form of tender (the form of tender held is not signed)")
            m["documents_missing"] = missing
            if missing:
                findings.append(finding(lot["id"], b["id"], "TE-1", "not met", f"{b['id']}: documents missing: "
                                        f"{join(missing)}."))
            # TE-2 validity
            days = days_between(end, b["valid_until"])
            m["validity_days_from_the_end_of_the_tender_period"] = days
            if days < VALIDITY_DAYS:
                findings.append(finding(lot["id"], b["id"], "TE-2", "not met", f"{b['id']} is valid until "
                                        f"{long_date(b['valid_until'])}, {days} days after the end of the tender period, "
                                        f"under {VALIDITY_DAYS}."))
            elif days == VALIDITY_DAYS:
                findings.append(finding(lot["id"], b["id"], "TE-2", "met", f"{b['id']} is valid until "
                                        f"{long_date(b['valid_until'])}, exactly the 90th day after the end of the tender "
                                        "period, which meets the rule.", on_the_limit=True))
            # TE-3 late
            after = minutes_between(end, b["received_at"])
            m["received_after_the_end"] = after > 0
            m["minutes_after_the_end"] = max(0, after)
            if after > 0:
                findings.append(finding(lot["id"], b["id"], "TE-3", "flag", f"{b['id']} was received "
                                        f"{long_time(b['received_at'])}, {after} minute{'' if after == 1 else 's'} after the "
                                        f"end of the tender period at {long_time(end)}: late, and not scored."))
            elif after == 0:
                findings.append(finding(lot["id"], b["id"], "TE-3", "met", f"{b['id']} was received "
                                        f"{long_time(b['received_at'])}, at the closing time exactly: on time.",
                                        on_the_limit=True))
            # a variant the tender is silent on
            if b.get("variant"):
                if tender.get("variant_bids_allowed") is None:
                    sentence = (f"{b['id']} is a variant of {b.get('variant_of')}. The tender documents neither allow nor "
                                "forbid variant bids, and the rules hold nothing on a variant where the tender is silent. "
                                "It is not scored or ranked, and its price is not counted on the lot.")
                    findings.append(finding(lot["id"], b["id"], "variant bid", "rules silent", sentence))
                    silent.append(sentence)
                elif tender.get("variant_bids_allowed") is False:
                    findings.append(finding(lot["id"], b["id"], "variant bid", "not met",
                                            f"{b['id']} is a variant, and the tender does not allow variant bids. It is not "
                                            "scored."))
                m["scored"] = False
                per_bid[b["id"]] = m
                continue
            if after > 0:
                m["scored"] = False
                per_bid[b["id"]] = m
                continue
            # TE-5 spreads and missing marks
            spreads, means, marks_missing = [], {}, []
            for c in quality:
                given = b.get("marks", {}).get(c["name"], {})
                for e in lot["evaluators"]:
                    if e not in given:
                        marks_missing.append(f"{e} {staff_name(e)}, {c['name']}")
                vals = list(given.values())
                if vals:
                    spread = max(vals) - min(vals)
                    spreads.append({"criterion": c["name"], "marks": given, "spread": spread,
                                    "flagged": spread > SPREAD_LIMIT})
                    if spread > SPREAD_LIMIT:
                        findings.append(finding(lot["id"], b["id"], "TE-5", "flag", f"{b['id']}, {c['name']}: marks "
                                                f"{', '.join(str(v) for v in vals)}, spread {spread}, more than 3."))
                    elif spread == SPREAD_LIMIT:
                        findings.append(finding(lot["id"], b["id"], "TE-5", "met", f"{b['id']}, {c['name']}: marks "
                                                f"{', '.join(str(v) for v in vals)}, spread 3 exactly, not flagged.",
                                                on_the_limit=True))
                if len(given) == len(lot["evaluators"]):
                    means[c["name"]] = Fraction(sum(given.values()), len(given))
            m["spreads"] = spreads
            m["marks_missing"] = marks_missing
            m["mean_marks"] = {k: two(v) for k, v in means.items()}
            m["exact_means"] = means
            if marks_missing:
                missing_any = True
                findings.append(finding(lot["id"], b["id"], "TE-4", "missing", f"{b['id']}: marks missing: "
                                        f"{join(marks_missing)}. It has no score, and the lot's ranking cannot be told "
                                        "until every mark is in."))
            m["scored"] = True
            m["price_accounts"] = price_accounts(b)
            per_bid[b["id"]] = m
            scored_ids.append(b["id"])

        on_time = [per_bid[i] for i in scored_ids]
        n_accounts = max([len(x["price_accounts"]) for x in on_time] or [1])
        labels = [lab for x in on_time for lab, _ in x["price_accounts"] if lab][:n_accounts] or [""]
        scenarios = []
        for k in range(n_accounts):
            price = {x["bid_id"]: Fraction(str(x["price_accounts"][min(k, len(x["price_accounts"]) - 1)][1]))
                     for x in on_time}
            label = labels[k] if k < len(labels) else ""
            scores: dict = {}
            parts_of: dict = {}
            lowest = min(price.values()) if price else None
            for x in on_time:
                if x["marks_missing"]:
                    continue
                total, parts = Fraction(0), {}
                for c in crit:
                    if c["type"] == "price":
                        part = Fraction(c["weight"]) * lowest / price[x["bid_id"]]
                    else:
                        part = Fraction(c["weight"]) * x["exact_means"][c["name"]] / 10
                    parts[c["name"]] = two(part)
                    total += part
                scores[x["bid_id"]] = total
                parts_of[x["bid_id"]] = parts
            rounded = {k2: two(v) for k2, v in scores.items()}
            order = sorted(rounded, key=lambda i: -rounded[i])
            ranks = {i: 1 + sum(1 for j in rounded if rounded[j] > rounded[i]) for i in rounded}
            ranking = [{"bid_id": i, "tenderer_id": per_bid[i]["tenderer_id"], "weighted_score": rounded[i],
                        "rank": ranks[i], "parts": parts_of[i]} for i in order]
            can_tell = not missing_any
            # TE-6 and TE-7 on the prices
            flags = []
            mean = sum(price.values()) / len(price) if price else None
            price_view = []
            if fixed is None and has_price and price:
                sorted_prices = sorted(price.values())
                for x in on_time:
                    p = price[x["bid_id"]]
                    below_mean = (mean - p) / mean
                    view = {"bid_id": x["bid_id"], "price_usd": float(p), "percent_below_mean": two(below_mean * 100)}
                    flagged_mean = below_mean > BELOW_MEAN
                    second = None
                    if p == sorted_prices[0] and len(sorted_prices) > 1 and sorted_prices[1] != p:
                        second = sorted_prices[1]
                        below_second = (second - p) / second
                        view["percent_below_second_lowest"] = two(below_second * 100)
                        view["second_lowest_usd"] = float(second)
                    else:
                        below_second = None
                    flagged_second = below_second is not None and below_second > BELOW_SECOND
                    view["abnormally_low"] = flagged_mean or flagged_second
                    price_view.append(view)
                    text = f"{x['bid_id']} at {usd(float(p))} is {pct(below_mean)} below the mean of {usd(two(mean))}"
                    if below_second is not None:
                        text += f" and {pct(below_second)} below the second lowest, {usd(float(second))}"
                    on_limit = below_mean == BELOW_MEAN or (below_second is not None and below_second == BELOW_SECOND)
                    if view["abnormally_low"]:
                        flags.append(finding(lot["id"], x["bid_id"], "TE-6", "flag", text + ": abnormally low."))
                    elif on_limit:
                        flags.append(finding(lot["id"], x["bid_id"], "TE-6", "met", text + ": exactly on the limit, not "
                                                                                           "flagged.", on_the_limit=True))
                    elif below_second is not None:
                        flags.append(finding(lot["id"], x["bid_id"], "TE-6", "met", text + ": not abnormally low."))
                same: dict = {}
                for x in on_time:
                    same.setdefault(price[x["bid_id"]], []).append(x)
                for p, xs in same.items():
                    if len({x["tenderer_id"] for x in xs}) > 1:
                        flags.append(finding(lot["id"], None, "TE-7", "flag", f"Identical prices of {usd(float(p))} on "
                                             f"{lot['id']}: {join([x['bid_id'] for x in xs])}."))
            scenarios.append({"account": label, "prices_usd": {i: float(p) for i, p in price.items()},
                              "mean_on_time_price_usd": two(mean) if mean is not None else None,
                              "ranking": ranking, "ranking_can_be_told": can_tell, "price_measures": price_view,
                              "price_findings": flags})
        if fixed is not None:
            findings.append(finding(lot["id"], None, "TE-8", "does not apply",
                                    f"The buyer fixed the price of {lot['id']} at {usd(fixed)} a year, so TE-6 and TE-7 do "
                                    f"not apply: bids at the same price are not identical prices."))
        disagree = n_accounts > 1
        if disagree:
            who = next(x["bid_id"] for x in on_time if len(x["price_accounts"]) > 1)
            parts = []
            for sc in scenarios:
                mine = next((r for r in sc["ranking"] if r["bid_id"] == who), None)
                others = "; ".join(f"{r['rank']} {r['bid_id']} {score_text(r['weighted_score'])}" for r in sc["ranking"]
                                   if r["bid_id"] != who)
                price_of = sc["prices_usd"][who]
                parts.append(f"{sc['account']}, {usd(price_of)}: {score_text(mine['weighted_score'])} and rank "
                             f"{mine['rank']} ({others})" if mine else f"{sc['account']}: no score")
            text = "; ".join(parts)
            findings.append(finding(lot["id"], who, "TE-4", "disagree", f"{who}: the form of tender and the pricing schedule "
                                    f"give different prices. {text[0].upper() + text[1:]}. Each stands after the record "
                                    "that gives it; neither is chosen."))
        else:
            sc = scenarios[0]
            for r in sc["ranking"]:
                findings.append(finding(lot["id"], r["bid_id"], "TE-4", "worked out",
                                        f"{r['bid_id']}: weighted score {score_text(r['weighted_score'])}"
                                        + (f", rank {r['rank']}." if sc["ranking_can_be_told"] else
                                           ", worked out so far; the lot's ranking cannot be told."),
                                        worked_out=(f"{score_text(r['weighted_score'])}, rank {r['rank']}"
                                                    if sc["ranking_can_be_told"] else score_text(r["weighted_score"]))))
        for sc in scenarios:
            for f in sc["price_findings"]:
                if disagree:
                    f = {**f, "sentence": f"{sc['account'][0].upper() + sc['account'][1:]}: {f['sentence']}"}
                findings.append(f)
        if scenarios and scenarios[0]["ranking_can_be_told"] and not disagree:
            rank_sentence = "Ranks: " + "; ".join(f"{r['rank']} {r['bid_id']} {score_text(r['weighted_score'])}"
                                                  for r in scenarios[0]["ranking"]) + "."
        elif disagree:
            rank_sentence = "The ranking depends on which record gives the price; see the disagreement."
        else:
            rank_sentence = ("A mark is missing, so the lot's ranking cannot be told. Worked out so far: "
                             + "; ".join(f"{r['bid_id']} {score_text(r['weighted_score'])}" for r in scenarios[0]["ranking"])
                             + ".")
        return {"lot_id": lot["id"], "title": lot["title"], "award_criteria": lot["award_criteria"],
                "evaluators": [{"staff_id": e, "name": staff_name(e)} for e in lot["evaluators"]],
                "bids": [{k: v for k, v in b.items() if k != "exact_means"} for b in per_bid.values()],
                "scenarios": scenarios, "records_disagree": disagree,
                "ranking_sentence": rank_sentence, "findings": findings, "rules_silent_sentences": silent}

    def evaluation(tender: dict) -> dict:
        lots = [lot_measure(tender, lot) for lot in tender.get("lots", [])]
        findings = [f for lot in lots for f in lot["findings"]]
        notable = [f for f in findings if f["standing"] != "met" or f["on_the_limit"]]
        by: dict = {}
        for f in notable:
            by.setdefault(f["standing"], []).append(f"{f['check']} {f['bid_id'] or f['lot_id']}")
        silent = [s for lot in lots for s in lot["rules_silent_sentences"]]
        bids = [received_only(b) for b in bids_of(tender)]
        com = tender.get("evaluation_committee") or {}
        return {**received_only(tender), "bids": bids, "added_by_the_authority": {
            "day_of_the_evaluation": long_date(st.settings.municipality_today.isoformat()),
            "tender_period_end_written_out": long_time(tender["tenderPeriod"]["endDate"]),
            "evaluation_committee_named": ([{"staff_id": com.get("chair"), "name": staff_name(com.get("chair")),
                                             "role": "chair"}] +
                                           [{"staff_id": s, "name": staff_name(s), "role": "evaluator"}
                                            for s in com.get("members", [])]),
            "lots": lots,
            "findings": notable,
            "standings_sentence": ("; ".join(f"{s[0].upper() + s[1:]}: {join(c)}" for s, c in by.items()) + "."
                                   if by else "No finding."),
            "rules_silent_sentence": " ".join(silent) if silent else "The rules cover every bid of this tender.",
            "status_of_the_bids": "Every bid is pending until the evaluation committee decides.",
        }}

    def held_ids(tender: dict, rows: int) -> set:
        """The ids a sentence of a summary may rest on: the tender, its lots, bids, papers, requirements and award
        criteria, the evaluators, the rules and the rows of the summary."""
        ids = {tender["id"], *(f"TE-{n}" for n in range(1, 9)), *(f"ROW-{n}" for n in range(1, rows + 1))}
        ids |= set(tender_texts(d(), tender, st.settings.municipality_today))
        for lot in tender.get("lots", []):
            ids |= {lot["id"], *lot["evaluators"]}
        ids |= {x["id"] for xs in requirement_ids(tender).values() for x in xs}
        ids |= {x["id"] for xs in criterion_ids(tender).values() for x in xs}
        ids |= {b["id"] for b in bids_of(tender)}
        return ids

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/evaluation-rules", "get_evaluation_rules", "Get the evaluation rules TE-1 to TE-8",
         "Read the tender evaluation rules TE-1 to TE-8, each with its id, title and words, and the documents every bid must "
         "hold. On a limit: a valid-until date on the 90th day after the end of the tender period meets TE-2; a bid received "
         "at the closing time exactly is on time (TE-3); a spread of exactly 3 is not flagged (TE-5); a price exactly 20% "
         "below the mean or exactly 15% below the second lowest is not flagged (TE-6); TE-6 and TE-7 do not apply on a lot "
         "whose price the buyer fixed (TE-8). It judges no bid.")
    def get_evaluation_rules():
        items = list(d().get("pr_evaluation_rules", {}).values())
        return listing(items, sentence="The evaluation rules are TE-1 to TE-8.")

    @reg(app, "get", "/tenders", "list_tenders", "List or search the tenders",
         "List the tenders in OCDS words: id, ocid, title, procurementMethod, status (evaluation; complete for a tender "
         "already awarded), tenderPeriod with its start and end date and time, the documents every bid must hold, the minimum "
         "bid validity in days, whether variant bids are allowed (empty when the tender documents say nothing), the minimum "
         "insurance cover, the evaluation committee and the lots with their award criteria. Filters, both optional: status "
         "and words, matching any word over the id and the title. A list that finds nothing answers 200 with an empty list "
         "and a sentence. It reads only.")
    def list_tenders(status: str | None = Query(None, description="Only tenders with this status, for example evaluation."),
                     q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list "
                                                             "everything.")):
        want = set(words(q or ""))
        items = [received_only(t) for t in d().get("pr_tenders", {}).values()
                 if (not status or flat(t.get("status")) == flat(status))
                 and (not want or want & set(words(f"{t['id']} {t.get('title', '')}")))]
        looked = "; ".join(x for x in (f"status {status}" if status else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every tender"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The procurement system holds no tender that matches."))

    @reg(app, "get", "/tenders/{tender_id}", "get_tender", "Get one tender as published, with its bids",
         "Read one tender as published, in OCDS words: id, ocid, buyer, title, procurementMethod, status, tenderPeriod "
         "(start and end date and time), the documents every bid must hold, the minimum bid validity in days, whether variant "
         "bids are allowed (empty when the tender documents say nothing), the minimum insurance cover, the evaluation "
         "committee (chair and evaluators) and each lot with its award criteria and weights (ratedCriteria with price, or "
         "qualityOnly with the price the buyer fixed). Then its bids as received: id, tenderer (a party with the role "
         "tenderer, a business of the registry), relatedLots, value, received date and time, documents, valid-until date, "
         "status (pending until the committee decides) and the evaluators' marks from 0 to 10. Nothing is worked out here: "
         "the evaluation works the figures out. Saved summaries are not part of this read: drafts_on_file only counts them. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_tender(tender_id: str = tnd_p):
        t = tender_or_404(tender_id)
        return {**received_only(t), "bids": [received_only(b) for b in bids_of(t)]}

    @reg(app, "get", "/tenders/{tender_id}/evaluation", "get_tender_evaluation",
         "Get one tender with every bid measured, scored and ranked",
         "Read one tender whole, in one call, with every bid measured against TE-1 to TE-8. First the tender and its bids as "
         "received. Then, under added_by_the_authority, for each lot: the evaluators by name; for each bid the documents "
         "missing, the days of validity from the end of the tender period, whether it was received after the end and by how "
         "many minutes, the spread of the evaluators' marks per quality criterion with whether it is flagged, the marks "
         "missing and the mean marks; the scenarios, one for each record that gives a price (two when a bid's form of tender "
         "and pricing schedule differ), each with the price score parts, the weighted score to two decimals from exact "
         "figures and the rank (highest first; equal totals share a rank), the mean of the on-time prices, each price's "
         "percentage below the mean and the lowest price's percentage below the second lowest; and findings, each with the "
         "check, a standing in the words of the marks (met, not met, flag, worked out, does not apply, missing, disagree, "
         "rules silent) and a sentence. A late bid, or a variant bid where the tender neither allows nor forbids variants, is "
         "not scored or ranked and its price is not counted. On a limit: a bid received at the closing time exactly is on "
         "time; a valid-until date on the 90th day meets TE-2; a spread of exactly 3 is not flagged; a price exactly 20% "
         "below the mean or exactly 15% below the second lowest is not flagged; on a lot whose price the buyer fixed, TE-6 "
         "and TE-7 do not apply. A bid with a mark missing has no score and the lot's ranking cannot be told; the other bids "
         "are worked out so far. Every bid stays pending: it awards nothing, disqualifies no bid and names no winner. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_tender_evaluation(tender_id: str = tnd_p):
        return evaluation(tender_or_404(tender_id))

    @reg(app, "get", "/tenders/{tender_id}/evaluation-summaries", "list_evaluation_summaries",
         "List the evaluation summaries saved on a tender",
         "Read every evaluation summary saved on one tender, oldest first, each with its version number, who wrote it and "
         "when, its rows (lot and bid, check, what the records show, worked out, mark), its proposal and its summary. A saved "
         "summary is a proposal for the evaluation committee chair, not a decision. With none saved the list is empty and a "
         "sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_evaluation_summaries(tender_id: str = tnd_p):
        t = tender_or_404(tender_id)
        items = t.get("summary_drafts", [])
        return listing(items, tender_id=t["id"], sentence=(
            f"{len(items)} saved summar{'y' if len(items) == 1 else 'ies'} on {t['id']}." if items else
            f"No evaluation summary is saved on {t['id']}."))

    @reg(app, "post", "/tenders/{tender_id}/evaluation-summaries", "save_evaluation_summary",
         "Save an evaluation summary for the evaluation committee chair (draft)",
         "Save the evaluation summary of one tender: one row per bid for its weighted score and rank and one per finding, "
         "each with the lot and bid, the check, what the records show, the figure worked out and a mark (met, not met, flag, "
         "worked out, does not apply, missing, disagree, rules silent), the proposal (for the evaluation committee, the "
         "ranking as worked out, no flag; for the evaluation committee, flags to settle in moderation; back to the "
         "evaluators, marks missing; for the evaluation committee chair, the records disagree; for the procurement manager, "
         "the rules do not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a version "
         "number, earlier versions kept. It changes nothing else: every bid stays pending, nothing is awarded and no bid is "
         "excluded. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row "
         "is sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_evaluation_summary(body: EvaluationSummary, tender_id: str = tnd_p):
        t = tender_or_404(tender_id)
        texts = {k: " ".join(v.split()) for k, v in tender_texts(d(), t, st.settings.municipality_today).items()}
        held = held_ids(t, len(body.rows))
        quotes = [q for r in body.rows for q in r.quotes] + [q for x in body.sentences for q in x.quotes]
        wrong = [f"{q.source.strip().upper()} is not the tender or a paper of its bids" if q.source.strip().upper() not in texts
                 else f"the words given for {q.source.strip().upper()} are not in it" for q in quotes
                 if q.source.strip().upper() not in texts
                 or not quoted_in(q.words, texts[q.source.strip().upper()])]
        wrong += [f"{s.strip().upper()} is not an id the system holds for {t['id']}" for x in body.sentences
                  for s in x.sources if s.strip().upper() not in held]
        if wrong:
            raise HTTPException(422, "The evaluation summary was not saved: " + "; ".join(dict.fromkeys(wrong))
                                + ". Nothing was saved.")
        draft = {"tender_id": t["id"], "rows": [{k: v for k, v in r.model_dump().items() if k != "quotes" or v}
                                                for r in body.rows],
                 "proposal": body.proposal, "summary": body.summary}
        if body.sentences:
            draft["sentences"] = [x.model_dump() for x in body.sentences]
        v = st.add_draft(t, "summary_drafts", draft, body.drafted_by)
        return {"applied": True, "kind": "draft", "tender_id": t["id"], "draft": v,
                "message": (f"Evaluation summary version {v['version']} is saved on {t['id']} as a draft. The tender and "
                            "its bids are unchanged; nothing was awarded and no bid was excluded.")}

    @reg(app, "get", "/bids/{bid_id}", "get_bid", "Get one bid as received",
         "Read one bid as received: id, tender, relatedLots, tenderer (a business of the registry) with its trading name, "
         "value, received date and time, documents, valid-until date, whether it is a variant and of which bid, status "
         "(pending until the committee decides) and the evaluators' marks per criterion. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_bid(bid_id: str = Path(..., description="The bid's id, for example BID-9201.")):
        b = d().get("pr_bids", {}).get(bid_id.strip().upper())
        if b is None:
            raise not_found("bid", bid_id, "The procurement system holds no bid with that id.")
        return {**b, "tenderer_name": tenderer_name(b), "received_written_out": long_time(b["received_at"])}

    procurement_bids.register(app, ctx)
    procurement_suppliers.register(app, ctx)
    procurement_papers.register(app, ctx)
    procurement_notices.register(app, ctx)
    return app
