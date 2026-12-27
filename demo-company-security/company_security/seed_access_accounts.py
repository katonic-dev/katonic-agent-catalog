"""Seed of the accounts part of access security: the directory's accounts SEU-8101 and up, and the places sign-ins come
from.

An account is a person's or an administrator account, with the employee's id, or a service account, with its
owner's, or none where it has no owner. Each account holds whether it is enabled, the day it was made and the day it
last signed in, or none where it never did. Each account holds the countries it was seen signing in from and the day each was last seen. A place is where the directory locates an address:
a town, its country and its position on a grid in kilometres, from which the system works out the distance between two
sign-ins. The access family of agents reads these accounts.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# place: country, east and north on a grid in kilometres
PLACES = {
    "Northgate": ("Meridia", 0, 0),
    "Ferry Row": ("Meridia", 40, 10),
    "Port Esker": ("Meridia", 600, 300),
    "Valtessa": ("Corvania", 1800, 0),
    "Ilmar": ("Ostria", 5200, 2100),
}

# account, user name, kind, employee or owner, countries seen (country, last seen days ago)
ACCOUNTS = [
    ("SEU-8101", "j.kilbride", "person", "EMP-3040", [("Meridia", 2), ("Corvania", 40)]),
    ("SEU-8102", "p.ollerby", "person", "EMP-3004", [("Meridia", 3)]),
    ("SEU-8103", "a.roscoe", "person", "EMP-3055", [("Meridia", 1)]),
    ("SEU-8104", "i.hartree", "person", "EMP-3043", [("Meridia", 0), ("Corvania", 91)]),
    ("SEU-8111", "adm.k.sandercock", "administrator", "EMP-3018", [("Meridia", 2)]),
    ("SEU-8112", "adm.m.opie", "administrator", "EMP-3709", [("Meridia", 1)]),
    ("SEU-8113", "adm.r.polgrean", "administrator", "EMP-3019", [("Meridia", 4)]),
    ("SEU-8114", "svc-provisioning", "service", "EMP-3018", []),
    ("SEU-8115", "adm.m.throssell", "administrator", "EMP-3002", [("Meridia", 5)]),
    ("SEU-8116", "adm.b.ormsby", "administrator", "EMP-3013", [("Meridia", 6)]),
    ("SEU-8117", "adm.j.kilbride", "administrator", "EMP-3040", [("Meridia", 2)]),
    ("SEU-8118", "adm.o.rouse", "administrator", "EMP-3135", [("Meridia", 3)]),
    ("SEU-8119", "adm.d.rodda", "administrator", "EMP-3714", [("Meridia", 1)]),
    ("SEU-8120", "adm.c.hosking", "administrator", "EMP-3701", [("Meridia", 1)]),
    ("SEU-8131", "s.ottery", "person", "EMP-3150", [("Meridia", 3)]),
    ("SEU-8132", "r.haldane", "person", "EMP-3151", []),
    ("SEU-8133", "y.pendlebury", "person", "EMP-3152", [("Meridia", 59)]),
    ("SEU-8134", "c.fairleigh", "person", "EMP-3153", [("Meridia", 13)]),
    ("SEU-8141", "svc-oldreports", "service", "EMP-3170", []),
    ("SEU-8142", "svc-labelprint", "service", None, []),
    ("SEU-8143", "svc-ftp-legacy", "service", "EMP-3006", []),
    ("SEU-8144", "svc-hrsync", "service", "EMP-3015", []),
    ("SEU-8145", "svc-payroll-export", "service", "EMP-3017", []),
    ("SEU-8151", "m.jory", "person", "EMP-3207", [("Meridia", 31)]),
    ("SEU-8152", "c.nance", "person", "EMP-3208", []),
    ("SEU-8153", "e.trewin", "person", "EMP-3209", []),
    ("SEU-8154", "l.bray", "person", "EMP-3210", []),
    ("SEU-8161", "adm.i.wakefold", "administrator", "EMP-3014", [("Meridia", 4)]),
    ("SEU-8162", "e.stallard", "person", "EMP-3031", [("Meridia", 75)]),
    ("SEU-8163", "adm.c.fairleigh", "administrator", "EMP-3153", [("Meridia", 20)]),
    ("SEU-8164", "svc-badgeprint", "service", None, []),
    ("SEU-8165", "b.mowbray", "person", "EMP-3030", [("Meridia", 1)]),
    ("SEU-8166", "adm.melyn.test", "administrator", "EMP-3709", [("Meridia", 70)]),
]

# account: enabled, created days ago, last sign-in days ago (None: never). An account not listed is enabled, made long
# before, and signed in on the last day it was seen in a country.
STATE = {
    "SEU-8114": (True, 700, 1),
    "SEU-8132": (True, 400, 60),
    "SEU-8141": (True, 900, 6),
    "SEU-8142": (True, 600, 2),
    "SEU-8143": (True, 1500, 120),
    "SEU-8144": (True, 800, 90),
    "SEU-8145": (True, 700, 89),
    "SEU-8152": (False, 500, 45),
    "SEU-8153": (True, 61, None),
    "SEU-8154": (True, 10, None),
    "SEU-8161": (True, 900, 4),
    "SEU-8163": (True, 800, 20),
    "SEU-8164": (True, 700, 3),
    "SEU-8166": (True, 400, 70),
}


def _state(today: date, account: str, seen: list) -> dict:
    enabled, made, last = STATE.get(account, (True, 1000, min((n for _, n in seen), default=None)))
    return {"enabled": enabled, "created_on": d_ago(today, made),
            "last_sign_in_on": d_ago(today, last) if last is not None else None}


def build(today: date) -> dict:
    return {
        "ac_places": {name: {"name": name, "country": c, "east_km": e, "north_km": n}
                      for name, (c, e, n) in PLACES.items()},
        "ac_accounts": {a: {"id": a, "user_name": user, "kind": kind, "employee_id": emp,
                            "countries_seen": [{"country": c, "last_seen_on": d_ago(today, n)} for c, n in seen],
                            **_state(today, a, seen)}
                        for a, user, kind, emp, seen in ACCOUNTS},
    }


def counts(d: dict) -> dict:
    return {"accounts": len(d.get("ac_accounts", {}))}
