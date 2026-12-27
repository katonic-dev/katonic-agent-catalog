"""Seed of the fix shortlist part of exposure management: the ranking rules SE-VF-1 to SE-VF-4, the vulnerability
catalogue SEVU-4101 to SEVU-4113 with the stored known-exploited list, and the weekly scan runs SESR-5101 to SESR-5105
with their open findings SEF-5201 to SEF-5231.

A scan run is the weekly vulnerability scan of one group of assets: the assets it covered, the day it ran and the open
findings it found, each a vulnerability of the catalogue on one asset of the inventory. The catalogue gives each
vulnerability its product, the versions it affects, its severity score and the fixed version, or the workaround where
no fix is published. The known-exploited list is the stored copy of the list of vulnerabilities known to be exploited,
each entry with the day it was added. Vulnerability Fix Shortlist reads one scan run with every finding ranked.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("SE-VF-1", "Known exploited and exposed", "A finding whose vulnerability is on the known-exploited list, on an "
     "asset that faces the internet or is of critical criticality, is fixed first."),
    ("SE-VF-2", "Known exploited, or critical on an important asset", "A finding whose vulnerability is on the "
     "known-exploited list, or has a severity score of 9.0 or more on an asset of critical or high criticality, is "
     "fixed next. A score of exactly 9.0 counts as critical."),
    ("SE-VF-3", "No fix published", "A finding whose vulnerability has no fixed version published is listed for a "
     "workaround, which the vulnerability management lead decides with the asset's owner."),
    ("SE-VF-4", "The normal cycle", "Every other finding is fixed in the normal cycle of the vulnerability management "
     "standard."),
]
CRITICAL_SCORE = 9.0
LEAD = "EMP-3708"
STATUS = "awaiting the vulnerability management lead"

# vulnerability, product, title, first version affected, fixed version (None: no fix published), severity score
VULNERABILITIES = [
    ("SEVU-4101", "Corvane VPN", "Authentication bypass in the web portal", "9.0", "9.2.4", 9.8),
    ("SEVU-4102", "Tessaly web server", "Path traversal in the static file handler", "2.8.0", "2.8.7", 7.5),
    ("SEVU-4103", "Velmora database", "Privilege escalation through a stored procedure", "12.0", "12.9", 8.8),
    ("SEVU-4104", "Merrow ERP", "Cross-site scripting in the report viewer", "14.0", "14.2", 5.4),
    ("SEVU-4105", "Quillon HR suite", "Code execution through the file import", "7.0", "7.4", 9.0),
    ("SEVU-4106", "Kellan device hub", "Weak session tokens on the management page", "4.0", None, 8.1),
    ("SEVU-4107", "Corvane desktop", "Memory corruption in the document preview", "23.0", "23.4", 7.8),
    ("SEVU-4108", "Ostrel mail relay", "Information disclosure on the status page", "5.0", "5.0.3", 5.3),
    ("SEVU-4109", "Dunmere print services", "Denial of service in the print queue", "2.0", "2.3", 6.5),
    ("SEVU-4110", "Strake line controller", "Unauthenticated read of the line settings", "2.0", None, 8.6),
    ("SEVU-4111", "Corvane VPN", "Weak cipher allowed on the tunnel", "9.0", "9.3", 3.7),
    ("SEVU-4112", "Tessaly web server", "Header injection in the redirect handler", "2.8.0", "2.9.0", 8.9),
    ("SEVU-4113", "Corvane desktop", "Spoofed file names in the download prompt", "23.0", "23.6", 4.3),
]
WORKAROUNDS = {
    "SEVU-4106": "allow the management page from the IT network only",
    "SEVU-4110": "block the line settings port at the site firewall",
}

# entry of the known-exploited list, vulnerability, added days ago
KNOWN_EXPLOITED = [("SEKE-31", "SEVU-4101", 18), ("SEKE-32", "SEVU-4102", 40), ("SEKE-33", "SEVU-4107", 9)]

# finding, asset, vulnerability, first found days ago
FINDINGS = [
    ("SEF-5201", "SEAS-1", "SEVU-4101", 6), ("SEF-5202", "SEAS-2", "SEVU-4102", 13),
    ("SEF-5203", "SEAS-2", "SEVU-4112", 13), ("SEF-5204", "SEAS-6", "SEVU-4108", 27),
    ("SEF-5205", "SEAS-1", "SEVU-4111", 60),
    ("SEF-5211", "SEAS-5", "SEVU-4105", 8), ("SEF-5212", "SEAS-4", "SEVU-4103", 20),
    ("SEF-5213", "SEAS-3", "SEVU-4104", 34),
    ("SEF-5221", "SEAS-16", "SEVU-4107", 9), ("SEF-5222", "SEAS-8", "SEVU-4106", 15),
    ("SEF-5223", "SEAS-9", "SEVU-4110", 22), ("SEF-5224", "SEAS-15", "SEVU-4109", 41),
    ("SEF-5225", "SEAS-16", "SEVU-4113", 9),
    ("SEF-5231", "SEAS-12", "SEVU-4113", 5),
]

# scan run, scope, assets covered, ran days ago, open findings
SCAN_RUNS = [
    ("SESR-5101", "Internet-facing assets", ["SEAS-1", "SEAS-2", "SEAS-6", "SEAS-11"], 3,
     ["SEF-5201", "SEF-5202", "SEF-5203", "SEF-5204", "SEF-5205"]),
    ("SESR-5102", "Data centre servers", ["SEAS-3", "SEAS-4", "SEAS-5", "SEAS-7", "SEAS-14"], 3,
     ["SEF-5211", "SEF-5212", "SEF-5213"]),
    ("SESR-5103", "Site devices", ["SEAS-8", "SEAS-9", "SEAS-15", "SEAS-16"], 2,
     ["SEF-5221", "SEF-5222", "SEF-5223", "SEF-5224", "SEF-5225"]),
    ("SESR-5104", "Workstations", ["SEAS-12"], 2, ["SEF-5231"]),
    # the run the changes are tried on (scenarios/exposure-decisions.md)
    ("SESR-5105", "Finance and warehouse systems", ["SEAS-3", "SEAS-4", "SEAS-5", "SEAS-8"], 1,
     ["SEF-5211", "SEF-5212", "SEF-5213", "SEF-5222"]),
]


def vulnerability_records() -> dict:
    return {v: {"id": v, "product": product, "title": title, "first_version_affected": first,
                "fixed_version": fixed, "severity_score": score,
                **({"workaround": WORKAROUNDS[v]} if v in WORKAROUNDS else {})}
            for v, product, title, first, fixed, score in VULNERABILITIES}


def run_record(today: date, rid, scope, assets, ran, findings) -> dict:
    return {"id": rid, "scope": scope, "assets_scanned": list(assets), "ran_on": d_ago(today, ran),
            "open_findings": list(findings), "status": STATUS}


def build(today: date) -> dict:
    return {
        "ex_fix_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ex_vulnerabilities": vulnerability_records(),
        "ex_known_exploited": {k: {"id": k, "vulnerability_id": v, "added_on": d_ago(today, n)}
                               for k, v, n in KNOWN_EXPLOITED},
        "ex_findings": {f: {"id": f, "asset_id": a, "vulnerability_id": v, "first_found": d_ago(today, n),
                            "status": "open"} for f, a, v, n in FINDINGS},
        "ex_scan_runs": {row[0]: run_record(today, *row) for row in SCAN_RUNS},
    }


def counts(d: dict) -> dict:
    return {"scan runs": len(d.get("ex_scan_runs", {})), "open findings": len(d.get("ex_findings", {}))}


def _arrive(store, n: int):
    """A new scan run: the weekly scan of the workstations, with its open finding."""
    rid = f"SESR-{5901 + n}"
    store.data["ex_scan_runs"][rid] = run_record(store.settings.company_today, rid, "Workstations", ["SEAS-12"], 0,
                                                 ["SEF-5231"])
    return rid, f"A scan run, {rid}, finished for the workstations. Its fix shortlist awaits the vulnerability management lead."


EVENTS = {"scan-run": _arrive}
