"""Seed of the applicant enquiries part of the admissions system: the enquiry topics AET-1 to AET-4 and the applicants'
enquiries AEQ-6801 to AEQ-6806, each with the words the applicant wrote, the programme it is about and the application,
where one is held.

An enquiry holds the applicant's own words. The system splits them into sentences and works out what the records say on
each topic; which topic a sentence asks about is read by the agent's model step.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

TOPICS = [
    ("AET-1", "Application status", "Where the applicant's application stands. The reply never says whether an offer "
     "will be made."),
    ("AET-2", "Entry requirements", "The programme's entry requirements: the overall result, any required subject, the "
     "English language score and any portfolio."),
    ("AET-3", "Intake dates", "The closing date for the next intake and the day the programme starts."),
    ("AET-4", "Documents received", "The documents and any portfolio received with the application."),
]


def _enq(today, qid, name, programme, application, days, clock, text):
    return {"id": qid, "enquirer_name": name, "programme_id": programme, "application_id": application,
            "received_at": at(today, days, clock), "channel": "applicant portal", "text": text,
            "status": "open, awaiting a reply"}


def applicant_enquiry_records(today: date) -> list[dict]:
    return [
        _enq(today, "AEQ-6801", "Maren Holloway", "PRG-22", "APP-5101", 2, "13:05",
             "When will I hear back about my application? Do I still need to send anything else?"),
        _enq(today, "AEQ-6802", "Yuki Brannagh", "PRG-27", "APP-5103", 3, "09:40",
             "Hello. Has my reference arrived? My referee says it was sent."),
        _enq(today, "AEQ-6803", "Bryony Calder", "PRG-26", None, 1, "17:20",
             "What results do I need for Fine Art? Is there still time to apply for the next intake? Have you received my "
             "application?"),
        _enq(today, "AEQ-6804", "Dario Penhallow", "PRG-21", "APP-5102", 4, "11:55",
             "Will I get an offer? My Mathematics result was 64."),
        _enq(today, "AEQ-6805", "Sefton Arkwell", "PRG-25", "APP-5104", 2, "15:30",
             "Can you make an exception to the entry requirements for me? My school did not teach the subjects you ask for."),
        _enq(today, "AEQ-6806", "Liesel Marrow", "PRG-26", "APP-5105", 1, "10:10",
             "When does the course start? Did my portfolio reach you? Thanks."),
    ]


def build_applicant_enquiries(today: date) -> dict:
    return {"ad_enquiry_topics": {i: {"id": i, "title": t, "words": w} for i, t, w in TOPICS},
            "ad_enquiries": {e["id"]: e for e in applicant_enquiry_records(today)}}
