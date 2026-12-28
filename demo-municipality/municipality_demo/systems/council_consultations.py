"""Council, part 2: public consultations with their themes and responses, and the summaries saved on them. Registered on
the council app by council.build.

For a consultation the system says whether it is still open, which responses count (received on or before the closing
day) and which came late, with the days after the close. It does not read what people wrote: which theme a response
raises is the reader's. Nothing here closes a consultation or publishes a result.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal, received_only
from .review_shared import plural

DRAFTS = {"summary_drafts": "consultation_summaries"}
PROPOSAL = Literal["for the engagement lead, the summary is ready to report",
                   "for the engagement lead, late responses are left out of the counts",
                   "for the engagement lead, responses fit no theme on the list",
                   "for the engagement lead, the consultation is still open: the counts are not final"]


class ThemeRow(ForgivingModel):
    theme: NeededText = Field(..., description="A theme by its id and words, or: On no theme; or: Received after the close.")
    count: int = Field(..., ge=0, description="How many counted responses raise the theme.")
    responses: str = Field("-", description="The responses by id, separated by commas. A hyphen when there is none.")
    example: str = Field("-", description="One whole sentence of the first response that raises the theme, in quotation "
                                          "marks, with its id. A hyphen when there is none.")


class ConsultationSummary(ForgivingModel):
    rows: list[ThemeRow] = Field(..., min_length=1, description="One row for each theme in the list's order, then the rows "
                                                                "for responses on no theme and for late responses.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the engagement lead, the consultation is still open: the counts are not final; for "
        "the engagement lead, responses fit no theme on the list; for the engagement lead, late responses are left out of "
        "the counts; for the engagement lead, the summary is ready to report. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the engagement lead. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    cst_p = Path(..., description="The consultation's id, for example CST-4401.")

    def cst_or_404(consultation_id: str) -> dict:
        c = d().get("cn_consultations", {}).get(consultation_id.strip().upper())
        if c is None:
            raise not_found("consultation", consultation_id, "The council system holds no consultation with that id. "
                                                             "Nothing else was looked up and nothing was saved.")
        return c

    def for_summary(c: dict) -> dict:
        today = st.settings.municipality_today.isoformat()
        is_open = today <= c["closes_on"]
        counted = [r for r in c["responses"] if r["received_on"] <= c["closes_on"]]
        late = [{**r, "days_after_the_close": days_between(c["closes_on"], r["received_on"])}
                for r in c["responses"] if r["received_on"] > c["closes_on"]]
        if is_open:
            state = (f"The consultation is open until {long_date(c['closes_on'])}: {plural(len(counted), 'response')} so "
                     "far, and the counts are not final.")
        else:
            state = f"The consultation closed on {long_date(c['closes_on'])}: {plural(len(counted), 'response')} count."
        late_sentence = ("; ".join(f"{r['id']} received {long_date(r['received_on'])}, {plural(r['days_after_the_close'], 'day')} "
                                   "after the close" for r in late) + ": not counted." if late else
                         "No response came after the close.")
        return {**received_only(c, DRAFTS), "added_by_the_authority": {
            "day_of_the_summary": long_date(today),
            "is_open": is_open,
            "closes_written_out": long_date(c["closes_on"]),
            "state_sentence": state,
            "counted_responses": [{"id": r["id"], "respondent": r["respondent"],
                                   "received_written_out": long_date(r["received_on"]), "text": r["text"]} for r in counted],
            "late_responses": [{"id": r["id"], "received_written_out": long_date(r["received_on"]),
                                "days_after_the_close": r["days_after_the_close"]} for r in late],
            "late_sentence": late_sentence,
        }}

    @reg(app, "get", "/consultations", "list_consultations", "List public consultations",
         "List the public consultations: id, title, the question asked, the day it opened, the day it closes, the team that "
         "runs it and its themes, with the count of responses. Saved summaries are not listed: drafts_on_file only counts them.")
    def list_consultations():
        items = [{**{k: v for k, v in received_only(c, DRAFTS).items() if k != "responses"},
                  "responses_received": len(c["responses"])} for c in d().get("cn_consultations", {}).values()]
        return listing(items, sentence=f"Found {len(items)}.")

    @reg(app, "get", "/consultations/{consultation_id}", "get_consultation", "Get one public consultation as held",
         "Read one public consultation as it is held: id, title, the question asked, the day it opened and the day it closes, "
         "the team that runs it, its themes (each an id and its words) and every response with who sent it, the day it was "
         "received and its text as written. Nothing is worked out here. An id the system does not hold answers 404 with the "
         "id written out.")
    def get_consultation(consultation_id: str = cst_p):
        return received_only(cst_or_404(consultation_id), DRAFTS)

    @reg(app, "get", "/consultations/{consultation_id}/for-summary", "get_consultation_for_summary",
         "Get one consultation with the responses that count",
         "Read one public consultation whole, in one call, for its summary. First the consultation as held. Then, under "
         "added_by_the_authority: whether it is still open, the closing day written out, a sentence on its state, "
         "counted_responses (each received on or before the closing day, with who sent it, the day written out and the text "
         "as written), late_responses (each received after the close, with the days after it; these do not count) and a "
         "sentence on them. The system does not read the texts: which theme a response raises is the reader's. It publishes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_consultation_for_summary(consultation_id: str = cst_p):
        return for_summary(cst_or_404(consultation_id))

    @reg(app, "get", "/consultations/{consultation_id}/summaries", "list_consultation_summaries",
         "List the summaries saved on a consultation",
         "Read every summary saved on one consultation, oldest first, each with its version number, who wrote it and when, "
         "its rows (theme, count, responses, example; or, for a summary saved from a reading, part, what the responses "
         "show, quote, source, standing), its proposal and its summary lines. A saved summary is a draft for "
         "the engagement lead, not a published result. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    def list_consultation_summaries(consultation_id: str = cst_p):
        c = cst_or_404(consultation_id)
        items = c.get("summary_drafts", [])
        return listing(items, consultation_id=c["id"], sentence=(
            f"{len(items)} saved summar{'y' if len(items) == 1 else 'ies'} on {c['id']}." if items else
            f"No summary is saved on {c['id']}."))

    @reg(app, "post", "/consultations/{consultation_id}/summaries", "save_consultation_summary",
         "Save a summary of a consultation for the engagement lead (draft)",
         "Save the summary of one public consultation: one row for each theme with the count of counted responses that raise "
         "it, their ids and one example sentence, then a row for responses on no theme and a row for late responses where "
         "there are any; the proposal (for the engagement lead, the summary is ready to report; late responses are left out "
         "of the counts; responses fit no theme on the list; the consultation is still open: the counts are not final) and "
         "optional summary lines. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
         "kept. It publishes nothing and leaves the consultation as it was. Refused with 422, and nothing saved, when the "
         "proposal is not one of the words above, a count is below 0 or no row is sent. An id the system does not hold "
         "answers 404 and nothing is saved.")
    def save_consultation_summary(body: ConsultationSummary, consultation_id: str = cst_p):
        c = cst_or_404(consultation_id)
        v = st.add_draft(c, "summary_drafts", {"consultation_id": c["id"], "rows": [r.model_dump() for r in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "consultation_id": c["id"], "draft": v,
                "message": (f"Summary version {v['version']} is saved on {c['id']} as a draft. The consultation is "
                            "unchanged and nothing was published.")}
