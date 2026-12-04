"""Seed of the mail protection system, the base: the reply wordings.

A part adds its own records beside these, each in a module seed_mail_<part>.py, found by file name. A part never
changes a record of this file.
"""

from __future__ import annotations

from datetime import date

SET = "ml_reply_wordings"
FIELDS = ("id", "verdict", "wording")
# reply wording: id, verdict, wording
ROWS = [
    ("SERW-1", "phishing", "Thank you for reporting this email. The security team found it to be a phishing email. Do not open its links or attachments, and delete it from your inbox. If you opened a link or an attachment, tell the service desk."),
    ("SERW-2", "spam", "Thank you for reporting this email. The security team found it to be unwanted bulk mail and not a threat. You may delete it."),
    ("SERW-3", "safe", "Thank you for reporting this email. The security team found it to be a safe email from a known sender. You may act on it as normal."),
    ("SERW-4", "simulation", "Thank you for reporting this email. It was part of a phishing exercise run by the security team, and reporting it was the right thing to do."),
]


def build(today: date) -> dict:
    return {SET: {row[0]: dict(zip(FIELDS, row)) for row in ROWS}}


def counts(d: dict) -> dict:
    return {"reply wordings": len(d.get(SET, {}))}


EVENTS: dict = {}
