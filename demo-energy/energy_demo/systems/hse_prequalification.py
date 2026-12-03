"""HSE, part 1: the check of a contractor's prequalification submission against the requirements PQ-1 to PQ-6 (Contractor
Prequalification Check).

For a submission the system reads each certificate's expiry against the day of the review, the safety record of each of the
last three years against the limit for a high risk service, the trade certificates the service category needs, and the
declaration. It prequalifies no contractor.
"""

from __future__ import annotations

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import long_date
from ..seed_hse import CERTIFICATES, HIGH_RISK, LTIF_LIMIT
from .shared import Check, join, measure, register_check

SILENT = "for the contractor HSE adviser, the requirements are silent"
OPEN = "for the contractor HSE adviser, items expired, missing or failed"
READY = "for the contractor HSE adviser, ready for review"
MARKS = ("met", "expired", "missing", "failed", "does not apply", "rules silent")


def in_date(what: str, expires: str | None, today: str, source: str, rule: str):
    label = what[:1].upper() + what[1:]
    if not expires:
        return measure(label, rule, "missing", f"No {what} is in the submission.", source)
    if expires >= today:
        on = " It expires on the day of the review and is in date on it." if expires == today else ""
        return measure(label, rule, "met", f"The {what} is in date on {long_date(today)}, the day of the review "
                       f"(expires {long_date(expires)}).{on}", source)
    return measure(label, rule, "expired", f"The {what} expired on {long_date(expires)}, before "
                   f"{long_date(today)}, the day of the review.", source)


def build(d: dict, s: dict, today: str) -> dict:
    sid, cat, ms = s["id"], s["service_category"], []
    ms.append(in_date("insurance certificate", s.get("insurance_expires"), today, sid, "PQ-1"))
    ms.append(in_date("HSE management system certificate", s.get("hse_certificate_expires"), today, sid, "PQ-2"))
    known = cat in CERTIFICATES
    if not known:
        ms.append(measure("Service category", "PQ-6", "rules silent", f"The service category \"{cat}\" is not one the "
                          f"requirements cover ({join(CERTIFICATES)}): its safety record limit and the trade certificates it "
                          "needs cannot be told.", sid))
    elif cat in HIGH_RISK:
        years = s["ltif_by_year"]
        over = [y for y, v in years.items() if v > LTIF_LIMIT]
        listed = "; ".join(f"{y}: {v}" for y, v in years.items())
        if over:
            ms.append(measure("Safety record", "PQ-3", "failed", f"Lost time injury frequency by year: {listed}. {join(over)} "
                              f"over the limit of {LTIF_LIMIT} for a high risk service.", sid, by_year=years))
        else:
            exact = f" A year of exactly {LTIF_LIMIT} meets it." if LTIF_LIMIT in years.values() else ""
            ms.append(measure("Safety record", "PQ-3", "met", f"Lost time injury frequency by year: {listed}, each no more than "
                              f"{LTIF_LIMIT} for a high risk service.{exact}", sid, by_year=years))
    else:
        ms.append(measure("Safety record", "PQ-3", "does not apply", f"{cat.capitalize()} is a low risk service.", sid))
    if known:
        held = {c["certificate"]: c["expires"] for c in s["certificates"]}
        for c in CERTIFICATES[cat]:
            ms.append(in_date(c, held.get(c), today, sid, "PQ-4"))
    if s.get("code_of_conduct_signed"):
        ms.append(measure("Declaration", "PQ-5", "met", "The code of conduct declaration is signed.", sid))
    else:
        ms.append(measure("Declaration", "PQ-5", "missing", "The code of conduct declaration is not signed.", sid))
    headline = (f"{sid}: {s['contractor_id']} {s['contractor']}, prequalification for {cat}, submitted "
                f"{long_date(s['submitted_on'])}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="prequalification check", op="prequalification_check", records="hs_submissions",
    path="/prequalification/{submission_id}/check", id_param="submission_id", id_example="PQ-6101",
    kind="prequalification submission", system_words="HSE system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (OPEN, ("expired", "missing", "failed"))), default=READY,
    unchanged="The submission is unchanged: the contractor is neither prequalified nor refused.", build=build,
    case_description=("each certificate's expiry against the day of the review, the safety record of each of the last three "
                      "years against the limit for a high risk service, the trade certificates the service category needs, "
                      "and the declaration"),
    who="the contractor HSE adviser", rules_words="the prequalification requirements PQ-1 to PQ-6")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/prequalification/{submission_id}", "get_submission", "Get one prequalification submission as held",
         "Read one contractor's prequalification submission as held: the contractor, the service category, the date "
         "submitted, the insurance and HSE certificate expiry dates, the lost time injury frequency by year, each trade "
         "certificate with its expiry, and whether the code of conduct declaration is signed. An id the system does not hold "
         "answers 404. It reads only.")
    def get_submission(submission_id: str = Path(..., description="The submission's id, for example PQ-6101.")):
        s = st.data["hs_submissions"].get(submission_id.strip().upper())
        if s is None:
            raise HTTPException(404, f"No prequalification submission with id {submission_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in s.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
