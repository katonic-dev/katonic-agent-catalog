"""Records, the module registration part: the registration rules MRR-1 to MRR-3, the modules open for registration and
the registration requests. One read measures every prerequisite of the module asked for, its sessions against the
student's timetable and the places left. Nothing here registers or removes a student: the registry officer decides.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import course_of, programme_of, student_of
from ..seed_registration import PASS_MARK
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("held", "missing", "cannot tell", "no clash", "clash", "places left", "full")
PROPOSALS = ("for the registry officer, a mark to confirm",
             "for the registry officer, a prerequisite missing",
             "for the registry officer, a timetable clash",
             "for the registry officer, the module is full",
             "for the registry officer, every prerequisite held, no clash and a place left")
DRAFTS = {"check_drafts": "module_registration_checks"}


def _overlap(a, b) -> bool:
    return a["day"] == b["day"] and a["start"] < b["end"] and b["start"] < a["end"]


def _session(s) -> str:
    return f"{s['kind']} on {s['day']}, {s['start']} to {s['end']}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def req_or_404(ident: str) -> dict:
        r = d().get("rc_registration_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("module registration request", ident.strip().upper(),
                            "The records system holds no module registration request with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def offering(mid):
        return d().get("rc_module_offerings", {}).get("spring offering of " + mid)

    def history(sid):
        return d().get("rc_module_history", {}).get("history of " + sid) or {"results": [], "registered": []}

    def title(mid):
        return (course_of(d(), mid) or {}).get("title", mid)

    def prerequisite_row(r, mid):
        held = [x for x in history(r["student_id"])["results"] if x["module_id"] == mid]
        said = f"{mid} {title(mid)} is a prerequisite of {r['module_id']}"
        if not held:
            return measure(mid, title(mid), "missing", f"{said}. The records hold no result in {mid} for "
                           f"{r['student_id']}, so it is missing under MRR-1.", r["student_id"])
        x = held[0]
        if not x["confirmed"]:
            return measure(mid, title(mid), "cannot tell", f"{said}. The mark held is {x['mark']}, not yet confirmed by an "
                           "exam board, so under MRR-1 it cannot be counted until it is confirmed.", r["student_id"])
        if x["mark"] < PASS_MARK:
            return measure(mid, title(mid), "missing", f"{said}. The confirmed mark is {x['mark']}, below the pass mark of "
                           f"{PASS_MARK}, so it is not passed and is missing under MRR-1.", r["student_id"])
        on = ", exactly the pass mark" if x["mark"] == PASS_MARK else ""
        return measure(mid, title(mid), "held", f"{said}. The confirmed mark is {x['mark']}{on}, so it is held under "
                       "MRR-1.", r["student_id"])

    def clash_row(r, off):
        rule = d()["rc_registration_rules"]["MRR-2"]["title"]
        mine = history(r["student_id"])["registered"]
        clashes, touching = [], []
        for other in mine:
            o = offering(other)
            if not o:
                continue
            for s in off["sessions"]:
                for t in o["sessions"]:
                    if _overlap(s, t):
                        clashes.append(f"the {_session(s)} overlaps {other} {title(other)}, {_session(t)}")
                    elif s["day"] == t["day"] and (s["end"] == t["start"] or t["end"] == s["start"]):
                        touching.append(f"{other} {title(other)}, {_session(t)}")
        sessions = join(_session(s) for s in off["sessions"])
        reg_words = join(f"{m} {title(m)}" for m in mine) if mine else "no module"
        if clashes:
            return measure("MRR-2", rule, "clash", f"The sessions of {r['module_id']} are: {sessions}. "
                           f"{r['student_id']} is registered for {reg_words}, and {join(clashes)}.", r["module_id"])
        touch = (f" A session of {r['module_id']} and {join(touching)} meet end to start, which is not an overlap."
                 if touching else "")
        so = "so" if not mine else "and"
        return measure("MRR-2", rule, "no clash", f"The sessions of {r['module_id']} are: {sessions}. "
                       f"{r['student_id']} is registered for {reg_words}, {so} no session overlaps.{touch}", r["module_id"])

    def places_row(r, off):
        rule = d()["rc_registration_rules"]["MRR-3"]["title"]
        left = off["capacity"] - off["registered"]
        said = (f"{r['module_id']} has a capacity of {off['capacity']} for the {off['term']} and "
                f"{plural(off['registered'], 'student')} registered")
        if left <= 0:
            return measure("MRR-3", rule, "full", f"{said}, so no place is left.", r["module_id"])
        last = ", the last place" if left == 1 else ""
        return measure("MRR-3", rule, "places left", f"{said}, so {plural(left, 'place')} {'is' if left == 1 else 'are'} "
                       f"left{last}.", r["module_id"])

    def whole(r: dict) -> dict:
        stu = student_of(d(), r["student_id"]) or {}
        prog = programme_of(d(), stu.get("programme_id")) or {}
        off = offering(r["module_id"])
        measures = [prerequisite_row(r, m) for m in off["prerequisites"]] + [clash_row(r, off), places_row(r, off)]
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("programme", f"{prog.get('id')} {prog.get('name')}"),
                 ("module asked for", f"{r['module_id']} {title(r['module_id'])}"), ("term", r["term"]),
                 ("received", long_date(r["received_on"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="The system registers and removes no student: the registry officer decides.")}

    @reg(app, "get", "/registration/rules", "get_module_registration_rules",
         "Get the module registration rules and the modules open for registration",
         "Read the registration rules MRR-1 to MRR-3, each with its id, title and words, and the modules open for "
         "registration in the spring term, each with its capacity, the students registered, its prerequisites and its "
         "sessions. It judges no request.")
    def get_module_registration_rules():
        return listing(list(d().get("rc_registration_rules", {}).values()),
                       offerings=list(d().get("rc_module_offerings", {}).values()),
                       sentence="The module registration rules are MRR-1 to MRR-3.")

    mrq_p = Path(..., description="The module registration request's id, for example MRQ-6601.")

    @reg(app, "get", "/registration/requests/{request_id}/review", "get_module_registration_review",
         "Get one module registration request with every prerequisite, clash and place measured",
         "Read one module registration request whole, in one call. First the request as held: the student, the module "
         "asked for, the term and the day it was received. Then, under added_by_the_university: the day of the review; the "
         "facts the reply opens with (student, programme, module asked for, term, received, status); and measures, one "
         "for each prerequisite of the module in order, then one for MRR-2, the student's timetable, and a last one for "
         "MRR-3, the places, each with a standing in the words of the marks (held, missing, cannot tell, no clash, clash, "
         "places left, full), a sentence with the marks, the sessions and the places, and a source. A mark exactly 40 "
         "passes, a session that starts when another ends does not overlap it, and the last place is a place left. The "
         "read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_module_registration_review(request_id: str = mrq_p):
        return whole(req_or_404(request_id))

    draft_operations(app, st, path="/registration/requests/{request_id}/checks", id_name="request_id",
                     id_example="MRQ-6601", record_or_404=req_or_404, field="check_drafts",
                     label="module_registration_checks", what="module registration check",
                     list_op="list_module_registration_checks", save_op="save_module_registration_check",
                     for_whom="registry officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a prerequisite or a registration rule", model_name="ModuleRegistrationCheck",
                     unchanged="The request is unchanged; no student is registered or removed.")
