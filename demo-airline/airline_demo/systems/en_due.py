"""Engineering, the part of Aircraft Maintenance Due List: one read of an aircraft with every task of the maintenance
programme that applies to it measured against the window, and the drafts of the due list.

A task falls due when its last accomplishment plus its interval is reached, in flight hours, cycles or calendar days;
with two measures it is due at whichever comes first. A task is due when it falls due within the window (100 flight
hours, 100 cycles or 30 days from the company date), overdue when that point has passed, and not due otherwise. A value
exactly on the window is within it, and a task that falls due on the company date is due and not yet overdue. A task
with no accomplishment recorded on the aircraft cannot be counted. The rows come overdue first, then due, then cannot
tell, then not due, each group in task order.

Nothing here signs off a task or releases an aircraft. Every save is a draft.
"""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_eng_due import MEASURE_WORDS, WINDOW
from ..seed_operations import aircraft_of
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"due_list_drafts": "maintenance_due_lists"}
MARKS = ("overdue", "due", "not due", "cannot tell")
PROPOSALS = ("for the maintenance controller, a task overdue", "for the maintenance controller, a task record to complete",
             "for the maintenance controller, tasks due to plan", "for the maintenance controller, no task due in the window")
ORDER = {"overdue": 0, "due": 1, "cannot tell": 2, "not due": 3}


def file_or_404(d: dict, aid: str) -> dict:
    a = aircraft_of(d, aid)
    held = None if a is None else next((f for f in d.get("en_review_files", []) if f["id"] == a["id"]), None)
    if held is None:
        raise not_found("aircraft", aid.strip().upper(), "The engineering system holds no aircraft with that id. Nothing "
                                                          "else was looked up and nothing was saved.")
    return held


def use_of(d: dict, aid: str) -> dict:
    return next((u for u in d.get("en_utilisation", []) if u["aircraft_id"] == aid), {})


def interval_words(task: dict) -> str:
    parts = [f"{v:,} {MEASURE_WORDS[k]}" for k, v in task["interval"].items()]
    return "Every " + (" or ".join(parts) + ", whichever comes first" if len(parts) > 1 else parts[0])


def last_done(d: dict, aid: str, tid: str) -> dict | None:
    return d.get("en_task_history", {}).get(f"{tid}/{aid}")


def measure(d: dict, a: dict, task: dict, today: str) -> dict:
    item = f"{task['id']} {task['title']}"
    use = use_of(d, a["id"])
    done = last_done(d, a["id"], task["id"])
    head = interval_words(task)
    if done is None:
        return row(item, "cannot tell", f"{head}. No accomplishment of the task is recorded on {a['id']}, so when it "
                                        "falls due cannot be counted.", task["id"],
                   hours_left=None, cycles_left=None, days_left=None)
    said = [f"{head}. Last done on {long_date(done['done_on'])} at {done['at_flight_hours']:,} flight hours and "
            f"{done['at_cycles']:,} cycles"]
    left: dict = {"hours_left": None, "cycles_left": None, "days_left": None}
    worst = "not due"
    for measure_key, size in task["interval"].items():
        if measure_key == "days":
            when = (date.fromisoformat(done["done_on"]) + timedelta(days=size)).isoformat()
            n = days_between(today, when)
            left["days_left"] = n
            said.append(f"by days it falls due on {long_date(when)}, " + (
                f"{plural(n, 'day')} left" if n > 0 else "the day of the review" if n == 0 else f"{plural(-n, 'day')} ago")
                + (", exactly on the window, which is within it" if n == WINDOW[measure_key] else ""))
        else:
            words = MEASURE_WORDS[measure_key]
            now = use["flight_hours" if measure_key == "flight_hours" else "cycles"]
            at = done["at_flight_hours" if measure_key == "flight_hours" else "at_cycles"] + size
            n = at - now
            left["hours_left" if measure_key == "flight_hours" else "cycles_left"] = n
            said.append(f"by {words} it falls due at {at:,}; the aircraft has {now:,}, so " + (
                f"{n:,} left" if n > 0 else "none left" if n == 0 else f"{-n:,} past")
                + (", exactly on the window, which is within it" if n == WINDOW[measure_key] else ""))
        state = "overdue" if n < 0 else "due" if n <= WINDOW[measure_key] else "not due"
        worst = min(worst, state, key=lambda s: ORDER[s])
    tail = {"overdue": "It is overdue.",
            "due": "It falls due within the window and is not yet overdue.",
            "not due": "It does not fall due within the window."}[worst]
    return row(item, worst, "; ".join(said) + ". " + tail, done["id"].replace("/", " on "), **left)


def whole(d: dict, rec: dict, today: str) -> dict:
    a = aircraft_of(d, rec["id"])
    use = use_of(d, a["id"])
    tasks = [t for t in d.get("en_programme_tasks", {}).values() if t["applies_to"] == a["kind"]]
    rows = sorted((measure(d, a, t, today) for t in tasks), key=lambda r: (ORDER[r["standing"]], r["item"]))
    return {**as_received(rec, OWN), "aircraft": a, "utilisation": use, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{a['id']} {a['name']}, {a['kind']}: {plural(len(rows), 'task')} of the maintenance programme on "
                     f"{long_date(today)}, at {use['flight_hours']:,} flight hours and {use['cycles']:,} cycles."),
        "detail": (f"The window: {WINDOW['flight_hours']} flight hours, {WINDOW['cycles']} cycles or {WINDOW['days']} days "
                   "from the day of the review; a task with two measures falls due at whichever comes first, and a "
                   "value exactly on the window is within it."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system signs off no task and releases no aircraft: the maintenance controller decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/programme-tasks", "list_programme_tasks", "List the tasks of the maintenance programme",
         "List the tasks of the airline's maintenance programme: id, title, the kind of aircraft it applies to and its "
         "interval in flight hours, cycles or days (two measures mean whichever comes first). It reads only.")
    def list_programme_tasks():
        items = list(d().get("en_programme_tasks", {}).values())
        return listing(items, sentence=f"The maintenance programme holds {plural(len(items), 'task')}.")

    @reg(app, "get", "/aircraft/{aircraft_id}/maintenance-due-list", "get_maintenance_due_list",
         "Get an aircraft with every programme task measured against the window",
         "Read one aircraft for its maintenance due list, in one call. First the aircraft and its flight hours and cycles "
         "on the day of the review. Then, under added_by_the_system: a headline, the window (100 flight hours, 100 cycles "
         "or 30 days), and rows: one for each task of the maintenance programme that applies to the aircraft, overdue "
         "first, then due, then cannot tell, then not due, each with a standing (overdue, due, not due, cannot tell), a "
         "sentence with the interval, the last accomplishment and what is left by each measure, the accomplishment as "
         "its source, and the facts. A value exactly on the window is within it; a task that falls due on the day of the "
         "review is due, not overdue; a task with no accomplishment recorded cannot be told. standing_by_item gives the "
         "standing of each. The read signs off nothing. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_maintenance_due_list(aircraft_id: str = Path(..., description="The aircraft's id, for example ACF-301.")):
        return whole(d(), file_or_404(d(), aircraft_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/aircraft/{aircraft_id}/maintenance-due-lists", find=lambda i: file_or_404(d(), i),
                    field="due_list_drafts", noun="maintenance due list", list_op="list_maintenance_due_lists",
                    save_op="save_maintenance_due_list", id_name="aircraft", id_param="aircraft_id",
                    id_desc="The aircraft's id, for example ACF-301.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The task, by its id and title, for example: MPT-101 Engine borescope inspection.",
                    who="the maintenance controller",
                    unchanged="The aircraft and its records stay as they were: no task is signed off and nothing is released.")
