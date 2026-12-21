"""Servicing: a change as a reader read it from the request's words, measured by the system, and the check of a draft
that rests on that reading.

A reader says what the request asks: each change, its effective date and its values, with the requester's words. The
system measures each change against the servicing rules and does the premium sum and the gap count, as it does for the
change the intake keyed. Before a draft that carries such a reading is saved, every quote is held to the request's words
letter for letter, every date and value of a change to the words or to the record, every figure and date of the draft's
own sentences to what was read, and every id to what the system holds. A refusal names each fault in one sentence.
"""

from __future__ import annotations

from .company import C

import json
import re
from datetime import date

from fastapi import HTTPException

from .seed_policy import long_date
from .seed_servicing import (CHANGE_TYPES, FIELD_LABELS, TEAM_LEADER_RULES, UNDERWRITING_RULES, claims_on_policy, measure_change,
                             policy_as_it_stands, rating_area_of)

RULE_ORDER = ("SR-1", "SR-2", "SR-3", "SR-4", "SR-5", "SR-6", "SR-7", "SR-8")
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
LONG_DATE = re.compile(rf"\b\d{{1,2}} (?:{MONTHS}) \d{{4}}\b")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
IDS = re.compile(r"\b(?:POL|CLM|SCL|CHG|CRQ|RQ|BRK|END|SR)-\d+(?:-\d+)?\b")
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
MEASURED = ("dates", "what_changes", "rules", "rules_that_apply", "referral_needed", "refer_to", "next_step_by_the_rules",
            "premium_adjustment", "gap_in_cover", "points_to_raise_by_rule_sr_7")


def words(text: str) -> str:
    return " ".join((text or "").split())


def holds(text: str, quote: str) -> bool:
    q = words(quote).strip(" .,;:")
    return bool(q) and q in words(text)


def _plain(value: str) -> str:
    return (value or "").strip().lower().replace("_", " ").replace("-", " ")


def _iso(value, name: str):
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        raise HTTPException(422, f"{name} is not a valid date: {value}. Send it as YYYY-MM-DD, for example 2026-12-01. "
                                 "Nothing was worked out.")


def kind_of(value: str) -> str:
    for key, label in CHANGE_TYPES.items():
        if _plain(value) in (_plain(key), _plain(label)):
            return key
    raise HTTPException(422, f"{value!r} is not a kind of change. Use one of: {', '.join(CHANGE_TYPES)}. Nothing was worked out.")


def schedule_key(name: str, schedule: dict) -> str:
    for key in schedule:
        if _plain(name) in (_plain(key), _plain(FIELD_LABELS.get(key, ""))):
            return key
    sums = [FIELD_LABELS.get(k, k) for k in schedule if "sum_insured" in k]
    raise HTTPException(422, f"The policy's schedule has no sum insured called {name!r}. It holds: {', '.join(sums)}. "
                             "Nothing was worked out.")


def change_as_read(record: dict, read: dict, data: dict, today_iso: str) -> dict:
    """The change a reader read, in the form the system measures. The record gives the policy, the date received and,
    for a change of the kind the intake keyed, the quote from the rating engine."""
    kind = kind_of(read.get("change_type") or "")
    eff = _iso(read.get("effective_date"), "effective_date")

    def need(*names):
        missing = [n for n in names if read.get(n) in (None, "")]
        if missing:
            raise HTTPException(422, f"A {CHANGE_TYPES[kind].lower()} needs {' and '.join(missing)}, as the request gives it. "
                                     "Nothing was worked out.")

    if kind == "address":
        need("new_address")
        if not rating_area_of(read["new_address"]):
            raise HTTPException(422, f"The new address names no town of {C.country} (Port Ilvane, Marlow Reach or Tallowby), so its "
                                     "rating area cannot be found. Give the address with its town, as the request writes it. "
                                     "Nothing was worked out.")
        details = {"new_address": read["new_address"].strip()}
    elif kind == "sum_insured":
        need("sum_insured_field", "new_sum_insured")
        schedule = policy_as_it_stands(data, record["policy_id"], eff or today_iso, today_iso)["schedule_on_the_date"]
        details = {"field": schedule_key(read["sum_insured_field"], schedule), "new_sum_insured": float(read["new_sum_insured"])}
    elif kind == "add_driver":
        need("driver_name", "date_of_birth")
        details = {"driver_name": read["driver_name"].strip(), "date_of_birth": _iso(read["date_of_birth"], "date_of_birth")}
    elif kind == "vehicle":
        need("new_vehicle", "new_registration", "new_sum_insured")
        details = {"new_vehicle": read["new_vehicle"].strip(), "new_registration": read["new_registration"].strip().upper(),
                   "new_sum_insured": float(read["new_sum_insured"])}
    else:
        details = {"cancel_on": eff, "replacement_cover_starts": _iso(read.get("new_cover_starts_on"), "new_cover_starts_on"),
                   "reason_given": ""}
    return {"change_request_id": record["change_request_id"], "policy_id": record["policy_id"], "received": record["received"],
            "change_type": kind, "effective_date": eff, "details": details,
            "rating": record.get("rating") if kind == record["change_type"] else None}


def measure_as_read(record: dict, read: dict, data: dict, today_iso: str) -> dict:
    """One change as read, measured against the servicing rules, with the premium sum and the gap count."""
    change = change_as_read(record, read, data, today_iso)
    m = measure_change(change, data, today_iso)
    return {"change_request_id": record["change_request_id"], "policy_id": record["policy_id"],
            "change_read": {k: change[k] for k in ("change_type", "effective_date", "details")},
            "rating_quote": change["rating"], **{k: m[k] for k in MEASURED}}


def _held_ids(data: dict) -> set:
    held = set(data["policies"]) | set(data["sv_policies"]) | set(data["claims"]) | set(data["sv_claims"])
    for name in ("sv_change_requests", "sv_certificate_requests", "sv_brokers", "sv_rules"):
        held |= set(data[name])
    held |= {c["rating"]["quote_id"] for c in data["sv_change_requests"].values() if c.get("rating")}
    held |= {e["endorsement_id"] for src in ("policies", "sv_policies") for p in data[src].values() for e in p.get("endorsements", [])}
    return held


def _figures(text: str) -> tuple[set, set]:
    """The dates and the numbers of a text. Ids and dates are taken out before the numbers are read."""
    dates = set(LONG_DATE.findall(text))
    for iso in ISO_DATE.findall(text):
        try:
            dates.add(long_date(iso))
        except ValueError:
            pass
    rest = IDS.sub(" ", LONG_DATE.sub(" ", ISO_DATE.sub(" ", text)))
    return dates, {float(n.replace(",", "")) for n in NUMBER.findall(rest)}


def _value_faults(record: dict, n: int, read: dict) -> list:
    """Each value of a change must be in the request's words, or be the record's own value."""
    text, det, faults = record["text"], record["details"], []
    eff = _iso(read.get("effective_date"), "effective_date")
    if eff and long_date(eff) not in words(text) and eff != record["effective_date"]:
        faults.append(f"Change {n}: the effective date {long_date(eff)} is not in the request's words, and the request holds "
                      + (f"{long_date(record['effective_date'])}." if record["effective_date"] else "no effective date."))
    checks = []
    if read.get("new_address"):
        checks.append(("the new address", read["new_address"].replace(f", {C.country}", "").strip(), det.get("new_address")))
    if read.get("new_sum_insured") not in (None, ""):
        v = float(read["new_sum_insured"])
        checks.append(("the new sum insured", f"{C.n(v, 2)}", f"{C.n(det['new_sum_insured'], 2)}" if "new_sum_insured" in det else None))
    for name, label in (("driver_name", "the driver's name"), ("new_vehicle", "the new vehicle"), ("new_registration", "the registration")):
        if read.get(name):
            checks.append((label, read[name].strip(), det.get(name)))
    for name, label, record_name in (("date_of_birth", "the date of birth", "date_of_birth"),
                                     ("new_cover_starts_on", "the date the new cover starts", "replacement_cover_starts")):
        iso = _iso(read.get(name), name)
        if iso:
            checks.append((label, long_date(iso), long_date(det[record_name]) if det.get(record_name) else None))
    for label, value, on_record in checks:
        if value not in words(text) and value != on_record and value.replace(f", {C.country}", "") != (on_record or "").replace(f", {C.country}", ""):
            faults.append(f"Change {n}: {label}, {value}, is not in the request's words.")
    return faults


def check_reading(record: dict, changes: list, findings: list, body_texts: list, data: dict, today_iso: str) -> dict:
    """Hold a draft's reading of a change request to the words and the records, and measure each change read. Returns
    the measures and the next step and rules they give. Raises 422 with every fault of the reading in one answer."""
    cid, text = record["change_request_id"], record["text"]
    faults = []
    kinds = [kind_of(c["change_type"]) for c in changes]
    if record["change_type"] not in kinds:
        faults.append(f"{cid} is a request for a {CHANGE_TYPES[record['change_type']].lower()}, and no change read is of that kind.")
    for n, c in enumerate(changes, start=1):
        if not holds(text, c["quote"]):
            faults.append(f"Change {n}: the words {c['quote']!r} are not in the request, letter for letter.")
        faults += _value_faults(record, n, c)
        eff = _iso(c.get("effective_date"), "effective_date")
        if kind_of(c["change_type"]) == record["change_type"] and eff and record["effective_date"] and eff != record["effective_date"]:
            faults.append(f"Change {n}: the request gives the effective date {long_date(record['effective_date'])}, not {long_date(eff)}.")
    for n, f in enumerate(findings, start=1):
        if not holds(text, f["quote"]):
            faults.append(f"Finding {n}: the words {f['quote']!r} are not in the request, letter for letter.")
    if faults:
        raise HTTPException(422, " ".join(faults) + " Nothing was saved.")

    measures = [measure_as_read(record, c, data, today_iso) for c in changes]
    stands = policy_as_it_stands(data, record["policy_id"], today_iso, today_iso)
    known = json.dumps([text, record["received"], record.get("effective_date"), record.get("rating"), measures, stands,
                        claims_on_policy(data, record["policy_id"]), measure_change(record, data, today_iso)], default=str)
    dates_known, numbers_known = _figures(known)
    held = _held_ids(data)
    for t in body_texts:
        dates, numbers = _figures(t)
        faults += [f"The date {x} is in no record read." for x in sorted(dates - dates_known)]
        faults += [f"The figure {C.n(x, 2)} is in no record read." for x in sorted(numbers - numbers_known)]
        faults += [f"{x} is not an id the system holds." for x in sorted(set(IDS.findall(t)) - held)]
    if faults:
        raise HTTPException(422, " ".join(dict.fromkeys(faults)) + " Nothing was saved.")

    applying = [r for r in RULE_ORDER if any(r in m["rules_that_apply"] for m in measures)]
    step = ("refer_to_underwriting" if any(r in UNDERWRITING_RULES for r in applying) else
            "refer_to_the_team_leader" if any(r in TEAM_LEADER_RULES for r in applying) else "ready_for_the_servicing_officer")
    undated = [n for n, c in enumerate(changes, start=1) if not c.get("effective_date")]
    return {"measures": measures, "rules_that_apply": applying, "next_step_by_the_rules": "ask_the_requester" if undated else step,
            "undated": undated, "gap_found": any(m["gap_in_cover"].get("gap_in_cover") is True for m in measures)}
