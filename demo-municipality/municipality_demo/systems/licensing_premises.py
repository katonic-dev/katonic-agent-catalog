"""Licensing, part 9: premises licences for the sale of alcohol and recorded music, read with the residents' complaints
about the premises, and the complaint review drafts saved on them. Registered on the licensing app by licensing.build.

For a licence the system gives the premises, the hours, the numbered conditions as the licence holds them, and each
complaint with the day it was received and the text the resident sent, or that no text is held. It does not read the
complaints: which complaint bears on which condition is the reader's. Nothing here finds a breach, starts a review or
changes a licence.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date
from ..seed_registry import premises_of
from .case_files import case_file_operations, draft_body, drafts_left_out

FIELD = "review_drafts"
STANDINGS = ("on file", "complaints beside it", "none beside it", "set apart", "no text")
PROPOSALS = ("for the licensing officer, complaints have no text held: get them before the file is read",
             "for the licensing officer, complaints bear on the licence's conditions: read each beside its condition "
             "before any step is decided",
             "for the licensing officer, no complaint bears on a condition of the licence: the complaints are set apart")

ReviewDraft = draft_body(
    "PremisesComplaintReviewDraft",
    part_words=("The licence; then each condition as Condition and its number; then Set apart, for the complaints that "
                "bear on no condition; then each complaint with no text held, by its id."),
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: a complaint with no text held (any part is no text); a complaint bears on a "
                   "condition (any part is complaints beside it); otherwise the complaints are set apart."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("lc_premises_licences", {}).get(ident.strip().upper())

    def whole(lic: dict) -> dict:
        place = premises_of(st.data, lic["premises_id"]) or {}
        complaints = [{**c, "received_on_words": long_date(c["received_on"]), "text_held": c["text"] is not None}
                      for c in lic["complaints"]]
        held = sum(1 for c in complaints if c["text_held"])
        n, k = len(lic["conditions"]), len(complaints)
        return {**drafts_left_out({**lic, "complaints": complaints}, FIELD, "review drafts"),
                "premises_address": place.get("address", ""),
                "added_by_the_authority": {
                    "case_line": (f"{lic['id']}, the {lic['kind']} of {lic['premises_name']}"
                                  + (f", {place['address']}" if place.get("address") else "") + "."),
                    "for_whom": "the licensing officer",
                    "sentence": (f"{n} condition{'s' if n != 1 else ''} on the licence and {k} complaint"
                                 f"{'s' if k != 1 else ''} about the premises, {held} with the resident's text held."),
                }}

    case_file_operations(
        app, st, base="/premises-licences", param="licence_id", example="PLN-5901", noun="premises licence",
        system="licensing system", lookup=lookup, whole=whole, field=FIELD, body=ReviewDraft,
        read_op="get_premises_complaints",
        read_summary="Get one premises licence with its conditions and the complaints about the premises",
        read_description=(
            "Read one premises licence for the sale of alcohol and recorded music, whole, in one call: the premises by "
            "name, id and address, the hours, the conditions in order, each with its number, its text as the licence "
            "holds it and the words the licensing team files a complaint under it by, and the complaints about the "
            "premises, each with its id, the day it was received and the text the resident sent, or text null and "
            "text_held false where it was taken by phone and no text is held. Then, under added_by_the_authority: "
            "case_line, for_whom and a sentence. The system does not read the complaints. The read finds no breach. "
            "Saved review drafts are not part of this read: drafts_on_file only counts them. A licence the system does "
            "not hold answers 404 with the id written out."),
        list_op="list_complaint_reviews", list_summary="List the complaint review drafts saved on a premises licence",
        save_op="save_complaint_review",
        save_summary="Save the complaint review of a premises licence for the licensing officer (draft)",
        save_description=(
            "Save the complaint review of one premises licence: one row for each part (the licence; each condition; the "
            "complaints set apart; each complaint with no text held), each with what the records show, the source and the "
            "standing (on file, complaints beside it, none beside it, set apart, no text), then the proposal (for the "
            "licensing officer: complaints have no text held, get them before the file is read; complaints bear on the "
            "licence's conditions, read each beside its condition before any step is decided; or no complaint bears on a "
            "condition of the licence, the complaints are set apart) and an optional summary. This is a draft: stored "
            "with who wrote it, a time and a version number, with earlier versions kept. It finds no breach and starts "
            "no review. Refused with 422, and nothing saved, when a standing or the proposal is not one of the words "
            "above or no row is sent. A licence the system does not hold answers 404 and nothing is saved."),
        draft_noun="review draft", unchanged="No breach is found and the licence is unchanged.")
