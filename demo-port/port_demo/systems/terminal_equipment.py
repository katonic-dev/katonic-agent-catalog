"""Terminal, the equipment groups with their hour meters and the maintenance rules EM-1 to EM-6 (Equipment Maintenance Due
Check), registered on the terminal app by terminal.build.

For each crane or vehicle of a group the system takes the hour meter reading minus the reading at the last service, sets it
against the maintenance schedule's interval for the kind, and marks it not due, due (50 hours or fewer left; exactly on the
interval is due, not overdue), overdue (past the interval), cannot tell (a reading more than 7 days old) or rules silent (a
kind the schedule does not hold). The check is saved as a draft. Nothing here books a service or takes equipment out of use.
"""

from __future__ import annotations

from ..common import Ctx
from ..seed_common import days_between, long_date
from ..seed_terminal_equipment import DUE_WITHIN_HOURS, INTERVALS, MAINTENANCE_PLANNER, STALE_AFTER_DAYS
from .checks_shared import CheckSpec, register_check
from .terminal_shared import measure

OVERDUE = "for the maintenance planner, overdue equipment first"
COMPLETE = "for the maintenance planner, records to complete first"
DUE = "for the maintenance planner, equipment to book for service"
NOTHING = "for the maintenance planner, nothing due"


def hours(n: int) -> str:
    return f"{n:,} hours"


def worked(d: dict, g: dict) -> dict:
    today = d["_today"]
    rows = []
    for e in g.get("equipment", []):
        item = f"{e['equipment_id']} {e['kind']}"
        since = e["hour_meter"] - e["last_service_hours"]
        read = (f"Hour meter {e['hour_meter']:,} read {long_date(e['read_on'])}; last service at {e['last_service_hours']:,} "
                f"on {long_date(e['last_service_on'])}")
        age = days_between(e["read_on"], today)
        interval = INTERVALS.get(e["kind"])
        if interval is None:
            rows.append(measure("EM-6", "rules silent", f"{read}: {hours(since)} since service; the maintenance schedule "
                                f"holds no interval for a {e['kind']}.", "the maintenance schedule", item=item))
            continue
        if age > STALE_AFTER_DAYS:
            rows.append(measure("EM-5", "cannot tell", f"{read}: the reading is {age} days old, more than {STALE_AFTER_DAYS}, "
                                "so whether it is due cannot be told.", "the hour meter readings", item=item))
            continue
        left = interval - since
        base = f"{read}: {hours(since)} since service against an interval of {hours(interval)}"
        if since > interval:
            rows.append(measure("EM-2; EM-4", "overdue", f"{base}, {hours(since - interval)} past it.",
                                "the hour meter readings and the schedule", item=item))
        elif left <= DUE_WITHIN_HOURS:
            words = ": exactly on the interval, due, not overdue." if left == 0 else f", {hours(left)} left."
            rows.append(measure("EM-2; EM-3", "due", base + words, "the hour meter readings and the schedule", item=item))
        else:
            rows.append(measure("EM-1; EM-2; EM-3", "not due", f"{base}, {hours(left)} left.",
                                "the hour meter readings and the schedule", item=item))
    kinds = sorted({e["kind"] for e in g.get("equipment", []) if e["kind"] in INTERVALS})
    reads = sorted(e["read_on"] for e in g.get("equipment", []))
    totals = (f"Hour meters read from {long_date(reads[0])} to {long_date(reads[-1])}; the schedule's interval "
              + "; ".join(f"{k} {hours(INTERVALS[k])}" for k in kinds) + ".")
    headline = f"{g['id']}: {g['name']}, {len(g.get('equipment', []))} items, as at {long_date(today)}."
    return {"headline": headline, "as_at_written_out": long_date(today), "totals_sentence": totals, "rule_measures": rows}


def register(app, ctx: Ctx) -> None:
    today = ctx.settings.port_today.isoformat()

    def with_today(d: dict, g: dict) -> dict:
        return worked({**d, "_today": today}, g)

    register_check(app, ctx, CheckSpec(
        model="MaintenanceDueCheck", system_words="terminal system", table="tm_equipment_groups",
        rules_table="tm_equipment_rules", kind="equipment group", kinds="equipment groups", example="EQG-5501",
        base="/equipment-groups", rules_path="/maintenance-rules", param="group_id", check_path="maintenance-check",
        saves_path="maintenance-checks",
        ops={"rules": "get_maintenance_rules", "list": "list_equipment_groups", "get": "get_equipment_group",
             "check": "get_equipment_maintenance_check", "drafts": "list_equipment_maintenance_checks",
             "save": "save_equipment_maintenance_check"},
        rule_ids="EM-1 to EM-6", draft_words="equipment maintenance check",
        marks=("not due", "due", "overdue", "cannot tell", "rules silent"),
        order=((OVERDUE, ("overdue",)), (COMPLETE, ("cannot tell", "rules silent")), (DUE, ("due",))), default=NOTHING,
        decides=f"{MAINTENANCE_PLANNER[0].upper()}{MAINTENANCE_PLANNER[1:]} decides what is serviced and what is taken out of use.",
        nothing_done="No service was booked and no equipment was taken out of use.",
        worked=with_today, extra_rules={"intervals_in_hours": INTERVALS, "due_within_hours": DUE_WITHIN_HOURS,
                                        "reading_too_old_after_days": STALE_AFTER_DAYS},
        held_words=("the group's name and each crane or vehicle with its id, its kind, the hour meter reading and the day "
                    "read, and the reading and the day of its last service"),
        worked_words=("a headline sentence naming the group and the operator date; totals_sentence, the days the hour meters "
                      "were read and the schedule's interval for each kind"),
    ))
