"""EHS system, the changes named staff make, and the rules they are held to. Registered on the EHS app by ehs.build."""

from __future__ import annotations

from typing import Annotated, Any, Callable

from fastapi import Path
from pydantic import BeforeValidator, Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import days_between, long_date
from ..seed_erp import who
from .checks import plural
from .decisions import (NOTHING, Day, StaffId, WrittenText, applied, changing, once, person_for, record_of, refuse,
                        register_rules, signed)

MANAGER = "safety manager"
KIND = "safety incident report"
HOLDER = "EHS system"
INCIDENT = "The incident report's id, for example SIR-2104."


def _count(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError(f"give the days lost as a whole number. {NOTHING}")
    return value


class RegulatorReport(ForgivingModel):
    filed_on: Day = Field(..., description="The day the report was filed with the regulator, as YYYY-MM-DD.")
    filed_by: StaffId = Field(..., description="The safety manager who filed it, by employee id, for example EMP-411.")
    reference: WrittenText = Field(..., max_length=80, description="The reference of the filing, as the regulator gave it.")


class DaysLost(ForgivingModel):
    days_lost: Annotated[int, BeforeValidator(_count)] = Field(..., ge=0, le=100_000, description=(
        "All the days lost since the injury, as a whole number, and not only the further days."))
    recorded_by: StaffId = Field(..., description="The safety manager who records it, by employee id, for example EMP-411.")


def register(app, ctx: Ctx, review_of: Callable) -> None:
    register_rules(app, ctx, "ehs", HOLDER)

    def today() -> str:
        return ctx.settings.plant_today.isoformat()

    def row_of(d: dict, x: dict, item: str) -> dict:
        return next(r for r in review_of(d, x, today())["check_rows"] if r["item"] == item)

    @reg(app, "post", "/incidents/{incident_id}/regulator-report", "record_regulator_report",
         "Record the report filed with the regulator (change)",
         "Record that the safety manager has filed the report of one reportable incident with the regulator: the day, the "
         "reference, by whom, and the day it was recorded. It fills regulator_report on the incident, and the answer says how "
         "many days late the filing was, if any, against the 15 days of SI-3. A late filing is recorded too. It sends nothing "
         "to the regulator. Refused with 409, and nothing changed: the person is not held or is not the safety manager "
         "(DR-1); a report is already recorded (DR-2); the incident is not reportable, or it cannot be told because no days "
         "lost are recorded (SI-2, DR-14); the filing day is before the day the incident happened or after the company date "
         "(DR-14). An incident report the EHS system does not hold answers 404, and a body that cannot be read, a day the "
         "calendar does not hold among them, 422.")
    def record_regulator_report(body: RegulatorReport, incident_id: str = Path(..., description=INCIDENT)):
        with changing(ctx) as d:
            x = record_of(d["ehs_incidents"], incident_id, KIND, HOLDER)
            person = person_for(d, body.filed_by, MANAGER)
            once(d, x, "regulator_report", "a report to the regulator")
            row = row_of(d, x, "reportable to the regulator")
            if row["standing"] == "cannot tell":
                raise refuse(f"Whether {x['id']} is reportable cannot be told. {row['sentence']} Record the days lost first",
                             "SI-2, DR-14")
            if row["standing"] != "reportable":
                raise refuse(f"{x['id']} is not reportable to the regulator. {row['sentence']}", "SI-2, DR-14")
            happened = x["occurred_at"][:10]
            if body.filed_on < happened:
                raise refuse(f"The filing day {long_date(body.filed_on)} is before {x['id']} happened, on "
                             f"{long_date(happened)}", "DR-14")
            if body.filed_on > today():
                raise refuse(f"The filing day {long_date(body.filed_on)} is after the company date, {long_date(today())}, "
                             "and only a report already filed is recorded", "DR-14")
            due = row_of(d, x, "regulator report")["facts"]["due"]
            late = max(0, days_between(due, body.filed_on))
            x["regulator_report"] = signed(ctx, person, id=body.reference, filed_on=body.filed_on)
            timing = f"{plural(late, 'day')} late: it was due by" if late else "in time: the due day is"
            proposal = review_of(d, x, today())["proposal_the_rules_give"]
            return applied("incident_id", x["id"], "regulator_report", x["regulator_report"],
                           f"The report of {x['id']} to the regulator, {body.reference}, is recorded as filed by "
                           f"{who(d, person['id'])} on {long_date(body.filed_on)}, {timing} {long_date(due)}. Nothing was sent to the "
                           f"regulator. The review of {x['id']} gives: {proposal}.",
                           due=due, days_late=late, proposal_the_rules_give=proposal)

    @reg(app, "post", "/incidents/{incident_id}/days-lost", "record_days_lost",
         "Record or correct the days lost after an injury (change)",
         "Record the days lost after one injury, or correct them upward. days_lost is the whole count since the injury. It "
         "changes days_lost on the incident report and adds the figure, the one before it, by whom and on which day to "
         "days_lost_records. More than 7 days lost makes the injury reportable to the regulator (SI-2); the answer gives the "
         "proposal of the review with the figure, and the day the regulator's report is due by when it is reportable. Refused "
         "with 409, and nothing changed: the person is not held or is not the safety manager (DR-1); the incident is not an "
         "injury; a report to the regulator is on file; the figure is the one held or a lower one; it is more than the days "
         "from the day it happened to the company date (all DR-14). An incident report the EHS system does not hold answers "
         "404, and a body that cannot be read, a figure below 0 among them, 422.")
    def record_days_lost(body: DaysLost, incident_id: str = Path(..., description=INCIDENT)):
        with changing(ctx) as d:
            x = record_of(d["ehs_incidents"], incident_id, KIND, HOLDER)
            person = person_for(d, body.recorded_by, MANAGER)
            if x["kind"] != "injury":
                raise refuse(f"{x['id']} is a {x['kind']}, and days lost are recorded for an injury only", "DR-14")
            held, given, filed = x["days_lost"], body.days_lost, x["regulator_report"]
            if filed:
                raise refuse(f"The report of {x['id']} to the regulator, {filed['id']}, was filed on "
                             f"{long_date(filed['filed_on'])} with {plural(held, 'day')} lost, so the figure is not corrected",
                             "DR-14")
            if held is not None and given <= held:
                raise refuse(f"{x['id']} holds {plural(held, 'day')} lost already, and {given} is "
                             f"{'the same figure' if given == held else 'lower'}. Days lost are only corrected upward", "DR-14")
            passed = days_between(x["occurred_at"], today())
            if given > passed:
                raise refuse(f"{x['id']} happened on {long_date(x['occurred_at'])}, {plural(passed, 'day')} before the company "
                             f"date, so {plural(given, 'day')} cannot have been lost", "DR-14")
            x["days_lost"] = given
            x.setdefault("days_lost_records", []).append(signed(ctx, person, days_lost=given, before=held))
            review = review_of(d, x, today())
            due = next((r["facts"]["due"] for r in review["check_rows"] if r["item"] == "regulator report"), None)
            was = "none was recorded before" if held is None else f"corrected from {held}"
            says = (f"It is reportable to the regulator, with the report due by {long_date(due)}." if due else
                    "It is not reportable to the regulator.")
            return applied("incident_id", x["id"], "days_lost_record", x["days_lost_records"][-1],
                           f"{plural(given, 'day')} lost {'is' if given == 1 else 'are'} recorded on {x['id']}, {was}. {says} "
                           f"The review of {x['id']} gives: {review['proposal_the_rules_give']}.",
                           regulator_report_due=due, proposal_the_rules_give=review["proposal_the_rules_give"])
