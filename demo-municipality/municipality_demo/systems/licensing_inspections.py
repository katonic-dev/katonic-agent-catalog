"""Licensing, part 3: inspection reports, the inspection standard IS-1 to IS-12 and the follow-up table FU-1 to FU-6, added
to the licensing app.

For each finding of a report the system gives the standard item it is filed under (or the sentence that no item covers it),
the item's severity, the earlier findings of the same item at the same premises with their dates, whether the finding is a
repeat under FU-6, the follow-up line that applies and, for a re-inspection, the last date counted in working days from the
inspection date. A reading exactly on the limit meets the item. Where the inspector's note and the probe log disagree, both
stand and no severity is applied. Nothing here serves a notice, sends a letter or books a visit.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import MONTHS, add_working_days, is_working_day, long_date
from ..seed_registry import name_of, premises_of, staff_of
from .licensing_shared import clean_proposal, flat, join, received_only, same_date_months_before

DRAFTS = {"follow_up_drafts": "inspection_follow_ups"}
MANAGER = {"food": "environmental health manager", "building": "building control officer"}
PROPOSAL = Literal["for the environmental health manager, every finding has a follow-up",
                   "for the environmental health manager, a finding to settle first",
                   "for the building control officer, every finding has a follow-up",
                   "for the building control officer, a finding to settle first"]
FIXED_FOLLOW_UPS = ("no action", "advice letter", "for the environmental health manager to consider a notice",
                    "for the building control officer to consider a notice", "standard silent", "records disagree")


class FollowUpRow(ForgivingModel):
    finding: str = Field(..., min_length=1, description="The finding's id, for example FND-5501, and a few words.")
    what_the_report_shows: str = Field(..., min_length=1, description=(
        "What the report shows for the finding, in one line: the inspector's note, any reading, and what the probe log or "
        "photo record says. Where they disagree, each after the record that gives it."))
    standard_item_and_severity: str = Field("-", description="The standard item and its severity as the system gave them, "
                                                             "for example: IS-3, major. A hyphen when no item covers it.")
    earlier_findings_here: str = Field("-", description="The earlier findings of the same item at the premises with their "
                                                        "dates, and whether this is a repeat. A hyphen when there are none.")
    proposed_follow_up: str = Field(..., min_length=1, description=(
        "One of: no action; advice letter; re-inspection by <the system's last date, for example 11 Dec 2026>; for the "
        "environmental health manager to consider a notice; for the building control officer to consider a notice; "
        "standard silent; records disagree."))

    @field_validator("proposed_follow_up", mode="before")
    @classmethod
    def _one_of_the_follow_ups(cls, value):
        if not isinstance(value, str):
            return value
        text = value.strip().rstrip(".").strip()
        for choice in FIXED_FOLLOW_UPS:
            if flat(choice) == flat(text):
                return choice
        low = flat(text).replace("re inspection", "re-inspection")
        if low.startswith("re-inspection by ") and len(low) > len("re-inspection by "):
            return "re-inspection by " + text.split(" by ", 1)[1].strip()
        raise ValueError("the proposed follow-up must be one of: " + "; ".join(FIXED_FOLLOW_UPS[:2]) +
                         "; re-inspection by <date>; " + "; ".join(FIXED_FOLLOW_UPS[2:]) + ". Nothing was saved.")


class InspectionFollowUp(ForgivingModel):
    rows: list[FollowUpRow] = Field(..., min_length=1, description="One row for each finding, in the order of the report.")
    proposal: PROPOSAL = Field(..., description=(
        "For a food report, for the environmental health manager; for a building report, for the building control officer. "
        "a finding to settle first when any finding is standard silent or records disagree; every finding has a follow-up "
        "otherwise. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def read_date(text: str) -> str | None:
    """2026-11-27 or 27 Nov 2026 (a month name in full is read too) as YYYY-MM-DD; None when it is not a date."""
    text = (text or "").strip()
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        pass
    parts = text.replace(",", " ").split()
    if len(parts) == 3 and parts[0].isdigit() and parts[2].isdigit():
        month = next((i for i, m in enumerate(MONTHS) if parts[1][:3].lower() == m.lower()), None)
        if month is not None:
            try:
                return date(int(parts[2]), month + 1, int(parts[0])).isoformat()
            except ValueError:
                return None
    return None


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    inr_p = Path(..., description="The inspection report's id, for example INR-5401.")

    def report_or_404(report_id: str) -> dict:
        r = d().get("lc_inspection_reports", {}).get(report_id.strip().upper())
        if r is None:
            raise not_found("inspection report", report_id, "The licensing system holds no inspection report with that id. "
                                                            "Nothing else was looked up and nothing was saved.")
        return r

    def working_day_before() -> str:
        day = date.fromisoformat(today()) - timedelta(days=1)
        while not is_working_day(day):
            day -= timedelta(days=1)
        return day.isoformat()

    def earlier_of(report, item):
        out = []
        for r in d().get("lc_inspection_reports", {}).values():
            if r["id"] == report["id"] or r.get("premises_id") != report.get("premises_id"):
                continue
            if r["inspected_on"] >= report["inspected_on"]:
                continue
            for f in r.get("findings", []):
                if item and f.get("standard_item") == item:
                    out.append({"finding_id": f["id"], "report_id": r["id"], "inspected_on": r["inspected_on"],
                                "inspected_written_out": long_date(r["inspected_on"]), "note": f.get("note")})
        return sorted(out, key=lambda x: x["inspected_on"], reverse=True)

    def finding_measure(report, f):
        std = d().get("lc_inspection_standard", {})
        manager = MANAGER.get(report.get("kind"), "manager")
        item_id = f.get("standard_item")
        item = std.get(item_id or "")
        start = same_date_months_before(report["inspected_on"], 24)
        base = {"finding_id": f["id"], "standard_item": item_id, "item_words": (item or {}).get("item"),
                "repeat_window_starts": start, "repeat_window_starts_written_out": long_date(start)}
        attachment = f.get("attachment") or {}
        if item is None:
            return {**base, "severity": None, "earlier_findings": [], "repeat": None, "follow_up_rule": None,
                    "follow_up": "standard silent", "re_inspection_by": None,
                    "sentence": "No item of the inspection standard covers this finding, so the standard gives no severity "
                                "and no follow-up."}
        earlier = earlier_of(report, item_id)
        for e in earlier:
            e["inside_the_window"] = e["inspected_on"] >= start
        repeat = any(e["inside_the_window"] for e in earlier)
        if earlier:
            listed = "; ".join(f"{e['finding_id']} in {e['report_id']} on {e['inspected_written_out']}, "
                               f"{'inside' if e['inside_the_window'] else 'before'} the window" for e in earlier)
            rep = (f"Earlier findings of {item_id} here: {listed}. The window of 24 months starts on {long_date(start)}, so "
                   f"this {'is' if repeat else 'is not'} a repeat.")
        else:
            rep = f"No earlier finding of {item_id} at {report['premises_id']}, so this is not a repeat."
        limit = item.get("reading_limit")
        reading = f.get("reading_c")
        if limit and reading is not None:
            other = attachment.get("reading_c")
            if other is not None and other != reading:
                return {**base, "severity": None, "earlier_findings": earlier, "repeat": repeat, "follow_up_rule": None,
                        "follow_up": "records disagree", "re_inspection_by": None,
                        "readings": [{"by": "the inspector's note", "reading_c": reading},
                                     {"by": f"the {attachment.get('kind')} {attachment.get('reference')} at "
                                            f"{attachment.get('time')}", "reading_c": other}],
                        "sentence": (f"{item_id}. The inspector's note gives {reading:.1f} °C; the {attachment.get('kind')} "
                                     f"{attachment.get('reference')} at {attachment.get('time')} gives {other:.1f} °C. The "
                                     "two records disagree; neither is chosen and no severity is applied.")}
            if "most_c" in limit:
                meets = reading <= limit["most_c"]
                side = (f"{reading:.1f} °C is at or below the limit of {limit['most_c']:.1f} °C" if meets else
                        f"{reading:.1f} °C is above the limit of {limit['most_c']:.1f} °C")
            else:
                meets = reading >= limit["least_c"]
                side = (f"{reading:.1f} °C is at or above the limit of {limit['least_c']:.1f} °C" if meets else
                        f"{reading:.1f} °C is below the limit of {limit['least_c']:.1f} °C")
            if meets:
                exact = reading == limit.get("most_c", limit.get("least_c"))
                return {**base, "severity": "meets the item", "earlier_findings": earlier, "repeat": repeat,
                        "follow_up_rule": "FU-1", "follow_up": "no action", "re_inspection_by": None,
                        "sentence": (f"{item_id}: {side}{', exactly on the limit,' if exact else ''} so the reading meets the "
                                     "item. FU-1: no action.")}
            reading_text = f" {side}."
        else:
            reading_text = ""
        severity = item["severity"]
        due = None
        if severity == "critical":
            rule, follow = "FU-5", f"for the {manager} to consider a notice"
        elif severity == "major":
            if repeat:
                rule, follow = "FU-5", f"for the {manager} to consider a notice"
            else:
                due = add_working_days(report["inspected_on"], 10)
                rule, follow = "FU-4", f"re-inspection by {long_date(due)}"
        else:
            if repeat:
                due = add_working_days(report["inspected_on"], 15)
                rule, follow = "FU-3", f"re-inspection by {long_date(due)}"
            elif f.get("put_right_during_inspection"):
                rule, follow = "FU-1", "no action"
            else:
                rule, follow = "FU-2", "advice letter"
        put = " Put right during the inspection." if f.get("put_right_during_inspection") else ""
        counted = (f" The last date is {10 if rule == 'FU-4' else 15} working days after the inspection on "
                   f"{long_date(report['inspected_on'])}." if due else "")
        return {**base, "severity": severity, "earlier_findings": earlier, "repeat": repeat, "follow_up_rule": rule,
                "follow_up": follow, "re_inspection_by": due,
                "re_inspection_by_written_out": long_date(due) if due else None,
                "sentence": f"{item_id}, {severity}.{reading_text}{put} {rep} {rule}: {follow}.{counted}"}

    def whole(r: dict) -> dict:
        measures = [finding_measure(r, f) for f in r.get("findings", [])]
        manager = MANAGER.get(r.get("kind"), "manager")
        settle = [m["finding_id"] for m in measures if m["follow_up"] in ("standard silent", "records disagree")]
        inspector = staff_of(d(), r.get("inspector_id")) or {}
        prem = premises_of(d(), r.get("premises_id")) or {}
        return {**received_only(r, DRAFTS), "added_by_the_authority": {
            "business_name": name_of(d(), r.get("business_id")),
            "premises_address": prem.get("address"),
            "inspector": {"id": inspector.get("id"), "name": inspector.get("name"), "role": inspector.get("role")},
            "inspected_written_out": long_date(r["inspected_on"]),
            "filed_written_out": long_date(r["filed_on"]),
            "for_whom": f"the {manager}",
            "finding_measures": measures,
            "follow_up_by_finding": {m["finding_id"]: m["follow_up"] for m in measures},
            "findings_to_settle_first": settle,
            "sentence": (f"{len(measures)} finding{'' if len(measures) == 1 else 's'}. "
                         + (f"To settle first (standard silent or records disagree): {join(settle)}." if settle else
                            "Every finding has a follow-up." if measures else "The report holds no finding.")),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/inspection-standard", "get_inspection_standard", "Get the inspection standard and the follow-up table",
         "Read the inspection standard: IS-1 to IS-8 for food and IS-9 to IS-12 for buildings, each with its id, its kind, "
         "what it asks, its severity (critical, major, minor) and, for IS-3 and IS-4, the reading limit (chilled food at 8 "
         "°C or below; hot food on display at 63 °C or above; a reading exactly on the limit meets the item). Then the "
         "follow-up table FU-1 to FU-6, tried in order. It judges no report: the review of a report does that.")
    def get_inspection_standard():
        items = list(d().get("lc_inspection_standard", {}).values())
        return listing(items, follow_up_rules=list(d().get("lc_follow_up_rules", {}).values()),
                       sentence="The inspection standard is IS-1 to IS-12; the follow-up table is FU-1 to FU-6, tried in order.")

    @reg(app, "get", "/inspection-reports", "list_inspection_reports", "List inspection reports by filing date",
         "List the inspection reports filed on one date: id, premises, business, kind (food or building), inspector, "
         "inspection date, filing date, purpose, outcome (passed, or findings) and the number of findings. With no date and "
         "no premises the list is of the reports filed on the working day before the authority date (Saturdays, Sundays and "
         "the holidays of Meridia are passed over), and the sentence names that date: the run each working day reads it. A "
         "premises id lists every report of that premises instead, latest first. A list that finds nothing answers 200 with "
         "an empty list and a sentence. It reads only and holds nothing worked out.")
    def list_inspection_reports(
            filed_on: str | None = Query(None, description="The filing date, as 2026-11-27 or 27 Nov 2026. Leave empty for the "
                                                           "working day before the authority date."),
            premises_id: str | None = Query(None, description="Every report of this premises, for example PRM-1107.")):
        reports = list(d().get("lc_inspection_reports", {}).values())
        if premises_id and not filed_on:
            want = premises_id.strip().upper()
            items = sorted([r for r in reports if r.get("premises_id") == want], key=lambda r: r["inspected_on"], reverse=True)
            looked = f"every report of {want}"
        else:
            day = read_date(filed_on) if filed_on else working_day_before()
            if day is None:
                return listing([], sentence=f"{filed_on} is not a date the system can read. Send it as 2026-11-27 or 27 Nov 2026.")
            items = [r for r in reports if r.get("filed_on") == day and
                     (not premises_id or r.get("premises_id") == premises_id.strip().upper())]
            looked = (f"reports filed on {long_date(day)}" + ("" if filed_on else ", the working day before the authority date"))
        out = [{**{k: v for k, v in r.items() if k not in DRAFTS and k != "findings"},
                "findings_count": len(r.get("findings", []))} for r in items]
        return listing(out, sentence=(f"Looked for: {looked}. Found {len(out)}." if out else
                                      f"Looked for: {looked}. The licensing system holds no inspection report that matches."))

    @reg(app, "get", "/inspection-reports/{report_id}", "get_inspection_report_review",
         "Get one inspection report with each finding's standard item and follow-up",
         "Read one inspection report whole, in one call. First the report as filed: premises, business, inspector, kind "
         "(food or building), inspection date, filing date, purpose, outcome, and each finding with the inspector's note, any "
         "reading in °C, the probe log or photo record attached (a probe log gives its own reading and time), whether it was "
         "put right during the inspection, and the standard item it is filed under (empty when none). Then, under "
         "added_by_the_authority: the business name, the address, the inspector by name and role, the dates written out, for "
         "whom the follow-up is (the environmental health manager for a food report, the building control officer for a "
         "building report), and finding_measures, one for each finding: the standard item and its words, the severity "
         "(critical, major, minor, or meets the item when a reading meets it; a reading exactly on the limit meets it), the "
         "earlier findings of the same item at the same premises with their dates and whether each is inside the window, "
         "the window's first day (the same date 24 months before this inspection; a finding on that date counts), whether "
         "this is a repeat, the follow-up rule (FU-1 to FU-5) and the follow-up in the words of the table, the last date of "
         "a re-inspection (10 or 15 working days after the inspection date, the holidays of Meridia passed over), and a "
         "sentence. A finding no item covers has the follow-up standard silent. Where the inspector's note and the probe log "
         "give different readings, the follow-up is records disagree, both readings stand and no severity is applied. "
         "findings_to_settle_first lists those two kinds. The read serves no notice, sends no letter and books no visit. "
         "Saved follow-ups are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_inspection_report_review(report_id: str = inr_p):
        return whole(report_or_404(report_id))

    @reg(app, "get", "/inspection-reports/{report_id}/follow-ups", "list_inspection_follow_ups",
         "List the follow-ups saved on an inspection report",
         "Read every follow-up saved on one inspection report, oldest first, each with its version number, who wrote it and "
         "when, its rows (finding, what the report shows, standard item and severity, earlier findings here, proposed "
         "follow-up), its proposal and its summary. A saved follow-up is a proposal for the manager, not a notice. With none "
         "saved the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_inspection_follow_ups(report_id: str = inr_p):
        r = report_or_404(report_id)
        items = r.get("follow_up_drafts", [])
        return listing(items, report_id=r["id"], sentence=(
            f"{len(items)} saved follow-up{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No inspection follow-up is saved on {r['id']}."))

    @reg(app, "post", "/inspection-reports/{report_id}/follow-ups", "save_inspection_follow_up",
         "Save the follow-ups of an inspection report for the manager (draft)",
         "Save the follow-up of one inspection report: one row for each finding, each with what the report shows, the "
         "standard item and severity, the earlier findings here and the proposed follow-up (no action; advice letter; "
         "re-inspection by <date>; for the environmental health manager to consider a notice; for the building control "
         "officer to consider a notice; standard silent; records disagree), then the proposal (for the environmental health "
         "manager or the building control officer: every finding has a follow-up, or a finding to settle first) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions "
         "kept. It changes nothing else: no notice is served, no letter sent and no visit booked. Refused with 422, and "
         "nothing saved, when a follow-up or the proposal is not one of the words above or no row is sent. An id the system "
         "does not hold answers 404 and nothing is saved.")
    def save_inspection_follow_up(body: InspectionFollowUp, report_id: str = inr_p):
        r = report_or_404(report_id)
        v = st.add_draft(r, "follow_up_drafts", {"report_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "report_id": r["id"], "draft": v,
                "message": f"Follow-up version {v['version']} is saved on {r['id']} as a draft. The report itself is unchanged."}
