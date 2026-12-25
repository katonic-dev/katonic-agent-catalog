"""Seed of the QMS: the records of the company's quality management system. Each agent that works on QMS records adds
its record sets here, from a seed module of its own listed in PARTS, and its arrivals in EVENTS."""

from __future__ import annotations

from datetime import date

from .seed_qms_approvals import approval_submitted, build_approvals
from .seed_qms_declarations import build_declarations
from .seed_qms_decisions import EVENTS as DECISION_EVENTS, build_decisions
from .seed_qms_first_article import build_first_article, first_article_submitted
from .seed_qms_gauges import build_gauges, calibration_failed
from .seed_qms_inspection import build_inspection, inspection_lot_created
from .seed_qms_ncr import build_ncr, non_conformance_raised
from .seed_qms_notices import build_notices, supplier_non_conformance_raised
from .seed_qms_patterns import build_patterns
from .seed_qms_procedures import build_procedures
from .seed_qms_scar import build_scar
from .seed_qms_trends import build_trends
from .seed_qms_warranty import build_warranty, warranty_claim_received

PARTS: list = [build_ncr, build_scar, build_warranty, build_procedures, build_gauges, build_inspection, build_patterns,
               build_approvals, build_notices, build_first_article, build_trends,
               build_declarations, build_decisions]
EVENTS: dict = {"non-conformance-raised": non_conformance_raised, "warranty-claim-received": warranty_claim_received,
                "gauge-calibration-failed": calibration_failed, "inspection-lot-created": inspection_lot_created,
                "part-approval-submitted": approval_submitted,
                "supplier-non-conformance-raised": supplier_non_conformance_raised,
                "first-article-submitted": first_article_submitted,
                **DECISION_EVENTS}


def build_qms(today: date) -> dict:
    data: dict = {}
    for part in PARTS:
        for name, records in part(today).items():
            data.setdefault(name, {}).update(records)
    return data


def counts(d: dict) -> dict:
    return {"non-conformance reports open": sum(1 for x in d.get("qms_ncrs", {}).values() if x["status"] == "open"),
            "supplier corrective action requests open": sum(1 for x in d.get("qms_scars", {}).values() if x["status"] == "open"),
            "warranty claims open": sum(1 for x in d.get("qms_warranty_claims", {}).values() if x["status"] == "open")}
