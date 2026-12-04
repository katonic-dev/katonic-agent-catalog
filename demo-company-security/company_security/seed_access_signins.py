"""Seed of the sign-in part of access security: the sign-in risk rules SE-RS-1 to SE-RS-5, the sign-ins SESI-8301 and
up, and the risky sign-in investigations SERI-8201 to SERI-8204.

A sign-in is one line of the directory's sign-in log for an account: its minute, its result (success, failure, prompt
denied or prompt approved), the address, the place the directory locates it in, and the device, managed by the company
or not. An investigation covers one account over a window. Risky Sign-In Investigation reads one investigation with
every risk rule measured on the account's sign-ins in the window. It is about the account, not the person.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("SE-RS-1", "New country", "A successful sign-in from a country the account was not seen in during the 90 days "
     "before the window is a risk."),
    ("SE-RS-2", "Impossible travel", "Two successful sign-ins in a row whose places are further apart than 900 km for "
     "each hour between them are a risk. Exactly 900 km an hour is not."),
    ("SE-RS-3", "Repeated multi-factor prompts", "Three or more denied multi-factor prompts in the 10 minutes before an "
     "approved one are a risk. Exactly three counts."),
    ("SE-RS-4", "Unmanaged device", "A successful sign-in from a device the company does not manage is a risk."),
    ("SE-RS-5", "Many failed sign-ins", "Ten or more failed sign-ins within 60 minutes are a risk. Exactly ten counts."),
]
SEEN_DAYS = 90
TRAVEL_KMH = 900
PROMPTS = 3
PROMPT_MINUTES = 10
FAILURES = 10
FAILURE_MINUTES = 60
STATUS = "awaiting the identity security engineer"

# sign-in, account, days ago, minute, result, address, place (None: not located), device, managed
SIGN_INS = [
    ("SESI-8301", "SEU-8101", 2, "07:40", "success", "192.0.2.40", "Northgate", "SA-LT-11", True),
    ("SESI-8302", "SEU-8101", 2, "09:40", "success", "198.51.100.61", "Valtessa", "SA-LT-11", True),
    ("SESI-8303", "SEU-8101", 2, "13:02", "prompt denied", "198.51.100.61", "Valtessa", "SA-LT-11", True),
    ("SESI-8304", "SEU-8101", 2, "13:04", "prompt denied", "198.51.100.61", "Valtessa", "SA-LT-11", True),
    ("SESI-8305", "SEU-8101", 2, "13:07", "prompt denied", "198.51.100.61", "Valtessa", "SA-LT-11", True),
    ("SESI-8306", "SEU-8101", 2, "13:09", "prompt approved", "198.51.100.61", "Valtessa", "SA-LT-11", True),
    ("SESI-8311", "SEU-8102", 3, "08:05", "success", "192.0.2.14", "Northgate", "AP-LT-04", True),
    ("SESI-8312", "SEU-8102", 3, "08:20", "prompt denied", "198.51.100.23", "Ilmar", "unknown browser", False),
    ("SESI-8313", "SEU-8102", 3, "08:21", "prompt denied", "198.51.100.23", "Ilmar", "unknown browser", False),
    ("SESI-8314", "SEU-8102", 3, "08:22", "prompt denied", "198.51.100.23", "Ilmar", "unknown browser", False),
    ("SESI-8315", "SEU-8102", 3, "08:23", "prompt approved", "198.51.100.23", "Ilmar", "unknown browser", False),
    ("SESI-8316", "SEU-8102", 3, "08:23", "success", "198.51.100.23", "Ilmar", "unknown browser", False),
] + [
    (f"SESI-{8320 + n}", "SEU-8103", 1, f"02:{10 + 4 * n:02d}", "failure", "203.0.113.9", None, "unknown browser", False)
    for n in range(12)
] + [
    ("SESI-8340", "SEU-8103", 1, "08:30", "success", "192.0.2.55", "Northgate", "SP-LT-02", True),
    ("SESI-8341", "SEU-8104", 0, "07:15", "success", "203.0.113.200", None, "CS-LT-06", True),
    ("SESI-8342", "SEU-8104", 0, "08:00", "success", "192.0.2.71", "Ferry Row", "CS-LT-06", True),
]

# investigation, account, window from (days ago, minute), window to
INVESTIGATIONS = [
    ("SERI-8201", "SEU-8101", (2, "06:00"), (2, "18:00")),
    ("SERI-8202", "SEU-8102", (3, "08:00"), (3, "09:30")),
    ("SERI-8203", "SEU-8103", (1, "00:00"), (1, "12:00")),
    ("SERI-8204", "SEU-8104", (0, "06:00"), (0, "09:00")),
]


def investigation_record(today: date, iid, account, start, end) -> dict:
    return {"id": iid, "account_id": account, "window_from": at(today, *start), "window_to": at(today, *end),
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "ac_sign_in_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ac_sign_ins": {s: {"id": s, "account_id": a, "at": at(today, n, clock), "result": result, "address": address,
                            "place": place, "device": device, "managed_device": managed}
                        for s, a, n, clock, result, address, place, device, managed in SIGN_INS},
        "ac_sign_in_investigations": {row[0]: investigation_record(today, *row) for row in INVESTIGATIONS},
    }


def counts(d: dict) -> dict:
    return {"sign-ins": len(d.get("ac_sign_ins", {})),
            "sign-in investigations": len(d.get("ac_sign_in_investigations", {}))}


def _arrive(store, n: int):
    """A new investigation: the account j.kilbride, over the same window, raised by the directory's risk score."""
    iid = f"SERI-{8901 + n}"
    store.data["ac_sign_in_investigations"][iid] = investigation_record(store.settings.company_today, iid, "SEU-8101",
                                                                        (2, "06:00"), (2, "18:00"))
    return iid, f"A sign-in investigation, {iid}, is opened for an account. Its note awaits the identity security engineer."


EVENTS = {"sign-in-risk": _arrive}
