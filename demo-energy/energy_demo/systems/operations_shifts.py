"""Operations, part 4: the handover of a shift on the Tolland Alpha installation against the shift handover rules SHR-1 to
SHR-5 (Installation Shift Handover).

For a shift log the system reads each permit live at the end of the shift, each override in force, each standing alarm,
the production for the shift against its target and each event the control room recorded, and marks what the incoming
supervisor must act on: a permit past its end time, an override expiring in the next shift or overdue, an alarm not
acknowledged, production below target and an event with no incident report. The log is of the end of the shift: a permit
closed or an override removed or renewed after it keeps its standing, and the sentence adds who did it and when.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import clock, days_between, long_date, long_time
from ..seed_operations_shifts import TOLERANCE_PERCENT
from .operations_overrides import decision_said, find_override
from .operations_permits import closure_said
from .shared import Check, measure, num, register_check

SILENT = "for the incoming supervisor, the handover rules are silent"
ACT = "for the incoming supervisor, items to act on at the start of the shift"
ORDER = "for the incoming supervisor, everything carried over in order"
MARKS = ("carried over", "on target", "past its end", "expires next shift", "overdue", "unacknowledged", "below target",
         "no report", "rules silent")


def build(d: dict, r: dict, today: str) -> dict:
    ends = r["ends_at"]
    next_ends = (datetime.fromisoformat(ends) + timedelta(hours=12)).isoformat(timespec="minutes")
    ms = []
    for pid in r["permits_live"]:
        p = d["op_permits"][pid]
        item = f"permit {pid}"
        what = p["description"][0].lower() + p["description"][1:]
        closed = closure_said(d, p)
        said = f"The {p['permit_type']} permit to {what}, performing authority {p['performing_authority']}"
        if p["end_at"] < ends:
            ms.append(measure(item, "SHR-1", "past its end", f"{said}. Its end time, {long_time(p['end_at'])}, passed before the "
                              f"end of the shift at {clock(ends)}, and it {'was still live then' if closed else 'is still live'}."
                              f"{closed}", pid, end_at=p["end_at"]))
        else:
            ms.append(measure(item, "SHR-1", "carried over", f"{said}. Live to {long_time(p['end_at'])}.{closed}", pid,
                              end_at=p["end_at"]))
    for oid in r["overrides_in_force"]:
        register, o = find_override(d, oid)
        since = decision_said(d, o)
        item = f"override {oid}"
        said = f"The {o['kind']} of {o['tag']}, {register['area']}, for {o['reason']}"
        if o["expires_on"] < ends[:10]:
            late = days_between(o["expires_on"], ends[:10])
            ms.append(measure(item, "SHR-2", "overdue", f"{said}, expired on {long_date(o['expires_on'])}, {late} days before "
                              f"the end of the shift, and {'was still in force then' if since else 'is still in force'}."
                              f"{since}", oid, expires_on=o["expires_on"]))
        elif o["expires_on"] <= next_ends[:10]:
            ms.append(measure(item, "SHR-2", "expires next shift", f"{said}, expires on {long_date(o['expires_on'])}, the day "
                              f"the next shift ends ({long_time(next_ends)}): it is to be removed or renewed in that shift.{since}",
                              oid, expires_on=o["expires_on"]))
        else:
            ms.append(measure(item, "SHR-2", "carried over", f"{said}, in force to {long_date(o['expires_on'])}.{since}", oid,
                              expires_on=o["expires_on"]))
    for a in r["standing_alarms"]:
        item = f"alarm {a['tag']}"
        said = f"The {a['description']} alarm, raised on {long_time(a['raised_at'])}, is standing at the end of the shift"
        if a["acknowledged"]:
            ms.append(measure(item, "SHR-3", "carried over", f"{said} and is acknowledged.", r["id"]))
        else:
            ms.append(measure(item, "SHR-3", "unacknowledged", f"{said} and is not acknowledged.", r["id"]))
    prod = r["production"]
    if prod["target_bbl"] is None:
        ms.append(measure("production", "SHR-4", "rules silent", f"{num(prod['actual_bbl'])} barrels of oil were produced in "
                          f"the shift and no target is recorded: the rules give no measure. {prod['note'] or ''}".strip(),
                          r["id"], actual_bbl=prod["actual_bbl"]))
    else:
        short = prod["target_bbl"] - prod["actual_bbl"]
        pct = Decimal(short * 100) / Decimal(prod["target_bbl"])
        shown = pct.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        said = f"{num(prod['actual_bbl'])} barrels of oil against a target of {num(prod['target_bbl'])}"
        if pct > TOLERANCE_PERCENT:
            ms.append(measure("production", "SHR-4", "below target", f"{said}: {num(short)} barrels, {shown}%, under the target, "
                              f"more than the {TOLERANCE_PERCENT}% tolerance.", r["id"], percent_under=float(shown)))
        else:
            exact = f" Exactly {TOLERANCE_PERCENT}% under is within the tolerance." if pct == TOLERANCE_PERCENT else ""
            under = f"{num(short)} barrels, {shown}%, under the target" if short > 0 else "at or over the target"
            ms.append(measure("production", "SHR-4", "on target", f"{said}: {under}, within the {TOLERANCE_PERCENT}% "
                              f"tolerance.{exact}", r["id"], percent_under=float(shown)))
    for e in r["events"]:
        item = f"event at {clock(e['at'])}"
        if e["incident_report"]:
            ms.append(measure(item, "SHR-5", "carried over", f"{e['event']}, recorded on {long_time(e['at'])} under incident "
                              f"report {e['incident_report']}.", e["incident_report"]))
        else:
            ms.append(measure(item, "SHR-5", "no report", f"{e['event']}, recorded on {long_time(e['at'])}, names no incident "
                              "report.", r["id"]))
    headline = (f"{r['id']}: the {r['shift']} shift on {r['installation']}, {long_time(r['starts_at'])} to "
                f"{long_time(ends)}; the next shift ends on {long_time(next_ends)}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="shift handover", op="shift_handover", records="op_shift_logs", path="/shift-logs/{shift_id}/handover",
    id_param="shift_id", id_example="SHL-1301", kind="shift log", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)),
               (ACT, ("past its end", "expires next shift", "overdue", "unacknowledged", "below target", "no report"))),
    default=ORDER, unchanged="Nothing was closed, removed or acknowledged: no permit, override or alarm was changed.",
    build=build,
    case_description=("for each permit live at the end of the shift its end time, for each override in force its expiry date "
                      "against the next shift, each standing alarm and whether it is acknowledged, the production against "
                      "its target, and each event recorded with its incident report"),
    who="the incoming supervisor", rules_words="the shift handover rules SHR-1 to SHR-5")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/handover-rules", "get_handover_rules", "Get the shift handover rules SHR-1 to SHR-5",
         "Read the shift handover rules SHR-1 to SHR-5, each with its id, title and words. It judges no shift: the "
         "handover read of a shift log does that.")
    def get_handover_rules():
        return listing(list(st.data["op_handover_rules"].values()), sentence="The handover rules are SHR-1 to SHR-5.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
