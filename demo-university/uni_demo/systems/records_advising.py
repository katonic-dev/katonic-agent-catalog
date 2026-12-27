"""Records, the advising part: the brief rules ADB-1 to ADB-5, the students' advising records and the advising
appointments. One read sets out each section of a brief for the advisor from the record and the student's open
requests. Nothing here rates a student or contacts anyone: the advisor decides what to discuss.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_advising import DEADLINE_DAYS
from ..seed_common import days_between, long_date
from ..seed_records import programme_of, staff_of, student_of
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("on track", "credits short", "deadlines due", "none due", "hold", "no hold", "requests open", "none open",
         "cannot tell")
PROPOSALS = ("for the advisor, a record to confirm", "for the advisor, the brief ready")
DRAFTS = {"brief_drafts": "advising_briefs"}
DECIDED = ("approved", "granted", "refused", "withdrawn", "closed")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def ada_or_404(ident: str) -> dict:
        a = d().get("rc_advising_appointments", {}).get(ident.strip().upper())
        if a is None:
            raise not_found("advising appointment", ident.strip().upper(),
                            "The records system holds no advising appointment with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return a

    def m(rid, standing, sentence, source):
        return measure(rid, d()["rc_advising_rules"][rid]["title"], standing, sentence, source)

    def extended(sid: str, deadline: dict) -> dict:
        """A deadline of the advising record with the new day where an extension is granted to the student on it."""
        for r in d().get("rc_extension_requests", {}).values():
            work = d()["rc_assessments"][r["assessment_id"]]
            if (r["student_id"], work["course_id"], work["title"]) == (sid, deadline["module_id"], deadline["assessment"]) \
                    and r["status"] == "granted" and r.get("decision"):
                return {**deadline, "due_on": r["decision"]["new_deadline"], "granted_on": r["id"],
                        "extended": f"extended from {long_date(deadline['due_on'])} on {r['id']}, "}
        return deadline

    def whole(a: dict) -> dict:
        sid = a["student_id"]
        stu = student_of(d(), sid) or {}
        rec = d()["rc_advising_records"][f"advising record of {sid}"]
        src = f"advising record of {sid}"
        e, x = rec["credits_earned"], rec["credits_expected"]
        if e is None:
            one = m("ADB-1", "cannot tell", f"The record holds no credits earned against the {x} expected, so progress "
                                            "cannot be told.", src)
        elif x == 0:
            one = m("ADB-1", "on track", "No credits are expected yet at this point of the programme, so progress is on "
                                         "track.", src)
        elif e < x:
            one = m("ADB-1", "credits short", f"{e} credits earned against {x} expected, {x - e} short.", src)
        elif e == x:
            one = m("ADB-1", "on track", f"{e} credits earned, exactly the {x} expected, which is on track.", src)
        else:
            one = m("ADB-1", "on track", f"{e} credits earned against {x} expected.", src)
        due = [dl for dl in (extended(sid, x) for x in rec["deadlines"])
               if 0 <= days_between(a["on"], dl["due_on"]) <= DEADLINE_DAYS]
        if due:
            two = m("ADB-2", "deadlines due", "; ".join(
                f"{dl['assessment']} ({dl['module_id']}) due {long_date(dl['due_on'])}, {dl.get('extended', '')}"
                f"{plural(days_between(a['on'], dl['due_on']), 'day')} after the appointment" for dl in due) +
                (f"; the {DEADLINE_DAYS}th day is included" if any(days_between(a["on"], dl["due_on"]) == DEADLINE_DAYS
                                                                   for dl in due) else "") + ".",
                    ", ".join([src] + [dl["granted_on"] for dl in due if "granted_on" in dl]))
        else:
            two = m("ADB-2", "none due", f"No assessment deadline falls within {DEADLINE_DAYS} days of the "
                                         "appointment.", src)
        if rec["holds"]:
            three = m("ADB-3", "hold", "; ".join(f"A hold placed by {h['placed_by']}: {h['reason']}"
                                                 for h in rec["holds"]) + ".", src)
        else:
            three = m("ADB-3", "no hold", "No hold is on the record.", src)
        opened = [r for r in d().get("rc_extension_requests", {}).values()
                  if r["student_id"] == sid and not r["status"].startswith(DECIDED)]
        opened += [r for r in d().get("rc_interruption_requests", {}).values()
                   if r["student_id"] == sid and not r["status"].startswith(DECIDED)]
        if opened:
            four = m("ADB-4", "requests open", "; ".join(
                f"{r['id']}, {'an extension request' if r['id'].startswith('EXR') else 'an interruption request'}, "
                f"{r['status']}" for r in opened) + ".", ", ".join(r["id"] for r in opened))
        else:
            four = m("ADB-4", "none open", "No extension or interruption request awaits a decision.", sid)
        prog = programme_of(d(), stu.get("programme_id")) or {}
        adv = staff_of(d(), a["advisor_id"]) or {}
        facts = [("student", f"{sid} {stu.get('name')}"),
                 ("programme", f"{prog.get('id')} {prog.get('name')}, year {stu.get('year_of_study')}, {stu.get('mode')}"),
                 ("advisor", f"{a['advisor_id']} {adv.get('name')}"), ("appointment", long_date(a["on"])),
                 ("status:", a["status"])]
        return {**received_only(a, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, [one, two, three, four],
            decision_note="The system gives facts only, rates no student and contacts no one: the advisor decides what "
                          "to discuss.")}

    @reg(app, "get", "/advising/rules", "get_advising_rules", "Get the advising brief rules",
         "Read the advising brief rules ADB-1 to ADB-5, each with its id, title and words. It judges no student.")
    def get_advising_rules():
        return listing(list(d().get("rc_advising_rules", {}).values()),
                       sentence="The advising brief rules are ADB-1 to ADB-5.")

    ada_p = Path(..., description="The advising appointment's id, for example ADA-7901.")

    @reg(app, "get", "/advising/{appointment_id}/review", "get_advising_review",
         "Get one advising appointment with every section of the brief set out",
         "Read one advising appointment whole, in one call. First the appointment as held: the student, the advisor, the "
         "day and the status. Then, under added_by_the_university: the day of the review; the facts the reply opens with "
         "(student, programme, advisor, appointment, status); and measures, one for each section ADB-1 to ADB-4 in "
         "order, each with a standing in the words of the marks (on track, credits short or cannot tell for ADB-1; "
         "deadlines due or none due for ADB-2; hold or no hold for ADB-3; requests open or none open for ADB-4), a "
         "sentence with every credit, day and request, and a source. A deadline on the 14th day after the appointment is "
         "within it. A deadline extended by a granted request is given with its new day, the day it is extended from and "
         "the request. No section rates the student. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_advising_review(appointment_id: str = ada_p):
        return whole(ada_or_404(appointment_id))

    draft_operations(app, st, path="/advising/{appointment_id}/briefs", id_name="appointment_id",
                     id_example="ADA-7901", record_or_404=ada_or_404, field="brief_drafts", label="advising_briefs",
                     what="advising appointment brief", list_op="list_advising_briefs", save_op="save_advising_brief",
                     for_whom="advisor", marks=MARKS, proposals=PROPOSALS, item_words="a section of the brief",
                     model_name="AdvisingBrief",
                     unchanged="The student's record is unchanged; the brief rates no one and no one is contacted.")
