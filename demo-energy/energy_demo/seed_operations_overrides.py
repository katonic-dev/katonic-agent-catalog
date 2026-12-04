"""The operations system's override and inhibit registers: for each area of the Tolland Alpha installation, the overrides,
inhibits and bypasses in force on its safety systems, each with who authorised it, its risk assessment, the compensating
measures and its expiry date; and the safety system override rules SBR-1 to SBR-5.

Every date is built from the company date. The right answers in scenarios/operations.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, d_ahead

COVERED_SYSTEMS = ("safety instrumented function", "fire and gas detector", "emergency shutdown valve")

OVERRIDE_RULES = [
    ("SBR-1", "Authorisation", "Every override, inhibit or bypass of a safety system is authorised by an area authority whose "
                               "competence is in date on the day it is applied."),
    ("SBR-2", "Risk assessment", "Every override names the risk assessment it was applied under."),
    ("SBR-3", "Compensating measures", "Every override records at least one compensating measure in place while it stands."),
    ("SBR-4", "Expiry", "Every override has an expiry date and is removed by it. It is in date on its expiry date; after it, "
                        "an override still in the register is overdue."),
    ("SBR-5", "Systems covered", "These rules cover safety instrumented functions, fire and gas detectors and emergency "
                                 "shutdown valves, and no other system."),
]


def registers(today: date) -> dict:
    def ov(oid, system, tag, kind, applied_days_ago, by, ra, measures, expires, reason):
        return {"id": oid, "system": system, "tag": tag, "kind": kind, "applied_at": at(today, applied_days_ago, "07:30"),
                "reason": reason, "authorised_by": by, "risk_assessment": ra, "compensating_measures": measures,
                "expires_on": expires}

    def reg(rid, area, overrides):
        return {"id": rid, "installation": "Tolland Alpha", "area": area, "overrides": overrides}

    return {r["id"]: r for r in [
        reg("SOR-1201", "production deck", [
            ov("SOV-1211", "safety instrumented function", "PSHH-1102 separator V-110 high-high pressure trip", "override", 2,
               "PER-3002", "TRA-4211", ["an operator stands at the local panel", "the separator pressure is watched on the "
                                        "control room trend every 15 minutes"], d_ahead(today, 2), "a transmitter replacement"),
            ov("SOV-1212", "fire and gas detector", "GD-114 gas detector at the export pumps", "inhibit", 1, "PER-3002",
               "TRA-4212", ["a portable gas detector is worn by the crew at the pumps"], d_ago(today, 0), "a calibration"),
        ]),
        reg("SOR-1202", "wellbay", [
            ov("SOV-1221", "emergency shutdown valve", "ESDV-301 well TA-03 wing valve", "bypass", 9, "PER-3002", "TRA-4221",
               ["the well is watched from the control room"], d_ago(today, 3), "a valve actuator repair"),
            ov("SOV-1222", "safety instrumented function", "PSLL-3104 well TA-07 low-low flowline pressure trip", "override", 1,
               "PER-3005", "TRA-4222", ["an operator checks the flowline every hour"], d_ahead(today, 5),
               "the start-up of well TA-07"),
        ]),
        reg("SOR-1203", "utilities deck", [
            ov("SOV-1231", "fire and gas detector", "FD-220 flame detector at the fuel gas skid", "inhibit", 2, "PER-3002",
               "TRA-4231", [], d_ahead(today, 4), "a cleaning of the detector lens"),
            ov("SOV-1232", "safety instrumented function", "LSHH-2207 closed drain drum high-high level trip", "override", 1,
               "PER-3002", None, ["the drum level is dipped every two hours"], d_ahead(today, 3), "a level switch test"),
        ]),
        reg("SOR-1204", "process module", [
            ov("SOV-1241", "emergency shutdown valve", "ESDV-110 separator V-110 inlet valve", "bypass", 1, "PER-3002",
               "TRA-4241", ["the inlet manual valve is manned"], d_ahead(today, 1), "a partial stroke test"),
            ov("SOV-1242", "process alarm", "PAH-1120 separator V-110 high pressure alarm", "inhibit", 3, "PER-3002",
               "TRA-4242", ["the pressure is watched on the control room trend"], d_ahead(today, 6), "a nuisance alarm"),
        ]),
    ]}


def build(today: date) -> dict:
    return {
        "op_override_registers": registers(today),
        "op_override_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in OVERRIDE_RULES},
    }
