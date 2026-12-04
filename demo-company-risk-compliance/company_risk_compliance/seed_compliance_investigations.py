"""Seed of the investigations part of the compliance system: the chronology rules RX-EI-1 to RX-EI-4, and the ethics
cases RXEC-9201 to RXEC-9205, each with its allegations, the investigator's case log and the document register.

An ethics investigator keeps a case log of what was done and when, and a register of the documents gathered, each
linked to the allegations it bears on. Before an interview plan or a report, the investigator wants a dated
chronology, a document index and the allegations with no linked document yet. Ethics Investigation Chronology reads
one case with every allegation measured. The people of a case are named only by role or by a code; it reaches no
finding about anyone.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-EI-1", "Chronology", "The log entries of an allegation in date order. An entry with no date is listed as "
     "undated, after the dated ones."),
    ("RX-EI-2", "Document index", "Every document of the register, with the day it was received and the allegations "
     "it is linked to. A document linked to no allegation is named in the index."),
    ("RX-EI-3", "No document yet", "An allegation with no linked document is listed as having no document yet. A log "
     "entry is not a document."),
    ("RX-EI-4", "No finding", "The chronology states what the log and the register hold. It reaches no finding about "
     "anyone."),
]

# case, investigator, opened (days before the company date), allegations (label, words), log entries (label, days
# before the company date or None, words, allegations), documents (label, title, received days before, allegations)
CASES = [
    ("RXEC-9201", "EMP-3015", 40,
     [("A1", "Overtime claims for shifts not worked by subject S1"),
      ("A2", "Approval of those claims without checking the rota")],
     [("L1", 38, "Speak-up report received and logged.", ["A1"]),
      ("L2", 30, "Rota and overtime claims for September requested from payroll.", ["A1", "A2"]),
      ("L3", 21, "Interview with the shift supervisor held.", ["A2"])],
     [("D1", "Overtime claims for September", 28, ["A1"]),
      ("D2", "Rota for September", 28, ["A1", "A2"]),
      ("D3", "Approval log of the payroll system", 25, ["A2"])]),
    ("RXEC-9202", "EMP-3015", 30,
     [("A1", "A supplier's invoices split to stay under an approval limit"),
      ("A2", "A gift from the supplier not declared")],
     [("L1", 29, "Report from the accounts payable team logged.", ["A1"]),
      ("L2", 20, "Invoices of the supplier for the year requested.", ["A1"]),
      ("L3", 12, "Declarations register checked; nothing found for the buyer.", ["A2"])],
     [("D1", "Invoices of the supplier for the year", 18, ["A1"]),
      ("D2", "Approval limits of the purchasing policy", 18, ["A1"])]),
    ("RXEC-9203", "EMP-3016", 25,
     [("A1", "Use of a company van for private work by subject S2")],
     [("L1", 24, "Report from the transport office logged.", ["A1"]),
      ("L2", None, "Vehicle tracking data asked for by telephone.", ["A1"]),
      ("L3", 10, "Tracking data for October received.", ["A1"])],
     [("D1", "Vehicle tracking data for October", 10, ["A1"])]),
    ("RXEC-9204", "EMP-3016", 50,
     [("A1", "A tender score changed after the bids were opened")],
     [("L1", 49, "Concern raised by a member of the tender panel logged.", ["A1"]),
      ("L2", 35, "Scoring sheets and the system audit trail requested.", ["A1"])],
     [("D1", "Scoring sheets of the tender panel", 30, ["A1"]),
      ("D2", "Audit trail of the tender system", 30, ["A1"]),
      ("D3", "Minutes of the panel's last meeting", 15, [])]),
    ("RXEC-9205", "EMP-3015", 15,
     [("A1", "Bullying of a warehouse operative by subject S3"),
      ("A2", "A complaint about it not passed on by a supervisor")],
     [("L1", 14, "Speak-up report received and logged.", ["A1", "A2"]),
      ("L2", None, "Witness named by the reporter noted.", ["A1"])],
     [("D1", "Emails between the reporter and the supervisor", 8, ["A2"])]),
]
STATUS = "awaiting the ethics investigator"
ARRIVALS = [0, 2]


def case_record(today: date, cid, investigator, opened, allegations, log, documents) -> dict:
    return {"id": cid, "investigator_id": investigator, "opened_on": d_ago(today, opened),
            "allegations": [{"label": lb, "words": w} for lb, w in allegations],
            "log": [{"label": lb, "on": d_ago(today, n) if n is not None else None, "words": w, "allegations": list(a)}
                    for lb, n, w, a in log],
            "documents": [{"label": lb, "title": t, "received_on": d_ago(today, n), "allegations": list(a)}
                          for lb, t, n, a in documents], "status": STATUS}


def build(today: date) -> dict:
    return {
        "cp_chronology_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cp_ethics_cases": {c[0]: case_record(today, *c) for c in CASES},
    }


def counts(d: dict) -> dict:
    return {"ethics cases": len(d.get("cp_ethics_cases", {}))}


def _arrive(store, n: int):
    """A case brought up for a chronology: one of the cases on file, opened again."""
    row = CASES[ARRIVALS[n % len(ARRIVALS)]]
    cid = f"RXEC-{9901 + n}"
    store.data["cp_ethics_cases"][cid] = case_record(store.settings.company_today, cid, row[1], 0, *row[3:])
    return cid, f"The ethics case {cid} was brought up for a chronology. It awaits the ethics investigator."


EVENTS = {"ethics-case": _arrive}
