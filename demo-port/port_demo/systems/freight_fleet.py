"""Freight, part 4: the driver duty records with the drivers' logs, licences and medical certificates, the vehicle inspections
and defects, and the fleet rules FL-1 to FL-9 (Driver Hours and Vehicle Check), registered on the freight app by
freight.build.

A check reads one day of the fleet plan, every duty record of the date, with the records as they stood at 05:00 that day: a
log entry, a document, an inspection record or a defect that came later is not in it. For each driver the system works out
the driving in the 24 hours and in the 7 days up to 05:00, the unbroken rest before the planned start, each gap of 30 minutes
or more with no log entry (and the rest with the gap, where FL-3 turns on it), each licence and medical certificate against
the day by each record held; for each vehicle the inspection due date against the day by each record held and its open
defects; and the dangerous goods training and equipment against each load. The check is saved as a draft. On the day itself the
fleet manager's decision on a duty record, dispatch or stand down, is recorded on it, gated on the same check. Nothing here
swaps a vehicle or changes the plan.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_authority import FLEET_MANAGER as FLEET_MANAGER_ROLE
from ..seed_common import clock, long_date, minutes_between
from ..seed_freight_fleet import CHECK_CLOCK, FLEET_MANAGER, SAFETY_CATEGORIES
from ..seed_registry import driver_of, named, vehicle_of
from . import decisions as dc
from .freight_shared import h_mm, when
from .terminal_shared import DraftModel, clean_proposal, flat, join, plural

MARK = Literal["met", "safety point", "question", "recorded", "disagree", "rules silent"]
NOTHING = "for the fleet manager, nothing to act on"
SAFETY = "for the fleet manager, a safety point first"
QUERY = "for the fleet manager, a driver's log to query"
SETTLE = "for the fleet manager, a record to settle first"
PROPOSAL = Literal["for the fleet manager, nothing to act on", "for the fleet manager, a safety point first",
                   "for the fleet manager, a driver's log to query", "for the fleet manager, a record to settle first"]
LIMIT_24, LIMIT_7, REST, GAP = 10 * 60, 56 * 60, 11 * 60, 30
STOPS_A_DISPATCH = ("safety point not met", "record to settle", "rule silent")  # what a row counts as
NOT_DECIDED = "Nothing was dispatched or stood down."


class CheckRow(DraftModel):
    driver_or_vehicle: str = Field(..., min_length=1, description=(
        "The driver or the vehicle, with its id, for example DRV-602 Brisa Halden or VEH-707; for a load, the load and its "
        "shipment. Never a hyphen."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the hours, dates and times as the system gave them. Where nothing was "
        "found, say so in plain words, for example: no open defect."))
    rule: str = Field("-", description="The fleet rule, FL-1 to FL-9, or several separated by semicolons. A hyphen when there "
                                       "is none.")
    mark: MARK = Field(..., description="One of: met, safety point, question, recorded, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class DayCheck(DraftModel):
    rows: list[CheckRow] = Field(..., min_length=1, description=(
        "For each duty record: a row for the driver saying what is met, a row of its own for each finding about the driver "
        "(over the hours, a gap, a record that disagrees, a rule that is silent), a row for the vehicle saying what is met, a "
        "row of its own for each finding about the vehicle (out of inspection, each open defect), and a row for each dangerous "
        "goods load."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the fleet manager, a safety point first (a safety point whose rule is not met); for the "
        "fleet manager, a record to settle first (a row is disagree or rules silent); for the fleet manager, a driver's log to "
        "query (a gap); for the fleet manager, nothing to act on. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the fleet manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text. Left blank, it is agent.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class DutyDecision(dc.DecisionModel):
    decision: Literal["dispatch", "stand down"] = Field(..., description=(
        "dispatch: the driver and the vehicle go. stand down: they do not."))
    reasons: str = Field("", description="Why they are stood down. Needed to stand down; may be left empty for a dispatch.")
    answer_from_the_driver: str = Field("", description=(
        "What the driver says of a gap in the log, in the driver's words. Needed to dispatch a driver whose log has a gap "
        "(FL-4). Leave empty when the log has none."))
    gap_was: Literal["rest", "other duty", "driving"] | None = Field(None, description=(
        "What the gap was, by the driver's answer: rest, other duty or driving. Needed with the answer to dispatch; the hours "
        "and the rest are then worked out again with the gap counted so. Leave empty when the log has no gap."))
    draft_version: int | None = dc.version_field()
    note: str = dc.note_field()
    decided_by: str = dc.staff_field("fleet manager")


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def overlap(entries: list[dict], kind: str, a: datetime, b: datetime) -> int:
    total = 0
    for e in entries:
        if e["kind"] != kind:
            continue
        s, f = max(_dt(e["start"]), a), min(_dt(e["end"]), b)
        if f > s:
            total += int((f - s).total_seconds() // 60)
    return total


def span(a: str, b: str) -> str:
    return f"{long_date(a)} {clock(a)} to {clock(b)}" if a[:10] == b[:10] else f"{when(a)} to {when(b)}"


def row(subject, rule, standing, sentence, counts_as=None, **facts) -> dict:
    return {"item": subject, "rule": rule, "standing": standing, "sentence": sentence[:1].upper() + sentence[1:],
            "counts_as": counts_as,
            "source": "the duty record, the driver's log, the documents, the inspections and the defects", "facts": facts}


def register(app, ctx: Ctx) -> None:
    from .terminal import parse_day  # the same reading of a date as the terminal's

    st = ctx.store

    def d() -> dict:
        return st.data

    day_q = Query(None, description="The day of the check: 2026-11-30 or 30 Nov 2026. The word today, a date left empty or "
                                    "written -, reads the operator's date. A duty record id such as DTY-7401 reads that "
                                    "record's day.")
    parts_q = Query("whole", description="whole (the default) gives the working of each duty record as well as the "
                                         "measures; measures leaves out duty_records_worked_out and keeps every other part, "
                                         "so that a read of a busy day stays short.")

    def day_of(check_date: str | None) -> tuple[str, str]:
        raw = str(check_date or "").strip()
        if raw.lower() in ("", "today", ".", "-"):
            day = st.settings.port_today.isoformat()
            return day, f"The check read is the day of {long_date(day)}, the operator's date, as the records stood at 05:00."
        if raw.upper().startswith("DTY-"):
            x = d().get("fr_duty_records", {}).get(raw.upper())
            if x is None:
                raise not_found("duty record", raw.upper(), "The freight system holds no duty record with that id. Nothing "
                                                            "else was read and nothing was saved.")
            return x["date"], (f"Duty record {x['id']} is on the day of {long_date(x['date'])}: the check read is that whole "
                               "day, as the records stood at 05:00.")
        day = parse_day(raw)
        if day is None:
            raise HTTPException(404, f"No day of the fleet plan with id {raw}: the freight system cannot read it as a date. "
                                     "Write it as 2026-11-30 or 30 Nov 2026. Nothing was read and nothing was saved.")
        return day, f"The check read is the day of {long_date(day)}, as the records stood at 05:00."

    def duties_or_404(day: str) -> list[dict]:
        found = sorted((x for x in d().get("fr_duty_records", {}).values() if x["date"] == day), key=lambda x: x["id"])
        if not found:
            raise HTTPException(404, f"The freight system holds no duty record for {long_date(day)}. Nothing else was read "
                                     "and nothing was saved.")
        return found

    # ------------------------------------------------------------ one duty record
    def check_duty(x: dict, told: tuple | list = ()) -> dict:
        """One duty record against every fleet rule. told: entries the driver's answer gives for the gaps in the log."""
        day = x["date"]
        t = _dt(f"{day}T{CHECK_CLOCK}")
        start = x["planned_start"]
        drv = driver_of(d(), x["driver_id"]) or {}
        veh = vehicle_of(d(), x["vehicle_id"]) or {}
        who = f"{x['driver_id']} {drv.get('name', '')}".strip()
        log = d().get("fr_driver_logs", {}).get(f"LOG-{x['driver_id'][4:]}", {}).get("entries", [])
        seen = sorted([*(e for e in log if _dt(e["entered_at"]) <= t), *told], key=lambda e: e["start"])
        d24 = overlap(seen, "driving", t - timedelta(hours=24), t)
        d7 = overlap(seen, "driving", t - timedelta(days=7), t)

        # FL-3: the unbroken rest entries ending at the planned start
        chain = [e for e in seen if _dt(e["end"]) <= _dt(start)]
        rest_from = None
        for e in reversed(chain):
            if e["kind"] != "rest":
                break
            if rest_from is None and e["end"] != start:
                break
            if rest_from is not None and e["end"] != rest_from:
                break
            rest_from = e["start"]
        rest = minutes_between(rest_from, start) if rest_from else 0

        # FL-4: gaps of 30 minutes or more in the 7 days, up to the planned start
        holes, cursor = [], (t - timedelta(days=7)).isoformat(timespec="minutes")
        for e in seen:
            if e["end"] <= cursor:
                continue
            if e["start"] > cursor:
                holes.append({"from": cursor, "to": e["start"], "minutes": minutes_between(cursor, e["start"])})
            cursor = max(cursor, e["end"])
        if cursor < start:
            holes.append({"from": cursor, "to": start, "minutes": minutes_between(cursor, start)})
        gaps = [h for h in holes if h["minutes"] >= GAP]
        not_gaps = [h for h in holes if h["minutes"] < GAP]
        rest_with = None
        turning = None
        for g in gaps:
            if rest_from and g["to"] == rest_from:
                ext_from = g["from"]
                for e in reversed([e for e in seen if e["end"] <= ext_from]):
                    if e["kind"] != "rest" or e["end"] != ext_from:
                        break
                    ext_from = e["start"]
                rest_with = minutes_between(ext_from, start)
                if rest < REST <= rest_with:
                    turning = g

        rows, findings = [], []
        met = []
        # FL-1, FL-2
        if d24 <= LIMIT_24:
            met.append(f"{h_mm(d24)} in the 24 hours up to 05:00" + (", exactly on the 10 hours" if d24 == LIMIT_24 else "")
                       + " (FL-1)")
        else:
            findings.append(row(who, "FL-1", "safety point", f"{h_mm(d24)} in the 24 hours up to 05:00, {h_mm(d24 - LIMIT_24)} "
                                                             "over the 10 hours.", "safety point not met", minutes=d24))
        if d7 <= LIMIT_7:
            met.append(f"{h_mm(d7)} in the 7 days up to 05:00" + (", exactly on the 56 hours" if d7 == LIMIT_7 else "")
                       + " (FL-2)")
        else:
            findings.append(row(who, "FL-2", "safety point", f"{h_mm(d7)} in the 7 days up to 05:00, {h_mm(d7 - LIMIT_7)} over "
                                                             "the 56 hours.", "safety point not met", minutes=d7))
        # FL-3 and FL-4
        if rest >= REST:
            met.append(f"rest {h_mm(rest)} before the {clock(start)} start" + (", exactly on the 11 hours" if rest == REST
                                                                                 else "") + " (FL-3)")
        elif turning:
            findings.append(row(who, "FL-4; FL-3", "question",
                                f"A gap of {h_mm(turning['minutes'])}, {span(turning['from'], turning['to'])}, with no log "
                                f"entry. FL-3 turns on it: rest {h_mm(rest)} by the rest entries, {h_mm(rest_with)} with the "
                                "gap. A question for the driver, not a breach.", "question", gap=turning,
                                rest_minutes=rest, rest_with_the_gap_minutes=rest_with))
        else:
            findings.append(row(who, "FL-3", "safety point", f"Rest {h_mm(rest)} before the {clock(start)} start, "
                                                             f"{h_mm(REST - rest)} short of the 11 hours.",
                                "safety point not met", rest_minutes=rest))
        for g in gaps:
            if g is turning:
                continue
            findings.append(row(who, "FL-4", "question", f"A gap of {h_mm(g['minutes'])}, {span(g['from'], g['to'])}, with no "
                                                         "log entry. No rule turns on it. A question for the driver, not a "
                                                         "breach.", "question", gap=g))
        # FL-5 the licence
        docs = [z for z in d().get("fr_driver_documents", {}).values()
                if z.get("driver_id") == x["driver_id"] and z.get("on_file_from", "") <= day]
        lic = [z for z in docs if z.get("kind") == "heavy goods licence"]
        home = [z for z in lic if z.get("country") == "Meridia"]
        if home:
            answers = {z["id"]: z["expires_on"] >= day for z in home}
            if len(set(answers.values())) > 1:
                findings.append(row(who, "FL-5", "disagree", "; ".join(
                    f"by {z['record']}, the licence expires {when(z['expires_on'])}" for z in home)
                    + ". Each stands after its record; neither is chosen.", "record to settle"))
            elif all(answers.values()):
                met.append(f"Meridia heavy goods licence in date to {when(max(z['expires_on'] for z in home))} (FL-5)")
            else:
                findings.append(row(who, "FL-5", "safety point", f"The Meridia heavy goods licence expired "
                                                                 f"{when(max(z['expires_on'] for z in home))}.",
                                    "safety point not met"))
        elif lic:
            z = lic[0]
            findings.append(row(who, "FL-5", "rules silent",
                                f"A heavy goods licence issued by {z['issuer']}, in date to {when(z['expires_on'])}; no Meridia "
                                "licence is held. FL-5 names a Meridia heavy goods licence and holds nothing on a licence "
                                "issued by another country: the rules are silent.", "rule silent"))
        else:
            findings.append(row(who, "FL-5", "safety point", "No heavy goods licence is held.", "safety point not met"))
        # FL-6 the medical certificate
        med = [z for z in docs if z.get("kind") == "medical certificate"]
        answers = [(z, z["expires_on"] >= day) for z in med]
        if not med:
            findings.append(row(who, "FL-6", "safety point", "No medical certificate is held.", "safety point not met"))
        elif len({a for _, a in answers}) > 1:
            parts = []
            for z, ok in answers:
                dated = f" of {when(z['dated'])}" if z.get("dated") else ""
                parts.append(f"by {z['record']}{dated}, " + (f"in date to {when(z['expires_on'])}" if ok else
                                                            f"expired {when(z['expires_on'])}"))
            findings.append(row(who, "FL-6", "disagree", "; ".join(parts) + ". Each stands after its record; neither is "
                                                                             "chosen.", "record to settle"))
        elif answers[0][1]:
            met.append(f"medical certificate in date to {when(max(z['expires_on'] for z in med))} (FL-6)")
        else:
            findings.append(row(who, "FL-6", "safety point", f"The medical certificate expired "
                                                             f"{when(max(z['expires_on'] for z in med))}.",
                                "safety point not met"))
        own = [f["rule"] for f in findings]
        short = [f"{h['minutes']} minutes without an entry, {span(h['from'], h['to'])}," for h in not_gaps]
        met_rules = [m.rsplit("(", 1)[1].rstrip(")") for m in met] + (["FL-4"] if short else [])
        met_rules = sorted(set(met_rules), key=lambda r: int(r.split("-")[1]))
        rows.append(row(f"{x['id']} {who}", "; ".join(met_rules) or "FL-1; FL-2; FL-3; FL-5; FL-6", "met",
                        (("Met: " + "; ".join(met) + ".") if met else "No rule is met outright.")
                        + (f" In rows of their own: {join(own)}." if own else "")
                        + (f" {join(short)} under 30 minutes, is not a gap (FL-4)." if short else ""),
                        None, driving_24_hours_minutes=d24, driving_7_days_minutes=d7, rest_minutes=rest))
        rows += findings

        # the vehicle: FL-8 and FL-9
        vid = x["vehicle_id"]
        vrows, vmet = [], []
        ins = [z for z in d().get("fr_vehicle_inspections", {}).values()
               if z.get("vehicle_id") == vid and z.get("on_file_from", "") <= day]
        if not ins:
            vrows.append(row(vid, "FL-8", "safety point", "No inspection record is held.", "safety point not met"))
        else:
            states = [(z, z["next_due"] >= day) for z in ins]
            if len({s for _, s in states}) > 1:
                parts = []
                for z, ok in states:
                    past = (date.fromisoformat(day) - date.fromisoformat(z["next_due"])).days
                    parts.append(f"by {z['record']}, due {when(z['next_due'])}, "
                                 + ("in date" if ok else f"{plural(past, 'day')} past on {when(day)}"))
                vrows.append(row(vid, "FL-8", "disagree", "; ".join(parts) + ". Each stands after its record; neither is chosen.",
                                 "record to settle"))
            elif states[0][1]:
                due = min(z["next_due"] for z in ins)
                vmet.append(f"inspection due {when(due)}" + (", the day of the check, in date" if due == day else ", in date")
                            + " (FL-8)")
            else:
                due = max(z["next_due"] for z in ins)
                past = (date.fromisoformat(day) - date.fromisoformat(due)).days
                vrows.append(row(vid, "FL-8", "safety point", f"{vid} out of inspection: due {when(due)}, "
                                                              f"{plural(past, 'day')} past.", "safety point not met"))
        defects = [z for z in d().get("fr_vehicle_defects", {}).values()
                   if z.get("vehicle_id") == vid and _dt(z["reported_at"]) <= t
                   and (not z.get("closed_at") or _dt(z["closed_at"]) > t)]
        if not defects:
            vmet.append("no open defect (FL-9)")
        for z in defects:
            safety = flat(z.get("category")) in SAFETY_CATEGORIES
            vrows.append(row(vid, "FL-9", "safety point" if safety else "recorded",
                             f"Open defect \"{z['description']}\", category {z['category']}, reported by "
                             f"{named(d(), z['reported_by'])} on {when(z['reported_at'])}: "
                             + ("a safety category." if safety else "not a safety category."),
                             "safety point not met" if safety else None, defect_id=z["id"]))
        vmet_rules = [m.rsplit("(", 1)[1].rstrip(")") for m in vmet]
        rows.append(row(vid, "; ".join(vmet_rules) or "FL-8; FL-9", "met" if vmet else "recorded",
                        ("Met: " + "; ".join(vmet) + "." if vmet else f"{vid}: no rule is met outright.")
                        + (f" In rows of their own: {join(r['rule'] for r in vrows)}." if vrows else ""), None))
        rows += vrows

        # FL-7 a dangerous goods load
        klass = (x.get("load") or {}).get("dangerous_goods_class")
        table = d().get("tm_class_table", {})
        if klass and klass in table:
            trained, equipped = bool(drv.get("dangerous_goods_trained")), bool(veh.get("dangerous_goods_equipped"))
            ok = trained and equipped
            rows.append(row(f"load {x.get('shipment_id') or x['id']}", "FL-7", "safety point",
                            f"Class {klass} {table[klass].get('covers')}: {x['driver_id']} "
                            f"{'trained' if trained else 'not trained'} for dangerous goods, {vid} "
                            f"{'equipped' if equipped else 'not equipped'}; FL-7 {'met' if ok else 'not met'}.",
                            "safety point met" if ok else "safety point not met", dg_class=klass))
        elif klass:
            rows.append(row(f"load {x.get('shipment_id') or x['id']}", "FL-7", "rules silent",
                            f"Class {klass} is not a class of the class table: the rules hold nothing for it.", "rule silent"))
        return {"duty": x, "driver": drv, "vehicle": veh, "driving_24_hours_minutes": d24,
                "driving_24_hours_written_out": h_mm(d24), "driving_7_days_minutes": d7, "driving_7_days_written_out": h_mm(d7),
                "rest_before_the_start_minutes": rest, "rest_before_the_start_written_out": h_mm(rest),
                "rest_with_the_gap_minutes": rest_with, "gaps": gaps, "periods_under_30_minutes": not_gaps,
                "log_entries_up_to_05_00": [e for e in seen if _dt(e["start"]) < t], "documents": docs, "inspections": ins,
                "open_defects": defects, "rows": rows}

    def day_case(day: str, sentence: str) -> dict:
        duties = duties_or_404(day)
        checks = [check_duty(x) for x in duties]
        rows = [r for c in checks for r in c["rows"]]
        for i, r in enumerate(rows, start=1):
            r["number"] = i
        counted = {"safety points not met": sum(1 for r in rows if r["counts_as"] == "safety point not met"),
                   "questions": sum(1 for r in rows if r["counts_as"] == "question"),
                   "records to settle": sum(1 for r in rows if r["counts_as"] == "record to settle"),
                   "rules silent": sum(1 for r in rows if r["counts_as"] == "rule silent")}
        words_ = [("safety point not met", "safety points not met"), ("question", "questions"),
                  ("record to settle", "records to settle"), ("rule silent", "rules silent")]
        parts = [plural(counted[many], one, many) for one, many in words_ if counted[many]]
        drivers = len({c["duty"]["driver_id"] for c in checks})
        vehicles = len({c["duty"]["vehicle_id"] for c in checks})
        across = f"across {plural(drivers, 'driver')} and {plural(vehicles, 'vehicle')}"
        counts_sentence = (f"{', '.join(parts)} {across}." if parts else f"Nothing found {across}.")
        proposal = (SAFETY if counted["safety points not met"] else
                    SETTLE if counted["records to settle"] or counted["rules silent"] else
                    QUERY if counted["questions"] else NOTHING)
        if parts:
            counts_sentence = counts_sentence[0].upper() + counts_sentence[1:]
        return {"day": day, "checks": checks, "rows": rows, "counted": counted, "counts_sentence": counts_sentence,
                "proposal": proposal, "sentence": sentence}

    def drafts_of(day: str) -> list:
        return d().get("fr_fleet_check_drafts", {}).get(day, {}).get("check_drafts", [])

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/fleet-rules", "get_fleet_rules", "Get the fleet rules FL-1 to FL-9",
         "Read the fleet rules FL-1 to FL-9, each with its id and text, the limits (10 hours of driving in the 24 hours up to "
         "05:00 and 56 hours in the 7 days, exactly on the limit meets it; at least 11 hours of rest before the planned start, "
         "exactly 11 hours meets it; a gap is 30 minutes or more with no log entry, a shorter period is not a gap; a licence, a "
         "certificate or an inspection due on the day is in date) and the safety categories of a defect (brakes, tyres, "
         "steering, lights). It reads only.")
    def get_fleet_rules():
        return listing(list(d().get("fr_fleet_rules", {}).values()), safety_categories=SAFETY_CATEGORIES,
                       check_reads_the_records_as_they_stood_at=CHECK_CLOCK)

    @reg(app, "get", "/duty-records", "list_duty_records", "List the driver duty records",
         "List the driver duty records as held: id, date, driver_id, vehicle_id, planned_start, shipment_id, the load with any "
         "dangerous goods class and, once the fleet manager has decided, the decision. Filters, all optional: a day "
         "(2026-11-30, 30 Nov 2026 or the word today), a driver id and a "
         "vehicle id. A search that finds nothing answers 200 with an empty list and a sentence. It works nothing out and "
         "changes nothing.")
    def list_duty_records(day: str | None = Query(None, description="A day: 2026-11-30, 30 Nov 2026 or today."),
                          driver: str | None = Query(None, description="A driver id, for example DRV-602."),
                          vehicle: str | None = Query(None, description="A vehicle id, for example VEH-707.")):
        want = None
        if day:
            want = st.settings.port_today.isoformat() if day.strip().lower() in ("today", "-") else parse_day(day)
        items = [x for x in sorted(d().get("fr_duty_records", {}).values(), key=lambda x: x["id"])
                 if (not day or x["date"] == want) and (not driver or x["driver_id"] == driver.strip().upper())
                 and (not vehicle or x["vehicle_id"] == vehicle.strip().upper())]
        what = "; ".join(f"{k} {v}" for k, v in (("day", day), ("driver", driver), ("vehicle", vehicle)) if v) or "everything"
        return listing(items, sentence=(f"Looked for: {what}. Found {plural(len(items), 'duty record')}." if items else
                                        f"Looked for: {what}. The freight system holds no duty record that matches."))

    @reg(app, "get", "/duty-records/{duty_id}", "get_duty_record", "Get one driver duty record as held",
         "Read one duty record as held: date, driver_id, vehicle_id, planned_start, shipment_id, the load and, once the fleet "
         "manager has decided, the decision. Under "
         "added_by_the_operator: the driver and the vehicle from the register. Nothing is checked here: the day check does "
         "that, and reads the whole day of the record. An id the freight system does not hold answers 404 with the id written "
         "out.")
    def get_duty_record(duty_id: str = Path(..., description="The duty record, by id, for example DTY-7401.")):
        x = d().get("fr_duty_records", {}).get(duty_id.strip().upper())
        if x is None:
            raise not_found("duty record", duty_id.strip().upper(), "The freight system holds no duty record with that id.")
        return {**x, "added_by_the_operator": {"driver": driver_of(d(), x["driver_id"]),
                                               "vehicle": vehicle_of(d(), x["vehicle_id"])}}

    @reg(app, "get", "/driver-checks", "get_driver_and_vehicle_check",
         "Get one day's driver hours and vehicle check with every fleet rule worked out",
         "Read one day of the fleet plan whole, in one call, by its date (2026-11-30 or 30 Nov 2026; the word today, a date left "
         "empty or written -, reads the operator's date; a duty record id such as DTY-7401 reads that record's day), with the "
         "records as they stood at 05:00 that day. day_read_sentence names the day read. For each duty record of the date: the "
         "duty record with the driver from the register (employer, dangerous goods trained) and the vehicle (dangerous goods "
         "equipped), the planned start and the load; the driver's log entries up to 05:00; the driving in the 24 hours and in "
         "the 7 days up to 05:00, in minutes and written out (8 h 00); the rest before the planned start, the unbroken rest "
         "entries ending at it; each gap of 30 minutes or more with no log entry, with its times, and the rest with the gap "
         "where FL-3 turns on it; each period under 30 minutes, which is not a gap; the licences and medical certificates by "
         "each record held; the inspection records by each record held; the open defects with category, reporter and time. "
         "Then rule_measures, numbered: for each duty record a row for the driver saying what is met, a row of its own for each "
         "finding about the driver, a row for the vehicle saying what is met, a row of its own for each finding about the "
         "vehicle, and a row for each dangerous goods load (marked safety point, met or not). Each row has an item (the driver "
         "or vehicle), the rule, a standing in the words of the marks (met, safety point, question, recorded, disagree, rules "
         "silent), a sentence and counts_as (safety point not met, safety point met, question, record to settle, rule silent). "
         "Exactly 10 hours, exactly 56 hours, exactly 11 hours of rest and an inspection due on the day all meet their rules. "
         "counts and counts_sentence give the findings across the drivers and vehicles; proposal_the_rules_give follows. Saved "
         "checks are not part of this read: drafts_on_file counts them. It takes no driver off duty and changes nothing. A day "
         "with no duty record answers 404 with the date written out; a duty record id not held answers 404 with the id. "
         "With parts=measures the working of each duty record is left out and every other part is given as it is.")
    def get_driver_and_vehicle_check(check_date: str | None = day_q, parts: Literal["whole", "measures"] = parts_q):
        day, sentence = day_of(check_date)
        m = day_case(day, sentence)
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        whole = {"id": f"fleet day {day}", "date": day, "duty_records": [c["duty"] for c in m["checks"]],
                "drafts_on_file": {"driver_and_vehicle_checks": len(drafts_of(day))},
                "added_by_the_operator": {
                    "day_read_sentence": m["sentence"],
                    "date_written_out": long_date(day),
                    "records_as_they_stood_at": f"{long_date(day)} {CHECK_CLOCK}",
                    "duty_records_worked_out": [{k: v for k, v in c.items() if k != "rows"} for c in m["checks"]],
                    "rule_measures": m["rows"],
                    "counts": m["counted"],
                    "counts_sentence": m["counts_sentence"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The rules hold something for every row of this day.",
                    "proposal_the_rules_give": m["proposal"],
                    "note": f"This read takes no driver off duty, swaps no vehicle and changes no plan. "
                            f"{FLEET_MANAGER[0].upper()}{FLEET_MANAGER[1:]} decides who drives and which vehicle runs.",
                }}
        if parts == "measures":
            whole["added_by_the_operator"].pop("duty_records_worked_out")
        return whole

    @reg(app, "get", "/driver-checks/saved", "list_driver_and_vehicle_checks",
         "List the driver hours and vehicle checks saved on a day",
         "Read every check saved on one day of the fleet plan (the date as for the check read; today or empty reads the "
         "operator's date), oldest first, each with its version number, who wrote it and when, its rows, its proposal and its "
         "summary. With none saved the list is empty and a sentence says so. A day with no duty record answers 404 with the "
         "date written out.")
    def list_driver_and_vehicle_checks(check_date: str | None = day_q):
        day, _ = day_of(check_date)
        duties_or_404(day)
        items = drafts_of(day)
        return listing(items, date=day, sentence=(f"{plural(len(items), 'check')} saved on {long_date(day)}." if items else
                                                  f"No check is saved on {long_date(day)}."))

    @reg(app, "post", "/driver-checks", "save_driver_and_vehicle_check",
         "Save a driver hours and vehicle check for the fleet manager (draft)",
         "Save the check of one day (the date as for the check read; today or empty reads the operator's date; a duty record id "
         "reads its day): for each duty record a row for the driver, a row for each finding about the driver, a row for the "
         "vehicle, a row for each finding about the vehicle and a row for each dangerous goods load, each with the driver or "
         "vehicle, what the records show, the rule and a mark (met, safety point, question, recorded, disagree, rules silent), "
         "then the proposal (for the fleet manager, nothing to act on; a safety point first; a driver's log to query; a record "
         "to settle first) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
         "earlier versions kept. It takes no driver off duty, swaps no vehicle and changes no plan. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above or no row is sent. A day with no duty record "
         "answers 404 and nothing is saved.")
    def save_driver_and_vehicle_check(body: DayCheck, check_date: str | None = day_q):
        day, _ = day_of(check_date)
        duties_or_404(day)
        holder = d().setdefault("fr_fleet_check_drafts", {}).setdefault(day, {"date": day})
        v = st.add_draft(holder, "check_drafts", {"date": day, "rows": [r.model_dump() for r in body.rows],
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "date": day, "draft": v,
                "message": f"Check version {v['version']} is saved on {long_date(day)}. No driver was taken off duty and "
                           "nothing was changed."}

    @reg(app, "post", "/duty-records/{duty_id}/decision", "decide_duty_record",
         "Dispatch a driver and vehicle or stand them down (change)",
         "Record the fleet manager's decision on one duty record of the operator's date: dispatch, or stand down with reasons. This "
         "is a change made in the name of the fleet manager. It rests on the day's saved driver hours and vehicle check, the latest "
         "or the version named, whose proposal must be the one the rules give at that moment. It keeps the decision on the duty "
         "record with who decided, the day and the draft version. It swaps no vehicle and changes no plan. Answers 404 when the duty "
         "record or the member of staff is not held. Refused with 409 when the person is not the fleet manager (DA-1); when the "
         "duty record is already decided (DA-2); when its day is not the operator's date; when no check is saved on the day, none "
         "has the version named or the rules give another proposal (DA-3); when a gap is answered for and the log has none; and, for "
         "a dispatch, when that driver, vehicle or load has a safety point not met, a record to settle or a rule that is silent "
         "(FL-1 to FL-9), each named, also with the gap counted as the driver's answer gives it. A recorded defect outside the "
         "safety categories does not stop a dispatch. Refused with 422 when a driver with a gap in the log is dispatched without "
         "answer_from_the_driver and gap_was (FL-4), when a stand down has no reasons, or when a field is missing, blank, unknown or "
         "not one of its words. After a refusal nothing is changed.")
    def decide_duty_record(body: DutyDecision, duty_id: str = Path(..., description="The duty record, by id, for example "
                                                                                    "DTY-7401.")):
        with st.lock:
            x = d().get("fr_duty_records", {}).get(duty_id.strip().upper())
            if x is None:
                raise not_found("duty record", duty_id.strip().upper(), f"The freight system holds no duty record with that id. "
                                                                        f"{NOT_DECIDED}")
            person = dc.holder(d(), body.decided_by, FLEET_MANAGER_ROLE, NOT_DECIDED)
            dc.once(x["id"], x.get("decision"), "decided", NOT_DECIDED)
            today = st.settings.port_today.isoformat()
            if x["date"] != today:
                raise dc.refused(f"{x['id']} is on the day of {long_date(x['date'])} and the operator's date is "
                                 f"{long_date(today)}: a duty record is decided on its own day.", NOT_DECIDED)
            draft = dc.standing_draft(long_date(today), drafts_of(today), body.draft_version, day_case(today, "")["proposal"],
                                      "driver hours and vehicle check", NOT_DECIDED)
            check = check_duty(x)
            gaps = check["gaps"]
            if (body.answer_from_the_driver or body.gap_was) and not gaps:
                raise dc.refused(f"The log of {x['driver_id']} has no gap of 30 minutes or more (FL-4), so there is no answer to "
                                 "record.", NOT_DECIDED)

            def stop_at(rows: list[dict], first: str) -> None:
                stops = [f"{r['item']}: {r['sentence']} ({r['rule']})" for r in rows if r["counts_as"] in STOPS_A_DISPATCH]
                if stops:
                    raise dc.refused(f"{x['id']} cannot be dispatched{first}. {' '.join(stops)}", NOT_DECIDED)

            if body.decision == "dispatch":
                stop_at(check["rows"], "")
                if gaps:
                    where = join([f"{h_mm(g['minutes'])}, {span(g['from'], g['to'])}" for g in gaps])
                    ask = f"The log of {x['driver_id']} has a gap of {where}, a question for the driver (FL-4)."
                    dc.needed(body.answer_from_the_driver, f"{ask} answer_from_the_driver is needed to dispatch.", NOT_DECIDED)
                    dc.needed(body.gap_was, f"{ask} gap_was is needed to dispatch: rest, other duty or driving, by the driver's "
                                            "answer.", NOT_DECIDED)
                    told = [{"kind": body.gap_was, "start": g["from"], "end": g["to"]} for g in gaps]
                    stop_at(check_duty(x, told)["rows"], f" with the gap of {where} counted as {body.gap_was}, by the driver's "
                                                         "answer")
            else:
                dc.needed(body.reasons, f"Reasons are needed to stand {x['driver_id']} and {x['vehicle_id']} down.", NOT_DECIDED)
            x["decision"] = dc.signed(person, "decided", today, decision=body.decision, draft_version=draft["version"],
                                      reasons=body.reasons, answer_from_the_driver=body.answer_from_the_driver,
                                      gap_was=body.gap_was, note=body.note)
            st.save()
            return {"applied": True, "kind": "change", "duty_id": x["id"], "decision": x["decision"],
                    "message": f"{named(d(), x['driver_id'])} and {x['vehicle_id']} are recorded as "
                               f"{'dispatched' if body.decision == 'dispatch' else 'stood down'} on {x['id']} by "
                               f"{dc.person_text(person)}. No vehicle was swapped and no plan was changed."}
