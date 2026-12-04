"""Seed of the offers part of the admissions system: the condition rules OCR-1 to OCR-4 and the conditional offers
OFC-6501 to OFC-6505, each with its conditions, the results received from the awarding body and any English test score
received.

An offer holds its conditions and what was received, as received. The system measures every condition; nothing here is
a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

ENGLISH_YEARS = 2

RULES = [
    ("OCR-1", "Overall result", "The overall result of the qualification, out of 100, is at or above the condition's "
     "minimum. A result exactly on the minimum meets it."),
    ("OCR-2", "Subject result", "The result in the subject the condition names, out of 100, is at or above the "
     "condition's minimum. A result exactly on the minimum meets it."),
    ("OCR-3", "English test", "The English test score is at or above the condition's minimum overall and in its lowest "
     "component, and the test was taken no more than 2 years before the programme starts."),
    ("OCR-4", "Results received", "A condition with no result received is still awaited. A result the awarding body has "
     "not confirmed, such as one under a remark request, cannot be judged until it is confirmed."),
]


def _offer(today, oid, applicant, programme, made_days, start_days_ahead, conditions, results, english):
    return {"id": oid, "applicant_name": applicant, "programme_id": programme, "made_on": d_ago(today, made_days),
            "programme_starts_on": d_ago(today, -start_days_ahead), "qualification": "Meridia Upper Secondary Certificate",
            "conditions": conditions, "results_received": results, "english_test_received": english,
            "status": "conditional, awaiting the admissions officer"}


def _c(cid, rule, minimum, subject=None, lowest=None):
    return {"id": cid, "rule": rule, "minimum": minimum, "subject": subject, "minimum_lowest_component": lowest}


def _res(today, overall, subjects, days, status="confirmed by the awarding body"):
    return {"overall": overall, "subjects": subjects, "received_on": d_ago(today, days), "status": status}


def _eng(today, overall, lowest, taken_days):
    return {"overall": overall, "lowest_component": lowest, "taken_on": d_ago(today, taken_days)}


def offer_records(today: date) -> list[dict]:
    return [
        _offer(today, "OFC-6501", "Elowen Sarre", "PRG-22", 120, 40,
               [_c("C1", "OCR-1", 70), _c("C2", "OCR-2", 60, "Mathematics"), _c("C3", "OCR-3", 6.5, lowest=6.0)],
               _res(today, 72, {"Mathematics": 60, "Physics": 66}, 2), _eng(today, 7.0, 6.0, 240)),
        _offer(today, "OFC-6502", "Bram Tolley", "PRG-21", 110, 40,
               [_c("C1", "OCR-1", 72), _c("C2", "OCR-2", 65, "Physics")],
               _res(today, 66, {"Mathematics": 71, "Physics": 70}, 2), None),
        _offer(today, "OFC-6503", "Isaura Penhale", "PRG-24", 100, 40,
               [_c("C1", "OCR-1", 68), _c("C2", "OCR-2", 60, "Biology"), _c("C3", "OCR-3", 7.0, lowest=6.5)],
               _res(today, 75, {"Chemistry": 69}, 2), None),
        _offer(today, "OFC-6504", "Kit Varnham", "PRG-27", 90, 40,
               [_c("C1", "OCR-1", 65), _c("C2", "OCR-3", 6.5, lowest=6.0)],
               _res(today, 70, {"Statistics": 74}, 3), _eng(today, 6.5, 5.5, 60)),
        _offer(today, "OFC-6505", "Senna Roskilly", "PRG-25", 130, 40,
               [_c("C1", "OCR-1", 70), _c("C2", "OCR-3", 6.0, lowest=5.5)],
               _res(today, 71, {"History": 77}, 2, "under a remark request, not confirmed by the awarding body"),
               _eng(today, 6.5, 6.0, 800)),
    ]


def build_offers(today: date) -> dict:
    return {"ad_condition_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "ad_conditional_offers": {o["id"]: o for o in offer_records(today)}}


def counts(d: dict) -> dict:
    return {"conditional offers awaiting the admissions officer": len(d.get("ad_conditional_offers", {}))}
