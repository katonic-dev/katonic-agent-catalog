"""Seed of the access system: the service table, the referral criteria RC-1 to RC-9, referrals (service requests),
appointments, the waiting list rules WL-1 to WL-8 and the waiting list entries.

One function gives the records of each kind (referral_records, appointment_records, waiting_list_records), so a later group
adds its records by appending to the list: group 2 adds referrals REF-6193 to REF-6198. The arrival `referral` adds one
referral from REF-6170 upward.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_date
from .seed_noshow import build_noshow

# ------------------------------------------------------------------ the service table
REASON, SYMPTOMS, MEDICINES = "reason for referral", "how long the symptoms have lasted", "current medicines"
XRAY, ECG, BP = "an X-ray report of the affected joint", "a resting ECG report", "a recent blood pressure reading"
NOTICED, TWO_WEEK_FORM = "the date the symptom was first noticed", "the two week pathway form"
BLOODS, HEIGHT_WEIGHT, GUARDIAN = "blood test results", "height and weight", "the name of a parent or guardian"

SERVICES = [
    # name, youngest age, oldest age (None: no upper limit), two week pathway, items always required, items for a two week referral
    ("orthopaedics", 16, None, False, [REASON, SYMPTOMS, MEDICINES, XRAY], []),
    ("cardiology", 16, None, False, [REASON, MEDICINES, ECG, BP], []),
    ("breast clinic", 16, None, True, [REASON, NOTICED, MEDICINES], [TWO_WEEK_FORM]),
    ("gastroenterology", 16, None, False, [REASON, MEDICINES, BLOODS], []),
    ("dermatology", 0, None, True, [REASON, SYMPTOMS, MEDICINES], [TWO_WEEK_FORM]),
    ("paediatrics", 0, 15, False, [REASON, HEIGHT_WEIGHT, GUARDIAN], []),
]
URGENCIES = ["routine", "urgent", "two week"]
AWAITING, ACCEPTED = "received, awaiting triage", "accepted, on the waiting list"  # the status before a decision, and after one
TWO_WEEK_DAYS = 14

CRITERIA = [
    ("RC-1", "Service in the table", "The referral names a service in the service table."),
    ("RC-2", "Patient held and covered", "The patient is held in the register and covered on the received date: a cover in "
     "force with a payer, or a recorded choice to pay for themselves. A cover that ends on the received date is in force on "
     "that date."),
    ("RC-3", "Referrer", "The referrer is a practice in the register (ORG-504 to ORG-515), and the referral names the "
     "referring practitioner."),
    ("RC-4", "Required items", "Every required item the service table names for the service and the urgency is attached."),
    ("RC-5", "Urgency", "The urgency is stated, and is one of the closed list: routine, urgent, two week. Where the referral "
     "states it in more than one place, every statement gives the same word."),
    ("RC-6", "Two week booking", "A two week referral is for a service that offers the two week pathway, its received date is "
     "recorded, and its first appointment is booked on or before the last day to book: the 14th calendar day after the "
     "received date. A booking on the last day meets the rule. The rule does not apply to routine or urgent referrals."),
    ("RC-7", "Age", "The patient's age in whole years on the received date is within the service's ages. A patient whose "
     "birthday falls on the received date has the new age on that day."),
    ("RC-8", "No other open referral", "No other open referral is held for the same patient and the same service. A closed "
     "referral does not count."),
    ("RC-9", "Flag", "A patient with a safeguarding or vulnerability flag in the register is named in a row of its own with "
     "the register's reason. The flag does not change the urgency, the other criteria or the proposal. Without a flag the "
     "rule does not apply."),
]

WL_RULES = [
    ("WL-1", "Clock start", "The clock starts on the referral's received date. It runs in calendar days."),
    ("WL-2", "Pauses", "The clock pauses only for a pause the patient asked for, recorded with a start date. The days from a "
     "pause's start to its end, or to the day of the read while it is open, are not counted. A delay caused by the hospital "
     "never pauses the clock."),
    ("WL-3", "Weeks waited", "Weeks waited are the days counted divided by 7, rounded down."),
    ("WL-4", "Target and breach", "The target is first treatment within 18 weeks, 126 days counted. The breach date is the "
     "clock start plus 126 days plus the days paused. An entry breaches when the day of the read is after the breach date; an "
     "entry whose breach date is the day of the read has not breached. Weeks to breach are 126 less the days counted, divided "
     "by 7 and rounded down. An entry with 4 weeks or fewer to breach and no date for treatment is to be booked before the "
     "breach date."),
    ("WL-5", "Did not attend", "A patient who did not attend an appointment, with no reason recorded: the clinician may "
     "restart the clock from the date of the missed appointment, once per referral. Until the clinician decides, the clock "
     "runs on. An appointment cancelled by the hospital never restarts or pauses the clock."),
    ("WL-6", "No breach while paused", "While a patient-initiated pause is open, no breach is raised; the days counted stop "
     "at the pause's start."),
    ("WL-7", "Validation letter", "An entry with no activity (an appointment attended or missed, a letter, a call, a pause) "
     "for 84 days or more is due a validation letter asking whether the patient still wants treatment."),
    ("WL-8", "Clock start against the referral", "The clock start held on the entry is the referral's received date. Where "
     "they differ, both stand."),
]
TARGET_DAYS, BOOK_WITHIN_WEEKS, LETTER_AFTER_DAYS = 126, 4, 84


# ------------------------------------------------------------------ referrals
def item(name, detail="attached", dated=None) -> dict:
    return {"item": name, "detail": detail, "dated": dated}


def _ref(today, rid, patient, service, received, *, form, letter_urgency=None, org=None, practitioner=None, items=(),
         letter="", status=AWAITING, state="open", closed=None, from_where=None) -> dict:
    return {"id": rid, "patient_id": patient, "service": service, "received_on": d_ago(today, received),
            "urgency_on_the_form": form, "urgency_in_the_letter": letter_urgency, "referrer_organisation_id": org,
            "referring_practitioner": practitioner, "referred_from": from_where, "items_attached": list(items),
            "letter": letter, "status": status, "state": state, "closed_on": d_ago(today, closed) if closed else None}


def _all_items(today, service, two_week=False, n=10) -> list[dict]:
    row = next(s for s in SERVICES if s[0] == service)
    return [item(x, dated=d_ago(today, n)) for x in row[4] + (row[5] if two_week else [])]


def referral_records(today: date) -> list[dict]:
    def wl(rid, patient, service, received, org, gp):
        return _ref(today, rid, patient, service, received, form="routine", org=org, practitioner=gp,
                    items=_all_items(today, service, n=received), status=ACCEPTED,
                    letter="Referred for assessment and treatment.")

    def proc(rid, patient, service, received, org, practitioner, code, from_where, text):
        return {**_ref(today, rid, patient, service, received, form="routine", org=org, practitioner=practitioner,
                       from_where=from_where, items=[item(REASON, text.split(" (")[0].lower(), d_ago(today, received)),
                                                     item(MEDICINES, "listed in full", d_ago(today, received))],
                       letter=text, status="accepted, procedure booked"), "procedure_code": code}

    return [
        _ref(today, "REF-6101", "PAT-1101", "orthopaedics", 3, form="routine", org="ORG-504",
             practitioner="Dr Aled Penhallow", items=[
                 item(REASON, "knee pain when walking"), item(SYMPTOMS, "8 months"), item(MEDICINES, "listed in full"),
                 item(XRAY, "X-ray report of the left knee", d_ago(today, 20))],
             letter="Knee pain when walking, for 8 months. The pain has been \"worse over the last month\". Routine referral."),
        _ref(today, "REF-6102", "PAT-1102", "breast clinic", 14, form="two week", org="ORG-505",
             practitioner="Dr Senna Rowntree", items=[
                 item(REASON, "a new breast lump"), item(NOTICED, f"first noticed on {long_date(d_ago(today, 21))}",
                                                         d_ago(today, 21)),
                 item(MEDICINES, "listed in full"), item(TWO_WEEK_FORM, "completed and signed")],
             letter="A new breast lump. Two week pathway form attached."),
        _ref(today, "REF-6103", "PAT-1103", "cardiology", 2, form="urgent", org="ORG-507", practitioner="Dr Hal Marchetti",
             items=[item(REASON, "breathless on walking uphill"), item(BP, "148/92", d_ago(today, 3))],
             letter="Breathless on walking uphill. Please see soon."),
        _ref(today, "REF-6104", "PAT-1105", "orthopaedics", 9, form="routine", org="ORG-508", practitioner="Dr Beatrix Coyle",
             items=[item(REASON, "pain in the right hip after sport"), item(SYMPTOMS, "5 months"),
                    item(MEDICINES, "none taken"), item(XRAY, "X-ray report of the right hip", d_ago(today, 15))],
             letter="Pain in the right hip after sport. Routine referral."),
        _ref(today, "REF-6105", "PAT-1106", "gastroenterology", 5, form="urgent", letter_urgency="routine", org="ORG-509",
             practitioner="Dr Oona Keswick", items=[
                 item(REASON, "abdominal pain after meals"), item(MEDICINES, "listed in full"),
                 item(BLOODS, "full blood results", d_ago(today, 12))],
             letter="Abdominal pain after meals. \"A routine referral, please.\""),
        _ref(today, "REF-6106", "PAT-1107", "dermatology", 4, form="routine", org=None, practitioner="PRC-229",
             from_where="the cardiology clinic of Halverne General Hospital", items=[
                 item(REASON, "a skin change seen in the cardiology clinic"), item(SYMPTOMS, "3 months"),
                 item(MEDICINES, "listed in full")],
             letter="A skin change on the forearm, seen in the cardiology clinic. Routine referral to dermatology."),
        # plain records around the cases
        _ref(today, "REF-6110", "PAT-1101", "orthopaedics", 460, form="routine", org="ORG-504", practitioner="Dr Aled Penhallow",
             items=_all_items(today, "orthopaedics", n=465), status="closed, treatment completed", state="closed", closed=400,
             letter="Right shoulder pain."),
        _ref(today, "REF-6112", "PAT-1105", "orthopaedics", 2, form="routine", org="ORG-506", practitioner="Dr Lena Ostrow",
             items=_all_items(today, "orthopaedics", n=4), letter="Hip pain after sport. Routine referral."),
        _ref(today, "REF-6113", "PAT-1108", "cardiology", 6, form="routine", org="ORG-510", practitioner="Dr Pim Carraway",
             items=_all_items(today, "cardiology", n=8), letter="Palpitations at rest. Routine referral."),
        _ref(today, "REF-6114", "PAT-1109", "gastroenterology", 7, form="routine", org="ORG-511",
             practitioner="Dr Ines Thorley", items=_all_items(today, "gastroenterology", n=9), letter="Reflux. Routine referral."),
        _ref(today, "REF-6115", "PAT-1132", "paediatrics", 8, form="routine", org="ORG-504", practitioner="Dr Aled Penhallow",
             items=_all_items(today, "paediatrics", n=9), letter="Recurrent wheeze. Routine referral."),
        # the referrals behind the waiting list entries, already triaged and accepted
        wl("REF-6120", "PAT-1110", "orthopaedics", 70, "ORG-504", "Dr Aled Penhallow"),
        wl("REF-6121", "PAT-1111", "orthopaedics", 126, "ORG-505", "Dr Senna Rowntree"),
        wl("REF-6122", "PAT-1112", "orthopaedics", 140, "ORG-506", "Dr Lena Ostrow"),
        wl("REF-6123", "PAT-1113", "orthopaedics", 160, "ORG-507", "Dr Hal Marchetti"),
        wl("REF-6124", "PAT-1114", "orthopaedics", 90, "ORG-508", "Dr Beatrix Coyle"),
        wl("REF-6125", "PAT-1115", "orthopaedics", 86, "ORG-509", "Dr Oona Keswick"),
        wl("REF-6126", "PAT-1116", "orthopaedics", 83, "ORG-510", "Dr Pim Carraway"),
        wl("REF-6127", "PAT-1117", "orthopaedics", 74, "ORG-511", "Dr Ines Thorley"),
        wl("REF-6128", "PAT-1118", "orthopaedics", 100, "ORG-512", "Dr Ravi Ellingham"),
        wl("REF-6130", "PAT-1126", "cardiology", 20, "ORG-509", "Dr Oona Keswick"),
        wl("REF-6131", "PAT-1127", "cardiology", 35, "ORG-510", "Dr Pim Carraway"),
        wl("REF-6132", "PAT-1128", "cardiology", 49, "ORG-511", "Dr Ines Thorley"),
        # group 2, revenue cycle: one referral behind each prior authorisation case, each naming the procedure code it asks for
        proc("REF-6198", "PAT-1150", "orthopaedics", 30, None, "PRC-298", "HX-PK210", "the orthopaedics clinic of "
             "Halverne General Hospital", "Knee joint replacement (HX-PK210) asked for after assessment in clinic."),
        proc("REF-6197", "PAT-1151", "physiotherapy", 20, "ORG-506", "Dr Lena Ostrow", "HX-PT105", None,
             "A block of physiotherapy sessions (HX-PT105) for knee pain."),
        proc("REF-6196", "PAT-1152", "physiotherapy", 25, "ORG-507", "Dr Hal Marchetti", "HX-PT105", None,
             "Physiotherapy sessions (HX-PT105) after a shoulder injury."),
        proc("REF-6195", "PAT-1153", "ophthalmology", 15, "ORG-508", "Dr Beatrix Coyle", "HX-PC150", None,
             "A cataract operation (HX-PC150) for the left eye. A named carer attends appointments."),
        proc("REF-6194", "PAT-1154", "gastroenterology", 12, None, "PRC-296", "HX-PE420", "the gastroenterology clinic of "
             "Halverne General Hospital", "A gastroscopy (HX-PE420) for indigestion that has not settled."),
        proc("REF-6193", "PAT-1155", "sleep medicine", 10, "ORG-510", "Dr Pim Carraway", "HX-PS610", None,
             "A sleep study (HX-PS610) for snoring and daytime sleepiness."),
    ]


# ------------------------------------------------------------------ appointments
def _apt(today, aid, patient, referral, service, days, clock, place, state, kind="outpatient appointment", note=""):
    return {"id": aid, "patient_id": patient, "referral_id": referral, "service": service, "at": at(today, days, clock),
            "location": place, "kind": kind, "state": state, "note": note}


def appointment_records(today: date) -> list[dict]:
    hgh = "Halverne General Hospital"
    return [
        _apt(today, "APT-6201", "PAT-1110", "REF-6120", "orthopaedics", 30, "09:30", "CLN-41", "attended",
             note="Listed for surgery. No date yet."),
        _apt(today, "APT-6202", "PAT-1111", "REF-6121", "orthopaedics", 40, "10:00", hgh, "attended",
             note="Listed for surgery. No date yet."),
        _apt(today, "APT-6203", "PAT-1112", "REF-6122", "orthopaedics", 60, "11:00", hgh, "cancelled by the hospital",
             note="The surgeon was unavailable."),
        _apt(today, "APT-6204", "PAT-1112", "REF-6122", "orthopaedics", 20, "14:30", hgh, "attended",
             note="Listed for surgery. No date yet."),
        _apt(today, "APT-6205", "PAT-1113", "REF-6123", "orthopaedics", 80, "09:00", "CLN-42", "attended",
             note="Listed for surgery."),
        _apt(today, "APT-6206", "PAT-1114", "REF-6124", "orthopaedics", 40, "10:30", "CLN-41", "did not attend",
             note="No reason recorded."),
        _apt(today, "APT-6207", "PAT-1115", "REF-6125", "orthopaedics", 84, "15:00", hgh, "attended",
             note="Listed for surgery. No date yet."),
        _apt(today, "APT-6208", "PAT-1116", "REF-6126", "orthopaedics", 83, "16:00", "telephone",
             "attended", kind="telephone assessment", note="Assessed by telephone."),
        _apt(today, "APT-6209", "PAT-1117", "REF-6127", "orthopaedics", 25, "09:45", "CLN-43", "attended",
             note="Listed for surgery. No date yet."),
        _apt(today, "APT-6210", "PAT-1118", "REF-6128", "orthopaedics", 45, "11:15", hgh, "attended",
             note="Listed for surgery."),
        _apt(today, "APT-6211", "PAT-1126", "REF-6130", "cardiology", 10, "13:30", hgh, "attended", note="Tests ordered."),
        _apt(today, "APT-6212", "PAT-1127", "REF-6131", "cardiology", 20, "14:00", hgh, "attended", note="Tests ordered."),
        _apt(today, "APT-6213", "PAT-1128", "REF-6132", "cardiology", 30, "10:15", hgh, "attended", note="Tests ordered."),
        # follow-up appointments booked for patients in a bed (read by the inpatient system)
        _apt(today, "APT-6230", "PAT-1121", None, "orthopaedics", -42, "10:00", "CLN-41", "booked",
             kind="follow-up appointment", note="Follow-up after a knee replacement, for ENC-7101."),
        _apt(today, "APT-6231", "PAT-1123", None, "general surgery", -14, "11:30", hgh, "booked",
             kind="follow-up appointment", note="Follow-up after bowel surgery, for ENC-7103."),
        _apt(today, "APT-6232", "PAT-1125", None, "physiotherapy", -8, "09:00", "CLN-43", "booked",
             kind="follow-up appointment", note="Physiotherapy after discharge, for ENC-7105."),
    ]


# ------------------------------------------------------------------ waiting list entries
def _wle(today, wid, patient, referral, service, clock_start, *, pauses=(), contacts=(), listed_for="surgery") -> dict:
    return {"id": wid, "patient_id": patient, "referral_id": referral, "service": service,
            "clock_start": d_ago(today, clock_start), "status": "open", "listed_for": listed_for,
            "treatment_date": None, "pauses": list(pauses), "contacts": list(contacts), "clock_restarted_from": None}


def pause(today, asked_by, reason, start, end=None) -> dict:
    return {"asked_by": asked_by, "reason": reason, "starts_on": d_ago(today, start),
            "ends_on": d_ago(today, end) if end is not None else None}


def waiting_list_records(today: date) -> list[dict]:
    return [
        _wle(today, "WLE-6301", "PAT-1110", "REF-6120", "orthopaedics", 70),
        _wle(today, "WLE-6302", "PAT-1111", "REF-6121", "orthopaedics", 126),
        _wle(today, "WLE-6303", "PAT-1112", "REF-6122", "orthopaedics", 140),
        _wle(today, "WLE-6304", "PAT-1113", "REF-6123", "orthopaedics", 160,
             pauses=[pause(today, "the patient", "for personal reasons, recorded by the coordinator", 50)]),
        _wle(today, "WLE-6305", "PAT-1114", "REF-6124", "orthopaedics", 90),
        _wle(today, "WLE-6306", "PAT-1115", "REF-6125", "orthopaedics", 86),
        _wle(today, "WLE-6307", "PAT-1116", "REF-6126", "orthopaedics", 83),
        _wle(today, "WLE-6308", "PAT-1117", "REF-6127", "orthopaedics", 60),
        _wle(today, "WLE-6309", "PAT-1118", "REF-6128", "orthopaedics", 100,
             pauses=[pause(today, "the clinic", "the patient is not yet fit for surgery", 30)]),
        _wle(today, "WLE-6320", "PAT-1126", "REF-6130", "cardiology", 20, listed_for="treatment"),
        _wle(today, "WLE-6321", "PAT-1127", "REF-6131", "cardiology", 35, listed_for="treatment"),
        _wle(today, "WLE-6322", "PAT-1128", "REF-6132", "cardiology", 49, listed_for="treatment"),
    ]


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_access(today: date) -> dict:
    return {
        "ac_services": {name: {"service": name, "youngest_age": lo, "oldest_age": hi, "two_week_pathway": tw,
                               "required_items": list(items), "required_for_two_week": list(extra)}
                        for name, lo, hi, tw, items, extra in SERVICES},
        "ac_referral_criteria": {cid: {"id": cid, "title": title, "text": text} for cid, title, text in CRITERIA},
        "ac_waiting_list_rules": {rid: {"id": rid, "title": title, "text": text} for rid, title, text in WL_RULES},
        "ac_referrals": _keyed(referral_records(today)),
        "ac_appointments": _keyed(appointment_records(today)),
        "ac_waiting_list_entries": _keyed(waiting_list_records(today)),
        **build_noshow(today),
    }


def counts(d: dict) -> dict:
    refs = d.get("ac_referrals", {}).values()
    return {"referrals awaiting triage": sum(1 for r in refs if r.get("status") == AWAITING),
            "open waiting list entries": sum(1 for w in d.get("ac_waiting_list_entries", {}).values()
                                             if w.get("status") == "open")}


# ------------------------------------------------------------------ the arrival
TEMPLATES = [
    # patient, service, urgency, practice, practitioner, items to leave out, reason
    ("PAT-1135", "paediatrics", "routine", "ORG-507", "Dr Hal Marchetti", [], "recurrent ear infections"),
    ("PAT-1137", "dermatology", "two week", "ORG-509", "Dr Oona Keswick", [], "a changing mole on the back"),
    ("PAT-1138", "cardiology", "urgent", "ORG-510", "Dr Pim Carraway", [ECG], "chest tightness on exertion"),
]


def _new_referral(store, n: int):
    today = store.settings.health_today
    refs = store.data.setdefault("ac_referrals", {})
    patient, service, urgency, org, gp, leave_out, reason = TEMPLATES[n % len(TEMPLATES)]
    rid = store.next_free("referral", 6170, refs, lambda k: f"REF-{k}")
    items = [x if x["item"] != REASON else item(REASON, reason)
             for x in _all_items(today, service, two_week=urgency == "two week", n=1) if x["item"] not in leave_out]
    refs[rid] = _ref(today, rid, patient, service, 0, form=urgency, org=org, practitioner=gp, items=items,
                     letter=f"{reason[0].upper()}{reason[1:]}. {'An' if urgency[0] in 'aeiou' else 'A'} {urgency} referral.")
    return rid, (f"A referral was received: {rid}, {'an' if urgency[0] in 'aeiou' else 'a'} {urgency} {service} referral for {patient} from {org}, received on "
                 f"{long_date(refs[rid]['received_on'])}. Triage it.")


EVENTS = {"referral": _new_referral}


# ------------------------------------------------------------------ helpers other systems import
def appointment_of(d: dict, appointment_id: str | None) -> dict | None:
    return d.get("ac_appointments", {}).get((appointment_id or "").strip().upper())


def service_of(d: dict, name: str | None) -> dict | None:
    want = " ".join(str(name or "").lower().replace("-", " ").split())
    return d.get("ac_services", {}).get(want)
