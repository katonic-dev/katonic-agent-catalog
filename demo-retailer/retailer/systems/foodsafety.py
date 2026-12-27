"""Food safety: the plan, the monthly records of each restaurant, and the monthly review."""

from __future__ import annotations

import re
from typing import Annotated, Literal

from fastapi import HTTPException, Path, Query
from pydantic import AfterValidator, BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..decisions import DraftVersion, Text, applied, day_done, does_not_fit, latest_draft, refuse, who_and_when
from ..seed_food import readings_outside
from ..store import now_iso
from . import MOST, PERIOD_RE, Drafter, Filled, as_given, has_words, is_date

KEY = "foodsafety"
TITLE = "Food safety"
LINE = "The food safety plan, each restaurant's monthly temperature, cleaning and delivery records, and the monthly review."

SITE_P = Path(..., description="Restaurant id, for example R-014. list_record_periods shows which restaurants have records.")
PERIOD_P = Path(..., pattern=PERIOD_RE, description="Month as YYYY-MM, for example 2026-10.")


def _time_of_day(text: str) -> str:
    """A time with digits is a 24-hour time in the digits 0 to 9. The logs also name a part of the day: opening, afternoon."""
    if any(c.isdigit() for c in text) and not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", text):
        raise ValueError(f"{text} is not a 24-hour time. Write it as HH:MM, for example 16:00. Nothing was saved")
    return text


ReadingTime = Annotated[Text, AfterValidator(_time_of_day)]


class Reading(BaseModel):
    date: Text = Field(..., description="Date of the reading as YYYY-MM-DD, a day of the month that is checked.")
    time: ReadingTime = Field("", description="Time of the reading: HH:MM on the 24-hour clock, for example 16:00, or the part of the "
                                              "day in words when the log names no time, for example opening. Leave empty if the log has neither.")
    value: float | None = Field(None, allow_inf_nan=False, ge=-MOST, le=MOST, description="The reading in degrees Celsius. Leave it out when the check was not made or "
                                                  "the entry is missing.")
    note: Text = Field("", description="Anything else about the reading, for example MISSED or no signed entry.")


class CheckRow(BaseModel):
    unit_or_check: Text = Field(..., description="The equipment or the check, as the plan names it, for example Hot holding cabinet "
                                                "or Daily cleaning schedule.")
    plan_section: Text = Field(..., description="The plan reference that sets the limit, for example 3.2. get_food_safety_plan lists them.")
    limit: Text = Field(..., description="The limit as the plan writes it, for example 63.0 °C or hotter.")
    readings: list[Reading] = Field(default_factory=list, description="The readings that are outside the limit or missing, "
                                    "each with its date and value. Leave the list empty for a row marked within_plan.")
    mark: Literal["repeated_deviation", "outside_limit", "missing_entry", "missed_check", "within_plan"] = Field(
        ..., description="repeated_deviation: three or more readings outside the limit on the same equipment in the period "
                         "(plan section 6.2). outside_limit: one or two readings outside the limit. missing_entry: no signed "
                         "entry. missed_check: the check was recorded as not made. within_plan: nothing outside the plan.")
    note: Text = Field("", description="Anything else the reviewer should know about this row.")


class CheckDraft(BaseModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each equipment or check that was looked at.")
    proposed_next_step: Literal["sign_review", "ask_for_corrective_actions", "refer_to_food_safety_lead"] = Field(
        ..., description="What the drafter proposes for the whole month. sign_review: nothing outside the plan. "
                         "ask_for_corrective_actions: there are deviations. refer_to_food_safety_lead: the repeat rule applies. "
                         "A person decides.")
    summary: Text = Field("", description="A short summary in plain sentences. Optional.")
    drafted_by: Drafter = Field("agent", description="Who wrote the draft. Free text.")


class RequestActions(BaseModel):
    requested_by: Filled = Field(..., min_length=1, description="The person who asks the restaurant for corrective actions. Free text.")
    note: Filled = Field(..., min_length=1, description="What the restaurant manager is asked to do, in plain sentences.")
    items: list[Text] = Field(default_factory=list, description="The equipment or checks that need an answer, as the plan names them. "
                                                               "Optional.")


class ActionAnswer(BaseModel):
    unit_or_check: Filled = Field(..., min_length=1, description="The equipment or check this answer is for, as the plan names it.")
    what_was_done: Filled = Field(..., min_length=1, description="What was done with the food and the equipment, and who was told.")
    done_by: Filled = Field(..., min_length=1, description="The restaurant manager or colleague who did it. Free text.")
    done_on: Text = Field(..., description="The date it was done, as YYYY-MM-DD.")


class SignBody(BaseModel):
    signed_by: Filled = Field(..., min_length=1, description="The person who signs the monthly review, normally the area manager.")
    note: Text = Field("", description="Optional note kept with the signature.")


class UnitDecision(BaseModel):
    unit: Literal["walk_in_chiller", "make_line_chiller", "freezer", "hot_holding_cabinet"] = Field(
        ..., description="The one unit the decision is about.")
    decision: Literal["take_out_of_use", "keep_in_use", "return_to_use"] = Field(
        ..., description="take_out_of_use: the unit is not used until it is serviced. keep_in_use: it stays in use. "
                         "return_to_use: a unit that was taken out of use is used again after its service.")
    draft_version: DraftVersion = Field(..., description="The version of the saved record check the food safety lead read. It "
                                                         "is the latest one: get_record_review lists them under checks.")
    reason: Filled = Field(..., min_length=1, description="Why the food safety lead decides so, in plain sentences.")
    serviced_on: Text = Field("", description="Only with return_to_use, and needed there: the day the unit was serviced, as YYYY-MM-DD.")
    serviced_by: Text = Field("", description="Only with return_to_use, and needed there: who serviced the unit. Free text.")
    decided_by: Filled = Field(..., min_length=1, description="The food safety lead who decides. Free text.")
    note: Text = Field("", description="Optional note kept with the decision.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds the food safety plan, the monthly records of the restaurants and the review of "
                                  "each month. Saving a check is a draft. Asking for corrective actions, recording one, "
                                  "signing the review and recording the food safety lead's decision on a unit change a record.")
    st = ctx.store
    d = lambda: st.data

    def records_or_404(site_id, period):
        rec = d()["fs_records"].get(f"{site_id}:{period}")
        if not rec:
            raise not_found("records for site and period", f"{site_id} / {period}",
                            "Use list_record_periods to see which restaurant and period have records.")
        return rec

    def review_of(site_id, period):
        records_or_404(site_id, period)
        return d()["fs_reviews"][f"{site_id}:{period}"]

    def view(rev):
        site = d()["sites"][rev["site_id"]]
        return {**rev, "site_name": site["name"], "area_manager": site["area_manager"], "plan_version": d()["food_plan"]["version"]}

    @reg(app, "get", "/plan", "get_food_safety_plan", "Get the food safety plan",
         "Read version 5.0 of the food safety plan as data. Fields: plan_id, version, effective_date, owner; limits (a list: ref, "
         "unit_or_check, section, limit as text, minimum and maximum in degrees Celsius, how_often, recorded_in, and log_columns, "
         "the columns of the temperature or delivery log that the limit applies to); repeat_rule (section 6.2: three or more readings "
         "outside the limit on the same equipment in the period are reported to the food safety lead); deviation (what counts as "
         "one); what_the_plan_does_not_decide (sections 1.3, 7.1 and 7.2: whether food was safe is for people to decide); and "
         "sections with the text of every clause. Read it before you check any records.")
    def get_food_safety_plan():
        return d()["food_plan"]

    @reg(app, "get", "/records", "list_record_periods", "List restaurants and months that have records",
         "List which restaurant and month have food safety records, newest month first. Each row has site_id, site_name, period "
         "(YYYY-MM), review_status (not_reviewed, corrective_actions_requested or signed), days_recorded and deliveries_recorded. "
         "Use site_id and period with get_food_safety_records.")
    def list_record_periods(site_id: str | None = Query(None, description="Only this restaurant, for example R-014.")):
        rows = []
        for key, rec in d()["fs_records"].items():
            if site_id and rec["site_id"] != site_id:
                continue
            rows.append({"site_id": rec["site_id"], "site_name": d()["sites"][rec["site_id"]]["name"], "period": rec["period"],
                         "review_status": d()["fs_reviews"][key]["status"], "days_recorded": len(rec["temperature_log"]),
                         "deliveries_recorded": len(rec["delivery_log"])})
        rows.sort(key=lambda r: (r["site_id"], r["period"]))
        rows.sort(key=lambda r: r["period"], reverse=True)
        return listing(rows)

    @reg(app, "get", "/records/{site_id}/{period}", "get_food_safety_records", "Get a restaurant's records for a month",
         "Read one restaurant's records for one month. Fields: site_id, period, temperature_log (one row a day: date, "
         "walk_in_chiller_opening_c, walk_in_chiller_afternoon_c, make_line_chiller_opening_c, make_line_chiller_afternoon_c, "
         "freezer_opening_c, hot_holding_12h_c, hot_holding_14h_c, hot_holding_16h_c, hot_holding_18h_c, hot_holding_20h_c, "
         "chicken_core_first_batch_am_c, chicken_core_first_batch_pm_c, and daily_cleaning_signed_by) and delivery_log (date, "
         "chilled_item_c, frozen_item_c, outcome). A blank daily_cleaning_signed_by means no signed entry. The word MISSED in a "
         "reading means the check was recorded as not made. Compare every value with the limits from get_food_safety_plan.")
    def get_food_safety_records(site_id: str = SITE_P, period: str = PERIOD_P):
        return records_or_404(site_id, period)

    @reg(app, "get", "/reviews/{site_id}/{period}", "get_record_review", "Get the review of a restaurant's month",
         "Read the review of one restaurant's month. Fields: status (not_reviewed, corrective_actions_requested or signed), checks "
         "(every saved check, each a version with version number, drafted_by, drafted_at, rows, proposed_next_step and summary), "
         "corrective_actions_request (who asked, when, and the note) , corrective_actions (the restaurant manager's answers: "
         "action_id, unit_or_check, what_was_done, done_by, done_on), unit_decisions (the food safety lead's decisions under "
         "section 6.2, oldest first: unit, decision, readings_outside, readings, draft_version, reason, serviced_on, "
         "serviced_by, note, decided_by and decided_on; empty until one is made), signed_by and signed_at, plus site_name and area_manager.")
    def get_record_review(site_id: str = SITE_P, period: str = PERIOD_P):
        return view(review_of(site_id, period))

    @reg(app, "post", "/reviews/{site_id}/{period}/checks", "save_record_check", "Save a check of a month's records (draft)",
         "Save the result of checking one restaurant's month against the plan, as a draft. It changes no status. Each call is "
         "kept as a new version with who wrote it and when. Send rows (each with unit_or_check, plan_section, limit, readings, "
         "mark and note), a proposed_next_step for the whole month, an optional summary, and drafted_by. Refused with 422 when "
         "the date of a reading is not a day that exists or is outside the month, and when its time has digits and is not a "
         "24-hour time written HH:MM. A person decides what "
         "happens next. Returns the saved version.")
    def save_record_check(body: CheckDraft, site_id: str = SITE_P, period: str = PERIOD_P):
        rev = review_of(site_id, period)
        for row in body.rows:
            for reading in row.readings:
                if not is_date(reading.date):
                    raise HTTPException(422, f"{row.unit_or_check}: the reading date {as_given(reading.date)} is not a date. Write it as "
                                             "YYYY-MM-DD. Nothing was saved.")
                if not reading.date.startswith(period):
                    raise HTTPException(422, f"{row.unit_or_check}: the reading date {reading.date} is outside the month "
                                             f"{period}. Copy it from get_food_safety_records. Nothing was saved.")
        payload = {"rows": [r.model_dump() for r in body.rows], "proposed_next_step": body.proposed_next_step,
                   "summary": body.summary}
        v = st.add_draft(rev, "checks", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v, "review_status": rev["status"]}

    @reg(app, "post", "/reviews/{site_id}/{period}/corrective-actions/request", "request_corrective_actions",
         "Ask the restaurant for corrective actions (change)",
         "Ask the restaurant manager for corrective actions on a month's deviations. This is a change: the review status becomes "
         "corrective_actions_requested. Needs requested_by and a note. items is an optional list of the equipment or checks. "
         "Refused with 409 if the review is already signed or the actions were already requested.")
    def request_corrective_actions(body: RequestActions, site_id: str = SITE_P, period: str = PERIOD_P):
        rev = review_of(site_id, period)
        with st.lock:
            if rev["status"] == "signed":
                raise conflict(f"The review of {site_id} for {period} is already signed by {rev['signed_by']}. Nothing was changed.")
            if rev["status"] == "corrective_actions_requested":
                raise conflict(f"Corrective actions for {site_id} and {period} were already requested. Nothing was changed.")
            rev["status"] = "corrective_actions_requested"
            rev["corrective_actions_request"] = {"requested_by": body.requested_by, "requested_at": now_iso(),
                                                 "note": body.note, "items": list(body.items)}
            st.save()
        return {"applied": True, "kind": "change", "status": rev["status"], "review": view(rev)}

    @reg(app, "post", "/reviews/{site_id}/{period}/corrective-actions", "record_corrective_action",
         "Record a corrective action (change)",
         "Record the restaurant manager's answer for one row: what was done, by whom and when. This is a change. Needs "
         "unit_or_check, what_was_done, done_by and done_on (YYYY-MM-DD). Refused with 422 when done_on is not a day that "
         "exists or is after the retailer date. Refused with 409 if corrective actions were not "
         "requested for this month or the review is already signed. Returns the new action with its id.")
    def record_corrective_action(body: ActionAnswer, site_id: str = SITE_P, period: str = PERIOD_P):
        rev = review_of(site_id, period)
        with st.lock:
            if rev["status"] == "signed":
                raise conflict(f"The review of {site_id} for {period} is already signed. Nothing was changed.")
            if rev["status"] != "corrective_actions_requested":
                raise conflict(f"Corrective actions were not requested for {site_id} and {period}. Nothing was changed. "
                               "Use request_corrective_actions first.")
            if not is_date(body.done_on):
                raise HTTPException(422, f"done_on {as_given(body.done_on)} is not a date. Write it as YYYY-MM-DD. Nothing was changed.")
            today = st.settings.retailer_today.isoformat()
            if body.done_on > today:
                raise HTTPException(422, f"done_on {body.done_on} is after the retailer date, {today}. Nothing was changed. "
                                         "Record an action once it is done.")
            action = {"action_id": f"CA-{st.next_number('corrective_action', 1):04d}", "unit_or_check": body.unit_or_check,
                      "what_was_done": body.what_was_done, "done_by": body.done_by, "done_on": body.done_on,
                      "recorded_at": now_iso()}
            rev["corrective_actions"].append(action)
            st.save()
        return {"applied": True, "kind": "change", "corrective_action": action, "status": rev["status"]}

    @reg(app, "post", "/reviews/{site_id}/{period}/sign", "sign_monthly_review", "Sign the monthly review (change)",
         "Sign the review of one restaurant's month. This is a change: the status becomes signed. Needs signed_by. Refused with 409 "
         "while corrective actions are requested and none is recorded, and when the review is already signed.")
    def sign_monthly_review(body: SignBody, site_id: str = SITE_P, period: str = PERIOD_P):
        rev = review_of(site_id, period)
        with st.lock:
            if rev["status"] == "signed":
                raise conflict(f"The review of {site_id} for {period} is already signed by {rev['signed_by']}. Nothing was changed.")
            if rev["status"] == "corrective_actions_requested" and not rev["corrective_actions"]:
                raise conflict(f"Corrective actions were requested for {site_id} and {period} and none is recorded yet. "
                               "Nothing was changed. Use record_corrective_action first.")
            rev.update(status="signed", signed_by=body.signed_by, signed_at=now_iso(), sign_note=body.note)
            st.save()
        return {"applied": True, "kind": "change", "status": "signed", "review": view(rev)}

    def out_of_use(site_id, unit):
        """The month under which a restaurant's unit is out of use, or nothing when it is in use."""
        for rev in d()["fs_reviews"].values():
            made = [x for x in rev["unit_decisions"] if x["unit"] == unit]
            if rev["site_id"] == site_id and made and made[-1]["decision"] == "take_out_of_use":
                return rev["period"]
        return ""

    @reg(app, "post", "/reviews/{site_id}/{period}/unit-decisions", "record_unit_decision",
         "Record the food safety lead's decision on a unit (change)",
         "Record what the food safety lead decides about one unit of a restaurant under section 6.2 of the food safety plan: "
         "a unit with three or more readings outside its limit in one calendar month is taken out of use until it is "
         "serviced, or kept in use. This is a change. The system counts the readings from the logs and keeps the count and "
         "the readings with the decision: a reading exactly on the limit and a check that was not made are not counted. A "
         "later call with return_to_use, serviced_on and serviced_by puts the unit back in use after its service. Needs "
         "unit, decision, draft_version (the latest saved record check of the month), reason and decided_by. The food "
         "safety lead decides, and nobody else: the system holds no list of staff, so it keeps the name as it is given. "
         "The decision says nothing on whether any food was safe (sections 1.3 and 7.1). The signature of the month's "
         "review does not stop it. Refused with 404 when the restaurant has no records for the month. Refused with 409: "
         "fewer than three readings outside the limit, with the count; no saved record check, or a draft_version that is not "
         "the latest; a unit that was already decided on for the month, or that is out of use under another month; and "
         "return_to_use for a unit that is not out of use under this month. Refused with 422: return_to_use without "
         "serviced_on or serviced_by; a serviced_on that is not a day that exists, is before the day the unit was taken out "
         "of use or is after the retailer date; and a service with another decision. Returns the decision and the review.")
    def record_unit_decision(body: UnitDecision, site_id: str = SITE_P, period: str = PERIOD_P):
        with st.lock:
            rev, records, plan = review_of(site_id, period), records_or_404(site_id, period), d()["food_plan"]
            unit, back = body.unit.replace("_", " "), body.decision == "return_to_use"
            of_month = f"{site_id} for {period}"
            made = [x for x in rev["unit_decisions"] if x["unit"] == body.unit]
            found = readings_outside(plan, records, body.unit)
            least = plan["repeat_rule"]["minimum_readings"]
            if back:
                if not made or made[-1]["decision"] != "take_out_of_use":
                    raise refuse(f"The {unit} of {of_month} is not out of use, so it cannot be returned to use")
            else:
                if len(found) < least:
                    raise refuse(f"The {unit} of {of_month} has {len(found)} readings outside its limit, and section 6.2 of the "
                                 f"food safety plan asks for a decision at {least} or more in one calendar month",
                                 "Each deviation still needs a corrective action under section 6.1.")
                if made:
                    raise refuse(f"The food safety lead already decided on the {unit} of {of_month}: {made[-1]['decision']}, by "
                                 f"{made[-1]['decided_by']} on {made[-1]['decided_on']}")
                elsewhere = out_of_use(site_id, body.unit)
                if elsewhere:
                    raise refuse(f"The {unit} of {site_id} is already out of use, by the decision for {elsewhere}",
                                 f"Record its return to use for {elsewhere} first.")
            latest_draft(rev["checks"], body.draft_version, "record check", of_month, "save_record_check")
            if back:
                if not body.serviced_on or not has_words(body.serviced_by):
                    raise does_not_fit("A unit is returned to use after its service (section 6.2 of the food safety plan), so "
                                       "return_to_use needs serviced_on and serviced_by")
                day_done(st, body.serviced_on, "serviced_on", made[-1]["decided_on"], "the day the unit was taken out of use")
            elif body.serviced_on or body.serviced_by:
                raise does_not_fit(f"serviced_on and serviced_by go with return_to_use only, not with {body.decision}")
            decision = {"unit": body.unit, "decision": body.decision, "readings_outside": len(found), "readings": found,
                        **who_and_when(st, "decided", body.decided_by, draft_version=body.draft_version, reason=body.reason,
                                       serviced_on=body.serviced_on, serviced_by=body.serviced_by, note=body.note)}
            rev["unit_decisions"].append(decision)
            st.save()
        return applied({"take_out_of_use": "out_of_use", "keep_in_use": "in_use", "return_to_use": "in_use"}[body.decision],
                       unit_decision=decision, review=view(rev))

    return app
