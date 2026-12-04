"""Seed of the backups part of the operations system: the backup rules IT-BK-1 to IT-BK-4, the backup sets BKS-1 to
BKS-5 with their jobs, the runs of the last five nights, the restore tests on file, and the backup reports BKR-8601 to
BKR-8605, one for each set.

A backup job backs up one production system, a configuration item, every night and belongs to a backup set. A run is
one night of a job: it ended well, failed, did not start or completed with warnings, with the note on record. A restore
test is a restore of one configuration item that was tried, with the day and whether it passed. A backup report is what
the backup tool writes each morning for one backup set: the configuration items of the set, for the night before. The
rules are ITP-16 and ITP-23.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, d_ago

RULES = [
    ("IT-BK-1", "Every night", "Every production system, a configuration item with a backup job, has a backup run every "
     "night that ends well. (ITP-16)"),
    ("IT-BK-2", "Failed or missed", "A run that failed or did not start is run again that day. (ITP-23)"),
    ("IT-BK-3", "Overdue", "A production system with no good backup for 2 nights or more is overdue, and the "
     "infrastructure lead is told. (ITP-23)"),
    ("IT-BK-4", "Restore tests", "A restore of each production system is tested every quarter: its last restore test "
     "passed, and is no more than 92 days old. (ITP-16, ITP-23)"),
]
OVERDUE_NIGHTS = 2
RESTORE_DAYS = 92
NIGHTS = 5

# backup set, name
SETS = [
    ("BKS-1", "ERP and payroll"), ("BKS-2", "Files, mail and print"), ("BKS-3", "Warehouse and field service"),
    ("BKS-4", "Directory, sign-in and devices"), ("BKS-5", "Plant floor"),
]

# job, configuration item, backup set, the clock it starts, the minutes it runs
JOBS = [
    ("BJB-1", "CI-2005", "BKS-1", "23:00", 95), ("BJB-2", "CI-2006", "BKS-1", "23:30", 140),
    ("BJB-3", "CI-2008", "BKS-1", "00:30", 50), ("BJB-4", "CI-2011", "BKS-2", "22:30", 210),
    ("BJB-5", "CI-2001", "BKS-2", "23:20", 35), ("BJB-6", "CI-2012", "BKS-2", "23:45", 20),
    ("BJB-7", "CI-2009", "BKS-3", "00:10", 85), ("BJB-8", "CI-2015", "BKS-3", "01:00", 40),
    ("BJB-9", "CI-2016", "BKS-4", "22:00", 45), ("BJB-10", "CI-2017", "BKS-4", "22:40", 25),
    ("BJB-11", "CI-2020", "BKS-4", "23:10", 30), ("BJB-12", "CI-2013", "BKS-5", "22:15", 55),
    ("BJB-13", "CI-2014", "BKS-5", "22:20", 60),
]

# a run that did not end well: job, night (0: the night that ended on the company date), result, the minutes it ran
# (None: it did not start), the note on record
TROUBLE = [
    ("BJB-4", 0, "failed", 48, "volume 2 of the backup server was full"),
    ("BJB-5", 0, "did not start", None, "the job was held when the backup server restarted at 23:05"),
    ("BJB-7", 0, "failed", 12, "the warehouse database refused the sign-in of the backup account"),
    ("BJB-7", 1, "failed", 12, "the warehouse database refused the sign-in of the backup account"),
    ("BJB-7", 2, "failed", 11, "the warehouse database refused the sign-in of the backup account"),
    ("BJB-8", 0, "did not start", None, "the job waited for the warehouse job, which did not end well"),
    ("BJB-8", 1, "failed", 20, "the storage of the field service app timed out"),
    ("BJB-12", 0, "completed with warnings", 55, "14 files were skipped as they were open"),
]

# restore test, configuration item, days ago, result, who tested, the note on record
TESTS = [
    ("RST-1", "CI-2005", 40, "passed", "EMP-3604", "restored to the ERP test server and opened"),
    ("RST-2", "CI-2006", 92, "passed", "EMP-3604", "restored to the ERP test server, and the month-end report ran"),
    ("RST-3", "CI-2008", 61, "passed", "EMP-3604", "restored to a spare server, and a payslip was opened"),
    ("RST-4", "CI-2011", 25, "passed", "EMP-3604", "one share restored to a spare volume and compared"),
    ("RST-5", "CI-2001", 70, "passed", "EMP-3603", "the gateway's rules restored to the spare gateway"),
    ("RST-6", "CI-2012", 15, "passed", "EMP-3604", "the print queues restored to a spare server"),
    ("RST-7", "CI-2009", 33, "passed", "EMP-3604", "restored to the warehouse test server, and a pick list printed"),
    ("RST-8", "CI-2015", 80, "passed", "EMP-3606", "restored to the staging account and opened"),
    ("RST-9", "CI-2016", 93, "passed", "EMP-3603", "one directory server restored in the lab"),
    ("RST-10", "CI-2020", 120, "passed", "EMP-3604", "restored to a spare server, and a device checked in"),
    ("RST-11", "CI-2020", 30, "failed", "EMP-3604", "the restored copy did not start, as its licence file was missing"),
    ("RST-12", "CI-2013", 50, "passed", "EMP-3603", "restored to the spare control server while the line was stopped"),
    ("RST-13", "CI-2014", 50, "passed", "EMP-3603", "restored to the spare control server while the line was stopped"),
]

# report, backup set
REPORTS = [("BKR-8601", "BKS-1"), ("BKR-8602", "BKS-2"), ("BKR-8603", "BKS-3"), ("BKR-8604", "BKS-4"),
           ("BKR-8605", "BKS-5")]
ARRIVAL_SETS = ["BKS-3", "BKS-2", "BKS-5"]


def runs_of(today: date, job: str, starts: str, minutes: int) -> list:
    """The runs of a job for the last nights, the newest first."""
    trouble = {(j, night): (result, ran, note) for j, night, result, ran, note in TROUBLE}
    out = []
    for night in range(NIGHTS):
        began = at(today, night + (1 if starts >= "18:00" else 0), starts)
        result, ran, note = trouble.get((job, night), ("ended well", minutes, None))
        ended = None if ran is None else (datetime.fromisoformat(began) + timedelta(minutes=ran)).isoformat(timespec="minutes")
        out.append({"night_ending": d_ago(today, night), "result": result,
                    "started_at": None if ran is None else began, "ended_at": ended, "note": note})
    return out


def report(today: date, rid: str, backup_set: str, systems: list) -> dict:
    return {"id": rid, "backup_set_id": backup_set, "night_ending": d_ago(today, 0), "written_at": at(today, 0, "06:30"),
            "systems": list(systems), "status": "awaiting the infrastructure engineer"}


def build(today: date) -> dict:
    jobs = {j: {"id": j, "configuration_item_id": ci, "backup_set_id": s, "starts": starts,
                "runs": runs_of(today, j, starts, minutes)} for j, ci, s, starts, minutes in JOBS}
    sets = {s: {"id": s, "name": name, "systems": [x["configuration_item_id"] for x in jobs.values()
                                                    if x["backup_set_id"] == s]} for s, name in SETS}
    return {
        "op_backup_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "op_backup_sets": sets,
        "op_backup_jobs": jobs,
        "op_restore_tests": {t: {"id": t, "configuration_item_id": ci, "tested_on": d_ago(today, back), "result": result,
                                 "tested_by": by, "note": note} for t, ci, back, result, by, note in TESTS},
        "op_backup_reports": {r: report(today, r, s, sets[s]["systems"]) for r, s in REPORTS},
    }


def counts(d: dict) -> dict:
    return {"backup jobs": len(d.get("op_backup_jobs", {})), "restore tests": len(d.get("op_restore_tests", {}))}


def _arrive(store, n: int):
    """A new backup report: the morning report of one backup set written again."""
    backup_set = ARRIVAL_SETS[n % len(ARRIVAL_SETS)]
    rid = f"BKR-{8901 + n}"
    systems = store.data["op_backup_sets"][backup_set]["systems"]
    store.data["op_backup_reports"][rid] = report(store.settings.company_today, rid, backup_set, systems)
    return rid, f"A backup report, {rid}, was written for {backup_set}. It awaits the infrastructure engineer."


EVENTS = {"backup-report": _arrive}
