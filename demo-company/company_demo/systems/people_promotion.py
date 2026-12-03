"""People, part 9: Promotion Case Preparation (PM-1 to PM-6), registered on the people app.

For one promotion nomination the system reads the employee from the register, the grade history, the two latest yearly
performance ratings, the mandatory training records as at the day of the nomination and the formal warnings, and
measures each promotion criterion: met, not met, disagree where the nomination and the grade history give the time in
grade otherwise, or cannot tell where a record is missing. A warning's detail and a note marked as holding personal
details are never read. Nothing here promotes anyone, changes a grade or changes a record.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, reg
from ..seed_common import whole_months_between
from ..seed_registry import GRADE_RANK, employee_of, named
from .people_checks import first_of, person
from .people_shared import draft_model, join, long_date, measure, not_held, plural, row_model, strip, who
from .people_training import due_date

PM_MARKS = ("met", "not met", "disagree", "cannot tell", "personal data point")
PM_PROPOSALS = ("for the promotion panel, every criterion met", "for the promotion panel, a criterion not met",
                "for the line manager, the records disagree", "for the HR business partner, records to complete before the panel")
RULES = ("PM-1", "PM-2", "PM-3", "PM-4", "PM-5", "PM-6")
NAMES = {"PM-1": "PM-1 grade step", "PM-2": "PM-2 time in grade", "PM-3": "PM-3 performance ratings",
         "PM-4": "PM-4 mandatory training", "PM-5": "PM-5 formal warnings", "PM-6": "PM-6 nominated by"}
GOOD = ("strong", "exceptional")


def training_as_at(d: dict, emp: str, day: str) -> tuple[str, str, list]:
    """The standing of PM-4 and its sentence: every mandatory course current on the day, read with the completions
    recorded on or before it."""
    courses = d.get("pp_mandatory_courses", {})
    held = sorted((r for r in d.get("pp_mandatory_training", {}).values() if r["employee_id"] == emp), key=lambda r: r["id"])
    if not held:
        return "met", "The people system holds no mandatory training record for the employee: no course is due.", []
    over, unknown, fine = [], [], []
    for r in held:
        c = courses.get(r["course_id"], {"name": r["course_id"], "renewal_months": None})
        done = [x for x in r.get("completions", []) if x <= day]
        due = due_date({**r, "completions": done}, c)
        if due is None:
            unknown.append(f"{r['id']} {c['name']}, " + ("no completion recorded by then" if not done else "no renewal period held"))
        elif due < day:
            over.append(f"{r['id']} {c['name']}, due {long_date(due)}")
        else:
            fine.append(f"{r['id']} due {long_date(due)}")
    head = f"On {long_date(day)}: "
    if over:
        return "not met", head + f"overdue {join(over)}" + (f"; current {join(fine)}" if fine else "") + ".", [r["id"] for r in held]
    if unknown:
        return "cannot tell", head + f"cannot be told for {join(unknown)}" + (f"; current {join(fine)}" if fine else "") + ".", [r["id"] for r in held]
    return "met", head + f"every course current ({join(fine)}).", [r["id"] for r in held]


def held_for(d: dict, records: str, emp: str) -> dict:
    """The one record of a per-employee set (grade history, ratings, warnings) held for the employee, or {}."""
    return next((r for r in d.get(records, {}).values() if r.get("employee_id") == emp), {})


def case(d: dict, n: dict) -> dict:
    emp = employee_of(d, n["employee_id"]) or {}
    day = n["nominated_on"]
    rows, stand = [], {}

    def add(rule, standing, sentence, source, **facts):
        rows.append(measure(NAMES[rule], rule, standing, sentence, source, **facts))
        stand[rule] = standing

    # PM-1
    now, to = emp.get("grade"), n["proposed_grade"]
    step = GRADE_RANK.get(to, 0) - GRADE_RANK.get(now, 0)
    add("PM-1", "met" if step == 1 else "not met",
        f"{now} on the register to {to} proposed: " + ("one grade above." if step == 1 else
                                                        f"{plural(step, 'grade')} above, not one." if step > 1 else "not above."),
        "the register and the nomination", grade_now=now, grade_proposed=to, grades_above=step)
    # PM-2
    hist = held_for(d, "pp_grade_history", n["employee_id"]).get("grades", [])
    since = next((g["from"] for g in reversed(hist) if g["grade"] == now), None)
    stated = n.get("months_in_grade_stated")
    if since is None:
        add("PM-2", "cannot tell", f"The grade history holds no date from which {now} is held: the time in grade cannot be "
                                   "told.", "the grade history")
    else:
        months = whole_months_between(since, day)
        by_history = f"{plural(months, 'whole month')} in {now} since {long_date(since)}"
        if stated is not None and stated != months:
            add("PM-2", "disagree", f"By the nomination, {plural(stated, 'month')} in grade; by the grade history, "
                                    f"{by_history}, on {long_date(day)}, against 18. Neither is chosen.",
                "the nomination and the grade history", months_by_the_history=months, months_by_the_nomination=stated)
        else:
            tail = (", exactly the 18 the rule asks." if months == 18 else ", at least 18." if months > 18
                    else f", short of 18 by {18 - months}.")
            add("PM-2", "met" if months >= 18 else "not met", f"{by_history[0].upper() + by_history[1:]}, on {long_date(day)}{tail}",
                "the grade history", months_in_grade=months, grade_from=since)
    # PM-3
    year = int(day[:4])
    ratings = held_for(d, "pp_performance_ratings", n["employee_id"]).get("ratings", {})
    years = [str(year - 2), str(year - 1)]
    got = [(y, ratings.get(y)) for y in years]
    words = "; ".join(f"{y} {r}" if r else f"{y} not recorded" for y, r in got)
    if any(r is None for _, r in got):
        add("PM-3", "cannot tell", f"{words}: a rating is not recorded, so the rule cannot be told.", "the performance ratings")
    else:
        ok = all(r in GOOD for _, r in got)
        add("PM-3", "met" if ok else "not met", f"{words}: " + ("each strong or exceptional." if ok else
                                                               "a rating below strong."), "the performance ratings")
    # PM-4
    st, sentence, records = training_as_at(d, n["employee_id"], day)
    add("PM-4", st, sentence, "the training records", records=records)
    # PM-5
    live = [w for w in held_for(d, "pp_formal_warnings", n["employee_id"]).get("warnings", [])
            if w["given_on"] <= day <= w["live_until"]]
    if live:
        add("PM-5", "not met", f"{plural(len(live), 'formal warning')} live on {long_date(day)}, given "
                               f"{join(long_date(w['given_on']) for w in live)} and live until "
                               f"{join(long_date(w['live_until']) for w in live)}; the detail is withheld by the system.",
            "the formal warnings", live=len(live))
    else:
        add("PM-5", "met", f"No formal warning live on {long_date(day)}.", "the formal warnings", live=0)
    # PM-6
    mgr = emp.get("manager_id")
    ok = n["nominated_by"] == mgr
    add("PM-6", "met" if ok else "not met", f"Nominated by {who(d, n['nominated_by'])}, " +
        ("the line manager on the register." if ok else f"who is not the line manager on the register, {who(d, mgr)}."),
        "the register and the nomination", nominated_by=n["nominated_by"], line_manager=mgr)
    withheld = sum(1 for x in n.get("notes", []) if x.get("personal_details"))
    if withheld:
        rows.append(measure("Note on the nomination", "personal data", "personal data point",
                            f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                            "the nomination"))
    found = list(stand.values())
    proposal = first_of(found, [("not met", PM_PROPOSALS[1]), ("disagree", PM_PROPOSALS[2]), ("cannot tell", PM_PROPOSALS[3])],
                        PM_PROPOSALS[0])
    sentence = (f"Promotion nomination {n['id']}: {named(d, n['employee_id'])}, {emp.get('title')}, {now} to {to}, "
                f"{n['proposed_title']}, nominated by {named(d, n['nominated_by'])} on {long_date(day)}.")
    return {"rows": rows, "proposal": proposal, "notes_withheld": withheld, "case_sentence": sentence}


PM_ROW = row_model("PromotionCaseRow", "criterion", "The criterion, for example PM-2 time in grade, or Note on the nomination. "
                   "Never a hyphen.", "what_the_records_show", "source",
                   "The record the row rests on (the register, the grade history, the ratings, the training records, the "
                   "formal warnings, the nomination). A hyphen when there is none.", PM_MARKS)
PM_DRAFT = draft_model("PromotionCase", PM_ROW, PM_PROPOSALS,
                       "PM-1 to PM-6 a row each, in order; then a personal data point row for a withheld note.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def nomination_or_404(nid: str) -> dict:
        key = nid.strip().upper()
        n = d().get("pp_promotion_nominations", {}).get(key)
        if n is None:
            raise not_held("promotion nomination", key, "Nothing else was looked up and nothing was saved.")
        return n

    @reg(app, "get", "/promotion-nominations/{nomination_id}/case", "get_promotion_case",
         "Get a promotion nomination with each promotion criterion measured",
         "Read one promotion nomination whole, in one call: the nomination (proposed grade and title, who nominated and "
         "when, any time in grade it states), the employee from the register (position, title, grade, cost centre, line "
         "manager, start date), the grade history, the yearly performance ratings, the mandatory training records with "
         "their completions, and the count of formal warnings live (a warning's detail is never in the read; notes are "
         "never in the read, the count withheld is given). Under added_by_the_company: the case sentence and "
         "rule_measures, one row per criterion PM-1 to PM-6 in order, then a personal data point row for a withheld note. "
         "Each row has a standing (met, not met, disagree, cannot tell, personal data point), a sentence with the figures "
         "and dates, the source and the facts. Exactly 18 whole months in grade meets PM-2; where the nomination states "
         "another time in grade, PM-2 gives each after its record, neither chosen. Mandatory training is read as at the "
         "day of the nomination. Then proposal_the_rules_give. It promotes no one and changes no record. An id not held "
         "answers 404.")
    def get_promotion_case(nomination_id: str = Path(..., description="The nomination's id, for example PRN-5601.")):
        n = nomination_or_404(nomination_id)
        r = case(d(), n)
        emp = n["employee_id"]
        warnings = held_for(d(), "pp_formal_warnings", emp).get("warnings", [])
        return {**strip(n, "notes", "case_drafts"), "employee_from_the_register": person(d(), emp),
                "grade_history": held_for(d(), "pp_grade_history", emp).get("grades", []),
                "performance_ratings": held_for(d(), "pp_performance_ratings", emp).get("ratings", {}),
                "mandatory_training": [{k: v for k, v in t.items() if k != "notes"}
                                       for t in d().get("pp_mandatory_training", {}).values() if t["employee_id"] == emp],
                "formal_warnings_held": len(warnings), "notes_withheld": r["notes_withheld"],
                "rules": list(d().get("pp_promotion_rules", {}).values()),
                "drafts_on_file": {"promotion_cases": len(n.get("case_drafts", []))},
                "added_by_the_company": {"case_sentence": r["case_sentence"], "rule_measures": r["rows"],
                                         "proposal_the_rules_give": r["proposal"],
                                         "note": "The promotion panel decides. The system names the records only."}}

    @reg(app, "get", "/promotion-nominations/{nomination_id}/cases", "list_promotion_cases",
         "List the promotion cases saved on a nomination",
         "Read every promotion case saved on one nomination, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so. An id "
         "not held answers 404.")
    def list_promotion_cases(nomination_id: str = Path(..., description="The nomination's id, for example PRN-5601.")):
        n = nomination_or_404(nomination_id)
        items = n.get("case_drafts", [])
        return {"count": len(items), "items": items, "nomination_id": n["id"],
                "sentence": f"{plural(len(items), 'case')} saved on {n['id']}." if items else f"No case is saved on {n['id']}."}

    @reg(app, "post", "/promotion-nominations/{nomination_id}/cases", "save_promotion_case",
         "Save a promotion case for the promotion panel (draft)",
         "Save the case of one promotion nomination: the rows (criterion, what the records show, the source, and a mark: "
         + ", ".join(PM_MARKS) + "), the proposal (" + "; ".join(PM_PROPOSALS) + ") and an optional summary. This is a "
         "draft: kept on the nomination with who wrote it, a time and a version number, earlier versions kept. It promotes "
         "no one and changes no record. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above or no row is sent; 404 for a nomination not held.")
    def save_promotion_case(body: PM_DRAFT, nomination_id: str = Path(..., description="The nomination's id.")):  # type: ignore[valid-type]
        n = nomination_or_404(nomination_id)
        v = st.add_draft(n, "case_drafts", {"nomination_id": n["id"], "rows": [r.model_dump() for r in body.rows],
                                            "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "nomination_id": n["id"], "draft": v,
                "message": f"Case version {v['version']} is saved on {n['id']}. No one was promoted and no record was changed."}


__all__ = ["register", "case", "PM_MARKS", "PM_PROPOSALS"]
