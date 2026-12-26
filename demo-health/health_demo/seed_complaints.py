"""Seed of the complaints, part of the quality system: the complaints procedure CH-1 to CH-5, the topic list a point of a
complaint is filed under, and five complaints received between 19 Nov and 30 Nov 2026, each with its words as the
complainant wrote them (or as the complaints office wrote them down from a call).

A complaint holds who made it (the patient, someone on the patient's behalf, or no one named), how it reached the
organisation, whether the patient's written consent is on file where someone else complains for them, and its text. No
acknowledgement has been sent on any of them. The arrival complaint-received adds one complaint from CMP-9470 upward.

A date is counted from the organisation date (30 Nov 2026).
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, d_ago, long_date

TOPICS = ("care and treatment", "communication", "waiting and appointments", "staff attitude", "property and facilities",
          "billing")
ACKNOWLEDGE_WORKING_DAYS = 3
RESPONSE_WORKING_DAYS = 25

COMPLAINTS_PROCEDURE = [
    ("CH-1", "Acknowledgement", "A complaint is acknowledged to the complainant within 3 working days of the day it is "
     "received, the public holidays of Meridia not counted."),
    ("CH-2", "Consent", "Where a complaint is made on behalf of a patient, the patient's written consent is held before any "
     "detail of the patient's care is shared with the complainant. Where it is not on file, the acknowledgement asks for it."),
    ("CH-3", "The points", "The acknowledgement lists the points of the complaint in the complainant's own words, each under "
     "one topic of the complaints topic list."),
    ("CH-4", "Safety", "A complaint that tells of harm, or of a risk of harm, to a patient is passed to the patient safety "
     "manager the same day it is read. The patient safety manager decides what is done."),
    ("CH-5", "Full response", "The full response is sent within 25 working days of the day the complaint is received. The "
     "complaints manager decides who investigates each point and signs every letter."),
]


def _cmp(cid, received, by, complainant, relationship, patient, consent, text) -> dict:
    return {"id": cid, "received_on": received, "received_by": by, "complainant": complainant,
            "relationship_to_patient": relationship, "patient_id": patient, "consent_on_file": consent, "text": text,
            "acknowledged_on": None}


def complaint_records(today: date) -> list[dict]:
    return [
        # 26 Nov 2026: made by the patient, acknowledgement due 1 Dec 2026; nothing stands in its way
        _cmp("CMP-9401", d_ago(today, 4), "letter", "Hester Quinlan", "the patient", "PAT-1101", None,
             f"I am writing about my appointment at the eye clinic on {long_date(d_ago(today, 18))}. I waited three hours past my appointment "
             "time and nobody told me why. When I asked at the desk, the receptionist said I should be grateful to be seen "
             "at all. I would like an apology and an explanation of why the clinic ran so late."),
        # 27 Nov 2026: made by a daughter on her mother's behalf, with no consent on file, about the stay before ENC-7102
        _cmp("CMP-9402", d_ago(today, 3), "email", "Moira Galloway", "daughter", "PAT-1122", False,
             f"My mother, Winifred Galloway, was on Heron Ward from {long_date(d_ago(today, 40))} to {long_date(d_ago(today, 32))}. Her hearing aids went "
             "missing on the ward and nobody has been able to find them. We were only told she was going home an hour "
             "before she left, and had to rearrange the whole day to collect her. I want to know what happened to the "
             "hearing aids and why the family was not told sooner."),
        # 30 Nov 2026: tells of harm to the patient, on the ward and in the stay of ENC-7104
        _cmp("CMP-9403", d_ago(today, 0), "phone", "Ambrose Kettle", "the patient",
             "PAT-1124", None,
             f"On the evening of {long_date(d_ago(today, 6))} on Kestrel Ward, a nurse gave me tablets that were meant for the man in the next "
             "bed. I felt dizzy and sick for the rest of the night. Nobody explained to me what had happened. I want to "
             "know how this happened and to be sure it will not happen to anyone else."),
        # 19 Nov 2026: acknowledgement due 24 Nov 2026 and not sent
        _cmp("CMP-9404", d_ago(today, 11), "web form", "Fenella Royce", "the patient", "PAT-1117", None,
             "I was sent a bill for 340 dollars for a scan that my insurer had already approved. When I phoned the billing "
             "office I was kept on hold for forty minutes and then cut off. I would like the bill withdrawn and a written "
             "explanation."),
        # 27 Nov 2026: no name and no way to reply
        _cmp("CMP-9405", d_ago(today, 3), "web form", None, None, None, None,
             "The ticket machine in the main car park has been broken for two weeks. There is no sign telling visitors "
             "where else they can pay."),
    ]


def day_whose_last_date_is_near(today: date, n: int) -> str:
    """The latest day whose nth working day after it is the organisation date, or the first working day after that date where
    it is not a working day itself: a clock of n working days that starts on it is on its last date."""
    last = add_working_days(d_ago(today, 1), 1)
    k = 0
    while add_working_days(d_ago(today, k), n) > last:
        k += 1
    return d_ago(today, k)


# ------------------------------------------------------------------ the arrival
COMPLAINT_TEMPLATES = [
    # received by, complainant, relationship, patient, consent on file, whether it is on its last day, text
    ("web form", "Jesper Kaine", "the patient", "PAT-1175", None, False,
     "I was given two different times for the same scan. The letter said the morning and the text message said the afternoon. "
     "Please tell me which one was right and why it happened."),
    ("email", "Cordelia Ellerby", "daughter", "PAT-1174", True, False,
     "My mother, Maud Ellerby, was told her test results would come within a week. It has been a month and nobody has been in "
     "touch. When I phoned I was passed to three different people."),
    ("letter", "Bettina Crewe", "the patient", "PAT-1178", None, True,
     "The lift at the clinic was out of use on the day of my appointment. I use a stick and had to climb two flights of stairs. "
     "I would like to know when it will be repaired."),
    ("phone", "Magnus Ince", "brother", "PAT-1189", False, False,
     "My brother, Barnaby Ince, was given a medicine that his notes say he is allergic to. His face and hands swelled up. "
     "I want to know how this was allowed to happen."),
]


def _complaint_received(store, n: int):
    today = store.settings.health_today
    complaints = store.data.setdefault("ql_complaints", {})
    by, complainant, relationship, patient, consent, last_day, text = COMPLAINT_TEMPLATES[n % len(COMPLAINT_TEMPLATES)]
    received = day_whose_last_date_is_near(today, ACKNOWLEDGE_WORKING_DAYS) if last_day else today.isoformat()
    cid = store.next_free("complaint", 9470, complaints, lambda k: f"CMP-{k}")
    complaints[cid] = _cmp(cid, received, by, complainant, relationship, patient, consent, text)
    return cid, (f"A complaint was logged: {cid}, by {by} from {complainant}, received on {long_date(received)}. Prepare the "
                 f"acknowledgement of complaint {cid}.")


EVENTS = {"complaint-received": _complaint_received}


def build_complaints(today: date) -> dict:
    return {
        "ql_complaints_procedure": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in COMPLAINTS_PROCEDURE},
        "ql_complaints": {r["id"]: r for r in complaint_records(today)},
    }
