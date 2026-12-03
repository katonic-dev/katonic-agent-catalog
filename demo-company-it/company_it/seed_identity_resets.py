"""Seed of the reset part of the identity system: the reset rules IT-CR-1 to IT-CR-6, the service account one case
names, and the credential reset requests PWR-5001 to PWR-5007.

A reset request is what the service desk logs when someone asks for a password reset, a new sign-in method or an
unlock: the account, who it is for, who asked and how, how the person was confirmed, and where the new password is to
go. The rules are ITP-4 and ITP-5 of the IT policy, as one rule for each thing an analyst checks before a reset.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("IT-CR-1", "The account", "The account named is one the directory holds, is enabled, and belongs to the person the "
     "request is for. (ITP-2)"),
    ("IT-CR-2", "Who asks", "The request comes from the account holder, or from the holder's line manager on the holder's "
     "behalf. (ITP-5)"),
    ("IT-CR-3", "The person confirmed", "Before a reset the person is confirmed by one of three methods: a prompt approved "
     "in the authenticator app already registered on the account, a video call in which the person shows the photo "
     "identity card held on the staff register, or a recorded call in which the line manager confirms them. Security "
     "questions, a personal email address and a phone number not on record are never enough. (ITP-5)"),
    ("IT-CR-4", "Where the new password goes", "A new password or sign-in method goes only to the account holder, in the "
     "call or through the sign-in page, and never to an address outside the company. (ITP-5)"),
    ("IT-CR-5", "Admin accounts", "The reset of an admin account needs a second service desk analyst to confirm the "
     "person as well. (ITP-5)"),
    ("IT-CR-6", "Stopgap text message", "A text message is set up as a sign-in method only as a stopgap, for at most 30 "
     "days, while a new authenticator app is set up. (ITP-4)"),
]
STOPGAP_DAYS = 30
APPROVED_METHODS = ("a prompt approved in the authenticator app registered on the account",
                    "a video call with the photo identity card held on the staff register",
                    "a recorded call in which the line manager confirmed the person")
INSIDE = ("the account holder, in the call", "the account holder, through the sign-in page",
          "the account's owner, through the sign-in page")

# A service account: it has an owner and no holder (ITP-2).
SERVICE_ACCOUNTS = [
    ("SVA-401", "Warehouse scanner sync", "svc.scanner-sync", "EMP-3033", 412),
]


def _confirmed(method: str, by: str, when: str) -> dict:
    return {"method": method, "by": by, "at": when}


def reset_records(today: date) -> list[dict]:
    def req(rid, account, request_for, requested_by, came_in, what, deliver_to, received, confirmation=None,
            second=None, stopgap_days=None, words=""):
        return {"id": rid, "account_id": account, "request_for": request_for, "requested_by": requested_by,
                "came_in": came_in, "asked_for": what, "stopgap_days": stopgap_days, "deliver_to": deliver_to,
                "confirmation": confirmation, "second_confirmation": second, "received_at": received,
                "requester_words": words, "status": "received, awaiting the analyst"}

    return [
        req("PWR-5001", "USR-3004", "EMP-3004", "EMP-3004", "a phone call to the service desk from the work mobile on record",
            "password reset", "the account holder, through the sign-in page", at(today, 0, "08:41"),
            _confirmed(APPROVED_METHODS[0], "EMP-3601", at(today, 0, "08:44")),
            words="I mistyped my password too many times and now it will not let me in."),
        req("PWR-5002", "USR-3047", "EMP-3047", "EMP-3047", "a phone call to the service desk from a site landline on record",
            "new authenticator app", "the account holder, in the call", at(today, 0, "07:55"),
            _confirmed(APPROVED_METHODS[1], "EMP-3602", at(today, 0, "08:05")), stopgap_days=30,
            words="My phone was crushed on site and the authenticator app went with it."),
        req("PWR-5003", "USR-3021", "EMP-3021", "EMP-3021", "a message from a personal email address not on record",
            "password reset", "a personal email address", at(today, 1, "21:17"),
            words="Please send my new password to this address, I cannot get into my work email."),
        req("PWR-5004", "ADM-3604", "EMP-3604", "EMP-3604", "a phone call to the service desk from the work mobile on record",
            "password reset", "the account holder, in the call", at(today, 0, "06:58"),
            _confirmed(APPROVED_METHODS[1], "EMP-3602", at(today, 0, "07:06")),
            words="My admin password has expired and I need it for the backup job at 07:30."),
        req("PWR-5005", "USR-3012", "EMP-3012", "EMP-3010", "a phone call to the service desk from the work mobile on record",
            "password reset", "the requester, in the call", at(today, 0, "09:12"),
            _confirmed("security questions", "EMP-3601", at(today, 0, "09:15")),
            words="Halla is on leave and we need to get into her mailbox for a supplier statement."),
        req("PWR-5006", "SVA-401", "EMP-3033", "EMP-3034", "a phone call to the service desk from the work mobile on record",
            "password reset", "the account's owner, through the sign-in page", at(today, 0, "05:36"),
            _confirmed(APPROVED_METHODS[1], "EMP-3019", at(today, 0, "05:40")),
            words="The scanners stopped syncing at the start of the early shift and the sync account says its password is wrong."),
        req("PWR-5007", "USR-3026", "EMP-3026", "EMP-3025", "a phone call to the service desk from the press shop landline on record",
            "new sign-in method", "the account holder, through the sign-in page", at(today, 1, "14:22"),
            _confirmed(APPROVED_METHODS[2], "EMP-3601", at(today, 1, "14:30")), stopgap_days=90,
            words="He has no phone of his own at work, so please keep the text message to the press shop phone for good."),
    ]


def build(today: date) -> dict:
    return {
        "id_reset_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_accounts_resets": {sid: {"id": sid, "employee_id": None, "owner_id": owner, "name": name, "user_name": user,
                                     "kind": "service", "status": "enabled", "created_on": at(today, age, "10:00")[:10],
                                     "last_sign_in": at(today, 0, "05:31"), "password_last_set": at(today, 180, "10:00")[:10],
                                     "sign_in_methods": [], "locked": False}
                               for sid, name, user, owner, age in SERVICE_ACCOUNTS},
        "id_reset_requests": {r["id"]: r for r in reset_records(today)},
    }


def counts(d: dict) -> dict:
    return {"reset requests": len(d.get("id_reset_requests", {}))}


def _arrive(store, n: int):
    """A new reset request: the holder of an everyday account asks by phone for a password reset, not yet confirmed."""
    today = store.settings.company_today
    holders = ["EMP-3040", "EMP-3016", "EMP-3029", "EMP-3055"]
    emp = holders[n % len(holders)]
    rid = f"PWR-{5901 + n}"
    store.data["id_reset_requests"][rid] = {
        "id": rid, "account_id": f"USR-{emp.split('-')[1]}", "request_for": emp, "requested_by": emp,
        "came_in": "a phone call to the service desk from the work mobile on record", "asked_for": "password reset",
        "stopgap_days": None, "deliver_to": "the account holder, through the sign-in page", "confirmation": None,
        "second_confirmation": None, "received_at": at(today, 0, f"10:{(5 + n * 7) % 60:02d}"),
        "requester_words": "I cannot sign in and need a new password.", "status": "received, awaiting the analyst"}
    return rid, f"A credential reset request, {rid}, arrived for {emp}. It is received and awaits the analyst."


EVENTS = {"reset-request": _arrive}
