"""Council, the minutes record: what a minutes drafter reads for a committee meeting already held, the figures the council
system works out from a reading, and the draft minutes of a model-led reading. Registered on the council app by
council.build.

The raw reads serve what a drafter needs: one meeting with its agenda (each item's recommendation and any exempt
paragraph), its attendance sheet (the membership, the quorum, who signed in, the apologies, the officers), the committee
clerk's record of the votes and the clerk's notes as typed, and, where the meeting was recorded, the transcript turn by
turn, each with its time and the speaker as the transcription labelled it; one record by its id; and the style guide
of the minutes. None of them reads, marks or reconciles anything.

One operation works out the figures. Given the names a reading gives, each vote as the reading gives it, who left the
room for an item and the order the items were taken in, it says of each name whether it is on the attendance sheet
as present or with apologies and whether it is a member of the committee; the quorum against the members present;
each vote beside the clerk's record for the same item and motion, and the votes cast beside the members who could vote;
and the order taken beside the agenda. Counts and look-ups only: it marks nothing.

A draft saved here is checked as well: a record it names must be one of the meeting, and a quote must be in the text of
a record its row names.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import long_date
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal
from .review_shared import plural

QUOTE_ENDS = " .,;:!?\"'"
SOURCE_ID = re.compile(r"\b(?:MTT-\d{4}-\d{2}|MCN-\d{4}|MAG-\d{4}|MAT-\d{4}|MVR-\d{4}|MST-\d{2})\b")
STANDINGS = ("as recorded", "declared", "none declared", "no notes", "not recorded", "no decision", "motion",
             "amendment", "withdrawn", "deferred", "exempt", "discussion", "action", "order", "differ", "disagree",
             "instruction in a source", "question")
PROPOSALS = ("for the committee clerk, the sources differ: settle them before the minutes go to the chair",
             "for the committee clerk, the notes give a decision the record does not hold: confirm it before the minutes "
             "go to the chair",
             "for the committee clerk, the officer's notes are not held: the discussion is not minuted",
             "for the committee clerk, interests were declared: check each before the minutes go to the chair",
             "for the committee clerk, the minutes are ready to check before they go to the chair")
KINDS = ("motion", "amendment", "substantive")


def _plain(text) -> str:
    return " ".join(str(text if text is not None else "").replace("’", "'").replace("‘", "'").split())


def quote_is_in(text: str, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and bare in _plain(text)


def texts_of(data: dict, mid: str) -> dict:
    """The text of every record the minutes of the meeting may rest on, by id."""
    rec = data.get("cn_minutes_records", {}).get("MAG-" + mid[4:]) or {}
    out = {}
    for key in ("agenda", "attendance", "votes", "notes"):
        if rec.get(key):
            out[rec[key]["id"]] = rec[key]["text"]
    out.update({t["id"]: t["text"] for t in rec.get("transcript", [])})
    guide = data.get("cn_minutes_style_guide") or {}
    if guide:
        out[guide["id"]] = guide["text"]
    return out


class VoteGiven(ForgivingModel):
    item: int = Field(..., ge=1, description="The agenda item's number, for example 2.")
    kind: Literal[KINDS] = Field(..., description="motion, amendment, or substantive (the motion as amended).")
    for_: int = Field(..., ge=0, alias="for", description="Votes for.")
    against: int = Field(..., ge=0, description="Votes against.")
    abstain: int = Field(0, ge=0, description="Abstentions.")


class LeftTheRoom(ForgivingModel):
    item: int = Field(..., ge=1, description="The agenda item's number.")
    member: str = Field(..., description="The member who left the room for it, for example Councillor Corin Dale.")


class MinutesFiguresQuestion(ForgivingModel):
    people: list[str] = Field(default_factory=list, description=(
        "Every person the reading names as a mover, a seconder or a member who declared an interest, as written, for "
        "example Councillor Teo Brand."))
    votes: list[VoteGiven] = Field(default_factory=list, description="Each vote as the reading gives it.")
    left_the_room: list[LeftTheRoom] = Field(default_factory=list, description=(
        "Each member who left the room for an item. Empty when none did."))
    order_taken: list[int] = Field(default_factory=list, description=(
        "The agenda items by number in the order the meeting took them."))


class MinutesRow(ForgivingModel):
    part: NeededText = Field(..., description="The part of the minutes the row is about, for example: Item 2: "
                                              "Quay Street cycle lane.")
    what_the_minutes_say: NeededText = Field(..., description="What the minutes say for the part, in one line.")
    quote: str = Field("", description="Words of a record of the meeting, copied exactly. Empty when the row quotes none.")
    source: str = Field("-", description="The records the row rests on, by id, separated by commas. A hyphen when there "
                                         "is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")


class MeetingMinutesDraft(ForgivingModel):
    rows: list[MinutesRow] = Field(..., min_length=1, description="The rows of the minutes in order.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: " + "; ".join(PROPOSALS) + ". Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the committee clerk. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def minutes_save_faults(data: dict, mid: str, rows: list) -> list[str]:
    held = texts_of(data, mid)
    faults = []
    for n, r in enumerate(rows, start=1):
        cited = SOURCE_ID.findall(r.source.upper())
        faults += [f"row {n} names {i}, which is not a record of {mid}" for i in cited if i not in held]
        if _plain(r.quote) and not any(quote_is_in(held[i], r.quote) for i in cited if i in held):
            faults.append(f"the quote of row {n} is not in a record the row names")
    return faults


def _vote_words(v: dict) -> str:
    """A vote as the minutes give it, for example: carried 4 to 1; carried unanimously, 5 to 0."""
    if v.get("for") is None:
        return "resolved without a vote"
    nums = "%d to %d" % (v["for"], v["against"]) + (", %d abstaining" % v["abstain"] if v["abstain"] else "")
    if v["result"] == "carried unanimously":
        return "carried unanimously, " + nums
    if v["result"] == "deferred":
        return "carried %s: the item is deferred" % nums
    return "%s %s" % (v["result"], nums)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    mtg_p = Path(..., description="The meeting's id, for example MTG-4606.")

    def d() -> dict:
        return st.data

    def meeting_or_404(meeting_id: str) -> tuple[dict, dict]:
        mid = meeting_id.strip().upper()
        m = d().get("cn_meetings", {}).get(mid)
        rec = d().get("cn_minutes_records", {}).get("MAG-" + mid[4:])
        if m is None or rec is None:
            raise not_found("meeting", meeting_id, "The council system holds no meeting with that id. Nothing else was "
                                                   "looked up and nothing was saved.")
        return m, rec

    def turn(t: dict, with_text: bool) -> dict:
        out = {"id": t["id"], "time": t["time"], "speaker": t["speaker"]}
        if with_text:
            out["text"] = t["text"]
        return out

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/meetings/{meeting_id}/record", "get_meeting_record",
         "Get one committee meeting already held with its records, for its minutes",
         "Read one committee meeting already held with every record its minutes rest on: the committee, the day it was "
         "held and the chair; the agenda (MAG-), each item with its number, its title, its report's recommendation and "
         "any exempt paragraph; the attendance sheet (MAT-), with the members of the committee, the quorum, who signed "
         "in as present, the apologies and the officers; the committee clerk's vote record (MVR-); the clerk's notes "
         "(MCN-), or null where none are held; the transcript of the recording, turn by turn (MTT-), each turn with its "
         "time and the speaker as the transcription labelled it, empty where the meeting was not recorded; and the id "
         "of the style guide. With with_text true, the text of each record and each turn as well. The transcription can "
         "mishear a name or leave a speaker unlabelled; nothing here marks, matches or reconciles anything. Saved "
         "minutes drafts are not part of this read. An id the system does not hold answers 404 with the id written out. "
         "It reads only.")
    def get_meeting_record(meeting_id: str = mtg_p,
                           with_text: bool = Query(False, description="True to have the text of every record and "
                                                                      "every turn. Leave false for the list only.")):
        m, rec = meeting_or_404(meeting_id)

        def text(r):
            return {"text": r["text"]} if with_text else {}
        att = rec["attendance"]
        return {"id": m["id"], "committee": m["committee"], "held_on": m["held_on"],
                "held_written_out": long_date(m["held_on"]), "chair": m["chair"],
                "agenda": {"id": rec["agenda"]["id"], "items": [dict(i) for i in rec["agenda"]["items"]],
                           **text(rec["agenda"])},
                "attendance": {"id": att["id"], "members": list(att["members"]), "quorum": att["quorum"],
                               "chair": att["chair"], "present": list(att["present"]),
                               "apologies": list(att["apologies"]), "officers": list(att["officers"]), **text(att)},
                "vote_record": {"id": rec["votes"]["id"], **text(rec["votes"])},
                "notes": ({"id": rec["notes"]["id"], **text(rec["notes"])} if rec["notes"] else None),
                "transcript": [turn(t, with_text) for t in rec["transcript"]],
                "style_guide": (d().get("cn_minutes_style_guide") or {}).get("id"),
                "sentence": (f"{m['id']}, the {m['committee']}, held on {long_date(m['held_on'])}: "
                             f"{plural(len(rec['agenda']['items']), 'item')} on the agenda, "
                             + ("the clerk's notes held, " if rec["notes"] else "no clerk's notes held, ")
                             + (f"{plural(len(rec['transcript']), 'transcript turn')}."
                                if rec["transcript"] else "no transcript."))}

    @reg(app, "get", "/meetings/{meeting_id}/transcript", "get_meeting_transcript",
         "Get the transcript of a committee meeting, turn by turn",
         "Read the transcript of the recording of one committee meeting, turn by turn: each turn with its id (MTT-), "
         "its time, the speaker as the transcription labelled it and the words. A speaker the transcription could not "
         "name is labelled Unidentified speaker, and a name can be misheard. Empty where the meeting was not recorded. "
         "An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_meeting_transcript(meeting_id: str = mtg_p):
        m, rec = meeting_or_404(meeting_id)
        return {"meeting_id": m["id"], "turns": [turn(t, True) for t in rec["transcript"]],
                "count": len(rec["transcript"])}

    @reg(app, "get", "/minutes-sources/{source_id}", "get_minutes_source",
         "Get one record of a committee meeting by its id",
         "Read one record a meeting's minutes rest on, by its id: an agenda (MAG-), an attendance sheet (MAT-), a vote "
         "record (MVR-), the clerk's notes (MCN-), a transcript turn (MTT-) or the style guide (MST-01). Gives its id, "
         "the meeting's id, what kind of record it is and its text as written. An id the system does not hold answers "
         "404 with the id written out. It reads only.")
    def get_minutes_source(source_id: str = Path(..., description="The record's id, for example MVR-4606 or "
                                                                  "MTT-4606-16.")):
        ident = source_id.strip().upper()
        guide = d().get("cn_minutes_style_guide") or {}
        if ident == guide.get("id"):
            return {"id": ident, "meeting_id": None, "kind": "style guide", "text": guide["text"]}
        kinds = {"agenda": "agenda", "attendance": "attendance sheet", "votes": "vote record", "notes": "clerk's notes"}
        for rec in d().get("cn_minutes_records", {}).values():
            mid = rec["meeting_id"]
            for key, kind in kinds.items():
                if rec.get(key) and rec[key]["id"] == ident:
                    return {"id": ident, "meeting_id": mid, "kind": kind, "text": rec[key]["text"]}
            for t in rec["transcript"]:
                if t["id"] == ident:
                    return {"id": ident, "meeting_id": mid, "kind": "transcript turn", "time": t["time"],
                            "speaker": t["speaker"], "text": t["text"]}
        raise not_found("record", source_id, "The council system holds no record of a meeting with that id. Nothing "
                                             "else was looked up.")

    @reg(app, "get", "/minutes-style-guide", "get_minutes_style_guide",
         "Get the style guide of the minutes of committee meetings",
         "Read the style guide the committee clerks follow for the minutes: its id (MST-01), its rules SG-1 onward, each "
         "with its words, and the whole text. It reads only.")
    def get_minutes_style_guide():
        guide = d().get("cn_minutes_style_guide") or {}
        return {"id": guide.get("id"), "title": guide.get("title"), "rules": list(guide.get("rules", [])),
                "text": guide.get("text")}

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/meetings/{meeting_id}/minutes-figures", "work_out_minutes_figures",
         "Work out the attendance, quorum, votes and order of a meeting from a reading (reads only)",
         "Given the names a reading of one meeting gives (movers, seconders, members who declared an interest), each "
         "vote as the reading gives it (the item, the kind of motion and the votes for, against and abstaining), who "
         "left the room for an item and the order the items were taken in, work out: for each name, whether the "
         "attendance sheet has it as present or with apologies, or not at all, and whether it is a member of the "
         "committee; the members present against the quorum; each vote beside the committee clerk's record for the same "
         "item and kind of motion, whether they agree, and the votes cast beside the members present who did not leave "
         "the room, a member given twice counted once; the items the clerk's record holds a decision for; and the order taken beside the agenda. Each part "
         "has its sentence. It reads no transcript or notes, marks nothing and saves nothing. A meeting the system does "
         "not hold answers 404 with the id written out.")
    def work_out_minutes_figures(body: MinutesFiguresQuestion, meeting_id: str = mtg_p):
        m, rec = meeting_or_404(meeting_id)
        att = rec["attendance"]
        members, present, apologies = att["members"], att["present"], att["apologies"]
        agenda = [i["number"] for i in rec["agenda"]["items"]]
        people, not_on_sheet = [], []
        for name in dict.fromkeys(_plain(n) for n in body.people):
            standing = ("present" if name in present else "sent apologies" if name in apologies else
                        "not on the sheet")
            if standing == "not on the sheet":
                not_on_sheet.append(name)
            people.append({"name": name, "standing": standing, "member": name in members,
                           "sentence": (f"{name}: {'signed in as present' if standing == 'present' else standing}; "
                                        + ("a member of the committee." if name in members else
                                           "not a member of the committee."))})
        n_present = sum(1 for x in present if x in members)
        quorate = n_present >= att["quorum"]
        others = [x for x in present if x != att["chair"]]
        left = {}
        for x in body.left_the_room:
            left.setdefault(x.item, []).append(_plain(x.member))
        entries = rec["votes"]["entries"]
        votes, items_not = [], []
        for v in body.votes:
            if v.item not in agenda:
                items_not.append(v.item)
                continue
            r = next((e for e in entries if e["item"] == v.item and e["kind"] == v.kind and e["for"] is not None), None)
            given = {"for": v.for_, "against": v.against, "abstain": v.abstain}
            may = n_present - sum(1 for x in set(left.get(v.item, [])) if x in present)
            cast = v.for_ + v.against + v.abstain
            agree = bool(r) and (r["for"], r["against"], r["abstain"]) == (v.for_, v.against, v.abstain)
            if r is None:
                sentence = f"The clerk's record holds no vote on item {v.item} as a {v.kind}."
            elif agree:
                sentence = f"As recorded: {_vote_words(r)}."
            else:
                sentence = (f"Given {v.for_} to {v.against}, {v.abstain} abstaining; the clerk's record has "
                            f"{r['for']} to {r['against']}, {r['abstain']} abstaining.")
            if cast > may:
                sentence += f" {plural(cast, 'vote')} cast and {plural(may, 'member')} could vote."
            votes.append({"item": v.item, "kind": v.kind, "given": given,
                          "recorded": ({k: r[k] for k in ("for", "against", "abstain", "result", "moved_by",
                                                          "seconded_by")} if r else None),
                          "agree": agree, "may_vote": may, "cast": cast, "within": cast <= may, "sentence": sentence})
        recorded = []
        for n in agenda:
            es = [e for e in entries if e["item"] == n]
            if es:
                recorded.append({"item": n, "result": es[-1]["result"], "words": _vote_words(es[-1])})
        taken = list(body.order_taken)
        in_order = taken == agenda
        moved = []
        if not in_order and sorted(taken) == sorted(agenda):
            for k, n in enumerate(taken):
                later = [x for x in taken[k + 1:] if x < n]
                if later:
                    moved.append(f"item {n} was taken before item {', '.join(str(x) for x in later)}")
        order_sentence = ("The items were taken in the order of the agenda." if in_order else
                          ("Taken in the order " + ", ".join(str(x) for x in taken) + ": " + "; ".join(moved) + "."
                           if moved else "The order given is not the items of the agenda."))
        items_not += [n for n in taken if n not in agenda]
        return {"meeting_id": m["id"],
                "attendance_sentence": (f"Present: {att['chair']} (chair)" + (", " + ", ".join(others) if others else "")
                                        + f". Apologies: {', '.join(apologies) or 'none'}. Officers: "
                                        f"{'; '.join(att['officers']) or 'none'}."),
                "members": len(members), "members_present": n_present, "quorum": att["quorum"], "quorate": quorate,
                "quorum_sentence": (f"{n_present} of the {len(members)} members present; the quorum is {att['quorum']}: "
                                    + ("quorate." if quorate else "not quorate.")),
                "people": people, "names_not_on_the_sheet": not_on_sheet, "votes": votes, "recorded_items": recorded,
                "order": {"agenda": agenda, "taken": taken, "in_order": in_order, "sentence": order_sentence},
                "items_not_on_the_agenda": list(dict.fromkeys(items_not)),
                "sentence": (f"{m['id']}: {plural(len(people), 'name')} looked up, {plural(len(votes), 'vote')} set "
                             f"beside the record, " + ("quorate." if quorate else "not quorate."))}

    # ------------------------------------------------------------ the save
    @reg(app, "post", "/meetings/{meeting_id}/minutes-drafts", "save_meeting_minutes_draft",
         "Save the draft minutes of a meeting from a reading, for the committee clerk (draft)",
         "Save the draft minutes of one meeting as a reader and the system's figures give them: the rows in order, each "
         "with the part, what the minutes say, the words quoted, the records it rests on and a standing ("
         + "; ".join(STANDINGS) + "), the proposal (" + "; ".join(PROPOSALS) + ") and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, earlier versions kept, and listed with the other "
         "minutes drafts of the meeting. It approves, signs and publishes nothing, and the meeting's record is unchanged. "
         "Refused with 422, and nothing saved, when a standing or the proposal is not one of the words above, no row is "
         "sent, a row names a record that is not of the meeting, or a quote is not in the text of a record its row "
         "names. An id the system does not hold answers 404 and nothing is saved.")
    def save_meeting_minutes_draft(body: MeetingMinutesDraft, meeting_id: str = mtg_p):
        m, _ = meeting_or_404(meeting_id)
        faults = minutes_save_faults(d(), m["id"], body.rows)
        if faults:
            raise HTTPException(422, "The minutes are not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(m, "minutes_drafts", {"meeting_id": m["id"], "rows": [r.model_dump() for r in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "meeting_id": m["id"], "draft": v,
                "message": (f"Minutes draft version {v['version']} is saved on {m['id']} as a draft. The meeting's record "
                            "is unchanged and nothing was approved or published.")}

