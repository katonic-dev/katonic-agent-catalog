"""Seed of the indicator part of security monitoring: the sighting rules SE-IS-1 to SE-IS-4, the stored intelligence
lookups SEIL-1 and up, the connection log SECN-1 and up and the indicator lists SEIX-9601 and up.

An indicator is an address or a domain that someone reports as used in an attack. A stored lookup is what the
company's intelligence store already holds on an indicator. A sighting is an entry of the company's own logs that names
the indicator. Indicator Sighting Check reads one list with each indicator enriched from the store and checked against
the logs. Every address is from a documentation range and every domain ends in .example.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

SIGHTING_DAYS = 30
RULES = [
    ("SE-IS-1", "Enrichment", "An indicator is enriched from the stored lookup only. An indicator the store does not "
     "hold has no stored lookup."),
    ("SE-IS-2", "Sighting", "A sighting is an event of security monitoring or an entry of the connection log that "
     "names the indicator, in the last 30 days. An entry exactly 30 days before counts."),
    ("SE-IS-3", "Order", "Indicators sighted come first, then those with no stored lookup, then those not sighted."),
    ("SE-IS-4", "No contact", "No indicator is looked up outside the company, and no address or domain of a list is "
     "contacted."),
]

# stored lookup: id, indicator, kind, verdict, looked up (days ago), note
LOOKUPS = [
    ("SEIL-1", "203.0.113.45", "address", "malicious", 10, "Reported for scanning web applications for path traversal."),
    ("SEIL-2", "203.0.113.46", "address", "suspicious", 10, "Seen beside 203.0.113.45 in one report."),
    ("SEIL-3", "203.0.113.99", "address", "malicious", 25, "Reported as a command server."),
    ("SEIL-4", "files-sync.example", "domain", "malicious", 40, "Reported as a drop site for copied files."),
    ("SEIL-5", "cdn-update.example", "domain", "suspicious", 40, "Registered in the same week as files-sync.example."),
    ("SEIL-6", "invoice-view.example", "domain", "malicious", 15, "Reported in a mail fraud campaign."),
    ("SEIL-7", "198.51.100.200", "address", "suspicious", 15, "Reported as a sender of the same campaign."),
    ("SEIL-8", "pay-portal.example", "domain", "benign", 60, "A payment provider's status page."),
]

# connection log: id, days ago, minute, host, destination
CONNECTIONS = [
    ("SECN-1", 30, "11:20", "NG-WS-19", "files-sync.example"),
    ("SECN-2", 31, "16:05", "QA-LT-02", "cdn-update.example"),
    ("SECN-3", 4, "09:15", "AP-LT-04", "pay-portal.example"),
]

# indicator list: id, source, received (days ago), indicators (value, kind)
LISTS = [
    ("SEIX-9601", "bulletin of the sector sharing group on web application scanning", 1,
     [("203.0.113.45", "address"), ("203.0.113.46", "address"), ("203.0.113.99", "address"),
      ("portal-check.example", "domain")]),
    ("SEIX-9602", "bulletin of the sector sharing group on stolen cloud keys", 0,
     [("192.0.2.77", "address"), ("files-sync.example", "domain"), ("cdn-update.example", "domain")]),
    ("SEIX-9603", "bulletin of the sector sharing group on mail fraud", 2,
     [("invoice-view.example", "domain"), ("198.51.100.200", "address")]),
]


def list_record(today: date, lid, source, days, indicators) -> dict:
    return {"id": lid, "source": source, "received_on": d_ago(today, days),
            "indicators": [{"value": v, "kind": k} for v, k in indicators]}


def build(today: date) -> dict:
    return {
        "mo_indicator_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_indicator_lookups": {i: {"id": i, "indicator": v, "kind": k, "verdict": verdict,
                                     "looked_up_on": d_ago(today, days), "note": note}
                                 for i, v, k, verdict, days, note in LOOKUPS},
        "mo_connection_log": {c: {"id": c, "at": at(today, days, clock), "host": host, "destination": dest}
                              for c, days, clock, host, dest in CONNECTIONS},
        "mo_indicator_lists": {row[0]: list_record(today, *row) for row in LISTS},
    }


def counts(d: dict) -> dict:
    return {"indicator lists": len(d.get("mo_indicator_lists", {})),
            "stored lookups": len(d.get("mo_indicator_lookups", {}))}


def _arrive(store, n: int):
    """A new indicator list: a second bulletin on mail fraud with the same two indicators."""
    lid = f"SEIX-{9691 + n}"
    store.data["mo_indicator_lists"][lid] = list_record(store.settings.company_today, lid, LISTS[2][1], 0, LISTS[2][3])
    return lid, f"An indicator list, {lid}, is received. Its sighting check awaits the threat intelligence analyst."


EVENTS = {"indicator-list": _arrive}
