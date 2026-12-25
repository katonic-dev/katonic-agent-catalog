"""Records, the exam boards part: the readiness rules EBR-1 to EBR-4 and the exam boards. One read measures every module
a board considers: the marks entered, the moderation and the mark changes made after it. One change records whether the
moderator accepts or reverses such a mark change. Nothing here decides progression: the exam board decides.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_records import course_of, programme_of, staff_of
from . import decisions as dc
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("ready", "marks missing", "not moderated", "changed after moderation", "cannot tell")
PROPOSALS = ("for the exam board secretary, a record to confirm",
             "for the exam board secretary, marks to enter before the board",
             "for the exam board secretary, a mark change to review",
             "for the exam board secretary, modules to moderate",
             "for the exam board secretary, every module ready for the board")
DRAFTS = {"check_drafts": "exam_board_readiness_checks"}


class MarkChangeDecision(ForgivingModel):
    decision: Literal["accept", "reverse"] = Field(..., description="accept keeps the changed mark; reverse puts the "
                                                                    "earlier mark back.")
    reason: str = Field(..., description="Why the change is accepted or reversed.")
    decided_by: str = Field(..., description="The staff id of the module's moderator, for example STF-429.")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def board_or_404(ident: str) -> dict:
        b = d().get("rc_exam_boards", {}).get(ident.strip().upper())
        if b is None:
            raise not_found("exam board", ident.strip().upper(),
                            "The records system holds no exam board with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return b

    def who(sid):
        return f"{sid} {(staff_of(d(), sid) or {}).get('name', '')}".strip()

    def change_words(c):
        return (f"{c['student_id']} from {c['from']} to {c['to']} on {long_date(c['on'])} by {who(c['by'])}, "
                f"\"{c['reason']}\"")

    def decided_words(c):
        note = c["decision"]
        what = f"accepted, so the mark is {c['to']}" if note["decision"] == "accept" else \
            f"reversed, so the mark is {c['from']}"
        return f"{change_words(c)}, {what}, by {dc.signed_words(note)}"

    def module_row(b, m):
        mod = course_of(d(), m["module_id"]) or {}
        title = mod.get("title", m["module_id"])
        mo = m["moderation"]
        entered = m["enrolled"] - len(m["missing_marks"])
        parts = [f"{entered} of {plural(m['enrolled'], 'student')} enrolled have a mark entered"]
        faults = []
        if m["missing_marks"]:
            parts.append(f"no mark is entered for {join(m['missing_marks'])}")
            faults.append("marks missing")
        if mo["status"] == "moderated":
            parts.append(f"moderated on {long_date(mo['on'])} by {who(mo['by'])}")
            after = [c for c in m["changes"] if c["on"] > mo["on"] and not c.get("decision")]
            same = [c for c in m["changes"] if c["on"] == mo["on"] and not c.get("decision")]
            decided = [c for c in m["changes"] if c.get("decision")]
            before = [c for c in m["changes"] if c["on"] < mo["on"]]
            if after:
                parts.append(f"changed after moderation: {join(change_words(c) for c in after)}")
                faults.append("changed after moderation")
            if same:
                parts.append(f"changed on the day of the moderation, which the log gives no time for: "
                             f"{join(change_words(c) for c in same)}")
                faults.append("cannot tell")
            if before:
                parts.append(f"changed before moderation, and so moderated: {join(change_words(c) for c in before)}")
            if decided:
                parts.append(f"a mark change decided by the moderator: {join(decided_words(c) for c in decided)}")
        elif mo["status"] == "not moderated":
            parts.append("not moderated: the records hold no moderation")
            faults.append("not moderated")
        else:
            parts.append(f"moderation {mo['status']}, with {who(mo['by'])}")
            faults.append("cannot tell")
        order = ["cannot tell", "marks missing", "changed after moderation", "not moderated"]
        standing = next((s for s in order if s in faults), "ready")
        sentence = "; ".join(parts) + "."
        sentence = sentence[0].upper() + sentence[1:]
        if standing == "ready":
            sentence += (" Every rule EBR-1 to EBR-3 is met." if not any(c.get("decision") for c in m["changes"]) else
                         " EBR-1 and EBR-2 are met, and the moderator has decided each mark change under RDR-8.")
        return measure(m["module_id"], title, standing, sentence, b["id"])

    def whole(b: dict) -> dict:
        prog = programme_of(d(), b["programme_id"]) or {}
        measures = [module_row(b, m) for m in b["modules"]]
        facts = [("programme", f"{prog.get('id')} {prog.get('name')}"), ("year of study", str(b["year_of_study"])),
                 ("board meets", long_date(b["meets_on"])), ("modules", str(len(b["modules"]))),
                 ("status:", b["status"])]
        return {**received_only(b, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="This read changes no mark and decides no progression: the exam board decides.")}

    @reg(app, "get", "/exam-boards/rules", "get_exam_board_readiness_rules", "Get the exam board readiness rules",
         "Read the readiness rules EBR-1 to EBR-4, each with its id, title and words. It judges no board.")
    def get_exam_board_readiness_rules():
        return listing(list(d().get("rc_board_rules", {}).values()),
                       sentence="The exam board readiness rules are EBR-1 to EBR-4.")

    exb_p = Path(..., description="The exam board's id, for example EXB-6701.")

    @reg(app, "get", "/exam-boards/{board_id}/review", "get_exam_board_readiness_review",
         "Get one exam board with every module's marks, moderation and changes measured",
         "Read one exam board whole, in one call. First the board as held: the programme, the year of study, the day it "
         "meets and each module it considers, with the students enrolled, the students without a mark, the moderation "
         "record and the log of mark changes. Then, under added_by_the_university: the day of the review; the facts the "
         "reply opens with (programme, year of study, board meets, modules, status); and measures, one for each module in "
         "the board's order, each with a standing in the words of the marks (ready, marks missing, not moderated, changed "
         "after moderation, cannot tell), a sentence with the marks entered, the moderation and every change, and a "
         "source. A change made before the moderation is part of what was moderated, and one the moderator has accepted or "
         "reversed does not stand in the way of the module. The read changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_exam_board_readiness_review(board_id: str = exb_p):
        return whole(board_or_404(board_id))

    draft_operations(app, st, path="/exam-boards/{board_id}/checks", id_name="board_id", id_example="EXB-6701",
                     record_or_404=board_or_404, field="check_drafts", label="exam_board_readiness_checks",
                     what="exam board readiness check", list_op="list_exam_board_readiness_checks",
                     save_op="save_exam_board_readiness_check", for_whom="exam board secretary", marks=MARKS,
                     proposals=PROPOSALS, item_words="a module the board considers",
                     model_name="ExamBoardReadinessCheck",
                     unchanged="The board's records are unchanged; no mark is changed and no progression is decided.")

    @reg(app, "post", "/exam-boards/{board_id}/modules/{module_id}/changes/{student_id}/decision", "decide_mark_change",
         "Accept or reverse a mark change made after moderation (change)",
         "Record what the moderator of a module decides on a mark change made on the day of the moderation or later. accept "
         "keeps the changed mark. reverse puts the earlier mark back, on the board and in the student's module results "
         "where they hold it unconfirmed. The decision stays on the log beside the change, and the module is "
         "then read without it as a fault. It confirms no mark: the exam board does. A refusal of the call gives the "
         "reason and changes nothing. 404: an exam board, a module of the board, a mark change of the student or a member of "
         "staff not held. 422: reason or decided_by blank. 409: the change was made before the moderation, or the module "
         "is not moderated, so there is nothing to decide; the change is decided already (RDR-3); the person made the "
         "change, or is not the moderator of the module (RDR-8); reverse when an exam board has confirmed the mark.")
    def decide_mark_change(body: MarkChangeDecision, board_id: str = exb_p,
                           module_id: str = Path(..., description="The module's id, for example MOD-301."),
                           student_id: str = Path(..., description="The id of the student whose mark was changed, for "
                                                                   "example STU-24011.")):
        with st.lock:
            b = board_or_404(board_id)
            mid, sid = module_id.strip().upper(), student_id.strip().upper()
            m = next((x for x in b["modules"] if x["module_id"] == mid), None)
            if m is None:
                raise not_found("module", mid, f"{b['id']} considers {join(x['module_id'] for x in b['modules'])}. "
                                               f"{dc.NOTHING}")
            changes = [c for c in m["changes"] if c["student_id"] == sid]
            if not changes:
                raise not_found("mark change", sid, f"The log of {mid} on {b['id']} holds no mark change for that student. "
                                                    f"{dc.NOTHING}")
            reason, mo = dc.said(body.reason), m["moderation"]
            if not reason:
                raise dc.not_valid("reason is blank. The moderator gives a reason for the decision.")
            person = dc.named_staff(d(), body.decided_by, field="decided_by", act="decides a mark change")
            if mo["status"] != "moderated":
                raise dc.refused(f"{mid} is not moderated on {b['id']}, so there is nothing to decide on the mark change of "
                                 f"{sid}: a moderation covers it.")
            since = [c for c in changes if c["on"] >= mo["on"]]
            if not since:
                raise dc.refused(f"The mark of {sid} was changed on {long_date(changes[-1]['on'])}, before {mid} was "
                                 f"moderated on {long_date(mo['on'])}. The change is part of what was moderated, so there is "
                                 "nothing to decide.")
            c = next((x for x in reversed(since) if not x.get("decision")), None)  # the latest first: marks go back in order
            if c is None:
                note = since[-1]["decision"]
                dc.only_once(note, f"The mark change of {sid} on {mid} was "
                                   f"{'accepted' if note['decision'] == 'accept' else 'reversed'}")
            if person["id"] == c["by"]:
                raise dc.refused(f"{who(person['id'])} made the change, and under RDR-8 the person who made a change never "
                                 f"decides it. The moderator of {mid} is {who(mo['by'])}.")
            if person["id"] != mo["by"]:
                raise dc.refused(f"{who(person['id'])} is not the moderator of {mid}. Under RDR-8 {who(mo['by'])}, who "
                                 "moderated it, decides the change.")
            results = (d().get("rc_module_history", {}).get("history of " + sid) or {}).get("results", [])
            held = next((x for x in results if x["module_id"] == mid), None)
            if body.decision == "reverse":
                if held and held["confirmed"]:
                    raise dc.refused(f"An exam board has confirmed the mark of {sid} in {mid}, {held['mark']}, so the change "
                                     "cannot be reversed here.")
                if held:
                    held["mark"] = c["from"]
            c["decision"] = note = dc.signed(st, person, decision=body.decision, reason=reason)
            st.save()
            mark = c["to"] if body.decision == "accept" else c["from"]
            row = module_row(b, m)
            return dc.applied(
                f"The mark change of {sid} on {mid} is {'accepted' if body.decision == 'accept' else 'reversed'} by "
                f"{dc.signed_words(note)}: the mark is {mark}. {mid} reads {row['standing']} for {b['id']}.",
                board_id=b["id"], module_id=mid, student_id=sid, mark=mark, mark_change=dict(c), module=row)
