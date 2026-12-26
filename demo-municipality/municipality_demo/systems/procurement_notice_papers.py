"""Procurement, the raw reads of an award's papers and the sums a contract details notice turns on. Registered on the
procurement app by procurement_notices.register.

A reader that drafts the notice itself reads it here: the award with the list of its papers, each paper's words, the
notice rules section by section, the supplier as the registry records it, and the notices already published for the
tender. None of these reads fills in a field of the notice. One operation works out the figures: given the facts read off
the papers (the contract value as each paper states it, the value of any option, the start and end dates, the day of the
award and the day signed), it gives each value against the threshold for publication and whether the papers agree, the
value with and without the options, the contract's length, the start against the day signed, and the day the notice is
due with whether it has passed. It marks no field.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, usd
from ..seed_procurement_notice_papers import paper_of, papers_of
from ..seed_procurement_notices import NOTICE_RULE_SECTIONS, PUBLISH_FROM_USD, PUBLISH_WITHIN_DAYS
from ..seed_registry import business_of, premises_of
from .given_text import Figure
from .licensing_inspections import read_date

DATE_FACTS = ("start", "end", "awarded", "signed")
FIRST_YEAR, LAST_YEAR = 1900, 2100  # a contract date outside these years is not read


class PaperValue(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper's id, for example AWP-9401-1.")
    value_usd: Figure = Field(..., ge=0, description="The value in USD, as the paper states it.")


class PaperDate(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper's id, for example AWP-9401-2.")
    fact: Literal["start", "end", "awarded", "signed"] = Field(..., description=(
        "Which date it is: start or end of the contract, the day it was awarded, the day it was signed."))
    date: str = Field(..., min_length=1, description="The date as the paper writes it: 24 November 2026, 24 Nov 2026 or "
                                                     "2026-11-24.")


class NoticeFiguresAsked(ForgivingModel):
    values: list[PaperValue] = Field(default_factory=list, description=(
        "The contract value as each paper states it, one item for each paper that gives one."))
    options: list[PaperValue] = Field(default_factory=list, description=(
        "The value of each option to extend or add to the contract that a paper gives."))
    dates: list[PaperDate] = Field(default_factory=list, description=(
        "The start and end dates, the day of the award and the day signed, each as the paper that gives it writes it."))


def _days(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


def _dec(x) -> Decimal:
    return Decimal(str(x))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def award(award_id: str) -> dict:
        a = d().get("pr_awards", {}).get(award_id.strip().upper())
        if a is None:
            raise not_found("contract award", award_id, "The procurement system holds no contract award with that id. "
                                                        "Nothing else was looked up and nothing was saved.")
        return a

    def papers(a: dict) -> list[dict]:
        return papers_of(d(), a, st.settings.municipality_today)

    def supplier(business_id: str) -> dict | None:
        bus = business_of(d(), business_id)
        if not bus:
            return None
        p = premises_of(d(), bus.get("premises_id")) or {}
        return {"id": bus["id"], "name": bus["trading_name"], "legal_form": bus.get("legal_form"),
                "status": bus.get("status"), "address": p.get("address"), "district": p.get("district"),
                "premises_id": p.get("id"),
                "sentence": (f"{bus['id']} {bus['trading_name']}, {p['address']}, {p['district']}." if p else
                             f"{bus['id']} {bus['trading_name']}: the registry holds no address.")}

    def notices(tender_id: str) -> list[dict]:
        return [dict(n, published_written_out=long_date(n["published_on"]))
                for n in d().get("pr_published_notices", {}).values() if n["tender_id"] == tender_id]

    def rules() -> list[dict]:
        return [{"section": s, "title": t, "text": x} for s, t, x in NOTICE_RULE_SECTIONS]

    # ------------------------------------------------------------ the award and its papers
    @reg(app, "get", "/awards/{award_id}/papers", "get_contract_award_papers",
         "Get one contract award with the list of its papers",
         "Read one awarded and signed contract as the procurement team filed it: the award's id, the tender it came from, "
         "the title, the buyer, the supplier by its business id, whether a contract details notice is published (empty "
         "until one is), and the list of its papers, each with its id (AWP- and the award's number and place), its kind "
         "(award decision record, contract front sheet, schedule of prices, evaluation report summary, standstill letter), "
         "its title and its marking (commercially sensitive, or empty). The words of each paper come with the read of the "
         "paper, or here with with_text set to true. No field of the notice is filled in and nothing is worked out. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_contract_award_papers(
            award_id: str = Path(..., description="The contract award's id, for example AWD-9401."),
            with_text: bool = Query(False, description="True to give the words of every paper in the same read.")):
        a = award(award_id)
        listed = [{k: v for k, v in x.items() if k != "award_id" and (with_text or k != "text")} for x in papers(a)]
        return {"id": a["id"], "tender_id": a["tender_id"], "title": a["title"], "buyer": a["buyer"],
                "supplier_id": a["supplier_id"], "notice_published_on": a.get("notice_published_on"), "papers": listed,
                "drafts_on_file": {"notice drafts": len(a.get("notice_drafts", []))},
                "sentence": (f"{a['id']} with {len(listed)} papers: "
                             + "; ".join(f"{x['paper_id']} {x['paper']}" for x in listed) + ".")}

    @reg(app, "get", "/award-papers/{paper_id}", "get_contract_award_paper", "Get the words of one paper of a contract award",
         "Read one paper of a contract award as the procurement team filed it: its id, the award it belongs to, its kind "
         "(award decision record, contract front sheet, schedule of prices, evaluation report summary, standstill letter), "
         "its title, its marking (commercially sensitive, or empty) and its words as text. The system reads nothing in the "
         "words. A paper id the system does not hold answers 404 with the id written out.")
    def get_contract_award_paper(paper_id: str = Path(..., description="The paper's id, for example AWP-9401-3.")):
        paper = paper_of(d(), paper_id, st.settings.municipality_today)
        if paper is None:
            raise not_found("paper", paper_id, "The procurement system holds no paper of a contract award with that id. "
                                               "Nothing else was looked up.")
        return paper

    @reg(app, "get", "/contract-notice-rules", "get_contract_notice_rules",
         "Get the notice rules, section by section",
         "Read the authority's rules for a contract details notice, section by section, each with its id, title and words: "
         "the fields a notice must hold (CN-1 to CN-8), by when it must be published and above what value (CN-9), and what "
         "may be withheld from publication and on what ground (CW-1 and CW-2).")
    def get_contract_notice_rules():
        items = rules()
        return listing(items, sentence="The notice rules are CN-1 to CN-9, and CW-1 and CW-2 on what may be withheld.")

    @reg(app, "get", "/notice-suppliers/{business_id}", "get_notice_supplier_record",
         "Get a supplier as the registry records it",
         "Read one supplier, a business of the registry: id, the name the registry holds, legal form, status and its "
         "registered address with the district. Raw records: no field of a notice is filled in. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_notice_supplier_record(business_id: str = Path(..., description="The business id, for example BUS-2154.")):
        found = supplier(business_id.strip().upper())
        if found is None:
            raise not_found("business", business_id, "The registry holds no business with that id. Nothing else was looked up.")
        return found

    @reg(app, "get", "/tender-notices", "list_tender_notices", "List the notices already published for a tender",
         "List every notice the authority has published for one tender: id, the tender, the kind (call for competition, "
         "contract details notice), the title and the day it was published. A tender with no notice published answers 200 "
         "with an empty list and a sentence. It reads only.")
    def list_tender_notices(tender_id: str = Query(..., description="The tender's id, for example TND-9120.")):
        want = tender_id.strip().upper()
        items = notices(want)
        return listing(items, tender_id=want, sentence=(
            f"{len(items)} notice{'' if len(items) == 1 else 's'} published for {want}." if items else
            f"No notice is published for {want}."))

    # ------------------------------------------------------------ the sums and dates
    @reg(app, "post", "/awards/{award_id}/notice-figures", "work_out_contract_notice_figures",
         "Work out the sums and dates of a contract details notice (reads only)",
         "Given a contract award and the facts read off its papers (the contract value as each paper states it, the value "
         "of each option, the start and end dates, the day of the award and the day signed, each with the paper that gives "
         "it), work out the figures the notice turns on, for the authority date. Each value against the threshold for "
         "publication, USD 25,000.00 (a value equal to it is at the threshold), and whether every paper gives the same "
         "value. Where options are given, the value without the options and with them. For each start and end, the "
         "contract's length in days. For each start and each day signed, the days the start is before or after the "
         "signature. For each day of the award and day signed, the days between them. For each day signed, the day the "
         "notice is due, 30 days after signature, and whether that day has passed, with the days left or the days "
         "overdue (a notice due on the authority date has not passed its day). records_read names the papers with their "
         "marking, the supplier as the registry records it, the notices published for the tender and the notice rules. "
         "Sums and dates only: it fills in no field, marks nothing, saves nothing and changes nothing. A paper that is not "
         "the award's, or a date it cannot read, is refused with 422. An award id the system does not hold answers 404.")
    def work_out_contract_notice_figures(
            award_id: str = Path(..., description="The contract award's id, for example AWD-9401."),
            body: NoticeFiguresAsked | None = Body(None)):
        a = award(award_id)
        body = body or NoticeFiguresAsked()
        day = today()
        held = {x["paper_id"]: x for x in papers(a)}
        faults = [f"{x.paper_id} is not a paper of {a['id']}" for x in list(body.values) + list(body.options) + list(body.dates)
                  if x.paper_id.strip().upper() not in held]
        dates = {f: [] for f in DATE_FACTS}
        for x in body.dates:
            iso = read_date(x.date)
            if iso is None or not FIRST_YEAR <= int(iso[:4]) <= LAST_YEAR:
                faults.append(f"the {x.fact} date given by {x.paper_id} is not a date the system can read")
            dates[x.fact].append((x.paper_id.strip().upper(), iso))
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults)) + ". Nothing was saved.")
        threshold = _dec(PUBLISH_FROM_USD)

        # the value against the threshold, whether the papers agree, and with and without the options
        readings = []
        for x in body.values:
            v = _dec(x.value_usd)
            readings.append({"paper_id": x.paper_id.strip().upper(), "value_usd": float(v),
                             "at_or_over_the_threshold": v >= threshold,
                             "sentence": (f"{usd(v)} by {x.paper_id.strip().upper()}, "
                                          + ("at or over" if v >= threshold else "under")
                                          + f" the publication threshold of {usd(threshold)}.")})
        distinct = list(dict.fromkeys(r["value_usd"] for r in readings))
        agree = len(distinct) <= 1
        if not readings:
            said = "No value was given."
        elif agree:
            said = f"Every paper read gives {usd(distinct[0])}."
        else:
            said = "The papers give different values: " + "; ".join(
                f"{usd(v)} by " + " and ".join(r["paper_id"] for r in readings if r["value_usd"] == v)
                for v in distinct) + ". Neither is chosen."
        options = [{"paper_id": x.paper_id.strip().upper(), "value_usd": float(x.value_usd)} for x in body.options]
        extra = sum((_dec(x["value_usd"]) for x in options), Decimal(0))
        with_options = []
        if options:
            for v in distinct:
                total = _dec(v) + extra
                with_options.append({"without_options_usd": v, "with_options_usd": float(total),
                                     "sentence": f"Without the options {usd(v)}; with the options {usd(total)}."})
            said += (f" Options {usd(extra)} by " + " and ".join(dict.fromkeys(o["paper_id"] for o in options)) + ". "
                     + " ".join(w["sentence"] for w in with_options))
        value_part = {"threshold_usd": float(threshold), "readings": readings, "agree": agree, "options": options,
                      "options_usd": float(extra), "with_options": with_options, "sentence": said}

        # the period, the start against the signature, the award against the signature
        periods = []
        for sp, start in dates["start"]:
            for ep, end in dates["end"]:
                n = days_between(start, end)
                periods.append({"start_paper": sp, "start": start, "end_paper": ep, "end": end, "days": n,
                                "sentence": f"From {long_date(start)} to {long_date(end)}: {_days(n)}."})
        against = []
        for sp, start in dates["start"]:
            for gp, signed in dates["signed"]:
                n = days_between(signed, start)
                text = (f"The start, {long_date(start)}, is {_days(-n)} before the day signed, {long_date(signed)}." if n < 0
                        else f"The start, {long_date(start)}, is on the day signed." if n == 0
                        else f"The start, {long_date(start)}, is {_days(n)} after the day signed, {long_date(signed)}.")
                against.append({"start": start, "signed": signed, "days_after_signature": n, "before_signature": n < 0,
                                "sentence": text})
        period_part = {"readings": periods, "start_against_signature": against,
                       "starts_before_signature": any(x["before_signature"] for x in against),
                       "sentence": " ".join(x["sentence"] for x in periods + against) or "No start or end was given."}
        pairs = []
        for ap, awarded in dates["awarded"]:
            for gp, signed in dates["signed"]:
                n = days_between(awarded, signed)
                pairs.append({"awarded": awarded, "signed": signed, "days": n,
                              "sentence": f"Awarded on {long_date(awarded)}, signed on {long_date(signed)}: "
                                          f"{_days(abs(n))} {'later' if n >= 0 else 'earlier'}."})
        award_part = {"readings": pairs, "sentence": " ".join(x["sentence"] for x in pairs) or "No pair of dates was given."}

        # the day the notice is due
        due = []
        for gp, signed in dict.fromkeys(dates["signed"]):
            by = (date.fromisoformat(signed) + timedelta(days=PUBLISH_WITHIN_DAYS)).isoformat()
            passed = by < day
            late = days_between(by, day) if passed else 0
            left = days_between(day, by) if not passed else 0
            due.append({"paper_id": gp, "signed": signed, "due_by": by, "days_after_signature": PUBLISH_WITHIN_DAYS,
                        "passed": passed, "days_overdue": late, "days_left": left,
                        "sentence": (f"Signed on {long_date(signed)}: due by {long_date(by)}, {PUBLISH_WITHIN_DAYS} days "
                                     f"after signature; "
                                     + (f"{_days(late)} overdue at {long_date(day)}." if passed else
                                        f"due on {long_date(day)}, the authority date, which has not passed." if by == day
                                        else f"{_days(left)} left at {long_date(day)}."))})
        passed = {x["passed"] for x in due}
        published = a.get("notice_published_on")
        publication_part = {"readings": due, "passed": (passed.pop() if len(passed) == 1 else None),
                            "published_on": published,
                            "sentence": (" ".join(x["sentence"] for x in due) or "No day signed was given.")
                                        + (" No notice is published." if not published else "")}
        listed = [{"paper_id": x["paper_id"], "paper": x["paper"], "marking": x.get("marking")} for x in held.values()]
        return {"award_id": a["id"], "day_of_the_figures": long_date(day), "day_of_the_figures_iso": day,
                "value": value_part, "period": period_part, "award_and_signature": award_part,
                "publication": publication_part,
                "records_read": {"tender_id": a["tender_id"], "supplier": supplier(a["supplier_id"]), "papers": listed,
                                 "published_notices": notices(a["tender_id"]), "notice_rules": rules()},
                "sentence": "Sums and dates only, worked out for the authority date. No field is marked and nothing was saved."}
