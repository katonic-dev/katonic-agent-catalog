"""Operations, the part of Disruption Recovery Options Brief: one read of a disrupted flight with the three recovery
options operations control weighs, each measured against what the records hold, and the drafts of the brief.

The options, always in this order: delay until the flight's own aircraft is back, swap to the spare aircraft, and cancel
and rebook. A delay or a swap is possible when its departure and arrival fall outside the curfews at both ends (a
movement at a curfew's end is allowed) and the arrival is no later than the end of the crew's duty (exactly the end is
within); a swap also needs the spare to have the seats for the passengers booked and the hold for the cargo. A departure
is 30 minutes after the aircraft is ready, and never before the scheduled time. Cancel and rebook is possible when the
later flights have a seat for every passenger booked. An option that rests on a figure not recorded cannot be told.

Nothing here chooses an option, moves a flight or changes a record. Every save is a draft.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import clock, long_date, long_time, minutes_between, plus_minutes
from ..seed_operations import aircraft_of, flight_of, route_words, station_of
from ..seed_ops_recovery import READY_TO_DEPART_MINUTES
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"recovery_brief_drafts": "recovery_options_briefs"}
MARKS = ("possible", "not possible", "cannot tell")
PROPOSALS = ("for the operations control manager, options to choose from",
             "for the operations control manager, figures to complete",
             "for the operations control manager, no option possible as recorded")
DELAY, SWAP, CANCEL = "Delay until the aircraft is back", "Swap to the spare aircraft", "Cancel and rebook"


def case_or_404(d: dict, flight_id: str) -> dict:
    fid = (flight_id or "").strip().upper()
    held = next((x for x in d.get("op_recovery_cases", []) if x["id"] == fid), None)
    if held is None:
        f = flight_of(d, fid)
        if f is None:
            raise not_found("flight", fid, "The operations system holds no flight with that id. Nothing else was looked "
                                           "up and nothing was saved.")
        why = (f"the flight is {f['status']}, and no case was opened for it" if f["status"] in ("cancelled", "delayed", "diverted")
               else "the flight is not disrupted")
        raise not_found("recovery case", fid, f"The operations system holds no recovery case for {fid}: {why}. Nothing else "
                                              "was looked up and nothing was saved.")
    return held


def _in_curfew(d: dict, sid: str, when: str) -> str | None:
    s = station_of(d, sid)
    cf = (s or {}).get("curfew")
    if not cf:
        return None
    t = clock(when)
    inside = (t >= cf["from"] or t < cf["to"]) if cf["from"] > cf["to"] else (cf["from"] <= t < cf["to"])
    return f"{s['name']}'s curfew, which runs from {cf['from']} to {cf['to']}" if inside else None


def _timed(d: dict, f: dict, case: dict, dep: str, block: int) -> tuple[list[str], str]:
    arr = plus_minutes(dep, block)
    faults = []
    for sid, when, what in ((f["origin"], dep, "departure"), (f["destination"], arr, "arrival")):
        cf = _in_curfew(d, sid, when)
        if cf:
            faults.append(f"the {what} at {clock(when)} falls in {cf}")
    over = minutes_between(case["crew_duty_ends"], arr)
    if over > 0:
        faults.append(f"the arrival is {over} minutes after the crew's duty ends at {clock(case['crew_duty_ends'])}")
    said = f"Departs {long_time(dep)}, arrives {long_time(arr)}."
    if over == 0:
        said += " The arrival is exactly when the crew's duty ends, which is within it."
    return faults, said


def options(d: dict, f: dict, case: dict) -> list[dict]:
    block = minutes_between(f["scheduled_departure"], f["scheduled_arrival"])
    sched = f["scheduled_departure"]
    out = []
    facts = dict(departs=None, arrives=None, faults=[])
    if not case["aircraft_ready"]:
        out.append(row(DELAY, "cannot tell", f"No time is recorded for when {f['aircraft_id']} is back, so a delay cannot "
                                             "be timed.", f"{f['id']} delay", **facts))
    else:
        dep = max(sched, plus_minutes(case["aircraft_ready"], READY_TO_DEPART_MINUTES))
        faults, said = _timed(d, f, case, dep, block)
        late = minutes_between(sched, dep)
        said = f"{f['aircraft_id']} is expected back at {clock(case['aircraft_ready'])}, {late} minutes of delay. {said}"
        fx = dict(departs=dep, arrives=plus_minutes(dep, block), faults=faults)
        out.append(row(DELAY, "not possible" if faults else "possible",
                       f"{said} {'Not possible: ' + '; '.join(faults) + '.' if faults else 'Possible.'}",
                       f"{f['id']} delay", **fx))
    sp = case["spare_aircraft"]
    if not sp:
        out.append(row(SWAP, "not possible", "No spare aircraft is held for the day. Not possible.", f"{f['id']} swap",
                       **dict(facts, faults=["no spare aircraft"])))
    else:
        a = aircraft_of(d, sp["aircraft_id"])
        dep = max(sched, plus_minutes(sp["available_from"], READY_TO_DEPART_MINUTES))
        faults, said = _timed(d, f, case, dep, block)
        if a["seats"] < case["booked_passengers"]:
            faults.insert(0, f"{a['seats']} seats for {case['booked_passengers']} passengers booked")
        hold, kg = a["cargo_capacity_kg"], case["booked_cargo_kg"]
        if kg is not None and hold < kg:
            faults.insert(1 if faults and "seats" in faults[0] else 0,
                          f"a hold of {hold:,} kg for {kg:,} kg of cargo booked")
        said = (f"{a['id']} {a['name']} ({a['kind']}, {a['seats']} seats) from {clock(sp['available_from'])}. {said}")
        verdict = (("not possible", f"Not possible: {'; '.join(faults)}.") if faults else
                   ("possible", "Possible.") if kg is not None else
                   ("cannot tell", "The weight of the cargo booked is not recorded in full, so whether the hold takes it cannot "
                                   "be told."))
        out.append(row(SWAP, verdict[0], f"{said} {verdict[1]}",
                       f"{f['id']} swap", departs=dep, arrives=plus_minutes(dep, block), faults=faults))
    free, pax = case["later_seats_free"], case["booked_passengers"]
    if free is None:
        out.append(row(CANCEL, "cannot tell", "The seats free on the later flights are not yet counted, so a rebooking "
                                              "cannot be measured.", f"{f['id']} cancel", **facts))
    elif free >= pax:
        edge = ", exactly enough" if free == pax else ""
        out.append(row(CANCEL, "possible", f"{free} seats free on the later flights for {pax} passengers booked{edge}. "
                                           "Possible.", f"{f['id']} cancel", **dict(facts, seats_free=free)))
    else:
        out.append(row(CANCEL, "not possible", f"{free} seats free on the later flights for {pax} passengers booked. Not "
                                               f"possible: {pax - free} could not be rebooked that day.",
                       f"{f['id']} cancel", **dict(facts, seats_free=free, faults=[f"{pax - free} passengers without a seat"])))
    return out


def whole(d: dict, rec: dict, today: str) -> dict:
    f = flight_of(d, rec["id"])
    rows = options(d, f, rec)
    pax, kg = plural(rec["booked_passengers"], "passenger"), rec["booked_cargo_kg"]
    booked = (f"{pax} and {kg:,} kg of cargo booked." if kg is not None else
              f"{pax} booked. The weight of the cargo booked is not recorded in full.")
    flight = {k: v for k, v in f.items() if not k.endswith("_drafts")}
    return {**as_received(rec, OWN), "flight": flight, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{route_words(d, f)}, {long_time(f['scheduled_departure'])}: {rec['problem']} {booked}"),
        "detail": (f"A delay or a swap must miss the curfews at both ends and arrive by the end of the crew's duty; a swap "
                   f"needs the seats and the hold; a departure is {READY_TO_DEPART_MINUTES} minutes after the aircraft is "
                   f"ready. Cancel and rebook needs a later seat for every passenger."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system chooses no option and moves no flight: the operations control manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/recovery-cases", "list_recovery_cases", "List the recovery cases",
         "List the recovery cases operations control opened: the flight's id, what went wrong, the passengers and cargo "
         "booked, when the aircraft is expected back, when the crew's duty ends, the spare aircraft and the seats free on "
         "later flights, each empty where not recorded. It reads only.")
    def list_recovery_cases():
        items = [as_received(x, OWN) for x in d().get("op_recovery_cases", [])]
        return listing(items, sentence=f"Found {plural(len(items), 'recovery case')}.")

    @reg(app, "get", "/flights/{flight_id}/recovery-options", "get_recovery_options",
         "Get a disrupted flight's recovery options, each measured against the records",
         "Read one disrupted flight for its recovery options brief, in one call. First the flight. Then, under "
         "added_by_the_system: a headline with what went wrong and what is booked, the rules, and rows: one for each "
         "option, always delay until the aircraft is back, swap to the spare aircraft, then cancel and rebook, each with a "
         "standing (possible, not possible, cannot tell), a sentence with the times or seats and each reason it fails, "
         "the option as its source, and the facts. A movement at a curfew's end is allowed; an arrival exactly when the "
         "crew's duty ends is within it. standing_by_item gives the standing of each. The read chooses nothing. A flight "
         "the system does not hold, or one with no recovery case, answers 404 with the reason written out.")
    def get_recovery_options(flight_id: str = Path(..., description="The flight's id, for example LEG-4141.")):
        return whole(d(), case_or_404(d(), flight_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/flights/{flight_id}/recovery-options-briefs", find=lambda i: case_or_404(d(), i),
                    field="recovery_brief_drafts", noun="recovery options brief",
                    list_op="list_recovery_options_briefs", save_op="save_recovery_options_brief",
                    id_name="flight", id_param="flight_id", id_desc="The flight's id, for example LEG-4141.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The option, for example: Swap to the spare aircraft.",
                    who="the operations control manager",
                    unchanged="The flight and the recovery case stay as they were, and no option is chosen.")
