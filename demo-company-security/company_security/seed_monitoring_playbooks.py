"""Seed of the playbook part of security monitoring: the playbooks SEPB-1 to SEPB-4, one for each type of alert, and the
cases SEC-6201 to SEC-6206 the analysts work.

A playbook names the evidence a case of its alert type must hold, each item with a code, and for some items the time
after the alert by which it must be collected, and the response steps the analyst takes. A case holds one alert, its
alert type, its analyst and the evidence collected so far, each piece with the playbook's code, where it came from and
when it was collected. Security Playbook Evidence Checklist reads one case against its playbook.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

THE_ALERT = "The endpoint alert"  # the one piece of evidence that is the alert itself: a case opened on an alert holds it
# playbook, alert type, evidence (code, what, minutes after the alert by which it is collected or None), steps
PLAYBOOKS = [
    ("SEPB-1", "suspicious sign-in", [
        ("E1", "Sign-in records of the account for the past seven days", None),
        ("E2", "Multi-factor events of the account", None),
        ("E3", "The device and address of the sign-in", None),
        ("E4", "The account holder's answer, asked through a known channel", None)],
     [("S1", "Ask the account holder, through a known channel, whether the sign-in was theirs"),
      ("S2", "If it was not, ask IT to end the account's sessions and reset its password"),
      ("S3", "Record the answer and the outcome on the case")]),
    ("SEPB-2", "phishing link clicked", [
        ("E1", "The mail as text, with its headers", None),
        ("E2", "The firewall record of the click", None),
        ("E3", "Every recipient of the same mail", None),
        ("E4", "Sign-ins of the clicking account after the click", None)],
     [("S1", "Ask the mail team to hold the other copies of the mail"),
      ("S2", "Check the clicking account's sign-ins after the click with the account holder"),
      ("S3", "Record the recipients and the outcome on the case")]),
    ("SEPB-3", "malware on a host", [
        ("E1", THE_ALERT, None),
        ("E2", "The process tree of the host around the alert", None),
        ("E3", "A memory image of the host", 240),
        ("E4", "The host's owner and its criticality", None)],
     [("S1", "Decide with the incident lead whether the host is taken off the network"),
      ("S2", "Ask the host's owner what ran on it"),
      ("S3", "Record the evidence and the decision on the case")]),
    ("SEPB-4", "data sent out", [
        ("E1", "The network record of the transfer", None),
        ("E2", "The list of files sent", None),
        ("E3", "The stored reputation of the destination", None),
        ("E4", "The business reason, asked of the sender", None)],
     [("S1", "Ask the sender for the business reason"),
      ("S2", "Ask the data protection analyst whether the files hold personal data"),
      ("S3", "Record the answer and the outcome on the case")]),
]

# case, alert, playbook, analyst, opened (days ago, minute), evidence held: (code, source, collected days ago, minute)
CASES = [
    ("SEC-6201", "SEA-7213", "SEPB-3", "EMP-3714", (1, "02:10"), [
        ("E1", "SEA-7213", 1, "02:10"), ("E2", "SEVT-7312, process tree attached to the case", 1, "02:35"),
        ("E3", "memory image of NG-WS-22 attached to the case", 1, "06:05")]),
    ("SEC-6202", "SEA-7241", "SEPB-3", "EMP-3713", (0, "07:50"), [
        ("E1", "SEA-7241", 0, "07:50"), ("E2", "SEVT-7341, process tree attached to the case", 0, "08:15"),
        ("E3", "memory image of QA-LT-02 attached to the case", 0, "11:43"),
        ("E4", "QA-LT-02, owner Arlo Fennimore (EMP-3029), criticality normal", 0, "08:20")]),
    ("SEC-6203", "SEA-7202", "SEPB-1", "EMP-3702", (3, "08:25"), [
        ("E1", "sign-in records of EMP-3004 attached to the case", 3, "08:30"), ("E2", "SEVT-7303", 3, "08:32"),
        ("E3", "SEVT-7302, address 198.51.100.23, device not known to the company", 3, "08:33"),
        ("E4", "answer of the account holder by phone: the sign-in was not theirs", 2, "14:10")]),
    ("SEC-6204", "SEA-7201", "SEPB-2", "EMP-3703", (3, "08:15"), [
        ("E1", "the mail as text attached to the case", 3, "08:40"), ("E2", "SEVT-7301", 3, "08:41")]),
    ("SEC-6205", "SEA-7266", "SEPB-3", "EMP-3702", (6, "16:20"), [
        ("E1", "SEA-7266", 6, "16:20"), ("E4", "DC-01, owner Kit Sandercock (EMP-3018), criticality critical", 6, "16:40")]),
    ("SEC-6206", "SEA-7267", "SEPB-3", "EMP-3713", (6, "10:20"), [("E1", "SEA-7267", 6, "10:20")]),
]
STATUS = "open, with the analyst"


def case_record(today: date, cid, alert, playbook, analyst, opened, held) -> dict:
    return {"id": cid, "alert_id": alert, "playbook_id": playbook, "analyst_id": analyst, "opened_at": at(today, *opened),
            "evidence": [{"code": c, "source": s, "collected_at": at(today, n, clock)} for c, s, n, clock in held],
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "mo_playbooks": {p: {"id": p, "alert_type": kind,
                             "evidence_required": [{"code": c, "what": w, "within_minutes_of_the_alert": m}
                                                   for c, w, m in evidence],
                             "response_steps": [{"code": c, "words": w} for c, w in steps]}
                         for p, kind, evidence, steps in PLAYBOOKS},
        "mo_cases": {row[0]: case_record(today, *row) for row in CASES},
    }


def counts(d: dict) -> dict:
    return {"playbooks": len(d.get("mo_playbooks", {})), "cases": len(d.get("mo_cases", {}))}


def _arrive(store, n: int):
    """A new case: opened from the office macro alert on QA-LT-02, with only the alert on it."""
    cid = f"SEC-{6901 + n}"
    store.data["mo_cases"][cid] = case_record(store.settings.company_today, cid, "SEA-7241", "SEPB-3", "EMP-3713",
                                              (0, "07:55"), [("E1", "SEA-7241", 0, "07:55")])
    return cid, f"A case, {cid}, is opened from an alert on QA-LT-02. Its evidence checklist awaits the analyst."


EVENTS = {"case-opened": _arrive}
