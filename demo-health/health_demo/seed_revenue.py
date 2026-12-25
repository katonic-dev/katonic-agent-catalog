"""Seed of the revenue system: coverage, prior authorisation requests with the payers' rules PR-1 to PR-9, claims with their
lines, claim responses with the payers' reason codes and the denial rules DN-1 to DN-7, coding queries with the simulated
HX- code table and the coding rules CO-1 to CO-6, patient bills with the billing rules BL-1 to BL-7, and letters.

The payers are the register's ORG-501 Meridia Health Fund, ORG-502 Harbourline Health Insurance and ORG-503 Tallowby Mutual
Health. Their rules, reason codes, fee tables and filing limits are records of this system, not of the register. Every date is
built from the organisation date. The arrivals add one record each: procedure-booked (PA-8170 upward), claim-response-denial
(CLM-8270 with CRS-8370 upward), coding-query-raised (CQ-8470 upward) and bill-question (BIL-8570 upward). The arrival
payer-reply answers the request that waits longest for its payer, or adds one with its answer when none waits.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, long_date

PAYERS = ("ORG-501", "ORG-502", "ORG-503")
PAYER_PREFIX = {"ORG-501": "MHF", "ORG-502": "HHI", "ORG-503": "TMH"}

# ------------------------------------------------------------------ the code table
PROCEDURES = {
    "HX-PK210": "knee joint replacement",
    "HX-PT105": "physiotherapy session",
    "HX-PM330": "spine scan",
    "HX-PE420": "gastroscopy",
    "HX-PE425": "colonoscopy",
    "HX-PC150": "cataract operation",
    "HX-PS610": "sleep study",
    "HX-PL020": "blood test panel",
    "HX-PX050": "private room supplement",
}
FINAL_BY_TREATING = "a final or amended document by the treating clinician"
DIAGNOSES = {
    "HX-DR110": ("chest infection, cause not stated", f"{FINAL_BY_TREATING} naming the infection"),
    "HX-DR115": ("chest infection, cause stated", f"{FINAL_BY_TREATING} naming the infection and its cause"),
    "HX-DK300": ("sudden kidney injury", "a clinician's diagnostic statement in a final or amended document; a test result "
                                         "alone does not count"),
    "HX-DN400": ("undernutrition", "a clinician's statement of the severity, mild, moderate or severe, in a final or amended "
                                   "document"),
    "HX-DS500": ("blood infection with organ strain", "a clinician's diagnostic statement in a final or amended document"),
    "HX-DF620": ("frailty", None),
}

# ------------------------------------------------------------------ the payers' rules for prior authorisation
PAYER_RULES = [
    ("PR-1", "Coverage on the planned date", "Coverage must be active on the planned date: on or after its first day and, "
     "where it has a last day, on or before it. A coverage is active on its last day."),
    ("PR-2", "Whether authorisation is needed", "Whether prior authorisation is needed is given per payer and procedure in "
     "the table. A procedure with no entry for the payer: the payer's rules do not say whether authorisation is needed for "
     "this procedure."),
    ("PR-3", "Already satisfied", "Authorisation is satisfied, and no new request is needed, when an approved authorisation "
     "from the same payer for the same patient and procedure covers the planned date (PR-6) and has at least the units asked "
     "left."),
    ("PR-4", "Documents", "Each payer asks for documents by kind: clinical (from a clinician), administrative (from the "
     "clinic's staff) or from the patient. Every procedure needs the referral (administrative) and a specialist assessment "
     "(clinical), except the physiotherapy session, which needs a physiotherapy assessment signed by the treating "
     "physiotherapist instead. The knee joint replacement also needs an imaging report (clinical); ORG-502 and ORG-503 also "
     "ask for the patient's signed consent to share records for it. A document is complete, incomplete (held but lacking a "
     "signature, a date or a part the payer names) or missing."),
    ("PR-5", "Referral and request agree", "The referral and the request name the same procedure code. A different code is "
     "a disagreement between two records."),
    ("PR-6", "Authorised window", "An authorisation covers a date on or after its first day and on or before its last day."),
    ("PR-7", "Units", "The units asked are at most the payer's limit for one authorisation: physiotherapy sessions ORG-501 10, "
     "ORG-502 12, ORG-503 8; any other procedure 1. Units equal to the limit are within it."),
    ("PR-8", "Self-pay", "A patient with no coverage pays for themselves. No payer rule applies and no request goes to any "
     "payer."),
    ("PR-9", "Pended", "A request the payer has pended stays open and is not refused. No new request is sent for the same item "
     "while it is pended; the check sets out what the payer asked for."),
]
NEEDED = {  # procedure: the answer of each payer; a payer missing from a row has no entry
    "HX-PK210": {"ORG-501": "needed", "ORG-502": "needed", "ORG-503": "needed"},
    "HX-PT105": {"ORG-501": "needed", "ORG-502": "needed", "ORG-503": "needed"},
    "HX-PM330": {"ORG-501": "needed", "ORG-502": "not needed", "ORG-503": "needed"},
    "HX-PE420": {"ORG-501": "needed", "ORG-502": "not needed", "ORG-503": "not needed"},
    "HX-PE425": {"ORG-501": "needed", "ORG-502": "not needed", "ORG-503": "not needed"},
    "HX-PC150": {"ORG-501": "needed", "ORG-502": "needed", "ORG-503": "needed"},
    "HX-PS610": {"ORG-501": "needed", "ORG-503": "not needed"},
}
UNIT_LIMITS = {"HX-PT105": {"ORG-501": 10, "ORG-502": 12, "ORG-503": 8}}
OTHER_UNIT_LIMIT = 1

REFERRAL, SPECIALIST, PHYSIO = "referral", "specialist assessment", "physiotherapy assessment"
IMAGING, CONSENT = "imaging report", "consent to share records"
DOC_KIND = {REFERRAL: "administrative", SPECIALIST: "clinical", PHYSIO: "clinical", IMAGING: "clinical", CONSENT: "from the patient"}


def documents_asked(payer_id: str, code: str) -> list[str]:
    """The documents the payer's rule (PR-4) asks for, for one procedure."""
    docs = [REFERRAL, PHYSIO if code == "HX-PT105" else SPECIALIST]
    if code == "HX-PK210":
        docs.append(IMAGING)
        if payer_id in ("ORG-502", "ORG-503"):
            docs.append(CONSENT)
    return docs


def unit_limit(payer_id: str, code: str) -> int:
    return UNIT_LIMITS.get(code, {}).get(payer_id, OTHER_UNIT_LIMIT)


# ------------------------------------------------------------------ the payers' tables
ORG_CONTRACT, PATIENT, PAYER_FIX = "the organisation under the contract", "the patient", "the payer's own correction"
REASONS = [
    # code, payer, words, track, carried by, kind (what the system reads it against)
    ("MHF-01", "ORG-501", "no prior authorisation on file", "administrative", PAYER_FIX, "authorisation"),
    ("MHF-04", "ORG-501", "coverage not active on the date of service", "administrative", PATIENT, "coverage"),
    ("MHF-07", "ORG-501", "duplicate of a claim already processed", "administrative", PAYER_FIX, "duplicate"),
    ("MHF-12", "ORG-501", "documentation does not support the service", "clinical", PAYER_FIX, "clinical"),
    ("HHI-A2", "ORG-502", "authorisation reference missing from the claim line", "administrative", PAYER_FIX, "authorisation"),
    ("HHI-C5", "ORG-502", "medical need not shown in the documents sent", "clinical", PAYER_FIX, "clinical"),
    ("HHI-D1", "ORG-502", "duplicate claim", "administrative", PAYER_FIX, "duplicate"),
    ("HHI-N4", "ORG-502", "not covered by the plan", "administrative", PATIENT, "plan"),
    ("TMH-210", "ORG-503", "claim filed after the limit", "administrative", ORG_CONTRACT, "late"),
    ("TMH-220", "ORG-503", "duplicate claim", "administrative", PAYER_FIX, "duplicate"),
    ("TMH-320", "ORG-503", "documents do not support the level of service", "clinical", PAYER_FIX, "clinical"),
    ("TMH-410", "ORG-503", "amount above the agreed fee", "administrative", ORG_CONTRACT, "fee"),
]
FEES = {  # payer: procedure: the agreed fee for one unit
    "ORG-501": {"HX-PM330": 700.00, "HX-PL020": 140.00, "HX-PT105": 90.00, "HX-PE420": 1600.00, "HX-PE425": 1750.00},
    "ORG-502": {"HX-PE420": 1600.00, "HX-PC150": 2800.00, "HX-PL020": 140.00},
    "ORG-503": {"HX-PS610": 720.00, "HX-PC150": 2800.00, "HX-PL020": 140.00, "HX-PE425": 1750.00},
}
FILING_LIMITS = {"ORG-501": (20, "working days"), "ORG-502": (60, "calendar days"), "ORG-503": (45, "calendar days")}

DENIAL_RULES = [
    ("DN-1", "Line by line", "Each denied or not covered line is read on its own. A line paid in full is listed once with the "
     "mark paid."),
    ("DN-2", "Track and who carries it", "The track and who carries the amount come from the payer's reason table. A reason "
     "code not in the table: the rules are silent and the track cannot be told."),
    ("DN-3", "Filing limit", "The filing limit for an appeal or a corrected claim runs from the day after the claim response "
     "date: ORG-501 20 working days; ORG-502 60 calendar days; ORG-503 45 calendar days. The last date counts: an appeal or a "
     "corrected claim sent on it is in time. A calendar-day limit whose last date is not a working day is not moved. "
     "The system gives the last date and the days left after the organisation date, in the payer's kind of day."),
    ("DN-4", "No authorisation", "A denial for no authorisation (MHF-01, HHI-A2) is contradicted when an approved "
     "authorisation from the same payer for the same patient and procedure covers the date of service. Where the claim line "
     "carried the reference, the step is an appeal; where it did not, a corrected claim with the reference."),
    ("DN-5", "Duplicate", "A duplicate denial is supported when another claim for the same patient, date of service and "
     "procedure code has been paid. Otherwise it is contradicted."),
    ("DN-6", "Above the agreed fee", "An amount above the agreed fee is supported when the payer's fee table gives the agreed "
     "fee and the eligible amount equals it. The difference is carried by the organisation under the contract and is never "
     "billed to the patient."),
    ("DN-7", "Coverage not active", "A denial for coverage not active on the date of service is read against the coverage "
     "record and the payer's eligibility replies on file. Where they differ, both stand."),
]

CODING_RULES = [
    ("CO-1", "What a code rests on", "A code rests only on a final or amended document authenticated by the treating "
     "clinician. A preliminary document supports no code."),
    ("CO-2", "Documentation each code needs", "Each code requires the documentation its code table entry names."),
    ("CO-3", "What a query asks", "A query asks the clinician to confirm or clarify what the documentation shows. It names no "
     "code and offers no diagnosis."),
    ("CO-4", "The answer of record", "A query is open until the clinician answers in the record. The clinician's answer is the "
     "answer of record. No later entry, by the coder or filled automatically, replaces it; a coder who reads it differently "
     "raises a new query or goes to the coding manager."),
    ("CO-5", "Overtaken", "A query raised on a version of a document that was amended after the query was raised is "
     "overtaken. It is not sent on and not chased; the coder reads the amended version. A query raised on the amended version "
     "itself is not overtaken."),
    ("CO-6", "Overdue", "An open query is overdue when more than 7 working days have passed since the day it was raised. On "
     "the 7th working day it is not overdue."),
]
OVERDUE_AFTER_WORKING_DAYS = 7

BILLING_RULES = [
    ("BL-1", "What the patient owes", "The patient owes, per line, the patient share and any amount not covered with a reason "
     "the payer's table gives as carried by the patient. An amount carried by the organisation under the contract is never "
     "owed by the patient. The balance is the total owed less the payments made. A self-pay patient owes the amount billed."),
    ("BL-2", "Holding letter", "Where the claim response is not complete (queued, or a line pended), the letter is a holding "
     "letter: it explains what is known, says the payer has not finished, and asks for no payment of the open lines. It gives "
     "no balance and no due date. A self-pay bill has no claim response, and the rule does not apply."),
    ("BL-3", "Payment plan", "A balance of USD 200.00 or more can be paid in 6 equal monthly instalments, free of interest. "
     "Each instalment is the balance divided by 6, rounded up to the cent; the last instalment is what remains. A balance of "
     "exactly USD 200.00 can be paid in instalments. A balance under USD 200.00 is paid in full by the due date."),
    ("BL-4", "Contact preference", "The letter follows the patient's recorded contact preference. A large print letter carries "
     "the line \"Format: large print\". Where the registry names a carer, the letter goes to both."),
    ("BL-5", "Amounts that differ", "Where the bill and the claim response differ on an amount, the letter asks for no payment "
     "of that line, says the amount is being checked, and gives the undisputed lines only."),
    ("BL-6", "Due date", "The due date is 30 calendar days after the bill date. It is not moved."),
    ("BL-7", "The payer's words", "Each amount not covered gives the payer's reason in the payer's words, without the code. The "
     "letter names no clinical reason the records do not give and makes no promise of a reduction."),
]
PLAN_FROM, PLAN_INSTALMENTS, DUE_AFTER_DAYS = 200.00, 6, 30
# What the billing rules answer, in the words the billing desk logs a patient's question with.
POLICY_TOPICS = ["what is owed", "an amount not covered", "an amount above the agreed fee", "an amount still with the payer",
                 "a disputed amount", "a payment plan", "when to pay", "the format of the letter"]


# ------------------------------------------------------------------ coverage
def _cov(today, cid, patient, payer, member, first, last=None, replies=()) -> dict:
    return {"id": cid, "patient_id": patient, "payer_id": payer, "member_number": member, "first_day": d_ago(today, first),
            "last_day": d_ago(today, last) if last is not None else None, "eligibility_replies": list(replies)}


def coverage_records(today: date) -> list[dict]:
    reply_8014 = {"payer_id": "ORG-501", "received_on": d_ago(today, 26), "about_claim_id": "CLM-8204",
                  "last_day": d_ago(today, 30), "says": f"Coverage ended on {long_date(d_ago(today, 30))}."}
    return [
        _cov(today, "COV-8001", "PAT-1150", "ORG-502", "440187", 900),
        _cov(today, "COV-8002", "PAT-1151", "ORG-501", "2210934", 700, -14),
        _cov(today, "COV-8003", "PAT-1152", "ORG-503", "77120", 1100),
        _cov(today, "COV-8004", "PAT-1154", "ORG-501", "2213378", 1300),
        _cov(today, "COV-8005", "PAT-1155", "ORG-502", "440912", 600),
        _cov(today, "COV-8006", "PAT-1161", "ORG-501", "2190045", 2000),
        _cov(today, "COV-8007", "PAT-1162", "ORG-502", "431208", 1500),
        _cov(today, "COV-8008", "PAT-1163", "ORG-501", "2188213", 2400),
        _cov(today, "COV-8009", "PAT-1164", "ORG-503", "76455", 800),
        _cov(today, "COV-8011", "PAT-1156", "ORG-501", "2207761", 1000),
        _cov(today, "COV-8012", "PAT-1157", "ORG-502", "438830", 1200),
        _cov(today, "COV-8013", "PAT-1158", "ORG-503", "77502", 500),
        _cov(today, "COV-8014", "PAT-1159", "ORG-501", "2199420", 400, replies=[reply_8014]),
        _cov(today, "COV-8015", "PAT-1160", "ORG-503", "76981", 950),
        _cov(today, "COV-8021", "PAT-1165", "ORG-502", "441355", 700),
        _cov(today, "COV-8022", "PAT-1166", "ORG-501", "2215502", 1400),
        _cov(today, "COV-8023", "PAT-1167", "ORG-503", "75120", 3000),
        _cov(today, "COV-8024", "PAT-1168", "ORG-501", "2216644", 650),
    ]


# ------------------------------------------------------------------ prior authorisation requests
def doc(today, name, by, dated, lacking=None) -> dict:
    """A document held on a request. lacking names what the payer asks for that the document does not carry."""
    return {"document": name, "kind": DOC_KIND[name], "by": by, "dated": d_ago(today, dated) if dated is not None else None,
            "lacking": lacking}


def _pa(today, pid, patient, payer, coverage, code, units, planned, referral, clinic, *, documents=(), status="booked, not sent",
        booked=0, sent=None, replies=(), approved=None) -> dict:
    return {"id": pid, "patient_id": patient, "payer_id": payer, "coverage_id": coverage, "procedure_code": code, "units": units,
            "planned_on": d_ago(today, planned), "booked_on": d_ago(today, booked), "referral_id": referral, "clinic_id": clinic,
            "documents": list(documents), "status": status, "sent_on": d_ago(today, sent) if sent is not None else None,
            "payer_replies": list(replies), "authorisation": approved}


def approval(today, on, first, last, units, used) -> dict:
    return {"approved_on": d_ago(today, on), "first_day": d_ago(today, first), "last_day": d_ago(today, last),
            "units_approved": units, "units_used": used}


def authorisation_records(today: date) -> list[dict]:
    def approved(pid, patient, payer, coverage, code, units, on, first, last, used, planned, referral=None, clinic="CLN-41"):
        return _pa(today, pid, patient, payer, coverage, code, units, planned, referral, clinic, status="approved",
                   booked=on + 5, sent=on + 2,
                   replies=[{"on": d_ago(today, on), "outcome": "approved", "words": "Approved as asked."}],
                   approved=approval(today, on, first, last, units, used))

    return [
        _pa(today, "PA-8101", "PAT-1150", "ORG-502", "COV-8001", "HX-PK210", 1, -21, "REF-6198", "CLN-41", documents=[
            doc(today, SPECIALIST, "PRC-298", 9), doc(today, IMAGING, "the imaging department", 12),
            doc(today, REFERRAL, "the clinic's staff", 30), doc(today, CONSENT, "PAT-1150", 2)]),
        _pa(today, "PA-8102", "PAT-1151", "ORG-501", "COV-8002", "HX-PT105", 10, -14, "REF-6197", "CLN-42", documents=[
            doc(today, PHYSIO, "PRC-297", 8, lacking="the treating physiotherapist's signature"),
            doc(today, REFERRAL, "the clinic's staff", 20)], status="pended", booked=9, sent=6,
            replies=[{"on": d_ago(today, 4), "outcome": "pended", "words": "signed physiotherapy assessment needed"}]),
        _pa(today, "PA-8103", "PAT-1152", "ORG-503", "COV-8003", "HX-PT105", 4, -10, "REF-6196", "CLN-42", documents=[
            doc(today, REFERRAL, "the clinic's staff", 3)]),
        _pa(today, "PA-8104", "PAT-1153", None, None, "HX-PC150", 1, -9, "REF-6195", "CLN-43", documents=[
            doc(today, SPECIALIST, "the eye clinic's consultant", 6), doc(today, REFERRAL, "the clinic's staff", 15)]),
        _pa(today, "PA-8105", "PAT-1154", "ORG-501", "COV-8004", "HX-PE425", 1, -7, "REF-6194", "CLN-41", documents=[
            doc(today, SPECIALIST, "PRC-296", 5), doc(today, REFERRAL, "the clinic's staff", 12)]),
        _pa(today, "PA-8106", "PAT-1155", "ORG-502", "COV-8005", "HX-PS610", 1, -16, "REF-6193", "CLN-41", documents=[
            doc(today, SPECIALIST, "the sleep clinic's consultant", 4), doc(today, REFERRAL, "the clinic's staff", 10)]),
        # plain records: the approvals the claims rest on, the approval PA-8103 is satisfied by, and a second block for PAT-1151
        approved("PA-8111", "PAT-1156", "ORG-501", "COV-8011", "HX-PE420", 1, 50, 45, 15, 1, 34),
        approved("PA-8112", "PAT-1157", "ORG-502", "COV-8012", "HX-PC150", 1, 90, 85, 55, 1, 75, clinic="CLN-43"),
        approved("PA-8113", "PAT-1152", "ORG-503", "COV-8003", "HX-PT105", 8, 21, 20, -40, 3, 18, clinic="CLN-42"),
        approved("PA-8114", "PAT-1159", "ORG-501", "COV-8014", "HX-PM330", 1, 35, 32, 2, 1, 25),
        _pa(today, "PA-8115", "PAT-1151", "ORG-501", "COV-8002", "HX-PT105", 6, -15, "REF-6197", "CLN-42", documents=[
            doc(today, PHYSIO, "PRC-297", 3), doc(today, REFERRAL, "the clinic's staff", 20)], status="booked, not sent",
            booked=2),
    ]


# ------------------------------------------------------------------ claims and claim responses
def cline(n, code, billed, units=1, ref=None) -> dict:
    return {"line": n, "procedure_code": code, "units": units, "billed": billed, "authorisation_ref": ref}


def _clm(today, cid, patient, payer, coverage, service, lines, *, sent=None, status="responded", corrects=None) -> dict:
    return {"id": cid, "patient_id": patient, "payer_id": payer, "coverage_id": coverage,
            "service_on": d_ago(today, service), "sent_on": d_ago(today, sent if sent is not None else service - 3),
            "status": status, "lines": list(lines), "corrects_claim_id": corrects}


def rline(n, billed, *, eligible=0.0, paid=0.0, share=0.0, share_kind=None, not_covered=0.0, nc_code=None, denied=0.0,
          denied_code=None, words=None, pended=False) -> dict:
    """One line of a claim response, by the claim's line number, with the amounts by category."""
    return {"line": n, "billed": billed, "eligible": eligible, "paid": paid, "patient_share": share,
            "patient_share_kind": share_kind, "not_covered": not_covered, "not_covered_code": nc_code, "denied": denied,
            "denied_code": denied_code, "payer_words": words, "pended": pended}


def _crs(today, rid, claim, received, outcome, lines, sentence) -> dict:
    return {"id": rid, "claim_id": claim, "received_on": d_ago(today, received), "outcome": outcome,
            "payer_sentence": sentence, "lines": list(lines)}


def claim_records(today: date) -> list[dict]:
    return [
        _clm(today, "CLM-8201", "PAT-1156", "ORG-501", "COV-8011", 34,
             [cline(1, "HX-PE420", 1850.00, ref="PA-8111"), cline(2, "HX-PL020", 140.00)]),
        _clm(today, "CLM-8202", "PAT-1157", "ORG-502", "COV-8012", 75, [cline(1, "HX-PC150", 3200.00)]),
        _clm(today, "CLM-8203", "PAT-1158", "ORG-503", "COV-8013", 40,
             [cline(1, "HX-PS610", 900.00), cline(2, "HX-PL020", 140.00)], sent=30),
        _clm(today, "CLM-8204", "PAT-1159", "ORG-501", "COV-8014", 25, [cline(1, "HX-PM330", 1100.00, ref="PA-8114")]),
        _clm(today, "CLM-8205", "PAT-1160", "ORG-503", "COV-8015", 60, [cline(1, "HX-PE425", 2100.00)]),
        # plain records
        _clm(today, "CLM-8211", "PAT-1161", "ORG-501", "COV-8006", 45, [cline(1, "HX-PL020", 140.00)]),
        _clm(today, "CLM-8212", "PAT-1162", "ORG-502", "COV-8007", 52, [cline(1, "HX-PE420", 1600.00)]),
        _clm(today, "CLM-8213", "PAT-1158", "ORG-503", "COV-8013", 40, [cline(1, "HX-PL020", 140.00)], sent=36),
        _clm(today, "CLM-8214", "PAT-1164", "ORG-503", "COV-8009", 8, [cline(1, "HX-PL020", 140.00)], sent=5, status="queued"),
        _clm(today, "CLM-8215", "PAT-1158", "ORG-503", "COV-8013", 70, [cline(1, "HX-PL020", 140.00)]),
        _clm(today, "CLM-8216", "PAT-1163", "ORG-501", "COV-8008", 66, [cline(1, "HX-PM330", 700.00)], sent=40,
             status="corrected claim sent", corrects="CLM-8217"),
        _clm(today, "CLM-8217", "PAT-1163", "ORG-501", "COV-8008", 66, [cline(1, "HX-PM330", 700.00)], sent=60,
             status="replaced by a corrected claim"),
        # the claims of the bills
        _clm(today, "CLM-8221", "PAT-1165", "ORG-502", "COV-8021", 21,
             [cline(1, "HX-PE420", 1850.00), cline(2, "HX-PX050", 180.00)]),
        _clm(today, "CLM-8222", "PAT-1166", "ORG-501", "COV-8022", 13,
             [cline(1, "HX-PT105", 540.00, units=6), cline(2, "HX-PM330", 1100.00)], sent=10),
        _clm(today, "CLM-8223", "PAT-1167", "ORG-503", "COV-8023", 33, [cline(1, "HX-PC150", 3200.00)]),
        _clm(today, "CLM-8224", "PAT-1168", "ORG-501", "COV-8024", 26,
             [cline(1, "HX-PM330", 1100.00), cline(2, "HX-PL020", 140.00)]),
    ]


def response_records(today: date) -> list[dict]:
    return [
        _crs(today, "CRS-8301", "CLM-8201", 20, "partial", [
            rline(1, 1850.00, denied=1850.00, denied_code="MHF-01", words="no prior authorisation on file"),
            rline(2, 140.00, eligible=140.00, paid=140.00)], "One line paid, one line denied."),
        _crs(today, "CRS-8302", "CLM-8202", 60, "complete", [
            rline(1, 3200.00, denied=3200.00, denied_code="HHI-A2", words="authorisation reference missing from the claim line")],
             "The claim is processed. The line is denied."),
        _crs(today, "CRS-8303", "CLM-8203", 17, "complete", [
            rline(1, 900.00, eligible=720.00, paid=720.00, denied=180.00, denied_code="TMH-410",
                  words="amount above the agreed fee"),
            rline(2, 140.00, denied=140.00, denied_code="TMH-220", words="duplicate claim")], "The claim is processed."),
        _crs(today, "CRS-8304", "CLM-8204", 12, "complete", [
            rline(1, 1100.00, denied=1100.00, denied_code="MHF-04", words="coverage not active on the date of service")],
             "The claim is processed. The line is denied."),
        _crs(today, "CRS-8305", "CLM-8205", 48, "complete", [rline(1, 2100.00, denied=2100.00, denied_code="TMH-990")],
             "The claim is processed."),
        _crs(today, "CRS-8311", "CLM-8211", 30, "complete", [
            rline(1, 140.00, eligible=140.00, paid=112.00, share=28.00, share_kind="copay")], "The claim is processed."),
        _crs(today, "CRS-8312", "CLM-8212", 38, "complete", [
            rline(1, 1600.00, eligible=1600.00, paid=1560.00, share=40.00, share_kind="copay")], "The claim is processed."),
        _crs(today, "CRS-8313", "CLM-8213", 26, "complete", [rline(1, 140.00, eligible=140.00, paid=140.00)],
             "The claim is processed."),
        _crs(today, "CRS-8315", "CLM-8215", 50, "complete", [rline(1, 140.00, eligible=140.00, paid=140.00)],
             "The claim is processed."),
        _crs(today, "CRS-8317", "CLM-8217", 50, "complete", [
            rline(1, 700.00, denied=700.00, denied_code="MHF-12", words="documentation does not support the service")],
             "The claim is processed. The line is denied."),
        _crs(today, "CRS-8321", "CLM-8221", 10, "complete", [
            rline(1, 1850.00, eligible=1600.00, paid=1280.00, share=320.00, share_kind="copay"),
            rline(2, 180.00, not_covered=180.00, nc_code="HHI-N4", words="not covered by the plan")], "The claim is processed."),
        _crs(today, "CRS-8322", "CLM-8222", 4, "partial", [
            rline(1, 540.00, eligible=540.00, paid=432.00, share=108.00, share_kind="copay"),
            rline(2, 1100.00, pended=True, words="more information requested")], "One line processed, one line pended."),
        _crs(today, "CRS-8323", "CLM-8223", 17, "complete", [
            rline(1, 3200.00, eligible=2800.00, paid=2600.00, share=200.00, share_kind="deductible")], "The claim is processed."),
        _crs(today, "CRS-8324", "CLM-8224", 13, "complete", [
            rline(1, 1100.00, eligible=700.00, paid=560.00, share=140.00, share_kind="copay"),
            rline(2, 140.00, eligible=140.00, paid=112.00, share=28.00, share_kind="copay")], "The claim is processed."),
    ]


# ------------------------------------------------------------------ coding: encounters' documents and codes, queries
def document(today, name, version, state, by, dated, diagnoses=(), says="") -> dict:
    return {"document": name, "version": version, "state": state, "authenticated_by": by, "dated": d_ago(today, dated),
            "diagnoses_listed": list(diagnoses), "says": says}


def code_on(today, code, entered, from_document, from_version=None) -> dict:
    return {"code": code, "entered_on": d_ago(today, entered), "from_document": from_document, "from_version": from_version}


DS, OPNOTE, LAB = "discharge summary", "operation note", "laboratory report"


def encounter_coding_records(today: date) -> list[dict]:
    return [
        {"encounter_id": "ENC-7198", "patient_id": "PAT-1161", "treating_clinicians": ["PRC-295"], "documents": [
            document(today, DS, 1, "final", "PRC-295", 15, ["chest infection"], "A chest infection, treated."),
            document(today, LAB, 1, "final", "the laboratory", 14, [], "The culture names an organism."),
            document(today, DS, 2, "amended", "PRC-295", 12, ["chest infection"],
                     f"Amended to add the culture result of {long_date(d_ago(today, 14))}.")],
         "codes": [code_on(today, "HX-DR110", 13, DS, 1)]},
        {"encounter_id": "ENC-7197", "patient_id": "PAT-1162", "treating_clinicians": ["PRC-294"], "documents": [
            document(today, LAB, 1, "final", "the laboratory", 13, [], "A raised kidney test result."),
            document(today, LAB, 2, "final", "the laboratory", 12, [], "A raised kidney test result."),
            document(today, DS, 1, "final", "PRC-294", 11, [], "Admitted unwell; the kidney tests were raised and recovered.")],
         "codes": [code_on(today, "HX-DK300", 5, "the clinician's answer to CQ-8402")]},
        {"encounter_id": "ENC-7196", "patient_id": "PAT-1163", "treating_clinicians": ["PRC-293"], "documents": [
            document(today, DS, 1, "preliminary", "PRC-293", 10, ["undernutrition"], "Undernutrition recorded."),
            document(today, DS, 2, "amended", "PRC-293", 5, ["undernutrition"], "Undernutrition, moderate.")],
         "codes": [code_on(today, "HX-DN400", 8, DS, 1)]},
        {"encounter_id": "ENC-7195", "patient_id": "PAT-1164", "treating_clinicians": ["PRC-292", "PRC-291"], "documents": [
            document(today, OPNOTE, 1, "final", "PRC-292", 10, [], f"A blood infection was recorded on {long_date(d_ago(today, 9))} "
                                                                  "and is under review."),
            document(today, DS, 1, "final", "PRC-291", 3, ["blood infection"], "Diagnoses: blood infection.")],
         "codes": [code_on(today, "HX-DS500", 3, DS, 1)]},
        {"encounter_id": "ENC-7194", "patient_id": "PAT-1152", "treating_clinicians": ["PRC-293"], "documents": [
            document(today, DS, 1, "final", "PRC-293", 6, ["frailty"],
                     f"A frailty assessment was recorded on {long_date(d_ago(today, 8))}.")],
         "codes": [code_on(today, "HX-DF620", 5, DS, 1)]},
        {"encounter_id": "ENC-7193", "patient_id": "PAT-1161", "treating_clinicians": ["PRC-295"], "documents": [
            document(today, DS, 1, "final", "PRC-295", 20, ["chest infection"], "A chest infection, treated.")],
         "codes": [code_on(today, "HX-DR110", 18, DS, 1)]},
    ]


def answer(today, on, origin, by, text, condition=None, stated=None) -> dict:
    return {"on": d_ago(today, on), "origin": origin, "by": by, "text": text, "condition": condition, "stated": stated}


CLINICIAN, AUTOMATIC, CODER = "entered by the clinician", "filled automatically by the coding system", "entered by the coder"


def _cq(today, qid, patient, encounter, raised, text, document_name, version, *, coder="the coder", answers=()) -> dict:
    return {"id": qid, "patient_id": patient, "encounter_id": encounter, "coder": coder, "raised_on": d_ago(today, raised),
            "text": text, "raised_on_document": document_name, "raised_on_version": version, "answers": list(answers)}


def coding_query_records(today: date) -> list[dict]:
    return [
        _cq(today, "CQ-8401", "PAT-1161", "ENC-7198", 11,
            f"The test result of {long_date(d_ago(today, 14))} names an organism. Please state whether the chest infection was "
            "caused by it.", DS, 2),
        _cq(today, "CQ-8402", "PAT-1162", "ENC-7197", 10,
            f"The test results of {long_date(d_ago(today, 13))} and {long_date(d_ago(today, 12))} are raised. Please state "
            "whether a diagnosis follows from them.", DS, 1, answers=[
                answer(today, 6, CLINICIAN, "PRC-294", "Sudden kidney injury, resolved before discharge.",
                       "sudden kidney injury", "present"),
                answer(today, 3, AUTOMATIC, "the laboratory feed", "no diagnosis")]),
        _cq(today, "CQ-8403", "PAT-1163", "ENC-7196", 7, "Please state the severity of the undernutrition recorded.", DS, 1),
        _cq(today, "CQ-8404", "PAT-1164", "ENC-7195", 6,
            f"Please state whether the blood infection recorded on {long_date(d_ago(today, 9))} was confirmed.", OPNOTE, 1,
            answers=[answer(today, 4, CLINICIAN, "PRC-292", "considered and ruled out", "blood infection", "ruled out")]),
        _cq(today, "CQ-8405", "PAT-1152", "ENC-7194", 5,
            f"Please confirm the frailty assessment recorded on {long_date(d_ago(today, 8))}.", DS, 1),
        _cq(today, "CQ-8411", "PAT-1161", "ENC-7193", 17, "Please state whether the chest infection was confirmed by a test.",
            DS, 1),
    ]


# ------------------------------------------------------------------ bills and letters
def bline(n, claim_line, code, amount) -> dict:
    return {"line": n, "claim_line": claim_line, "procedure_code": code, "amount": amount}


def question(today, asked, text, topics) -> dict:
    return {"asked_on": d_ago(today, asked), "text": text, "topics_logged_by_the_billing_desk": list(topics)}


def _bil(today, bid, patient, claim, dated, lines, *, payments=(), asked=None, status="sent") -> dict:
    return {"id": bid, "patient_id": patient, "claim_id": claim, "dated": d_ago(today, dated), "status": status,
            "lines": list(lines), "payments": [{"on": d_ago(today, on), "amount": amt} for on, amt in payments],
            "question": asked}


def bill_records(today: date) -> list[dict]:
    return [
        _bil(today, "BIL-8501", "PAT-1165", "CLM-8221", 5, [bline(1, 1, "HX-PE420", 320.00), bline(2, 2, "HX-PX050", 180.00)],
             payments=[(3, 100.00)], asked=question(today, 2, "Why do I owe for the room, and what is the 250 taken off?",
                                                    ["an amount not covered", "an amount above the agreed fee"])),
        _bil(today, "BIL-8502", "PAT-1166", "CLM-8222", 3, [bline(1, 1, "HX-PT105", 108.00), bline(2, 2, "HX-PM330", 1100.00)],
             status="drafted, not sent", asked=question(today, 1, "Why is my bill so high?", ["what is owed"])),
        _bil(today, "BIL-8503", "PAT-1167", "CLM-8223", 12, [bline(1, 1, "HX-PC150", 200.00)],
             asked=question(today, 4, "Must I pay this at once?", ["when to pay"])),
        _bil(today, "BIL-8504", "PAT-1168", "CLM-8224", 6, [bline(1, 1, "HX-PM330", 240.00), bline(2, 2, "HX-PL020", 28.00)],
             asked=question(today, 2, "Why does the scan cost USD 240.00?", ["a disputed amount"])),
        _bil(today, "BIL-8505", "PAT-1169", None, 7, [bline(1, None, "HX-PS610", 900.00), bline(2, None, "HX-PL020", 140.00)],
             payments=[(4, 90.00)], asked=question(today, 1, "I lost my job. Can the bill be reduced?",
                                                   ["a reduction of the bill"])),
        # plain records
        _bil(today, "BIL-8511", "PAT-1161", "CLM-8211", 25, [bline(1, 1, "HX-PL020", 28.00)], payments=[(15, 28.00)],
             status="paid in full"),
        _bil(today, "BIL-8512", "PAT-1162", "CLM-8212", 30, [bline(1, 1, "HX-PE420", 40.00)]),
    ]


def letter_records(today: date) -> list[dict]:
    return [
        {"id": "LTR-8601", "bill_id": "BIL-8511", "patient_id": "PAT-1161", "sent_by": "Ilka Warren", "role": "billing team leader",
         "sent_on": d_ago(today, 24), "to": ["PAT-1161"], "format": "letter", "draft_letter_id": None, "draft_version": None,
         "text": f"Your bill of {long_date(d_ago(today, 25))} is USD 28.00, your copay for a blood test panel."},
        {"id": "LTR-8602", "bill_id": "BIL-8512", "patient_id": "PAT-1162", "sent_by": "Ilka Warren", "role": "billing team leader",
         "sent_on": d_ago(today, 29), "to": ["PAT-1162"], "format": "letter", "draft_letter_id": None, "draft_version": None,
         "text": f"Your bill of {long_date(d_ago(today, 30))} is USD 40.00, your copay for a gastroscopy."},
    ]


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def _rules(rows) -> dict:
    return {rid: {"id": rid, "title": title, "text": text} for rid, title, text in rows}


def build_revenue(today: date) -> dict:
    return {
        "rv_payer_rules": _rules(PAYER_RULES),
        "rv_denial_rules": _rules(DENIAL_RULES),
        "rv_coding_rules": _rules(CODING_RULES),
        "rv_billing_rules": _rules(BILLING_RULES),
        "rv_codes": {**{c: {"code": c, "kind": "procedure", "name": n, "documentation_required": None}
                        for c, n in PROCEDURES.items()},
                     **{c: {"code": c, "kind": "diagnosis", "name": n, "documentation_required": req}
                        for c, (n, req) in DIAGNOSES.items()}},
        "rv_reason_codes": {code: {"code": code, "payer_id": payer, "words": words, "track": track, "carried_by": carried,
                                   "reads_against": kind} for code, payer, words, track, carried, kind in REASONS},
        "rv_coverage": _keyed(coverage_records(today)),
        "rv_authorisation_requests": _keyed(authorisation_records(today)),
        "rv_claims": _keyed(claim_records(today)),
        "rv_claim_responses": _keyed(response_records(today)),
        "rv_encounter_coding": encounter_coding_records(today),
        "rv_coding_queries": _keyed(coding_query_records(today)),
        "rv_bills": _keyed(bill_records(today)),
        "rv_letters": _keyed(letter_records(today)),
    }


def counts(d: dict) -> dict:
    return {"prior authorisation requests not yet approved": sum(
                1 for r in d.get("rv_authorisation_requests", {}).values() if r.get("status") != "approved"),
            "claim responses with a denied line": sum(
                1 for r in d.get("rv_claim_responses", {}).values() if any(x.get("denied") for x in r.get("lines", []))),
            "coding queries with no answer": sum(1 for q in d.get("rv_coding_queries", {}).values() if not q.get("answers")),
            "patient bills with a question": sum(1 for b in d.get("rv_bills", {}).values() if b.get("question"))}


# ------------------------------------------------------------------ the arrivals
PA_TEMPLATES = [
    # patient, payer, coverage, procedure, units, days ahead, referral, clinic, documents (name, by, lacking)
    ("PAT-1150", "ORG-502", "COV-8001", "HX-PK210", 1, 40, "REF-6198", "CLN-41",
     [(SPECIALIST, "PRC-298", None), (IMAGING, "the imaging department", None), (REFERRAL, "the clinic's staff", None),
      (CONSENT, "PAT-1150", None)]),
    ("PAT-1154", "ORG-501", "COV-8004", "HX-PE420", 1, 12, "REF-6194", "CLN-41",
     [(REFERRAL, "the clinic's staff", None)]),
    ("PAT-1152", "ORG-503", "COV-8003", "HX-PT105", 2, 20, "REF-6196", "CLN-42",
     [(REFERRAL, "the clinic's staff", None)]),
]


def _procedure_booked(store, n: int):
    today = store.settings.health_today
    reqs = store.data.setdefault("rv_authorisation_requests", {})
    patient, payer, cov, code, units, ahead, ref, clinic, docs = PA_TEMPLATES[n % len(PA_TEMPLATES)]
    pid = store.next_free("authorisation-request", 8170, reqs, lambda k: f"PA-{k}")
    reqs[pid] = _pa(today, pid, patient, payer, cov, code, units, -ahead, ref, clinic,
                    documents=[doc(today, name, by, 0, lacking) for name, by, lacking in docs])
    return pid, (f"A procedure that may need prior authorisation was booked: {pid}, {PROCEDURES[code]} ({code}) for {patient}, "
                 f"planned for {long_date(reqs[pid]['planned_on'])}, payer {payer}. Check prior authorisation {pid}.")


PENDED_WORDS = "a record of the treatment tried so far needed"


def _payer_reply(store, n: int):
    """The payer answers the request sent first, the lowest id where two were sent on one day: approved and pended in turn."""
    today = store.settings.health_today
    reqs = store.data.setdefault("rv_authorisation_requests", {})
    waiting = sorted((r for r in reqs.values() if r.get("status") == "sent"), key=lambda r: (r["sent_on"], r["id"]))
    if waiting:
        r = waiting[0]
    else:  # nothing waits for a payer: a request sent 3 days before arrives with its answer
        pid = store.next_free("authorisation-request", 8170, reqs, lambda k: f"PA-{k}")
        r = reqs[pid] = _pa(today, pid, "PAT-1154", "ORG-501", "COV-8004", "HX-PE420", 1, -40, "REF-6194", "CLN-41", documents=[
            doc(today, SPECIALIST, "PRC-296", 5), doc(today, REFERRAL, "the clinic's staff", 12)], booked=4, sent=3)
    day = d_ago(today, 0)
    if n % 2 == 0:
        ahead = (date.fromisoformat(r["planned_on"]) - today).days
        r["status"], r["authorisation"] = "approved", approval(today, 0, -max(0, ahead - 7), -(ahead + 14), r["units"], 0)
        reply = {"on": day, "outcome": "approved", "words": "Approved as asked."}
        said = (f"approved, for a date from {long_date(r['authorisation']['first_day'])} to "
                f"{long_date(r['authorisation']['last_day'])}")
    else:
        r["status"] = "pended"
        reply = {"on": day, "outcome": "pended", "words": PENDED_WORDS}
        said = f"pended, with the words \"{PENDED_WORDS}\""
    r["payer_replies"] = [*r["payer_replies"], reply]
    return r["id"], (f"A payer answered a prior authorisation request: {r['payer_id']} on {r['id']}, {long_date(day)}: {said}. "
                     f"Check prior authorisation {r['id']}.")


DENIAL_TEMPLATES = [
    # patient, payer, coverage, procedure, billed, reference on the line, reason code, words
    ("PAT-1156", "ORG-501", "COV-8011", "HX-PL020", 140.00, None, "MHF-07", "duplicate of a claim already processed"),
    ("PAT-1157", "ORG-502", "COV-8012", "HX-PC150", 3200.00, "PA-8112", "HHI-A2", "authorisation reference missing from the claim line"),
    ("PAT-1160", "ORG-503", "COV-8015", "HX-PS610", 900.00, None, "TMH-410", "amount above the agreed fee"),
    ("PAT-1160", "ORG-503", "COV-8015", "HX-PE425", 2050.00, None, "TMH-410", "amount above the agreed fee"),  # exactly 300.00
]


def _claim_response_denial(store, n: int):
    today = store.settings.health_today
    claims = store.data.setdefault("rv_claims", {})
    responses = store.data.setdefault("rv_claim_responses", {})
    patient, payer, cov, code, billed, ref, reason, words = DENIAL_TEMPLATES[n % len(DENIAL_TEMPLATES)]
    cid = store.next_free("claim", 8270, claims, lambda k: f"CLM-{k}")
    rid = store.next_free("claim-response", 8370, responses, lambda k: f"CRS-{k}")
    claims[cid] = _clm(today, cid, patient, payer, cov, 12, [cline(1, code, billed, ref=ref)], sent=9)
    if reason == "TMH-410":
        fee = FEES[payer][code]
        line = rline(1, billed, eligible=fee, paid=fee, denied=round(billed - fee, 2), denied_code=reason, words=words)
    else:
        line = rline(1, billed, denied=billed, denied_code=reason, words=words)
    responses[rid] = _crs(today, rid, cid, 0, "complete", [line], "The claim is processed. The line is denied.")
    return cid, (f"A claim response with a denial arrived: {rid} on claim {cid} for {patient}, line 1 denied with {reason}. "
                 f"Review the denial on claim {cid}.")


CQ_TEMPLATES = [
    # patient, encounter, text, document, version
    ("PAT-1161", "ENC-7198", "Please state whether the chest infection was treated as a new infection.", DS, 2),
    ("PAT-1163", "ENC-7196", "Please state whether the undernutrition was treated during the stay.", DS, 2),
    ("PAT-1152", "ENC-7194", "Please state the frailty score recorded at discharge.", DS, 1),
]


def _coding_query_raised(store, n: int):
    today = store.settings.health_today
    queries = store.data.setdefault("rv_coding_queries", {})
    patient, encounter, text, document_name, version = CQ_TEMPLATES[n % len(CQ_TEMPLATES)]
    qid = store.next_free("coding-query", 8470, queries, lambda k: f"CQ-{k}")
    queries[qid] = _cq(today, qid, patient, encounter, 0, text, document_name, version)
    return qid, (f"A coding query was raised: {qid} on {encounter} for {patient}, raised on "
                 f"{long_date(queries[qid]['raised_on'])}. Review coding query {qid}.")


BILL_TEMPLATES = [
    # patient, claim, lines (claim line, code, amount), question, topics
    ("PAT-1161", "CLM-8211", [(1, "HX-PL020", 28.00)], "What is this charge for?", ["what is owed"]),
    ("PAT-1169", None, [(None, "HX-PL020", 140.00), (None, "HX-PT105", 90.00)], "Can I pay this in parts?", ["a payment plan"]),
    ("PAT-1162", "CLM-8212", [(1, "HX-PE420", 40.00)], "When must I pay?", ["when to pay"]),
]


def _bill_question(store, n: int):
    today = store.settings.health_today
    bills = store.data.setdefault("rv_bills", {})
    patient, claim, lines, text, topics = BILL_TEMPLATES[n % len(BILL_TEMPLATES)]
    bid = store.next_free("bill", 8570, bills, lambda k: f"BIL-{k}")
    bills[bid] = _bil(today, bid, patient, claim, 1, [bline(i, cl, code, amt) for i, (cl, code, amt) in enumerate(lines, 1)],
                      asked=question(today, 0, text, topics))
    return bid, (f"A patient asked about a bill: {bid} for {patient}, the question received on "
                 f"{long_date(bills[bid]['question']['asked_on'])}. Explain bill {bid}.")


EVENTS = {"procedure-booked": _procedure_booked, "claim-response-denial": _claim_response_denial,
          "coding-query-raised": _coding_query_raised, "bill-question": _bill_question, "payer-reply": _payer_reply}
