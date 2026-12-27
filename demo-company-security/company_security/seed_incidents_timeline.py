"""Seed of the timeline part of the security incident register: the timeline rules SE-TL-1 to SE-TL-4, the incidents
SEIN-7101 to SEIN-7108 and their case notes SENO-7401 to SENO-7432.

An incident names the hosts and the accounts it is about and a window, from a first minute to a last minute. Its
timeline is every alert and event of security monitoring on those hosts or accounts inside the window, and every case
note of the incident inside it, in time order. The other agents of the incident family read the same incidents.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("SE-TL-1", "What is in scope", "An alert or an event is in scope when its host or its account is one the incident "
     "names, and a case note when it belongs to the incident; each only when its minute falls inside the incident's "
     "window. The first and the last minute of the window are inside it."),
    ("SE-TL-2", "Time order", "Entries are listed in time order. At one minute, events come first, then alerts, then "
     "case notes, and entries of one kind follow the order of their record ids."),
    ("SE-TL-3", "The technique of each alert", "Each alert shows the technique its detection rule is tagged with, from "
     "the company's technique catalogue. An alert whose rule carries no technique is listed as an alert with no "
     "technique, for the incident lead to tag."),
    ("SE-TL-4", "Left out near the window", "Entries in scope by host, account or incident but up to 60 minutes outside "
     "the window are named as left out, so that the incident lead can widen the window."),
]
NEAR_MINUTES = 60

# incident, title, opened (days ago, minute), lead, status, severity, window from, window to, hosts, accounts
INCIDENTS = [
    ("SEIN-7101", "Mail account taken over and a forwarding rule set", (3, "08:47"), "EMP-3705", "contained", "SESV-2",
     (3, "08:12"), (3, "10:40"), ["AP-LT-04"], ["EMP-3004"]),
    ("SEIN-7102", "Password-reading tool and a share listing at the Northgate stores", (1, "02:40"), "EMP-3704", "open",
     None, (1, "01:35"), (1, "03:15"), ["NG-WS-22", "NG-FS-01"], ["svc-filecopy"]),
    ("SEIN-7103", "Path traversal attempts against the customer order portal", (12, "14:20"), "EMP-3713", "closed",
     "SESV-4", (12, "14:00"), (12, "16:45"), ["WEB-ORD-01"], []),
    ("SEIN-7104", "Cloud access key of svc-reporting used from a new address", (0, "06:20"), "EMP-3701", "open", None,
     (0, "06:05"), (0, "07:10"), [], ["svc-reporting"]),
    # the incidents set_incident_severity and close_incident are tried on
    ("SEIN-7105", "Program run from a temporary folder on FR-WS-03", (3, "19:40"), "EMP-3704", "open", None,
     (3, "19:00"), (3, "20:30"), ["FR-WS-03"], []),
    ("SEIN-7106", "Customer list sent to an outside address", (8, "09:10"), "EMP-3705", "contained", None,
     (8, "08:30"), (8, "11:00"), ["CS-WS-11"], ["EMP-3044"]),
    ("SEIN-7107", "Sign-in to the planning app with a shared password", (9, "10:05"), "EMP-3704", "contained", None,
     (9, "09:30"), (9, "12:00"), ["PLN-APP-01"], []),
    ("SEIN-7108", "Known tool found on a quality laptop", (6, "10:20"), "EMP-3704", "contained", "SESV-3",
     (6, "10:00"), (6, "12:30"), ["QA-LT-02"], []),
]

# case note, incident, days ago, minute, author, text
NOTES = [
    ("SENO-7401", "SEIN-7101", 3, "08:47", "EMP-3702", "Case opened from SEA-7204. The account's sessions from "
     "198.51.100.23 are listed in the case. The employee made no trip abroad."),
    ("SENO-7402", "SEIN-7101", 3, "09:05", "EMP-3705", "Asked IT to end the account's sessions, reset its password and "
     "remove the forwarding rule."),
    ("SENO-7403", "SEIN-7101", 3, "10:40", "EMP-3702", "The forwarding rule is removed. Fourteen mails were forwarded "
     "between 08:31 and 09:20, and their subjects are listed in the case."),
    ("SENO-7411", "SEIN-7102", 1, "02:40", "EMP-3714", "SEA-7211 to SEA-7215 are grouped into this case. NG-WS-22 is a "
     "workstation of the Northgate stores office, and svc-filecopy copies scanner files to NG-FS-01."),
    ("SENO-7412", "SEIN-7102", 1, "03:10", "EMP-3704", "Asked IT to take NG-WS-22 off the network and to disable "
     "svc-filecopy until its owner confirms its use."),
    ("SENO-7421", "SEIN-7103", 12, "14:20", "EMP-3713", "The portal answered not found to every traversal request, and "
     "no file was served. The portal runs a version with an open path traversal finding."),
    ("SENO-7422", "SEIN-7103", 12, "16:30", "EMP-3713", "Closed: no file was served, and both addresses are refused at "
     "the site firewall. The portal's owner is asked to upgrade it."),
    ("SENO-7431", "SEIN-7104", 0, "06:45", "EMP-3709", "The key of svc-reporting belongs to the hourly sales report job "
     "on RPT-SRV-02. The job's owner confirms it made no run at 06:10."),
    ("SENO-7432", "SEIN-7104", 0, "07:05", "EMP-3701", "Asked IT to replace the key of svc-reporting and to refuse "
     "192.0.2.77 at the cloud subscription."),
]


def incident_record(today: date, iid, title, opened, lead, status, severity, start, end, hosts, accounts) -> dict:
    return {"id": iid, "title": title, "opened_at": at(today, *opened), "lead_id": lead, "status": status,
            "severity_id": severity, "window_from": at(today, *start), "window_to": at(today, *end),
            "hosts_in_scope": list(hosts), "accounts_in_scope": list(accounts)}


def build(today: date) -> dict:
    return {
        "ir_timeline_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ir_incidents": {row[0]: incident_record(today, *row) for row in INCIDENTS},
        "ir_case_notes": {n: {"id": n, "incident_id": i, "at": at(today, days, clock), "author_id": a, "text": text}
                          for n, i, days, clock, a, text in NOTES},
    }


def counts(d: dict) -> dict:
    return {"incidents": len(d.get("ir_incidents", {})), "case notes": len(d.get("ir_case_notes", {}))}


def _arrive(store, n: int):
    """A new incident: an office macro started a script on a quality laptop, opened from its alert."""
    iid = f"SEIN-{7901 + n}"
    store.data["ir_incidents"][iid] = incident_record(
        store.settings.company_today, iid, "Office macro started a script on QA-LT-02", (0, "08:05"), "EMP-3713", "open",
        None, (0, "07:30"), (0, "08:00"), ["QA-LT-02"], ["EMP-3029"])
    return iid, f"An incident, {iid}, is opened for an office macro on QA-LT-02. Its timeline awaits the incident lead."


EVENTS = {"incident-opened": _arrive}
