"""Ledger, part 4: the close checklist and the close rules CK-1 to CK-8 (Month-End Close Checklist), registered on the
ledger app.

For a month the system works out each task's due date from its working day; whether it is done with its evidence, due
today, overdue with the working days past, or not yet due; blocked where a task due today or overdue depends on a task not
done; whether the evidence of CL-7 (the bank reconciliations at the month end) and of CL-15 (the intercompany
reconciliation of the month) ties, worked out from the ledger's own reads; the tasks not done when CL-20 set the lock date,
or now; and the working days of the close left. The review is saved as a draft. Nothing here marks a task done, names an
owner or sets a lock date.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import working_days_after
from ..seed_ledger_close import FIRST_MONTH_BACK, TASK_IDS, label_of, period_whose_window_holds, window_of, working_day_of
from ..seed_ledger_bank import statement_id
from ..seed_ledger_intercompany import month_back
from ..seed_registry import named
from .ledger_bank import reconcile
from .ledger_intercompany import reconcile_month
from .ledger_shared import (Author, NeededText, clean_proposal, long_date, long_time, measure, money, once, plural,
                            read_month)

MARK = Literal["met", "due today", "not yet due", "overdue", "blocked", "evidence missing", "no owner named",
               "control point", "disagree", "rules silent", "worked out"]
NOTHING = "for the finance controller, nothing to chase"
CHASE = "for the finance controller, tasks to chase"
CONTROL = "for the finance controller, a control point first"
DISAGREE = "for the finance controller, the records disagree"
SILENT = "for the finance controller, the checklist does not cover it"
PROPOSAL = Literal["for the finance controller, nothing to chase", "for the finance controller, tasks to chase",
                   "for the finance controller, a control point first", "for the finance controller, the records disagree",
                   "for the finance controller, the checklist does not cover it"]
ORDER = ["rules silent", "disagree", "control point", "blocked", "overdue", "evidence missing", "no owner named",
         "due today", "not yet due", "met"]


class ChecklistRow(ForgivingModel):
    task: NeededText = Field(..., min_length=1, description="The task (CL-3, payroll approved), or for the last row 'Days of the "
                                                     "close left'. Never a hyphen.")
    owner_due_and_state: NeededText = Field(..., min_length=1, description=(
        "The owner, the due date and the state as the system gave them. Where nothing was found, say so in plain words."))
    dependency: str = Field("-", description="Each task depended on with its state, or a hyphen where there is none.")
    mark: MARK = Field(..., description="One of: met, due today, not yet due, overdue, blocked, evidence missing, no owner "
                                        "named, control point, disagree, rules silent, worked out.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class ChecklistReview(ForgivingModel):
    month: str = Field("", description="The month, November 2026 or 2026-11. Empty, today or a hyphen is the month whose "
                                       "close window holds the company date.")
    rows: Annotated[list[ChecklistRow], once("task")] = Field(..., min_length=1, description=(
        "One row per task that is not plain done, CL-20 always, and last the row 'Days of the close left'."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the finance controller, the checklist does not cover it; the records disagree; a "
        "control point first; tasks to chase; nothing to chase (each after 'for the finance controller, '). Send the words "
        "without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the finance controller. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _done_with_evidence(t: dict) -> bool:
    return t["state"] == "done" and bool(t.get("evidence"))


def tie_of(d: dict, task: dict, period: str, today: str) -> dict | None:
    """Whether the reconciliation named as evidence of CL-7 or CL-15 ties: ties True or False, or None where it cannot be
    told, with a sentence."""
    if task["id"] == "CL-15":
        r = reconcile_month(d, period)
        marks = {x["item"]: x["standing"] for x in r["rows"] if x["rule"] != "IR-6"}
        if not marks:
            return {"ties": None, "sentence": f"No intercompany record is held for {label_of(period)}."}
        silent = [k for k, m in marks.items() if m == "rules silent"]
        bad = [(k, m) for k, m in marks.items() if m in ("unexplained", "disagree")]
        if silent:
            return {"ties": None, "sentence": f"The intercompany reconciliation for {label_of(period)}: the intercompany "
                                              f"rules hold nothing on {silent[0]} (a disputed charge), so whether it ties "
                                              "cannot be told (CK-6).", "pairs": marks}
        if bad:
            row = next(x for x in r["rows"] if x["item"] == bad[0][0])
            what = (f"is left with {row['facts']['unexplained_cell']}, over the USD 100.00 tolerance" if bad[0][1] == "unexplained"
                    else "is one where the records disagree")
            return {"ties": False, "sentence": f"by the reconciliation, {bad[0][0].split(', ')[-1]} {what}, so it does not "
                                               "tie (CK-6).", "pairs": marks}
        return {"ties": True, "sentence": f"The intercompany reconciliation for {label_of(period)}: every pair agreed, "
                                          "explained or within tolerance.", "pairs": marks}
    if task["id"] == "CL-7":
        day = working_day_of(period, "WD0")
        out, held_all = [], True
        for ev in task.get("evidence", []):
            if ev.get("kind") != "bank reconciliation":
                continue
            if statement_id(ev["account"], day) in d.get("gl_statements", {}):
                r = reconcile(d, ev["account"], day, today)
                out.append({"account": ev["account"], "unexplained": r["unexplained"], "source": "worked out from the statement"})
            else:
                held_all = False
                out.append({"account": ev["account"], "unexplained": ev.get("unexplained_recorded"),
                            "source": "as recorded in the evidence"})
        if not out:
            return None
        bad = [x for x in out if x["unexplained"] not in (0, 0.0)]
        return {"ties": not bad, "accounts": out,
                "sentence": ("Every account's bank reconciliation at the month end, " + long_date(day) + ", gives USD 0.00 "
                             "unexplained" + ("" if held_all else " (as recorded in the evidence where no statement is "
                                                                   "held)") + "." if not bad else
                             "; ".join(f"{x['account']} gives {money(x['unexplained'])} unexplained" for x in bad)
                             + ", so it does not tie (CK-6).")}
    return None


def checklist_review(d: dict, rec: dict, today: str) -> dict:
    period = rec["period"]
    tasks = {t["id"]: t for t in rec["tasks"]}
    closed = tasks["CL-20"]["state"] == "done"
    worked = {}
    for tid in TASK_IDS:
        t = tasks[tid]
        due = working_day_of(period, t["due_working_day"])
        state = t["state"]
        done = _done_with_evidence(t)
        info = {"due_date": due, "due_date_written_out": long_date(due), "done": done}
        if state not in ("open", "done"):
            info["timing"] = "rules silent"
        elif done:
            info["timing"] = "done"
        elif today > due:
            info["timing"] = "overdue"
            info["working_days_past"] = working_days_after(due, today)
        elif today == due:
            info["timing"] = "due today"
        else:
            info["timing"] = "not yet due"
        worked[tid] = info
    rows = []
    for tid in TASK_IDS:
        t, w = tasks[tid], worked[tid]
        deps = [(x, worked[x]["done"]) for x in t["depends_on"]]
        open_deps = [x for x, ok in deps if not ok]
        owner = named(d, t["owner_id"]) if t.get("owner_id") else "no owner named"
        dep_cell = ("; ".join(f"{x} {'done' if ok else 'not done'}" for x, ok in deps) if deps and tid != "CL-20" else
                    (f"{19 - sum(1 for x in TASK_IDS[:19] if worked[x]['done'])} of CL-1 to CL-19 not done"
                     if tid == "CL-20" else "-"))
        tie = tie_of(d, t, period, today) if w["done"] and tid in ("CL-7", "CL-15") else None
        if tid == "CL-20":
            continue
        if w["timing"] == "rules silent":
            mark, text = "rules silent", (f"{owner}; due {w['due_date_written_out']}; marked {t['state']}: the close rules "
                                          "cover the states open and done only; the rules hold nothing (CK-8).")
        elif tie is not None and tie["ties"] is None:
            mark, text = "rules silent", (f"{owner}; due {w['due_date_written_out']}; done by {named(d, t['done_by'])} on "
                                          f"{long_time(t['done_at'])} with its evidence. {tie['sentence']}")
        elif tie is not None and tie["ties"] is False:
            mark, text = "disagree", (f"By the checklist, done by {named(d, t['done_by'])} on {long_time(t['done_at'])} with "
                                      f"its evidence; {tie['sentence']} Each after its record; neither is chosen.")
        elif w["done"]:
            continue  # plain done: no row
        elif w["timing"] in ("overdue", "due today") and open_deps:
            past = f", {plural(w['working_days_past'], 'working day')} past" if w["timing"] == "overdue" else ", today"
            mark, text = "blocked", (f"{owner}; due {w['due_date_written_out']}{past}; open; depends on "
                                     f"{', '.join(open_deps)}, not done (CK-5).")
        elif w["timing"] == "overdue":
            mark, text = "overdue", (f"{owner}; due {w['due_date_written_out']}, "
                                     f"{plural(w['working_days_past'], 'working day')} past; open (CK-4).")
        elif t["state"] == "done":
            mark, text = "evidence missing", (f"{owner}; marked done by {named(d, t['done_by'])} on "
                                              f"{long_date(t['done_at'])} with no evidence; due {w['due_date_written_out']}; "
                                              "counts as not done (CK-3).")
        elif not t.get("owner_id"):
            mark, text = "no owner named", (f"No owner is named on {tid}; due {w['due_date_written_out']}; open (CK-2). No "
                                            "one else is put in.")
        elif w["timing"] == "due today":
            mark, text = "due today", f"{owner}; due today, {w['due_date_written_out']}; open."
        else:
            wait = f"; waits on {', '.join(open_deps)}" if open_deps else ""
            mark, text = "not yet due", f"{owner}; due {w['due_date_written_out']}; open{wait}."
        if t.get("records_named"):
            states = []
            for rid in t["records_named"]:
                j = d.get("gl_journals", {}).get(rid)
                states.append(f"{rid} is {'posted' if j and j.get('state') == 'posted' else 'not yet posted'}"
                              if j else f"{rid} is not held")
            text += " " + "; ".join(states) + "."
        rows.append(measure(tid, "CK-1 to CK-8", mark, text, "the checklist", dependency=dep_cell, owner_id=t.get("owner_id"),
                            **{k: v for k, v in w.items() if k != "done"}, tie=tie))
    # CL-20, always
    t20, w20 = tasks["CL-20"], worked["CL-20"]
    if t20["state"] == "done":
        before = [x for x in TASK_IDS[:19] if not (tasks[x]["state"] == "done" and tasks[x].get("evidence")
                                                     and (tasks[x].get("done_at") or "") <= t20["done_at"])]
        if before:
            mark = "control point"
            text = (f"The lock date was set on {long_time(t20['done_at'])} by {named(d, t20['done_by'])} while "
                    + " and ".join(f"{x} (done {long_time(tasks[x]['done_at'])})" if tasks[x].get("done_at") else f"{x} (not done)"
                                   for x in before)
                    + (" was" if len(before) == 1 else " were") + " not done (CK-7); the row names the record and no motive.")
        else:
            last19 = tasks["CL-19"]
            mark = "met"
            on_close = t20["done_at"][:10] == rec["close_day"]
            text = (f"Set on {long_time(t20['done_at'])}, after CL-19 at {last19['done_at'][11:16]}"
                    + (", on the close day" if on_close else "") + ", last (CK-7).")
        dep20 = "CL-1 to CL-19 done" if not before else f"{', '.join(before)} not done when it was set"
    else:
        not_done = sum(1 for x in TASK_IDS[:19] if not worked[x]["done"])
        mark = {"overdue": "overdue", "due today": "due today"}.get(w20["timing"], "not yet due")
        text = (f"{named(d, t20['owner_id']) if t20.get('owner_id') else 'no owner named'}; due "
                f"{w20['due_date_written_out']}; no lock date set while {not_done} of CL-1 to CL-19 are not done, as CK-7 "
                "asks.")
        dep20 = f"{not_done} of CL-1 to CL-19 not done"
    rows.append(measure("CL-20", "CK-7", mark, text, "the checklist and the lock dates", dependency=dep20,
                        **{k: v for k, v in w20.items() if k != "done"}))
    # days of the close left
    if closed:
        days_text = f"none, closed on {long_date(rec['close_day'])}, the close day"
        left = 0
    else:
        left = working_days_after(today, rec["close_day"]) if today < rec["close_day"] else 0
        first = working_day_of(period, "WD1") if today < working_day_of(period, "WD1") else None
        days_text = (f"{plural(left, 'working day')}" + (f", {long_date(first)} to {long_date(rec['close_day'])}" if first and left else "")
                     + ", worked out")
    rows.append(measure("Days of the close left", "CK-1", "worked out", f"Days of the close left: {days_text}.",
                        "worked out", dependency="-", working_days_left=left, closed=closed))
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        proposal = SILENT
    elif "disagree" in marks:
        proposal = DISAGREE
    elif "control point" in marks:
        proposal = CONTROL
    elif any(m in marks for m in ("blocked", "overdue", "evidence missing", "no owner named")):
        proposal = CHASE
    else:
        proposal = NOTHING
    return {"rows": rows, "proposal": proposal, "worked": worked, "closed": closed, "days_left": left}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def checklist_or_404(value) -> tuple[dict, str]:
        text = str(value or "").strip()
        if text.lower() in ("", "today", "-"):
            period = period_whose_window_holds(st.settings.company_today)
            read = (f"Read the month whose close window holds the company's date, {label_of(period)}, from "
                    f"{text or 'an empty value'!r}.")
        else:
            period, read = read_month(value, st.settings.company_today)
        rec = d().get("gl_close_tasks", {}).get(f"CLK-{period}")
        if rec is None:
            start, _ = window_of(period)
            first = month_back(st.settings.company_today, FIRST_MONTH_BACK)
            extra = (f" Its close window opens on {long_date(start)}." if period >= today()[:7] else
                     f" The checklist records start with {label_of(first)}.")
            raise HTTPException(404, f"No close checklist is open for {label_of(period)}.{extra} {read} Nothing was saved.")
        return rec, read

    @reg(app, "get", "/close-checklists", "list_close_checklists", "List the months whose close checklist is held",
         "List the close checklists held, one per month: the checklist id (CLK-<period>), the month written out, the close "
         "window (from its WD-2 to the close day, WD5 of the next month), whether the month is closed (its CL-20 done) and "
         "the count of tasks marked done. The checklist records start five months before the company's month. It reads "
         "only.")
    def list_close_checklists():
        items = []
        for rec in sorted(d().get("gl_close_tasks", {}).values(), key=lambda r: r["period"]):
            items.append({"id": rec["id"], "month": rec["month"], "window_start_written_out": long_date(rec["window_start"]),
                          "close_day_written_out": long_date(rec["close_day"]),
                          "closed": rec["tasks"][-1]["state"] == "done",
                          "tasks_marked_done": sum(1 for t in rec["tasks"] if t["state"] == "done")})
        return {"count": len(items), "items": items, "sentence": f"{plural(len(items), 'close checklist')} held."}

    @reg(app, "get", "/close-checklists/review", "get_close_checklist",
         "Get the close checklist of one month with every close rule worked out",
         "Read one month's close checklist whole, in one call: the close window and the close day; each task CL-1 to CL-20 "
         "with its title, its owner or none, its due working day (WD-2 is the third last working day of the month, WD0 its "
         "last, WD1 to WD5 the first five of the next month; working days leave out Saturdays, Sundays and the holidays of "
         "Meridia), its state as recorded, who marked it done and when, its evidence or none, and its dependencies; the "
         "lock dates and when CL-20 set this month's lock date. Then under added_by_the_company: per task the due date and "
         "the timing (done, due today, overdue with the working days past after the due date up to and including today, or "
         "not yet due); and rule_measures, one row per task that is not plain done (a task done with no evidence is "
         "evidence missing; a task due today or overdue that depends on a task not done is blocked; a task with no owner is "
         "no owner named; a CL-7 or CL-15 done whose reconciliation does not tie is disagree, and one whose reconciliation's "
         "rules are silent is rules silent, worked out from the ledger's own bank and intercompany reads), then CL-20 always "
         "(a lock date set while any of CL-1 to CL-19 was not done is a control point; not yet set while tasks are open is "
         "as CK-7 asks), then the row 'Days of the close left' (the working days after today up to and including the close "
         "day, or none for a closed month). Each row has a standing in the words of the marks, a sentence and the "
         "dependency cell. Then proposal_the_rules_give. The month is November 2026 or 2026-11; empty, today or a hyphen is "
         "the month whose close window holds the company date, and the answer names the month read. A month with no "
         "checklist answers 404 with the sentence giving when its close window opens. It changes nothing.")
    def get_close_checklist(month: str | None = Query(None, description="The month, November 2026 or 2026-11. Empty, today or a hyphen is the month whose close window holds the company date.")):
        rec, read = checklist_or_404(month)
        r = checklist_review(d(), rec, today())
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        locks = d().get("gl_lock_dates", {})
        return {"id": rec["id"], "month": rec["period"], "month_written_out": rec["month"], "date_read_sentence": read,
                "window_start": rec["window_start"], "window_start_written_out": long_date(rec["window_start"]),
                "close_day": rec["close_day"], "close_day_written_out": long_date(rec["close_day"]),
                "tasks": rec["tasks"], "lock_date_set": rec.get("lock_date_set"),
                "lock_dates": [{**x, "date_written_out": long_date(x["date"])} for x in locks.values()],
                "drafts_on_file": {"close_checklist_reviews": len(rec.get("review_drafts", []))},
                "added_by_the_company": {
                    "tasks_worked_out": r["worked"], "closed": r["closed"], "working_days_of_the_close_left": r["days_left"],
                    "rule_measures": r["rows"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The close rules cover every task.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "Each task's owner marks it done, and the finance controller sets the lock date and names an "
                            "owner where none is named. The system changes nothing."}}

    @reg(app, "get", "/close-checklists/reviews", "list_close_checklist_reviews", "List the close checklist reviews saved for a month",
         "Read every close checklist review saved for one month, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved review changes nothing. With none saved the list is "
         "empty and a sentence says so. A month with no checklist answers 404.")
    def list_close_checklist_reviews(month: str | None = Query(None, description="The month, November 2026 or 2026-11.")):
        rec, read = checklist_or_404(month)
        items = rec.get("review_drafts", [])
        return {"count": len(items), "items": items, "checklist_id": rec["id"], "date_read_sentence": read,
                "sentence": f"{plural(len(items), 'review')} saved for {rec['month']}." if items else
                f"No review is saved for {rec['month']}."}

    @reg(app, "post", "/close-checklists/reviews", "save_close_checklist_review",
         "Save a close checklist review for the finance controller (draft)",
         "Save the review of one month's close checklist: the month, one row per task that is not plain done, CL-20 always "
         "and the row 'Days of the close left' (task, owner due and state, dependency, and a mark: met, due today, not yet "
         "due, overdue, blocked, evidence missing, no owner named, control point, disagree, rules silent, worked out), the "
         "proposal (for the finance controller, nothing to chase; tasks to chase; a control point first; the records "
         "disagree; the checklist does not cover it) and an optional summary. This is a draft: stored with who wrote it, a "
         "time and a version number, earlier versions kept. It marks no task done, names no owner and sets no lock date. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank; "
         "404 for a month with no checklist.")
    def save_close_checklist_review(body: ChecklistReview):
        rec, read = checklist_or_404(body.month)
        v = st.add_draft(rec, "review_drafts", {"month": rec["period"], "rows": [r.model_dump() for r in body.rows],
                                                "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "checklist_id": rec["id"], "draft": v,
                "message": f"Review version {v['version']} is saved for {rec['month']}. No task was marked done and no lock "
                           "date was set."}
