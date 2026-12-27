"""Seed of the MES stoppages (Downtime Cause Review): the reason codes, the stoppages of the four weeks before the
company date's week, 2026-W45 to 2026-W48, with one stoppage on the company date itself that falls in the week after,
and the downtime rules DT-1 to DT-4. A week is written YYYY-Wnn and runs seven days from its first day; 2026-W30 is not held.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at

DT_RULES = [
    ("DT-1", "The week",
     "A week runs seven days, from 00:00 on its first day to 23:59 on its last. A stoppage counts in the week in which it "
     "starts, even when it runs on past the end of the week."),
    ("DT-2", "Minutes by cause",
     "The minutes of the stoppages with the same reason code on the same line are added up. At least 120 minutes in the week "
     "is above the limit; exactly 120 is above it. Less is within the limit."),
    ("DT-3", "A stoppage without a reason code",
     "A stoppage the operator closed without a reason code is its own row, and its cause cannot be told. The operator's "
     "words are quoted and judged nowhere."),
    ("DT-4", "The proposal",
     "Any stoppage without a reason code: cannot tell. Otherwise any cause above the limit: causes above the limit to look at. "
     "Otherwise no cause above the limit. The production manager decides which causes to act on; the review changes no "
     "stoppage and no reason code."),
]
LIMIT_MINUTES = 120
REASON_CODES = [
    ("RC-MECH", "mechanical failure"),
    ("RC-ELEC", "electrical failure"),
    ("RC-MAT", "waiting for material"),
    ("RC-CHG", "changeover over standard"),
    ("RC-QUAL", "quality hold"),
    ("RC-TOOL", "tooling"),
]


def stoppages(today: date) -> list[dict]:
    monday = today - timedelta(days=today.weekday())

    def s(sid, line, wc, days_before, clock, minutes, code, words, by, week_starts=monday):
        # days_before counts from the first day of the company date's week, so each stoppage stays in its week
        return {"id": sid, "line_id": line, "work_centre_id": wc, "started_at": at(week_starts, days_before, clock),
                "minutes": minutes, "reason_code": code, "operator_words": words, "closed_by": by}
    return [
        # 2026-W48, 23 Nov to 29 Nov
        s("STP-7101", "LN-11", "WC-111", 7, "06:40", 45, "RC-MECH", "Spindle stalled under load.", "EMP-420"),
        s("STP-7102", "LN-11", "WC-111", 5, "10:15", 50, "RC-MECH", "Spindle stalled again, reset twice.", "EMP-421"),
        s("STP-7103", "LN-11", "WC-112", 3, "13:05", 40, "RC-MECH", "Pallet changer jammed.", "EMP-422"),
        s("STP-7104", "LN-12", "WC-121", 4, "08:00", 35, "RC-MAT", "No impellers at the bench.", "EMP-423"),
        s("STP-7105", "LN-12", "WC-121", 1, "23:40", 25, "RC-MAT", "Waiting for shaft sleeves from stores.", "EMP-424"),
        s("STP-7106", "LN-21", "WC-212", 6, "14:30", 30, "RC-TOOL", "Mould insert cracked.", "EMP-429"),
        s("STP-7107", "LN-21", "WC-212", 2, "09:10", 25, "RC-TOOL", "Ejector pin bent.", "EMP-428"),
        # 2026-W47, 16 Nov to 22 Nov
        s("STP-7111", "LN-21", "WC-211", 14, "07:20", 70, "RC-ELEC", "Mixer drive tripped.", "EMP-427"),
        s("STP-7112", "LN-21", "WC-211", 11, "15:45", 50, "RC-ELEC", "Mixer drive tripped, fuse replaced.", "EMP-428"),
        s("STP-7113", "LN-13", "WC-122", 12, "11:00", 35, "RC-QUAL", "Test rig gauge queried, held for a check.", "EMP-425"),
        # 2026-W46, 9 Nov to 15 Nov
        s("STP-7121", "LN-11", "WC-111", 20, "09:30", 60, "RC-TOOL", "Insert holder worn.", "EMP-420"),
        s("STP-7122", "LN-11", "WC-111", 17, "13:20", 59, "RC-TOOL", "Insert holder replaced.", "EMP-421"),
        s("STP-7123", "LN-22", "WC-221", 18, "10:00", 40, "RC-CHG", "Changeover from GV-50 to GV-80 ran long.", "EMP-430"),
        # 2026-W45, 2 Nov to 8 Nov
        s("STP-7131", "LN-12", "WC-121", 27, "08:30", 90, "RC-MECH", "Press-fit fixture broke.", "EMP-423"),
        s("STP-7132", "LN-12", "WC-121", 24, "14:00", 60, "RC-MECH", "Press-fit fixture slipping.", "EMP-424"),
        s("STP-7133", "LN-21", "WC-212", 25, "14:10", 25, None, "Press stopped, not sure why.", "EMP-429"),
        # the company date's own week, 2026-W49: not a held week
        s("STP-7141", "LN-22", "WC-221", 0, "01:00", 20, "RC-MAT", "Waiting for gate valve bodies.", "EMP-431",
          week_starts=today),
    ]


def week_of(iso: str) -> str:
    year, week, _ = date.fromisoformat(iso[:10]).isocalendar()
    return f"{year}-W{week:02d}"


def held_weeks(today: date) -> list[dict]:
    monday = today - timedelta(days=today.weekday())
    out = []
    for n in range(4, 0, -1):
        start = monday - timedelta(days=7 * n)
        out.append({"id": week_of(start.isoformat()), "starts_on": start.isoformat(),
                    "ends_on": (start + timedelta(days=6)).isoformat()})
    return out


def build_downtime(today: date) -> dict:
    return {
        "mes_dt_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in DT_RULES},
        "mes_reason_codes": {c: {"id": c, "name": n} for c, n in REASON_CODES},
        "mes_stoppages": {x["id"]: x for x in stoppages(today)},
        "mes_downtime_weeks": {w["id"]: w for w in held_weeks(today)},
    }
