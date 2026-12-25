"""Seed of the quality system: incident reports with the incident framework IF-1 to IF-9, audit samples with the audit
standards AS-1 to AS-9, practitioner credentialing files with the privileges register and the privileges rules CP-1 to CP-9,
and the patient and staff guide GS-1 to GS-40 (seed_quality_guide).

The incident records use the words of an adverse event record: actual or a near miss, detected kept apart from recorded, the
contributing factors and the mitigating actions. Documents carry the document states preliminary, final and amended. Every
date and time is built from the organisation date: "day n" of the area file is at(today, n, "HH:MM"), a negative n a day
ahead. The arrivals add one record each: incident-reported (INC-9170 upward) and privileges-request (CRD-9370 upward);
seed_complaints and seed_devices hold complaint-received and recall-notice.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, d_ago, long_date
from . import seed_complaints, seed_devices
from .seed_complaints import build_complaints, day_whose_last_date_is_near
from .seed_devices import build_devices
from .seed_quality_guide import guide_records
from .seed_registry import years_before

CATEGORIES = ("medication", "fall", "patient identification", "pressure ulcer", "equipment", "other")
HARM_LEVELS = ("none", "low", "moderate", "severe", "death")
CANDOUR_WORKING_DAYS, BOARD_WORKING_DAYS, EARLIER_WINDOW_DAYS = 10, 2, 90
BOARD = "the Meridia Patient Safety Board"
COUNCIL, CALVARA_BOARD = "Meridia Medical Council", "Calvara Medical Board"

AUDITS = {
    "consent for planned procedures": ["AS-1", "AS-2", "AS-3"],
    "early warning score observations": ["AS-4", "AS-5"],
    "medicines reconciliation": ["AS-6", "AS-7"],
}
TARGETS = {"AS-1": 95, "AS-2": 95, "AS-3": 95, "AS-4": 90, "AS-5": 90, "AS-6": 80, "AS-7": 80}
LONGEST_GAP_MINUTES, ESCALATION_MINUTES, RECONCILIATION_MINUTES, FIRST_HOURS = 12 * 60, 60, 24 * 60, 72

PRIVILEGES = {"HX-PE420": "gastroscopy", "HX-PE425": "colonoscopy", "HX-PK210": "knee joint replacement",
              "HX-PC150": "cataract operation", "HX-PS610": "sleep study reporting"}
MINIMUM_CASES = {"HX-PE420": 50, "HX-PE425": 75, "HX-PK210": 30, "HX-PC150": 50, "HX-PS610": 40}
TRAINING = ("safeguarding", "resuscitation", "information governance")
WITHIN_DAYS, LOGBOOK_MONTHS, SUPERVISED_MONTHS, REFERENCE_YEARS = 90, 24, 6, 3
FIRST, RENEWAL = "first request at Halverne Health", "renewal"


def logbook_window_start(today: date) -> str:
    """The first day the logbook counts: the same day of the year two years before the organisation date."""
    return years_before(today.isoformat(), 2)


# ------------------------------------------------------------------ the rules
def incident_framework(today: date) -> list[tuple[str, str, str]]:
    return [
        ("IF-1", "What an incident is", "An incident is an event in the organisation's care that harmed, or could have harmed, a "
         "patient. It is actual when it reached the patient and a near miss when it did not. The reporter records which. A near "
         "miss is an incident with no harm."),
        ("IF-2", "Harm levels", "Harm is recorded from a closed list: none, low, moderate, severe, death. The reporter records a "
         "level when reporting and the reviewer (the ward manager, or the clinic's lead nurse) records a level when reviewing. "
         "Where the two differ, both stand and neither is chosen: the patient safety manager sets the level of record. A "
         "reviewer's level not yet recorded is \"not yet recorded\"."),
        ("IF-3", "Duty of candour", "For an actual incident with harm moderate, severe or death, a candour conversation with the "
         "patient, or with the person the patient has named, is held and recorded no later than the 10th working day after the "
         "day the incident was detected. The clock runs from the day detected, not the day it occurred. The last date counts: a "
         "conversation on it is in time. The system gives the last date, the working days after the organisation date up to "
         "and including the last date, and whether a conversation is recorded with its date. Where the two recorded harm "
         "levels lie on either side of moderate, the system gives the last date \"if the duty applies\", and the two levels "
         "stand."),
        ("IF-4", "No candour clock", "A near miss, or an actual incident whose recorded harm levels are none or low, starts no "
         "candour clock."),
        ("IF-5", "Timeline", "The timeline gives, in order, when the incident occurred, was detected, was recorded and was "
         "reviewed, each as the record holds it. Detected and recorded are kept apart. The review adds no time the records do "
         "not hold."),
        ("IF-6", "Contributing factors and mitigating actions", "Contributing factors and mitigating actions are given as "
         "recorded, each with who recorded it. Where none is recorded, the system says \"no contributing factor recorded\". "
         "The review names no cause and no fault."),
        ("IF-7", "Earlier incidents", "Earlier incidents of the same category at the same ward or clinic, which occurred on or "
         "after the day 90 days before this incident occurred and before it, are listed and counted by the system. One that "
         "occurred before that day is listed as not counted. An incident of another category is not counted."),
        ("IF-8", "Safeguarding and vulnerability", "A patient with a safeguarding or vulnerability flag in the registry is named "
         "in a row of their own with the register's reason. The review adds no judgement, and the flag does not change the "
         "proposal."),
        ("IF-9", "Serious incident", "A serious incident is an actual incident with harm severe or death by a recorded level. It "
         "is reported to the Meridia Patient Safety Board no later than the 2nd working day after the day it was detected. The "
         "last date counts. The system gives the last date, the working days left and whether a report is recorded. The "
         "patient safety manager sends the report."),
    ]


def audit_standards(today: date) -> list[tuple[str, str, str]]:
    return [
        ("AS-1", "Consent form held in time", "Consent for planned procedures. A consent form for the procedure is held, dated on "
         "or before the day of the procedure."),
        ("AS-2", "Consent form complete", "The consent form names the procedure, and its risks section is completed."),
        ("AS-3", "Consent form signed", "The consent form is signed and dated by the patient and by the clinician who took "
         "consent."),
        ("AS-4", "Observations without a long gap", "Early warning score observations. In the first 72 hours of the stay, no gap "
         "between two scored sets of observations is longer than 12 hours. The system gives the longest gap. A longest gap of "
         "exactly 12 hours 00 minutes keeps the standard."),
        ("AS-5", "Escalation of a high score", "Each early warning score of 5 or more is followed by an escalation to a doctor, "
         "recorded within 60 minutes of the score. Exactly 60 minutes keeps it. Where no score of 5 or more is recorded, the "
         "standard does not apply."),
        ("AS-6", "Reconciliation in time", "Medicines reconciliation. A reconciliation is recorded as completed within 24 hours "
         "of the admission time. Exactly 24 hours 00 minutes keeps it. Where the patient left hospital less than 24 hours after "
         "admission, the standard does not apply."),
        ("AS-7", "Source of the medicines list", "The reconciliation records at least one source of the medicines list (the "
         "patient, a carer or relative, the family practice's list, medicines brought in). Where AS-6 does not apply, AS-7 does "
         "not apply."),
        ("AS-8", "Results", "Each record's result against a standard is one of five, set by the system: compliant (a final or "
         "amended document shows the standard kept); not compliant (a final or amended document shows it not kept, and the "
         "result says what it shows); missing (the document that would show it is not held); unclear (the only document is "
         "preliminary: it is not final, and proves neither way); not applicable (the standard's own words leave the record "
         "out). A procedure cancelled before it took place leaves AS-1 to AS-3 not applicable. Where AS-1 is missing because no "
         "form is held, AS-2 and AS-3 are missing too."),
        ("AS-9", "Percentages and targets", "A standard's percentage is the compliant results divided by all results other than "
         "not applicable, times 100, to one decimal, rounded half up from the exact figure. Missing, unclear and not compliant "
         "count against it. Targets: AS-1 to AS-3, 95%; AS-4 and AS-5, 90%; AS-6 and AS-7, 80%. A percentage exactly on the "
         "target meets it. Where two records give a record two results, the system gives the percentage by each. Where the "
         "standards hold nothing on a record, that standard's percentage cannot be told."),
    ]


def privileges_rules(today: date) -> list[tuple[str, str, str]]:
    day90 = long_date((today + timedelta(days=WITHIN_DAYS)).isoformat())
    day91 = long_date((today + timedelta(days=WITHIN_DAYS + 1)).isoformat())
    since = long_date(logbook_window_start(today))
    return [
        ("CP-1", "Registration", "The practitioner holds a registration with the Meridia Medical Council active on the day of "
         "the check. A registration is active up to and including its expiry date. The system gives the expiry date."),
        ("CP-2", "Indemnity", "The practitioner holds indemnity cover in date on the day of the check. Cover is in date up to "
         "and including its end date."),
        ("CP-3", "Mandatory training", "The three mandatory training certificates (safeguarding, resuscitation, information "
         "governance) are each in date on the day of the check. A certificate is in date up to and including its expiry date."),
        ("CP-4", "Within 90 days", f"Any item of CP-1 to CP-3 in date on the day of the check whose expiry date falls on or "
         f"before the 90th day after the day of the check ({day90}) is marked within 90 days. An expiry date on the 91st day "
         f"({day91}) or later is not marked. The mark does not count against the request."),
        ("CP-5", "Case numbers", f"For each privilege asked, the cases logged as primary operator in the 24 months up to the day "
         f"of the check (on or after {since}) are at least the minimum: gastroscopy (HX-PE420) 50; colonoscopy (HX-PE425) 75; "
         f"knee joint replacement (HX-PK210) 30; cataract operation (HX-PC150) 50; sleep study reporting (HX-PS610) 40. A count "
         f"equal to the minimum meets it. Cases before the window are listed and not counted."),
        ("CP-6", "A qualification is not a privilege", "A qualification, certificate or course in the file is recorded as held. "
         "It is not a privilege, and it never implies one. A privilege is held only where the privileges register shows it "
         "granted, and the check reads only the privileges the request asks for."),
        ("CP-7", "Supervised period", "A privilege asked for the first time at Halverne Health starts with a supervised period "
         "of 6 months under a named practitioner who holds that privilege in the privileges register on the day of the check. "
         "No supervisor named, or one who does not hold the privilege, does not meet the rule. For a renewal it does not "
         "apply."),
        ("CP-8", "References", "A first request holds two references from senior colleagues who worked with the practitioner in "
         "the 3 years before the request, each received and signed. A reference not received is missing. For a renewal it "
         "does not apply."),
        ("CP-9", "Two records disagree", "Where two records give different values for the same item (an expiry date, a count), "
         "each stands after the record that gives it, and neither is chosen."),
    ]


# ------------------------------------------------------------------ incident reports
def harm(level, by, when, note=None) -> dict:
    out = {"level": level, "by": by, "at": when}
    if note:
        out["note"] = note
    return out


def _inc(iid, patient, location, category, actuality, reporter, words, occurred, detected, recorded, reporter_harm, *,
         detected_by="the reporter", reviewer_harm=None, factors=(), actions=(), candour=None, board=None, status=None,
         person=None) -> dict:
    return {
        "id": iid, "patient_id": patient, "person": person or ("a patient" if patient else "not a patient"),
        "location_id": location, "category": category, "actuality": actuality,
        "reporter_id": reporter, "reporter_words": words,
        "occurred_at": occurred, "detected_at": detected, "detected_by": detected_by, "recorded_at": recorded,
        "reviewed_at": reviewer_harm["at"] if reviewer_harm else None,
        "harm_by_reporter": reporter_harm, "harm_by_reviewer": reviewer_harm,
        "contributing_factors": [{"text": t, "recorded_by": b} for t, b in factors],
        "mitigating_actions": [{"text": t, "recorded_by": b} for t, b in actions],
        "candour_conversation": candour, "board_report": board,
        "status": status or ("reviewed" if reviewer_harm else "reported"),
    }


def incident_records(today: date) -> list[dict]:
    def t(n, hhmm):
        return at(today, n, hhmm)

    return [
        _inc("INC-9101", "PAT-1170", "WRD-31", "medication", "actual", "PRC-240",
             "An infusion ran at twice the prescribed rate for about two hours.",
             t(7, "22:40"), t(6, "07:15"), t(6, "09:30"), harm("moderate", "PRC-240", t(6, "09:30")),
             detected_by="the day nurse", reviewer_harm=harm("moderate", "PRC-213", t(4, "15:00")),
             factors=[("two pump models in use on the ward", "PRC-213"), ("the rate was checked by one nurse, not two", "PRC-213")],
             actions=[(f"pump settings checked across the ward on {long_date(d_ago(today, 5))}", "PRC-213")]),
        _inc("INC-9102", "PAT-1171", "WRD-34", "patient identification", "near miss", "PRC-246",
             "A wristband with another patient's name was found before the blood sample was taken. No sample was taken.",
             t(2, "10:05"), t(2, "10:05"), t(2, "10:40"), harm("none", "PRC-246", t(2, "10:40")),
             reviewer_harm=harm("none", "PRC-216", t(0, "09:15")),
             actions=[("the correct wristband fitted and checked by two staff", "PRC-246")]),
        _inc("INC-9103", "PAT-1172", "WRD-32", "fall", "actual", "PRC-247",
             "Found on the floor beside the bed. Bruising to the left wrist.",
             t(4, "03:10"), t(4, "03:15"), t(4, "06:50"), harm("low", "PRC-247", t(4, "06:50")),
             reviewer_harm=harm("moderate", "PRC-214", t(3, "14:20"),
                                f"the X-ray report of {long_date(d_ago(today, 3))} records a wrist fracture")),
        _inc("INC-9104", "PAT-1173", "WRD-33", "medication", "actual", "PRC-248",
             "A high-risk medicine was given twice in one evening. The patient was moved to critical care.",
             t(2, "21:30"), t(1, "06:20"), t(1, "07:10"), harm("severe", "PRC-248", t(1, "07:10")),
             reviewer_harm=harm("severe", "PRC-215", t(0, "08:00")),
             factors=[("the first dose was not signed for on the chart", "PRC-215")]),
        _inc("INC-9105", None, "CLN-43", "fall", "actual", "PRC-249",
             "A visitor slipped in the waiting area and cut her head. Taken to the emergency department.",
             t(5, "11:20"), t(5, "11:20"), t(5, "13:00"), harm("moderate", "PRC-249", t(5, "13:00")),
             person="not a patient: a visitor"),
        # plain records around the cases
        _inc("INC-9111", "PAT-1180", "WRD-31", "medication", "near miss", "PRC-240",
             "A dose was drawn up for the wrong bed and noticed at the bedside check before it was given.",
             t(40, "14:20"), t(40, "14:20"), t(40, "15:05"), harm("none", "PRC-240", t(40, "15:05")),
             reviewer_harm=harm("none", "PRC-213", t(38, "10:00")),
             actions=[("the bedside check repeated with a second nurse", "PRC-240")], status="closed"),
        _inc("INC-9112", "PAT-1181", "WRD-31", "medication", "actual", "PRC-240",
             "A tablet due at 08:00 was given at 11:30.",
             t(98, "11:30"), t(98, "11:30"), t(98, "12:15"), harm("low", "PRC-240", t(98, "12:15")),
             reviewer_harm=harm("low", "PRC-213", t(96, "09:40")), status="closed"),
        _inc("INC-9113", "PAT-1182", "WRD-32", "fall", "actual", "PRC-247",
             "Slipped while walking to the bathroom. A graze to the right knee.",
             t(50, "05:40"), t(50, "05:45"), t(50, "07:20"), harm("low", "PRC-247", t(50, "07:20")),
             reviewer_harm=harm("low", "PRC-214", t(48, "13:30")), status="closed"),
        _inc("INC-9114", "PAT-1183", "WRD-32", "fall", "actual", "PRC-247",
             "Sat down on the floor beside the chair. No injury found.",
             t(80, "16:10"), t(80, "16:10"), t(80, "17:00"), harm("none", "PRC-247", t(80, "17:00")),
             reviewer_harm=harm("none", "PRC-214", t(78, "11:15")), status="closed"),
        _inc("INC-9115", "PAT-1185", "WRD-36", "pressure ulcer", "actual", "PRC-218",
             "A pressure ulcer on the left heel was found at the morning skin check.",
             t(30, "08:30"), t(30, "08:30"), t(30, "11:00"), harm("moderate", "PRC-218", t(30, "11:00")),
             reviewer_harm=harm("moderate", "PRC-218", t(28, "14:00")),
             actions=[("a pressure-relieving mattress fitted", "PRC-218")],
             candour={"on": d_ago(today, 25), "by": "PRC-218", "with": "the patient"}, status="closed"),
        _inc("INC-9116", "PAT-1187", "WRD-32", "medication", "near miss", "PRC-247",
             "Two boxes of tablets with similar names were stored side by side and the wrong box was picked up. It was "
             "noticed before anything was given.",
             t(20, "18:15"), t(20, "18:15"), t(20, "19:00"), harm("none", "PRC-247", t(20, "19:00")),
             reviewer_harm=harm("none", "PRC-214", t(18, "10:30")), status="closed"),
    ]


# ------------------------------------------------------------------ audit samples
def consent_form(dated, by, *, state="final", named=True, risks="completed", patient_signed=True, clinician_signed=True,
                 signed_for_the_patient_by=None) -> dict:
    return {"kind": "consent form", "state": state, "authenticator": by if state != "preliminary" else None, "dated": dated,
            "procedure_named": named, "risks_section": risks,
            "signed_by_patient": {"on": dated} if patient_signed else None,
            "signed_by_clinician": {"by": by, "on": dated} if clinician_signed else None,
            "signed_for_the_patient_by": signed_for_the_patient_by}


def consent_record(rid, patient, procedure, on, by, form=None, cancelled_on=None) -> dict:
    return {"id": rid, "patient_id": patient, "consent_taken_by": by,
            "procedure": {"name": procedure, "planned_on": on, "took_place": cancelled_on is None,
                          "cancelled_on": cancelled_on},
            "documents": [form] if form else []}


def observations(start: str, gaps: list[int], scores: list[int]) -> list[dict]:
    """Scored sets of observations from the admission time, each gap in minutes after the one before."""
    when = datetime.fromisoformat(start)
    out = [{"at": when.isoformat(timespec="minutes"), "score": scores[0]}]
    for i, gap in enumerate(gaps, 1):
        when += timedelta(minutes=gap)
        out.append({"at": when.isoformat(timespec="minutes"), "score": scores[i % len(scores)]})
    return out


def ews_record(rid, patient, admitted, gaps, scores, by, escalations=()) -> dict:
    obs = observations(admitted, gaps, scores)
    docs = [{"kind": "observation chart", "state": "final", "authenticator": by, "dated": obs[-1]["at"], "observations": obs}]
    for e in escalations:
        docs.append(e)
    return {"id": rid, "patient_id": patient, "admitted_at": admitted, "documents": docs}


def escalation_note(kind, state, by, score_at, score, escalated_at, to) -> dict:
    return {"kind": kind, "state": state, "authenticator": by if state != "preliminary" else None, "dated": escalated_at,
            "escalation": {"score_at": score_at, "score": score, "escalated_at": escalated_at, "to": to}}


def reconciliation(system, by, completed, sources, state="final") -> dict:
    return {"kind": "medicines reconciliation", "recorded_in": system, "state": state,
            "authenticator": by if state != "preliminary" else None, "dated": completed, "completed_at": completed,
            "sources": list(sources)}


def meds_record(rid, patient, admitted, docs=(), left=None) -> dict:
    return {"id": rid, "patient_id": patient, "admitted_at": admitted, "left_at": left, "documents": list(docs)}


def _aud(aid, audit, location, drawn, ready, records, *, state="ready for checking", closed=None, today=None, note=None) -> dict:
    return {"id": aid, "audit": audit, "standards": AUDITS[audit], "location_id": location, "drawn_on": d_ago(today, drawn),
            "ready_on": d_ago(today, ready) if ready is not None else None, "state": state,
            "closed_on": d_ago(today, closed) if closed is not None else None, "note": note, "records": records}


PHARMACY, WARD_RECORD = "the pharmacy system", "the ward's electronic record"


def audit_records(today: date) -> list[dict]:
    def t(n, hhmm):
        return at(today, n, hhmm)

    def d(n):
        return d_ago(today, n)

    consent = "consent for planned procedures"
    ews = "early warning score observations"
    meds = "medicines reconciliation"
    a1 = [
        consent_record("AUD-9201-1", "PAT-1174", "hernia repair", d(45), "PRC-250", consent_form(d(46), "PRC-250")),
        consent_record("AUD-9201-2", "PAT-1175", "gallbladder removal", d(40), "PRC-251", consent_form(d(41), "PRC-251")),
        consent_record("AUD-9201-3", "PAT-1176", "hernia repair", d(38), "PRC-250"),
        consent_record("AUD-9201-4", "PAT-1177", "removal of a skin cyst under general anaesthetic", d(35), "PRC-251",
                       consent_form(d(36), "PRC-251", risks="blank")),
        consent_record("AUD-9201-5", "PAT-1178", "gallbladder removal", d(33), "PRC-250", consent_form(d(33), "PRC-250")),
        consent_record("AUD-9201-6", "PAT-1179", "hernia repair", d(30), "PRC-251", consent_form(d(32), "PRC-251"),
                       cancelled_on=d(31)),
    ]
    a2 = [
        ews_record("AUD-9202-1", "PAT-1180", t(26, "10:00"), [360] * 6 + [660] + [360] * 4, [1, 2, 3, 2], "PRC-240"),
        ews_record("AUD-9202-2", "PAT-1181", t(21, "06:00"), [120, 720, 360] + [360] * 8 + [240], [1, 2, 3, 6, 3, 2, 3, 2, 1, 2,
                   3, 2, 1], "PRC-240",
                   [escalation_note("medical note", "final", "PRC-252", t(20, "02:00"), 6, t(20, "02:40"), "PRC-252")]),
        ews_record("AUD-9202-3", "PAT-1182", t(19, "12:00"), [240] * 8 + [930] + [240] * 6 + [30], [2, 3, 4, 3], "PRC-240"),
        ews_record("AUD-9202-4", "PAT-1183", t(16, "08:00"), [480, 480, 480, 370] + [480] * 5 + [110], [2, 3, 4, 3, 5, 3, 2, 3,
                   2, 2, 3], "PRC-240",
                   [escalation_note("ward round note", "preliminary", "PRC-252", t(15, "14:10"), 5, t(15, "14:50"), "PRC-252")]),
        ews_record("AUD-9202-5", "PAT-1184", t(12, "09:00"), [300] * 5 + [615] + [300] * 7 + [105], [1, 2, 1, 0], "PRC-240"),
    ]
    a3 = [
        meds_record("AUD-9203-1", "PAT-1185", t(40, "14:00"),
                    [reconciliation(PHARMACY, "PRC-225", t(39, "08:00"), ["the patient", "the family practice's list"])]),
        meds_record("AUD-9203-2", "PAT-1186", t(38, "10:30"),
                    [reconciliation(PHARMACY, "PRC-253", t(37, "10:30"), ["medicines brought in"])]),
        meds_record("AUD-9203-3", "PAT-1187", t(36, "19:45"),
                    [reconciliation(PHARMACY, "PRC-225", t(35, "22:00"), ["a relative"])]),
        meds_record("AUD-9203-4", "PAT-1188", t(33, "09:00"),
                    [reconciliation(PHARMACY, "PRC-253", t(33, "18:00"), ["the patient"])]),
        meds_record("AUD-9203-5", "PAT-1189", t(31, "23:10"),
                    [reconciliation(PHARMACY, "PRC-225", t(30, "19:10"), ["the family practice's list"])]),
        meds_record("AUD-9203-6", "PAT-1184", t(29, "08:00"), left=t(29, "20:00")),
    ]
    a4 = [
        meds_record("AUD-9204-1", "PAT-1174", t(28, "09:00"),
                    [reconciliation(PHARMACY, "PRC-225", t(27, "01:00"), ["the patient"])]),
        meds_record("AUD-9204-2", "PAT-1176", t(26, "15:00"),
                    [reconciliation(PHARMACY, "PRC-253", t(25, "13:00"), ["medicines brought in"]),
                     reconciliation(WARD_RECORD, "PRC-253", t(25, "18:00"), ["medicines brought in"])]),
        meds_record("AUD-9204-3", "PAT-1178", t(24, "07:30"),
                    [reconciliation(PHARMACY, "PRC-225", t(23, "04:00"), ["a carer"])]),
        meds_record("AUD-9204-4", "PAT-1179", t(22, "12:00"),
                    [reconciliation(PHARMACY, "PRC-253", t(22, "23:00"), ["the family practice's list"])]),
    ]
    attorney = "her brother, her registered attorney for health decisions"
    a5 = [
        consent_record("AUD-9205-1", "PAT-1175", "removal of a skin lesion", d(19), "PRC-254", consent_form(d(20), "PRC-254")),
        consent_record("AUD-9205-2", "PAT-1177", "removal of a skin lesion", d(16), "PRC-254", consent_form(d(17), "PRC-254")),
        consent_record("AUD-9205-3", "PAT-1190", "removal of a skin lesion", d(12), "PRC-254",
                       consent_form(d(12), "PRC-254", patient_signed=False, signed_for_the_patient_by=attorney)),
        consent_record("AUD-9205-4", "PAT-1179", "removal of a skin lesion", d(9), "PRC-254", consent_form(d(9), "PRC-254")),
    ]
    a11 = [
        consent_record("AUD-9211-1", "PAT-1180", "hernia repair", d(62), "PRC-250", consent_form(d(63), "PRC-250")),
        consent_record("AUD-9211-2", "PAT-1181", "gallbladder removal", d(58), "PRC-251", consent_form(d(59), "PRC-251")),
    ]
    a12 = [
        ews_record("AUD-9212-1", "PAT-1188", t(6, "09:00"), [360] * 12, [1, 2, 2, 1], "PRC-246"),
        ews_record("AUD-9212-2", "PAT-1189", t(5, "14:00"), [300] * 14, [2, 1, 1, 2], "PRC-246"),
    ]
    return [
        _aud("AUD-9201", consent, "WRD-33", 8, 6, a1, today=today),
        _aud("AUD-9202", ews, "WRD-31", 7, 5, a2, today=today),
        _aud("AUD-9203", meds, "WRD-32", 6, 4, a3, today=today),
        _aud("AUD-9204", meds, "WRD-36", 5, 3, a4, today=today),
        _aud("AUD-9205", consent, "CLN-43", 4, 2, a5, today=today,
             note="minor skin procedures by PRC-254"),
        _aud("AUD-9211", consent, "WRD-33", 31, 29, a11, state="checked and closed", closed=25, today=today,
             note="the October consent audit"),
        _aud("AUD-9212", ews, "WRD-34", 1, None, a12, state="drawn", today=today),
    ]


# ------------------------------------------------------------------ credentialing files and the privileges register
INSIDE, BEFORE = range(0, 11), range(13, 17)  # runs of the logbook grid inside the 24 months, and before them


def lines(today: date, code: str, total: int, runs=INSIDE, role="primary operator") -> list[dict]:
    """A logbook as lines on one grid of 60-day runs (run k is day 20 + 60k back to day 79 + 60k), the total cases spread over
    the runs given. Runs 0 to 10 fall inside the 24 months up to the organisation date; runs 13 to 16 before them."""
    runs = list(runs)
    each, extra = divmod(total, len(runs))
    out = []
    for i, k in enumerate(runs):
        out.append({"procedure_code": code, "role": role, "from": d_ago(today, 79 + 60 * k), "to": d_ago(today, 20 + 60 * k),
                    "cases": each + (1 if i < extra else 0)})
    return sorted(out, key=lambda x: x["from"])


def registration(body, number, *records) -> dict:
    return {"body": body, "number": number, "records": list(records)}


def copy_record(today, expires) -> dict:
    return {"record": "the copy of the certificate in the file", "expires_on": d_ago(today, expires)}


def check_record(today, expires, on, by="the medical staffing team") -> dict:
    return {"record": "a check of the body's register", "expires_on": d_ago(today, expires), "checked_by": by,
            "checked_on": d_ago(today, on)}


def training(today, *expiries) -> list[dict]:
    return [{"course": c, "expires_on": d_ago(today, n)} for c, n in zip(TRAINING, expiries)]


def reference(today, role, received, signed=True, worked_to=None) -> dict:
    return {"from": role, "received_on": d_ago(today, received) if received is not None else None, "signed": signed,
            "worked_with_the_practitioner_to": d_ago(today, worked_to if worked_to is not None else (received or 0) + 30)}


def _crd(today, cid, practitioner, request, asked, received, registrations, indemnity, train, logbook, *, qualifications=(),
         references=(), supervisor=None, logbook_from="Halverne Health", state="open", decided_on=None) -> dict:
    return {"id": cid, "practitioner_id": practitioner, "request": request, "privileges_asked": list(asked),
            "received_on": d_ago(today, received), "state": state,
            "decided_on": d_ago(today, decided_on) if decided_on is not None else None,
            "registrations": registrations, "indemnity": {"certificate": "indemnity certificate", "ends_on": d_ago(today, indemnity)},
            "training": train, "logbook": {"kept_at": logbook_from, "lines": logbook},
            "qualifications": [{"name": n, "on": d_ago(today, on)} for n, on in qualifications],
            "references": list(references), "supervisor_id": supervisor}


def credentialing_records(today: date) -> list[dict]:
    previous = "the previous hospital, signed by its clinical director"
    return [
        _crd(today, "CRD-9301", "PRC-241", RENEWAL, ["HX-PE420", "HX-PE425"], 9,
             [registration(COUNCIL, "MMC-418230", copy_record(today, -400))], -91, training(today, -300, -200, -150),
             lines(today, "HX-PE420", 132) + lines(today, "HX-PE425", 75),
             qualifications=[("a certificate in endoscopic ultrasound", 400)]),
        _crd(today, "CRD-9302", "PRC-242", FIRST, ["HX-PK210"], 8,
             [registration(COUNCIL, "MMC-503317", copy_record(today, -75))], -300, training(today, -250, -180, -320),
             lines(today, "HX-PK210", 27, range(2, 11)) + lines(today, "HX-PK210", 14, BEFORE),
             references=[reference(today, "a consultant at the previous hospital", 20),
                         reference(today, "the clinical director of the previous hospital", 18)],
             supervisor="PRC-201", logbook_from=previous),
        _crd(today, "CRD-9303", "PRC-243", RENEWAL, ["HX-PC150"], 7,
             [registration(COUNCIL, "MMC-377104", copy_record(today, -600))], 12, training(today, -210, 0, -400),
             lines(today, "HX-PC150", 61)),
        _crd(today, "CRD-9304", "PRC-244", RENEWAL, ["HX-PS610"], 6,
             [registration(COUNCIL, "MMC-290561", copy_record(today, -200), check_record(today, -20, 3))], -250,
             training(today, -140, -260, -310), lines(today, "HX-PS610", 44)),
        _crd(today, "CRD-9305", "PRC-245", FIRST, ["HX-PE420"], 5,
             [registration(CALVARA_BOARD, "CMB-77120", copy_record(today, -330))], -120, training(today, -200, -170, -230),
             lines(today, "HX-PE420", 88),
             references=[reference(today, "a consultant gastroenterologist at a hospital in Calvara", 15),
                         reference(today, "the medical director of a hospital in Calvara", 14)],
             supervisor="PRC-206", logbook_from="a hospital in Calvara"),
        # a plain record: the renewal behind PRC-201's grant
        _crd(today, "CRD-9311", "PRC-201", RENEWAL, ["HX-PK210"], 75,
             [registration(COUNCIL, "MMC-112908", copy_record(today, -520))], -280, training(today, -190, -230, -260),
             lines(today, "HX-PK210", 64, range(1, 11)), state="decided by the credentials committee", decided_on=60),
    ]


def privilege_records(today: date) -> list[dict]:
    def grant(prc, code, first, last, through=None):
        return {"practitioner_id": prc, "procedure_code": code, "privilege": PRIVILEGES[code], "first_day": d_ago(today, first),
                "last_day": d_ago(today, last), "granted_through": through}

    return [
        grant("PRC-201", "HX-PK210", 60, -500, "CRD-9311"),
        grant("PRC-206", "HX-PE420", 700, -400),
        grant("PRC-241", "HX-PE420", 1065, -31),
        grant("PRC-241", "HX-PE425", 1065, -31),
        grant("PRC-243", "HX-PC150", 1065, -31),
        grant("PRC-244", "HX-PS610", 1065, -31),
    ]


def privilege_key(practitioner_id: str, code: str) -> str:
    return f"{practitioner_id} {code}"


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def _rules(rows) -> dict:
    return {rid: {"id": rid, "title": title, "text": text} for rid, title, text in rows}


def build_quality(today: date) -> dict:
    return {
        "ql_incident_framework": _rules(incident_framework(today)),
        "ql_audit_standards": _rules(audit_standards(today)),
        "ql_privileges_rules": _rules(privileges_rules(today)),
        "ql_incidents": _keyed(incident_records(today)),
        "ql_audit_samples": _keyed(audit_records(today)),
        "ql_credentialing_files": _keyed(credentialing_records(today)),
        "ql_privileges": {privilege_key(g["practitioner_id"], g["procedure_code"]): g for g in privilege_records(today)},
        "ql_guide": guide_records(),
        **build_complaints(today),
        **build_devices(today),
    }


def counts(d: dict) -> dict:
    return {"incident reports not yet closed": sum(1 for r in d.get("ql_incidents", {}).values() if r.get("status") != "closed"),
            "audit samples ready for checking": sum(
                1 for r in d.get("ql_audit_samples", {}).values() if r.get("state") == "ready for checking"),
            "credentialing files open": sum(1 for r in d.get("ql_credentialing_files", {}).values() if r.get("state") == "open"),
            "sections of the patient and staff guide": len(d.get("ql_guide", {}))}


# ------------------------------------------------------------------ the arrivals
INCIDENT_TEMPLATES = [
    # patient, ward or clinic, category, actuality, reporter, words, harm, whether its candour conversation is on its last date
    ("PAT-1180", "WRD-31", "medication", "near miss", "PRC-241",
     "A dose was prescribed twice on the chart and the second entry was noticed before anything was given.", "none", False),
    ("PAT-1183", "WRD-32", "fall", "actual", "PRC-242", "Found sitting on the floor beside the bed. A bruise to the right hip.",
     "low", False),
    ("PAT-1186", "WRD-36", "pressure ulcer", "actual", "PRC-244", "A pressure ulcer on the lower back was found at the skin check.",
     "moderate", False),
    ("PAT-1188", "WRD-34", "equipment", "actual", "PRC-243", "A bed rail would not lock in place. The patient was not hurt.",
     "none", False),
    # found at the time and reported late: the 10th working day after the day detected is the organisation date
    ("PAT-1184", "CLN-42", "other", "actual", "PRC-242", "A stitch was left in after a clinic visit. The wound became infected "
     "and needed treatment. The report was made late.", "moderate", True),
]


def _incident_reported(store, n: int):
    today = store.settings.health_today
    incidents = store.data.setdefault("ql_incidents", {})
    patient, ward, category, actuality, reporter, words, level, last_date = INCIDENT_TEMPLATES[n % len(INCIDENT_TEMPLATES)]
    iid = store.next_free("incident", 9170, incidents, lambda k: f"INC-{k}")
    detected_on = day_whose_last_date_is_near(today, CANDOUR_WORKING_DAYS) if last_date else today.isoformat()
    occurred, recorded = f"{detected_on}T06:40", at(today, 0, "07:30")
    incidents[iid] = _inc(iid, patient, ward, category, actuality, reporter, words, occurred, occurred, recorded,
                          harm(level, reporter, recorded))
    return iid, (f"An incident was reported: {iid}, {category}, {actuality}, {'at' if ward.startswith('CLN') else 'on'} {ward} for {patient}, "
                 + (f"detected on {long_date(occurred)} and " if last_date else "") + f"recorded on {long_date(recorded)}. "
                 f"Review incident report {iid}.")


CRD_TEMPLATES = [
    # practitioner, request, privileges asked, supervisor
    ("PRC-241", RENEWAL, ["HX-PE420"], None),
    ("PRC-245", FIRST, ["HX-PE425"], "PRC-241"),
    ("PRC-243", RENEWAL, ["HX-PC150"], None),
    ("PRC-242", FIRST, ["HX-PK210"], "PRC-201"),
]


def _privileges_request(store, n: int):
    today = store.settings.health_today
    files = store.data.setdefault("ql_credentialing_files", {})
    practitioner, request, asked, supervisor = CRD_TEMPLATES[n % len(CRD_TEMPLATES)]
    cid = store.next_free("credentialing-file", 9370, files, lambda k: f"CRD-{k}")
    refs = [reference(today, "a consultant colleague", 2), reference(today, "a clinical director", 1)] if request == FIRST else []
    files[cid] = _crd(today, cid, practitioner, request, asked, 0,
                      [registration(COUNCIL, f"MMC-6{n:05d}", copy_record(today, -420))], -260, training(today, -200, -240, -280),
                      [x for code in asked for x in lines(today, code, MINIMUM_CASES[code] + 6)],
                      references=refs, supervisor=supervisor)
    names = " and ".join(f"{PRIVILEGES[c]} ({c})" for c in asked)
    return cid, (f"A privileges request arrived: {cid}, {request} of {names} for {practitioner}, received on "
                 f"{long_date(files[cid]['received_on'])}. Check credentialing file {cid}.")


EVENTS = {"incident-reported": _incident_reported, "privileges-request": _privileges_request, **seed_complaints.EVENTS,
          **seed_devices.EVENTS}
