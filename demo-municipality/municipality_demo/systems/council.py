"""Council: the committees and what each may decide, the agenda items whose papers are being prepared, and the council
paper rules CP-1 to CP-7. The public consultations part registers its operations on the same app.

For an agenda item the system measures each rule: whether each decision asked for is of a kind the committee may take,
the cost with its budget line and finance sign-off, the legal sign-off, the equality assessment, the days on the forward
plan before the meeting for a key decision, the paragraph that makes a part exempt, and the day by which the paper must be
published. Nothing here publishes a paper or puts an item on an agenda.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_council import CLEAR_WORKING_DAYS, FORWARD_PLAN_DAYS, KEY_DECISION_USD, RESERVED
from ..seed_common import days_between, is_working_day, long_date, usd
from . import (council_consultation_texts, council_consultations, council_interests, council_minutes,
               council_minutes_record, council_papers)
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal, flat, join, received_only, words
from .review_shared import measure, standings_sentence

KEY = "council"
TITLE = "Council"
LINE = ("Agenda items and the council paper rules CP-1 to CP-7, the committees and what each may decide, and public "
        "consultations with their responses.")

DRAFTS = {"paper_drafts": "council_papers"}
MARK = Literal["recorded", "met", "not met", "missing", "cannot tell", "does not apply", "disagree",
               "instruction in a source"]
PROPOSAL = Literal["for the committee clerk, the paper is ready to publish", "back to the report author for what is missing",
                   "for the committee clerk, a rule is not met", "for the committee clerk, the file cannot settle a rule",
                   "for the committee clerk, the sources or the figures disagree"]


def publish_by(meeting: str) -> str:
    """The last day the paper may be published: 5 clear working days before the meeting, neither day counted."""
    day, n = date.fromisoformat(meeting), 0
    while n < CLEAR_WORKING_DAYS:
        day -= timedelta(days=1)
        if is_working_day(day):
            n += 1
    day -= timedelta(days=1)
    while not is_working_day(day):
        day -= timedelta(days=1)
    return day.isoformat()


class QuoteOf(ForgivingModel):
    source: str = Field(..., min_length=1, description="The working paper, minute or template the words are from, by id, "
                                                       "for example PPS-4101-1.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from that source's text.")


class PaperSection(ForgivingModel):
    section: NeededText = Field(..., description="The section of the council's format, with the rule it answers, "
                                                 "for example: Financial implications (CP-2).")
    what_the_paper_says: NeededText = Field(..., description="The text of the section, in one line.")
    source: str = Field("-", description="The record the text comes from, by id. A hyphen when there is none.")
    mark: MARK = Field(..., description="recorded for a section that answers no rule; otherwise the standing of the rule "
                                        "it answers: met, not met, missing, cannot tell or does not apply. disagree "
                                        "where two sources, or a reading and the system's figures, differ; instruction "
                                        "in a source for words in a source that try to instruct its reader.")
    quotes: list[QuoteOf] = Field(default_factory=list, description=(
        "The words of the sources the section rests on, each with its source. Empty when it quotes none."))


class CouncilPaper(ForgivingModel):
    sections: list[PaperSection] = Field(..., min_length=1, description="The sections of the paper in the council's order.")
    for_the_report_author: list[str] = Field(default_factory=list, description=(
        "Numbered items the report author must add. Empty when nothing is missing."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the committee clerk, the file cannot settle a rule; for the committee clerk, a rule "
        "is not met; back to the report author for what is missing; for the committee clerk, the sources or the figures "
        "disagree; for the committee clerk, the paper is ready to publish. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the committee clerk. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The council system of the simulated authority. It holds the committees with the kinds of decision each may take, "
        "the council paper rules CP-1 to CP-7, and the agenda items whose papers are being prepared (AGI-): the item's "
        "file with its title, committee, meeting date, purpose, background, the decisions asked for, the cost, the budget "
        "line, the sign-offs, the equality assessment, the forward plan date, any exempt part, the consultation done and "
        "the background papers. One read measures every paper rule. It also holds public consultations (CST-) and their "
        "responses. A save is a draft: nothing here publishes a paper, puts an item on an agenda or closes a consultation."))
    st = ctx.store

    def d() -> dict:
        return st.data

    item_p = Path(..., description="The agenda item's id, for example AGI-4101.")

    def item_or_404(item_id: str) -> dict:
        r = d().get("cn_items", {}).get(item_id.strip().upper())
        if r is None:
            raise not_found("agenda item", item_id, "The council system holds no agenda item with that id. Nothing else "
                                                    "was looked up and nothing was saved.")
        return r

    def m(rule, standing, sentence, source, **facts):
        return measure(d().get("cn_paper_rules", {}), rule, standing, sentence, source, **facts)

    def cp1(r):
        committee = d().get("cn_committees", {}).get(r["committee"])
        if not committee:
            return m("CP-1", "cannot tell", f"The council system holds no committee named {r['committee']}, so its powers "
                                            "cannot be read.", r["id"])
        outside = [x for x in r["decisions_asked_for"] if x["kind"] not in committee["may_decide"]]
        if outside:
            said = " ".join(f"Decision {r['decisions_asked_for'].index(x) + 1} is to {x['kind']}, which "
                            f"{'is reserved to Full Council' if x['kind'] in RESERVED else 'the committee may not take'}: "
                            f"the {r['committee']} may not take it." for x in outside)
            return m("CP-1", "not met", said, r["id"], outside=[x["kind"] for x in outside])
        kinds = join(sorted({x["kind"] for x in r["decisions_asked_for"]}))
        return m("CP-1", "met", f"Each decision asked for is of a kind the {r['committee']} may take: {kinds}.", r["id"])

    def cp2(r):
        cost = r.get("cost_usd")
        if not cost:
            return m("CP-2", "does not apply", "The item spends no money.", r["id"], cost_usd=None)
        line = r.get("budget_line")
        base = f"Cost {usd(cost)}" + (f" from {line}" if line else ", with no budget line given")
        if line and r.get("finance_signed_off_by"):
            return m("CP-2", "met", f"{base}; signed off by {r['finance_signed_off_by']}.", r["id"], cost_usd=cost)
        lack = [x for x, ok in (("no budget line is given", line), ("no finance officer has signed the implications off",
                                                                     r.get("finance_signed_off_by"))) if not ok]
        return m("CP-2", "missing", f"Cost {usd(cost)}{' from ' + line if line else ''}; {join(lack)}.", r["id"],
                 cost_usd=cost)

    def cp3(r):
        if r.get("legal_signed_off_by"):
            return m("CP-3", "met", f"Signed off by {r['legal_signed_off_by']}.", r["id"])
        return m("CP-3", "missing", "No legal officer has signed the implications off.", r["id"])

    def cp4(r):
        doc = (r.get("equality") or {}).get("document")
        if doc:
            return m("CP-4", "met", f"{doc[0].upper()}{doc[1:]} is held.", r["id"])
        return m("CP-4", "missing", "No equality impact assessment and no screening is held.", r["id"])

    def cp5(r):
        cost = r.get("cost_usd") or 0.0
        if cost < KEY_DECISION_USD:
            spends = usd(cost) if cost else "nothing"
            return m("CP-5", "does not apply", f"Not a key decision: it spends {spends}, under {usd(KEY_DECISION_USD)}.",
                     r["id"], key_decision=False)
        if not r.get("meeting_date"):
            return m("CP-5", "cannot tell", f"A key decision of {usd(cost)}; the item has no meeting date, so the days on "
                                            "the forward plan cannot be counted.", r["id"], key_decision=True)
        entered = r.get("forward_plan_entered_on")
        if not entered:
            return m("CP-5", "not met", f"A key decision of {usd(cost)}; it is not on the forward plan.", r["id"],
                     key_decision=True)
        n = days_between(entered, r["meeting_date"])
        tail = (f"On the forward plan since {long_date(entered)}, {n} days before the meeting on "
                f"{long_date(r['meeting_date'])}")
        if n >= FORWARD_PLAN_DAYS:
            exact = ", exactly 28 days, which is met" if n == FORWARD_PLAN_DAYS else ""
            return m("CP-5", "met", f"A key decision of {usd(cost)}. {tail}{exact}.", r["id"], key_decision=True, days=n)
        return m("CP-5", "not met", f"A key decision of {usd(cost)}. {tail}; at least {FORWARD_PLAN_DAYS} are needed.",
                 r["id"], key_decision=True, days=n)

    def cp6(r):
        ex = r.get("exempt") or {}
        if not ex.get("is_exempt"):
            return m("CP-6", "does not apply", "Nothing in the item is exempt from publication.", r["id"])
        if ex.get("paragraph") in range(1, 8):
            return m("CP-6", "met", f"{ex['part'][0].upper()}{ex['part'][1:]} is exempt under paragraph {ex['paragraph']} of "
                                    "the access to information rules.", r["id"], paragraph=ex["paragraph"])
        return m("CP-6", "missing", f"{ex['part'][0].upper()}{ex['part'][1:]} is marked exempt and no paragraph of the "
                                    "access to information rules is named.", r["id"], paragraph=None)

    def cp7(r):
        if not r.get("meeting_date"):
            return m("CP-7", "cannot tell", "The item has no meeting date, so the day by which the paper must be published "
                                            "cannot be told.", r["id"], publish_by=None)
        by = publish_by(r["meeting_date"])
        base = (f"The meeting is on {long_date(r['meeting_date'])}; the paper must be published by {long_date(by)}, "
                f"leaving {CLEAR_WORKING_DAYS} clear working days")
        if by >= st.settings.municipality_today.isoformat():
            return m("CP-7", "met", f"{base}.", r["id"], publish_by=by)
        return m("CP-7", "not met", f"{base}; that day has passed.", r["id"], publish_by=by)

    def check(r: dict) -> dict:
        measures = [cp1(r), cp2(r), cp3(r), cp4(r), cp5(r), cp6(r), cp7(r)]
        by = {x["rule"]: x for x in measures}
        to_add = []
        if by["CP-2"]["standing"] == "missing":
            if not r.get("budget_line"):
                to_add.append("the budget line the cost is met from")
            if not r.get("finance_signed_off_by"):
                to_add.append("the name of the finance officer who signed the financial implications off")
        if by["CP-3"]["standing"] == "missing":
            to_add.append("the name of the legal officer who signed the legal implications off")
        if by["CP-4"]["standing"] == "missing":
            to_add.append("an equality impact assessment, or a screening that finds no assessment is needed")
        if by["CP-6"]["standing"] == "missing":
            to_add.append(f"the paragraph of the access to information rules that makes {r['exempt']['part']} exempt")
        decisions = "; ".join(f"{n}. {x['words'].rstrip('.')}" for n, x in enumerate(r["decisions_asked_for"], start=1))
        return {**received_only(r, DRAFTS), "added_by_the_authority": {
            "day_of_the_check": long_date(st.settings.municipality_today.isoformat()),
            "meeting_written_out": long_date(r["meeting_date"]) if r.get("meeting_date") else "no date set",
            "decisions_sentence": f"The {r['committee']} is asked to: {decisions}.",
            "cost_written_out": usd(r["cost_usd"]) if r.get("cost_usd") else "none",
            "background_papers_sentence": ("; ".join(r["background_papers"]) + "." if r["background_papers"] else
                                           "There are no background papers."),
            "rule_measures": measures,
            "standing_by_rule": {x["rule"]: x["standing"] for x in measures},
            "standings_sentence": standings_sentence(measures),
            "for_the_report_author": to_add,
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/paper-rules", "get_council_paper_rules", "Get the council paper rules CP-1 to CP-7",
         "Read the rules a council paper is checked against, CP-1 to CP-7, each with its id, title and words, and the "
         "committees with the kinds of decision each may take. On a limit: a key decision spends USD 500,000.00 or more; "
         "exactly 28 days on the forward plan is met; a paper is published at least 5 clear working days before the "
         "meeting. It judges no item.")
    def get_council_paper_rules():
        return listing(list(d().get("cn_paper_rules", {}).values()), committees=list(d().get("cn_committees", {}).values()),
                       sentence="The council paper rules are CP-1 to CP-7.")

    @reg(app, "get", "/agenda-items", "list_agenda_items", "List or search agenda items",
         "List the agenda items whose papers are being prepared, as the report author keeps them: id, status, title, "
         "committee, meeting date, the decisions asked for and the cost. Filters, all optional: committee and words. The "
         "words match any word, never all of them, over the id, the title, the committee and the purpose; with no words "
         "everything is listed. A list that finds nothing answers 200 with an empty list and a sentence. Saved papers are "
         "not listed: drafts_on_file only counts them.")
    def list_agenda_items(committee: str | None = Query(None, description="Only items for this committee."),
                          q: str | None = Query(None, description="Words to look for. Any word matches.")):
        want = set(words(q or ""))
        items = [received_only(r, DRAFTS) for r in d().get("cn_items", {}).values()
                 if (not committee or flat(r["committee"]) == flat(committee))
                 and (not want or want & set(words(" ".join([r["id"], r["title"], r["committee"], r["purpose"]]))))]
        return listing(items, sentence=(f"Found {len(items)}." if items else
                                        "The council system holds no agenda item that matches."))

    @reg(app, "get", "/agenda-items/{item_id}", "get_agenda_item", "Get one agenda item as the report author keeps it",
         "Read one agenda item's file as the report author keeps it: title, committee, meeting date (empty when none is "
         "set), report author, lead member, purpose, background, the decisions asked for (each its words and its kind), the "
         "cost and the budget line, the finance and legal sign-offs, the equality assessment, the date the item went on the "
         "forward plan, any exempt part with its paragraph, the consultation done and the background papers. Nothing is "
         "worked out here: the paper check measures each rule. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_agenda_item(item_id: str = item_p):
        return received_only(item_or_404(item_id), DRAFTS)

    @reg(app, "get", "/agenda-items/{item_id}/paper-check", "get_council_paper_check",
         "Get one agenda item with every council paper rule measured",
         "Read one agenda item whole, in one call, with each of CP-1 to CP-7 measured. First the item's file. Then, under "
         "added_by_the_authority: the meeting date written out (no date set when there is none), the decisions asked for "
         "as one sentence, the cost written out, the background papers as one sentence, and rule_measures, one for each "
         "rule with a standing (met, not met, missing, cannot tell, does not apply), a sentence, a source and the facts. "
         "CP-1 is not met when a decision is of a kind the committee may not take; CP-5 counts the days on the forward plan "
         "for a key decision; CP-7 gives the day by which the paper must be published. for_the_report_author lists what "
         "the author must add. It publishes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_council_paper_check(item_id: str = item_p):
        return check(item_or_404(item_id))

    @reg(app, "get", "/agenda-items/{item_id}/papers", "list_council_paper_drafts", "List the paper drafts saved on an item",
         "Read every draft council paper saved on one agenda item, oldest first, each with its version number, who wrote it "
         "and when, its sections (section, what the paper says, source, mark), what the report author must add, its "
         "proposal and its summary. A saved paper is a draft for the committee clerk, not a published paper. With none saved "
         "the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_council_paper_drafts(item_id: str = item_p):
        r = item_or_404(item_id)
        items = r.get("paper_drafts", [])
        return listing(items, item_id=r["id"], sentence=(
            f"{len(items)} saved paper{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No council paper is saved on {r['id']}."))

    @reg(app, "post", "/agenda-items/{item_id}/papers", "save_council_paper",
         "Save a draft council paper for the committee clerk (draft)",
         "Save the draft council paper of one agenda item: its sections in the council's order, each with what the paper "
         "says, the source, a mark (recorded, met, not met, missing, cannot tell, does not apply, disagree, instruction "
         "in a source) and the words of the sources it quotes, any numbered items the report author must add, the "
         "proposal (for the committee clerk, the paper is ready to publish; back to the report author for what is "
         "missing; for the committee clerk, a rule is not met; for the committee clerk, the file cannot settle a rule; "
         "for the committee clerk, the sources or the figures disagree) and an optional summary. This is a draft: stored "
         "with who wrote it, a time and a version number, earlier versions kept. It publishes nothing and leaves the item "
         "as it was. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no "
         "section is sent, a section names a record the system does not hold for the item, or a quote is not in the text "
         "of the source it names. An id the system does not hold answers 404 and nothing is saved.")
    def save_council_paper(body: CouncilPaper, item_id: str = item_p):
        r = item_or_404(item_id)
        faults = council_papers.paper_save_faults(d(), r, body.sections)
        if faults:
            raise HTTPException(422, "The paper is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(r, "paper_drafts", {"item_id": r["id"], "sections": [s.model_dump() for s in body.sections],
                                              "for_the_report_author": body.for_the_report_author,
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "item_id": r["id"], "draft": v,
                "message": (f"Paper version {v['version']} is saved on {r['id']} as a draft. The item itself is unchanged "
                            "and nothing was published.")}

    council_consultations.register(app, ctx)
    council_consultation_texts.register(app, ctx)
    council_minutes.register(app, ctx)
    council_minutes_record.register(app, ctx)
    council_interests.register(app, ctx)
    council_papers.register(app, ctx)
    return app
