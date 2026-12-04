"""Seed of the briefing part of security monitoring: the briefing rules SE-TB-1 to SE-TB-4 and the weekly briefings
SEBF-9801 and up, each with the three intelligence reports SEIR-301 and up stored for its week.

The threat intelligence analyst stores the reports that arrive in a week, each as text. A briefing holds the three
reports of one week. Threat Intelligence Briefing reads one briefing: a model picks, for each report, the technique of
the company's list the report describes, and the system says whether that technique is in one of the company's threat
profiles, names the detection rules tagged with it, and lists the points for the briefing, each citing its report.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

PLACES = ("first report", "second report", "third report")
RULES = [
    ("SE-TB-1", "First report", "The technique of the company's list the first report describes, and whether it is in "
     "a threat profile of the company."),
    ("SE-TB-2", "Second report", "The same for the second report."),
    ("SE-TB-3", "Third report", "The same for the third report."),
    ("SE-TB-4", "Points for the briefing", "One point for each report whose technique is in a threat profile, the "
     "high priority techniques first, each citing its report."),
]

# briefing: id, week ending (days ago), reports: (id, source, received days ago, text)
BRIEFINGS = [
    ("SEBF-9801", 1, [
        ("SEIR-301", "sector sharing group", 5,
         "A ransom group is sending invoices as attachments that carry a macro. Opening the attachment starts the "
         "infection, and two distributors were hit this way."),
        ("SEIR-302", "sector sharing group", 4,
         "Several manufacturers found a rule added to a finance mailbox that forwards incoming mail to an outside "
         "address. The rule was used to watch for invoices."),
        ("SEIR-303", "equipment maker's notice", 2,
         "A weakness in the firmware of a satellite ground terminal lets a nearby radio reset the terminal."),
    ]),
    ("SEBF-9802", 8, [
        ("SEIR-311", "government bulletin", 12,
         "After getting in, the group clears the event logs on every server it touches, so that its earlier steps "
         "cannot be traced."),
        ("SEIR-312", "cloud provider's notice", 11,
         "An access key for a cloud account was used from an address never seen before, minutes after the key was "
         "published by mistake in a public code repository."),
        ("SEIR-313", "sector sharing group", 9,
         "The intruders start a command shell from a database service and run their tools from it."),
    ]),
    ("SEBF-9803", 15, [
        ("SEIR-321", "government bulletin", 19,
         "Attackers try one common password against thousands of accounts, a few attempts for each account, to stay "
         "under the lockout limit."),
        ("SEIR-322", "sector sharing group", 18,
         "A contractor copied design files out of the company over an unencrypted connection to a server the "
         "contractor rented."),
        ("SEIR-323", "sector sharing group", 16,
         "The group's last step is to encrypt the files on every share it can reach and leave a ransom note."),
    ]),
]


def briefing_record(today: date, bid, week, reports) -> dict:
    return {"id": bid, "week_ending": d_ago(today, week), "analyst_id": "EMP-3707",
            "reports": [{"id": r, "source": s, "received_on": d_ago(today, n), "text": t} for r, s, n, t in reports],
            "status": "reports stored, briefing awaited"}


def build(today: date) -> dict:
    return {
        "mo_briefing_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_briefings": {b[0]: briefing_record(today, *b) for b in BRIEFINGS},
    }


def counts(d: dict) -> dict:
    return {"briefings": len(d.get("mo_briefings", {}))}


def _arrive(store, n: int):
    """A week closes: the three reports of SEBF-9803 again, under a new briefing id."""
    bid = f"SEBF-{9891 + n}"
    store.data["mo_briefings"][bid] = briefing_record(store.settings.company_today, bid, 0, BRIEFINGS[2][2])
    return bid, f"A week of intelligence reports is closed as {bid}. Its briefing is awaited."


EVENTS = {"intelligence-week-closed": _arrive}
