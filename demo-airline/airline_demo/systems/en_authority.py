"""Engineering, the filing of a mandatory occurrence with the authority: one change, made in the name of the safety
manager on a saved triage.

The criteria SRT-1 to SRT-3 are measured on the report as it stands, never taken from the draft. The filing is written
on the safety report with its reference, its day, the criteria that apply and whether it was on time. It is a record of
this company alone: nothing leaves the service.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import long_date
from . import en_safety
from .decisions import DraftVersion, StaffName, applied, check_role, refuse, saved_draft, stamp, taken_before
from .shared import join, plural

NOTHING = "Nothing was filed."


class OccurrenceFiling(ForgivingModel):
    draft_version: DraftVersion = Field(..., description="The version of the report's saved triage the filing stands on, for example 1.")
    filed_by: StaffName = Field(..., description="The name of the person who files the report.")
    role: Literal["safety manager", "safety officer"] = Field(..., description=(
        "The role the person acts in: safety manager or safety officer. AOR-2 lets the safety manager file."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/safety-reports/{report_id}/authority-report", "file_occurrence_report",
         "File a mandatory occurrence with the authority (change)",
         "Record the filing of one safety report with the authority, in the name of the safety manager. The triage criteria "
         "are measured again on the report as it stands. The filing gets the next reference (AOF-8201 onward), the company "
         "date, the criteria that apply, the last day to file, the days to spare and a standing: on time, the last day "
         "included, or late. A late filing is recorded as late and is not refused (AOR-3). It is a record in this service: "
         "nothing is sent to anyone. Refused with 404 for a safety report the system does not hold. Refused with 409 when "
         "the report was filed before (AOR-2), when it has no saved triage with that version, when SRT-3 does not apply or "
         "cannot be told (AOR-1), and when the role is not safety manager (AOR-2). Refused with 422 when the name is blank "
         "or a field is missing or not of its kind. After a refusal nothing is filed.")
    def file_occurrence_report(body: OccurrenceFiling, report_id: str = Path(
            ..., description="The safety report's id, for example ASR-8102.")):
        with st.lock:
            r = en_safety.report_or_404(st.data, report_id)
            rules = st.data["en_control_rules"]
            before = r.get("authority_report")
            if before:
                raise taken_before(f"A report is filed once under AOR-2, and {r['id']} was filed with the authority as "
                                   f"{before['reference']}", before, NOTHING)
            saved_draft(r, "triage_drafts", body.draft_version, "safety report triage", NOTHING)
            rows = en_safety.rows_of(r, st.settings.airline_today.isoformat())
            last = rows[-1]  # SRT-3
            if last["standing"] != "applies":
                raise refuse(f"Only a report to which SRT-3 applies is filed under AOR-1. On {r['id']} SRT-3 is marked "
                             f"{last['standing']}: {last['sentence']}", NOTHING)
            check_role(body.role, rules["AOR-2"]["roles"], rules["AOR-2"], "Filing with the authority", NOTHING)
            criteria = [x["item"].split(" ")[0] for x in rows if x["standing"] == "applies"]
            day, spare = last["facts"]["last_day"], last["facts"]["days_left"]
            held = {x["authority_report"]["reference"] for x in st.data["en_safety_reports"].values()
                    if x.get("authority_report")}
            filing = {"reference": st.next_free("authority-report", 8201, held, lambda n: f"AOF-{n}"),
                      **stamp(ctx, body.filed_by, body.role, draft_version=body.draft_version, criteria=criteria,
                              last_day=day, days_to_spare=spare, standing="on time" if spare >= 0 else "late")}
            r["authority_report"] = filing
            st.save()
            when = (f"{plural(-spare, 'day')} after the last day to file, {long_date(day)}: late, and recorded as late under "
                    "AOR-3" if spare < 0 else f"on the last day to file, {long_date(day)}: on time, 0 days to spare"
                    if spare == 0 else f"by the last day to file, {long_date(day)}: on time, {plural(spare, 'day')} to spare")
            return applied(r["id"], f"{r['id']} is filed with the authority as {filing['reference']} on "
                                    f"{long_date(filing['on'])}, {when}. It applies under {join(criteria)}. The filing is a "
                                    "record in this service: nothing was sent.",
                           authority_report=dict(filing))
