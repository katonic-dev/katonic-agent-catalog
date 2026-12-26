"""Security incident register, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

set_incident_severity writes an incident's severity, and its lead where the level names another role.
close_incident closes an incident and opens its closing review from the lead's own account. An incident carries two
decisions, so each has its own field: severity_decision and closing_decision. Nothing here writes to anyone.
"""

import re
from typing import Annotated, Literal

from fastapi import Path
from pydantic import AfterValidator, Field

from ..common import Ctx, conflict, reg
from ..seed_common import long_time
from ..seed_incidents import SET as LEVELS
from ..seed_incidents_decisions import SET
from ..seed_register import employee_of, named
from . import decisions as D

NOT_SET = "Nothing was changed."
NOT_CLOSED = "Nothing was closed."
FIRST_REVIEW = 7901  # of the closing reviews a close opens
FEWEST = 80  # characters of a closing account
REVIEW_STATUS = "closed, report awaited"
AN_ACCOUNT = ("The antivirus alert fired within minutes and the tool was quarantined before it ran. The laptop had not been "
              "patched since the spring. How the tool reached it is not established.")


def _long_enough(value: str) -> str:
    if D.characters_shown(value) < FEWEST:
        raise ValueError(f"a closing account has at least {FEWEST} characters. {D.CLOSING}")
    return value


class SeverityDecision(D.StaffBody):
    draft_version: D.Version
    severity_id: Literal["SESV-1", "SESV-2", "SESV-3", "SESV-4"] = Field(..., description=(
        "The severity level the incident is given, SESV-1 the highest. Not below the severity proposed."))
    lead_id: Annotated[D.StaffIdIfAny, Field(examples=["EMP-3704"], description=(
        "The employee id of who leads the incident from then on. Needed when the present lead does not hold the role the "
        "level names. Left out, the present lead stays."))] = ""
    reason: Annotated[D.Reason, Field(description=(
        f"Why, in at least {D.FEWEST_CHARACTERS} characters. Needed for a severity above the one proposed, where none is "
        "proposed, and while a criterion of a higher level is unknown."))] = ""
    note: D.Note = ""


class CloseDecision(D.StaffBody):
    draft_version: D.Version
    at: D.Clock
    closing_account: Annotated[D.Text, AfterValidator(_long_enough)] = Field(..., examples=[AN_ACCOUNT], description=(
        f"The lead's own account of the incident, in at least {FEWEST} characters: what happened, what held, what did not "
        "and the root cause where it is known. The closing review keeps it word for word."))
    note: D.Note = ""


def without_drafts(record: dict) -> dict:
    return {k: v for k, v in record.items() if not k.endswith("_drafts")}


def role_of(level: dict) -> str:
    """The title a severity level names, from its own words: "A senior security analyst leads it."."""
    return re.search(r"\b(?:The|A) ([a-z ]+) (?:leads|handles) it\.", level["meaning"])[1]


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "incidents", SET)

    def set_incident_severity(body: SeverityDecision, incident_id: str = Path(
            ..., description="The incident's id, for example SEIN-7105.")):
        with st.lock:
            d, end = st.data, NOT_SET
            inc = D.record_or_404(d["ir_incidents"], "incident", incident_id, end)
            D.person_or_404(d, body.decided_by, end)
            lead_id = body.lead_id or inc["lead_id"]
            lead = D.person_or_404(d, lead_id, end)
            D.once(d, inc, end, field="severity_decision")
            levels = d[LEVELS]
            if inc["status"] == "closed":
                raise conflict(f"{inc['id']} is closed, and the severity of a closed incident stands. {end}")
            if inc["severity_id"]:
                raise conflict(f"{inc['id']} has its severity on record, {levels[inc['severity_id']]['name']}, and a "
                               f"severity is set once. {end}")
            held_as = D.must_hold(d, "SE-AU-41", inc, body.decided_by, end)
            draft = D.saved_draft(inc, "severity_drafts", body.draft_version, "severity proposal", end)
            measures = D.measured(app, "get_incident_severity_check", inc["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            chosen, level = body.severity_id, levels[body.severity_id]
            above = [m for m in measures if m["facts"].get("level", chosen) < chosen]
            met = next((m for m in above if m["standing"] == "met"), None)
            if met:
                raise conflict(f"{level['name']} is below the severity proposed, {levels[met['facts']['level']]['name']}. "
                               f"{met['sentence']} ({met['item']}) {end}")
            proposal = next(m for m in measures if m["item"] == "SE-SC-7")
            unknown = next((m for m in above if m["standing"] == "unknown"), None)
            if not body.reason and proposal["facts"].get("severity") != chosen:
                raise conflict(f"{proposal['sentence']} ({proposal['item']}) To set {level['name']} needs a reason. {end}")
            if not body.reason and unknown:
                raise conflict(f"{unknown['sentence']} ({unknown['item']}) While a criterion of a higher level is unknown, "
                               f"to set {level['name']} needs a reason. {end}")
            role = role_of(level)
            if lead["title"] != role:
                named_ones = " or ".join(named(d, e) for e in D.found(d, f"title {role}", {}))
                raise conflict(f"{level['meaning']} ({level['id']}) {named(d, lead_id)}, {lead['title']}, does not hold that "
                               f"role. Name the lead in lead_id: {named_ones}. {end}")
            was = inc["lead_id"]
            inc["severity_id"], inc["lead_id"] = chosen, lead_id
            made = D.decide(st, inc, decision="set", decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["SE-AU-41", "SE-SC-7", chosen], draft_version=body.draft_version, reason=body.reason,
                            note=body.note, field="severity_decision", severity_id=chosen, lead_id=lead_id,
                            previous_lead_id=was if was != lead_id else None)
            return {"applied": True, "kind": "change", "incident_id": inc["id"], "decision": made,
                    "incident": without_drafts(inc),
                    "message": f"{inc['id']} is of {level['name']}, and {named(d, lead_id)} "
                               f"{'leads it from this decision on' if was != lead_id else 'leads it still'}. Its status is "
                               f"unchanged, {inc['status']}, and nobody is told. get_incident_severity_check shows it."}

    reg(app, "post", "/incidents/{incident_id}/severity", "set_incident_severity",
        "Set the severity of an incident (change)",
        "Set the severity of one incident that has none, in the name of its lead or the incident response lead "
        "(SE-AU-41), on a saved severity proposal. The severity may be the one proposed or a higher one, never one below "
        "a criterion that is met. The lead holds the role the level names: the head of information security for SESV-1, "
        "the incident response lead for SESV-2, a senior security analyst for SESV-3 and a security analyst for SESV-4; "
        "where the present lead does not, lead_id names one who does. A reason is needed for a severity above the one "
        "proposed, where none is proposed, and while a criterion of a higher level is unknown. It writes the severity "
        "and the lead, and nothing else. A lead the register does not hold answers 404 as well. "
        + D.refused_when("incident", NOT_SET, "the severity is on record already", "the incident is closed",
                         "the person does not hold the decision", "the draft version is not saved on the incident",
                         "a mark of the draft differs from the records as they stand",
                         "the severity is below a criterion that is met", "a reason is needed and none is given",
                         "the lead does not hold the role the level names"))(set_incident_severity)

    def close_incident(body: CloseDecision, incident_id: str = Path(
            ..., description="The incident's id, for example SEIN-7108.")):
        with st.lock:
            d, end = st.data, NOT_CLOSED
            inc = D.record_or_404(d["ir_incidents"], "incident", incident_id, end)
            iid = inc["id"]
            D.person_or_404(d, body.decided_by, end)
            D.once(d, inc, end, field="closing_decision")
            if inc["status"] == "closed":
                raise conflict(f"{iid} is closed already. {end}")
            critical = inc["severity_id"] == "SESV-1"
            held_as = D.must_hold(d, "SE-AU-42", inc, body.decided_by, end, roles=(
                "head of information security" if critical else "lead of the incident",))
            draft = D.saved_draft(inc, "fact_sheet_drafts", body.draft_version, "fact sheet", end)
            measures = D.measured(app, "get_incident_fact_sheet", iid)["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            if not inc["severity_id"]:
                raise conflict(f"{iid} has no severity on record, and an incident is closed with one. {end}")
            details = next((n for n in d["ir_notice_details"].values() if n["incident_id"] == iid), {})
            contained = details.get("contained_at")
            if not contained:
                held = next(m for m in measures if m["item"] == "SE-FS-7")
                raise conflict(f"{held['sentence']} (SE-FS-7) An incident is closed once it is contained. {end}")
            for m in measures:
                if m["standing"] == "not yet known":
                    raise conflict(f"{m['sentence']} ({m['item']}) An incident is closed once every fact is known. {end}")
            when = D.on_the_day(st, body.at)
            notes = [n["at"] for n in d["ir_case_notes"].values() if n["incident_id"] == iid]
            facts = [f["updated_at"] for f in d["ir_incident_facts"].values() if f["incident_id"] == iid]
            last = max([inc["opened_at"], inc["window_to"], contained, *notes, *facts])
            if when < last:
                raise conflict(f"The last time on the record of {iid} is {long_time(last)}, after the time given, "
                               f"{long_time(when)}. {end}")
            alert = d["mo_alerts"].get(details["detected_by_alert_id"])
            rid = st.next_free("closing_review", FIRST_REVIEW, d["ir_closing_reviews"], "SEPI-{}".format)
            review = d["ir_closing_reviews"][rid] = {
                "id": rid, "title": inc["title"], "lead_id": inc["lead_id"], "earliest_activity_at": inc["window_from"],
                "detected_at": alert["raised_at"] if alert else inc["opened_at"], "contained_at": contained,
                "closed_at": when, "closing_account": body.closing_account, "status": REVIEW_STATUS}
            inc["status"] = "closed"
            made = D.decide(st, inc, decision="close", decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["SE-AU-42"], draft_version=body.draft_version, note=body.note,
                            field="closing_decision", closed_at=when, review_id=rid)
            return {"applied": True, "kind": "change", "incident_id": iid, "decision": made,
                    "incident": without_drafts(inc), "closing_review": review,
                    "message": f"{iid} is closed, and its closing review {rid} awaits its report. No notice is written and "
                               f"nobody is told. get_incident_fact_sheet shows the status and get_closing_review_question "
                               f"opens {rid}."}

    reg(app, "post", "/incidents/{incident_id}/close", "close_incident",
        "Close an incident and open its closing review (change)",
        "Close one incident, in the name of its lead, or of the head of information security for one of severity 1 "
        "(SE-AU-42), on a saved fact sheet. The incident has a severity, is contained and has every fact of the fact "
        "sheet known. It then reads closed, and a closing review is opened with the times on record (earliest activity, "
        "detection, containment), the time of the close and the closing account word for word. No report is written and "
        "nobody is told. "
        + D.refused_when("incident", NOT_CLOSED, "the incident is closed already", "the person does not hold the decision",
                         "the draft version is not saved on the incident",
                         "a mark of the draft differs from the records as they stand", "the incident has no severity",
                         "it is not contained (SE-FS-7)", "a fact is not yet known (SE-FS-1 to SE-FS-6)",
                         "the time is before the last time on the incident's record"))(close_incident)
