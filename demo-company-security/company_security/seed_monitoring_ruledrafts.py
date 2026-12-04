"""Seed of the rule draft part of security monitoring: the rule draft rules SE-DD-1 to SE-DD-5, the fields of each log
source (the log schema, SESC-1 and up) and the rule requests SEDQ-9901 and up.

The threat intelligence analyst asks the detection engineer for a rule with a passage of a threat report as text. A
rule request holds that passage. Detection Rule Draft reads one request: a model picks the technique the passage
describes and the log field in which the behaviour would be seen, with the value the passage gives; the system drafts
the rule and two test cases from the pick, and names the rules already tagged with the technique.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("SE-DD-1", "Technique", "The one technique of the company's list the passage describes."),
    ("SE-DD-2", "Log field", "The one field of the log schema in which the behaviour would be seen, with the value "
     "the passage gives for it."),
    ("SE-DD-3", "Draft rule", "A rule on the field's log source that matches where the field holds the value."),
    ("SE-DD-4", "Test cases", "Two test cases for the draft: an event the rule must match and an event it must not."),
    ("SE-DD-5", "Existing rules", "Every detection rule already tagged with the technique, switched on or off."),
]

# log source: the fields of its events (name, what it holds)
SCHEMA = {
    "SELS-1": [("command_line", "the command a process was started with"),
               ("process_name", "the name of the process"),
               ("parent_process", "the process that started it"),
               ("task_name", "the name of a scheduled task that was created")],
    "SELS-2": [("account", "the account that signed in"), ("source_address", "the address the sign-in came from"),
               ("result", "whether the sign-in succeeded")],
    "SELS-3": [("sender_domain", "the domain a mail came from"),
               ("forward_to", "the address a mailbox rule forwards to"),
               ("subject", "the subject of a mail")],
    "SELS-4": [("access_key", "the cloud access key used"), ("caller_address", "the address the call came from"),
               ("action", "the action called")],
    "SELS-5": [("destination_address", "the address a connection went to"),
               ("destination_port", "the port a connection went to")],
    "SELS-6": [("file_label", "the label of a file that left the company"),
               ("destination", "where the file went")],
}

# rule request: id, asked (days ago, minute), by, the passage of the threat report
REQUESTS = [
    ("SEDQ-9901", (1, "11:00"), "EMP-3707",
     "Before moving on, the intruder creates a scheduled task named SysHealthCheck that runs a script from the "
     "temporary folder every hour, so that the foothold survives a restart."),
    ("SEDQ-9902", (1, "15:30"), "EMP-3707",
     "Once inside the mailbox, the fraudster adds a rule that forwards every message with the word invoice in its "
     "subject to an address at parcel-updates.example."),
    ("SEDQ-9903", (0, "09:20"), "EMP-3707",
     "On the application server the intruder makes the application's own service start a command shell: the shell's "
     "parent process is merrowsvc, which never starts one in normal use."),
]


def request_record(today: date, rid, asked, by, passage) -> dict:
    return {"id": rid, "asked_at": at(today, *asked), "asked_by_id": by, "engineer_id": "EMP-3706",
            "passage": passage, "status": "awaiting a draft"}


def build(today: date) -> dict:
    return {
        "mo_rule_draft_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_log_schema": {f"SESC-{s.split('-')[1]}": {"id": f"SESC-{s.split('-')[1]}", "log_source_id": s,
                                                      "fields": [{"name": n, "holds": h} for n, h in fields]}
                          for s, fields in SCHEMA.items()},
        "mo_rule_requests": {r[0]: request_record(today, *r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"rule requests": len(d.get("mo_rule_requests", {}))}


def _arrive(store, n: int):
    """A new rule request: the passage of SEDQ-9901 asked again."""
    rid = f"SEDQ-{9991 + n}"
    store.data["mo_rule_requests"][rid] = request_record(store.settings.company_today, *((rid,) + REQUESTS[0][1:]))
    return rid, f"A detection rule is asked for: {rid}. Its draft is awaited."


EVENTS = {"rule-requested": _arrive}
