"""Seed of the MES shift logs (Production Shift Handover): the shifts SFT-3101 to SFT-3105 (SFT-3199 is not held), each
with the output of each line of its plant against plan, any stoppage still open at the end of the shift and the
supervisor's handover words, the quality holds on the lines, and the handover rules SH-1 to SH-4.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

SH_RULES = [
    ("SH-1", "Output against plan",
     "Each line's output is set against its plan for the shift. At least 95 per cent of plan is on plan; exactly 95 per "
     "cent is on plan. Less is behind plan. A line with no count recorded cannot be told."),
    ("SH-2", "A line stopped",
     "A line with a stoppage still open at the end of the shift is stopped, whatever its output."),
    ("SH-3", "Quality holds",
     "Each quality hold on a line of the plant that is open at the end of the shift is carried over. A hold released "
     "before the end of the shift is not."),
    ("SH-4", "The proposal",
     "Any line stopped: a line stopped to pick up. Otherwise a line that cannot be told: cannot tell. Otherwise any line "
     "behind plan: lines behind plan. Otherwise any hold: holds to carry over. Otherwise every line on plan. The incoming "
     "shift supervisor decides what the shift picks up first; the handover changes no count, stoppage or hold."),
]
ON_PLAN_PERCENT = 95


def shifts(today: date) -> list[dict]:
    def line(lid, planned, made, stopped_at=None, words=""):
        return {"line_id": lid, "planned": planned, "made": made,
                "open_stoppage": {"started_at": stopped_at, "words": words} if stopped_at else None}

    def sft(sid, plant, shift, starts, ends, sup, nxt, lines, words):
        return {"id": sid, "plant_id": plant, "shift": shift, "starts_at": starts, "ends_at": ends, "supervisor": sup,
                "handed_to": nxt, "lines": lines, "handover_words": words}
    return [
        sft("SFT-3101", "PLT-1", "early", at(today, 0, "06:00"), at(today, 0, "14:00"), "EMP-403", "EMP-404",
            [line("LN-11", 120, 118), line("LN-12", 40, 38), line("LN-13", 40, 41)],
            "Steady shift. Lathe insert changed at 10:00."),
        sft("SFT-3102", "PLT-1", "late", at(today, 1, "14:00"), at(today, 1, "22:00"), "EMP-404", "EMP-403",
            [line("LN-11", 120, 100), line("LN-12", 40, 40), line("LN-13", 40, 39)],
            "Lathe spindle stalled twice; reset each time."),
        sft("SFT-3103", "PLT-2", "early", at(today, 0, "06:00"), at(today, 0, "14:00"), "EMP-405", "EMP-402",
            [line("LN-21", 300, 210, at(today, 0, "13:20"), "Moulding press lower platen not reaching temperature."),
             line("LN-22", 60, 58)],
            "Press down since 13:20, maintenance called."),
        sft("SFT-3104", "PLT-2", "late", at(today, 1, "14:00"), at(today, 1, "22:00"), "EMP-402", "EMP-405",
            [line("LN-21", 300, None), line("LN-22", 60, 61)],
            "Count terminal on the moulding line was down for the shift."),
        sft("SFT-3105", "PLT-1", "night", at(today, 1, "22:00"), at(today, 0, "06:00"), "EMP-404", "EMP-403",
            [line("LN-11", 100, 101), line("LN-12", 30, 30), line("LN-13", 30, 29)],
            "Quiet night. Test rig hoses still quarantined."),
    ]


def holds(today: date) -> list[dict]:
    def h(hid, line_id, raised_at, words, by, released_at=None):
        return {"id": hid, "line_id": line_id, "raised_at": raised_at, "words": words, "raised_by": by,
                "released_at": released_at, "status": "released" if released_at else "open"}
    return [
        h("HLD-3301", "LN-22", at(today, 2, "10:00"), "Gate valve bodies from one delivery held for a bore check.", "EMP-407"),
        h("HLD-3302", "LN-13", at(today, 4, "16:30"), "Test rig supply hoses quarantined after the burst.", "EMP-406",
          released_at=at(today, 0, "09:00")),
        h("HLD-3303", "LN-11", at(today, 3, "09:00"), "Drive shafts held for a run-out check.", "EMP-406",
          released_at=at(today, 1, "20:00")),
    ]


def build_shift(today: date) -> dict:
    return {
        "mes_sh_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SH_RULES},
        "mes_shifts": {x["id"]: x for x in shifts(today)},
        "mes_holds": {x["id"]: x for x in holds(today)},
    }
