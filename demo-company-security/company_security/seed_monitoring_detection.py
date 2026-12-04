"""Seed of the detection part of security monitoring: the company's catalogue of attack techniques SETQ-101 to SETQ-122
and the inventory of detection rules SEDR-11 to SEDR-35.

The technique catalogue is the security team's own list of the ways an attacker works, each with a plain name and the
stage of an attack it belongs to. A detection rule watches one log source and, when it fires, raises an alert tagged
with the technique the rule was written for; a rule with no tag raises alerts with none. Each rule has its owner, the
day it was last tested, and whether it is switched on. Several agents read these records: the incident timeline for
the technique on each alert, the noisy rule report, the coverage map and the rule draft.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# technique, name, stage of an attack
TECHNIQUES = [
    ("SETQ-101", "Phishing with a link", "getting in"),
    ("SETQ-102", "Phishing with an attachment", "getting in"),
    ("SETQ-103", "Sign-in with stolen credentials", "getting in"),
    ("SETQ-104", "Repeated sign-in attempts across accounts", "getting in"),
    ("SETQ-105", "Repeated multi-factor prompts until one is approved", "getting in"),
    ("SETQ-106", "Exploit of an internet-facing application", "getting in"),
    ("SETQ-107", "Command shell started by a service", "running code"),
    ("SETQ-108", "Encoded script commands", "running code"),
    ("SETQ-109", "New scheduled task to stay on a host", "staying in"),
    ("SETQ-110", "New local administrator account", "staying in"),
    ("SETQ-111", "Passwords read from memory", "taking credentials"),
    ("SETQ-112", "Remote desktop from one workstation to another", "moving between hosts"),
    ("SETQ-113", "Reaching a host on another network zone", "moving between hosts"),
    ("SETQ-114", "Listing accounts and groups", "looking around"),
    ("SETQ-115", "Data gathered into an archive", "taking data"),
    ("SETQ-116", "Data sent out over an open connection", "taking data"),
    ("SETQ-117", "Files encrypted for ransom", "doing damage"),
    ("SETQ-118", "Mail forwarded to an outside address", "taking data"),
    ("SETQ-119", "Cloud access key used from a new address", "getting in"),
    ("SETQ-120", "Security tools switched off", "hiding"),
    ("SETQ-121", "Listing the file shares of a server", "looking around"),
    ("SETQ-122", "Logs cleared on a host", "hiding"),
]

# rule, name, technique (None: no tag), log source, owner, switched on, last tested days ago (None: never)
RULES = [
    ("SEDR-11", "Repeated sign-in failures across accounts", "SETQ-104", "SELS-2", "EMP-3706", True, 40),
    ("SEDR-12", "Multi-factor prompts repeated, then approved", "SETQ-105", "SELS-2", "EMP-3706", True, 40),
    ("SEDR-13", "Sign-in from a country never seen for the account", "SETQ-103", "SELS-2", "EMP-3706", True, 75),
    ("SEDR-14", "Large transfer from a file server to a remote session", "SETQ-116", "SELS-5", "EMP-3706", True, 110),
    ("SEDR-15", "Security tool service stopped", "SETQ-120", "SELS-1", "EMP-3706", True, 30),
    ("SEDR-16", "New scheduled task runs a script from a temporary folder", None, "SELS-1", "EMP-3706", True, 30),
    ("SEDR-17", "Share listing written to a temporary folder", "SETQ-121", "SELS-1", "EMP-3706", True, 30),
    ("SEDR-18", "Office network host reached the plant network", "SETQ-113", "SELS-5", "EMP-3706", True, 140),
    ("SEDR-19", "Encoded script command line", "SETQ-108", "SELS-1", "EMP-3706", True, 60),
    ("SEDR-20", "Mail forwarding rule to an outside address", "SETQ-118", "SELS-3", "EMP-3706", True, 90),
    ("SEDR-21", "Link to a newly registered domain clicked", "SETQ-101", "SELS-3", "EMP-3706", True, 50),
    ("SEDR-22", "Attachment with a macro opened", "SETQ-102", "SELS-1", "EMP-3706", True, 50),
    ("SEDR-23", "New local administrator account", "SETQ-110", "SELS-1", "EMP-3706", True, 200),
    ("SEDR-24", "Memory of the sign-in process read", "SETQ-111", "SELS-1", "EMP-3706", True, 20),
    ("SEDR-25", "Cloud access key used from a new address", "SETQ-119", "SELS-4", "EMP-3706", True, 35),
    ("SEDR-26", "Many files renamed in a short time", "SETQ-117", "SELS-1", "EMP-3706", True, 25),
    ("SEDR-27", "Remote desktop between workstations", "SETQ-112", "SELS-5", "EMP-3706", True, 160),
    ("SEDR-28", "Archive made of a whole share", "SETQ-115", "SELS-1", "EMP-3706", True, 45),
    ("SEDR-29", "Upload to a personal cloud storage site", "SETQ-116", "SELS-6", "EMP-3712", True, 70),
    ("SEDR-30", "Exploit pattern against the order portal", "SETQ-106", "SELS-5", "EMP-3706", True, 15),
    ("SEDR-31", "Command shell started by the ERP service", "SETQ-107", "SELS-1", "EMP-3706", False, 400),
    ("SEDR-32", "Event log cleared on a server", "SETQ-122", "SELS-1", "EMP-3706", True, None),
    ("SEDR-33", "Office macro starts a script", "SETQ-108", "SELS-1", "EMP-3706", True, 55),
    ("SEDR-34", "Antivirus found a known tool", None, "SELS-1", "EMP-3706", True, 30),
    ("SEDR-35", "Many files read from cloud storage by one key", None, "SELS-4", "EMP-3706", True, 12),
]


def build(today: date) -> dict:
    return {
        "mo_techniques": {t: {"id": t, "name": name, "stage": stage} for t, name, stage in TECHNIQUES},
        "mo_detections": {r: {"id": r, "name": name, "technique_id": tech, "log_source_id": src,
                              "owner_id": owner, "switched_on": on,
                              "last_tested_on": d_ago(today, tested) if tested is not None else None}
                          for r, name, tech, src, owner, on, tested in RULES},
    }


def counts(d: dict) -> dict:
    return {"detection rules": len(d.get("mo_detections", {})), "techniques": len(d.get("mo_techniques", {}))}
