"""Seed of the escalation part of security monitoring: the escalation rules SE-ES-1 to SE-ES-5 and the escalations
SEES-9101 and up.

An analyst who cannot finish a case hands it to the senior analyst with a note in free text: why it is handed up, what
was tried and what is still to be answered. An escalation holds that note beside the case. Security Case Escalation
Summary reads one escalation: a model picks, from closed lists, the reason, the response step the note says was taken
and the open question, and the system lists the evidence the case holds and what its playbook still requires.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

REASONS = ("beyond the analyst's authority", "evidence cannot be collected", "more than one host or account",
           "the playbook does not cover it")
QUESTIONS = ("whether to take a host or an account out of use", "whether it is a targeted attack",
             "how far it has spread", "what data is affected")
RULES = [
    ("SE-ES-1", "Why it is escalated", "The one reason the analyst's note gives for handing the case up, from the "
     "company's reasons for escalation."),
    ("SE-ES-2", "What was tried", "The one response step of the case's playbook the note says the analyst took, or "
     "none stated."),
    ("SE-ES-3", "The open question", "The one question the note leaves for the senior analyst, or none stated."),
    ("SE-ES-4", "Evidence held", "Every piece of evidence on the case, by the playbook's code, with its source."),
    ("SE-ES-5", "Evidence missing", "Every piece of evidence the case's playbook requires that the case does not "
     "hold."),
]

# escalation: id, case, raised (days ago, minute), by, to, the analyst's note
ESCALATIONS = [
    ("SEES-9101", "SEC-6201", (1, "06:30"), "EMP-3714", "EMP-3704",
     "The call on NG-WS-22 is not mine to make: it is the stores file workstation, and taking it off the network is "
     "the incident lead's decision. I asked the incident lead whether the host comes off the network and have no "
     "answer. The password-reading tool did run, so somebody senior has to say whether the host is taken out of use."),
    ("SEES-9102", "SEC-6204", (3, "11:20"), "EMP-3703", "EMP-3704",
     "The mail team has not sent the list of recipients, so I cannot collect who else received the mail. I asked the "
     "mail team to hold the other copies of the mail. What I cannot tell is whether this was aimed at the company or "
     "is bulk mail."),
    ("SEES-9103", "SEC-6203", (2, "15:00"), "EMP-3702", "EMP-3704",
     "The account holder says the sign-in was not theirs. The same address has since signed in to two other "
     "accounts, so this is more than one account. I need a senior analyst to say how far this goes."),
]


def escalation_record(today: date, eid, case, raised, by, to, note) -> dict:
    return {"id": eid, "case_id": case, "raised_at": at(today, *raised), "raised_by_id": by, "escalated_to_id": to,
            "analyst_note": note, "status": "awaiting the senior analyst"}


def build(today: date) -> dict:
    return {
        "mo_escalation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_escalations": {e[0]: escalation_record(today, *e) for e in ESCALATIONS},
    }


def counts(d: dict) -> dict:
    return {"escalations": len(d.get("mo_escalations", {}))}


def _arrive(store, n: int):
    """A new escalation: the case SEC-6204 handed up again with the same note."""
    eid = f"SEES-{9191 + n}"
    store.data["mo_escalations"][eid] = escalation_record(store.settings.company_today,
                                                          *((eid,) + ESCALATIONS[1][1:]))
    return eid, f"A case is escalated: {eid}, on the case SEC-6204. Its summary awaits the senior analyst."


EVENTS = {"case-escalated": _arrive}
