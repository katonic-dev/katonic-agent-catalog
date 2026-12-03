"""Procurement, part 6: the supplier certificates CRT-8401 upward of Supplier Insurance and Certificate Check, the
certificates each supply kind needs, the supply kind of five vendors (VSK-), and the rules CE-1 to CE-5.
"""

from __future__ import annotations

from datetime import date

from .seed_procurement_receipts import on

RULES = [
    ("CE-1", "The certificates a supplier holds are set by its supply kind. Goods delivered: public liability insurance, "
             "a quality management certificate and a tax registration certificate. Services on site: public liability "
             "insurance, employer's liability insurance, a tax registration certificate and a health and safety "
             "certificate."),
    ("CE-2", "A certificate whose valid-until date is before today has expired."),
    ("CE-3", "A certificate whose valid-until date falls on or after today and on or before today plus 60 calendar days is "
             "expiring. Exactly 60 days ahead is expiring; 61 days ahead is not."),
    ("CE-4", "A kind the supplier must hold with no certificate held is missing. Where two certificates of one kind are "
             "held, the one valid until the later date is read."),
    ("CE-5", "A certificate held with no valid-until date recorded cannot be told."),
]
EXPIRING_DAYS = 60        # CE-3


SUPPLY_KINDS = {
    "goods delivered": ["public liability insurance", "quality management certificate", "tax registration certificate"],
    "services on site": ["public liability insurance", "employer's liability insurance", "tax registration certificate",
                         "health and safety certificate"],
}
VENDOR_KINDS = [("VEN-510", "goods delivered"), ("VEN-538", "goods delivered"), ("VEN-530", "services on site"),
                ("VEN-529", "services on site"), ("VEN-531", "services on site")]
# id, vendor, kind, issuer, number, issued on, valid until (None: not recorded), cover
CERTIFICATES = [
    ("CRT-8401", "VEN-510", "public liability insurance", "Harbourline Assurance", "HA-PL-77120", "2026-06-01", "2027-05-31",
     2000000.00),
    ("CRT-8402", "VEN-510", "quality management certificate", "the Meridia Quality Board", "MQB-31877", "2023-01-30",
     "2027-01-30", None),
    ("CRT-8403", "VEN-510", "tax registration certificate", "the revenue office of Meridia", "TR-510-2026", "2026-03-01",
     "2027-02-28", None),
    ("CRT-8411", "VEN-538", "public liability insurance", "Ilvane Mutual Insurance", "IMI-PL-40218", "2025-11-21",
     "2026-11-20", 1000000.00),
    ("CRT-8412", "VEN-538", "quality management certificate", "the Meridia Quality Board", "MQB-29960", "2024-09-01",
     "2027-08-31", None),
    ("CRT-8413", "VEN-538", "tax registration certificate", "the revenue office of Meridia", "TR-538-2026", "2026-04-01",
     "2027-03-31", None),
    ("CRT-8421", "VEN-530", "public liability insurance", "Harbourline Assurance", "HA-PL-80115", "2026-04-01",
     "2027-03-31", 5000000.00),
    ("CRT-8422", "VEN-530", "employer's liability insurance", "Harbourline Assurance", "HA-EL-80116", "2026-01-29",
     "2027-01-29", 10000000.00),
    ("CRT-8423", "VEN-530", "tax registration certificate", "the revenue office of Meridia", "TR-530-2026", "2026-02-01",
     "2027-01-31", None),
    ("CRT-8424", "VEN-530", "health and safety certificate", "the Meridia Safety Council", "MSC-11402", "2024-01-10",
     "2027-01-10", None),
    ("CRT-8431", "VEN-529", "public liability insurance", "Ilvane Mutual Insurance", "IMI-PL-40377", "2026-07-01",
     "2027-06-30", 2000000.00),
    ("CRT-8432", "VEN-529", "employer's liability insurance", "Ilvane Mutual Insurance", "IMI-EL-40378", "2026-07-01",
     "2027-06-30", 10000000.00),
    ("CRT-8433", "VEN-529", "tax registration certificate", "the revenue office of Meridia", "TR-529-2026", "2026-05-01",
     "2027-04-30", None),
    ("CRT-8441", "VEN-531", "public liability insurance", "Harbourline Assurance", "HA-PL-80544", "2026-02-15",
     "2027-02-14", 1000000.00),
    ("CRT-8442", "VEN-531", "employer's liability insurance", "Harbourline Assurance", "HA-EL-80545", "2026-02-15", None,
     5000000.00),
    ("CRT-8443", "VEN-531", "tax registration certificate", "the revenue office of Meridia", "TR-531-2026", "2026-07-01",
     "2027-06-30", None),
    ("CRT-8444", "VEN-531", "health and safety certificate", "the Meridia Safety Council", "MSC-12290", "2025-06-01",
     "2028-05-31", None),
    ("CRT-8445", "VEN-531", "tax registration certificate", "the revenue office of Meridia", "TR-531-2025", "2025-01-01",
     "2025-12-31", None),
]


def certificates(today: date) -> tuple[dict, dict, dict]:
    kinds = {k: {"id": k, "supply_kind": k, "required": list(v)} for k, v in SUPPLY_KINDS.items()}
    vendors = {f"VSK-{v}": {"id": f"VSK-{v}", "vendor_id": v, "supply_kind": k} for v, k in VENDOR_KINDS}
    certs = {}
    for cid, vendor, kind, issuer, number, issued, until, cover in CERTIFICATES:
        certs[cid] = {"id": cid, "vendor_id": vendor, "kind": kind, "issuer": issuer, "number": number,
                      "issued_on": on(today, issued), "valid_until": on(today, until), "cover": cover}
    return kinds, vendors, certs


def build_certificates(today: date) -> dict:
    kinds, vendor_kinds, certs = certificates(today)
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in RULES},
            "pc_certificate_requirements": kinds, "pc_vendor_supply_kinds": vendor_kinds,
            "pc_supplier_certificates": certs, "pc_certificate_checks": {}}


def counts(d: dict) -> dict:
    return {"supplier certificates held": len(d.get("pc_supplier_certificates", {}))}
