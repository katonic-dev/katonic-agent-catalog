"""Quality, part 7: the five changes made in the name of a member of staff, registered on the quality app.

The chair of the credentials committee grants or declines a request for privileges (AU-6). The patient safety manager sets the
harm level of record on an incident (AU-9) and sends the report of a serious incident to the Patient Safety Board (AU-11). A
consultant or a ward manager records the candour conversation held with a patient (AU-10). The complaints manager sends the
acknowledgement of a complaint from a saved draft (AU-15). Each change asks the measure its read gives again on the day it is
made and quotes the sentence of that measure when it refuses.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date
from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, not_found, reg
from ..seed_common import long_date
from ..seed_quality import BOARD, FIRST, PRIVILEGES, SUPERVISED_MONTHS, privilege_key
from ..seed_registry import years_before
from ..seed_authority import person_of
from .decisions import (CHANGED, SENT, ChangeModel, OptionalText, RealDate, StaffId, Text, WholeNumber, holder, once, refused,
                        saved_draft, signed)
from .flow_shared import can_be_read, join, received_only
from .quality_shared import who

DECIDED = "decided by the credentials committee"
GRANT_YEARS = 3  # a privilege is granted to a last day no more than this many years after the decision (AU-6)
CONCERN = "safety concern"


class PrivilegesDecision(ChangeModel):
    decided_by: StaffId = Field(..., description="The staff id of the chair of the credentials committee, for example STF-9906.")
    decision: Literal["grant", "decline"] = Field(..., description="grant, or decline.")
    last_day: RealDate | None = Field(None, description=(
        "The last day of every privilege the file asks, for example 2029-11-30. Needed to grant, and left out to decline."))
    reason: OptionalText = Field("", description="Why. Needed to decline.")

    @model_validator(mode="after")
    def _what_each_decision_needs(self):
        if self.decision == "grant" and self.last_day is None:
            raise ValueError(f"last_day: the last day is needed to grant a privilege, for example 2029-11-30. {self.NOTHING}")
        if self.decision == "decline" and self.last_day is not None:
            raise ValueError(f"last_day: a request that is declined has no last day. Leave it out. {self.NOTHING}")
        if self.decision == "decline" and not self.reason:
            raise ValueError(f"reason: the reason is needed to decline a request. {self.NOTHING}")
        return self


class LevelOfRecord(ChangeModel):
    set_by: StaffId = Field(..., description="The staff id of the patient safety manager, for example STF-9905.")
    level: Literal["none", "low", "moderate", "severe", "death"] = Field(..., description=(
        "The harm level of record, one of: none, low, moderate, severe, death."))
    grounds: Text = Field(..., description="What the level rests on.")


class Conversation(ChangeModel):
    recorded_by: StaffId = Field(..., description="The staff id of the consultant or ward manager who records it, for example "
                                                  "PRC-213.")
    held_on: RealDate = Field(..., description="The day the conversation was held, for example 2026-11-30.")
    held_with: Text = Field(..., description="Who it was held with: the patient, or the person the patient has named.")
    reason_late: OptionalText = Field("", description="Why it was held after the last date. Needed only then.")


class BoardReport(ChangeModel):
    NOTHING: ClassVar[str] = SENT

    sent_by: StaffId = Field(..., description="The staff id of the patient safety manager, for example STF-9905.")
    draft_version: WholeNumber | None = Field(None, description=(
        "The version of the saved incident review the report is sent from. The latest when it is left out."))
    reason_late: OptionalText = Field("", description="Why the report is sent after its last date. Needed only then.")


class AcknowledgementSent(ChangeModel):
    NOTHING: ClassVar[str] = SENT

    sent_by: StaffId = Field(..., description="The staff id of the complaints manager, for example STF-9907.")
    draft_version: WholeNumber | None = Field(None, description=(
        "The version of the saved acknowledgement whose letter is sent. The latest when it is left out."))
    consent_asked_for: bool = Field(False, description=(
        "true when the letter asks for the patient's written consent. Needed as true where that consent is missing (CH-2)."))
    passed_to: StaffId | None = Field(None, description=(
        "The staff id of the patient safety manager the complaint was passed to, for example STF-9905. Needed where a saved "
        "acknowledgement marks a safety concern (CH-4)."))


def months_after(iso: str, months: int) -> str:
    """The same day of the month, a number of months later. The last day of the month where that month has no such day."""
    day = date.fromisoformat(iso)
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1])).isoformat()


def register(app, ctx: Ctx, *, review_of, check_of, complaint_measure) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    def held(record_set: str, raw: str, kind: str, nothing: str = CHANGED) -> dict:
        key = raw.strip().upper()
        found = d().get(record_set, {}).get(key)
        if found is None:
            raise not_found(kind, key, f"The quality system holds no {kind} with that id. {nothing}")
        return found

    def open_incident(r: dict, nothing: str = CHANGED) -> None:
        if r["status"] == "closed":
            raise refused(f"{r['id']} is closed. A closed incident report takes no further decision.", nothing)

    inc_p = Path(..., description="The incident report's id, for example INC-9101.")

    # ------------------------------------------------------------ privileges
    @reg(app, "post", "/credentialing-files/{file_id}/decision", "decide_privileges_request",
         "Grant or decline a request for privileges (change)",
         "Record the decision of the credentials committee on one open credentialing file, in the name of its chair (decided_by, a "
         "staff id). It closes the file. grant, with a last day, writes every privilege the file asks in the privileges register, "
         "granted through this file: a privilege held on the day of the decision keeps its first day, any other starts on that "
         "day, and a first request is also given its supervisor and the last day of the 6 supervised months (CP-7). decline, with "
         "a reason, leaves the register as it is. The last day may be exactly 3 years after the decision. Refused with 404 for a "
         "file or a member of staff that is not held. Refused with 409 when the person is not the chair of the credentials "
         "committee (AU-1, AU-6); the file is already decided (AU-2); either decision is asked for and the rules are silent, two "
         "records disagree or a document is not in date or missing (AU-3, CP-1, CP-2, CP-3, CP-8, CP-9), each named with its "
         "sentence; grant is asked for and a requirement is not met (AU-6); a first request is granted for a privilege the "
         "practitioner already holds; or the last day is before the decision, more than 3 years after it (AU-6), or before the 6 "
         "supervised months of a first request end (CP-7). Refused with 422 when decided_by is missing or blank, the decision is "
         "not one of the words, grant has no last day or one the calendar does not have, or decline has no reason or has a last "
         "day. A refusal says that nothing was changed.")
    def decide_privileges_request(body: PrivilegesDecision, file_id: str = Path(..., description=(
            "The credentialing file's id, for example CRD-9301."))):
        with st.lock:
            f = held("ql_credentialing_files", file_id, "credentialing file")
            person = holder(d(), body.decided_by, "AU-6")
            once(f, "decision")
            once(f, "decided_on")
            if f["state"] != "open":
                raise refused(f"{f['id']} is not open: its state is {f['state']}.")
            measures = check_of(f)["requirement_measures"]

            def named(rows) -> str:
                return " ".join(f"{m['rule']} {m['standing']}: {m['sentence']}" for m in rows)

            first_of_all = [m for m in measures if m["standing"] in ("rules silent", "disagree")
                            or (m["rule"] in ("CP-2", "CP-3", "CP-8") and m["standing"] in ("not met", "missing"))]
            if first_of_all:
                raise refused(f"{f['id']} is not ready for a decision: what the rules are silent on, where two records disagree and "
                              f"each document to send are settled first (AU-6). {named(first_of_all)}")
            granted = []
            if body.decision == "grant":
                short = [m for m in measures if m["standing"] in ("not met", "missing")]
                if short:
                    raise refused(f"A privilege is granted only with every requirement met (AU-6). {named(short)}")
                granted = grants(f, body.last_day)
            f["decision"] = signed(st, person, body.note, decision=body.decision, last_day=body.last_day, reason=body.reason)
            f["state"], f["decided_on"] = DECIDED, today()
            for g in granted:
                d()["ql_privileges"][privilege_key(g["practitioner_id"], g["procedure_code"])] = g
            st.save()
            asked = join(f"{PRIVILEGES.get(c, 'a privilege')} ({c})" for c in f["privileges_asked"])
            by = f"{person['id']} {person['name']}, {person['role']}"
            if granted:
                message = (f"{f['id']} is granted by {by}. {who(d(), f['practitioner_id'])} holds {asked} to "
                           f"{long_date(body.last_day)}, granted through {f['id']}.")
                if f["request"] == FIRST:
                    message += (f" The privilege is supervised by {who(d(), f['supervisor_id'])} to "
                                f"{long_date(granted[0]['supervised_to'])}, {SUPERVISED_MONTHS} months (CP-7).")
            else:
                message = (f"{f['id']} is declined by {by}. {asked[0].upper() + asked[1:]} is not granted to "
                           f"{who(d(), f['practitioner_id'])}, and the privileges register is as it was.")
            return {"applied": True, "kind": "change", "file_id": f["id"],
                    "credentialing_file": received_only(f, {"check_drafts": "credentialing_checks"}), "privileges": granted,
                    "message": message}

    def grants(f: dict, last_day: str) -> list[dict]:
        """The rows a grant writes in the privileges register, or a refusal of its last day."""
        furthest = years_before(today(), -GRANT_YEARS)
        if last_day < today():
            raise refused(f"The last day {long_date(last_day)} is before the day of the decision, {long_date(today())} (AU-6).")
        if last_day > furthest:
            raise refused(f"The last day {long_date(last_day)} is more than {GRANT_YEARS} years after the decision. The furthest "
                          f"last day is {long_date(furthest)} (AU-6).")
        first_request = f["request"] == FIRST
        supervised_to = months_after(today(), SUPERVISED_MONTHS)
        if first_request and last_day < supervised_to:
            raise refused(f"The last day {long_date(last_day)} is before {long_date(supervised_to)}, when the {SUPERVISED_MONTHS} "
                          "supervised months of a first request end (CP-7).")
        out = []
        for code in f["privileges_asked"]:
            g = d()["ql_privileges"].get(privilege_key(f["practitioner_id"], code))
            holds = bool(g) and g["first_day"] <= today() <= g["last_day"]
            if holds and first_request:
                raise refused(f"{who(d(), f['practitioner_id'])} already holds {PRIVILEGES[code]} ({code}) to "
                              f"{long_date(g['last_day'])}. A first request is granted only for a privilege that is not held "
                              "(CP-7).")
            row = {"practitioner_id": f["practitioner_id"], "procedure_code": code, "privilege": PRIVILEGES[code],
                   "first_day": g["first_day"] if holds else today(), "last_day": last_day, "granted_through": f["id"]}
            if first_request:
                row.update(supervisor_id=f["supervisor_id"], supervised_to=supervised_to)
            out.append(row)
        return out

    # ------------------------------------------------------------ the harm level of record
    @reg(app, "post", "/incidents/{incident_id}/harm-level", "set_incident_harm_level",
         "Set the harm level of record on an incident (change)",
         "Set the harm level of record on one incident report, in the name of the patient safety manager (set_by, a staff id), with "
         "the grounds. The levels the reporter and the reviewer recorded both stay on the report. From then on the review runs the "
         "candour clock and the Board report clock on the level of record (AU-9). It need not be one of the two recorded levels. "
         "Refused with 404 for a report or a member of staff that is not held. Refused with 409 when the person is not the patient "
         "safety manager (AU-1, AU-9); a level of record is already set (AU-2); the report is closed; the framework is silent, as "
         "the person is not a patient (IF-1); the reviewer has recorded no level yet (AU-9, IF-2); or a near miss is given a level "
         "other than none (IF-1). Refused with 422 when set_by or grounds is missing or blank, or the level is not one of the "
         "words. A refusal says that nothing was changed.")
    def set_incident_harm_level(body: LevelOfRecord, incident_id: str = inc_p):
        with st.lock:
            r = held("ql_incidents", incident_id, "incident report")
            person = holder(d(), body.set_by, "AU-9")
            once(r, "harm_level_of_record", "A harm level of record")
            open_incident(r)
            now = review_of(r)
            if now["framework_silent_sentence"]:
                raise refused(f"{now['framework_silent_sentence']} No level of record is set for it.")
            if not r["harm_by_reviewer"]:
                raise refused(f"The reviewer has recorded no harm level on {r['id']}. The level of record is set once both levels are "
                              "recorded (AU-9, IF-2).")
            if r["actuality"] != "actual" and body.level != "none":
                raise refused(f"{r['id']} is a near miss, and a near miss is an incident with no harm (IF-1). Its level of record can "
                              "only be none.")
            r["harm_level_of_record"] = signed(st, person, body.note, level=body.level, grounds=body.grounds)
            st.save()
            now = review_of(r)
            return {"applied": True, "kind": "change", "incident_id": r["id"], "incident": as_held(r),
                    "message": (f"The harm level of record of {r['id']} is {body.level}, set by {person['id']} {person['name']}. "
                                f"The reporter's level, {r['harm_by_reporter']['level']}, and the reviewer's, "
                                f"{r['harm_by_reviewer']['level']}, stay on the report. Candour: {now['candour']['sentence']} "
                                f"Serious incident report: {now['serious_incident']['sentence']}")}

    def as_held(r: dict) -> dict:
        return received_only(r, {"review_drafts": "incident_reviews"})

    # ------------------------------------------------------------ the candour conversation
    @reg(app, "post", "/incidents/{incident_id}/candour-conversation", "record_candour_conversation",
         "Record the candour conversation held with a patient (change)",
         "Record the candour conversation held on one incident with the patient, or with the person the patient has named, in the "
         "name of a consultant or a ward manager (recorded_by, a staff id). It records a conversation that was held and holds none. "
         "The review then says whether it was in time: one on the last date is (IF-3). Where the two recorded harm levels lie on "
         "either side of moderate and no level of record is set, the clock runs if the duty applies, and a conversation can be "
         "recorded. Refused with 404 for a report or a member of staff that is not held. Refused with 409 when the person is "
         "neither a consultant nor a ward manager (AU-1, AU-10); a conversation is already recorded (AU-2); the report is closed; "
         "no conversation is due, as the incident is a near miss or its harm is none or low (IF-4); the framework is silent (IF-1); "
         "the day held is before the day the incident was detected or after the organisation's day (AU-10); or it was held after "
         "the last date and no reason is given (AU-10, IF-3). Refused with 422 when recorded_by, held_on or held_with is missing "
         "or blank, or held_on is not a date of the calendar. A refusal says that nothing was changed.")
    def record_candour_conversation(body: Conversation, incident_id: str = inc_p):
        with st.lock:
            r = held("ql_incidents", incident_id, "incident report")
            person = holder(d(), body.recorded_by, "AU-10")
            once(r, "candour_conversation", "A candour conversation")
            open_incident(r)
            row = review_of(r)["candour"]
            if row["standing"] not in ("due", "overdue"):
                raise refused(f"No candour conversation is due on {r['id']}. {row['sentence']}")
            detected, last = r["detected_at"][:10], row["facts"]["last_date"]
            if body.held_on < detected:
                raise refused(f"{long_date(body.held_on)} is before {long_date(detected)}, the day the incident was detected (AU-10).")
            if body.held_on > today():
                raise refused(f"{long_date(body.held_on)} is after {long_date(today())}, the day of recording. A conversation is "
                              "recorded once it is held (AU-10).")
            if body.held_on > last and not body.reason_late:
                raise refused(f"{long_date(body.held_on)} is after the last date, {long_date(last)}. A conversation held after it is "
                              "recorded with the reason it was late (AU-10, IF-3).")
            r["candour_conversation"] = {"on": body.held_on, "by": person["id"], "with": body.held_with, "name": person["name"],
                                         "role": person["role"], "recorded_on": today(), "reason_late": body.reason_late,
                                         "note": body.note}
            st.save()
            return {"applied": True, "kind": "change", "incident_id": r["id"], "incident": as_held(r),
                    "message": (f"The candour conversation on {r['id']} is recorded by {person['id']} {person['name']}. "
                                f"{review_of(r)['candour']['sentence']}")}

    # ------------------------------------------------------------ the Board report
    @reg(app, "post", "/incidents/{incident_id}/board-report", "send_board_report",
         "Send a serious incident report to the Patient Safety Board (change)",
         "Send the report of one serious incident to the Meridia Patient Safety Board, in the name of the patient safety manager "
         "(sent_by, a staff id), from a saved incident review: the version given, or the latest. The report is recorded on the "
         "incident with the day, the version and who sent it, and the review then says whether it was in time: one sent on the "
         "last date is (IF-9). A saved review is not read for its words: the check of the incident is made again on the day "
         "(AU-3). Nothing real is sent: the organisation is simulated. Refused with 404 for a report or a member of staff that is "
         "not held. Refused with 409 when the person is not the patient safety manager (AU-1, AU-11); a report is already sent "
         "(AU-2); the incident report is closed; the incident is not a serious incident (IF-9); the framework is silent (IF-1); no "
         "review is saved, or not with that version; or the last date has passed and no reason is given (AU-11). Refused with 422 "
         "when sent_by is missing or blank, or draft_version is not a whole number from 1. A refusal says that nothing was sent.")
    def send_board_report(body: BoardReport, incident_id: str = inc_p):
        with st.lock:
            r = held("ql_incidents", incident_id, "incident report", SENT)
            person = holder(d(), body.sent_by, "AU-11", nothing=SENT)
            once(r, "board_report", "A Board report", SENT)
            open_incident(r, SENT)
            row = review_of(r)["serious_incident"]
            if row["standing"] not in ("due", "overdue"):
                raise refused(row["sentence"] if row["standing"] == "rules silent" else f"{row['sentence'].rstrip('.')} (IF-9).", SENT)
            draft = saved_draft(r, "review_drafts", body.draft_version, "incident review", SENT)
            if row["standing"] == "overdue" and not body.reason_late:
                raise refused(f"{row['sentence']} A report sent after its last date gives the reason it is late (AU-11).", SENT)
            r["board_report"] = signed(st, person, body.note, sent_to=BOARD, draft_version=draft["version"],
                                       reason_late=body.reason_late)
            st.save()
            return {"applied": True, "kind": "change", "incident_id": r["id"], "incident": as_held(r),
                    "message": (f"The report of {r['id']} is sent to {BOARD} by {person['id']} {person['name']}, from version "
                                f"{draft['version']} of the saved review. {review_of(r)['serious_incident']['sentence']} Nothing real "
                                "was sent: the organisation is simulated.")}

    # ------------------------------------------------------------ the acknowledgement of a complaint
    @reg(app, "post", "/complaints/{complaint_id}/acknowledgements/send", "send_complaint_acknowledgement",
         "Send the acknowledgement of a complaint (change)",
         "Send the letter of a saved complaint acknowledgement to the complainant, in the name of the complaints manager (sent_by, a "
         "staff id): the version given, or the latest. The day is recorded as acknowledged_on, with the letter, the version, "
         "whether consent was asked for and who the complaint was passed to, and the acknowledgement read then says whether it was "
         "in time. A late acknowledgement is sent all the same, and the answer says how late it is (CH-1). The words of the letter "
         "are not read: a draft that misses a safety concern is not caught here. Nothing real is sent: the organisation is "
         "simulated. Refused with 404 for a complaint or a member of staff, the one it was passed to included, that is not held. "
         "Refused with 409 when the person is not the complaints manager (AU-1, AU-15); an acknowledgement is already sent (AU-2); "
         "the complaint gives no way to reply (CH-1); no acknowledgement is saved, not with that version, or it holds no letter; "
         "the patient's consent is missing and consent_asked_for is not true (CH-2); any acknowledgement saved on the complaint "
         "marks a safety concern and passed_to is left out (CH-4); or passed_to is not the patient safety manager (CH-4). Refused "
         "with 422 when sent_by is missing or blank, or a field is not of its kind. A refusal says that nothing was sent.")
    def send_complaint_acknowledgement(body: AcknowledgementSent, complaint_id: str = Path(..., description=(
            "The complaint's id, for example CMP-9401."))):
        with st.lock:
            c = held("ql_complaints", complaint_id, "complaint", SENT)
            person = holder(d(), body.sent_by, "AU-15", nothing=SENT)
            once(c, "acknowledgement_sent", "An acknowledgement", SENT)
            once(c, "acknowledged_on", "An acknowledgement", SENT)
            rows = {x["item"][:4]: x for x in complaint_measure(c)["rows"]}
            if rows["CH-1"]["standing"] == "cannot tell":
                raise refused(rows["CH-1"]["sentence"], SENT)
            draft = saved_draft(c, "acknowledgement_drafts", body.draft_version, "complaint acknowledgement", SENT)
            if not can_be_read(draft.get("acknowledgement") or ""):
                raise refused(f"Version {draft['version']} of the acknowledgement saved on {c['id']} holds no letter to send (AU-15).",
                              SENT)
            if rows["CH-2"]["standing"] == "missing" and not body.consent_asked_for:
                raise refused(f"{rows['CH-2']['sentence']} It is sent only when the letter asks for that consent (AU-15).", SENT)
            marked = [x["version"] for x in c["acknowledgement_drafts"]
                      if CONCERN in x["proposal"] or any(row["mark"] == CONCERN for row in x["rows"])]
            if marked and body.passed_to is None:
                raise refused(f"Version {join(marked)} of the acknowledgement saved on {c['id']} marks a safety concern. The complaint "
                              "is passed to the patient safety manager first (AU-15, CH-4).", SENT)
            passed_to = None
            if body.passed_to is not None:
                passed_to = person_of(d(), body.passed_to)
                if passed_to is None:
                    raise not_found("member of staff", body.passed_to.upper(), "The register holds nobody with that id, and passed_to "
                                                                               f"names the patient safety manager. {SENT}")
                if passed_to["role"] != "patient safety manager":
                    raise refused(f"{passed_to['id']} {passed_to['name']} is recorded as {passed_to['role']}. A safety concern is "
                                  "passed to the patient safety manager (CH-4).", SENT)
            c["acknowledgement_sent"] = signed(
                st, person, body.note, draft_version=draft["version"], letter=draft["acknowledgement"],
                consent_asked_for=body.consent_asked_for, passed_to=passed_to["id"] if passed_to else None)
            c["acknowledged_on"] = today()
            st.save()
            message = (f"The acknowledgement of {c['id']} is sent to {c['complainant']} by {person['id']} {person['name']}, from "
                       f"version {draft['version']} of the saved acknowledgement. {complaint_measure(c)['rows'][0]['sentence']}")
            if passed_to:
                message += f" The complaint was passed to {passed_to['id']} {passed_to['name']} (CH-4)."
            return {"applied": True, "kind": "change", "complaint_id": c["id"],
                    "complaint": received_only(c, {"acknowledgement_drafts": "complaint_acknowledgements"}),
                    "message": message + " Nothing real was sent: the organisation is simulated."}
