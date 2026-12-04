"""Seed of the data loss part of security monitoring: the data loss rules SE-DL-1 to SE-DL-4, the accepted business
reasons SEBR-1 and up, the lines of the data handling policy SEDP-1 and up and the data loss alerts SEDA-9401 and up.

The data loss tool raises an alert when a labelled file leaves the company: who sent it, the file and its label, where
it went and what kind of destination that is. The sender is asked for the business reason and answers in free text.
Data Loss Alert Triage reads one alert: a model matches the sender's words to an accepted reason and to what the sender
says the file holds, and the system matches the policy line and proposes a disposition.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

KINDS = ("approved partner", "other outside", "personal mail", "personal cloud storage")
DESCRIBED = ("customer data", "employee data", "financial data", "no sensitive data", "not said")
RULES = [
    ("SE-DL-1", "Business reason", "The reason the sender gives is matched to an accepted business reason of the data "
     "handling policy, or to none."),
    ("SE-DL-2", "What the sender says the file holds", "What the sender says the file holds is set beside its label. "
     "A file labelled confidential or restricted that the sender describes as holding no sensitive data differs from "
     "its label."),
    ("SE-DL-3", "Policy matched", "The line of the data handling policy for the file's label and the kind of "
     "destination."),
    ("SE-DL-4", "Proposed disposition", "Where the policy line never allows the transfer, a policy breach to review. "
     "Where it allows it with an accepted reason and one is matched, allowed by policy; where none is matched, or the "
     "sender's description differs from the label, the sender's manager confirms. The disposition says nothing about "
     "the sender."),
]

REASONS = [
    ("SEBR-1", "Sent to a customer or a supplier under a signed contract with the company."),
    ("SEBR-2", "Sent to the company's auditors or advisers for work they are engaged to do."),
    ("SEBR-3", "Sent to a regulator or an authority on its written request."),
    ("SEBR-4", "Sent to a member of staff's own company account on another company system."),
]

# policy line: id, label, destination kinds, what it allows, words
POLICY = [
    ("SEDP-1", "restricted", list(KINDS), "never",
     "A restricted file leaves the company only with the data protection analyst's written approval."),
    ("SEDP-2", "confidential", ["approved partner", "other outside"], "with a reason",
     "A confidential file may go to an outside party for an accepted business reason."),
    ("SEDP-3", "confidential", ["personal mail", "personal cloud storage"], "never",
     "A confidential file never goes to personal mail or personal cloud storage."),
    ("SEDP-4", "internal", ["approved partner", "other outside"], "always",
     "An internal file may go to an outside party in the course of work."),
    ("SEDP-5", "internal", ["personal mail", "personal cloud storage"], "with a reason",
     "An internal file goes to personal mail or personal cloud storage only for an accepted business reason."),
]

# alert: id, raised (days ago, minute), sender, file, label, destination, destination kind, the sender's reason
ALERTS = [
    ("SEDA-9401", (1, "10:12"), "EMP-3021", "freight-price-comparison.xlsx", "confidential",
     "tenders@harlow-freight.example", "approved partner",
     "Harlow asked for the price comparison for the freight tender. We have a signed framework contract with them "
     "and this is part of the yearly review. The sheet has our prices and theirs, nothing else."),
    ("SEDA-9402", (1, "17:48"), "EMP-3016", "staff-contact-list.xlsx", "restricted",
     "a mailbox at mailbox.example", "personal mail",
     "I wanted to finish the contact list at home. It is only names and phone numbers of staff, and I will delete "
     "the copy when I am done."),
    ("SEDA-9403", (0, "09:30"), "EMP-3041", "trade-catalogue-draft.pdf", "confidential",
     "uploads at printworks-upload.example", "other outside",
     "The file was too large for mail so I used the printer's upload page. It is only the product catalogue draft, "
     "nothing about customers or prices."),
    ("SEDA-9404", (0, "11:05"), "EMP-3011", "ledger-extract.csv", "confidential",
     "audit-team@ardmore-audit.example", "other outside",
     "The auditors asked for the ledger extract for their yearly audit, as in the engagement letter. It is the "
     "general ledger for the year, account by account."),
]


def alert_record(today: date, aid, raised, sender, name, label, dest, kind, reason) -> dict:
    return {"id": aid, "raised_at": at(today, *raised), "sender_id": sender, "file_name": name, "file_label": label,
            "destination": dest, "destination_kind": kind, "reason_given": reason,
            "status": "awaiting triage"}


def build(today: date) -> dict:
    return {
        "mo_data_loss_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_accepted_reasons": {r: {"id": r, "words": w} for r, w in REASONS},
        "mo_data_policy_lines": {p: {"id": p, "label": label, "destination_kinds": list(kinds), "allows": allows,
                                     "words": w} for p, label, kinds, allows, w in POLICY},
        "mo_data_loss_alerts": {a[0]: alert_record(today, *a) for a in ALERTS},
    }


def counts(d: dict) -> dict:
    return {"data loss alerts": len(d.get("mo_data_loss_alerts", {}))}


def _arrive(store, n: int):
    """A new data loss alert: the ledger extract of SEDA-9404 sent again to the auditors."""
    aid = f"SEDA-{9491 + n}"
    store.data["mo_data_loss_alerts"][aid] = alert_record(store.settings.company_today, *((aid,) + ALERTS[3][1:]))
    return aid, f"The data loss tool raises an alert, {aid}. It awaits triage."


EVENTS = {"data-loss-alert": _arrive}
