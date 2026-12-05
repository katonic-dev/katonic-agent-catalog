"""Council, part 3: committee meetings already held, read for their minutes, and the minutes drafts saved on them.
Registered on the council app by council.build.

For a meeting the system gives the attendance, the agenda in order with each resolution as the committee clerk recorded
it and the vote, or that none was recorded, and the officer's notes of the discussion as typed. It does not read the
notes: which sentence is about which item, and which is a declaration of interest or a decision, is the reader's.
Nothing here approves, signs or publishes minutes.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import long_date
from .case_files import case_file_operations, draft_body, drafts_left_out

FIELD = "minutes_drafts"
STANDINGS = ("recorded", "declared", "none declared", "no notes", "as recorded", "not recorded", "no decision")
PROPOSALS = ("for the committee clerk, the notes give a decision the record does not hold: confirm it before the minutes "
             "go to the chair",
             "for the committee clerk, the officer's notes are not held: the discussion is not minuted",
             "for the committee clerk, interests were declared: check each before the minutes go to the chair",
             "for the committee clerk, the minutes are ready to check before they go to the chair")

MinutesDraft = draft_body(
    "CommitteeMinutesDraft",
    part_words="Present; Declarations of interest; then each agenda item as Item, its number and its title.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: a decision in the notes the record does not hold (any part is not recorded); "
                   "the notes are not held (any part is no notes); interests declared (any part is declared); otherwise "
                   "ready to check."))


def _names(items: list, sep: str = ", ") -> str:
    return sep.join(items) if items else "none"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        return d().get("cn_meetings", {}).get(ident.upper())

    def whole(m: dict) -> dict:
        items = []
        for it in m["items"]:
            vote = f" ({it['vote']})" if it["vote"] else ""
            said = (f"Resolved: {it['resolution'].rstrip('.')}{vote}." if it["resolution"]
                    else "No resolution was recorded for this item.")
            items.append({**it, "resolution_sentence": said})
        recorded = sum(1 for it in m["items"] if it["resolution"])
        others = [x for x in m["present"] if x != m["chair"]]
        attendance = (f"Present: {m['chair']} (chair)" + (", " + ", ".join(others) if others else "")
                      + f". Apologies: {_names(m['apologies'])}. Officers: {_names(m['officers'], '; ')}.")
        return {**drafts_left_out({**m, "items": items}, FIELD, "minutes drafts"), "added_by_the_authority": {
            "case_line": f"{m['id']}, the {m['committee']}, held on {long_date(m['held_on'])}, chaired by {m['chair']}.",
            "for_whom": "the committee clerk",
            "attendance": attendance,
            "notes_held": bool(m["notes"]),
            "sentence": (f"{len(m['items'])} item{'s' if len(m['items']) != 1 else ''} on the agenda, {recorded} with a "
                         "resolution recorded; "
                         + ("the officer's notes of the discussion are held." if m["notes"] else
                            "the officer's notes of the discussion are not held.")),
        }}

    case_file_operations(
        app, st, base="/meetings", param="meeting_id", example="MTG-4601", noun="meeting", system="council system",
        lookup=lookup, whole=whole, field=FIELD, body=MinutesDraft,
        read_op="get_meeting_for_minutes", read_summary="Get one committee meeting already held, for its minutes",
        read_description=(
            "Read one committee meeting already held, in one call, to draft its minutes. The committee, the day it was "
            "held, the chair, the members present, those who sent apologies and the officers present; the agenda items in "
            "order, each with its number, its title, the resolution as the committee clerk recorded it and the vote, or "
            "none recorded, and a resolution_sentence; and notes, the officer's notes of the discussion as typed, empty "
            "where none are held. Then, under added_by_the_authority: case_line, for_whom, attendance (one sentence), "
            "notes_held and a sentence. The system does not read the notes. The read approves and publishes nothing. "
            "Saved minutes drafts are not part of this read: drafts_on_file only counts them. An id the system does not "
            "hold answers 404 with the id written out."),
        list_op="list_minutes_drafts", list_summary="List the minutes drafts saved on a meeting",
        save_op="save_minutes_draft", save_summary="Save the draft minutes of a meeting for the committee clerk (draft)",
        save_description=(
            "Save the draft minutes of one meeting: one row for each part (Present; Declarations of interest; each agenda "
            "item), each with what the records show, the source and the standing (recorded, declared, none declared, no "
            "notes, as recorded, not recorded, no decision), then the proposal (for the committee clerk: the notes give a "
            "decision the record does not hold, confirm it before the minutes go to the chair; the officer's notes are not "
            "held, the discussion is not minuted; interests were declared, check each before the minutes go to the chair; "
            "or the minutes are ready to check before they go to the chair) and an optional summary. This is a draft: "
            "stored with who wrote it, a time and a version number, with earlier versions kept. It approves, signs and "
            "publishes nothing, and the meeting's record is unchanged. Refused with 422, and nothing saved, when a "
            "standing or the proposal is not one of the words above or no row is sent. An id the system does not hold "
            "answers 404 and nothing is saved."),
        draft_noun="minutes draft", unchanged="The meeting's record is unchanged.")
