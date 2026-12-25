"""Inpatient, part 2: the daily capacity snapshot, the bed closures and the escalation rules EL-1 to EL-6, registered on
the inpatient app.

For a day the system sets out each ward: its beds, the beds closed by the bed board and by any other record of the ward's
closures, the occupied beds, the expected discharges and admissions, and worked out: the open beds, the occupancy to one
decimal, the beds free by evening, the escalation level, the delayed patients (medically optimised by the consultant
responsible before the day and still in a bed) with the days delayed and the reason a record gives, and the site totals.
Where two records of a closure differ it gives the figures by each. Nothing here opens a bed, moves a patient or sets a level.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, listing, reg
from ..seed_common import MONTHS, days_between, long_date, long_time
from ..seed_registry import beds_of_ward, flag_of, name_of, patient_of, wards
from .flow_shared import DraftModel, clean_proposal, percent, plural, received_only

DRAFTS = {"huddle_drafts": "capacity_huddle_summaries"}
MARK = Literal["level 1", "level 2", "level 3", "level 4", "rules silent", "disagree", "flag on record"]
PROPOSAL = Literal["for the site manager, no ward above level 2", "for the site manager, a ward at level 3 or 4",
                   "for the site manager, a record to settle first"]
BED_BOARD = "the bed board"


class HuddleRow(DraftModel):
    ward: str = Field(..., min_length=1, description="The ward, its id and name, for example WRD-31 Kestrel Ward. A flag row "
                                                     "names the patient, for example: PAT-1122 flag.")
    beds_and_occupancy: str = Field("-", description="Beds, open beds, occupied and the occupancy as the system gave them, for "
                                                     "example: 28 beds, 25 occupied, 89.3%. Where two records differ, both.")
    today: str = Field("-", description="The day's expected discharges and admissions and the beds free by evening, as the "
                                        "system gave them.")
    delayed_medically_optimised: str = Field("-", description="Each delayed patient with the days delayed and the reason a "
                                                              "record gives, or no reason recorded. A hyphen for none.")
    mark: MARK = Field(..., description="level 1, level 2, level 3 or level 4 as the system worked it out; rules silent for "
                                        "the children's ward; disagree when two records differ; flag on record for a "
                                        "flagged delayed patient's row.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Huddle(DraftModel):
    rows: list[HuddleRow] = Field(..., min_length=1, description="One row for each ward, a quiet ward included, and a flag row "
                                                                 "after a ward with a flagged delayed patient.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the site manager, a record to settle first (any row is disagree); for the site manager, "
        "a ward at level 3 or 4; for the site manager, no ward above level 2. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the site manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def level_of(occupancy: float | None, free: int) -> int:
    """EL-2 to EL-5. An occupancy exactly on a threshold takes the higher level; zero free by evening is not below zero."""
    if free < 0 or (occupancy is not None and occupancy >= 98.0):
        return 4
    if occupancy is not None and occupancy >= 92.0:
        return 3
    if occupancy is not None and occupancy >= 85.0:
        return 2
    return 1


def parse_day(text: str) -> str | None:
    """2026-11-30, CAP-2026-11-30, 30 Nov 2026 or 30 November 2026 -> 2026-11-30. None when it is not a date."""
    t = text.strip()
    if t.upper().startswith("CAP-"):
        t = t[4:]
    try:
        return date.fromisoformat(t[:10]).isoformat()
    except ValueError:
        pass
    bits = t.replace(",", " ").split()
    if len(bits) == 3 and bits[0].isdigit() and bits[2].isdigit():
        month = bits[1][:3].capitalize()
        if month in MONTHS:
            try:
                return date(int(bits[2]), MONTHS.index(month) + 1, int(bits[0])).isoformat()
            except (ValueError, OverflowError):
                return None
    return None


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def snap_or_404(snapshot_date: str) -> dict:
        asked = (snapshot_date or "").strip().strip(".-").strip()
        day = st.settings.health_today.isoformat() if asked.lower() in ("", "today") else parse_day(snapshot_date)
        if day is None:
            raise HTTPException(422, f"{snapshot_date} is not a date. Write it as 30 Nov 2026 or 2026-11-30, or as today for "
                                     "the organisation's day. Nothing was saved.")
        s = d().get("ip_capacity_snapshots", {}).get(f"CAP-{day}")
        if s is None:
            raise HTTPException(404, f"No capacity snapshot with id CAP-{day}. The inpatient system holds no snapshot for "
                                     f"{long_date(day)}. Nothing else was looked up and nothing was saved.")
        return s

    def closed_by(record: str, ward_id: str, when: str) -> list[str]:
        beds: list[str] = []
        for c in d().get("ip_bed_closures", {}).values():
            if c.get("record") == record and c.get("ward_id") == ward_id and c["closed_at"] <= when and (
                    not c.get("reopened_at") or c["reopened_at"] > when):
                beds += c["bed_ids"]
        return sorted(beds)

    def closures_now(ward_id: str, when: str) -> list[dict]:
        return [{**c, "closed_written_out": long_time(c["closed_at"]),
                 "reopened_written_out": long_time(c["reopened_at"]) if c.get("reopened_at") else None,
                 "closed_at_the_snapshot": c["closed_at"] <= when and (not c.get("reopened_at") or c["reopened_at"] > when)}
                for c in d().get("ip_bed_closures", {}).values()
                if c.get("ward_id") == ward_id and c["closed_at"] <= when]

    def in_a_bed(e: dict, when: str) -> bool:
        return e["admitted_at"] <= when and (not e.get("discharged_at") or e["discharged_at"] > when)

    def ward_figures(beds: int, closed: int, occupied: int, discharges: int, admissions: int) -> dict:
        open_ = beds - closed
        occ = percent(occupied, open_)
        free = open_ - occupied + discharges - admissions
        lvl = level_of(occ, free)
        reasons = []
        if free < 0:
            reasons.append(f"{-free} bed{'' if free == -1 else 's'} short by evening, below zero")
        if occ is not None:
            reasons.append(f"occupancy {occ:.1f}%")
        if free == 0:
            reasons.append("0 beds free by evening, which is not below zero")
        return {"beds": beds, "beds_closed": closed, "open_beds": open_, "occupied": occupied, "occupancy_percent": occ,
                "beds_free_by_evening": free, "level": lvl, "level_sentence": f"Level {lvl}: " + "; ".join(reasons) + "."}

    def ward_row(ward: dict, snap: dict) -> dict:
        wid, when, day = ward["id"], snap["taken_at"], snap["date"]
        row = snap["wards"].get(wid, {})
        beds = len(beds_of_ward(d(), wid)) or ward.get("beds", 0)
        occupied = row.get("occupied", 0)
        dis = row.get("discharges_expected", 0)
        adm = row.get("admissions_planned", 0) + row.get("admissions_emergency_expected", 0)
        board = closed_by(BED_BOARD, wid, when)
        others = sorted({c["record"] for c in d().get("ip_bed_closures", {}).values()
                         if c.get("ward_id") == wid and c.get("record") != BED_BOARD})
        main = ward_figures(beds, len(board), occupied, dis, adm)
        by_record = [{"record": BED_BOARD, "beds_closed_ids": board, **main}]
        differ = []
        for rec in others:
            got = closed_by(rec, wid, when)
            by_record.append({"record": rec, "beds_closed_ids": got, **ward_figures(beds, len(got), occupied, dis, adm)})
            if got != board:
                differ.append(rec)
        adult = ward.get("adult_ward", True)
        encs = [e for e in d().get("ip_encounters", {}).values() if e.get("ward_id") == wid and in_a_bed(e, when)]
        delayed, not_counted = [], []
        for e in sorted(encs, key=lambda x: x["id"]):
            entries = e.get("medically_optimised_entries", [])
            mine = [x for x in entries if x.get("by") == e.get("consultant_responsible_id")]
            if mine and mine[-1]["at"][:10] < day:
                reasons = [x for x in e.get("delay_records", []) if x["recorded_at"][:10] <= day]
                reason = reasons[-1] if reasons else None
                p = patient_of(d(), e.get("patient_id")) or {}
                n = days_between(mine[-1]["at"], day)
                delayed.append({"encounter_id": e["id"], "patient_id": e.get("patient_id"), "patient_name": p.get("name"),
                                "medically_optimised_at": mine[-1]["at"],
                                "medically_optimised_written_out": long_time(mine[-1]["at"]), "days_delayed": n,
                                "reason": reason["reason"] if reason else "no reason recorded",
                                "reason_source": reason["source"] if reason else None,
                                "sentence": (f"{e['id']}, {e.get('patient_id')}, {plural(n, 'day')} delayed, "
                                             + (f"{reason['reason']} ({reason['source']}'s record of "
                                                f"{long_date(reason['recorded_at'])})." if reason else "no reason recorded."))})
            elif mine and mine[-1]["at"][:10] == day:
                not_counted.append({"encounter_id": e["id"], "sentence": f"{e['id']} was medically optimised on "
                                                                         f"{long_date(day)}, the day of the snapshot: not delayed."})
            elif entries and entries[-1]["at"][:10] <= day:
                not_counted.append({"encounter_id": e["id"], "sentence": (
                    f"{e['id']} has a medically optimised entry by {entries[-1].get('by')} "
                    f"{name_of(d(), entries[-1].get('by'))}, who is not the consultant responsible: not counted as delayed.")})
        flags = [f for f in (flag_of(d(), x["patient_id"]) for x in delayed) if f]
        held_discharges = [e["id"] for e in encs if e.get("expected_discharge_on") == day]
        if not adult:
            standing = "rules silent"
            sentence = ("The levels apply to the adult wards. The children's ward follows the children's service's own plan, "
                        "which the rules do not hold.")
        elif differ:
            standing = "disagree"
            sentence = (f"The records of the closures differ: {BED_BOARD} shows {plural(len(board), 'bed')} closed"
                        + "".join(f"; {r['record']} shows {plural(len(r['beds_closed_ids']), 'bed')} closed"
                                  for r in by_record[1:] if r["record"] in differ)
                        + ". " + " ".join(f"By {r['record']}: {r['open_beds']} open, {r['occupancy_percent']:.1f}%, "
                                          f"{r['beds_free_by_evening']} free by evening, level {r['level']}."
                                          for r in by_record if r["record"] == BED_BOARD or r["record"] in differ)
                        + " Each stands after its record; neither is chosen.")
        else:
            standing = f"level {main['level']}"
            sentence = main["level_sentence"]
        return {"ward_id": wid, "ward_name": ward.get("name"), "adult_ward": adult, "beds": beds,
                "beds_closed_by_the_bed_board": board, "occupied": occupied, "discharges_expected": dis,
                "held_encounters_expected_to_leave": held_discharges, "admissions_planned": row.get("admissions_planned", 0),
                "admissions_emergency_expected": row.get("admissions_emergency_expected", 0), "admissions_expected": adm,
                "closure_records": closures_now(wid, when),
                "added_by_the_organisation": {
                    **{k: main[k] for k in ("open_beds", "occupancy_percent", "beds_free_by_evening")},
                    "level": main["level"] if adult else None,
                    "standing": standing, "sentence": sentence,
                    "figures_by_record": by_record if differ else None,
                    "delayed_patients": delayed, "not_counted_as_delayed": not_counted, "flags": flags}}

    def whole(snap: dict) -> dict:
        rows = [ward_row(w, snap) for w in sorted(wards(d()), key=lambda x: x["id"])]
        standings = [r["added_by_the_organisation"]["standing"] for r in rows]
        if "disagree" in standings:
            proposal = "for the site manager, a record to settle first"
        elif any(s in ("level 3", "level 4") for s in standings):
            proposal = "for the site manager, a ward at level 3 or 4"
        else:
            proposal = "for the site manager, no ward above level 2"
        beds = sum(r["beds"] for r in rows)
        occupied = sum(r["occupied"] for r in rows)
        open_ = sum(r["added_by_the_organisation"]["open_beds"] for r in rows)
        return {**received_only({k: v for k, v in snap.items() if k != "wards"}, DRAFTS),
                "taken_written_out": long_time(snap["taken_at"]), "wards": rows,
                "added_by_the_organisation": {
                    "day_read": long_date(snap["date"]),
                    "day_read_sentence": f"The snapshot read is {snap['id']}, for {long_date(snap['date'])}, taken at "
                                         f"{snap['taken_at'][11:16]}.",
                    "site_beds": beds, "site_occupied": occupied, "site_open_beds_by_the_bed_board": open_,
                    "site_sentence": f"{occupied} of {beds} beds occupied across the site.",
                    "standing_by_ward": {r["ward_id"]: r["added_by_the_organisation"]["standing"] for r in rows},
                    "proposal_the_rules_give": proposal}}

    day_p = Path(..., description="The day, written as 30 Nov 2026 or 2026-11-30 (CAP-2026-11-30 is read too), or the word "
                                  "today for the organisation's day.")

    @reg(app, "get", "/escalation-rules", "get_escalation_rules", "Get the escalation rules EL-1 to EL-6",
         "Read the escalation rules EL-1 to EL-6, each with its id, title and words: how open beds, occupancy and beds free by "
         "evening are worked out, the four levels with their thresholds (below 85.0% level 1; from 85.0% level 2; from 92.0% "
         "level 3; from 98.0%, or fewer than zero beds free by evening, level 4), and that the levels apply to the adult wards "
         "only. An occupancy exactly on a threshold takes the higher level; zero beds free by evening is not below zero. It "
         "judges no ward: the snapshot read does that.")
    def get_escalation_rules():
        return listing(list(d().get("ip_escalation_rules", {}).values()),
                       sentence="The escalation rules are EL-1 to EL-6, for the adult wards WRD-31 to WRD-34 and WRD-36.")

    @reg(app, "get", "/bed-closures", "list_bed_closures", "List the bed closures each record gives",
         "List the bed closures as each record gives them: id, the record (the bed board, the infection prevention record, the "
         "estates record), the ward, the beds, the reason, when closed and when reopened or lifted (empty while it stands). Two "
         "records may give the same closure differently; both are listed and neither is chosen. It reads only.")
    def list_bed_closures():
        items = [{**c, "closed_written_out": long_time(c["closed_at"]),
                  "reopened_written_out": long_time(c["reopened_at"]) if c.get("reopened_at") else None}
                 for c in d().get("ip_bed_closures", {}).values()]
        return listing(items, sentence=f"{plural(len(items), 'closure record')} held." if items else "No bed closure is held.")

    @reg(app, "get", "/capacity-snapshots", "list_capacity_snapshots", "List the capacity snapshots held",
         "List the capacity snapshots the system holds: id (CAP and the date), the date and the time taken, newest first. A "
         "date with no snapshot is not listed. It reads only.")
    def list_capacity_snapshots():
        items = sorted(({"id": s["id"], "date": s["date"], "date_written_out": long_date(s["date"]), "taken_at": s["taken_at"]}
                        for s in d().get("ip_capacity_snapshots", {}).values()), key=lambda x: x["date"], reverse=True)
        return listing(items, sentence=f"{plural(len(items), 'snapshot')} held.")

    @reg(app, "get", "/capacity-snapshots/{snapshot_date}", "get_capacity_snapshot", "Get one day's capacity with every ward measured",
         "Read one day's capacity snapshot whole, in one call. For each ward, a quiet ward included: its beds, the beds closed "
         "by the bed board, the occupied beds, the expected discharges (and the held encounters whose expected date of "
         "discharge is that day), the planned admissions and the system's figure for emergency admissions, every closure record "
         "of the ward; and under added_by_the_organisation the open beds, the occupancy in percent to one decimal, the beds free "
         "by evening, the level, a standing in the words of the marks (level 1 to level 4, rules silent for the children's "
         "ward, disagree where two records of a closure differ, with figures_by_record for each), the delayed patients "
         "(medically optimised by the consultant responsible before the day and still in a bed) with the days delayed and the "
         "reason a record gives or no reason recorded, the encounters not counted as delayed with the reason, and the flags of "
         "delayed patients. Then the site totals and proposal_the_rules_give. An occupancy exactly on a threshold takes the "
         "higher level; zero beds free by evening is not below zero. The day may be written as today, or left empty, for the "
         "organisation's day: day_read and day_read_sentence name the day the snapshot is for. A day with no snapshot answers "
         "404 with the id written out. Saved summaries are not part of this read: drafts_on_file only counts them.")
    def get_capacity_snapshot(snapshot_date: str = day_p):
        return whole(snap_or_404(snapshot_date))

    @reg(app, "get", "/capacity-snapshots/{snapshot_date}/huddle-summaries", "list_capacity_huddle_summaries",
         "List the huddle summaries saved for a day",
         "Read every capacity huddle summary saved for one day, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved summary is a proposal for the site manager, not a decision. "
         "With none saved the list is empty and a sentence says so. A day with no snapshot answers 404.")
    def list_capacity_huddle_summaries(snapshot_date: str = day_p):
        s = snap_or_404(snapshot_date)
        items = s.get("huddle_drafts", [])
        return listing(items, snapshot_id=s["id"], sentence=(
            f"{plural(len(items), 'saved summary', 'saved summaries')} for {long_date(s['date'])}." if items else
            f"No capacity huddle summary is saved for {long_date(s['date'])}."))

    @reg(app, "post", "/capacity-snapshots/{snapshot_date}/huddle-summaries", "save_capacity_huddle_summary",
         "Save a capacity huddle summary for the site manager (draft)",
         "Save the capacity huddle summary of one day: one row for each ward and a flag row after a ward with a flagged "
         "delayed patient, each with beds and occupancy, the day's movements, the delayed patients and a mark (level 1, level "
         "2, level 3, level 4, rules silent, disagree, flag on record), then the proposal (for the site manager, no ward above "
         "level 2; for the site manager, a ward at level 3 or 4; for the site manager, a record to settle first) and an "
         "optional summary. This is a draft, stored on the snapshot with who wrote it, a time and a version number. It changes "
         "nothing else: no bed is opened or closed, no patient moved and no level set. Refused with 422, and nothing saved, "
         "when a mark or the proposal is not one of the words above or no row is sent. A day with no snapshot answers 404 and "
         "nothing is saved.")
    def save_capacity_huddle_summary(body: Huddle, snapshot_date: str = day_p):
        s = snap_or_404(snapshot_date)
        v = st.add_draft(s, "huddle_drafts", {"snapshot_id": s["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "snapshot_id": s["id"], "draft": v,
                "message": f"Summary version {v['version']} is saved for {long_date(s['date'])} as a draft. Nothing else changed."}

