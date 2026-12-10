"""Seed of the housing system: applications to join the social housing register (HRA-), the eligibility and priority
rules HR-1 to HR-6, the income limits, the savings cap and the bedroom standard.

An application gives the applicant (a resident of the registry), the household with each member's relationship and age,
the household income per month, the savings, the bedrooms of the home the household lives in now, the priority claimed
(homelessness, overcrowding, a medical need or none) and each piece of proof with its kind and date. The system measures
each rule and works out the priority band. Nothing here accepts, refuses or places an applicant.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

HOMELESS, OVERCROWDED, MEDICAL, NONE = "homelessness", "overcrowding", "a medical need", "none"
IDENTITY, ADDRESS, NOTICE, MEDICAL_PROOF, INCOME = ("proof of identity", "proof of current address", "a notice to quit",
                                                    "a medical evidence form", "proof of income")
INCOME_LIMITS = {1: 2200.0, 2: 2800.0, 3: 3300.0, 4: 3800.0}
SAVINGS_CAP = 16000.0
LOCAL_MONTHS = 24

HOUSING_RULES = [
    ("HR-1", "Local connection",
     "The applicant has lived in Port Ilvane for at least 2 years (24 whole months) on the application date, by the "
     "registry's date. Exactly 24 whole months is met."),
    ("HR-2", "Household income",
     "The household income per month is at or below the limit for the household size: 1 person USD 2,200.00; 2 people "
     "USD 2,800.00; 3 people USD 3,300.00; 4 or more people USD 3,800.00. Income equal to the limit is met."),
    ("HR-3", "Savings", "The household's savings are below USD 16,000.00."),
    ("HR-4", "Proof of identity", "Proof of the applicant's identity is held."),
    ("HR-5", "Proof of current address", "Proof of the household's current address is held."),
    ("HR-6", "Proof of the priority claimed",
     "Homelessness is backed by a notice to quit; a medical need by a medical evidence form; overcrowding by the bedrooms "
     "of the current home against the bedroom standard. With no priority claimed, the rule does not apply."),
]
BEDROOM_STANDARD = ("One bedroom for the applicant and any partner, one for each other adult, and one for each two "
                    "children under 18.")


def _member(relationship, age):
    return {"relationship": relationship, "age": age}


def _proof(kind, document, days_ago):
    return {"kind": kind, "document": document, "dated": days_ago}


def _application(today, hid, *, applied, applicant, members, income, savings, bedrooms_now, priority, proof,
                 applicant_says=""):
    return {"id": hid, "status": "submitted", "applied_on": d_ago(today, applied), "applicant_resident_id": applicant,
            "household": {"size": len(members), "members": members}, "income_per_month_usd": income,
            "savings_usd": savings, "bedrooms_now": bedrooms_now, "priority_claimed": priority,
            "proof": [{**p, "dated": d_ago(today, p["dated"])} for p in proof], "applicant_says": applicant_says}


def application_records(today: date) -> list[dict]:
    return [
        _application(today, "HRA-4301", applied=4, applicant="RES-3190",
                     members=[_member("applicant", 40), _member("partner", 41), _member("child", 9), _member("child", 12),
                              _member("child", 15)],
                     income=3400.0, savings=2100.0, bedrooms_now=2, priority=OVERCROWDED,
                     proof=[_proof(IDENTITY, "passport", 30), _proof(ADDRESS, "tenancy agreement", 400),
                            _proof(INCOME, "payslips for two months", 20)],
                     applicant_says="Five of us share a two-bedroom flat."),
        _application(today, "HRA-4302", applied=2, applicant="RES-3193",
                     members=[_member("applicant", 55)],
                     income=1450.0, savings=900.0, bedrooms_now=1, priority=MEDICAL,
                     proof=[_proof(IDENTITY, "identity card", 60), _proof(INCOME, "pension statement", 15)],
                     applicant_says="I cannot manage the stairs to my flat since my operation."),
        _application(today, "HRA-4303", applied=6, applicant="RES-3191",
                     members=[_member("applicant", 61), _member("partner", 58)],
                     income=3050.0, savings=4000.0, bedrooms_now=1, priority=NONE,
                     proof=[_proof(IDENTITY, "passport", 100), _proof(ADDRESS, "utility bill", 25),
                            _proof(INCOME, "payslips for two months", 12)],
                     applicant_says="We would like a home with a garden."),
        _application(today, "HRA-4304", applied=1, applicant="RES-3146",
                     members=[_member("applicant", 37), _member("child", 6)],
                     income=1700.0, savings=300.0, bedrooms_now=1, priority=HOMELESS,
                     proof=[_proof(IDENTITY, "passport", 45), _proof(ADDRESS, "tenancy agreement", 700),
                            _proof(NOTICE, "notice to quit from the landlord", 9), _proof(INCOME, "payslip", 14)],
                     applicant_says="My landlord is selling the house and has given us notice."),
    ]


def build_housing(today: date) -> dict:
    # The applications whose fault only a reader finds, and the earlier applications, are in seed_housing_evidence.
    from .seed_housing_evidence import earlier_records, reader_applications
    from .seed_registry import resident_records
    residents = {r["id"]: r for r in resident_records(today)}
    records = application_records(today) + reader_applications(today, residents)
    return {"hs_applications": {r["id"]: r for r in records},
            "hs_rules": {i: {"id": i, "title": t, "rule": text} for i, t, text in HOUSING_RULES},
            "hs_earlier": earlier_records(today)}


def counts(d: dict) -> dict:
    return {"housing applications awaiting a check": sum(
        1 for r in d.get("hs_applications", {}).values() if r.get("status") == "submitted")}
