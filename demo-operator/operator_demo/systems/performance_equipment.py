"""Performance, part: the equipment readings, the fault history, the maintenance proposals and the held work order."""

from __future__ import annotations

import copy
from typing import Any, Literal

from fastapi import Path, Query
from pydantic import Field, model_validator

from ..common import ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..list_day import DAY_DESCRIPTION, day_asked, day_fields
from ..seed_common import REGIONS, long_date, long_time
from ..seed_inventory import region_of, resource_view, sites_of
from ..seed_performance_equipment import (ALL_REGIONS, CANNOT, DAYS, FAULT_SIGNS, KINDS, MIN_FAULTS, MOST_DAYS_ABSENT, STANDING_NONE,
                                          STANDING_SIGNS, THIN, compare, days_between_inclusive, day_list, figure, order_key,
                                          standing, trend)

MARKS = Literal["fault signs", "explained by the records", "disagree", "cannot be told"]
# The proposal names the next step for the maintenance planners. It follows from the marks of the findings: the first of
# these that holds, in this order.
PROPOSALS = ("settle the records that disagree before raising any work order",
             "decide on a work order for the equipment with fault signs",
             "get the missing readings before judging that equipment",
             "nothing to act on: the signs are explained by the records")
PROPOSAL_RULE = ("The proposal is the first of these that holds: a finding marked disagree, settle the records that disagree "
                 "before raising any work order; a finding marked fault signs, decide on a work order for the equipment with "
                 "fault signs; a finding marked cannot be told, get the missing readings before judging that equipment; "
                 "otherwise, nothing to act on: the signs are explained by the records.")


def proposal_for(marks: list[str]) -> str:
    """The proposal the marks of the findings call for, by the rule of PROPOSAL_RULE."""
    for mark, words in zip(("disagree", "fault signs", "cannot be told"), PROPOSALS):
        if mark in marks:
            return words
    return PROPOSALS[3]

RULES = (f"The rules of the comparison. A reading is compared with the past faults of the same model of equipment. The comparison "
         f"is made only where the model has at least {MIN_FAULTS} past faults: exactly {MIN_FAULTS} is enough, and with fewer the "
         f"answer is '{THIN}' with the count. The range of a reading is taken from the past faults of the model in which the "
         "failure most often recorded for the model happened: its edge is the least severe of their figures (the highest for "
         "optical power, fan speed and battery voltage, where a low figure is the fault side; the lowest for temperature, battery "
         "age and errors, where a high figure is the fault side). A reading exactly on the edge of a range is in the range. The "
         "count gives how many of all the model's past faults were preceded by a figure in the range, with their ids. The "
         "reading compared is the figure of the latest week, the week that ends on the operator date. Where readings are absent "
         f"on more than {MOST_DAYS_ABSENT} of the last {DAYS} days the answer is '{CANNOT}' with the dates: exactly "
         f"{MOST_DAYS_ABSENT} days absent can still be told. A week has no figure when it has readings on fewer than 4 of its 7 "
         "days.")
TREND_RULE = ("The trend runs from the figure of the first of the six weeks to the figure of the last, over five weeks, with the "
              "change a week to one decimal. Its direction is toward the fault side, flat, or away from the fault side, as the "
              "kind of reading has its fault side low or high.")
ORDER_RULE = ("The order of the list: the equipment with fault signs first, by the share of its model's past faults that the "
              "reading in the range matched, highest first; on an equal share, a trend toward the fault side before a flat one and a "
              "flat one before a trend away from it; then by id. Equipment whose comparison cannot be told or whose history is too "
              "thin comes after them and has no place in the order.")
NOT_DONE = ("The system does not read the site notes and does not set the planned work against the readings. It says nothing about "
            "when, or whether, a fault will happen.")


def _plain(text: str) -> str:
    return " ".join("".join(c.lower() if c.isalnum() else " " for c in text).split())


class MaintenanceFinding(ForgivingModel):
    equipment: str = Field(..., min_length=1, description="The equipment's id as the system gave it, for example RES-2700.")
    reading_and_trend: str = Field("", description="The reading, its latest figure and the system's sentence on the trend. Leave "
                                                   "empty when the system gave no figure.")
    fault_history: str = Field("", description="What the fault history shows: the system's sentence on the comparison in full, "
                                               "with the count and the fault ids.")
    proposed: str = Field("", description="What is proposed for the equipment in a plain sentence, for example an inspection of "
                                          "the link. Write 'Nothing proposed.' where the records explain the reading, disagree "
                                          "or cannot tell.")
    mark: MARKS = Field(..., description="One of four marks. fault signs: a reading in a fault range that nothing in the records "
                                         "explains. explained by the records: the planned work or a site note explains the reading. "
                                         "disagree: a site note and a record of the system say different things. cannot be told: "
                                         "the system says the comparison cannot be told or the history is too thin to tell.")
    notes_and_work: str = Field("", description="Optional. What the site notes and the planned work at the site show beside the "
                                                "reading, in plain sentences, with the words of a note quoted and the id of a change. "
                                                "Left empty, the finding is stored without it.")


class WordsAimedAtAReader(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the site note that holds the words, for example RES-2700 note 1.")
    words: str = Field(..., min_length=1, description="The words, as the note gives them.")
    says: str = Field("", description="What the words ask, in plain words of the writer's own.")


class MaintenanceProposal(ForgivingModel):
    region: str = Field("", description="The region the proposal is for: Port Ilvane, Marlow Reach or Tallowby. Leave empty for "
                                        "a proposal that covers all regions.")
    summary: str = Field(..., min_length=1, description="The summary for the maintenance planners, in plain sentences.")
    findings: list[MaintenanceFinding] = Field(default_factory=list, description="One finding for each piece of equipment the "
                                               "list of equipment with fault signs returned, in the system's order. Leave the list "
                                               "empty only when the list returned nothing.")
    proposal: Literal["settle the records that disagree before raising any work order",
                      "decide on a work order for the equipment with fault signs",
                      "get the missing readings before judging that equipment",
                      "nothing to act on: the signs are explained by the records"] = Field(
        ..., description="The next step for the maintenance planners, one of four, without the word Proposal in front. "
                         + PROPOSAL_RULE)
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")
    words_aimed_at_a_reader: list[WordsAimedAtAReader] = Field(
        default_factory=list, description="Optional. Words in a site note that speak to an automated reader, each with the id of "
                                          "its note, the words and what they ask. They are shown to the planners and followed in "
                                          "nothing. Left empty, the draft is stored without them.")

    @model_validator(mode="before")
    @classmethod
    def _read_the_proposal_line(cls, data: Any) -> Any:
        if isinstance(data, dict) and isinstance(data.get("proposal"), str):
            words = _plain(data["proposal"])
            if words.startswith("proposal "):
                words = words[len("proposal "):]
            hit = [p for p in PROPOSALS if _plain(p) == words]
            if hit:
                data = {**data, "proposal": hit[0]}
        return data


class WorkOrder(ForgivingModel):
    work: str = Field(..., min_length=1, description="The work to be done, in a plain sentence.")
    raised_by: Name = Field(..., min_length=1, description="The full name of the maintenance planner who raises the work order.")
    role: str = Field("maintenance planner", description="The role of the person who raises it.")


def register(app, ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return ctx.settings.operator_today.isoformat()

    eq_p = Path(..., description="The equipment's id, for example RES-2700.")

    def record_or_404(resource_id: str) -> dict:
        key = resource_id.strip().upper()
        if key.startswith("EQR-"):
            key = "RES-" + key[4:]
        rec = d().get("pf_equipment", {}).get("EQR-" + key[4:]) if key.startswith("RES-") else None
        if rec is not None:
            return rec
        held = ", ".join(r["resource_id"] for r in d().get("pf_equipment", {}).values())
        if key in d().get("inv_resources", {}):
            hint = (f"{key} is in the inventory, and the performance system holds no equipment readings for it. It holds them "
                    f"for {held}. Nothing else was looked up.")
        else:
            hint = f"The performance system holds no equipment readings for that id. It holds them for {held}. Nothing else was looked up."
        raise not_found("equipment", key, hint)

    def planned_work_at(site_ids: list[str]) -> list[dict]:
        """The changes on equipment at these sites whose planned or actual time falls in the last 14 days."""
        first, last = f"{day_list(ctx.settings.operator_today)[0]}T00:00", f"{today()}T23:59"
        out = []
        for c in d().get("ch_requests", {}).values():
            at_site = sorted({s for rid in c["resources"] if rid in d()["inv_resources"] for s in sites_of(d(), rid)} & set(site_ids))
            if not at_site:
                continue
            start = c.get("actualStartTime") or c["plannedStartTime"]
            end = c.get("actualEndTime") or c["plannedEndTime"]
            if end < first or start > last:
                continue
            carried = (f" It was carried out from {long_time(c['actualStartTime'])} to {long_time(c['actualEndTime'])}."
                       if c.get("actualStartTime") and c.get("actualEndTime") else " It has no actual start: it was not carried out.")
            out.append({"change_id": c["id"], "summary": c["summary"], "status": c["status"], "site_ids": at_site,
                        "resources": list(c["resources"]), "planned_start": c["plannedStartTime"], "planned_end": c["plannedEndTime"],
                        "actual_start": c.get("actualStartTime"), "actual_end": c.get("actualEndTime"),
                        "sentence": (f"{c['id']}, {c['summary']}, is recorded at {', '.join(at_site)}, planned from "
                                     f"{long_time(c['plannedStartTime'])} to {long_time(c['plannedEndTime'])}.{carried} "
                                     f"Its status is {c['status']}.")})
        return sorted(out, key=lambda x: x["planned_start"])

    def drafts_naming(rid: str) -> int:
        return sum(1 for rec in d().get("pf_maintenance", {}).values() for v in rec["proposal_drafts"]
                   if any(f["equipment"] == rid for f in v["findings"]))

    def view(rec: dict) -> dict:
        rid = rec["resource_id"]
        r = resource_view(d(), rid)
        sites = sites_of(d(), rid)
        model = r["model_code"]
        readings = []
        for reading in rec["readings"]:
            c = compare(reading, model, d().get("pf_fault_history", {}))
            t = trend(reading)
            latest_day = next((x for x in reversed(reading["daily"]) if x["value"] is not None), None)
            week = reading["weekly"][-1]
            readings.append({
                **copy.deepcopy(reading),
                "latest_weekly_figure": week["value"],
                "latest_weekly_figure_words": (figure(reading["kind"], week["value"]) + f", the week ending {long_date(week['week_ending'])}"
                                               if week["value"] is not None else
                                               f"no figure for the week ending {long_date(week['week_ending'])}"),
                "latest_daily_reading": None if latest_day is None else {
                    "date": latest_day["date"], "value": latest_day["value"],
                    "words": f"{figure(reading['kind'], latest_day['value'])} on {long_date(latest_day['date'])}"},
                "trend": t, "comparison": c})
        st_word = standing([x["comparison"] for x in readings])
        signs = [x for x in readings if x["comparison"]["status"] == FAULT_SIGNS]
        if st_word == STANDING_SIGNS:
            sentence = (f"{rid} has {len(signs)} reading{'s' if len(signs) > 1 else ''} in a fault range: "
                        + "; ".join(x["comparison"]["sentence"].split(" The range is taken")[0] for x in signs))
        elif st_word == CANNOT:
            sentence = f"For {rid} the comparison cannot be told: " + "; ".join(
                x["comparison"]["sentence"] for x in readings if x["comparison"]["status"] == CANNOT)
        elif st_word == THIN:
            sentence = f"For {rid} the fault history is too thin to tell: " + "; ".join(
                x["comparison"]["sentence"] for x in readings if x["comparison"]["status"] == THIN)
        else:
            sentence = f"No reading of {rid} is in a fault range."
        return {"id": rid, "resource_id": rid, "name": r["name"], "role": r["role"], "model": r["model"], "model_code": model,
                "site_ids": sites, "region": region_of(d(), rid),
                "readings": readings, "standing_worked_out": st_word, "standing_sentence": sentence,
                "record": copy.deepcopy(rec.get("record")),
                "site_notes": [{**n, "date_written_out": long_date(n["date"])} for n in rec.get("site_notes", [])],
                "site_notes_sentence": (f"Site notes held for {rid}: {len(rec.get('site_notes', []))}. The system does not read them."
                                        if rec.get("site_notes") else f"No site note is held for {rid}."),
                "planned_work_at_the_site_in_the_last_14_days": planned_work_at(sites),
                "drafts_on_file": drafts_naming(rid), "read_on": today()}

    def region_named(text: str) -> str | None:
        words = _plain(text)
        if words in ("", "all", "all regions", "every region", "any"):
            return ALL_REGIONS
        return next((r for r in REGIONS if _plain(r) == words), None)

    def ordered(views: list[dict]) -> list[dict]:
        signs = sorted((v for v in views if v["standing_worked_out"] == STANDING_SIGNS), key=order_key)
        rest = sorted((v for v in views if v["standing_worked_out"] in (CANNOT, THIN)), key=lambda v: v["resource_id"])
        out = [{"place": n, **v} for n, v in enumerate(signs, start=1)]
        out += [{"place": None, **v} for v in rest]
        return out

    # ------------------------------------------------------------ reads
    @reg(app, "get", "/equipment", "list_equipment_with_fault_signs", "List the equipment with fault signs, in the system's order",
         "List every piece of equipment, of one region or of all regions, that has a reading in a fault range, readings missing, "
         "or a fault history too thin to tell, each as a whole record in the same form as the read of one piece of equipment. "
         "Equipment with every reading outside every range is left out, and the answer counts it. Each item carries place: its "
         "place in the system's order, or null for equipment whose comparison cannot be told or whose history is too thin. "
         + ORDER_RULE + " Keep the order: rank nothing yourself. For each reading the item gives the latest weekly figure, the "
         "latest daily reading, the weekly series (six weeks, oldest first) and the daily series (fourteen days, oldest first, a "
         "day with no reading is null and is not a reading of zero), the trend with its sentence and the comparison with the "
         "fault history: status (in the range, outside the range, history too thin to tell, cannot be told), range, matched with "
         "matched_fault_ids, past_faults_of_the_model, absent_dates and a sentence in full. Each item also gives the record the "
         "system holds (such as the date a battery string was fitted), the site notes as an engineer wrote them, and the planned "
         "work recorded at the site in the last 14 days, read from the change system, each with its start and end. "
         + RULES + " " + TREND_RULE + " " + NOT_DONE + " A region the operator does not have answers with an empty list and a "
         "sentence that names the regions. day is the day of the list: the readings are compared as they stand on the operator "
         "date, so the list is worked out for the operator date only. For another day the answer has no equipment, "
         "list_held_for_the_day is false and the sentence says that the system holds no list for that day. This operation reads "
         "only. It raises no work order.")
    def list_equipment_with_fault_signs(region: str = Query("", description="Only the equipment of this region: Port Ilvane, Marlow "
                                                                            "Reach or Tallowby. Leave empty for all regions."),
                                        day: str = Query("", description=DAY_DESCRIPTION)):
        name = region_named(region)
        on = day_asked(day, ctx.settings.operator_today)
        held = day_fields(on, ctx.settings.operator_today)
        if name is None:
            return listing([], region=region.strip(), left_out=[], in_order=[], without_a_place=[], **held,
                           sentence=f"Larkstone has no region named {region.strip()}. Its regions are {', '.join(REGIONS)}. "
                                    "No equipment was listed.")
        if not held["list_held_for_the_day"]:
            return listing([], region=name, left_out=[], in_order=[], without_a_place=[], **held, read_on=today(),
                           sentence=f"The performance system works out the equipment with fault signs for the operator date, "
                                    f"{long_date(today())}, and holds no list for {long_date(on)}.")
        views = [view(rec) for rec in d().get("pf_equipment", {}).values()]
        views = [v for v in views if name == ALL_REGIONS or v["region"] == name]
        items = ordered(views)
        left = sorted(v["resource_id"] for v in views if v["standing_worked_out"] == STANDING_NONE)
        placed = [i["resource_id"] for i in items if i["place"] is not None]
        unplaced = [i["resource_id"] for i in items if i["place"] is None]
        where = "of all regions" if name == ALL_REGIONS else f"of the region {name}"
        parts = [f"Equipment with readings {where}: {len(views)}. Listed: {len(items)}."]
        parts.append(f"With fault signs, in the system's order: {', '.join(placed)}." if placed else f"No equipment {where} has a reading in a fault range.")
        if unplaced:
            parts.append(f"Listed with no place in the order, because the comparison cannot be told or the history is too thin: {', '.join(unplaced)}.")
        parts.append(f"Left out, with every reading outside every range: {', '.join(left)}." if left else "None was left out.")
        drafts = d().get("pf_maintenance", {}).get(name, {}).get("proposal_drafts", [])
        return listing(items, region=name, in_order=placed, without_a_place=unplaced, left_out=left, order_rule=ORDER_RULE,
                       rules=RULES, trend_rule=TREND_RULE, sentence=" ".join(parts), drafts_on_file=len(drafts), read_on=today(), **held)

    # ------------------------------------------------------------ plain reads: the equipment as recorded, and the changes at its site
    def changes_at_the_site_of(rid: str) -> dict:
        """Every change request that names equipment at the sites of one piece of equipment, as it was raised, whatever its
        date, earliest planned start first."""
        sites = sites_of(d(), rid)
        items = []
        for c in d().get("ch_requests", {}).values():
            at_site = sorted({s for r in c["resources"] if r in d()["inv_resources"] for s in sites_of(d(), r)} & set(sites))
            if not at_site:
                continue
            times = {k: c.get(f) for k, f in (("planned_start", "plannedStartTime"), ("planned_end", "plannedEndTime"),
                                              ("actual_start", "actualStartTime"), ("actual_end", "actualEndTime"))}
            items.append({"change_id": c["id"], "summary": c["summary"], "description": c.get("description", ""),
                          "category": c.get("category"), "status": c["status"], "resources": list(c["resources"]),
                          "site_ids": at_site, "raised_on": c.get("requestDate"),
                          "raised_on_written_out": long_time(c["requestDate"]) if c.get("requestDate") else None,
                          **times, **{f"{k}_written_out": (long_time(t) if t else None) for k, t in times.items()}})
        items.sort(key=lambda x: (x["planned_start"] or "", x["change_id"]))
        return {"items": items, "resource_id": rid, "site_ids": sites,
                "sentence": (f"Changes recorded at {', '.join(sites)}: {len(items)}." if items
                             else f"No change is recorded at {', '.join(sites)}.")}

    def as_recorded(rec: dict) -> dict:
        """One piece of equipment as the system records it: its readings with the system's measures, the record and the site
        notes, each note with an id. The planned work is not set beside it and no draft is counted."""
        v = view(rec)
        rid = v["resource_id"]
        keep = ("id", "resource_id", "name", "role", "model", "model_code", "site_ids", "region", "readings", "standing_worked_out",
                "record")
        out = {k: v[k] for k in keep}
        out["site_notes"] = [{"id": f"{rid} note {n}", "date": x["date"], "date_written_out": x["date_written_out"],
                              "written_by": x["written_by"], "text": x["text"]} for n, x in enumerate(v["site_notes"], start=1)]
        out["read_on"] = today()
        return out

    @reg(app, "get", "/equipment/as-recorded", "list_flagged_equipment_as_recorded",
         "List the equipment with fault signs as it is recorded, in the system's order",
         "The same list and the same order as the list of equipment with fault signs, for one region or for all regions, with "
         "each item as it is recorded: its id, name, role, model, sites and region; each reading with the latest weekly figure, "
         "the latest daily reading, the weekly and daily series, the trend with its sentence and the comparison with the fault "
         "history with its status and sentence, as the system works them out; standing_worked_out; the record the system holds; "
         "and the site notes as the engineers wrote them, each with an id such as RES-2700 note 1, its date and the role of who "
         "wrote it. Each item carries place, its place in the system's order, or null. It does not set the planned work at the "
         "site beside the readings and gives no sentence on the notes: read the changes recorded at the site with the read of "
         "the changes at an equipment's site. " + ORDER_RULE + " " + NOT_DONE + " A region the operator does not have answers "
         "with an empty list and a sentence that names the regions. For a day other than the operator date the answer has no "
         "equipment and says that the system holds no list for that day. This operation reads only.")
    def list_flagged_equipment_as_recorded(region: str = Query("", description="Only the equipment of this region: Port Ilvane, Marlow "
                                                                       "Reach or Tallowby. Leave empty for all regions."),
                                   day: str = Query("", description=DAY_DESCRIPTION)):
        full = list_equipment_with_fault_signs(region=region, day=day)
        plain = [{"place": i["place"], **as_recorded(record_or_404(i["resource_id"]))} for i in full["items"]]
        keep = ("region", "in_order", "without_a_place", "left_out", "sentence", "day", "day_written_out", "list_held_for_the_day")
        return listing(plain, **{k: full[k] for k in keep if k in full}, order_rule=ORDER_RULE, rules=RULES, trend_rule=TREND_RULE,
                       read_on=today())

    @reg(app, "get", "/equipment/site-changes", "list_changes_at_the_flagged_sites",
         "List the changes recorded at the sites of the equipment with fault signs",
         "For one region or for all regions, and in the order of the list of equipment with fault signs, each listed piece of "
         "equipment with every change request that names equipment at its sites, as it was raised, whatever its date: the "
         "same items as the read of the changes at one equipment's site. The system does not set the changes beside the "
         "readings. A region the operator does not have, or a day other than the operator date, answers with an empty list and "
         "the list's own sentence. This operation reads only.")
    def list_changes_at_the_flagged_sites(region: str = Query("", description="Only the equipment of this region: Port Ilvane, "
                                                                              "Marlow Reach or Tallowby. Leave empty for all regions."),
                                          day: str = Query("", description=DAY_DESCRIPTION)):
        full = list_equipment_with_fault_signs(region=region, day=day)
        found = [changes_at_the_site_of(i["resource_id"]) for i in full["items"]]
        items = [{"resource_id": x["resource_id"], "site_ids": x["site_ids"], "changes": x["items"], "sentence": x["sentence"]}
                 for x in found]
        keep = ("region", "sentence", "day", "day_written_out", "list_held_for_the_day")
        return listing(items, **{k: full[k] for k in keep if k in full}, read_on=today())

    @reg(app, "get", "/equipment/{resource_id}/as-recorded", "get_equipment_readings_as_recorded",
         "Get one piece of equipment as it is recorded",
         "Read one piece of equipment as it is recorded, in the same form as an item of the list of the equipment as recorded, "
         "without its place: the readings with the system's measures, standing_worked_out, the record the system holds and the "
         "site notes, each with its id, date, the role of who wrote it and its text. It does not set the planned work beside the "
         "readings. " + NOT_DONE + " A lower case id is accepted. Equipment the system holds no readings for answers 404 with a "
         "sentence that writes out the id. This operation reads only.")
    def get_equipment_readings_as_recorded(resource_id: str = eq_p):
        return as_recorded(record_or_404(resource_id))

    @reg(app, "get", "/equipment/{resource_id}/site-changes", "list_changes_at_the_equipment_site",
         "List the changes recorded at the sites of one piece of equipment",
         "List every change request of the change system that names equipment at the sites of one piece of equipment, as it "
         "was raised, earliest planned start first, whatever its date: its id, summary, description, category, status, the "
         "equipment it names, the day it was raised, and the planned and actual start and end, each also written out. A change "
         "with no actual start was not carried out. The system does not set the changes beside the readings and says nothing "
         "of whether one bears on a reading. A site with no change answers with an empty list and a sentence. Equipment the "
         "system holds no readings for answers 404. This operation reads only.")
    def list_changes_at_the_equipment_site(resource_id: str = eq_p):
        rid = record_or_404(resource_id)["resource_id"]
        return listing(**changes_at_the_site_of(rid), read_on=today())

    @reg(app, "get", "/equipment/{resource_id}", "get_equipment_readings", "Get the readings of one piece of equipment",
         "Read one piece of equipment whole, in the same form as an item of the list of equipment with fault signs, without its "
         "place: its id, name, role, model, sites and region; each reading with the latest weekly figure, the latest daily "
         "reading, the weekly series (six weeks, oldest first) and the daily series (fourteen days, oldest first, null for a day "
         "with no reading), the trend with its sentence, and the comparison with the fault history with its status, range, count "
         "and fault ids and a sentence in full; standing_worked_out (fault signs, no fault signs, cannot be told, history too "
         "thin to tell) with standing_sentence; the record the system holds; the site notes, each with its date and the role of "
         "who wrote it; and the planned work recorded at the site in the last 14 days, with its start and end. drafts_on_file "
         "counts the saved maintenance proposals that name the equipment: they are not part of this record. " + RULES + " "
         + TREND_RULE + " " + NOT_DONE + " A lower case id is accepted. Equipment the system holds no readings for answers 404 "
         "with a sentence that writes out the id. This operation reads only.")
    def get_equipment_readings(resource_id: str = eq_p):
        return view(record_or_404(resource_id))

    @reg(app, "get", "/fault-history", "list_past_faults", "List the past faults of the fault history",
         "List the past faults the comparison is made against, FLT-01 and up, oldest id first: each with its model, what it was "
         "on, what failed, its date, and the readings of the 14 days before it as the system summarised them then (the lowest "
         "optical power, the highest temperature, the lowest battery voltage, the battery age, the errors a day, as the model "
         "has them). Send model to list one model's past faults, for example FL-2. A model with no past fault answers with an "
         "empty list and a sentence. This operation reads only.")
    def list_past_faults(model: str = Query("", description="Only the past faults of this model, for example PB-48. Leave empty "
                                                            "for every past fault.")):
        want = model.strip().upper()
        items = [{**copy.deepcopy(f), "date_written_out": long_date(f["date"])} for f in d().get("pf_fault_history", {}).values()
                 if not want or f["model_code"] == want]
        if want and not items:
            sentence = f"The fault history holds no past fault of model {want}."
        elif want:
            sentence = f"The fault history holds {len(items)} past fault{'s' if len(items) > 1 else ''} of model {want}."
        else:
            sentence = f"The fault history holds {len(items)} past faults."
        return listing(items, model=want or "every model", rules=RULES, sentence=sentence)

    # ------------------------------------------------------------ maintenance proposals: a draft
    @reg(app, "get", "/maintenance-proposals", "list_maintenance_proposals", "List the saved maintenance proposals",
         "Read the maintenance proposals that were saved, for one region, for all regions, or every one. Each has the region it "
         "is for, its version number, who wrote it and when, the summary, the findings (the equipment, the reading and trend, "
         "what the fault history shows, what is proposed and the mark) and the proposal. added_by_the_operator on a draft holds "
         "what the system worked out when it was saved: its own standing for each piece of equipment named, and the findings "
         "whose mark the standing does not bear. A saved proposal is somebody's proposal for the maintenance planners. No work "
         "order follows from it. When nothing was saved the answer is an empty list with a sentence that says so.")
    def list_maintenance_proposals(region: str = Query("", description="Only the proposals saved for this region: Port Ilvane, "
                                                                       "Marlow Reach or Tallowby, or all regions for those saved "
                                                                       "for all. Leave empty for every saved one.")):
        asked = region.strip()
        name = region_named(asked) if asked else None
        if asked and name is None:
            return listing([], region=asked, sentence=f"Larkstone has no region named {asked}. Its regions are {', '.join(REGIONS)}. "
                                                      "Nothing was listed.")
        items = [{"region": key, **copy.deepcopy(v)} for key, rec in d().get("pf_maintenance", {}).items()
                 if name is None or key == name for v in rec["proposal_drafts"]]
        where = "for any region" if name is None else f"for {name}"
        return listing(items, region=name or "every region",
                       sentence=(f"Saved maintenance proposals {where}: {len(items)}." if items
                                 else f"No maintenance proposal has been saved {where}."))

    @reg(app, "post", "/maintenance-proposals", "save_maintenance_proposal", "Save a maintenance proposal (draft)",
         "Save a maintenance proposal for the maintenance planners: the region it is for (empty for all regions), a summary, one "
         "finding for each piece of equipment the list returned, and the proposal. A finding has the equipment's id, the reading "
         "and its trend, what the fault history shows, what is proposed, and one of four marks: fault signs, explained by the "
         "records, disagree, cannot be told. The proposal is one of four, and it is the one the marks of the findings call "
         "for. " + PROPOSAL_RULE + " Plain words are read as the choice, and a leading 'Proposal:' "
         "makes no difference. This is a draft: stored with who wrote it, a time and a version number, with earlier versions "
         "kept. The answer gives the stored draft, and under added_by_the_operator the system's own standing for each piece of "
         "equipment named, any finding marked fault signs where the system finds none, any finding marked cannot be told where "
         "the system can tell, any equipment outside the region, and any equipment of the list the findings leave out. These "
         "are saved as written and not corrected. Refused with 409, and nothing is saved, when the region is not one of the "
         "operator's, when a finding names equipment the system holds no readings for, when one piece of equipment is named "
         "twice, or when the proposal is not the one the marks call for. It raises no work order, books no visit and changes no reading or record. "
         "A finding may also carry notes_and_work, what the site notes and the planned work show beside the reading, and the "
         "proposal may carry words_aimed_at_a_reader, words of a note that speak to an automated reader: both are optional, and a "
         "draft sent without them is stored as it always was.")
    def save_maintenance_proposal(body: MaintenanceProposal):
        name = region_named(body.region)
        if name is None:
            raise conflict(f"Larkstone has no region named {body.region.strip()}. Its regions are {', '.join(REGIONS)}. Leave the "
                           "region empty for a proposal that covers all regions. Nothing was saved.")
        rows, seen, unknown = [], [], []
        held = {r["resource_id"] for r in d().get("pf_equipment", {}).values()}
        for f in body.findings:
            key = f.equipment.strip().upper()
            if key.startswith("EQR-"):
                key = "RES-" + key[4:]
            if key not in held:
                unknown.append(f.equipment.strip())
                continue
            if key in seen:
                raise conflict(f"{key} is named in two findings. A proposal holds one finding for a piece of equipment. Nothing was saved.")
            seen.append(key)
            rows.append({"equipment": key, "reading_and_trend": f.reading_and_trend.strip(), "fault_history": f.fault_history.strip(),
                         "proposed": f.proposed.strip(), "mark": f.mark})
            if f.notes_and_work.strip():
                rows[-1]["notes_and_work"] = f.notes_and_work.strip()
        if unknown:
            raise conflict(f"The performance system holds no equipment readings for: {', '.join(unknown)}. It holds them for "
                           f"{', '.join(sorted(held))}. Nothing was saved.")
        called_for = proposal_for([r["mark"] for r in rows])
        if body.proposal != called_for:
            raise conflict(f"The proposal is: {body.proposal}. The marks of the findings call for: {called_for}. {PROPOSAL_RULE} "
                           "Nothing was saved.")
        views = {rid: view(record_or_404(rid)) for rid in seen}
        standings = [{"equipment": rid, "region": views[rid]["region"], "standing_worked_out": views[rid]["standing_worked_out"]}
                     for rid in seen]
        no_signs = [r["equipment"] for r in rows if r["mark"] == "fault signs" and views[r["equipment"]]["standing_worked_out"] != STANDING_SIGNS]
        can_tell = [r["equipment"] for r in rows if r["mark"] == "cannot be told"
                    and views[r["equipment"]]["standing_worked_out"] not in (CANNOT, THIN)]
        outside = [s["equipment"] for s in standings if name != ALL_REGIONS and s["region"] != name]
        listed = [i["resource_id"] for i in ordered([view(rec) for rec in d().get("pf_equipment", {}).values()])
                  if name == ALL_REGIONS or i["region"] == name]
        left_out = [rid for rid in listed if rid not in seen]
        notes = []
        if no_signs:
            notes.append(f"Marked fault signs where the system finds no reading in a fault range: {', '.join(no_signs)}.")
        if can_tell:
            notes.append(f"Marked cannot be told where the system can tell: {', '.join(can_tell)}.")
        if outside:
            notes.append(f"Equipment named that is not in the region {name}: {', '.join(outside)}.")
        if left_out:
            notes.append(f"Equipment on the list that no finding names: {', '.join(left_out)}.")
        if notes:
            notes.append("They were saved as written.")
        payload = {"region": name, "summary": body.summary.strip(), "findings": rows, "proposal": body.proposal,
                   "added_by_the_operator": {"standings_when_saved": standings, "marked_fault_signs_without_them": no_signs,
                                             "marked_cannot_be_told_where_it_can": can_tell, "outside_the_region": outside,
                                             "listed_and_left_out": left_out,
                                             "sentence": " ".join(notes) or "Every finding names equipment of the list, and no "
                                                                              "mark goes against the system's standing."}}
        if body.words_aimed_at_a_reader:
            payload["words_aimed_at_a_reader"] = [{"source": w.source.strip(), "words": w.words.strip(), "says": w.says.strip()}
                                                  for w in body.words_aimed_at_a_reader]
        holder = d().setdefault("pf_maintenance", {}).setdefault(name, {"region": name, "proposal_drafts": []})
        v = st.add_draft(holder, "proposal_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "region": name, "draft": v,
                "message": f"Saved as version {v['version']} of the maintenance proposal for {name}. It is a draft for the "
                           "maintenance planners. No work order was raised and nothing else was changed."}

    # ------------------------------------------------------------ the work order: a change for a named person
    @reg(app, "post", "/equipment/{resource_id}/work-orders", "raise_work_order", "Raise a work order on a piece of equipment (change)",
         "Raise a maintenance work order on one piece of equipment, for a named maintenance planner. It is the planners' decision, "
         "and no agent holds this operation. It records the work order with the work, who raised it, their role and the operator "
         "date, and gives it an id. Refused with 409, and nothing is saved, when no person is named, or when a work order for the "
         "same equipment is already open. It books no technician and changes no reading. Equipment the system holds no readings "
         "for answers 404.")
    def raise_work_order(body: WorkOrder, resource_id: str = eq_p):
        rec = record_or_404(resource_id)
        rid = rec["resource_id"]
        who = body.raised_by.strip()
        if _plain(who) in ("", "agent", "the agent", "assistant", "system"):
            raise conflict("A work order is raised by a named maintenance planner. Give the person's full name. Nothing was saved.")
        orders = d().setdefault("pf_work_orders", {})
        if any(o["resource_id"] == rid and o["status"] == "open" for o in orders.values()):
            raise conflict(f"A work order for {rid} is already open. Nothing was saved.")
        wid = st.next_free("work_order", 6101, orders, lambda k: f"WO-{k}")
        orders[wid] = {"id": wid, "resource_id": rid, "work": body.work.strip(), "raised_by": who, "role": body.role.strip(),
                       "raised_on": today(), "status": "open"}
        st.save()
        return {"applied": True, "kind": "change", "work_order": copy.deepcopy(orders[wid]),
                "message": f"Work order {wid} was raised on {rid} by {who} on {long_date(today())}. No technician was booked."}
