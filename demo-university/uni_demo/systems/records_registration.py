"""Records, the module registration part: the registration rules MRR-1 to MRR-3, the modules open for registration and
the registration requests. One read measures every prerequisite of the module asked for, its sessions against the
student's timetable and the places left, and one change records what the registry officer decides: the student is
registered, or the request is refused.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import course_of, programme_of, student_of
from ..seed_registration import PASS_MARK
from . import decisions as dc
from .shared import StoredModel, draft_operations, join, measure, plural, received_only, worked

MARKS = ("held", "missing", "cannot tell", "no clash", "clash", "places left", "full")
PROPOSALS = ("for the registry officer, a mark to confirm",
             "for the registry officer, a prerequisite missing",
             "for the registry officer, a timetable clash",
             "for the registry officer, the module is full",
             "for the registry officer, every prerequisite held, no clash and a place left")
DRAFTS = {"check_drafts": "module_registration_checks"}


class RegistrationDecision(StoredModel):
    decision: Literal["register", "refuse"] = Field(..., description="register or refuse.")
    reason: str = Field("", description="Why. Needed with refuse.")
    draft_version: int = Field(..., ge=1, description="The version of the saved module registration check the decision "
                                                      "follows.")
    decided_by: str = Field(..., description="The staff id of the registry officer, for example STF-415.")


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
        mine = [m for m in history(r["student_id"])["registered"] if not (r["status"] == "registered" and
                                                                          m == r["module_id"])]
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
        if r["status"] == "registered":
            return measure("MRR-3", rule, "places left", f"{said}, {r['student_id']} in one of the places, taken on "
                           f"{r['id']}.", r["module_id"])
        if left <= 0:
            return measure("MRR-3", rule, "full", f"{said}, so no place is left.", r["module_id"])
        last = ", the last place" if left == 1 else ""
        return measure("MRR-3", rule, "places left", f"{said}, so {plural(left, 'place')} {'is' if left == 1 else 'are'} "
                       f"left{last}.", r["module_id"])

    def measures_of(r: dict) -> list:
        off = offering(r["module_id"])
        return [prerequisite_row(r, m) for m in off["prerequisites"]] + [clash_row(r, off), places_row(r, off)]

    def whole(r: dict) -> dict:
        stu = student_of(d(), r["student_id"]) or {}
        prog = programme_of(d(), stu.get("programme_id")) or {}
        measures = measures_of(r)
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"), ("programme", f"{prog.get('id')} {prog.get('name')}"),
                 ("module asked for", f"{r['module_id']} {title(r['module_id'])}"), ("term", r["term"]),
                 ("received", long_date(r["received_on"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="This read registers and removes no student: the registry officer decides.")}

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
         "passes, a session that starts when another ends does not overlap it, and the last place is a place left. A "
         "decided request carries the decision with who made it and when; one that is registered is measured beside the "
         "place and the sessions it took, not against them. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_module_registration_review(request_id: str = mrq_p):
        return whole(req_or_404(request_id))

    draft_operations(app, st, path="/registration/requests/{request_id}/checks", id_name="request_id",
                     id_example="MRQ-6601", record_or_404=req_or_404, field="check_drafts",
                     label="module_registration_checks", what="module registration check",
                     list_op="list_module_registration_checks", save_op="save_module_registration_check",
                     for_whom="registry officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a prerequisite or a registration rule", model_name="ModuleRegistrationCheck",
                     unchanged="The request is unchanged; no student is registered or removed.")

    def holds_of(sid: str) -> list:
        return (d().get("rc_advising_records", {}).get(f"advising record of {sid}") or {}).get("holds", [])

    @reg(app, "post", "/registration/requests/{request_id}/decision", "decide_module_registration",
         "Register a student on a module, or refuse (change)",
         "Record what the registry officer decides on one module registration request. register adds one to the students "
         "registered on the module and puts the module in the student's timetable, so the next request is measured against "
         "both, and sets the status to registered. refuse sets it to refused and stores what the refusal rests on. The "
         "answer gives any hold on the student's record, which the registration rules do not turn on. A refusal of the "
         "call gives the reason and changes nothing. 404: a module registration request or a member of staff not held. "
         "422: decided_by blank, or refuse without a reason. 409: the person is not the registry officer (RDR-1); the "
         "request is decided already (RDR-3); the draft version is not saved, or does not agree with the records: a "
         "mark that differs, a prerequisite or a rule with no row, or a row about nothing the records measure (RDR-2); "
         "register when a prerequisite is missing or its mark is not confirmed (MRR-1), a session clashes "
         "(MRR-2) or no place is left (MRR-3); refuse when every rule is met, or when a mark not yet confirmed is all that "
         "stands in the way (RDR-5).")
    def decide_module_registration(body: RegistrationDecision, request_id: str = mrq_p):
        with st.lock:
            r = req_or_404(request_id)
            reason = dc.said(body.reason)
            if body.decision == "refuse" and not reason:
                raise dc.not_valid("reason is blank. A refusal of a registration gives its reason.")
            person = dc.named_staff(d(), body.decided_by, field="decided_by", act="decides a module registration request",
                                    roles=dc.roles_of(d(), "rc_decision_rules", "decide_module_registration"))
            if r.get("decision"):
                dc.only_once(r["decision"], f"{r['id']} was {r['status']}")
            draft = dc.saved_draft(r, "check_drafts", body.draft_version, "module registration check")
            measures = measures_of(r)
            dc.draft_agrees(draft, measures, "module registration check")
            unmet = [x for x in measures if x["standing"] in ("missing", "clash", "full")]
            awaited = [x for x in measures if x["standing"] == "cannot tell"]
            facts = {"decision": body.decision, "draft_version": body.draft_version, "reason": reason}
            sid, mid = r["student_id"], r["module_id"]

            if body.decision == "register":
                if unmet or awaited:
                    raise dc.refused(f"{sid} cannot be registered on {mid}. " + " ".join(
                        x["sentence"] if x["item"].startswith("MOD") else f"{x['item']}: {x['sentence']}"
                        for x in measures if x in unmet or x in awaited))
                off = offering(mid)
                off["registered"] += 1
                d()["rc_module_history"].setdefault(
                    "history of " + sid, {"student_id": sid, "results": [], "registered": []})["registered"].append(mid)
                r["decision"] = note = dc.signed(st, person, **facts)
                r["status"] = "registered"
                message = (f"{sid} is registered on {mid} {title(mid)} for the {off['term']} by {dc.signed_words(note)}: "
                           f"{off['registered']} of {off['capacity']} places are taken.")
            else:
                if not unmet:
                    raise dc.refused(f"{r['id']} cannot be refused under RDR-5: " + (
                        "a mark not yet confirmed is awaited, and is no ground to refuse. " + awaited[0]["sentence"] if awaited
                        else "every rule MRR-1 to MRR-3 is met."))
                rests_on = [x["item"] for x in unmet]
                r["decision"] = note = dc.signed(st, person, **facts, rests_on=rests_on)
                r["status"] = "refused"
                message = f"{r['id']} is refused by {dc.signed_words(note)}, on {join(rests_on)}."
            holds = holds_of(sid)
            if holds:
                message += (f" The record of {sid} carries a hold placed by "
                            f"{join(h['placed_by'] + ': ' + h['reason'] for h in holds)}. The registration rules do not turn "
                            "on a hold.")
            st.save()
            return dc.applied(message, request_id=r["id"], request=received_only(r, DRAFTS),
                              offering=dict(offering(mid)), holds_on_the_record=[dict(h) for h in holds])
