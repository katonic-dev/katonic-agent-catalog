"""Operations, the part of Slot Usage Report: one read of a slot-coordinated station's slot series this season, each
series' usage measured against the threshold, and the drafts of the report.

A series is kept when the slots operated, with those not operated for a reason that counts as used, are at least 80% of
the slots held so far; exactly 80% keeps it. Under 80% it is at risk. A series whose operated count is not recorded
cannot be told. The rows come at risk first, then cannot tell, then kept, each in series order.

Nothing here hands back a slot, changes a series or changes a record. Every save is a draft.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_operations import station_of
from ..seed_ops_slots import USAGE_THRESHOLD_PCT
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"slot_report_drafts": "slot_usage_reports"}
MARKS = ("kept", "at risk", "cannot tell")
PROPOSALS = ("for the network planner, slot series at risk",
             "for the network planner, slot records to complete",
             "for the network planner, every slot series kept")
ORDER = {"at risk": 0, "cannot tell": 1, "kept": 2}


def station_or_404(d: dict, station_id: str) -> dict:
    sid = (station_id or "").strip().upper()
    held = next((x for x in d.get("op_slot_stations", []) if x["id"] == sid), None)
    if held is None:
        stn = station_of(d, sid)
        if stn is None:
            raise not_found("station", sid, "The operations system holds no station with that id. Nothing else was "
                                            "looked up and nothing was saved.")
        if stn["slot_coordinated"]:
            raise not_found("slot series at the station", sid, f"{sid} {stn['name']} is slot coordinated, but the operations "
                                                               "system holds no slot series for it this season. Nothing "
                                                               "else was looked up and nothing was saved.")
        raise not_found("slot-coordinated station", sid, f"{sid} {stn['name']} is not slot coordinated, so the operations system holds no "
                                        "slot series for it. Nothing else was looked up and nothing was saved.")
    return held


def pct(n: int, base: int) -> str:
    return f"{n * 100 / base:.1f}%".replace(".0%", "%")


def measure(x: dict) -> dict:
    item = f"{x['id']} {x['flight_number']}"
    head = (f"{x['flight_number']} {x['movement']}, weekly on day {x['day_of_week']} at {x['slot_time']}: {x['slots_held_to_date']} slots "
            f"held so far")
    held, ops, just = x["slots_held_to_date"], x["slots_operated"], x["slots_justified"]
    facts = dict(slots_held_to_date=held, slots_operated=ops, slots_justified=just, slots_used=None)
    if ops is None:
        return row(item, "cannot tell", f"{head}; the slots operated are not recorded, so the usage cannot be counted.",
                   x["id"], **facts)
    used = ops + just
    facts["slots_used"] = used
    why = f", {just} of them not operated for a reason that counts as used" if just else ""
    said = f"{head}, {used} used{why}: {pct(used, held)}."
    if used * 100 < USAGE_THRESHOLD_PCT * held:
        return row(item, "at risk", f"{said} Under the {USAGE_THRESHOLD_PCT}% that keeps the series: at risk.", x["id"],
                   **facts)
    edge = f" Exactly the {USAGE_THRESHOLD_PCT}%, which keeps it." if used * 100 == USAGE_THRESHOLD_PCT * held else ""
    return row(item, "kept", f"{said}{edge} Kept.", x["id"], **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    stn = station_of(d, rec["id"])
    season = d.get("op_slot_season", {})
    series = sorted((x for x in d.get("op_slot_series", {}).values() if x["station_id"] == rec["id"]), key=lambda x: x["id"])
    rows = sorted((measure(x) for x in series), key=lambda r: ORDER[r["standing"]])
    return {**as_received(rec, OWN), "station": stn, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{rec['id']} {stn['name']}: {plural(len(rows), 'slot series', 'slot series')} of the "
                     f"{season.get('name', 'season')}, which began on {long_date(season['began'])}."),
        "detail": (f"A series is kept when the slots operated, with those not operated for a reason that counts as used, "
                   f"are at least {USAGE_THRESHOLD_PCT}% of the slots held so far; exactly {USAGE_THRESHOLD_PCT}% keeps it."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system hands back no slot and changes no record: the network planner decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/slot-series", "list_slot_series", "List the slot series",
         "List the airline's slot series this season: id, station, flight number, departure or arrival, day of the "
         "week (1 to 7), slot time, the slots held so far, operated, and not operated for a reason that counts as used, the operated count "
         "empty where not recorded. It reads only.")
    def list_slot_series():
        items = list(d().get("op_slot_series", {}).values())
        return listing(items, sentence=f"Found {plural(len(items), 'slot series', 'slot series')}.")

    @reg(app, "get", "/stations/{station_id}/slot-usage", "get_slot_usage_report",
         "Get a station's slot series with each one's usage measured against the threshold",
         "Read one slot-coordinated station for its slot usage report, in one call. First the station. Then, under "
         "added_by_the_system: a headline with the season, the threshold (80% of the slots held so far, slots not "
         "operated for a reason that counts as used included, exactly 80% keeps it), and rows: one for each slot series "
         "at the station, at risk first, each with a standing (kept, at risk, cannot tell), a sentence with the slots "
         "held, used and the share, the series as its source, and the facts. standing_by_item gives the standing of "
         "each. The read decides nothing. A station the system does not hold, one not slot coordinated, or one "
         "with no slot series held, answers 404 with the reason written out.")
    def get_slot_usage_report(station_id: str = Path(..., description="The station's id, for example STN-11.")):
        return whole(d(), station_or_404(d(), station_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/stations/{station_id}/slot-usage-reports", find=lambda i: station_or_404(d(), i),
                    field="slot_report_drafts", noun="slot usage report",
                    list_op="list_slot_usage_reports", save_op="save_slot_usage_report",
                    id_name="station", id_param="station_id", id_desc="The station's id, for example STN-11.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The slot series, by id and flight number, for example: SLS-7101 Wrenmoor 101.",
                    who="the network planner",
                    unchanged="The slot series stay as they were, and no slot is handed back.")
