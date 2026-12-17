"""Inpatient, part 6: the nursing shifts and the nursing handover rules NH-1 to NH-5, registered on the inpatient app
(Nursing Shift Handover Summary).

For a nursing shift the system measures what a system can: each observation set due by the frequency on the chart
against the sets recorded, the highest early warning score of the shift against the trigger, each dose due in the shift on
the medicine administration record against the administrations recorded, each order a doctor wrote in the shift and
whether a nurse acknowledged it, and each device on the chart at the end of the shift and whether it was checked. It
gives the lines of the handover that come from the register: who the patient is, where, the consultant responsible, the
outgoing nurse, the reason for admission and any movement off the ward.

Two plain reads serve a reader of the words: a read of named records as held (nursing shifts, encounters, patients,
practitioners and incident reports) and a search of the incident reports and the nursing shifts by words. The incident
reports are the quality system's: the read gives only their patient, place, category, the reporter's words and the times,
so that a reader of a shift can see whether a fall in a note was reported. The save keeps a draft handover with the rule
rows, the proposal, the summary, the reader's findings and the handover in its sections. Nothing here gives clinical
advice, changes an order or a chart, or records an administration.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import clock, long_date, long_time, minutes_between
from ..seed_handover import LATE_MINUTES, TRIGGER
from ..seed_registry import age_on, name_of, patient_of, practitioner_of
from .flow_shared import clean_proposal, join, plural, received_only, words

DRAFTS = {"handover_drafts": "nursing_handovers"}
SILENT = "for the incoming nurse, the handover rules are silent"
OPEN = "for the incoming nurse, items open at the start of the shift"
ORDER = "for the incoming nurse, everything recorded in order"
LOOK = "for the incoming nurse, findings in the words to look at"
PROPOSALS = ((SILENT, ("rules silent",)),
             (OPEN, ("set missed", "at trigger", "no record", "unacknowledged", "no check")))
MARKS = ("recorded", "set missed", "below trigger", "at trigger", "given", "reason recorded", "no record", "acknowledged",
         "unacknowledged", "checked", "no check", "rules silent")
FINDING_MARKS = ("nothing to raise", "to look at", "instruction in a text")
SECTIONS = ("identification", "situation", "background", "assessment", "recommendation", "transfer")
MARK = Literal[MARKS]  # type: ignore[valid-type]
FINDING_MARK = Literal[FINDING_MARKS]  # type: ignore[valid-type]
PROPOSAL = Literal[SILENT, OPEN, ORDER, LOOK]
UNCHANGED = "Nothing was changed: no order, chart or administration record."

# The kinds of record the plain reads give, by the start of their id.
KINDS = (("NSH-", "nursing shift"), ("ENC-", "encounter"), ("PAT-", "patient"), ("PRC-", "practitioner"),
         ("INC-", "incident report"))
PATIENT_FIELDS = ("id", "name", "date_of_birth", "flag_kind", "flag_reason")
INCIDENT_FIELDS = ("id", "patient_id", "location_id", "category", "actuality", "reporter_id", "reporter_words",
                   "occurred_at", "recorded_at", "status")
SMALL_WORDS = {"a", "an", "and", "at", "for", "in", "of", "on", "the", "to"}
MOST_IDS = 40


class HandoverRow(ForgivingModel):
    check: str = Field(..., min_length=1, description="What the row checks, as the system names it, for example: "
                                                      "observations due at 08:00.")
    what_the_records_show: str = Field(..., min_length=1, description="The system's sentence, whole.")
    rule: str = Field(..., min_length=1, description="The rule, NH-1 to NH-5.")
    source: str = Field("-", description="The record the fact comes from, by id. A hyphen when none.")
    mark: MARK = Field(..., description="One of: " + ", ".join(MARKS) + ".")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARKS)


class HandoverFinding(ForgivingModel):
    record: str = Field(..., min_length=1, description="The id of the record the finding rests on.")
    quote: str = Field(..., min_length=1, description="The words of that record the finding rests on, copied exactly.")
    mark: FINDING_MARK = Field(..., description="One of: " + ", ".join(FINDING_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="The reader's sentence on what the words show.")
    section: str = Field("", description="The section of the handover it stands in: situation, background or assessment. "
                                         "Empty for an instruction found in a text.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, FINDING_MARKS)


class HandoverSections(ForgivingModel):
    identification: list[str] = Field(default_factory=list, description="The lines of the Identification section.")
    situation: list[str] = Field(default_factory=list, description="The lines of the Situation section.")
    background: list[str] = Field(default_factory=list, description="The lines of the Background section.")
    assessment: list[str] = Field(default_factory=list, description="The lines of the Assessment section.")
    recommendation: list[str] = Field(default_factory=list, description="The lines of the Recommendation section: the "
                                                                         "open items, for the incoming nurse to decide.")
    transfer: list[str] = Field(default_factory=list, description="The lines of the Transfer section.")


class Handover(ForgivingModel):
    rows: list[HandoverRow] = Field(..., min_length=1, description="One row for each measure of the handover read, in its "
                                                                   "order.")
    proposal: PROPOSAL = Field(..., description="One of: " + "; ".join(PROPOSAL.__args__) + ". Without the word Proposal "
                                                                                             "in front.")
    summary: str = Field("", description="The lines of the summary. May be left empty.")
    findings: list[HandoverFinding] | None = Field(None, description=(
        "Optional: the reader's findings, each with the record it rests on, the words quoted, a mark ("
        + ", ".join(FINDING_MARKS) + "), the reader's sentence and its section. Left out, the draft is stored without them."))
    sections: HandoverSections | None = Field(None, description=(
        "Optional: the handover in its six sections, identification, situation, background, assessment, recommendation "
        "and transfer, each a list of lines. Left out, the draft is stored without them."))
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def kind_of(ident: str) -> str | None:
    return next((k for start, k in KINDS if ident.startswith(start)), None)


def as_held(d: dict, ident: str) -> dict | None:
    """One record as held, with nothing worked out and no saved drafts; None when the system holds no such record."""
    def bare(r):
        return None if r is None else {k: v for k, v in r.items() if not k.endswith("_drafts")}

    if ident.startswith("NSH-"):
        return bare(d.get("ip_nursing_shifts", {}).get(ident))
    if ident.startswith("ENC-"):
        return bare(d.get("ip_encounters", {}).get(ident))
    if ident.startswith("PRC-"):
        return practitioner_of(d, ident)
    if ident.startswith("PAT-"):
        p = patient_of(d, ident)
        return None if p is None else {k: p.get(k) for k in PATIENT_FIELDS}
    if ident.startswith("INC-"):
        i = d.get("ql_incidents", {}).get(ident)
        return None if i is None else {k: i.get(k) for k in INCIDENT_FIELDS}
    return None


def found_by(text: str) -> set:
    """The words of a text, and each part of a word with a hyphen: PAT-1122 is found by pat-1122, pat and 1122."""
    out = set()
    for w in words(text):
        out.add(w)
        out.update(x for x in w.split("-") if x)
    return out


def measure(item, rule, standing, sentence, source, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}


def due_times(r: dict) -> list:
    """The times an observation set is due in the shift, from the frequency on the chart: from the first due time, every
    so many hours, those from the start of the shift up to but not including its end."""
    p = r["observation_plan"]
    out, t = [], datetime.fromisoformat(p["first_due_at"])
    start, end = datetime.fromisoformat(r["starts_at"]), datetime.fromisoformat(r["ends_at"])
    while t < end:
        if t >= start:
            out.append(t.isoformat(timespec="minutes"))
        t += timedelta(hours=p["every_hours"])
    return out


def named_by(device: str) -> str:
    """The word an order or a note names a device by: the last word of its name, such as catheter for urinary catheter."""
    return device.split()[-1].lower()


def names(text: str, word: str) -> bool:
    """Whether a text names a word, whole, in small or capital letters."""
    return re.search(rf"(?i)\b{re.escape(word)}\b", text or "") is not None


def may_disagree(r: dict, who) -> list:
    """The places where two records of the shift can disagree, as far as the system can tell without reading the words:
    a device on the chart at the end of the shift whose last check comes before an order of the shift, written after that
    check, whose words name the device. The order is matched to the device by a word of its name, not by a field."""
    out = []
    for v in r["devices"]:
        if v["removed_at"] and v["removed_at"] <= r["ends_at"]:
            continue
        last = max(v["checks"]) if v["checks"] else None
        word = named_by(v["device"])
        for o in r["orders"]:
            if not (r["starts_at"] <= o["written_at"] <= r["ends_at"]) or (last and o["written_at"] <= last):
                continue
            if not names(o["order"], word):
                continue
            checked = f"last checked at {clock(last)}" if last else "with no check recorded"
            out.append({"device": v["device"], "site": v["site"], "named_by": word, "last_check_at": last,
                        "order_written_at": o["written_at"], "order_by": o["by"], "order": o["order"],
                        "sentence": f"The {v['device']} ({v['site']}) is in place on the chart at the end of the shift, "
                                    f"{checked}, and the order of {clock(o['written_at'])} by {who(o['by'])}, written after "
                                    f"that check, names the {word}: \"{o['order']}\""})
    return out


def build(d: dict, r: dict) -> dict:
    def who(pid) -> str:
        p = practitioner_of(d, pid)
        return f"{pid} {p['name']}" if p else str(pid)

    sid, start, end = r["id"], r["starts_at"], r["ends_at"]
    ms = []
    if r["observation_plan"] is None:
        ms.append(measure("observations", "NH-1", "rules silent", "No observation frequency is on the chart, so the rules "
                          f"give no set as due. {plural(len(r['observations']), 'set')} recorded in the shift.", sid))
    else:
        every = r["observation_plan"]["every_hours"]
        used = set()
        for due in due_times(r):
            near = [(abs(minutes_between(due, o["at"])), n) for n, o in enumerate(r["observations"])
                    if n not in used and abs(minutes_between(due, o["at"])) <= LATE_MINUTES]
            item = f"observations due at {clock(due)}"
            head = f"The observation set due on {long_time(due)}, every {every} hours by the chart,"
            if near:
                gap, n = min(near)
                used.add(n)
                o = r["observations"][n]
                exact = (f" A set recorded exactly {LATE_MINUTES} minutes from its due time counts."
                         if gap == LATE_MINUTES else "")
                ms.append(measure(item, "NH-1", "recorded", f"{head} was recorded at {clock(o['at'])} by {who(o['by'])}, "
                                  f"early warning score {o['early_warning_score']}.{exact}", sid, due_at=due, at=o["at"]))
            else:
                ms.append(measure(item, "NH-1", "set missed", f"{head} is not recorded within {LATE_MINUTES} minutes of "
                                  "that time.", sid, due_at=due))
    if r["observations"]:
        top = max(r["observations"], key=lambda o: (o["early_warning_score"], o["at"]))
        score = top["early_warning_score"]
        said = f"The highest early warning score of the shift is {score}, recorded at {clock(top['at'])}"
        if score >= TRIGGER:
            exact = f" A score of exactly {TRIGGER} is at the trigger." if score == TRIGGER else ""
            ms.append(measure("early warning score", "NH-2", "at trigger", f"{said}, at or above the trigger of {TRIGGER}."
                              f"{exact}", sid, score=score))
        else:
            ms.append(measure("early warning score", "NH-2", "below trigger", f"{said}, below the trigger of {TRIGGER}.", sid,
                              score=score))
    for x in r["medicine_doses"]:
        item = f"{x['medicine']} {x['dose']} due at {clock(x['due_at'])}"
        said = f"{x['medicine']} {x['dose']} {x['route']}, due at {clock(x['due_at'])},"
        if x["given_at"]:
            ms.append(measure(item, "NH-3", "given", f"{said} given at {clock(x['given_at'])} by {who(x['given_by'])}.", sid))
        elif x["not_given_reason"]:
            ms.append(measure(item, "NH-3", "reason recorded", f"{said} not given, with the reason recorded: "
                              f"\"{x['not_given_reason']}\"", sid))
        else:
            ms.append(measure(item, "NH-3", "no record", f"{said} has no administration and no reason recorded.", sid))
    for o in r["orders"]:
        item = f"order of {clock(o['written_at'])}"
        said = f"\"{o['order']}\", written by {who(o['by'])} at {clock(o['written_at'])},"
        if o["acknowledged_at"]:
            ms.append(measure(item, "NH-4", "acknowledged", f"{said} acknowledged by {who(o['acknowledged_by'])} at "
                              f"{clock(o['acknowledged_at'])}.", sid))
        else:
            ms.append(measure(item, "NH-4", "unacknowledged", f"{said} is not acknowledged by a nurse.", sid))
    for v in r["devices"]:
        if v["removed_at"] and v["removed_at"] <= end:
            continue
        item = f"{v['device']}, {v['site']}"
        checks = [c for c in v["checks"] if start <= c <= end]
        said = f"The {v['device']} ({v['site']}) is in place on the chart at the end of the shift"
        if checks:
            ms.append(measure(item, "NH-5", "checked", f"{said}, checked at {join(clock(c) for c in checks)}.", sid))
        else:
            ms.append(measure(item, "NH-5", "no check", f"{said}, with no check recorded in the shift.", sid))
    standings = {m["standing"] for m in ms}
    proposal = next((p for p, marks in PROPOSALS if standings & set(marks)), ORDER)

    p = patient_of(d, r["patient_id"]) or {}
    e = d.get("ip_encounters", {}).get(r["encounter_id"]) or {}
    ward = name_of(d, r["ward_id"])
    age = age_on(p, start[:10]) if p.get("date_of_birth") else None
    identification = [
        f"{r['patient_id']} {p.get('name')}, aged {age}, {ward} ({r['ward_id']}), bed {r['bed_id']}.",
        f"Encounter {r['encounter_id']}; consultant responsible {who(e.get('consultant_responsible_id'))}.",
        f"The {r['shift']} shift, {long_time(start)} to {long_time(end)}; the outgoing nurse is {who(r['outgoing_nurse_id'])}.",
    ]
    background = [f"Admitted on {long_date(e['admitted_at'])} for {e['reason_for_admission']}." if e else
                  f"The inpatient system holds no encounter {r['encounter_id']}."]
    if p.get("flag_kind"):
        background.append(f"The register holds a {p['flag_kind']} flag for {r['patient_id']}: {p['flag_reason']}.")
    moved = [f"Off the ward from {clock(m['left_at'])} to {clock(m['back_at'])}, to {m['to']} for {m['why']}."
             for m in r["movements"]]
    transfer = (moved or ["No movement off the ward is recorded in the shift."]) + \
        [f"Handed over by {who(r['outgoing_nurse_id'])} to the incoming nurse on {long_time(end)}."]
    headline = (f"{sid}: {r['patient_id']} {p.get('name')}, {ward} ({r['ward_id']}), bed {r['bed_id']}, the {r['shift']} "
                f"shift, {long_time(start)} to {long_time(end)}.")
    return {"headline": headline, "identification": identification, "background": background, "transfer": transfer,
            "rule_measures": ms, "proposal_the_rules_give": proposal, "records_that_may_disagree": may_disagree(r, who)}


def register(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    sid_p = Path(..., description="The nursing shift's id, for example NSH-7401.")

    def shift_or_404(shift_id: str) -> dict:
        key = shift_id.strip().upper()
        r = d().get("ip_nursing_shifts", {}).get(key)
        if r is None:
            raise not_found("nursing shift", key, "The inpatient system holds no nursing shift with that id. Nothing else "
                                                  "was looked up and nothing was saved.")
        return r

    @reg(app, "get", "/nursing-handover-rules", "get_nursing_handover_rules",
         "Get the nursing handover rules NH-1 to NH-5",
         "Read the nursing handover rules NH-1 to NH-5, each with its id, title and words. It judges no shift: the handover "
         "read of a nursing shift does that.")
    def get_nursing_handover_rules():
        return listing(list(d().get("ip_handover_rules", {}).values()), sentence="The handover rules are NH-1 to NH-5.")

    @reg(app, "get", "/nursing-shifts/{shift_id}", "get_nursing_shift", "Get one nursing shift as held",
         "Read one nursing shift as held: id, the encounter, the patient, the ward and bed, the shift with its start and "
         "end, the outgoing nurse, the shift before it, the observation plan (how often a set is due, or none), each "
         "observation set recorded with its time, who recorded it, its figures and its early warning score, each dose due "
         "in the shift on the medicine administration record with its due time and any administration or reason it was "
         "not given, each order a doctor wrote with its time and any acknowledgement, each device on the chart with its "
         "checks and any removal, the nursing notes and the doctors' notes with their times and authors, and any movement "
         "off the ward. Nothing is worked out here: the handover read measures each item against the rules. Saved drafts "
         "are not part of it. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_nursing_shift(shift_id: str = sid_p):
        return as_held(d(), shift_or_404(shift_id)["id"])

    @reg(app, "get", "/nursing-shifts/{shift_id}/handover", "get_nursing_handover_case",
         "Get one nursing shift with every handover rule measured",
         "Read one nursing shift whole, in one call. First the shift as held. Then, under added_by_the_organisation: the "
         "day of the read; a headline; the lines of the handover that come from the records (identification: the patient "
         "with the age, the ward and bed, the encounter, the consultant responsible, the shift and the outgoing nurse; "
         "background: the reason for admission and any flag of the register; transfer: any movement off the ward and who "
         "hands over); rule_measures, one for each observation set due by the chart (NH-1, or one row rules silent where "
         "the chart sets no frequency), the highest early warning score against the trigger of 5 (NH-2), each dose due in "
         "the shift (NH-3), each order written in it (NH-4) and each device on the chart at its end (NH-5), each with the "
         "item, the rule, a standing (recorded, set missed, below trigger, at trigger, given, reason recorded, no record, "
         "acknowledged, unacknowledged, checked, no check, rules silent), a sentence, a source and the facts; and the "
         "proposal the rules give. A set recorded exactly 60 minutes from its due time counts; a score of exactly 5 is at "
         "the trigger. Then records_that_may_disagree: each device on the chart at the end of the shift whose last check "
         "comes before an order of the shift, written after that check, whose words name the device, with the device, its "
         "site, the word that names it, the last check, the order's time, author and words, and a sentence. The read gives "
         "no clinical advice and changes no record. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_nursing_handover_case(shift_id: str = sid_p):
        r = shift_or_404(shift_id)
        worked = {"day_of_the_read": long_date(st.settings.health_today.isoformat()), **build(d(), r)}
        return {**received_only(r, DRAFTS), "added_by_the_organisation": worked}

    @reg(app, "get", "/ward-records/search", "search_ward_records",
         "Search the incident reports and the nursing shifts by words",
         "Find the incident reports (by id, patient, place, category and the reporter's words) and the nursing shifts (by "
         "id, patient, encounter, ward and shift) that hold every word given. An id is found whole or by its number, for "
         "example PAT-1122 or 1122. Each item gives the id, the kind of record and one line that says what it is; read a "
         "record whole with the read of named records. Small words such as the and of are left out of the search. A search "
         "that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def search_ward_records(q: str = Query(..., min_length=1, description=(
            "Words to look for, for example PAT-1122 fall or WRD-32. Every word must match."))):
        want = [w for w in words(q) if w not in SMALL_WORDS]
        if not want:
            raise HTTPException(422, "The search has no word to look for. Give an id or words of a record.")
        found = []
        for i in d().get("ql_incidents", {}).values():
            line = (f"{i['category']}, {i['actuality']}, {i['location_id']}, "
                    f"{i['patient_id'] or i.get('person') or 'not a patient'}, recorded on {long_date(i['recorded_at'])}")
            found.append((i["id"], "incident report", line, i.get("reporter_words") or ""))
        for r in d().get("ip_nursing_shifts", {}).values():
            line = (f"the {r['shift']} shift of {r['patient_id']}, encounter {r['encounter_id']}, {r['ward_id']}, "
                    f"{long_time(r['starts_at'])} to {long_time(r['ends_at'])}")
            found.append((r["id"], "nursing shift", line, ""))
        items = [{"id": i, "record": k, "what_it_is": line} for i, k, line, more in sorted(found)
                 if all(w in found_by(" ".join((i, line, more))) for w in want)]
        sentence = (f"Found {plural(len(items), 'record')} holding {' '.join(want)}." if items else
                    f"No incident report or nursing shift holds {' '.join(want)}.")
        return listing(items, words=want, sentence=sentence)

    @reg(app, "get", "/ward-records/read", "read_ward_records", "Read named ward records as held",
         "Read up to 40 records by their ids, each as held, with nothing worked out and no saved drafts: nursing shifts "
         "(NSH-), encounters (ENC-), patients of the register (PAT-, with name, date of birth and any flag), practitioners "
         "(PRC-, with name and role) and incident reports (INC-). An incident report is the quality system's: this read "
         "gives its patient, place, category, whether it happened, the reporter and the reporter's words, and when it "
         "happened and was recorded. Each item gives the id, the kind of record and the record. An id the system does not "
         "hold is listed under not held, and the others are still read. It reads only.")
    def read_ward_records(ids: str = Query(..., min_length=1, description=(
            "The ids to read, separated by commas or spaces, for example NSH-7405, PAT-1122, INC-9113."))):
        asked = []
        for ident in ids.replace(",", " ").split():
            ident = ident.strip().upper().strip(".;")
            if ident and ident not in asked:
                asked.append(ident)
        if not asked or len(asked) > MOST_IDS:
            raise HTTPException(422, f"Give from 1 to {MOST_IDS} ids to read; {len(asked)} were given. Nothing was read.")
        items, missing = [], []
        for ident in asked:
            r = as_held(d(), ident)
            if r is None:
                missing.append(ident)
            else:
                items.append({"id": ident, "record": kind_of(ident), "held": r})
        sentence = f"Read {plural(len(items), 'record')}." + (f" Not held: {join(missing)}." if missing else "")
        return listing(items, not_held=missing, sentence=sentence)

    @reg(app, "get", "/nursing-shifts/{shift_id}/handovers", "list_nursing_handovers",
         "List the handovers saved on a nursing shift",
         "Read every handover saved on one nursing shift, oldest first, each with its version, who wrote it and when, its "
         "rows (check, what the records show, rule, source, mark), its proposal, its summary, and where saved the reader's "
         "findings and the handover in its sections. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    def list_nursing_handovers(shift_id: str = sid_p):
        r = shift_or_404(shift_id)
        items = r.get("handover_drafts", [])
        return listing(items, shift_id=r["id"], sentence=(f"{plural(len(items), 'saved handover')} on {r['id']}." if items
                                                          else f"No handover is saved on {r['id']}."))

    @reg(app, "post", "/nursing-shifts/{shift_id}/handovers", "save_nursing_handover",
         "Save a nursing shift handover for the incoming nurse (draft)",
         "Save the handover of one nursing shift: one row for each measure, each with the check, what the records show, the "
         "rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal (" + "; ".join(PROPOSAL.__args__) +
         "), an optional summary, optional findings of a reader, each with the record, the words quoted, a mark (" +
         ", ".join(FINDING_MARKS) + "), a sentence and a section, and the handover in its six sections. This is a draft: "
         "stored with who wrote it, a time and a version number, earlier versions kept. " + UNCHANGED + " Refused with "
         "422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_nursing_handover(body: Handover, shift_id: str = sid_p):
        r = shift_or_404(shift_id)
        payload = {"shift_id": r["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
                   "summary": body.summary}
        if body.findings is not None:
            payload["findings"] = [x.model_dump() for x in body.findings]
        if body.sections is not None:
            payload["sections"] = body.sections.model_dump()
        v = st.add_draft(r, "handover_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "shift_id": r["id"], "draft": v,
                "message": f"Version {v['version']} of the nursing shift handover is saved on {r['id']} as a draft. "
                           f"{UNCHANGED}"}
