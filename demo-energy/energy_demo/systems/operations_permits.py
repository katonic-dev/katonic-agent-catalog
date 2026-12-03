"""Operations, part 2: the review of a permit to work against the control of work rules CW-1 to CW-6 (Permit to Work Review).

For a permit the system works out whether each isolation point is applied and verified, which gas test counts and whether
it was in time and within the limits, whether each person holds the competence the permit needs on the day it starts,
which other requested or live permits are on the same equipment in an overlapping window, whether a task risk assessment
is attached, and how long the permit runs. It authorises nothing and declares nothing safe.
"""

from __future__ import annotations

from datetime import datetime

from ..seed_common import long_date, long_time, minutes_between
from ..seed_operations import INSTALLATION
from .shared import Check, join, measure, plural, register_check

SILENT = "for the area authority, the rules are silent"
CONFLICT = "for the area authority, conflicting work to resolve"
MISSING = "for the area authority, items missing before review"
READY = "for the area authority, ready for review"
MARKS = ("met", "missing", "expired", "not met", "conflict", "does not apply", "rules silent")
GAS_TYPES = ("hot work", "confined space entry")
KNOWN_TYPES = GAS_TYPES + ("cold work",)
LIMITS = "flammable gas below 10% LEL, oxygen from 19.5% to 23.5%, hydrogen sulphide below 5 ppm"


def who(d: dict, pid: str | None) -> str:
    p = d["op_people"].get(pid or "")
    return f"{pid} {p['name']}" if p else (pid or "not named")


def competence_on(d: dict, pid: str | None, competence: str, day: str) -> tuple[str, str]:
    p = d["op_people"].get(pid or "")
    held = [c for c in (p or {}).get("competences", []) if c["competence"] == competence]
    if not held:
        return "missing", f"{who(d, pid)} holds no {competence} competence."
    expires = held[0]["expires_on"]
    if expires >= day[:10]:
        on = " It expires on that day and is in date on it." if expires == day[:10] else ""
        return "met", (f"{who(d, pid)} holds the {competence} competence, in date on {long_date(day)} (expires "
                       f"{long_date(expires)}).{on}")
    return "expired", (f"{who(d, pid)}'s {competence} competence expired on {long_date(expires)}, before the permit starts on "
                       f"{long_date(day)}.")


def lower(text: str) -> str:
    return text[:1].lower() + text[1:]


def overlaps(a: dict, b: dict) -> bool:
    return a["start_at"] < b["end_at"] and b["start_at"] < a["end_at"]


def build(d: dict, r: dict, today: str) -> dict:
    pid, ms = r["id"], []
    # CW-1 isolations
    points = r.get("isolations") or []
    if not points:
        ms.append(measure("Isolations", "CW-1", "does not apply", "The permit lists no isolation point.", pid))
    else:
        open_ = [p for p in points if not (p.get("applied") and p.get("verified_by"))]
        listed = "; ".join(f"{p['point']} {p['description']} ({p['certificate']}): " + (
            f"applied and verified by {who(d, p['verified_by'])} on {long_time(p['verified_at'])}" if p.get("verified_by")
            else "applied, not verified") for p in points)
        if open_:
            ms.append(measure("Isolations", "CW-1", "missing", f"{plural(len(points), 'isolation point')} listed; "
                              f"{join(p['point'] for p in open_)} not verified on {join(sorted({p['certificate'] for p in open_}))}. "
                              f"{listed}.", join(sorted({p['certificate'] for p in points})), points=points))
        else:
            ms.append(measure("Isolations", "CW-1", "met", f"{plural(len(points), 'isolation point')} listed, each applied and "
                              f"verified. {listed}.", join(sorted({p['certificate'] for p in points})), points=points))
    # CW-2 gas test
    ptype = r["permit_type"]
    if ptype not in KNOWN_TYPES:
        ms.append(measure("Gas test", "CW-2", "rules silent", f"The control of work rules set no gas test for a {ptype} permit: "
                          "whether a gas test is needed cannot be told from the rules.", pid))
    elif ptype not in GAS_TYPES:
        ms.append(measure("Gas test", "CW-2", "does not apply", f"A {ptype} permit needs no gas test.", pid))
    else:
        before = [t for t in r.get("gas_tests") or [] if t["taken_at"] <= r["start_at"]]
        if not before:
            ms.append(measure("Gas test", "CW-2", "missing", f"A {ptype} permit needs a gas test and none is recorded before "
                              f"the start at {long_time(r['start_at'])}.", pid))
        else:
            t = max(before, key=lambda x: x["taken_at"])
            gap = minutes_between(t["taken_at"], r["start_at"])
            reading = (f"flammable gas {t['lel_percent']}% LEL, oxygen {t['oxygen_percent']}%, hydrogen sulphide "
                       f"{t['h2s_ppm']} ppm")
            took = f"Gas test by {who(d, t['by'])} on {long_time(t['taken_at'])}, {gap // 60} h {gap % 60:02d} before the start"
            out = []
            if t["lel_percent"] >= 10:
                out.append(f"flammable gas {t['lel_percent']}% LEL is not below 10%")
            if not 19.5 <= t["oxygen_percent"] <= 23.5:
                out.append(f"oxygen {t['oxygen_percent']}% is outside 19.5% to 23.5%")
            if t["h2s_ppm"] >= 5:
                out.append(f"hydrogen sulphide {t['h2s_ppm']} ppm is not below 5 ppm")
            if gap > 120:
                ms.append(measure("Gas test", "CW-2", "expired", f"{took}: more than 2 hours before the start, so it does not "
                                  f"count. Readings {reading}.", "gas test", **t))
            elif out:
                ms.append(measure("Gas test", "CW-2", "not met", f"{took}. Readings {reading}: {join(out)}. The limits are "
                                  f"{LIMITS}.", "gas test", **t))
            else:
                exact = " A test exactly 2 hours before the start is in time." if gap == 120 else ""
                ms.append(measure("Gas test", "CW-2", "met", f"{took}, within 2 hours.{exact} Readings {reading}, each within "
                                  "the limits.", "gas test", **t))
    # CW-3 competence
    standing, sentence = competence_on(d, r["performing_authority"], "performing authority", r["start_at"])
    ms.append(measure("Competence of the performing authority", "CW-3", standing, sentence, r["performing_authority"]))
    if ptype in GAS_TYPES:
        if r.get("gas_tester"):
            standing, sentence = competence_on(d, r["gas_tester"], "gas tester", r["start_at"])
        else:
            standing, sentence = "missing", "The permit names no gas tester."
        ms.append(measure("Competence of the gas tester", "CW-3", standing, sentence, r.get("gas_tester") or pid))
    # CW-4 conflicting work
    others = [p for p in d["op_permits"].values() if p["id"] != pid and p["asset_id"] == r["asset_id"]
              and p["status"] in ("requested", "live") and overlaps(p, r)]
    if others:
        ms.append(measure("Conflicting work", "CW-4", "conflict", "; ".join(
            f"{p['id']}, {p['permit_type']} ({p['status']}), {lower(p['description'])}, from {long_time(p['start_at'])} to "
            f"{long_time(p['end_at'])}" for p in others) + f", is on {r['asset_id']} in a window that overlaps this permit's. "
            "Both stand; neither is chosen.", join(p["id"] for p in others), permits=[p["id"] for p in others]))
    else:
        ms.append(measure("Conflicting work", "CW-4", "met", f"No other requested or live permit is on {r['asset_id']} in an "
                          "overlapping window.", r["asset_id"]))
    # CW-5 task risk assessment
    if r.get("task_risk_assessment"):
        ms.append(measure("Task risk assessment", "CW-5", "met", f"Task risk assessment {r['task_risk_assessment']} is "
                          "attached.", r["task_risk_assessment"]))
    else:
        ms.append(measure("Task risk assessment", "CW-5", "missing", "No task risk assessment is attached.", pid))
    # CW-6 validity
    hours = minutes_between(r["start_at"], r["end_at"]) / 60
    span = f"From {long_time(r['start_at'])} to {long_time(r['end_at'])}: {hours:g} hours"
    if hours <= 12:
        exact = "; exactly 12 hours is within the rule" if hours == 12 else ""
        ms.append(measure("Validity", "CW-6", "met", f"{span}, no more than 12 hours{exact}.", pid, hours=hours))
    else:
        ms.append(measure("Validity", "CW-6", "not met", f"{span}, more than the 12 hours of one shift.", pid, hours=hours))
    headline = (f"{pid}: {ptype}, {lower(r['description'])}, on {r['asset_id']} ({r['area']}), {INSTALLATION}, from "
                f"{long_time(r['start_at'])} to {long_time(r['end_at'])}; performing authority "
                f"{who(d, r['performing_authority'])}; status {r['status']}.")
    return {"headline": headline, "rule_measures": ms, "performing_authority": who(d, r["performing_authority"]),
            "gas_tester": who(d, r.get("gas_tester")) if r.get("gas_tester") else None}


CHECK = Check(
    name="permit review", op="permit_review", records="op_permits", path="/permits/{permit_id}/review",
    id_param="permit_id", id_example="PTW-4101", kind="permit to work", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (CONFLICT, ("conflict",)), (MISSING, ("missing", "expired", "not met"))),
    default=READY, unchanged="The permit is unchanged: nothing was authorised, issued or suspended.", build=build,
    case_description=("the performing authority and the gas tester by name; for each isolation point whether it is applied and "
                      "verified; the gas test that counts with its time before the start and its readings against the limits; "
                      "each competence on the start day; the other requested or live permits on the same equipment in an "
                      "overlapping window; the task risk assessment; and the hours the permit runs"),
    who="the area authority", rules_words="the control of work rules CW-1 to CW-6")


def register(app, ctx) -> None:
    register_check(app, ctx.store, CHECK, lambda: ctx.store.settings.energy_today.isoformat())
