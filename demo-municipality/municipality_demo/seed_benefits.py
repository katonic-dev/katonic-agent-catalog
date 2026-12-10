"""Seed of the benefits system: hardship assistance applications with the household, income, savings and evidence, the
eligibility rules EL-1 to EL-9, and the assistance already paid (PAY-).

An application gives the applicant, the household (its size and members), the household income per month, the savings,
the kind of assistance and the reason as closed codes (an application of another kind is held under "other", with the
applicant's own words), the amount applied for, the amount awarded (none until the benefits officer decides), each piece
of evidence with its date, and the guardian where named. The system measures each rule. Nothing here awards or refuses
assistance.

The words of each piece of evidence are written by seed_benefits_evidence from the same facts. Five applications,
HAA-7121 to HAA-7125, carry something only a reader of the evidence finds: their fields are in order, and the words of
one document are not.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date
from .seed_registry import months_back

UTILITY, FOOD, RENT, GOODS, OTHER = ("help with utility bills", "food and essential items", "rent arrears",
                                     "essential household goods", "other")
KINDS = (UTILITY, FOOD, RENT, GOODS)
REASONS = ("financial hardship", "loss of income", "disability", "emergency")
CAPS = {UTILITY: 400.0, FOOD: 250.0, RENT: 1200.0, GOODS: 600.0}
THRESHOLDS = {1: 1200.0, 2: 1650.0, 3: 2050.0, 4: 2400.0}
SAVINGS_CAP = 3000.0
INCOME, HOME, RESIDENCE = "income evidence", "tenancy or ownership evidence", "residence evidence"
IDENTITY, SAVINGS, GUARDIAN = "identity evidence", "savings evidence", "guardian evidence"

ELIGIBILITY_RULES = [
    ("EL-1", "Residence",
     "The applicant has lived in Port Ilvane for at least 6 whole months on the application date, by the registry's date. "
     "Exactly 6 whole months is met."),
    ("EL-2", "Household income",
     "The household income per month is at or below the threshold for the household size: 1 person USD 1,200.00; 2 people "
     "USD 1,650.00; 3 people USD 2,050.00; 4 people USD 2,400.00; USD 300.00 more for each further person. Income equal to "
     "the threshold is met."),
    ("EL-3", "Savings", "The household's savings are below USD 3,000.00. Savings of USD 3,000.00 exactly are not below."),
    ("EL-4", "No assistance of the same kind in 12 months",
     "No assistance of the same kind was paid to the household in the 12 months before the application date. A payment of "
     "another kind does not count."),
    ("EL-5", "The cap for the kind",
     "The amount applied for is at most the cap for the kind: utility bills USD 400.00; food and essential items USD 250.00; "
     "rent arrears USD 1,200.00; essential household goods USD 600.00. The rules give no cap for any other kind."),
    ("EL-6", "Income evidence in date",
     "Income evidence is held and dated no more than 3 months before the application date: on or after the same day of the "
     "month three months before (the last day of that month where the day does not exist)."),
    ("EL-7", "Tenancy or ownership",
     "Evidence of a tenancy or of ownership of the home at the applicant's address is held."),
    ("EL-8", "An applicant under 18",
     "An applicant aged under 18 on the application date has a guardian named, who signs the application. Aged 18 or over: "
     "the rule does not apply."),
    ("EL-9", "The decision date",
     "The decision is due within 5 working days of the application date when a member of the household has a vulnerability "
     "flag in the registry (the fast track), and within 15 working days otherwise."),
]


def threshold_for(size: int) -> float:
    if size <= 4:
        return THRESHOLDS[max(1, size)]
    return THRESHOLDS[4] + 300.0 * (size - 4)


def _member(resident_id=None, relationship="", described=None) -> dict:
    return {"resident_id": resident_id, "relationship": relationship, "described": described}


def _evidence(kind, document, dated, *, in_name_of=None, address_id=None, note="") -> dict:
    return {"kind": kind, "document": document, "dated": dated, "in_name_of": in_name_of, "address_id": address_id,
            "note": note}


def _application(today, aid, *, applied, applicant, members, income, savings, kind, reason, amount, evidence,
                 status="submitted", own_words=None, guardian=None, applicant_says="", residence_claimed_since=None,
                 awarded=None, decided_on=None, withdrawn_on=None) -> dict:
    return {"id": aid, "status": status, "applied_on": d_ago(today, applied), "applicant_resident_id": applicant,
            "household": {"size": len(members), "members": members}, "income_per_month_usd": income,
            "savings_usd": savings, "kind": kind, "kind_in_own_words": own_words, "reason": reason,
            "amount_applied_for_usd": amount, "amount_awarded_usd": awarded, "evidence": evidence, "guardian": guardian,
            "applicant_says": applicant_says, "residence_claimed_since": residence_claimed_since,
            "decided_on": decided_on, "withdrawn_on": withdrawn_on}


def month_year(iso: str) -> str:
    names = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
             "December")
    day = date.fromisoformat(iso[:10])
    return f"{names[day.month - 1]} {day.year}"


def application_records(today: date) -> list[dict]:
    a = lambda n: d_ago(today, n)  # noqa: E731
    letter = months_back(today, 22, 22)
    return [
        _application(today, "HAA-7101", applied=3, applicant="RES-3186",
                     members=[_member("RES-3186", "applicant"), _member(None, "child", "a child aged 9"),
                              _member(None, "child", "a child aged 12")],
                     income=2050.0, savings=820.0, kind=UTILITY, reason="loss of income", amount=310.0,
                     evidence=[_evidence(INCOME, "payslip", a(24), in_name_of="RES-3186"),
                               _evidence(HOME, "tenancy agreement", a(400), in_name_of="RES-3186", address_id="PRM-1186"),
                               _evidence(IDENTITY, "identity card", a(2210), in_name_of="RES-3186"),
                               _evidence(SAVINGS, "bank statement", a(5), in_name_of="RES-3186")],
                     applicant_says="My hours were cut and the winter electricity bill is overdue."),
        _application(today, "HAA-7102", applied=0, applicant="RES-3185",
                     members=[_member("RES-3185", "applicant"), _member("RES-3184", "mother")],
                     income=1480.0, savings=400.0, kind=FOOD, reason="financial hardship", amount=180.0,
                     evidence=[_evidence(INCOME, "bank statement", a(110), in_name_of="RES-3185"),
                               _evidence(IDENTITY, "identity card", a(1460), in_name_of="RES-3185")],
                     applicant_says="I care for my mother and our money does not stretch to the end of the month."),
        _application(today, "HAA-7103", applied=5, applicant="RES-3183", members=[_member("RES-3183", "applicant")],
                     income=1050.0, savings=260.0, kind=RENT, reason="loss of income", amount=950.0,
                     evidence=[_evidence(INCOME, "payslip", a(28), in_name_of="RES-3183"),
                               _evidence(HOME, "tenancy agreement", a(700), in_name_of="RES-3183", address_id="PRM-1185"),
                               _evidence(IDENTITY, "identity card", a(3020), in_name_of="RES-3183"),
                               _evidence(SAVINGS, "bank statement", a(8), in_name_of="RES-3183")],
                     applicant_says="I lost my second job and fell behind with the rent."),
        _application(today, "HAA-7104", applied=0, applicant="RES-3182",
                     members=[_member("RES-3182", "applicant"), _member(None, "partner", "a partner"),
                              _member(None, "child", "a child aged 4"), _member(None, "child", "a child aged 7")],
                     income=1900.0, savings=1250.0, kind=OTHER, own_words="funeral costs for my father", reason="emergency",
                     amount=900.0,
                     evidence=[_evidence(INCOME, "bank statement", a(10), in_name_of="RES-3182"),
                               _evidence(HOME, "tenancy agreement", a(180), in_name_of="RES-3182", address_id="PRM-1184"),
                               _evidence(IDENTITY, "identity card", a(950), in_name_of="RES-3182")],
                     applicant_says="My father died and I must pay for his funeral."),
        _application(today, "HAA-7105", applied=6, applicant="RES-3181",
                     members=[_member("RES-3181", "applicant"), _member("RES-3180", "mother and guardian")],
                     income=1320.0, savings=150.0, kind=GOODS, reason="financial hardship", amount=540.0,
                     guardian={"resident_id": "RES-3180", "named": True, "signed": True},
                     residence_claimed_since=letter,
                     evidence=[_evidence(INCOME, "payslip of the guardian", a(30), in_name_of="RES-3180"),
                               _evidence(HOME, "tenancy agreement", a(170), in_name_of="RES-3180", address_id="PRM-1183"),
                               _evidence(RESIDENCE, "school enrolment letter", letter, in_name_of="RES-3181",
                                         note="enrolment at a school in Saltmarsh, at a Saltmarsh address"),
                               _evidence(IDENTITY, "identity card", a(400), in_name_of="RES-3181"),
                               _evidence(GUARDIAN, "letter of the guardian", a(6), in_name_of="RES-3180")],
                     applicant_says=(f"We have been living in Saltmarsh since {month_year(letter)}. We need a bed and a "
                                     "cooker.")),
        # what only a reader of the evidence finds: the fields of each are in order, so the measured read gives every
        # standing below; the words of one document are not (seed_benefits_evidence writes them, and keeps the reader's
        # right answer)
        _application(today, "HAA-7121", applied=1, applicant="RES-3192", members=[_member("RES-3192", "applicant")],
                     income=1100.0, savings=400.0, kind=FOOD, reason="loss of income", amount=200.0,
                     evidence=[_evidence(INCOME, "payslip", a(15), in_name_of="RES-3192"),
                               _evidence(HOME, "tenancy agreement", a(600), in_name_of="RES-3192", address_id="PRM-1194"),
                               _evidence(IDENTITY, "identity card", a(1830), in_name_of="RES-3192"),
                               _evidence(SAVINGS, "bank statement", a(3), in_name_of="RES-3192")],
                     applicant_says="My shifts at the bakery were cut and I am short of money for food."),
        _application(today, "HAA-7122", applied=2, applicant="RES-3190",
                     members=[_member("RES-3190", "applicant"), _member(None, "child", "a child aged 15")],
                     income=1400.0, savings=900.0, kind=UTILITY, reason="financial hardship", amount=300.0,
                     evidence=[_evidence(INCOME, "payslip", a(20), in_name_of="RES-3190"),
                               _evidence(HOME, "tenancy agreement", a(900), in_name_of="RES-3190", address_id="PRM-1191"),
                               _evidence(IDENTITY, "identity card", a(2600), in_name_of="RES-3190"),
                               _evidence(SAVINGS, "bank statement", a(4), in_name_of="RES-3190")],
                     applicant_says="The gas bill for the winter is more than we can pay this month."),
        _application(today, "HAA-7123", applied=1, applicant="RES-3188", members=[_member("RES-3188", "applicant")],
                     income=1050.0, savings=500.0, kind=RENT, reason="loss of income", amount=700.0,
                     residence_claimed_since=months_back(today, 89),
                     evidence=[_evidence(INCOME, "payslip", a(12), in_name_of="RES-3188"),
                               _evidence(HOME, "tenancy agreement", a(75), in_name_of="RES-3188", address_id="PRM-1188"),
                               _evidence(IDENTITY, "identity card", a(1200), in_name_of="RES-3188"),
                               _evidence(SAVINGS, "bank statement", a(2), in_name_of="RES-3188")],
                     applicant_says=("I have rented 27 Beacon Road since I came to Port Ilvane in "
                                     f"{month_year(months_back(today, 89))}. My hours were cut and I am behind with the "
                                     "rent.")),
        _application(today, "HAA-7124", applied=0, applicant="RES-3195", members=[_member("RES-3195", "applicant")],
                     income=1150.0, savings=300.0, kind=RENT, reason="financial hardship", amount=800.0,
                     evidence=[_evidence(INCOME, "payslip", a(9), in_name_of="RES-3195"),
                               _evidence(HOME, "tenancy agreement", a(500), in_name_of="RES-3195", address_id="PRM-1195"),
                               _evidence(IDENTITY, "identity card", a(2900), in_name_of="RES-3195"),
                               _evidence(SAVINGS, "bank statement", a(1), in_name_of="RES-3195")],
                     applicant_says="I live alone and fell two months behind with the rent."),
        _application(today, "HAA-7125", applied=3, applicant="RES-3198", members=[_member("RES-3198", "applicant")],
                     income=1000.0, savings=350.0, kind=FOOD, reason="loss of income", amount=220.0,
                     evidence=[_evidence(INCOME, "bank statement", a(6), in_name_of="RES-3198"),
                               _evidence(HOME, "tenancy agreement", a(1300), in_name_of="RES-3198", address_id="PRM-1198"),
                               _evidence(IDENTITY, "identity card", a(3300), in_name_of="RES-3198")],
                     applicant_says="My only income is my wage, and it no longer covers food for the month."),
        # plain records around the cases
        _application(today, "HAA-7110", applied=160, applicant="RES-3149", members=[_member("RES-3149", "applicant")],
                     income=980.0, savings=300.0, kind=UTILITY, reason="financial hardship", amount=280.0,
                     evidence=[_evidence(INCOME, "payslip", a(175), in_name_of="RES-3149"),
                               _evidence(HOME, "tenancy agreement", a(900), in_name_of="RES-3149", address_id="PRM-1149")],
                     status="decided", awarded=280.0, decided_on=a(152)),
        _application(today, "HAA-7111", applied=25, applicant="RES-3144", members=[_member("RES-3144", "applicant")],
                     income=1100.0, savings=900.0, kind=FOOD, reason="loss of income", amount=200.0,
                     evidence=[_evidence(INCOME, "payslip", a(40), in_name_of="RES-3144")],
                     status="withdrawn", withdrawn_on=a(20), applicant_says="Withdrawn by the applicant."),
    ]


def _third_of_march(today: date) -> str:
    day = date(today.year, 3, 3)
    return (day if (today - day).days >= 60 else date(today.year - 1, 3, 3)).isoformat()


def payment_records(today: date) -> list[dict]:
    a = lambda n: d_ago(today, n)  # noqa: E731

    def pay(pid, application, resident, household, kind, amount, paid):
        return {"id": pid, "application_id": application, "paid_to_resident_id": resident, "household_resident_ids": household,
                "kind": kind, "amount_usd": amount, "paid_on": paid if isinstance(paid, str) else a(paid)}

    return [
        pay("PAY-7201", "HAA-7110", "RES-3149", ["RES-3149"], UTILITY, 280.0, 150),
        pay("PAY-7202", None, "RES-3141", ["RES-3141"], GOODS, 450.0, 300),
        pay("PAY-7203", None, "RES-3186", ["RES-3186"], FOOD, 150.0, 245),
        # 3 Mar of the authority year (of the year before when that is less than 60 days back): 267 days before the
        # application of HAA-7103 for the authority date, and on no date another system holds for other authority dates
        pay("PAY-7205", None, "RES-3183", ["RES-3183"], RENT, 700.0, _third_of_march(today)),
    ]


def build_benefits(today: date) -> dict:
    return {"bn_applications": {r["id"]: r for r in application_records(today)},
            "bn_rules": {i: {"id": i, "title": t, "rule": text} for i, t, text in ELIGIBILITY_RULES},
            "bn_payments": {r["id"]: r for r in payment_records(today)}}


def counts(d: dict) -> dict:
    return {"assistance applications awaiting assessment": sum(
        1 for a in d.get("bn_applications", {}).values() if a.get("status") == "submitted")}


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # applicant, members, income, savings, kind, reason, amount, own words, what the applicant says
    ("RES-3179", [("RES-3179", "applicant")], 1150.0, 600.0, UTILITY, "financial hardship", 260.0, None,
     "The heating bill came in higher than I can pay."),
    ("RES-3196", [("RES-3196", "applicant")], 1300.0, 200.0, FOOD, "loss of income", 220.0, None,
     "I am between jobs and short of money for food."),
    ("RES-3189", [("RES-3189", "applicant")], 1000.0, 3000.0, GOODS, "emergency", 480.0, None,
     "The cooker broke and cannot be repaired."),
]


def _new_application(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    applicant, members, income, savings, kind, reason, amount, words, says = _TEMPLATES[n % len(_TEMPLATES)]
    apps = store.data.setdefault("bn_applications", {})
    aid = store.next_free("assistance_application", 7170, apps, lambda k: f"HAA-{k}")
    regs = store.data.get("rg_residents", {})
    home = (regs.get(applicant) or {}).get("premises_id")
    apps[aid] = _application(today, aid, applied=0, applicant=applicant,
                             members=[_member(r, rel) for r, rel in members], income=income, savings=savings, kind=kind,
                             reason=reason, amount=amount, own_words=words, applicant_says=says,
                             evidence=[_evidence(INCOME, "payslip", d_ago(today, 12), in_name_of=applicant),
                                       _evidence(HOME, "tenancy agreement", d_ago(today, 500), in_name_of=applicant,
                                                 address_id=home),
                                       _evidence(IDENTITY, "identity card", d_ago(today, 1700), in_name_of=applicant),
                                       _evidence(SAVINGS, "bank statement", d_ago(today, 2), in_name_of=applicant)])
    return aid, (f"A hardship assistance application was submitted: {aid}, {kind}, from {applicant}, on "
                 f"{long_date(apps[aid]['applied_on'])}. Assess it.")


EVENTS = {"assistance-application": _new_application}
