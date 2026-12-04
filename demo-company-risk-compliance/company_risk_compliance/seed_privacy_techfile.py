"""Seed of the technical file part of the privacy and AI governance system: the technical file rules RX-TF-1 to RX-TF-5,
the headings of Schedule 4 of the simulated Meridia Artificial Intelligence Act TF-1 to TF-8, the documents of the
technical files RXTD-1 to RXTD-24 (model cards, data sheets, test logs and the rest, each for a version of an AI
system), and the technical file checks RXTF-9201 to RXTF-9205, each for an AI system of the inventory.

An AI system the committee treats as high-risk needs a technical file under Schedule 4 of the simulated Act; its
high-risk duties apply from 2 December 2027. AI System Technical File Check reads one check with every heading
measured. The AI governance committee and the system owner decide what is written; nothing here writes the file.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-TF-1", "Each heading", "Every heading of Schedule 4 is set against the documents of the technical file."),
    ("RX-TF-2", "The current version", "A document counts only for the version of the AI system it describes. A "
     "document for an older version is out of date."),
    ("RX-TF-3", "Partial", "A heading a current document covers only in part is partial."),
    ("RX-TF-4", "The date", "The high-risk duties of the Act apply from 2 December 2027."),
    ("RX-TF-5", "No writing", "The system owner writes the technical file and the AI governance committee accepts it. "
     "The check writes nothing."),
]
HEADINGS = [
    ("TF-1", "General description and intended purpose"), ("TF-2", "Design and development"),
    ("TF-3", "Data and data governance"), ("TF-4", "Testing and validation"), ("TF-5", "Accuracy and robustness"),
    ("TF-6", "Human oversight"), ("TF-7", "Risk management"), ("TF-8", "Logging and monitoring after release"),
]
# document, AI system, title, kind, version it describes, dated (days ago), headings covered (heading: full / partial)
DOCUMENTS = [
    ("RXTD-1", "RXAI-1", "Model card of the CV screening assistant", "model card", "2.1", 60,
     {"TF-1": "full", "TF-2": "full"}),
    ("RXTD-2", "RXAI-1", "Data sheet of the applicant data", "data sheet", "2.0", 240, {"TF-3": "full"}),
    ("RXTD-3", "RXAI-1", "Test log of release 2.1", "test log", "2.1", 55, {"TF-4": "full", "TF-5": "partial"}),
    ("RXTD-4", "RXAI-1", "Log settings of the CV screening assistant", "log settings", "2.1", 50, {"TF-8": "partial"}),
    ("RXTD-5", "RXAI-3", "Model card of the press vision guard", "model card", "3.0", 120,
     {"TF-1": "full", "TF-2": "full"}),
    ("RXTD-6", "RXAI-3", "Data sheet of the press image set", "data sheet", "3.0", 130, {"TF-3": "full"}),
    ("RXTD-7", "RXAI-3", "Test log of release 3.0", "test log", "3.0", 110, {"TF-4": "full", "TF-5": "full"}),
    ("RXTD-8", "RXAI-3", "Operator override procedure", "procedure", "3.0", 100, {"TF-6": "full"}),
    ("RXTD-9", "RXAI-3", "Risk file of the press vision guard", "risk file", "3.0", 100, {"TF-7": "full"}),
    ("RXTD-10", "RXAI-3", "Monitoring plan after release", "monitoring plan", "3.0", 90, {"TF-8": "full"}),
    ("RXTD-11", "RXAI-6", "Model card of the credit limit model", "model card", "1.0", 80,
     {"TF-1": "full", "TF-2": "full"}),
    ("RXTD-12", "RXAI-6", "Data sheet of the trade customer data", "data sheet", "1.0", 95, {"TF-3": "full"}),
    ("RXTD-13", "RXAI-6", "Impact assessment of the credit limit model", "impact assessment", "1.0", 90,
     {"TF-7": "full"}),
    ("RXTD-14", "RXAI-7", "Model card of the shift allocation model", "model card", "1.2", 200,
     {"TF-1": "full", "TF-2": "full"}),
    ("RXTD-15", "RXAI-7", "Test log of release 1.3", "test log", "1.3", 40, {"TF-4": "full", "TF-5": "full"}),
    ("RXTD-16", "RXAI-7", "Supervisor override procedure", "procedure", "1.3", 40, {"TF-6": "full"}),
    ("RXTD-17", "RXAI-7", "Data sheet of the rota data", "data sheet", "1.3", 45, {"TF-3": "partial"}),
    ("RXTD-18", "RXAI-7", "Monitoring plan of the shift allocation model", "monitoring plan", "1.3", 35,
     {"TF-8": "full"}),
    ("RXTD-19", "RXAI-8", "Model card of the forklift collision warning", "model card", "2.0", 70,
     {"TF-1": "full", "TF-2": "full"}),
    ("RXTD-20", "RXAI-8", "Data sheet of the aisle sensor data", "data sheet", "2.0", 75, {"TF-3": "full"}),
    ("RXTD-21", "RXAI-8", "Test log of release 2.0", "test log", "2.0", 65, {"TF-4": "full", "TF-5": "partial"}),
    ("RXTD-22", "RXAI-8", "Driver override procedure", "procedure", "2.0", 60, {"TF-6": "full"}),
    ("RXTD-23", "RXAI-8", "Risk file of the forklift collision warning", "risk file", "2.0", 60, {"TF-7": "full"}),
    ("RXTD-24", "RXAI-8", "Monitoring plan after release", "monitoring plan", "2.0", 58, {"TF-8": "full"}),
]
# check, AI system
CHECKS = [("RXTF-9201", "RXAI-1"), ("RXTF-9202", "RXAI-3"), ("RXTF-9203", "RXAI-6"), ("RXTF-9204", "RXAI-7"),
          ("RXTF-9205", "RXAI-8")]
STATUS = "awaiting the system owner"
ARRIVALS = [0, 3]


def build(today: date) -> dict:
    return {
        "pv_techfile_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pv_techfile_headings": {h: {"id": h, "title": t} for h, t in HEADINGS},
        "pv_tech_documents": {x: {"id": x, "ai_system_id": a, "title": t, "kind": k, "version": v,
                                  "dated": d_ago(today, n), "covers": dict(c)} for x, a, t, k, v, n, c in DOCUMENTS},
        "pv_techfile_checks": {c: {"id": c, "ai_system_id": a, "status": STATUS} for c, a in CHECKS},
    }


def counts(d: dict) -> dict:
    return {"technical file checks": len(d.get("pv_techfile_checks", {}))}


def _arrive(store, n: int):
    """A new technical file check: one on file, asked again."""
    _, ai = CHECKS[ARRIVALS[n % len(ARRIVALS)]]
    cid = f"RXTF-{9901 + n}"
    store.data["pv_techfile_checks"][cid] = {"id": cid, "ai_system_id": ai, "status": STATUS}
    name = store.data["pv_ai_systems"][ai]["name"]
    return cid, f"The owner of the {name} asked for its technical file to be checked, in {cid}."


EVENTS = {"technical-file-check": _arrive}
