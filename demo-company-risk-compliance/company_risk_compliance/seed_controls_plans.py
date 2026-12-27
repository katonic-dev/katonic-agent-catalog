"""Seed of the remediation plan part of the control testing system: the plan rules RX-IR-1 to RX-IR-5, the past
remediation plans RXPP-1 to RXPP-6 (each for a control, with its action, the evidence that showed it done, and whether
the finding stayed closed), and the plan requests RXIR-9501 to RXIR-9505, each for an open issue with the notes of how it
arose. An issue the tracker holds is named by its id. An audit finding with its management response on file has its action
agreed, so no plan is asked for its matter, under the finding's id or an issue's: RXJ-2 is the matter of the finding
RXF-7101. A past plan that held is of a matter no other record raises again.

When an issue is raised against a control, its owner writes a remediation plan. Issue Remediation Plan Draft has a
model pick the note that says why the issue arose and, from past plans for similar findings, the action and the
evidence that would show it done; the system measures each pick and checks that the past plan is for a similar
control and that its finding stayed closed. The owner sets the dates and commits; nothing here commits anyone.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-IR-1", "Cause", "The plan starts from a note of the issue that says why it arose."),
    ("RX-IR-2", "Action", "The action is taken from a past plan for the same control or a control on the same topic."),
    ("RX-IR-3", "Evidence of done", "The evidence that would show the action done is taken from a past plan for the same "
     "control or a control on the same topic."),
    ("RX-IR-4", "Held", "A past plan whose finding was raised again after it closed did not hold, and is named."),
    ("RX-IR-5", "The owner commits", "The issue's owner sets the dates and commits to the plan. The draft commits no "
     "one."),
]
# topic of each control the past plans and the requests touch
TOPICS = {"RXC-2": "payments", "RXC-12": "payroll", "RXC-14": "maintenance", "RXC-8": "licences", "RXC-7": "quality",
          "RXC-10": "pricing", "RXC-1": "payments"}
# past plan, control, finding, outcome, action words, evidence words
PAST = [
    ("RXPP-1", "RXC-2", "Urgent bank detail changes confirmed on a number from an email", "stayed closed",
     "Show the number held in the vendor master on the urgent change form, and refuse a form with any other number.",
     "Twelve weeks of call-back records, each to the number held in the vendor master."),
    ("RXPP-2", "RXC-1", "Invoices paid before the goods receipt was matched", "raised again",
     "Remind the accounts payable team by email that every invoice needs a matched receipt.",
     "The email reminder sent to the accounts payable team."),
    ("RXPP-3", "RXC-14", "Maintenance tasks of press 4 missed in two months", "stayed closed",
     "Move a missed maintenance task to the next shift, with the press stopped until it is done.",
     "The maintenance log showing each missed task done within one shift, for three months."),
    ("RXPP-4", "RXC-8", "Forklift licences at the second warehouse expired before renewal", "stayed closed",
     "Set a reminder in the HR system 60 days before each licence expires, sent to the driver and the manager.",
     "The reminder report, and every licence renewed before it expired for three months."),
    ("RXPP-5", "RXC-12", "Expense claims keyed and approved by one person", "stayed closed",
     "Remove the approval role from anyone who keys expense claims, and report monthly on anyone holding both.",
     "The role listing showing no person holds both roles, and three monthly reports."),
    ("RXPP-6", "RXC-7", "Batches dispatched before final inspection", "stayed closed",
     "Block dispatch in the warehouse system until the inspector's release is recorded.",
     "The dispatch log showing no batch released without the inspector's record."),
]
# request, raised as, control, title, owner, opened (days ago), notes (words)
REQUESTS = [
    ("RXIR-9501", None, "RXC-2", "Two call-backs made to the number given in the request", "EMP-3006", 44,
     ["The standard change form does not show the number held in the vendor master, so the clerk rang the number given in "
      "the request.", "Both suppliers confirmed the new bank details were genuine."]),
    ("RXIR-9502", "RXJ-1", "RXC-14", "Planned maintenance of press 2 not done in the month", "EMP-3030", 30,
     ["The maintenance slot of press 2 was given to a rush order, and nobody moved the task to another shift.",
      "Press 2 ran without fault through the month."]),
    ("RXIR-9503", None, "RXC-8", "Two more forklift licences past their renewal date", "EMP-3034", 25,
     ["The renewal dates were kept in a spreadsheet that nobody checked after the warehouse manager changed.",
      "Both drivers were taken off forklifts until their licences were renewed."]),
    ("RXIR-9504", None, "RXC-12", "Time sheet corrections approved by the person who keyed them", "EMP-3017", 20,
     ["In the time sheet system two people hold both the keying and the approval role since the system upgrade.",
      "No payment was found to be wrong."]),
    ("RXIR-9505", None, "RXC-10", "Price changes taking effect before approval", "EMP-3350", 10,
     ["Sales administrators can set a price change to take effect on the day it is keyed, before the approver sees it.",
      "Three customers were invoiced at the new price before it was approved."]),
]
STATUS = "awaiting the issue owner"
ARRIVALS = [0, 3]


def request_record(today: date, rid, raised, control, title, owner, opened, notes) -> dict:
    return {"id": rid, "raised_as": raised, "control_id": control, "title": title, "owner_id": owner,
            "opened_on": d_ago(today, opened), "notes": [{"label": f"N{i}", "text": t} for i, t in enumerate(notes, 1)],
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "ct_plan_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ct_past_plans": {p: {"id": p, "control_id": c, "finding": f, "outcome": o, "action": a, "evidence": e}
                          for p, c, f, o, a, e in PAST},
        "ct_plan_requests": {r[0]: request_record(today, *r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"plan requests": len(d.get("ct_plan_requests", {}))}


def _arrive(store, n: int):
    """A new plan request: one on file, asked again."""
    row = REQUESTS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXIR-{9901 + n}"
    store.data["ct_plan_requests"][rid] = request_record(store.settings.company_today, rid, *row[1:])
    return rid, f"A remediation plan was asked for: {row[3].lower()}, in {rid}. It awaits the issue owner."


EVENTS = {"plan-request": _arrive}
