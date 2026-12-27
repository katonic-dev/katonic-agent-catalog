"""Seed of the alert queue and the event log of security monitoring: the alerts SEA-7201 to SEA-7267 the detection rules
raised, and the sign-in, process and network events SEVT-7301 to SEVT-7363 the log sources recorded.

An alert is raised by one detection rule, at a minute, on a host, for an account or both. It carries the technique of
its rule, or none where the rule has no tag. An event is one line of a log source: a sign-in, a process or a network
connection, at a minute, on a host, for an account or both. The incident register's timelines read both, by the hosts and
accounts an incident names and by its window. Alerts and events of other parts keep off those hosts and accounts within
an hour of an incident's window, so that no timeline changes when a part is added.

A host is named by its device name. An account is an employee's, by the employee's id, or a service account, by its name.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

# alert, days ago, minute, detection rule, host, account, what the rule saw, status
ALERTS = [
    ("SEA-7201", 3, "08:12", "SEDR-21", "AP-LT-04", "EMP-3004",
     "A link in a mail opened payments-review.example, a newly registered domain.", "in an incident"),
    ("SEA-7202", 3, "08:20", "SEDR-13", None, "EMP-3004",
     "Sign-in from 198.51.100.23, in a country never seen for the account.", "in an incident"),
    ("SEA-7203", 3, "08:23", "SEDR-12", None, "EMP-3004",
     "Four multi-factor prompts in four minutes, the fourth approved.", "in an incident"),
    ("SEA-7204", 3, "08:31", "SEDR-20", None, "EMP-3004",
     "A new mail rule forwards each mail with invoice in its subject to an address at ledger-mail.example.",
     "in an incident"),
    ("SEA-7211", 1, "01:40", "SEDR-27", "NG-WS-22", "svc-filecopy",
     "Remote desktop from NG-WS-19 to NG-WS-22, from one workstation to another.", "in an incident"),
    ("SEA-7212", 1, "01:52", "SEDR-16", "NG-WS-22", "svc-filecopy",
     "A new scheduled task, update-check, runs a script from a temporary folder.", "in an incident"),
    ("SEA-7213", 1, "02:05", "SEDR-34", "NG-WS-22", None,
     "The antivirus found a known password-reading tool in a temporary folder and quarantined it.", "in an incident"),
    ("SEA-7214", 1, "02:06", "SEDR-24", "NG-WS-22", "svc-filecopy",
     "A process read the memory of the sign-in process.", "in an incident"),
    ("SEA-7215", 1, "02:19", "SEDR-17", "NG-FS-01", "svc-filecopy",
     "A listing of every share of NG-FS-01 was written to a temporary folder.", "in an incident"),
    ("SEA-7221", 12, "14:03", "SEDR-30", "WEB-ORD-01", None,
     "Requests from 203.0.113.45 with a path traversal pattern against the order portal.", "in an incident"),
    ("SEA-7222", 12, "15:11", "SEDR-30", "WEB-ORD-01", None,
     "Requests from 203.0.113.46 with the same path traversal pattern.", "in an incident"),
    ("SEA-7229", 12, "14:03", "SEDR-19", "LAB-WS-03", "EMP-3029",
     "An encoded script command line ran on LAB-WS-03.", "closed as expected activity"),
    ("SEA-7231", 0, "06:11", "SEDR-25", None, "svc-reporting",
     "The cloud access key of svc-reporting was used from 192.0.2.77, an address never seen for the key.",
     "in an incident"),
    ("SEA-7232", 0, "06:16", "SEDR-35", None, "svc-reporting",
     "The key of svc-reporting read 2,300 files from cloud storage in five minutes.", "in an incident"),
    ("SEA-7241", 0, "07:42", "SEDR-33", "QA-LT-02", "EMP-3029",
     "An office macro started a script on QA-LT-02.", "new"),
    ("SEA-7251", 0, "05:20", "SEDR-16", "DC-01", "EMP-3018",
     "A new scheduled task on DC-01 runs a program from a temporary folder.", "new"),
    ("SEA-7252", 1, "01:24", "SEDR-28", "BK-SRV-01", "svc-backup",
     "An archive of the whole share FIN-DATA was made on BK-SRV-01.", "new"),
    ("SEA-7253", 1, "22:10", "SEDR-18", "VS-SCAN-01", "svc-scanner",
     "VS-SCAN-01, on the office network, reached 212 addresses of the plant network.", "new"),
    ("SEA-7254", 0, "04:02", "SEDR-13", "FIN-LT-07", "EMP-3010",
     "Sign-in from Valtessa, Corvania, a country never seen for the account.", "new"),
    ("SEA-7255", 1, "10:35", "SEDR-27", "HR-LT-03", "EMP-3019",
     "Remote desktop from IT-WS-02 to HR-LT-03, from one workstation to another.", "new"),
    ("SEA-7256", 0, "06:48", "SEDR-15", "PRN-01", None,
     "The security agent service stopped on PRN-01.", "new"),
    # the alerts settle_alert is tried on, and the two alerts of the cases SEC-6205 and SEC-6206
    ("SEA-7261", 5, "01:24", "SEDR-28", "FR-BK-01", "svc-frbackup",
     "An archive of the whole share WH-DATA was made on FR-BK-01.", "new"),
    ("SEA-7262", 4, "22:15", "SEDR-27", "FR-WS-03", "EMP-3019",
     "Remote desktop from IT-WS-02 to FR-WS-03, from one workstation to another.", "new"),
    ("SEA-7263", 2, "21:15", "SEDR-27", "FR-WS-03", "EMP-3019",
     "Remote desktop from IT-WS-02 to FR-WS-03, from one workstation to another.", "new"),
    ("SEA-7264", 3, "19:20", "SEDR-16", "FR-WS-03", None,
     "A new scheduled task on FR-WS-03 runs a program from a temporary folder.", "new"),
    ("SEA-7266", 6, "16:05", "SEDR-32", "DC-01", None, "The event log of DC-01 was cleared.", "in a case"),
    ("SEA-7267", 6, "10:12", "SEDR-34", "QA-LT-02", None,
     "The antivirus found a known tool in a download folder of QA-LT-02.", "in a case"),
]

# event, days ago, minute, kind, host, account, log source, what the log holds
EVENTS_LOGGED = [
    ("SEVT-7301", 3, "08:12", "network", "AP-LT-04", "EMP-3004", "SELS-5",
     "AP-LT-04 connected to payments-review.example on the web port."),
    ("SEVT-7302", 3, "08:19", "sign-in", None, "EMP-3004", "SELS-2",
     "Sign-in from 198.51.100.23 with the right password; a multi-factor prompt was sent."),
    ("SEVT-7303", 3, "08:23", "sign-in", None, "EMP-3004", "SELS-2",
     "The fourth multi-factor prompt in four minutes was approved, and a session opened from 198.51.100.23."),
    ("SEVT-7304", 3, "09:20", "sign-in", None, "EMP-3004", "SELS-2",
     "Every session of the account was ended and its password was reset."),
    ("SEVT-7305", 3, "10:41", "sign-in", "AP-LT-04", "EMP-3004", "SELS-2",
     "Sign-in from the office network with the new password."),
    ("SEVT-7310", 1, "01:31", "sign-in", "NG-WS-19", "svc-filecopy", "SELS-2",
     "Sign-in to NG-WS-19 with the service account svc-filecopy, outside the hours of its copy job."),
    ("SEVT-7311", 1, "01:40", "sign-in", "NG-WS-22", "svc-filecopy", "SELS-2",
     "Remote desktop sign-in to NG-WS-22 with svc-filecopy, from NG-WS-19."),
    ("SEVT-7312", 1, "01:52", "process", "NG-WS-22", "svc-filecopy", "SELS-1",
     "A scheduled task, update-check, was made to run a script from a temporary folder every ten minutes."),
    ("SEVT-7313", 1, "02:18", "network", "NG-WS-22", "svc-filecopy", "SELS-5",
     "NG-WS-22 opened 41 connections to NG-FS-01 on the file-sharing port in one minute."),
    ("SEVT-7321", 12, "14:02", "network", "WEB-ORD-01", None, "SELS-5",
     "203.0.113.45 sent 380 requests to the order portal in two minutes, each with a path traversal pattern."),
    ("SEVT-7322", 12, "14:35", "network", "WEB-ORD-01", None, "SELS-5",
     "The site firewall refuses 203.0.113.45 from this minute on."),
    ("SEVT-7323", 12, "15:10", "network", "WEB-ORD-01", None, "SELS-5",
     "203.0.113.46 sent 120 requests with the same pattern."),
    ("SEVT-7324", 12, "15:40", "network", "WEB-ORD-01", None, "SELS-5",
     "The site firewall refuses 203.0.113.46 from this minute on."),
    ("SEVT-7331", 0, "06:10", "sign-in", None, "svc-reporting", "SELS-4",
     "The access key of svc-reporting was used from 192.0.2.77."),
    ("SEVT-7332", 0, "06:14", "network", None, "svc-reporting", "SELS-4",
     "From 192.0.2.77, svc-reporting listed every storage bucket of the cloud subscription."),
    ("SEVT-7333", 0, "06:30", "sign-in", "RPT-SRV-02", "svc-reporting", "SELS-4",
     "The report job on RPT-SRV-02 used the key of svc-reporting, as it does each hour."),
    ("SEVT-7341", 0, "07:41", "process", "QA-LT-02", "EMP-3029", "SELS-1",
     "A spreadsheet opened from a mail started a script interpreter."),
    ("SEVT-7351", 0, "05:18", "process", "DC-01", "EMP-3018", "SELS-1",
     "The scheduled task sync-helper was made on DC-01 to run tmp-sync.exe from a temporary folder every hour."),
    ("SEVT-7352", 0, "05:20", "process", "DC-01", "EMP-3018", "SELS-1",
     "tmp-sync.exe ran from a temporary folder and opened a connection to 203.0.113.80."),
    ("SEVT-7353", 1, "01:00", "process", "BK-SRV-01", "svc-backup", "SELS-1",
     "The nightly backup job of BK-SRV-01 started as scheduled."),
    ("SEVT-7354", 1, "01:22", "process", "BK-SRV-01", "svc-backup", "SELS-1",
     "The backup job wrote an archive of the share FIN-DATA to the backup store."),
    ("SEVT-7359", 1, "21:09", "network", "VS-SCAN-01", "svc-scanner", "SELS-5",
     "The scan calendar entry for the month was loaded on VS-SCAN-01."),
    ("SEVT-7355", 1, "21:10", "network", "VS-SCAN-01", "svc-scanner", "SELS-5",
     "The monthly vulnerability scan started from VS-SCAN-01, as the scan calendar sets."),
    ("SEVT-7356", 0, "03:58", "sign-in", "FIN-LT-07", "EMP-3010", "SELS-2",
     "Sign-in from Valtessa, Corvania, on FIN-LT-07; the travel register holds a trip by the account holder to "
     "Valtessa."),
    ("SEVT-7357", 1, "10:31", "sign-in", "HR-LT-03", "EMP-3019", "SELS-2",
     "Remote support session from IT-WS-02 to HR-LT-03 for service desk ticket SDT-5120."),
    ("SEVT-7358", 0, "06:47", "process", "PRN-01", None, "SELS-1",
     "The security agent on PRN-01 stopped, and the printer's power was off."),
    ("SEVT-7361", 5, "01:00", "process", "FR-BK-01", "svc-frbackup", "SELS-1",
     "The nightly backup job of FR-BK-01 started as scheduled."),
    ("SEVT-7362", 4, "22:10", "sign-in", "FR-WS-03", "EMP-3019", "SELS-2",
     "Remote support session from IT-WS-02 to FR-WS-03 in the service desk's planned maintenance change."),
    ("SEVT-7363", 2, "21:10", "sign-in", "FR-WS-03", "EMP-3019", "SELS-2",
     "Remote support session from IT-WS-02 to FR-WS-03 in the service desk's planned maintenance change."),
]


def build(today: date) -> dict:
    return {
        "mo_alerts": {a: {"id": a, "raised_at": at(today, n, clock), "rule_id": rule, "host": host, "account": acc,
                          "summary": summary, "status": status}
                      for a, n, clock, rule, host, acc, summary, status in ALERTS},
        "mo_events": {e: {"id": e, "at": at(today, n, clock), "kind": kind, "host": host, "account": acc,
                          "source_id": source, "summary": summary}
                      for e, n, clock, kind, host, acc, source, summary in EVENTS_LOGGED},
    }


def counts(d: dict) -> dict:
    return {"alerts": len(d.get("mo_alerts", {})), "events": len(d.get("mo_events", {}))}
