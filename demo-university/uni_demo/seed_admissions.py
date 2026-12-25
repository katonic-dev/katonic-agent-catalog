"""Seed of the admissions system: the entry requirements ER-1 to ER-7 with each programme's figures and the table of
qualifications, the applications for the next intake, the scholarship awards with their criteria SC-1 to SC-7, and the
scholarship applications.

The arrival `application-received` adds one application from APP-5170 upward. The arrival `offer-results-received` brings
results for a conditional offer (seed_offers).
"""

from __future__ import annotations

from datetime import date

from . import (seed_admissions_decisions, seed_applicant_enquiries, seed_awards, seed_offers, seed_transcripts,
               seed_transfer)
from .seed_common import at, born, d_ago, long_date

DOCUMENTS = ("an academic transcript", "a personal statement", "a reference")

ENTRY_REQUIREMENTS = [
    ("ER-1", "Qualification", "The applicant holds a qualification the table of qualifications lists, with an overall result, "
     "converted to points out of 100 by the table, at or above the programme's minimum. A qualification the table does not "
     "list is for the admissions officer: the requirements hold nothing for it."),
    ("ER-2", "Subject", "Where the programme names a required subject, the applicant's result in it is at or above the "
     "programme's minimum subject result, out of 100. A result exactly on the minimum meets it. Where the programme names "
     "no subject, the requirement does not apply."),
    ("ER-3", "English language", "An applicant whose qualification was not taken in Meridia sends an English language test "
     "certificate with an overall score at or above 6.0 for an undergraduate programme and 6.5 for a postgraduate one. A "
     "qualification taken in Meridia exempts the applicant."),
    ("ER-4", "Documents", "The application carries an academic transcript, a personal statement and a reference."),
    ("ER-5", "Age", "The applicant is 17 or over in whole years on the programme's start date. A birthday on that date gives "
     "the new age."),
    ("ER-6", "Closing date", "The application is received on or before the programme's closing date for the intake: the "
     "early closing date for a programme that asks for a portfolio, the main closing date for every other. An application "
     "received on the closing date is in time."),
    ("ER-7", "Portfolio", "Where the programme asks for a portfolio, the portfolio is received. Where it does not, the "
     "requirement does not apply."),
]

QUALIFICATIONS = [
    # name, the most points it gives, taken in Meridia
    ("Meridia Upper Secondary Certificate", 100, True),
    ("Meridia Technical Diploma", 100, True),
    ("Calloran Baccalaureate", 45, False),
    ("Bachelor's degree", 100, False),
]

# programme: minimum overall points, required subject, minimum subject points, portfolio
PROGRAMME_ENTRY = {
    "PRG-21": (72, "Mathematics", 70, False),
    "PRG-22": (72, "Mathematics", 70, False),
    "PRG-23": (65, None, None, False),
    "PRG-24": (68, "Biology", 60, False),
    "PRG-25": (65, None, None, False),
    "PRG-26": (60, None, None, True),
    "PRG-27": (60, "Mathematics", 60, False),
}


def intake_dates(today: date) -> dict:
    """The next intake: the early closing date (programmes that ask for a portfolio) passed 9 days before the university
    date; the main closing date is 30 days after it; the programmes start 280 days after it."""
    return {"early_closing_date": d_ago(today, 9), "closing_date": d_ago(today, -30), "start_date": d_ago(today, -280)}


def _app(today, aid, name, years_on_start, programme, qualification, overall, subject_result, english, docs, received_days,
         portfolio=None, country="Meridia"):
    start = intake_dates(today)["start_date"]
    start_day = date.fromisoformat(start)
    # (years, days): the applicant turned `years` that many days before the start date; 0 days is a birthday on it
    years, days = years_on_start
    dob = born(start_day, years, days)
    return {"id": aid, "applicant_name": name, "date_of_birth": dob, "programme_id": programme,
            "qualification": qualification, "qualification_country": country, "overall_result": overall,
            "subject_results": subject_result, "english_test_score": english,
            "documents_attached": list(docs), "portfolio_received": portfolio,
            "received_at": at(today, received_days, "10:15"), "status": "received, awaiting a decision"}


def application_records(today: date) -> list[dict]:
    return [
        _app(today, "APP-5101", "Maren Holloway", (18, 200), "PRG-22", "Meridia Upper Secondary Certificate", 78,
             {"Mathematics": 70}, None, DOCUMENTS, 20),
        _app(today, "APP-5102", "Dario Penhallow", (18, 90), "PRG-21", "Meridia Upper Secondary Certificate", 80,
             {"Mathematics": 64}, None, DOCUMENTS, 25),
        _app(today, "APP-5103", "Yuki Brannagh", (24, 40), "PRG-27", "Bachelor's degree", 68, {"Mathematics": 74}, None,
             ["an academic transcript", "a personal statement"], 14, country="Calloran"),
        _app(today, "APP-5104", "Sefton Arkwell", (19, 10), "PRG-25", "Tessaly Leaving Award", 31, {}, 6.0, DOCUMENTS, 30,
             country="Tessaly"),
        _app(today, "APP-5105", "Liesel Marrow", (17, 0), "PRG-26", "Meridia Upper Secondary Certificate", 71, {}, None,
             DOCUMENTS, 7, portfolio=True),
    ]


def build_admissions(today: date) -> dict:
    return {
        "ad_entry_requirements": {i: {"id": i, "title": t, "words": w} for i, t, w in ENTRY_REQUIREMENTS},
        "ad_qualifications": {n: {"name": n, "most_points": m, "taken_in_meridia": h} for n, m, h in QUALIFICATIONS},
        "ad_programme_entry": {"entry of " + p: {"programme_id": p, "minimum_overall": a, "required_subject": s, "minimum_subject": m,
                                   "portfolio": f} for p, (a, s, m, f) in PROGRAMME_ENTRY.items()},
        "ad_intake": intake_dates(today),
        "ad_applications": {a["id"]: a for a in application_records(today)},
        **seed_awards.build_awards(today),
        **seed_transfer.build_transfer(today),
        **seed_offers.build_offers(today),
        **seed_applicant_enquiries.build_applicant_enquiries(today),
        **seed_transcripts.build_transcripts(today),
        **seed_admissions_decisions.build_admissions_decisions(today),
    }


def counts(d: dict) -> dict:
    return {"applications awaiting a decision": sum(1 for a in d.get("ad_applications", {}).values()
                                                    if a.get("status") == "received, awaiting a decision"),
            **seed_awards.counts(d), **seed_transfer.counts(d), **seed_offers.counts(d)}


# ------------------------------------------------------------------ the arrival
TEMPLATES = [
    # name, programme, qualification, overall, subject results, documents
    ("Rosalind Fairley", "PRG-23", "Meridia Upper Secondary Certificate", 74, {}, DOCUMENTS),
    ("Tavish Monro", "PRG-24", "Meridia Technical Diploma", 70, {"Biology": 66}, DOCUMENTS[:2]),
]


def _new_application(store, n: int):
    today = store.settings.university_today
    apps = store.data.setdefault("ad_applications", {})
    name, programme, qual, overall, subjects, docs = TEMPLATES[n % len(TEMPLATES)]
    aid = store.next_free("application", 5170, apps, lambda k: f"APP-{k}")
    apps[aid] = _app(today, aid, name, (18, 150), programme, qual, overall, subjects, None, docs, 0)
    return aid, (f"An application was received: {aid}, from {name} for {programme}, received on "
                 f"{long_date(apps[aid]['received_at'])}. Check it.")


EVENTS = {"application-received": _new_application, "offer-results-received": seed_offers.new_results}
