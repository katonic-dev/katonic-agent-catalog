"""Seed of the assessment part of the compliance system: the assessment rules RX-CA-1 to RX-CA-5, the compliance risks
RXCK-1 to RXCK-8, last year's ratings RXLA-1 to RXLA-6, and the assessment rounds RXCA-9801 to RXCA-9805, each for a
set of compliance risks.

Each year the compliance officer sends every risk owner the assessment form for their compliance risks, with the
evidence of the year beside last year's rating: the obligations the risk covers, the incidents logged against its
risks and the indicator readings over threshold since last year's rating, and the audit findings still open. Compliance
Risk Assessment Preparation reads one round with every risk measured. The risk owner rates; nothing here suggests a
rating.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-CA-1", "Last year's rating", "Each compliance risk's form shows last year's likelihood and impact, with the day "
     "they were given."),
    ("RX-CA-2", "Evidence since", "Beside it: the incidents logged against the risk's register risks and the indicator "
     "readings over threshold since last year's rating, and the audit findings of its areas still open."),
    ("RX-CA-3", "Nothing new", "Where nothing was logged since last year's rating, the form says so."),
    ("RX-CA-4", "First assessment", "A compliance risk with no rating last year is rated for the first time."),
    ("RX-CA-5", "No suggested rating", "The form suggests no rating. The risk owner rates the risk and the compliance "
     "officer reviews the ratings."),
]
# compliance risk, title, owner, obligation topics, register risks, audit areas
RISKS = [
    ("RXCK-1", "Machinery safety law broken at the plant", "EMP-3024", ["machinery safety", "noise"],
     ["RXR-1", "RXR-3"], []),
    ("RXCK-2", "Payment fraud controls required by law not kept", "EMP-3003", ["payments fraud"],
     ["RXR-7", "RXR-9"], ["RXA-1"]),
    ("RXCK-3", "Bribery in tendering", "EMP-3020", ["bribery"], ["RXR-13"], []),
    ("RXCK-4", "Workplace transport law broken in the warehouse", "EMP-3034", ["workplace transport"], ["RXR-4"], []),
    ("RXCK-5", "Customer terms and pricing law broken", "EMP-3012", ["credit terms", "pricing"], [], []),
    ("RXCK-6", "Employee monitoring law broken", "EMP-3017", ["employee monitoring"], [], []),
    ("RXCK-7", "Site safety law broken on customers' sites", "EMP-3046", ["work at height", "site safety"], [], []),
    ("RXCK-8", "Leavers keep access to personal data", "EMP-3018", [], ["RXR-16"], ["RXA-4"]),
]
# last year's rating, compliance risk, likelihood, impact, given (days before the company date)
LAST_YEAR = [
    ("RXLA-1", "RXCK-1", "possible", "major", 340), ("RXLA-2", "RXCK-2", "unlikely", "major", 350),
    ("RXLA-3", "RXCK-3", "rare", "severe", 345), ("RXLA-4", "RXCK-4", "possible", "moderate", 340),
    ("RXLA-5", "RXCK-7", "unlikely", "major", 330), ("RXLA-6", "RXCK-8", "unlikely", "moderate", 335),
]
# round, title, compliance risks
ROUNDS = [
    ("RXCA-9801", "The plant and the warehouse", ["RXCK-1", "RXCK-4"]),
    ("RXCA-9802", "Finance and sales", ["RXCK-2", "RXCK-5"]),
    ("RXCA-9803", "Conduct", ["RXCK-3"]),
    ("RXCA-9804", "People and technology", ["RXCK-6", "RXCK-8"]),
    ("RXCA-9805", "Every compliance risk", ["RXCK-1", "RXCK-2", "RXCK-3", "RXCK-4", "RXCK-5", "RXCK-6", "RXCK-7",
                                            "RXCK-8"]),
]
STATUS = "awaiting the risk owners"
ARRIVALS = [0, 1]


def round_record(rid, title, risks) -> dict:
    return {"id": rid, "title": title, "compliance_risk_ids": list(risks), "status": STATUS}


def build(today: date) -> dict:
    return {
        "cp_assessment_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cp_compliance_risks": {k: {"id": k, "title": t, "owner_id": o, "topics": list(tp), "risk_ids": list(rr),
                                    "area_ids": list(aa)} for k, t, o, tp, rr, aa in RISKS},
        "cp_last_ratings": {i: {"id": i, "compliance_risk_id": k, "likelihood": li, "impact": im,
                                "given_on": d_ago(today, n)} for i, k, li, im, n in LAST_YEAR},
        "cp_assessment_rounds": {r[0]: round_record(*r) for r in ROUNDS},
    }


def counts(d: dict) -> dict:
    return {"assessment rounds": len(d.get("cp_assessment_rounds", {}))}


def _arrive(store, n: int):
    """A new assessment round: one on file, opened again."""
    row = ROUNDS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXCA-{9901 + n}"
    store.data["cp_assessment_rounds"][rid] = round_record(rid, *row[1:])
    return rid, f"The compliance officer opened an assessment round for {row[1].lower()}, in {rid}. It awaits the risk owners."


EVENTS = {"assessment-round": _arrive}
