"""Seed of the questionnaire part of security assurance: the questionnaire rules SE-QQ-1 to SE-QQ-4, the policy reviews
SEPD-1 and up, the certificates SECT-1 and up, the approved answers SEAN-101 and up, and the customer questionnaires
SEQN-401 to SEQN-405.

A customer's security questionnaire asks one question in each of four areas: access control, encryption, incident
response and certification, in the customer's own words. An approved answer is the company's word on one area, with the
source it rests on: a section of a policy, which is current while the policy was reviewed in the 365 days before, or a
certificate, which is current until the day it is valid to. Customer Security Questionnaire Draft reads one
questionnaire: a model picks the approved answer for each question, and the system measures each pick and its source.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

REVIEW_DAYS = 365
AREAS = ("access control", "encryption", "incident response", "certification")
RULES = [
    ("SE-QQ-1", "Access control", "The access control question is answered from an approved answer of that area, word for "
     "word, with its source."),
    ("SE-QQ-2", "Encryption", "The encryption question is answered from an approved answer of that area, word for word, "
     "with its source."),
    ("SE-QQ-3", "Incident response", "The incident response question is answered from an approved answer of that area, "
     "word for word, with its source."),
    ("SE-QQ-4", "Certification", "The certification question is answered from an approved answer of that area, word for "
     "word, with its source. A policy reviewed in the 365 days before is current, exactly 365 days counting; a "
     "certificate is current to the day it is valid to. An answer whose source is not current is not drafted."),
]

# policy review: policy, reviewed days ago, version
REVIEWS = [("SEPD-1", "SEPL-2", 100, "4.1"), ("SEPD-2", "SEPL-5", 365, "3.0"), ("SEPD-3", "SEPL-4", 200, "2.2")]

# certificate: name, issued days ago, valid to days ago (negative: in the future)
CERTIFICATES = [
    ("SECT-1", "Information security management certificate", 500, -230),
    ("SECT-2", "Cloud hosting independent assurance report", 375, 10),
]

# approved answer: area, answer, source, section (None for a certificate)
ANSWERS = [
    ("SEAN-101", "access control", "Every employee and contractor signs in with multi-factor authentication, on every "
     "system that holds customer data.", "SEPL-2", "3"),
    ("SEAN-102", "access control", "Administrator rights are reviewed each quarter by the owner of each role, and rights "
     "unused for 90 days are removed.", "SEPL-2", "5"),
    ("SEAN-111", "encryption", "Customer data is encrypted when stored, with 256-bit keys, and in transit with current "
     "transport encryption.", "SEPL-5", "4"),
    ("SEAN-112", "encryption", "Encryption keys are held in a key store, with access for two named roles, and rotated "
     "each year.", "SEPL-5", "6"),
    ("SEAN-121", "incident response", "A customer whose data is affected by a security incident is told within 72 hours "
     "of the incident being confirmed.", "SEPL-4", "7"),
    ("SEAN-122", "incident response", "The incident response plan is tested twice a year, and each test is recorded with "
     "its findings.", "SEPL-4", "9"),
    ("SEAN-131", "certification", "The company holds an information security management certificate issued by an "
     "accredited body, renewed each three years.", "SECT-1", None),
    ("SEAN-132", "certification", "The company's cloud hosting is covered by an independent assurance report each year.",
     "SECT-2", None),
]

# questionnaire: customer, received days ago, due in days, questions by area
QUESTIONNAIRES = [
    ("SEQN-401", "Brannock Freight", 3, 7, {
        "access control": "Do all staff use multi-factor authentication when they sign in?",
        "encryption": "Is our data encrypted when you store it?",
        "incident response": "How quickly will you tell us if our data is part of a breach?",
        "certification": "Which security certifications does your company hold?"}),
    ("SEQN-402", "Orrin Medical Supplies", 2, 10, {
        "access control": "How often are administrator rights reviewed?",
        "encryption": "How do you manage your encryption keys?",
        "incident response": "Do you test your incident response plan, and how often?",
        "certification": "Is your hosting covered by an independent assurance report?"}),
    ("SEQN-403", "Pellow Utilities", 1, 14, {
        "access control": "Is multi-factor authentication required for every sign-in to systems with our data?",
        "encryption": "Is data encrypted in transit and at rest?",
        "incident response": "Do you keep a record of every security incident for seven years?",
        "certification": "Please name the security certificate your company holds and its issuing body."}),
    # the records the changes are tried on (scenarios/assurance-decisions.md)
    ("SEQN-404", "Larkfield Stores", 4, 5, {
        "access control": "How often do you review administrator rights?",
        "encryption": "Is customer data encrypted at rest and in transit?",
        "incident response": "Within how many hours is a customer told of an incident?",
        "certification": "Do you hold an information security certificate?"}),
    ("SEQN-405", "Mossdale Clinics", 4, 5, {
        "access control": "How often do you review administrator rights?",
        "encryption": "Is customer data encrypted at rest and in transit?",
        "incident response": "Within how many hours is a customer told of an incident?",
        "certification": "Is your cloud hosting covered by an independent report?"}),
]
STATUS = "received, answers to draft"


def questionnaire_record(today: date, qid, customer, received, due_in, questions) -> dict:
    return {"id": qid, "customer": customer, "received_on": d_ago(today, received), "due_on": d_ago(today, -due_in),
            "questions": [{"area": a, "question": questions[a]} for a in AREAS], "status": STATUS}


def build(today: date) -> dict:
    return {
        "sa_questionnaire_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sa_policy_reviews": {r: {"id": r, "policy_id": p, "reviewed_on": d_ago(today, days), "version": v}
                              for r, p, days, v in REVIEWS},
        "sa_certificates": {c: {"id": c, "name": n, "issued_on": d_ago(today, issued), "valid_to": d_ago(today, valid)}
                            for c, n, issued, valid in CERTIFICATES},
        "sa_approved_answers": {a: {"id": a, "area": area, "answer": text, "source_id": src, "section": sec}
                                for a, area, text, src, sec in ANSWERS},
        "sa_questionnaires": {row[0]: questionnaire_record(today, *row) for row in QUESTIONNAIRES},
    }


def counts(d: dict) -> dict:
    return {"approved answers": len(d.get("sa_approved_answers", {})),
            "questionnaires": len(d.get("sa_questionnaires", {}))}


def _arrive(store, n: int):
    """A new questionnaire: the questions of SEQN-401 again, from the same customer, received on the company date."""
    qid = f"SEQN-{901 + n}"
    today = store.settings.company_today
    store.data["sa_questionnaires"][qid] = questionnaire_record(today, qid, *QUESTIONNAIRES[0][1:2], 0, 7,
                                                                QUESTIONNAIRES[0][4])
    return qid, f"A customer's security questionnaire arrives, {qid}. Its answers await drafting."


EVENTS = {"questionnaire-received": _arrive}
