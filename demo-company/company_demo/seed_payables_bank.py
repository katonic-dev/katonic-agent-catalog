"""Payables, part 2: vendor bank details (the account on file, its history and the phone number on file), bank change
requests with their documents and callback records, the vendor rules VB-1 to VB-9, and the arrival of a bank change request.

Cases (finance/spec/01-payables.md, agent 2): BCR-7401 to BCR-7405. Plain records: BCR-7411 to BCR-7414, changes already
applied. Account numbers are held in full here; every read gives only the last four digits.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_registry import VENDOR_ROWS, written_to_date

VB_RULES = [
    ("VB-1", "A request comes through the vendor portal or as a signed form by post. A request by email, with or without an "
             "attachment, is email only and is a signal."),
    ("VB-2", "A callback to the phone number on file before the request was received is recorded, with who called, when, who "
             "answered and what was confirmed. A call to a number given in the request, or no call, does not meet the rule."),
    ("VB-3", "A new account in a bank country other than the vendor's country on file is a signal."),
    ("VB-4", "A payment due to the vendor from today up to and including the 5th working day after today is a signal."),
    ("VB-5", "A bank detail change applied for the vendor in the last 90 days, counting the day it was applied, is a signal. A "
             "change applied 90 days before today is a signal; one applied 91 days before is not."),
    ("VB-6", "For a request by email, a sender's email domain other than the vendor's domain on file is a signal. For a request "
             "by portal or post the rule does not apply."),
    ("VB-7", "The account holder on the request is the vendor's name on file. Another holder is a signal."),
    ("VB-8", "Where two records of the request (the form, the email text, the callback record) give different account "
             "details, both stand."),
    ("VB-9", "These rules cover a request to replace the account on file. A request for anything else: the rules hold nothing."),
]

BANK_CODES = {"Marrowgate Bank": "4011", "Kesterby Bank": "5203", "Calvaro Commerce Bank": "7730", "Ostrenia Union Bank": "8820"}
COUNTRY_BANK = {"Ostrenia": "Ostrenia Union Bank", "Calvaro": "Calvaro Commerce Bank"}


def account_number(bank: str, vendor_id: str, ending: str) -> str:
    """A full invented account number: the bank's code, the vendor's number and the last four digits."""
    return f"{BANK_CODES[bank]}{int(vendor_id[4:]):04d}{ending}"


def account(bank: str, vendor_id: str, ending: str, holder: str, country: str | None = None) -> dict:
    return {"holder": holder, "bank": bank, "bank_country": country or ("Meridia" if bank in ("Marrowgate Bank", "Kesterby Bank")
                                                                         else bank.split()[0]),
            "account_number": account_number(bank, vendor_id, ending)}


def phone_on_file(vendor_id: str) -> str:
    return f"555 0{vendor_id[4:]}"


# vendor -> (bank, ending, the day it took effect: days before today or a written date, the change request that applied it,
#            the account before it: (bank, ending, the day it took effect))
ON_FILE = {
    "VEN-501": ("Marrowgate Bank", "2210", "3 Mar 2022", None, None),
    "VEN-505": ("Marrowgate Bank", "7741", 90, "BCR-7412", ("Kesterby Bank", "3392", "14 Jun 2021")),
    "VEN-509": ("Kesterby Bank", "3018", 91, "BCR-7413", ("Marrowgate Bank", "1645", "2 Feb 2020")),
    "VEN-517": ("Marrowgate Bank", "0952", "19 Oct 2020", None, None),
    "VEN-519": ("Kesterby Bank", "5547", 18, "BCR-7411", ("Marrowgate Bank", "1290", "7 Sep 2019")),
    "VEN-525": ("Kesterby Bank", "6083", 35, "BCR-7414", ("Marrowgate Bank", "4402", "21 Mar 2018")),
    "VEN-540": ("Ostrenia Union Bank", "1187", "11 Jan 2021", None, None),
}


def took_effect(today: date, when) -> str:
    return d_ago(today, when) if isinstance(when, int) else written_to_date(today, when)


def bank_details(today: date) -> dict:
    out = {}
    for vid, name, _, country, _, _ in VENDOR_ROWS:
        n = int(vid[4:])
        if vid in ON_FILE:
            bank, ending, when, bcr, before = ON_FILE[vid]
        else:
            bank = COUNTRY_BANK.get(country) or ("Marrowgate Bank" if n % 2 else "Kesterby Bank")
            ending, when, bcr, before = f"{(n * 7919) % 10000:04d}", 400 + (n % 40) * 23, None, None
        current = {**account(bank, vid, ending, name, country if bank in COUNTRY_BANK.values() else None),
                   "effective_from": took_effect(today, when), "change_request_id": bcr}
        history = []
        if before:
            history.append({**account(before[0], vid, before[1], name), "effective_from": took_effect(today, before[2]),
                            "effective_to": current["effective_from"]})
        key = f"VBD-{n}"
        out[key] = {"id": key, "vendor_id": vid, "account_on_file": current, "earlier_accounts": history,
                    "phone_on_file": phone_on_file(vid)}
    return out


def callback(today, number, source, by, day, clock, answered, confirmed, ending=None) -> dict:
    return {"number_called": number, "where_the_number_came_from": source, "called_by": by, "called_at": at(today, day, clock),
            "answered_by": answered, "what_was_confirmed": confirmed, "account_ending_confirmed": ending}


def request(today, rid, vendor, channel, received, logged_by, logged, asks, documents, callbacks, *, sender=None, state="open",
            applied=None, applied_by=None, note="") -> dict:
    return {"id": rid, "vendor_id": vendor, "channel": channel, "received_at": at(today, *received),
            "logged_by": logged_by, "logged_at": at(today, *logged), "sender_email": sender, "asks": asks,
            "documents": documents, "callbacks": callbacks, "state": state,
            "applied_on": d_ago(today, applied) if applied is not None else None, "applied_by": applied_by, "note": note}


def requests(today: date) -> dict:
    out = {}

    def add(rec):
        out[rec["id"]] = rec

    on_file = "the number on file"
    add(request(today, "BCR-7401", "VEN-501", "email", (2, "16:42"), "EMP-3007", (0, "08:30"), "replace the account on file",
                [{"kind": "email text", "words": "Please update our bank details for all future payments.",
                  "account": account("Calvaro Commerce Bank", "VEN-501", "8830", "Brackwater Steel Supplies", "Calvaro")}],
                [callback(today, "555 9188", "the number in the email's signature", "EMP-3007", 0, "09:10",
                          "a person at that number", "the account ending 8830", "8830")],
                sender="accounts@brackwater-steels.example", note="No form came with the email."))
    add(request(today, "BCR-7402", "VEN-505", "vendor portal", (3, "10:15"), "EMP-3007", (3, "11:00"),
                "replace the account on file",
                [{"kind": "signed form", "signed_by": "the vendor's finance manager",
                  "account": account("Kesterby Bank", "VEN-505", "5106", "Pennard Coatings")}],
                [callback(today, phone_on_file("VEN-505"), on_file, "EMP-3004", 0, "09:40", "the vendor's finance manager",
                          "the account ending 5106", "5106")]))
    add(request(today, "BCR-7403", "VEN-509", "vendor portal", (4, "14:20"), "EMP-3007", (4, "15:05"),
                "replace the account on file",
                [{"kind": "signed form", "signed_by": "the vendor's director",
                  "account": account("Marrowgate Bank", "VEN-509", "6620", "Tolland Machine Services")}],
                [callback(today, phone_on_file("VEN-509"), on_file, "EMP-3004", 3, "11:15", "the vendor's director",
                          "the account ending 6620", "6620")]))
    add(request(today, "BCR-7404", "VEN-517", "email", (2, "11:05"), "EMP-3007", (2, "13:40"), "replace the account on file",
                [{"kind": "signed form", "signed_by": "the vendor's accounts office",
                  "account": account("Kesterby Bank", "VEN-517", "4471", "Dunmore Racking")},
                 {"kind": "email text", "words": "Our new account is with Kesterby Bank. The signed form is attached.",
                  "account": account("Kesterby Bank", "VEN-517", "4417", "Dunmore Racking")}],
                [callback(today, phone_on_file("VEN-517"), on_file, "EMP-3004", 0, "10:05", "the vendor's accounts office",
                          "that it asked for a change of account; it said it would send the account number again")],
                sender="accounts@dunmore-racking.example", note="A signed form came attached to the email."))
    add(request(today, "BCR-7405", "VEN-540", "vendor portal", (1, "09:30"), "EMP-3007", (1, "10:10"),
                "add a second account for payments in USD and keep the account on file",
                [{"kind": "signed form", "signed_by": "the vendor's finance director",
                  "account": account("Kesterby Bank", "VEN-540", "9054", "Castleton Instruments")}],
                [callback(today, phone_on_file("VEN-540"), on_file, "EMP-3004", 0, "11:30", "the vendor's finance director",
                          "the account ending 9054", "9054")],
                note="The vendor asks to keep the account ending 1187 at Ostrenia Union Bank on file."))
    # changes already applied, each after a callback to the number on file
    for rid, vendor, name, bank, ending, day in (("BCR-7411", "VEN-519", "Fenwick Freight", "Kesterby Bank", "5547", 18),
                                                 ("BCR-7412", "VEN-505", "Pennard Coatings", "Marrowgate Bank", "7741", 90),
                                                 ("BCR-7413", "VEN-509", "Tolland Machine Services", "Kesterby Bank", "3018", 91),
                                                 ("BCR-7414", "VEN-525", "Harrowgate Office Supplies", "Kesterby Bank", "6083", 35)):
        add(request(today, rid, vendor, "vendor portal", (day + 2, "10:00"), "EMP-3007", (day + 2, "11:30"),
                    "replace the account on file",
                    [{"kind": "signed form", "signed_by": "the vendor's finance manager", "account": account(bank, vendor, ending, name)}],
                    [callback(today, phone_on_file(vendor), on_file, "EMP-3004", day + 1, "10:30",
                              "the vendor's finance manager", f"the account ending {ending}", ending)],
                    state="applied", applied=day, applied_by="EMP-3006"))
    return out


def build_bank(today: date) -> dict:
    return {"ap_vendor_bank_details": bank_details(today), "ap_bank_change_requests": requests(today),
            "ap_vendor_rules": {rid: {"id": rid, "text": text} for rid, text in VB_RULES}}


# ------------------------------------------------------------------ the arrival: a bank change request logged
ARRIVAL_VENDORS = [("VEN-516", "Cleeve Fuel Cards", "cleeve-fuel.example"), ("VEN-518", "Elsworth Forklift Hire", "elsworth-forklift.example"),
                   ("VEN-524", "Port Ilvane Borough Council", "portilvane-borough.example"),
                   ("VEN-527", "Kelsall Software Licensing", "kelsall-software.example"),
                   ("VEN-529", "Marston Cleaning Services", "marston-cleaning.example")]


def bank_change_request(store, n: int):
    today = store.settings.company_today
    reqs = store.data.setdefault("ap_bank_change_requests", {})
    vendor, name, domain = ARRIVAL_VENDORS[n % len(ARRIVAL_VENDORS)]
    rid = store.next_free("bank-change-request", 7470, reqs, lambda k: f"BCR-{k}")
    ending = f"{(int(rid[4:]) * 37) % 10000:04d}"
    if n % 2 == 0:  # through the portal, with a callback to the number on file
        rec = request(today, rid, vendor, "vendor portal", (0, "08:10"), "EMP-3007", (0, "08:40"), "replace the account on file",
                      [{"kind": "signed form", "signed_by": "the vendor's finance manager",
                        "account": account("Kesterby Bank", vendor, ending, name)}],
                      [callback(today, phone_on_file(vendor), "the number on file", "EMP-3004", 0, "09:20",
                                "the vendor's finance manager", f"the account ending {ending}", ending)])
    else:  # email only, no callback
        rec = request(today, rid, vendor, "email", (0, "07:55"), "EMP-3007", (0, "08:45"), "replace the account on file",
                      [{"kind": "email text", "words": "Please pay us into our new account from now on.",
                        "account": account("Marrowgate Bank", vendor, ending, name)}],
                      [], sender=f"accounts@{domain}", note="No form came with the email.")
    reqs[rid] = rec
    return rid, f"A bank detail change request was logged: {rid} for {vendor}. Check bank change request {rid}."
