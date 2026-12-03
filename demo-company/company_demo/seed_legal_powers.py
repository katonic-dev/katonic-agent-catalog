"""Legal, Power of Attorney Check: powers of attorney presented POA-5501 to POA-5505 (lg_powers_presented) and the register
of powers PAR-5551 to PAR-5554 (lg_power_register), with the rules PA-1 to PA-6. Every record is simulated: no law,
regulator, court, registry or person here is real. Every date is written as it reads for 30 Nov 2026 and built the same
number of days from the company date, so the data moves with the company date."""

from __future__ import annotations

from datetime import date

from .seed_legal_common import PARALEGAL, w

PA_RULES = [
    ("PA-1", "A power of attorney presented for an act names the register entry it was granted under, the act, the kind "
             "of act and the date of the act."),
    ("PA-2", "The register of powers holds each power: the holder, the entity that granted it, the kinds of act it covers, "
             "the day granted, the expiry date and any revocation."),
    ("PA-3", "In force: the date of the act is on or before the expiry date (a power is in force to the end of its expiry "
             "date) and before any revocation. Expired: the act is after the expiry date. Revoked: a revocation is "
             "recorded on or before the date of the act."),
    ("PA-4", "In scope: the kind of act is one the register entry lists. Out of scope: it is not."),
    ("PA-5", "A power that names a register entry the register does not hold cannot be checked. Not recorded."),
    ("PA-6", "The check names the records only. Corporate counsel decides whether the act may go ahead under the power; "
             "nothing is signed."),
]
RULES = PA_RULES


def power_register(today: date) -> dict:
    def r(pid, holder, entity, scope, granted, expires, revoked=None):
        return {"id": pid, "holder_id": holder, "entity_id": entity, "scope": scope, "granted_on": w(today, granted),
                "expires_on": w(today, expires), "revoked_on": w(today, revoked) if revoked else None}

    rows = [
        r("PAR-5551", "EMP-3033", "ENT-2", ["customs filings", "lease renewals"], "1 Dec 2025", "4 Dec 2026"),
        r("PAR-5552", "EMP-3036", "ENT-2", ["vehicle registrations"], "1 Oct 2024", "30 Sep 2026"),
        r("PAR-5553", "EMP-3054", "ENT-3", ["supplier contracts"], "1 Mar 2026", "28 Feb 2027", revoked="20 Nov 2026"),
        r("PAR-5554", "EMP-3020", "ENT-1", ["supplier contracts"], "1 Jan 2026", "31 Dec 2026"),
    ]
    return {x["id"]: x for x in rows}


def powers_presented(today: date) -> dict:
    def p(pid, holder, entity, register_id, kind, act, act_on, presented):
        return {"id": pid, "holder_id": holder, "entity_id": entity, "register_id": register_id, "act_kind": kind,
                "act": act, "act_on": w(today, act_on), "presented_on": w(today, presented), "received_by": PARALEGAL}

    rows = [
        p("POA-5501", "EMP-3033", "ENT-2", "PAR-5551", "lease renewals",
          "sign the renewal of the Ferry Row warehouse lease", "4 Dec 2026", "27 Nov 2026"),
        p("POA-5502", "EMP-3036", "ENT-2", "PAR-5552", "vehicle registrations",
          "register two new delivery trucks", "2 Dec 2026", "26 Nov 2026"),
        p("POA-5503", "EMP-3054", "ENT-3", "PAR-5553", "supplier contracts",
          "sign the spares supply agreement with Whitlow Spares (VEN-537)", "1 Dec 2026", "25 Nov 2026"),
        p("POA-5504", "EMP-3020", "ENT-1", "PAR-5554", "bank accounts",
          "open a deposit account with Kesterby Bank", "3 Dec 2026", "28 Nov 2026"),
        p("POA-5505", "EMP-3021", "ENT-1", "PAR-5590", "supplier contracts",
          "sign the carton supply agreement with Rushmere Packaging (VEN-507)", "7 Dec 2026", "29 Nov 2026"),
    ]
    return {x["id"]: x for x in rows}


def build_powers(today: date) -> dict:
    return {"lg_power_register": power_register(today), "lg_powers_presented": powers_presented(today)}


def counts(d: dict) -> dict:
    return {"powers of attorney presented": len(d.get("lg_powers_presented", {}))}
