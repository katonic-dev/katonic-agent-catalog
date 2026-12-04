"""Seed of the accounts part of access security: the directory's accounts SEU-8101 and up, and the places sign-ins come
from.

An account is a person's or an administrator account, with the employee's id, or a service account, with its
owner's. Each account holds the countries it was seen signing in from and the day each was last seen. A place is where the directory locates an address:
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
]


def build(today: date) -> dict:
    return {
        "ac_places": {name: {"name": name, "country": c, "east_km": e, "north_km": n}
                      for name, (c, e, n) in PLACES.items()},
        "ac_accounts": {a: {"id": a, "user_name": user, "kind": kind, "employee_id": emp,
                            "countries_seen": [{"country": c, "last_seen_on": d_ago(today, n)} for c, n in seen]}
                        for a, user, kind, emp, seen in ACCOUNTS},
    }


def counts(d: dict) -> dict:
    return {"accounts": len(d.get("ac_accounts", {}))}
