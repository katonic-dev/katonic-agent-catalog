"""Seed of the cloud posture part of exposure management: the ranking rules SE-CP-1 to SE-CP-5, the cloud resources
SECL-1 and up with their tags, the posture checks SECK-1 and up with their fixes, the findings SECF-9301 and up and the
posture scans SECS-9301 and up.

A posture scan lists findings: a resource that fails a check. A resource carries tags, among them its owner and the
kind of data it holds. A finding may carry an exposure path, the hops by which the resource is reached; a path counts
as exposed only where it starts at the internet. Cloud Posture Finding Triage reads one scan with each finding ranked.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("SE-CP-1", "Exposed", "A finding is exposed where its exposure path starts at the internet. A path that starts "
     "inside the company's network does not count."),
    ("SE-CP-2", "Sensitive data", "A finding is on sensitive data where its resource carries a data tag."),
    ("SE-CP-3", "Rank", "Findings are ranked: exposed with sensitive data first, then exposed, then sensitive data, "
     "then routine. Inside one rank, the check's severity decides, critical first."),
    ("SE-CP-4", "Owner", "A finding's owner is the person in its resource's owner tag. A resource with no owner tag "
     "has no owner, and the cloud platform owner is asked."),
    ("SE-CP-5", "Fix", "The fix proposed for a finding is the fix written on its check."),
]
SEVERITIES = ("critical", "high", "medium", "low")

# resource: id, name, kind, subscription, owner tag, data tag
RESOURCES = [
    ("SECL-1", "order-exports", "storage container", "production", "EMP-3039", "customer data"),
    ("SECL-2", "rpt-srv-02", "virtual machine", "production", "EMP-3018", None),
    ("SECL-3", "erp-replica", "database", "production", "EMP-3002", "financial records"),
    ("SECL-4", "web-logs", "storage container", "production", "EMP-3018", None),
    ("SECL-5", "test-uploads", "storage container", "test", None, None),
    ("SECL-6", "hr-test-01", "virtual machine", "test", "EMP-3014", "employee data"),
    ("SECL-7", "build-agent-03", "virtual machine", "test", "EMP-3018", None),
    ("SECL-8", "backup-vault", "storage container", "backup", "EMP-3135", None),
    ("SECL-9", "backup-keys", "key store", "backup", "EMP-3135", None),
]

# check: id, title, severity, fix
CHECKS = [
    ("SECK-1", "Storage container allows public read", "critical", "Turn off public read on the container, and share "
     "by signed link where a link is needed."),
    ("SECK-2", "Management port open to a wide address range", "high", "Limit the management port to the "
     "administration network."),
    ("SECK-3", "Database not encrypted at rest", "high", "Turn on encryption at rest for the database."),
    ("SECK-4", "Log retention shorter than 90 days", "low", "Set log retention to 90 days."),
    ("SECK-5", "Resource has no environment tag", "low", "Add the environment tag."),
    ("SECK-6", "Key not rotated in 365 days", "medium", "Rotate the key."),
]

# finding: id, resource, check, found (days ago), exposure path
FINDINGS = [
    ("SECF-9301", "SECL-1", "SECK-1", 2, ["the internet", "public link", "order-exports"]),
    ("SECF-9302", "SECL-2", "SECK-2", 5, ["the internet", "public address", "rpt-srv-02"]),
    ("SECF-9303", "SECL-3", "SECK-3", 9, None),
    ("SECF-9304", "SECL-4", "SECK-4", 9, None),
    ("SECF-9311", "SECL-5", "SECK-1", 1, ["the internet", "public link", "test-uploads"]),
    ("SECF-9312", "SECL-6", "SECK-2", 3, ["the office network", "private address", "hr-test-01"]),
    ("SECF-9313", "SECL-7", "SECK-5", 6, None),
    ("SECF-9321", "SECL-8", "SECK-4", 4, None),
    ("SECF-9322", "SECL-9", "SECK-6", 4, None),
]

# scan: id, subscription, run (days ago), findings
SCANS = [
    ("SECS-9301", "production", 0, ["SECF-9301", "SECF-9302", "SECF-9303", "SECF-9304"]),
    ("SECS-9302", "test", 0, ["SECF-9311", "SECF-9312", "SECF-9313"]),
    ("SECS-9303", "backup", 0, ["SECF-9321", "SECF-9322"]),
]


def scan_record(today: date, sid, subscription, days, findings) -> dict:
    return {"id": sid, "subscription": subscription, "run_on": d_ago(today, days), "finding_ids": list(findings)}


def build(today: date) -> dict:
    return {
        "ex_posture_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ex_cloud_resources": {r: {"id": r, "name": n, "kind": k, "subscription": s,
                                   "tags": {"owner": owner, "data": data}}
                               for r, n, k, s, owner, data in RESOURCES},
        "ex_posture_checks": {c: {"id": c, "title": t, "severity": s, "fix": fix} for c, t, s, fix in CHECKS},
        "ex_posture_findings": {f: {"id": f, "resource_id": r, "check_id": c, "found_on": d_ago(today, days),
                                    "exposure_path": list(path) if path else None}
                                for f, r, c, days, path in FINDINGS},
        "ex_posture_scans": {s[0]: scan_record(today, *s) for s in SCANS},
    }


def counts(d: dict) -> dict:
    return {"posture scans": len(d.get("ex_posture_scans", {})),
            "posture findings": len(d.get("ex_posture_findings", {}))}


def _arrive(store, n: int):
    """A new posture scan of the backup subscription, with the same two findings."""
    sid = f"SECS-{9391 + n}"
    store.data["ex_posture_scans"][sid] = scan_record(store.settings.company_today, sid, "backup", 0,
                                                      ["SECF-9321", "SECF-9322"])
    return sid, f"A posture scan, {sid}, of the backup subscription is in. Its findings await triage."


EVENTS = {"posture-scan": _arrive}
