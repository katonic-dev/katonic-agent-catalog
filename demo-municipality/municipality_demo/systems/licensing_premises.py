"""Licensing, part 9: premises licences for the sale of alcohol and recorded music, read with the residents' complaints
about the premises, and the complaint review drafts saved on them. Registered on the licensing app by licensing.build.

For a licence the system gives the premises, the hours, the numbered conditions as the licence holds them, and each
complaint with the day it was received and the text the resident sent, or that no text is held. It does not read the
complaints: which complaint bears on which condition is the reader's. Nothing here finds a breach, starts a review or
changes a licence.

The raw reads of a licence as written, the figures of a complaint review and the check the save makes on every quote
are in licensing_complaint_file.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date
from ..seed_registry import premises_of
from . import licensing_complaint_file
from .case_files import case_file_operations, drafts_left_out

FIELD = "review_drafts"
STANDINGS = licensing_complaint_file.STANDING
PROPOSALS = licensing_complaint_file.PROPOSALS


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("lc_premises_licences", {}).get(ident.strip().upper())

    def whole(lic: dict) -> dict:
        place = premises_of(st.data, lic["premises_id"]) or {
            "address": st.data.get("lc_premises_complaint_words", {}).get("licences", {}).get(lic["id"], {}).get("address")}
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
        system="licensing system", lookup=lookup, whole=whole, field=FIELD, body=licensing_complaint_file.draft_model(st),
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
            "complaints set apart; each complaint with no text held; and, where a reader's findings are set out, each "
            "complaint, each record read, records that disagree, words aimed at a reader, the period counted, the last "
            "warning, the steps of the policy's table and each question), each with what the records show, the source, "
            "the standing (on file, complaints beside it, none beside it, set apart, no text, records disagree, cannot "
            "tell) and the words quoted, then the proposal (for the licensing officer: complaints have no text held, get "
            "them before the file is read; the records disagree, settle them before any step is decided; complaints bear "
            "on the licence's conditions, read each beside its condition before any step is decided; or no complaint "
            "bears on a condition of the licence, the complaints are set apart) and an optional summary. This is a "
            "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It finds no "
            "breach, starts no review and warns no one. Refused with 422, and nothing saved, when a standing or the "
            "proposal is not one of the words above, no row is sent, a row cites an id the system does not hold, or a "
            "row's words are not in a licence, complaint, record or policy section it cites. A licence the system does "
            "not hold answers 404 and nothing is saved."),
        draft_noun="review draft", unchanged="No breach is found and the licence is unchanged.")
    licensing_complaint_file.register(app, ctx)  # the raw reads, the figures and the texts of a reader
