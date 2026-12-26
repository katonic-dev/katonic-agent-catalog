"""Seed of the decisions part of the pipelines and data quality system: the rules of who decides in it, DT-AU-21 to
DT-AU-24.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from datetime import date

SET = "pi_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("DT-AU-21", "A schema change",
     "The data governance lead approves a schema change or sends it back. An asset that breaks with no "
     "owner on file has one named before the change is approved. (DT-SI-3)",
     "decide_schema_change", ["approve", "send back"],
     [{"as": "data governance lead", "who": "EMP-3723"}],
     None),
    ("DT-AU-22", "A change notice",
     "The person who proposed the change sends its notice. A notice goes out 7 days or more before the "
     "change takes effect, exactly 7 included. (DT-CN-4)",
     "send_change_notice", ["send"],
     [{"as": "change owner", "who": "proposed_by of pi_schema_changes of schema_change_id"}],
     7),
    ("DT-AU-23", "A proposed quality check",
     "The data owner of the table approves, changes or declines a check proposed for a column. A limit "
     "looser than the one proposed, or set where the history is unsettled, needs a reason. (DT-QR-2, DT- "
     "QR-4)",
     "decide_check_proposal", ["approve", "change", "decline"],
     [{"as": "data owner", "who": "owner_id of ca_tables of table_id"}],
     None),
    ("DT-AU-24", "Closing a quality incident",
     "The owner of the pipeline the monitor watches closes a quality incident, once the monitor's latest "
     "reading is within its limit. Where the cause is not on file, the owner gives it. (DT-QI-1, DT- "
     "QI-2)",
     "close_quality_incident", ["close"],
     [{"as": "pipeline owner", "who": "owner_id of pi_pipelines of pipeline_id of pi_monitors of monitor_id"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in RULES}}
