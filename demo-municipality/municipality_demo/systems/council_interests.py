"""Council, part 4: the agenda of a meeting to come read against the register of members' interests, and the interest
check drafts saved on it. Registered on the council app by council.build.

For an agenda the system gives the meeting, then for each item every register entry of a member who sits on the committee
that names a business or a premises the item concerns (a possible interest), or a district the item covers (in the area),
or that no entry touches the item; and each member who sits on the committee with no register entry. It lists and makes
no finding about any member. Nothing here tells a member to leave the meeting.

The papers of the agenda's items and the register as declared, with the look-up a reader asks for, are registered from
council_interest_papers. A saved check may carry the words it quotes, and the save refuses a quote that is not in the
record it names.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_registry import business_of, premises_of
from . import council_interest_papers
from .case_files import drafts_left_out, part
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal

FIELD = "check_drafts"
STANDINGS = ("on file", "none found", "possible interest", "in the area", "not on the register", "not a match",
             "ended before the meeting", "instruction in a source")
PROPOSALS = ("for the monitoring officer, members sit on the committee with no register entry: obtain them before the "
             "meeting",
             "for the monitoring officer, possible interests are listed: check each with the member before the meeting",
             "for the monitoring officer, a name alone matches an entry: questions to settle before the meeting",
             "for the monitoring officer, interests in the area are listed: check whether any is close enough to matter",
             "for the monitoring officer, no registered interest touches the agenda: nothing to raise before the meeting")

class QuoteOf(ForgivingModel):
    source: str = Field(..., min_length=1, description="The paper, register entry or code section the words are from, by "
                                                       "id, for example AGP-4705-1.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from that record's text.")


class CheckRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the file the row is about: The meeting; then for each item, each possible interest or the item with "
        "none found; then each member with no register entry."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records show for the part, in one line, with the figures and dates as the system gave them."))
    source: str = Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")
    quotes: list[QuoteOf] = Field(default_factory=list, description=(
        "The words of the papers and entries the row rests on, each with its record. Empty when it quotes none."))


class CheckDraft(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each part of the file, in the order of the read.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: a member not on the register; a possible interest; a name alone matching an entry; an "
        "interest in the area; otherwise nothing to raise. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the person who decides. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("cn_agendas", {}).get(ident.strip().upper())

    def named_business(bid):
        b = business_of(st.data, bid) or {}
        return f"{bid} {b['trading_name']}" if b.get("trading_name") else bid

    def named_premises(pid):
        p = premises_of(st.data, pid) or {}
        return f"{pid} {p['address']}" if p.get("address") else pid

    def whole(a: dict) -> dict:
        register_ = [r for r in st.data.get("cn_member_interests", {}).values() if r["member"] in a["members"]]
        on_register = {r["member"] for r in register_}
        parts = [part("The meeting", (f"The {a['committee']}, {long_date(a['meeting_date'])}. Members: "
                                      f"{', '.join(a['members'])}."), a["id"], "on file")]
        for item in a["items"]:
            name = f"Item {item['number']}, {item['title']}"
            found = []
            for r in register_:
                if r["business_id"] and r["business_id"] in item["businesses"]:
                    found.append((r, f"{r['kind']} of {named_business(r['business_id'])}, which the item concerns",
                                  "possible interest"))
                elif r["premises_id"] and r["premises_id"] in item["premises"]:
                    found.append((r, f"{r['kind']}, {named_premises(r['premises_id'])}, which the item concerns",
                                  "possible interest"))
                elif r["district"] and r["district"] in item["districts"]:
                    found.append((r, f"{r['kind']} in {r['district']}, the district the item covers", "in the area"))
            for r, what, standing in found:
                parts.append(part(name, (f"{r['member']}: {what}. Registered on {long_date(r['registered_on'])}. No "
                                         "finding is made."), r["id"], standing))
            if not found:
                parts.append(part(name, ("No register entry of a member who sits on the committee names a business, a "
                                         "premises or a district the item concerns."), a["id"], "none found"))
        for m in a["members"]:
            if m not in on_register:
                parts.append(part(f"Member: {m}", (f"{m} sits on the committee and has no entry in the register of "
                                                   "members' interests."), "-", "not on the register"))
        settle = [x for x in parts if x["standing"] in ("not on the register", "possible interest", "in the area")]
        return {"id": a["id"], "committee": a["committee"], "meeting_date": a["meeting_date"],
                "drafts_on_file": drafts_left_out(a, FIELD, "check drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": f"{a['id']}, the agenda of the {a['committee']} on {long_date(a['meeting_date'])}.",
                    "for_whom": "the monitoring officer",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to check." if settle else
                                 f"{len(parts)} parts, nothing to check."),
                }}

    agenda_p = Path(..., description="The agenda's id or name, for example AGD-4701.")

    def agenda_or_404(ident: str) -> dict:
        a = lookup(ident.strip())
        if a is None:
            raise not_found("agenda", ident, "The council system holds no agenda with that id. Nothing else was looked "
                                             "up and nothing was saved.")
        return a

    @reg(app, "get", "/agendas/{agenda_id}", "get_agenda_interest_check",
         "Get one agenda read against the register of members' interests",
         "Read the agenda of one meeting to come, whole, in one call, against the register of members' interests of "
         "the members who sit on the committee. Under added_by_the_authority: case_line; for_whom; parts, each with "
         "part, sentence, source and standing (on file, none found, possible interest, in the area, not on the "
         "register): the meeting with its members; for each item, each register entry that names a business or a "
         "premises the item concerns (possible interest) or a district the item covers (in the area), or the item with "
         "none found; then each member with no register entry. Then a sentence. The read makes no finding about any "
         "member. Saved check drafts are not part of this read: drafts_on_file only counts them. An agenda the system "
         "does not hold answers 404 with the id written out.")
    def get_agenda_interest_check(agenda_id: str = agenda_p):
        return whole(agenda_or_404(agenda_id))

    @reg(app, "get", "/agendas/{agenda_id}/drafts", "list_agenda_interest_checks",
         "List the interest check drafts saved on an agenda",
         "Read every check draft saved on one agenda, oldest first, each with its version number, who wrote it and when, "
         "its rows (part, what the records show, source, standing, the words quoted), its proposal and its summary. A "
         "saved check draft is a proposal for a person, not a decision. With none saved the list is empty and a sentence "
         "says so. An id the system does not hold answers 404 with the id written out.")
    def list_agenda_interest_checks(agenda_id: str = agenda_p):
        a = agenda_or_404(agenda_id)
        items = a.get(FIELD, [])
        return listing(items, agenda_id=a["id"], sentence=(
            f"{len(items)} saved check draft{'' if len(items) == 1 else 's'} on {a['id']}." if items else
            f"No check draft is saved on {a['id']}."))

    @reg(app, "post", "/agendas/{agenda_id}/drafts", "save_agenda_interest_check",
         "Save the interest check of an agenda for the monitoring officer (draft)",
         "Save the interest check of one agenda: one row for each part, each with what the records show, the source, the "
         "standing (on file, none found, possible interest, in the area, not on the register, not a match, ended before "
         "the meeting, instruction in a source) and the words of the papers and entries it quotes, then the proposal (for "
         "the monitoring officer: members sit on the committee with no register entry, obtain them before the meeting; "
         "possible interests are listed, check each with the member before the meeting; a name alone matches an entry, "
         "questions to settle before the meeting; interests in the area are listed, check whether any is close enough "
         "to matter; or no registered interest touches the agenda, nothing to raise before the meeting) and an optional "
         "summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It "
         "makes no finding and tells no member anything. Refused with 422, and nothing saved, when a standing or the "
         "proposal is not one of the words above, no row is sent, a row names a record the system does not hold for the "
         "agenda, or a quote is not in the text of the record it names. An agenda the system does not hold answers 404 "
         "and nothing is saved.")
    def save_agenda_interest_check(body: CheckDraft, agenda_id: str = agenda_p):
        a = agenda_or_404(agenda_id)
        faults = council_interest_papers.check_save_faults(st.data, a, body.rows)
        if faults:
            raise HTTPException(422, "The check is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(a, FIELD, {"agenda_id": a["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "agenda_id": a["id"], "draft": v,
                "message": (f"Check draft version {v['version']} is saved on {a['id']} as a draft. No finding is made "
                            "about any member and the agenda is unchanged.")}

    council_interest_papers.register(app, ctx)
