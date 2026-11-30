"""People, part 2: onboarding cases (Onboarding Readiness, ON-1 to ON-9), registered on the people app.

For a starter the system works out the working days from today to the start date (today left out, the start date counted),
each task's due date counted back in working days from the start date, whether an open task is late, due today or not yet
due and the working days late, the figures under each record where the task and its record disagree, and the one proposed
action per task. The clock's list gives the cases starting in the next 10 working days. The readiness is saved as a draft.
Nothing here completes a task, orders anything or moves a start date.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, reg
from ..seed_registry import employee_of, entity_of, named
from .people_shared import (add_working_days, draft_model, facts_of, first_that_applies, long_date, long_time, measure,
                            not_held, plural, read_date, row_model, strip, wd, who, working_days_before)

DUE_DAYS = {"ON-1": 10, "ON-2": 3, "ON-3": 10, "ON-4": 2, "ON-5": 5, "ON-6": 5, "ON-7": 3, "ON-8": 3}
OWNER = {"ON-1": "the recruiter", "ON-2": "the HR officer", "ON-3": "IT", "ON-4": "IT", "ON-5": "the hiring manager",
         "ON-6": "the hiring manager", "ON-7": "the onboarding coordinator", "ON-8": "payroll"}
MARKS = ("done", "reported done", "open", "due today", "late", "disagree", "rules silent", "personal data point")
ACTIONS = ("no action", "ask the owner for the record", "keep on the list", "confirm with the owner today",
           "chase the owner today", "settle the two records first", "for the onboarding coordinator to decide",
           "for the onboarding coordinator to read in the people system")
ACTION_OF = dict(zip(MARKS, ACTIONS[:5] + ACTIONS[5:]))
PROPOSALS = ("for the onboarding coordinator, on track", "for the onboarding coordinator, tasks due today",
             "for the onboarding coordinator, tasks late", "for the onboarding coordinator, the records disagree",
             "for the onboarding coordinator, the rules do not cover it")


def done_text(d: dict, rule: str, rec: dict) -> str:
    on = long_date(rec["done_on"])
    if rule == "ON-1":
        return f"the signature record shows it signed by the starter on {on}"
    if rule == "ON-2":
        return f"checked on {on}, category \"{rec.get('category')}\""
    if rule == "ON-6":
        return f"{named(d, rec.get('buddy_id'))} named as buddy on {on}"
    if rule == "ON-7":
        return f"booked on {on}" + (f" for {long_time(rec['booked_for'])}" if rec.get("booked_for") else "")
    return f"{rec['kind'][4:]} recorded on {on}" + (f" by {named(d, rec['by'])}" if rec.get("by") else "")


def timing(due: str, today: str) -> tuple[str, int]:
    if due < today:
        return "late", wd(due, today)
    return ("due today", 0) if due == today else ("open", 0)


def readiness(d: dict, case: dict, today: str) -> dict:
    start = case["start_date"]
    rows, stand = [], []
    for t in case["tasks"]:
        rule, rec, rep = t["rule"], t["record"] or {}, t.get("reported")
        due = working_days_before(start, DUE_DAYS[rule])
        item = f"{rule} {t['name']}"
        owner = OWNER[rule]
        facts = {"owner": owner, "due_date": due, "due_date_written_out": long_date(due)}
        when, late = timing(due, today)
        late_text = f"due {long_date(due)}" + (f", {plural(late, 'working day')} late" if when == "late" else
                                               ", due today, not late" if when == "due today" else ", not yet due")
        if rec.get("done_on"):
            standing = "done"
            sentence = f"Done: {done_text(d, rule, rec)} (due {long_date(due)})."
        elif rule == "ON-1" and rep and rec.get("sent_on"):
            standing = "disagree"
            sentence = (f"By the task, reported done by {who(d, rep['by'])}, on {long_time(rep['at'])}. By the signature "
                        f"record, sent to the starter on {long_date(rec['sent_on'])} and not signed, {late_text}. Neither is "
                        "chosen.")
            facts.update(by_the_task="reported done", by_the_signature_record="not signed",
                         working_days_late_by_the_record=late if when == "late" else 0)
        elif rule == "ON-5" and not rep and case.get("rejoining") and case.get("accounts_from_earlier_employment"):
            earlier = facts_of(d, case["employee_id"]).get("earlier_employment") or {}
            standing = "rules silent"
            sentence = (f"No account request. The system: the starter's accounts from the earlier employment"
                        + (f" (to {long_date(earlier['to'])})" if earlier.get("to") else "")
                        + f" are {case['accounts_from_earlier_employment']}. ON-5 names a request, and the rules say nothing "
                        f"on accounts kept from an earlier employment. Due {long_date(due)}, given and not called late.")
        elif rep:
            standing = "reported done"
            sentence = (f"Reported done by {who(d, rep['by'])}, on {long_time(rep['at'])}; no {rec.get('kind', 'record')[4:]} "
                        f"shows it. Due {long_date(due)}.")
        else:
            standing = when
            sentence = f"Open, {late_text}."
            if when == "late":
                facts["working_days_late"] = late
        rows.append({**measure(item, rule, standing, sentence, rec.get("kind", "the case"), **facts),
                     "proposed_action": ACTION_OF[standing]})
        stand.append(standing)
    withheld = sum(1 for n in case.get("notes", []) if n.get("personal_details"))
    if withheld:
        rows.append({**measure("Note on the case", "ON-9", "personal data point",
                               f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                               "the case"), "proposed_action": ACTIONS[7]})
    proposal = first_that_applies(stand, [("rules silent", PROPOSALS[4]), ("disagree", PROPOSALS[3]),
                                          ("late", PROPOSALS[2]), ("due today", PROPOSALS[1]), ("", PROPOSALS[0])])
    return {"rows": rows, "proposal": proposal, "notes_withheld": withheld}


ROW = row_model("OnboardingReadinessRow", "task", "The task by its rule and name (ON-5 system accounts requested), or Note "
                "on the case. Never a hyphen.", "what_the_records_show", "proposed_action",
                "One of: " + "; ".join(ACTIONS) + ".", MARKS, last_choices=ACTIONS)
DRAFT = draft_model("OnboardingReadiness", ROW, PROPOSALS,
                    "ON-1 to ON-8 a row each, in order; then a personal data point row for a withheld note.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def case_or_404(case_id: str) -> dict:
        key = case_id.strip().upper()
        c = d().get("pp_onboarding", {}).get(key)
        if c is None:
            raise not_held("onboarding case", key, "Nothing else was looked up and nothing was saved.")
        return c

    def starter(c: dict) -> dict:
        emp = employee_of(d(), c["employee_id"]) or {}
        return {"employee": named(d(), c["employee_id"]), "position_id": emp.get("position_id"), "title": emp.get("title"),
                "entity": (entity_of(d(), emp.get("entity_id")) or {}).get("name"), "manager": who(d(), emp.get("manager_id")),
                "start_date_on_the_register": emp.get("start_date")}

    @reg(app, "get", "/onboarding", "list_onboarding_due", "List the onboarding cases starting in the next 10 working days",
         "List the onboarding cases whose start date falls in the next 10 working days after a day (the day itself left "
         "out, the tenth working day counted): on 30 Nov 2026 that is 1 Dec to 14 Dec 2026. Each comes with its id, the "
         "starter, the start date and the working days to it. The clock's run reads this list each working day at 08:00 and "
         "checks each case on its own. The day is 2026-11-30 or 30 Nov 2026; empty, today or a hyphen is the company's date, "
         "and the answer names the day read. With none in the window the list is empty and a sentence says so. It reads "
         "only.")
    def list_onboarding_due(on_date: str | None = Query(None, description="The day the window counts from. Empty, today or a "
                                                                          "hyphen is the company's date.")):
        day, read = read_date(on_date, st.settings.company_today)
        last = add_working_days(day, 10)
        first = add_working_days(day, 1)
        items = sorted(({"id": c["id"], "employee_id": c["employee_id"], "employee": named(d(), c["employee_id"]),
                         "start_date": c["start_date"], "start_date_written_out": long_date(c["start_date"]),
                         "working_days_to_start": wd(day, c["start_date"])}
                        for c in d().get("pp_onboarding", {}).values() if day < c["start_date"] <= last),
                       key=lambda x: (x["start_date"], x["id"]))
        return {"count": len(items), "items": items, "date_read": day, "date_read_sentence": read,
                "window": {"first": first, "last": last},
                "sentence": (f"{plural(len(items), 'case')} start from {long_date(first)} to {long_date(last)}." if items else
                             f"No onboarding case starts from {long_date(first)} to {long_date(last)}.")}

    @reg(app, "get", "/onboarding/{case_id}/readiness", "get_onboarding_readiness",
         "Get an onboarding case with each task's due date and state worked out",
         "Read one onboarding case whole, in one call: the starter from the register (position, entity, manager), the start "
         "date, whether the starter is rejoining; each task ON-1 to ON-8 with its owner, its record (the signature record, "
         "the right to work check with its category only, the equipment order and delivery, the account request, the buddy "
         "named, the induction booking, the payroll set-up), done_on when the record shows it done, and any report a person "
         "made. Notes on the case are never in the read; the count withheld as holding personal details is given. Under "
         "added_by_the_company: the working days from today to the start date (today left out, the start date counted), "
         "and rule_measures, one row per task in order, then a personal data point row for a withheld note. Each row has a "
         "standing (done, reported done, open, due today, late, disagree, rules silent, personal data point), the due date "
         "(counted back in working days from the start date: ON-1 and ON-3 10, ON-5 and ON-6 5, ON-2, ON-7 and ON-8 3, ON-4 "
         "2; public holidays left out), the working days late (an open task is late when its due date is before today; a "
         "task due today is not late), the figures under each record where the task and its record disagree, the system's "
         "sentence where the rules hold nothing, and proposed_action, the one action for the task. Then "
         "proposal_the_rules_give. It completes no task. An id not held answers 404.")
    def get_onboarding_readiness(case_id: str = Path(..., description="The onboarding case's id, for example ONB-5401.")):
        c = case_or_404(case_id)
        r = readiness(d(), c, today())
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        to_start = wd(today(), c["start_date"]) if c["start_date"] > today() else 0
        return {**strip(c, "notes", "readiness_drafts"), "starter": starter(c),
                "notes_withheld": r["notes_withheld"],
                "drafts_on_file": {"onboarding_readiness_checks": len(c.get("readiness_drafts", []))},
                "added_by_the_company": {
                    "working_days_to_start": to_start,
                    "start_sentence": (f"{plural(to_start, 'working day')} from {long_date(today())} to the start date, "
                                       f"{long_date(c['start_date'])}." if c["start_date"] > today() else
                                       f"The starter started on {long_date(c['start_date'])}."),
                    "rule_measures": r["rows"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The onboarding rules cover every task.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only. It completes no task, orders nothing and moves no start "
                            "date. Each task's owner records that a task is done."}}

    @reg(app, "get", "/onboarding/{case_id}/readiness-checks", "list_onboarding_readiness_checks",
         "List the onboarding readiness checks saved on a case",
         "Read every onboarding readiness check saved on one case, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is empty "
         "and a sentence says so. An id not held answers 404.")
    def list_onboarding_readiness_checks(case_id: str = Path(..., description="The onboarding case's id, for example ONB-5401.")):
        c = case_or_404(case_id)
        items = c.get("readiness_drafts", [])
        return {"count": len(items), "items": items, "case_id": c["id"],
                "sentence": f"{plural(len(items), 'check')} saved on {c['id']}." if items else f"No check is saved on {c['id']}."}

    @reg(app, "post", "/onboarding/{case_id}/readiness-checks", "save_onboarding_readiness",
         "Save an onboarding readiness check for the onboarding coordinator (draft)",
         "Save the readiness check of one onboarding case: the rows (task, what the records show, the proposed action: "
         + "; ".join(ACTIONS) + "; and a mark: " + ", ".join(MARKS) + "), the proposal (for the onboarding coordinator, on "
         "track; tasks due today; tasks late; the records disagree; the rules do not cover it) and an optional summary. This "
         "is a draft: kept on the case with who wrote it, a time and a version number, earlier versions kept. It completes "
         "no task. Refused with 422, and nothing saved, when a mark, an action or the proposal is not one of the words above "
         "or no row is sent; 404 for a case not held.")
    def save_onboarding_readiness(body: DRAFT, case_id: str = Path(..., description="The onboarding case's id.")):  # type: ignore[valid-type]
        c = case_or_404(case_id)
        v = st.add_draft(c, "readiness_drafts", {"case_id": c["id"], "rows": [r.model_dump() for r in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "case_id": c["id"], "draft": v,
                "message": f"Readiness check version {v['version']} is saved on {c['id']}. No task was changed."}
