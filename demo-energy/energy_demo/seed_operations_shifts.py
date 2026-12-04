"""The operations system's shift logs: for each shift on the Tolland Alpha installation, the permits live at its end, the
overrides in force, the standing alarms, the production for the shift against its target and the events the control
room recorded; with the two permits live in those shifts and the shift handover rules SHR-1 to SHR-5.

Every date is built from the company date. The right answers in scenarios/operations.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

INSTALLATION = "Tolland Alpha"
TOLERANCE_PERCENT = 5

HANDOVER_RULES = [
    ("SHR-1", "Live permits", "Every permit live at the end of a shift is handed over with its end time. A permit whose end "
                              "time has passed by the end of the shift is to be closed or extended by the incoming supervisor."),
    ("SHR-2", "Overrides", "Every override, inhibit or bypass in force is handed over with its expiry date. One that expires "
                           "on or before the day the next shift ends is to be removed or renewed in that shift; one past its "
                           "expiry date is overdue."),
    ("SHR-3", "Standing alarms", "Every alarm standing at the end of a shift is handed over. A standing alarm is acknowledged "
                                 "before the handover."),
    ("SHR-4", "Production", "The production for the shift is handed over against its target. It is below target when it is "
                            "more than 5% under the target; exactly 5% under is within the tolerance. A shift with no target "
                            "recorded has no measure."),
    ("SHR-5", "Events", "Every event the control room records in a shift names the incident report it was raised under."),
]


def live_permits(today: date) -> dict:
    def permit(pid, asset, area, what, pa, start, end):
        return {"id": pid, "permit_type": "cold work", "installation": INSTALLATION, "asset_id": asset, "area": area,
                "description": what, "performing_authority": pa, "gas_tester": None, "start_at": start, "end_at": end,
                "isolations": [], "gas_tests": [], "task_risk_assessment": None, "status": "live", "requested_at": start}

    return {p["id"]: p for p in [
        permit("PTW-4121", "AST-2208", "wellbay", "Change the pressure gauge on the well TA-05 wing valve", "PER-3003",
               at(today, 0, "06:30"), at(today, -1, "12:00")),
        permit("PTW-4122", "AST-2204", "production deck", "Fit the new nameplate to pressure safety valve PSV-114", "PER-3001",
               at(today, 1, "20:00"), at(today, 0, "06:00")),
    ]}


def shift_logs(today: date) -> dict:
    def alarm(tag, what, days_ago, clock, acknowledged):
        return {"tag": tag, "description": what, "raised_at": at(today, days_ago, clock), "acknowledged": acknowledged}

    def event(days_ago, clock, what, report=None):
        return {"at": at(today, days_ago, clock), "event": what, "incident_report": report}

    def log(sid, shift, start_days_ago, start, end_days_ago, end, *, permits=(), overrides=(), alarms=(), target=None,
            actual=None, events=(), no_target=None):
        return {"id": sid, "installation": INSTALLATION, "shift": shift, "starts_at": at(today, start_days_ago, start),
                "ends_at": at(today, end_days_ago, end), "permits_live": list(permits), "overrides_in_force": list(overrides),
                "standing_alarms": list(alarms),
                "production": {"target_bbl": target, "actual_bbl": actual, "note": no_target},
                "events": list(events)}

    return {s["id"]: s for s in [
        log("SHL-1301", "day", 0, "07:00", 0, "19:00", permits=["PTW-4121"], overrides=["SOV-1211"],
            alarms=[alarm("TAH-2104", "export cooler high temperature", 0, "15:10", True)], target=6000, actual=5700,
            events=[event(0, "11:20", "Oil was seen again at the export pump P-201 seal and the pump was stopped",
                          "IR-9103")]),
        log("SHL-1302", "night", 1, "19:00", 0, "07:00", permits=["PTW-4122"], overrides=["SOV-1212"],
            alarms=[alarm("LAH-2207", "closed drain drum high level", 0, "02:40", False)], target=6000, actual=5800),
        log("SHL-1303", "day", 1, "07:00", 1, "19:00", overrides=["SOV-1221"], target=6000, actual=4800,
            events=[event(1, "13:15", "A sheen of oil was seen on the sea below the produced water caisson")]),
        log("SHL-1304", "night", 2, "19:00", 1, "07:00", overrides=["SOV-1242"], actual=5100,
            no_target="No target was set for the shift after the restart of well TA-07."),
    ]}


def build(today: date) -> dict:
    return {
        "op_shift_logs": shift_logs(today),
        "op_handover_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in HANDOVER_RULES},
    }
