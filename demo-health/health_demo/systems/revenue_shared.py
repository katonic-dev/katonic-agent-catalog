"""Pieces the four parts of the revenue system share: money, coverage on a date, approved authorisations, the payers'
tables, claim responses by line, filing limits, the patient as the register gives them, and a measure."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_CEILING, Decimal

from ..seed_common import MERIDIA_HOLIDAYS, add_working_days, days_between, long_date, usd, working_days_after
from ..seed_registry import flag_of, name_of, patient_of
from ..seed_revenue import FEES, FILING_LIMITS, PROCEDURES
from .flow_shared import plural


def money(value) -> float:
    return float(Decimal(str(value or 0)).quantize(Decimal("0.01")))


def ceil_cent(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_CEILING)


def measure(rule, standing, sentence, source, item=None, **facts) -> dict:
    out = {"rule": rule, "standing": standing, "sentence": sentence, "source": source, "facts": facts}
    if item is not None:
        out = {"item": item, **out}
    return out


def standings_sentence(measures) -> str:
    by: dict = {}
    for m in measures:
        by.setdefault(m["standing"], []).append(m.get("item") or m["rule"])
    return "; ".join(f"{k.capitalize()}: {', '.join(v)}" for k, v in by.items()) + "."


def procedure_text(code: str | None) -> str:
    name = PROCEDURES.get(code or "")
    return f"{code} {name}" if name else f"{code} (not in the code table)"


def payer_text(d: dict, payer_id: str | None) -> str:
    return f"{name_of(d, payer_id)} ({payer_id})" if payer_id else "no payer"


def patient_brief(d: dict, patient_id: str | None) -> dict | None:
    p = patient_of(d, patient_id)
    if not p:
        return None
    return {"id": p["id"], "name": p["name"], "date_of_birth": p["date_of_birth"],
            "date_of_birth_written_out": long_date(p["date_of_birth"]), "contact_preference": p.get("contact_preference"),
            "flag_kind": p.get("flag_kind"), "flag_reason": p.get("flag_reason")}


def flag_measure(d: dict, patient_id: str | None, rule="register flag", what="the proposal"):
    f = flag_of(d, patient_id)
    if not f:
        return None
    return measure(rule, "recorded", f"{f['sentence']} The patient is named in a row of their own. The flag does not change "
                                     f"{what}.", f["patient_id"], item=f"{f['patient_id']} flag", flag_kind=f["kind"],
                   flag_reason=f["reason"])


# ------------------------------------------------------------------ coverage
def coverage_of(d: dict, coverage_id: str | None) -> dict | None:
    return d.get("rv_coverage", {}).get((coverage_id or "").strip().upper())


def coverage_active(cov: dict, on: str) -> bool:
    return cov["first_day"] <= on[:10] and (not cov.get("last_day") or on[:10] <= cov["last_day"])


def coverage_window_text(cov: dict) -> str:
    last = f"last day {long_date(cov['last_day'])}" if cov.get("last_day") else "no last day (open)"
    return f"first day {long_date(cov['first_day'])}, {last}"


def eligibility_differences(cov: dict) -> list[dict]:
    """The payer's eligibility replies on file that give another last day than the coverage record."""
    return [r for r in cov.get("eligibility_replies", []) if r.get("last_day") != cov.get("last_day")]


def coverage_whole(d: dict, cov: dict, on: str | None = None) -> dict:
    diffs = eligibility_differences(cov)
    out = {**cov, "added_by_the_organisation": {
        "payer_name": name_of(d, cov.get("payer_id")),
        "window_written_out": coverage_window_text(cov),
        "replies_written_out": [{"received": long_date(r["received_on"]), "last_day": long_date(r["last_day"]) if r.get("last_day")
                                 else None, "about_claim_id": r.get("about_claim_id"), "says": r.get("says")}
                                for r in cov.get("eligibility_replies", [])],
        "record_and_reply_differ": bool(diffs),
        "differ_sentence": "the coverage record and the payer's eligibility reply differ" if diffs else None,
    }}
    if on:
        out["added_by_the_organisation"]["active_on"] = {"date": on[:10], "written_out": long_date(on),
                                                         "active": coverage_active(cov, on)}
    return out


# ------------------------------------------------------------------ authorisations
def approvals_for(d: dict, patient_id, payer_id, code, leave_out=None) -> list[dict]:
    return [r for r in d.get("rv_authorisation_requests", {}).values()
            if r.get("status") == "approved" and r.get("authorisation") and r["id"] != leave_out
            and r.get("patient_id") == patient_id and r.get("payer_id") == payer_id and r.get("procedure_code") == code]


def covers(approval: dict, on: str) -> bool:
    a = approval["authorisation"]
    return a["first_day"] <= on[:10] <= a["last_day"]


def window_text(approval: dict) -> str:
    a = approval["authorisation"]
    return f"{long_date(a['first_day'])} to {long_date(a['last_day'])}"


# ------------------------------------------------------------------ the payers' tables
def reason_entry(d: dict, code: str | None, payer_id: str | None) -> dict | None:
    entry = d.get("rv_reason_codes", {}).get((code or "").strip().upper())
    return entry if entry and entry.get("payer_id") == payer_id else None


def agreed_fee(payer_id: str | None, code: str | None, units: int = 1) -> float | None:
    fee = FEES.get(payer_id or "", {}).get(code or "")
    return money(fee * (units or 1)) if fee is not None else None


# ------------------------------------------------------------------ claims and responses
def responses_of(d: dict, claim_id: str) -> list[dict]:
    return sorted((r for r in d.get("rv_claim_responses", {}).values() if r.get("claim_id") == claim_id),
                  key=lambda r: (r["received_on"], r["id"]))


def latest_response(d: dict, claim_id: str | None) -> dict | None:
    found = responses_of(d, claim_id) if claim_id else []
    return found[-1] if found else None


def response_line(resp: dict | None, n) -> dict | None:
    if not resp:
        return None
    return next((x for x in resp.get("lines", []) if x.get("line") == n), None)


def line_state(rl: dict | None) -> str:
    if rl is None:
        return "no response yet"
    if rl.get("pended"):
        return "pended"
    if rl.get("denied") and not rl.get("paid"):
        return "denied"
    if rl.get("not_covered") and not rl.get("paid"):
        return "not covered"
    if rl.get("denied") or rl.get("not_covered"):
        return "paid in part"
    return "paid in full"


def contract_difference(rl: dict) -> float:
    """The amount above the eligible amount that no reason code covers: the payer's fee applied under the contract."""
    return money(rl.get("billed", 0) - rl.get("eligible", 0) - rl.get("denied", 0) - rl.get("not_covered", 0))


def response_complete(resp: dict | None) -> bool:
    return bool(resp) and resp.get("outcome") != "queued" and not any(x.get("pended") for x in resp.get("lines", []))


# ------------------------------------------------------------------ filing limits
def holidays_between(first: str, last: str) -> list[str]:
    """The public holidays of Meridia on a weekday after the first date, up to and including the last."""
    out, day, end = [], date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    while day < end:
        day += timedelta(days=1)
        if day.weekday() < 5 and (day.month, day.day) in MERIDIA_HOLIDAYS:
            out.append(f"{MERIDIA_HOLIDAYS[(day.month, day.day)]} ({long_date(day.isoformat())})")
    return out


def filing_limit(payer_id: str | None, from_date: str, today: str) -> dict | None:
    if payer_id not in FILING_LIMITS:
        return None
    n, kind = FILING_LIMITS[payer_id]
    if kind == "working days":
        last = add_working_days(from_date, n)
        left = working_days_after(today, last) if last >= today else -working_days_after(last, today)
        unit = "working day"
    else:
        last = (date.fromisoformat(from_date[:10]) + timedelta(days=n)).isoformat()
        left = days_between(today, last)
        unit = "day"
    passed = today > last
    skipped = holidays_between(from_date, last) if kind == "working days" else []
    head = (f"The limit of {payer_id} is {n} {kind} from the day after the claim response of {long_date(from_date)}: the last "
            f"date is {long_date(last)}")
    if passed:
        when = f"{plural(-left, unit)} before" if left else f"on {long_date(last)}, before"  # no working day since
        body = (f". The limit passed {when} {long_date(today)}, the organisation date. An appeal or a corrected claim sent "
                "now is after the limit.")
    elif left == 0:
        body = (f", the organisation date: 0 {unit}s left. The last date counts: an appeal or a corrected claim sent on "
                f"{long_date(last)} is in time.")
    else:
        body = f", {plural(left, unit)} left after {long_date(today)}. In time."
    if skipped:
        body += f" {'; '.join(skipped)} is not counted as a working day."
    elif kind == "calendar days":
        body += " A calendar-day limit is not moved when its last date is not a working day."
    return {"payer_id": payer_id, "limit": n, "kind_of_day": kind, "runs_from_the_day_after": from_date,
            "last_date": last, "last_date_written_out": long_date(last), "days_left": left, "passed": passed,
            "holidays_not_counted": skipped, "sentence": head + body}


def usd_or_none(value) -> str | None:
    return usd(value) if value is not None else None


def said(text: str | None) -> str:
    """Words in quotation marks, closed with a full stop unless they end in their own."""
    t = (text or "").strip()
    return f"\"{t}\"" + ("" if t[-1:] in ".?!" else ".")
