"""Seed of the CMMS for Preventive Maintenance Compliance Report: the maintenance report scopes PMR-8201 to PMR-8203, each
a set of lines (PMR-8299 is not held), and the preventive maintenance tasks PMT-8211 to PMT-8252 scheduled on the assets,
with the day each is due and the day it was completed.

The compliance rules PM-1 to PM-5 are kept here as text; the CMMS works them out in systems/cmms_pm.py. Every date is built
from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

PM_RULES = [
    ("PM-1", "The week",
     "The week reported is the seven days before the company date. The tasks counted are the preventive maintenance tasks "
     "due in that week on the assets of the scope's lines."),
    ("PM-2", "Compliance by line",
     "A task is done on time when it was completed on or before the day it was due. Compliance is the tasks done on time as "
     "a share of the tasks due, by line; 80 per cent or more is on target. A task recorded as completed with no day of "
     "completion cannot be told, and neither can its line's compliance."),
    ("PM-3", "Overdue on a critical asset",
     "Every task due before the company date and not completed, on an asset of criticality A, is listed on its own, with "
     "the days it is overdue. Overdue tasks on other assets are counted in their line's backlog."),
    ("PM-4", "The backlog",
     "Each line's backlog is the tasks due before the company date and not completed, whatever their age."),
    ("PM-5", "The proposal",
     "Any overdue task on a critical asset: overdue tasks on critical assets to reschedule. Otherwise any line below "
     "target: compliance below target. Otherwise anything that cannot be told: records missing. Otherwise on target, "
     "nothing overdue on a critical asset. The maintenance planner decides what to reschedule; the report moves no task."),
]

SCOPES = [
    ("PMR-8201", "Ostler Lane machining and assembly", "PLT-1", ["LN-11", "LN-12"]),
    ("PMR-8202", "Ostler Lane test and paint", "PLT-1", ["LN-13"]),
    ("PMR-8203", "Fenmarch Works", "PLT-2", ["LN-21", "LN-22"]),
]

# id, asset, task, interval, due (days ago; negative is ahead), completed (days ago, or None), status
TASKS = [
    ("PMT-8211", "AST-5001", "Spindle lubrication and belt check", "monthly", 7, 7, "completed"),
    ("PMT-8212", "AST-5002", "Way cover and chip conveyor check", "monthly", 6, 6, "completed"),
    ("PMT-8213", "AST-5008", "Coolant pump strainer clean", "monthly", 5, 4, "completed"),
    ("PMT-8214", "AST-5001", "Chuck jaw and drawbar check", "quarterly", 4, 4, "completed"),
    ("PMT-8215", "AST-5002", "Spindle vibration reading", "monthly", 12, None, "open"),
    ("PMT-8216", "AST-5001", "Tailstock alignment check", "quarterly", -2, None, "open"),
    ("PMT-8221", "AST-5011", "Crane hoist rope and brake inspection", "monthly", 5, 5, "completed"),
    ("PMT-8231", "AST-5003", "Pressure gauge and relief valve check", "monthly", 7, 7, "completed"),
    ("PMT-8232", "AST-5004", "Extraction fan belt check", "monthly", 3, 3, "completed"),
    ("PMT-8233", "AST-5010", "Water pump seal inspection", "monthly", 6, 6, "completed"),
    ("PMT-8234", "AST-5004", "Booth filter change", "monthly", 10, None, "open"),
    ("PMT-8241", "AST-5006", "Platen heater and hydraulic check", "monthly", 7, 7, "completed"),
    ("PMT-8242", "AST-5009", "Mixer gearbox oil check", "monthly", 4, 4, "completed"),
    ("PMT-8251", "AST-5007", "Press cylinder seal inspection", "monthly", 5, 5, "completed"),
    ("PMT-8252", "AST-5007", "Press guard interlock test", "monthly", 4, None, "completed"),
]


def build_pm(today: date) -> dict:
    return {
        "cmms_pm_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in PM_RULES},
        "cmms_pm_scopes": {i: {"id": i, "name": n, "plant_id": p, "line_ids": list(ls), "planner_id": "EMP-409"}
                           for i, n, p, ls in SCOPES},
        "cmms_pm_tasks": {i: {"id": i, "asset_id": a, "task": t, "interval": iv, "due_on": d_ago(today, due),
                              "completed_on": d_ago(today, done) if done is not None else None, "status": st}
                          for i, a, t, iv, due, done, st in TASKS},
    }
