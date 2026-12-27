"""Seed of the containment part of security monitoring: the containment rules SE-CT-1 to SE-CT-4, the register of
containment targets SECG-1 and up and the containment asks SECQ-9801 and up.

An analyst who wants a host taken off the network or an account disabled records a containment ask on the case. The
rules say what a request must hold before it goes to an approver: a target that is on the case's alert and has an
owner, enough evidence on the case, a justification from the alert, and the approver the target's criticality calls
for. Containment Request Preparation reads one ask with each rule checked and the request prepared.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

EVIDENCE_NEEDED = 2
APPROVERS = {"critical": "EMP-3700", "high": "EMP-3705", "normal": "EMP-3701"}
RULES = [
    ("SE-CT-1", "The target", "The target is the host or the account named on the case's alert, and it is in the "
     "register of containment targets with an owner."),
    ("SE-CT-2", "Evidence", "The case holds at least two pieces of evidence. Exactly two is enough."),
    ("SE-CT-3", "Justification", "The justification is what the detection rule saw, in the alert's words, with the "
     "rule and its technique."),
    ("SE-CT-4", "Approver", "The head of information security approves containment of a critical target, the incident "
     "response lead of a high one, and the security operations lead of any other."),
]

# target: id, name, kind, what it is, criticality, owner
TARGETS = [
    ("SECG-1", "NG-WS-22", "host", "workstation of the Northgate stores office", "normal", "EMP-3033"),
    ("SECG-2", "svc-filecopy", "account", "service account that copies scanner files to the file server", "high", None),
    ("SECG-3", "EMP-3004", "account", "account of an accounts payable officer", "high", "EMP-3003"),
    ("SECG-4", "QA-LT-02", "host", "quality laptop", "normal", "EMP-3029"),
    ("SECG-5", "DC-01", "host", "directory server", "critical", "EMP-3018"),
]

# ask: id, case, target, action, asked by, asked (days ago, minute)
ASKS = [
    ("SECQ-9801", "SEC-6201", "NG-WS-22", "isolate the host from the network", "EMP-3714", (1, "02:40")),
    ("SECQ-9802", "SEC-6201", "svc-filecopy", "disable the account", "EMP-3714", (1, "03:05")),
    ("SECQ-9803", "SEC-6204", "EMP-3004", "disable the account", "EMP-3703", (3, "08:45")),
    # the asks decide_containment_ask is tried on
    ("SECQ-9804", "SEC-6205", "DC-01", "isolate the host from the network", "EMP-3702", (6, "16:50")),
    ("SECQ-9805", "SEC-6202", "QA-LT-02", "isolate the host from the network", "EMP-3713", (0, "08:22")),
    ("SECQ-9806", "SEC-6206", "QA-LT-02", "isolate the host from the network", "EMP-3713", (6, "10:30")),
    ("SECQ-9807", "SEC-6201", "NG-WS-22", "isolate the host from the network", "EMP-3701", (1, "02:45")),
]


def ask_record(today: date, aid, case, target, action, by, asked) -> dict:
    return {"id": aid, "case_id": case, "target": target, "action": action, "asked_by": by,
            "asked_at": at(today, *asked), "status": "awaiting preparation"}


def build(today: date) -> dict:
    return {
        "mo_containment_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_containment_targets": {t: {"id": t, "name": n, "kind": k, "what": w, "criticality": c, "owner_id": o}
                                   for t, n, k, w, c, o in TARGETS},
        "mo_containment_asks": {a[0]: ask_record(today, *a) for a in ASKS},
    }


def counts(d: dict) -> dict:
    return {"containment asks": len(d.get("mo_containment_asks", {}))}


def _case_opened_on_an_alert(d: dict) -> dict | None:
    """The case opened last by a decision on an alert (settle_alert), when it has no containment ask, or None."""
    asked = {a["case_id"] for a in d["mo_containment_asks"].values()}
    opened = [(a.get("decision") or {}).get("case_id") for a in d["mo_alerts"].values()]
    cases = sorted((c for c in opened if c in d["mo_cases"]), key=lambda c: int(c.split("-")[1]))
    return d["mo_cases"][cases[-1]] if cases and cases[-1] not in asked else None


def _arrive(store, n: int):
    """A new containment ask. Where a decision on an alert opened a case that has no ask, its analyst adds the evidence
    its playbook asks for next, up to the two pieces a request needs, and asks to contain the alert's host, or its
    account where it names no host. Otherwise the analyst of SEC-6202 asks that QA-LT-02 is taken off the network."""
    aid = f"SECQ-{9891 + n}"
    d = store.data
    case = _case_opened_on_an_alert(d)
    if case:
        alert, held = d["mo_alerts"][case["alert_id"]], {e["code"] for e in case["evidence"]}
        for item in d["mo_playbooks"][case["playbook_id"]]["evidence_required"]:
            if item["code"] not in held and len(case["evidence"]) < EVIDENCE_NEEDED:
                case["evidence"].append({"code": item["code"], "collected_at": case["opened_at"],
                                         "source": f"{item['what'][0].lower()}{item['what'][1:]}, attached to the case"})
        d["mo_containment_asks"][aid] = {
            "id": aid, "case_id": case["id"], "target": alert["host"] or alert["account"],
            "action": "isolate the host from the network" if alert["host"] else "disable the account",
            "asked_by": case["analyst_id"], "asked_at": case["opened_at"], "status": "awaiting preparation"}
        return aid, f"A containment ask, {aid}, is recorded on the case {case['id']}. Its request awaits preparation."
    store.data["mo_containment_asks"][aid] = ask_record(store.settings.company_today, aid, "SEC-6202", "QA-LT-02",
                                                        "isolate the host from the network", "EMP-3713", (0, "08:25"))
    return aid, f"A containment ask, {aid}, is recorded on the case SEC-6202. Its request awaits preparation."


EVENTS = {"containment-asked": _arrive}
