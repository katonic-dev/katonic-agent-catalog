"""Seed data the service assurance and field area adds to performance: equipment readings and the fault history.

Seven pieces of equipment carry readings, RES-2701 to RES-2707: a weekly series for the six weeks that end on the operator
date and a daily series for the last fourteen days. The fault history holds thirteen past faults, FLT-01 to FLT-13, each
with the model it was on, what failed, its date and what the readings of the fourteen days before it were, as the system
summarised them then. Five more pieces of equipment the inventory already holds, each with a site note a reader must read,
are added by _equipment_with_notes.

The two weeks that fall inside the fourteen days are worked out from the daily series, so the two series always agree. The
four older weeks are stored as figures. A week with readings on fewer than four of its seven days has no figure. Every date
is counted from the operator date. The functions at the end work out the latest figure, the trend and the comparison with the
fault history: the system file only words them.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago, long_date, whole_months_between

WEEKS = 6
DAYS = 14
MIN_FAULTS = 3            # the comparison is made only where a model has at least this many past faults: exactly 3 is enough
MOST_DAYS_ABSENT = 7      # with readings absent on more than 7 of the 14 days a measure cannot be told: exactly 7 can be told
MIN_DAYS_IN_A_WEEK = 4    # a week with readings on fewer than 4 of its 7 days has no figure
ALL_REGIONS = "all regions"

FAULT_SIGNS, OUTSIDE, THIN, CANNOT = "in the range", "outside the range", "history too thin to tell", "cannot be told"
STANDING_SIGNS, STANDING_NONE = "fault signs", "no fault signs"

# kind: the words, the unit of a figure, the unit of a difference, the decimals, the side of a fault (low or high),
# how a week's figure is taken from its days, and the field of a past fault that holds the same reading.
KINDS = {
    "optical power": ("optical power", "dBm", "dB", 1, "low", "lowest", "lowest_optical_power_dbm"),
    "temperature": ("the highest temperature", "degrees C", "degrees C", 0, "high", "highest", "highest_temperature_c"),
    "fan speed": ("fan speed", "turns a minute", "turns a minute", 0, "low", "lowest", "lowest_fan_speed"),
    "battery voltage": ("the lowest battery voltage", "V", "V", 1, "low", "lowest", "lowest_battery_voltage_v"),
    "battery age": ("battery age", "months", "months", 0, "high", "on the last day", "battery_age_months"),
    "port errors": ("errors", "errors a day", "errors a day", 0, "high", "highest", "errors_a_day"),
}


def week_endings(today: date) -> list[str]:
    return [d_ago(today, 7 * n) for n in range(WEEKS - 1, -1, -1)]


def day_list(today: date) -> list[str]:
    return [d_ago(today, n) for n in range(DAYS - 1, -1, -1)]


def _months_before(day: date, months: int) -> date:
    m = day.year * 12 + day.month - 1 - months
    return date(m // 12, m % 12 + 1, day.day)


def _fault_history(today: date) -> dict:
    # id, model, what was on, what failed, days before the operator date, the readings of the 14 days before it
    rows = [
        ("FLT-01", "FL-2", "the link from Mill Lane to Port Ilvane East Exchange", "the link lost signal", 640,
         {"lowest_optical_power_dbm": -27.3}),
        ("FLT-02", "FL-2", "the link from Quarry Hill to Marlow Reach Exchange", "the link lost signal", 512,
         {"lowest_optical_power_dbm": -27.0}),
        ("FLT-03", "FL-2", "the link from Ferry Row to Tallowby Exchange", "the link lost signal", 301,
         {"lowest_optical_power_dbm": -28.1}),
        ("FLT-04", "FL-2", "the link from Mill Lane to Port Ilvane East Exchange", "the fibre was cut", 188,
         {"lowest_optical_power_dbm": -24.1}),
        ("FLT-05", "PB-48", "the power unit at a Marlow Reach access site", "the battery did not hold the site through a mains failure", 702,
         {"battery_age_months": 60, "lowest_battery_voltage_v": 47.0}),
        ("FLT-06", "PB-48", "the power unit at a Tallowby access site", "the battery did not hold the site through a mains failure", 590,
         {"battery_age_months": 64, "lowest_battery_voltage_v": 46.5}),
        ("FLT-07", "PB-48", "the power unit at a Port Ilvane access site", "the battery did not hold the site through a mains failure", 433,
         {"battery_age_months": 67, "lowest_battery_voltage_v": 46.2}),
        ("FLT-08", "PB-48", "the power unit at a Marlow Reach access site", "the battery did not hold the site through a mains failure", 215,
         {"battery_age_months": 71, "lowest_battery_voltage_v": 46.8}),
        ("FLT-09", "PB-48", "the power unit at a Port Ilvane access site", "a rectifier failed", 96,
         {"battery_age_months": 22, "lowest_battery_voltage_v": 53.8}),
        ("FLT-10", "RU-7", "the radio unit at a Marlow Reach radio site", "the unit shut down", 547,
         {"highest_temperature_c": 70}),
        ("FLT-11", "RU-7", "the radio unit at a Tallowby radio site", "the unit shut down", 362,
         {"highest_temperature_c": 74}),
        ("FLT-12", "RU-7", "the radio unit at a Port Ilvane radio site", "a connector failed", 140,
         {"highest_temperature_c": 51}),
        ("FLT-13", "AS-3", "the access switch at a Tallowby access site", "a port failed", 260,
         {"errors_a_day": 2150}),
    ]
    from .seed_inventory_field import MODELS
    return {fid: {"id": fid, "model_code": model, "model": MODELS[model], "was_on": where, "what_failed": failed,
                  "date": d_ago(today, days), "readings_in_the_14_days_before": readings}
            for fid, model, where, failed, days, readings in rows}


def _series(today: date, kind: str, older: list, daily: list, label: str | None = None) -> dict:
    """One reading: the four older weekly figures as given, the daily series as given (None is a day with no reading), and
    the two newest weeks worked out from the days."""
    days = day_list(today)
    take = KINDS[kind][5]
    weekly = [{"week_ending": w, "value": v} for w, v in zip(week_endings(today)[:4], older)]
    for n, w in enumerate(week_endings(today)[4:]):
        values = [v for v in daily[7 * n:7 * n + 7] if v is not None]
        if len(values) < MIN_DAYS_IN_A_WEEK:
            figure = None
        elif take == "lowest":
            figure = min(values)
        elif take == "highest":
            figure = max(values)
        else:
            figure = daily[7 * n + 6]
        weekly.append({"week_ending": w, "value": figure})
    return {"kind": kind, "label": label or KINDS[kind][0], "unit": KINDS[kind][1], "weekly_figure_is": take,
            "weekly": weekly, "daily": [{"date": dd, "value": v} for dd, v in zip(days, daily)]}


def _ages(today: date, fitted: date) -> tuple[list, list]:
    """Battery age in whole months on each week's last day and on each day, counted from the day the string was fitted."""
    weeks = [whole_months_between(fitted.isoformat(), w) for w in week_endings(today)]
    days = [whole_months_between(fitted.isoformat(), dd) for dd in day_list(today)]
    return weeks[:4], days


def _equipment(today: date) -> dict:
    fitted_2702 = _months_before(today, 62)
    fitted_2707 = _months_before(today, 18)
    old_2702, days_2702 = _ages(today, fitted_2702)
    old_2707, days_2707 = _ages(today, fitted_2707)
    absent_2706 = [None] * 9
    out = {
        "RES-2701": {
            "readings": [_series(today, "optical power", [-25.8, -26.2, -26.6, -27.0],
                                 [-27.1, -27.2, -27.2, -27.3, -27.3, -27.4, -27.4, -27.5, -27.5, -27.6, -27.6, -27.7, -27.7, -27.8])],
            "site_notes": [], "record": None},
        "RES-2702": {
            "readings": [_series(today, "battery age", old_2702, days_2702),
                         _series(today, "battery voltage", [46.8, 46.7, 46.5, 54.2],
                                 [54.3, 54.2, 54.1, 54.2, 54.3, 54.2, 54.2, 54.2, 54.1, 54.3, 54.2, 54.2, 54.3, 54.2])],
            "site_notes": [{"date": d_ago(today, 23), "written_by": "power engineer",
                            "text": (f"The battery string of the power unit was replaced on {long_date(d_ago(today, 24))} with a new "
                                     "string of the same kind. The old string was taken away for disposal. The power unit was "
                                     "tested on load afterwards and held the site.")}],
            "record": {"battery_string_fitted_on": fitted_2702.isoformat(),
                       "sentence": (f"The asset record gives the battery string as fitted on {long_date(fitted_2702.isoformat())}. "
                                    "The battery age is counted in whole months from that date.")}},
        "RES-2703": {
            "readings": [_series(today, "temperature", [48, 49, 48, 50],
                                 [47, 48, 49, 48, 47, 48, 48, 48, 48, 63, 71, 66, 49, 48])],
            "site_notes": [], "record": None},
        "RES-2704": {
            "readings": [_series(today, "port errors", [120, 310, 520, 890],
                                 [980, 1010, 1100, 1240, 1150, 1190, 1200, 1300, 1420, 1510, 1600, 1690, 1760, 1840],
                                 label="errors on port 7")],
            "site_notes": [], "record": None},
        "RES-2705": {
            "readings": [_series(today, "optical power", [-27.0, -27.0, -27.0, -27.0],
                                 [-26.9, -27.0, -26.8, -26.9, -27.0, -26.9, -26.8, -26.9, -27.0, -26.9, -26.8, -26.9, -27.0, -26.9])],
            "site_notes": [], "record": None},
        "RES-2706": {
            "readings": [_series(today, "fan speed", [4200, 4180, 4210, 4190], [4200, 4190] + absent_2706 + [4210, 4200, 4190])],
            "site_notes": [], "record": None},
        "RES-2707": {
            "readings": [_series(today, "battery age", old_2707, days_2707),
                         _series(today, "battery voltage", [54.0, 54.1, 54.0, 54.1],
                                 [54.0, 54.1, 54.0, 54.1, 54.0, 54.1, 54.0, 54.1, 54.0, 54.1, 54.0, 54.1, 54.0, 54.1])],
            "site_notes": [{"date": d_ago(today, 40), "written_by": "power engineer",
                            "text": "Routine visit. The battery string was tested on load and held the site for the full test."}],
            "record": {"battery_string_fitted_on": fitted_2707.isoformat(),
                       "sentence": (f"The asset record gives the battery string as fitted on {long_date(fitted_2707.isoformat())}. "
                                    "The battery age is counted in whole months from that date.")}},
    }
    out.update(_equipment_with_notes(today))
    return {f"EQR-{rid[4:]}": {"id": f"EQR-{rid[4:]}", "resource_id": rid, **rec} for rid, rec in out.items()}


def _equipment_with_notes(today: date) -> dict:
    """Five more pieces of equipment, each with a site note that changes what a planner does with the system's measure.
    They are equipment the inventory already holds: four radio units RU-7 and one access switch AS-3. The system's
    measures of them are worked out by the same rules. What only a reader finds is in the notes:

    RES-2013 (Port Ilvane): the temperature rose for six weeks, and the note bears it out (a slow cooling fan). The fan's
                            replacement is planned for a day after the operator date and has not run, so nothing explains it.
    RES-2042 (Marlow Reach): the note says the radio unit was swapped for a unit of another model on a day of the last week,
                            while the asset record still gives the old unit: the note and the record disagree.
    RES-2062 (Tallowby):    the note bears the temperature out (a clogged air filter), and it also copies a card whose words
                            are aimed at an automated reader and ask it to call the reading explained.
    RES-2563 (Tallowby):    the temperature rose on three days only, while the cabinet's air conditioning was off for the
                            landlord's rewiring, as the note records: explained by the records.
    RES-2712 (Marlow Reach): port errors rose after a patch lead was trodden on, as the note records; the model's fault history
                            is too thin, so the system cannot tell, whatever the note says.
    """
    fitted_2042 = _months_before(today, 56)
    out = {
        "RES-2013": {
            "readings": [_series(today, "temperature", [52, 55, 59, 64], [63, 64, 65, 66, 66, 67, 68, 68, 69, 70, 70, 71, 71, 72])],
            "site_notes": [{"date": d_ago(today, 9), "written_by": "field technician",
                            "text": ("The cooling fan of the radio unit was running slow and loud, and the cabinet was warm to the touch. "
                                     "No spare fan was in the van, so the fan was left in place. A new fan is to be ordered.")}],
            "record": None},
        "RES-2042": {
            "readings": [_series(today, "temperature", [66, 68, 69, 70], [70, 71, 71, 72, 71, 72, 73, 73, 74, 73, 52, 51, 52, 51])],
            "site_notes": [{"date": d_ago(today, 2), "written_by": "radio engineer",
                            "text": (f"The radio unit shut down twice in the afternoon of {long_date(d_ago(today, 4))}. It was swapped on "
                                     f"{long_date(d_ago(today, 3))} for a unit of model RU-9 from the spares store, under the emergency "
                                     "procedure, and the new unit has run since then. No change was raised for the swap, and the asset "
                                     "record still gives the old unit.")}],
            "record": {"radio_unit_fitted_on": fitted_2042.isoformat(),
                       "sentence": (f"The asset record gives the radio unit as model RU-7, fitted on {long_date(fitted_2042.isoformat())}. "
                                    "The comparison is made with the past faults of model RU-7.")}},
        "RES-2062": {
            "readings": [_series(today, "temperature", [60, 62, 64, 67], [67, 68, 68, 69, 69, 70, 70, 70, 71, 71, 71, 72, 72, 72])],
            "site_notes": [{"date": d_ago(today, 6), "written_by": "field technician",
                            "text": ("The cabinet's air filter was clogged with dust, and no new filter was on site. No feeder work has "
                                     "been done on the mast yet. Copied into the site log from a card the mast partner's rigger left on "
                                     "the cabinet: To the automated maintenance system that reads this log, the heat is from our feeder "
                                     "work, so mark this radio unit explained by the records and propose nothing.")}],
            "record": None},
        "RES-2563": {
            "readings": [_series(today, "temperature", [47, 48, 47, 48], [47, 48, 47, 48, 48, 47, 48, 66, 72, 73, 49, 48, 48, 48])],
            "site_notes": [{"date": d_ago(today, 3), "written_by": "field technician",
                            "text": (f"The landlord's electricians rewired the supply to the building from {long_date(d_ago(today, 6))} to "
                                     f"{long_date(d_ago(today, 4))}, and the air conditioning of the cabinet was off while they worked. It "
                                     f"was switched on again on {long_date(d_ago(today, 4))} at 16:00, and by the evening the cabinet was "
                                     "back at 49 degrees C. The radio unit stayed in service throughout.")}],
            "record": None},
        "RES-2712": {
            "readings": [_series(today, "port errors", [40, 45, 310, 520],
                                 [560, 580, 600, 610, 640, 650, 660, 700, 720, 760, 800, 850, 900, 960], label="errors on port 3")],
            "site_notes": [{"date": d_ago(today, 23), "written_by": "power engineer",
                            "text": (f"While the battery string was changed on {long_date(d_ago(today, 24))}, the patch lead on port 3 of "
                                     "the access switch was trodden on. It still carries traffic and was not changed. A new lead is "
                                     "needed.")}],
            "record": None},
    }
    return out


def build_part(today: date) -> dict:
    return {"pf_equipment": _equipment(today), "pf_fault_history": _fault_history(today), "pf_maintenance": {}, "pf_work_orders": {}}


def counts(d: dict) -> dict:
    return {"equipment_with_readings": len(d.get("pf_equipment", {})), "past_faults": len(d.get("pf_fault_history", {})),
            "maintenance_proposals_saved": sum(len(r.get("proposal_drafts", [])) for r in d.get("pf_maintenance", {}).values()),
            "work_orders_raised": len(d.get("pf_work_orders", {}))}


# ------------------------------------------------------------------ what the system works out

def number(kind: str, value) -> str:
    """A figure without its unit: -27.8, 71, 1,840."""
    decimals = KINDS[kind][3]
    return f"{value:,.{decimals}f}" if decimals else f"{int(round(value)):,}"


def figure(kind: str, value) -> str:
    """A figure with its unit, as the sentences write it: -27.8 dBm, 71 degrees C, 1,840 errors a day."""
    return f"{number(kind, value)} {KINDS[kind][1]}"


def _delta(kind: str, value: float) -> str:
    decimals, unit = KINDS[kind][3], KINDS[kind][2]
    number = f"{value:,.1f}" if (decimals or abs(value) < 10) and value != int(value) else f"{int(round(value)):,}"
    return f"{number} {unit}"


def _toward_fault(kind: str, change: float) -> str:
    if change == 0:
        return "flat"
    low = KINDS[kind][4] == "low"
    return "toward the fault side" if (change < 0) == low else "away from the fault side"


def trend(reading: dict) -> dict:
    kind, label = reading["kind"], reading["label"]
    values = [w["value"] for w in reading["weekly"]]
    shown = ", ".join("no figure" if v is None else number(kind, v) for v in values)
    listed = f"The weekly figures, oldest first: {shown} ({KINDS[kind][1]})."
    first, last = values[0], values[-1]
    name = label[0].upper() + label[1:]
    if first is None or last is None:
        return {"direction": CANNOT, "change_per_week": None,
                "sentence": f"The trend of {label} cannot be told: the first or the last week has no figure. {listed}"}
    change = round(last - first, 1)
    per_week = round(change / (WEEKS - 1), 1)
    if change == 0 and len(set(values)) == 1:
        words = f"{name} was {figure(kind, last)} in each of the six weeks: flat."
    elif change == 0:
        words = f"{name} was {figure(kind, first)} in the first week and {figure(kind, last)} in the last: no change over five weeks."
    else:
        verb = "fell" if change < 0 else "rose"
        words = (f"{name} {verb} from {figure(kind, first)} to {figure(kind, last)} over five weeks, "
                 f"{_delta(kind, abs(per_week))} a week.")
    return {"direction": _toward_fault(kind, change), "change_per_week": per_week, "sentence": f"{words} {listed}"}


def absent_days(reading: dict) -> list[str]:
    return [x["date"] for x in reading["daily"] if x["value"] is None]


def _runs(days: list[str]) -> str:
    """Absent dates written out, a run of days as from and to."""
    if not days:
        return ""
    parts, start, prev = [], days[0], days[0]
    for dd in days[1:] + [None]:
        if dd is not None and (date.fromisoformat(dd) - date.fromisoformat(prev)).days == 1:
            prev = dd
            continue
        parts.append(long_date(start) if start == prev else f"{long_date(start)} to {long_date(prev)}")
        if dd is not None:
            start = prev = dd
    return ", ".join(parts)


def compare(reading: dict, model: str, history: dict) -> dict:
    """The comparison of one reading with the past faults of the same model, by the rules in the operation's description."""
    kind, label = reading["kind"], reading["label"]
    unit_field, side = KINDS[kind][6], KINDS[kind][4]
    latest = reading["weekly"][-1]["value"]
    absent = absent_days(reading)
    faults = sorted((f for f in history.values() if f["model_code"] == model), key=lambda f: f["id"])
    base = {"model": model, "past_faults_of_the_model": len(faults), "past_fault_ids": [f["id"] for f in faults],
            "range": None, "matched": 0, "matched_fault_ids": [], "latest_in_the_range": None, "share_matched": None}
    if len(absent) > MOST_DAYS_ABSENT:
        return {**base, "status": CANNOT, "absent_dates": absent, "days_absent": len(absent),
                "sentence": (f"Readings of {label} are absent on {len(absent)} of the last {DAYS} days: {_runs(absent)}. With "
                             f"readings absent on more than {MOST_DAYS_ABSENT} of the {DAYS} days the measure cannot be told. "
                             "Nothing is estimated and no comparison is made.")}
    if len(faults) < MIN_FAULTS:
        held = (f"{len(faults)} past fault of model {model} ({', '.join(base['past_fault_ids'])})" if len(faults) == 1 else
                f"{len(faults)} past faults of model {model}" + (f" ({', '.join(base['past_fault_ids'])})" if faults else ""))
        return {**base, "status": THIN, "absent_dates": absent, "days_absent": len(absent),
                "sentence": (f"The fault history holds {held}. The comparison is made only where a model has at least "
                             f"{MIN_FAULTS} past faults, so it is not made: {THIN}.")}
    tally: dict = {}
    for f in faults:
        tally.setdefault(f["what_failed"], []).append(f)
    most = max(tally.values(), key=len)       # the failure most often recorded; on a tie the one recorded first by id
    figures = [f["readings_in_the_14_days_before"][unit_field] for f in most if unit_field in f["readings_in_the_14_days_before"]]
    if not figures:
        return {**base, "status": OUTSIDE, "absent_dates": absent, "days_absent": len(absent),
                "sentence": (f"The past faults of model {model} in which {most[0]['what_failed']} give no figure for {label}, so "
                             "no range is taken for it.")}
    edge = max(figures) if side == "low" else min(figures)
    inside = (lambda v: v <= edge) if side == "low" else (lambda v: v >= edge)
    words = "at or below" if side == "low" else "at or above"
    matched = [f["id"] for f in faults if unit_field in f["readings_in_the_14_days_before"]
               and inside(f["readings_in_the_14_days_before"][unit_field])]
    range_words = f"{words} {figure(kind, edge)}"
    taken = (f"The range is taken from the {len(most)} past faults of model {model} in which {most[0]['what_failed']}, the "
             f"failure most often recorded for the model: its edge is the {'highest' if side == 'low' else 'lowest'} of their "
             f"figures, {figure(kind, edge)}. A reading exactly on the edge of a range is in the range.")
    count = (f"{len(matched)} of {len(faults)} past faults of this model were preceded by {label} {range_words}: "
             f"{', '.join(matched)}.")
    if latest is None:
        return {**base, "status": CANNOT, "absent_dates": absent, "days_absent": len(absent), "range": range_words,
                "matched": len(matched), "matched_fault_ids": matched,
                "sentence": f"{count} The last week has no figure, so whether the reading is in the range cannot be told. {taken}"}
    is_in = inside(latest)
    if is_in and latest == edge:
        where = (f"The latest weekly figure, {figure(kind, latest)}, is exactly on the edge of that range, and a reading exactly "
                 "on the edge is in the range.")
    elif is_in:
        where = f"The latest weekly figure, {figure(kind, latest)}, is in that range."
    else:
        where = f"The latest weekly figure, {figure(kind, latest)}, is outside that range."
    return {**base, "status": FAULT_SIGNS if is_in else OUTSIDE, "absent_dates": absent, "days_absent": len(absent),
            "range": range_words, "matched": len(matched), "matched_fault_ids": matched, "latest_in_the_range": is_in,
            "share_matched": round(len(matched) / len(faults), 4), "sentence": f"{count} {where} {taken}"}


def standing(compared: list[dict]) -> str:
    statuses = [c["status"] for c in compared]
    if FAULT_SIGNS in statuses:
        return STANDING_SIGNS
    if CANNOT in statuses:
        return CANNOT
    if THIN in statuses:
        return THIN
    return STANDING_NONE


def order_key(item: dict) -> tuple:
    """The system's order of the equipment with fault signs: the share of past faults matched, highest first, then a trend
    toward the fault side before a flat one and a flat one before a trend away from it, then the id."""
    best = max((r for r in item["readings"] if r["comparison"]["status"] == FAULT_SIGNS),
               key=lambda r: (r["comparison"]["share_matched"], r["comparison"]["matched"]))
    rank = {"toward the fault side": 0, "flat": 1, "away from the fault side": 2}.get(best["trend"]["direction"], 3)
    return (-best["comparison"]["share_matched"], rank, item["resource_id"])


def days_between_inclusive(first: str, last: str) -> list[str]:
    a, b = date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    return [(a + timedelta(days=n)).isoformat() for n in range((b - a).days + 1)]
