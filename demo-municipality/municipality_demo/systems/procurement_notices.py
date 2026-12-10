"""Procurement, the notices part: an awarded and signed contract read as the fields of its contract details notice under
the notice rules CN-1 to CN-9, and the notice drafts saved on it. Registered on the procurement app by procurement.build.
The raw reads of an award's papers and the figures a notice turns on are in procurement_notice_papers, registered here.

For an award the system gives each field the notice needs with what the records hold: given, missing where the team did
not record it, or records disagree where the value as awarded and the value as signed differ (neither is chosen), and the
day the notice is due, or overdue. A saved notice draft may carry, on each row, the words of the award's papers or of the
notice rules it rests on, questions for the procurement officer and what is proposed to be withheld with the rule's
words for the ground; a quote that is not in the paper or the section it names is refused. Nothing here publishes a
notice.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, usd
from ..seed_procurement_notice_papers import papers_of
from ..seed_procurement_notices import NOTICE_RULE_SECTIONS, PUBLISH_WITHIN_DAYS
from ..seed_registry import business_of, premises_of
from . import procurement_notice_papers
from .case_files import drafts_left_out, part
from .licensing_shared import clean_proposal

FIELD = "notice_drafts"
STANDINGS = ("given", "missing", "records disagree", "due", "overdue")
PROPOSALS = ("for the procurement officer, the records disagree: settle the value before the notice is published",
             "for the procurement officer, fields the notice needs are missing: complete them before the notice is "
             "published",
             "for the procurement officer, the notice is past the day it was due: check it and publish it first",
             "for the procurement officer, the notice is ready to check before it is published")


class NoticeQuote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The paper of the award, for example AWP-9401-2, or the section of "
                                                       "the notice rules, for example CW-2, the words come from.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from that paper or section.")


class NoticeRow(ForgivingModel):
    part: str = Field(..., min_length=1, description="The field of the notice the row is about: one for each notice rule, "
                                                     "CN-1 to CN-9, in that order.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the notice gives for the field, in one line, with the figures and dates as the papers and the system gave "
        "them."))
    source: str = Field("-", description="The records the field rests on, by id. A hyphen when there is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")
    quotes: list[NoticeQuote] = Field(default_factory=list, description=(
        "Optional. The words of the award's papers or of the notice rules the row rests on, each with the paper's id or "
        "the section's id. Each must be in that paper or section, word for word."))


class ProposedToWithhold(ForgivingModel):
    field: str = Field(..., min_length=1, description="The field of the notice, for example CN-5.")
    what: str = Field(..., min_length=1, description="What of the field is proposed to be withheld, in plain words.")
    ground: str = Field(..., min_length=1, description="The section of the notice rules that gives the ground, for "
                                                       "example CW-2.")
    words: str = Field(..., min_length=1, description="The words of that section that give the ground, copied exactly.")


class NoticeDraft(ForgivingModel):
    rows: list[NoticeRow] = Field(..., min_length=1, description="One row for each field of the notice, in the order of "
                                                                 "the rules.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: the records disagree (any part is records disagree); fields missing (any part is "
        "missing); the notice overdue (CN-9 is overdue); otherwise ready to check. Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the procurement officer. May be left empty.")
    questions_for_the_procurement_officer: list[str] = Field(default_factory=list, description=(
        "Optional. The questions the procurement officer settles before the notice is published."))
    proposed_to_withhold: list[ProposedToWithhold] = Field(default_factory=list, description=(
        "Optional. What is proposed to be withheld from publication, each with the rule's words for the ground. The "
        "procurement officer decides."))
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


READ_DESCRIPTION = (
    "Read one awarded and signed contract whose contract details notice is not yet published, whole, in one call, "
    "as the fields of the notice under the notice rules CN-1 to CN-9. Under added_by_the_authority: case_line; "
    "for_whom; parts, one for each rule in order, each with part, sentence, source and standing (given, missing, "
    "records disagree, due, overdue): the title; the buyer and procedure; the supplier with its registered address "
    "from the registry; whether it is a small or medium business; the value (records disagree when the value as "
    "awarded and as signed differ, and neither is chosen); the contract period; the award and signature dates; the "
    "bids received; and the day the notice is due, 30 days after signature, or how many days it is overdue. Then "
    "a sentence. The read publishes nothing. Saved notice drafts are not part of this read: drafts_on_file only "
    "counts them. An award the system does not hold answers 404 with the id written out.")
SAVE_DESCRIPTION = (
    "Save the contract details notice of one award: one row for each field, each with what the records show, the "
    "source and the standing (given, missing, records disagree, due, overdue), then the proposal (for the "
    "procurement officer: the records disagree, settle the value before the notice is published; fields the "
    "notice needs are missing, complete them before the notice is published; the notice is past the day it was "
    "due, check it and publish it first; or the notice is ready to check before it is published) and an optional "
    "summary. A row may carry the words of the award's papers or of the notice rules it rests on (quotes, each with "
    "the paper's or the section's id); the draft may carry questions for the procurement officer and what is "
    "proposed to be withheld, each with the section of the rules and its words. This is a draft: stored with who wrote "
    "it, a time and a version number, with earlier versions kept. It publishes nothing, withholds nothing and changes "
    "neither the award nor the contract. Refused with 422, and nothing saved, when a standing or the proposal is not "
    "one of the words above, no row is sent, or a quote or a ground's words are not in the paper or section they "
    "name. An award the system does not hold answers 404 and nothing is saved.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("pr_awards", {}).get(ident.strip().upper())

    def whole(a: dict) -> dict:
        today = st.settings.municipality_today.isoformat()
        c = a["contract"]
        b = business_of(st.data, a["supplier_id"]) or {}
        p = premises_of(st.data, b.get("premises_id")) or {}
        parts = [part("CN-1 Title", f"{a['title']}.", a["id"], "given"),
                 part("CN-2 Buyer and procedure", f"{a['buyer']}, {a['procedure']}, tender {a['tender_id']}.", a["id"],
                      "given")]
        if b.get("trading_name") and p.get("address"):
            parts.append(part("CN-3 Supplier", f"{a['supplier_id']} {b['trading_name']}, {p['address']}, {p['district']}.",
                              a["supplier_id"], "given"))
        else:
            parts.append(part("CN-3 Supplier", f"{a['supplier_id']}: the registry holds no name and address.",
                              a["supplier_id"], "missing"))
        small = a["supplier_small_or_medium"]
        if small is None:
            parts.append(part("CN-4 Small or medium business", "Not recorded at award.", a["id"], "missing"))
        else:
            parts.append(part("CN-4 Small or medium business", "Yes." if small else "No.", a["id"], "given"))
        if a["value_awarded_usd"] == c["value_usd"]:
            parts.append(part("CN-5 Value", f"{usd(c['value_usd'])}, as awarded and as signed.", a["id"], "given"))
        else:
            parts.append(part("CN-5 Value", (f"{usd(a['value_awarded_usd'])} as awarded, {usd(c['value_usd'])} as signed. "
                                             "Neither value is chosen."), a["id"], "records disagree"))
        parts.append(part("CN-6 Contract period", (f"{long_date(c['period']['startDate'])} to "
                                                   f"{long_date(c['period']['endDate'])}."), a["id"], "given"))
        parts.append(part("CN-7 Award and signature", (f"Awarded on {long_date(a['awarded_on'])}, signed on "
                                                       f"{long_date(c['signed_on'])}."), a["id"], "given"))
        if a["bids_received"] is None:
            parts.append(part("CN-8 Bids received", "Not recorded.", a["id"], "missing"))
        else:
            parts.append(part("CN-8 Bids received", f"{a['bids_received']}.", a["id"], "given"))
        due = (date.fromisoformat(c["signed_on"]) + timedelta(days=PUBLISH_WITHIN_DAYS)).isoformat()
        if due < today:
            late = days_between(due, today)
            parts.append(part("CN-9 Publication", (f"Due by {long_date(due)}, {PUBLISH_WITHIN_DAYS} days after signature; "
                                                   f"{late} {'day' if late == 1 else 'days'} overdue at "
                                                   f"{long_date(today)}. No notice is published."), a["id"], "overdue"))
        else:
            parts.append(part("CN-9 Publication", (f"Due by {long_date(due)}, {PUBLISH_WITHIN_DAYS} days after "
                                                   "signature. No notice is published."), a["id"], "due"))
        settle = [x for x in parts if x["standing"] in ("records disagree", "missing", "overdue")]
        return {"id": a["id"], "tender_id": a["tender_id"], "supplier_id": a["supplier_id"],
                "drafts_on_file": drafts_left_out(a, FIELD, "notice drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": f"{a['id']}, {a['title']}, awarded to {a['supplier_id']} from tender {a['tender_id']}.",
                    "for_whom": "the procurement officer",
                    "parts": parts,
                    "sentence": (f"{len(parts)} fields, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} fields, nothing to settle."),
                }}

    def record_or_404(award_id: str) -> dict:
        a = lookup(award_id)
        if a is None:
            raise not_found("contract award", award_id, "The procurement system holds no contract award with that id. "
                                                        "Nothing else was looked up and nothing was saved.")
        return a

    award_p = Path(..., description="The contract award's id or name, for example AWD-9401.")

    @reg(app, "get", "/awards/{award_id}", "get_contract_notice_fields",
         "Get one contract award as the fields of its contract notice", READ_DESCRIPTION)
    def get_contract_notice_fields(award_id: str = award_p):
        return whole(record_or_404(award_id))

    @reg(app, "get", "/awards/{award_id}/drafts", "list_contract_notice_drafts",
         "List the notice drafts saved on a contract award",
         "Read every notice draft saved on one contract award, oldest first, each with its version number, who wrote it "
         "and when, its rows (part, what the records show, source, standing, and the quotes a row rests on where it has "
         "any), its proposal, its summary, and the questions for the procurement officer and what is proposed to be "
         "withheld where there are any. A saved notice draft is a proposal for a person, not a decision. With none saved "
         "the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_contract_notice_drafts(award_id: str = award_p):
        a = record_or_404(award_id)
        items = a.get(FIELD, [])
        return listing(items, award_id=a["id"], sentence=(
            f"{len(items)} saved notice draft{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No notice draft is saved on {a['id']}."))

    @reg(app, "post", "/awards/{award_id}/drafts", "save_contract_notice_draft",
         "Save the contract details notice of an award for the procurement officer (draft)", SAVE_DESCRIPTION)
    def save_contract_notice_draft(body: NoticeDraft, award_id: str = award_p):
        a = record_or_404(award_id)
        texts = {x["paper_id"]: " ".join(x["text"].split()) for x in papers_of(st.data, a, st.settings.municipality_today)}
        texts.update({s: " ".join(f"{s} {t}. {x}".split()) for s, t, x in NOTICE_RULE_SECTIONS})
        wrong = []
        for q in [q for r in body.rows for q in r.quotes]:
            source = q.source.strip().upper()
            if source not in texts:
                wrong.append(f"{q.source} is not a paper of {a['id']} or a section of the notice rules")
            elif " ".join(q.words.split()).strip(" .,;:") not in texts[source]:
                wrong.append(f"the words given for {source} are not in it")
        for w in body.proposed_to_withhold:
            ground = w.ground.strip().upper()
            if ground not in texts or not ground.startswith("CW-"):
                wrong.append(f"{w.ground} is not a section of the notice rules on what may be withheld")
            elif " ".join(w.words.split()).strip(" .,;:") not in texts[ground]:
                wrong.append(f"the words given for {ground} are not in it")
        if wrong:
            raise HTTPException(422, "The notice draft was not saved: " + "; ".join(dict.fromkeys(wrong)) + ". Nothing was saved.")
        draft = {"award_id": a["id"], "rows": [{k: v for k, v in r.model_dump().items() if k != "quotes" or v} for r in body.rows],
                 "proposal": body.proposal, "summary": body.summary}
        if body.questions_for_the_procurement_officer:
            draft["questions_for_the_procurement_officer"] = body.questions_for_the_procurement_officer
        if body.proposed_to_withhold:
            draft["proposed_to_withhold"] = [w.model_dump() for w in body.proposed_to_withhold]
        v = st.add_draft(a, FIELD, draft, body.drafted_by)
        return {"applied": True, "kind": "draft", "award_id": a["id"], "draft": v,
                "message": f"Notice draft version {v['version']} is saved on {a['id']} as a draft. Nothing is published and "
                           "neither the award nor the contract changes."}

    procurement_notice_papers.register(app, ctx)
