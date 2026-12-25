"""Records, the extensions part: the extension rules EX-1 to EX-6, the assessments with their deadlines, and the
extension requests. One read measures every rule for one request, and one change records what the extensions officer
decides: a grant, a refusal, or the evidence asked for.
"""

from datetime import date, timedelta
from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time
from ..seed_extensions import EVIDENCE, MOST_DAYS, WAITING
from ..seed_records import course_of, student_of
from . import decisions as dc
from .shared import StoredModel, draft_operations, join, measure, plural, received_only, worked


def add_days(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


MARKS = ("met", "not met", "missing", "rules silent", "does not apply")
PROPOSALS = ("for the extensions officer, the rules do not cover it", "for the extensions officer, a rule not met",
             "for the extensions officer, ask the student for the evidence", "for the extensions officer, every rule met")
DRAFTS = {"review_drafts": "extension_reviews"}


class ExtensionDecision(StoredModel):
    decision: Literal["grant", "refuse", "ask_for_evidence"] = Field(..., description=(
        "grant, refuse or ask_for_evidence. Asking for evidence leaves the request open."))
    days_granted: int | None = Field(None, ge=1, description="The days granted, 1 or more. Needed with grant, and given "
                                                             "with nothing else.")
    reason: str = Field("", description="Why. Needed with refuse, and with a grant on grounds the rules do not list.")
    draft_version: int = Field(..., ge=1, description="The version of the saved extension review the decision follows.")
    decided_by: str = Field(..., description="The staff id of the extensions officer, for example STF-405.")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def exr_or_404(ident: str) -> dict:
        r = d().get("rc_extension_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("extension request", ident.strip().upper(),
                            "The records system holds no extension request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def m(rid, standing, sentence, source, **facts):
        return measure(rid, d()["rc_extension_rules"][rid]["title"], standing, sentence, source, **facts)

    def ex1(r, a):
        made, deadline = r["made_at"][:10], a["deadline"]
        if made == deadline:
            return m("EX-1", "met", f"{r['id']} was made on {long_date(made)}, the deadline day of {a['id']} itself, which "
                                    "is in time.", r["id"])
        if made < deadline:
            return m("EX-1", "met", f"{r['id']} was made on {long_date(made)}, {plural(days_between(made, deadline), 'day')} "
                                    f"before the deadline of {a['id']}, {long_date(deadline)}.", r["id"])
        return m("EX-1", "not met", f"{r['id']} was made on {long_date(made)}, {plural(days_between(deadline, made), 'day')} "
                                    f"after the deadline of {a['id']}, {long_date(deadline)}.", r["id"])

    def ex2(r, a):
        if a["kind"] == "coursework":
            return m("EX-2", "met", f"{a['id']} {a['title']} is coursework, which may be extended.", a["id"])
        return m("EX-2", "not met", f"{a['id']} {a['title']} is an examination, which is not extended under these rules.",
                 a["id"])

    def ex3(r, a):
        asked, new = r["days_asked"], add_days(a["deadline"], r["days_asked"])
        if asked == MOST_DAYS:
            return m("EX-3", "met", f"{r['id']} asks for 7 days, to {long_date(new)}, exactly the most of 7 days, which "
                                    "keeps to it.", r["id"], days=asked)
        if asked < MOST_DAYS:
            return m("EX-3", "met", f"{r['id']} asks for {plural(asked, 'day')}, to {long_date(new)}, within the most of 7 "
                                    "days.", r["id"], days=asked)
        return m("EX-3", "not met", f"{r['id']} asks for {asked} days, to {long_date(new)}, "
                                    f"{plural(asked - MOST_DAYS, 'day')} more than the most of 7 days.", r["id"], days=asked)

    def ex4(r):
        if r["grounds"] in EVIDENCE:
            return m("EX-4", "met", f"{r['id']} gives {r['grounds']} as its grounds, which the rules list.", r["id"])
        return m("EX-4", "rules silent", f"{r['id']} gives {r['grounds']} as its grounds. The rules list illness, "
                                         "bereavement, a disability adjustment and jury service, and say nothing of "
                                         "other grounds, so they hold nothing for the case.", r["id"])

    def ex5(r):
        need = EVIDENCE.get(r["grounds"])
        if need is None:
            return m("EX-5", "does not apply", f"The rules name no evidence for {r['grounds']}, so the rule does not "
                                               f"apply. {r['id']} carries {join(r['evidence_attached'])}.", r["id"])
        if need in r["evidence_attached"]:
            return m("EX-5", "met", f"{r['grounds'][0].upper()}{r['grounds'][1:]} needs {need}, and {r['id']} carries it.",
                     r["id"])
        return m("EX-5", "missing", f"{r['grounds'][0].upper()}{r['grounds'][1:]} needs {need}, and {r['id']} carries "
                                    "none.", r["id"])

    def ex6(r, a):
        others = [o for o in d().get("rc_extension_requests", {}).values()
                  if o["student_id"] == r["student_id"] and o["assessment_id"] == a["id"] and o["id"] != r["id"]
                  and o["status"] == "granted"]
        if others:
            return m("EX-6", "not met", f"{r['student_id']} already holds an extension on {a['id']}, granted on "
                                        f"{others[0]['id']}.", others[0]["id"])
        return m("EX-6", "met", f"{r['student_id']} holds no other extension on {a['id']}.", r["student_id"])

    def measures_of(r: dict) -> list:
        a = d()["rc_assessments"][r["assessment_id"]]
        return [ex1(r, a), ex2(r, a), ex3(r, a), ex4(r), ex5(r), ex6(r, a)]

    def whole(r: dict) -> dict:
        a = d()["rc_assessments"][r["assessment_id"]]
        stu = student_of(d(), r["student_id"]) or {}
        course = course_of(d(), a["course_id"]) or {}
        measures = measures_of(r)
        facts = [("student", f"{stu.get('id')} {stu.get('name')}"),
                 ("assessment", f"{a['id']} {a['title']}, {course.get('id')} {course.get('title')}"),
                 ("deadline", long_date(a["deadline"])), ("asked", plural(r["days_asked"], "day")),
                 ("made", long_date(r["made_at"])), ("status:", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            made_written_out=long_time(r["made_at"]), assessment=a,
            decision_note="This read grants nothing and refuses nothing: the extensions officer decides.")}

    @reg(app, "get", "/extensions/rules", "get_extension_rules", "Get the extension rules and the assessments",
         "Read the extension rules EX-1 to EX-6, each with its id, title and words, the evidence each listed ground needs, "
         "and the assessments with their course, kind (coursework or examination) and deadline. It judges no request.")
    def get_extension_rules():
        return listing(list(d().get("rc_extension_rules", {}).values()), evidence=EVIDENCE,
                       assessments=list(d().get("rc_assessments", {}).values()),
                       sentence="The extension rules are EX-1 to EX-6.")

    exr_p = Path(..., description="The extension request's id, for example EXR-5401.")

    @reg(app, "get", "/extensions/requests/{extension_request_id}/review", "get_extension_review",
         "Get one extension request with every rule measured",
         "Read one extension request whole, in one call, with each of EX-1 to EX-6 measured. First the request as made: "
         "the student's id, the assessment's id, the days asked for, the grounds, the evidence attached, when it was "
         "made and its status. Then, under added_by_the_university: the day of the review; the facts the reply opens "
         "with (student, assessment, deadline, asked, made, status); the assessment; and measures, one for each rule "
         "with a standing in the words of the marks (met, not met, missing, rules silent, does not apply), a sentence, a "
         "source and the facts. A request made on the deadline day is in time, and exactly 7 days keeps to the most. A "
         "request that has been decided carries the decision with who made it and when, and one whose evidence was asked "
         "for carries that. The read grants nothing. An id the system does not hold answers 404 with the id written out.")
    def get_extension_review(extension_request_id: str = exr_p):
        return whole(exr_or_404(extension_request_id))

    draft_operations(app, st, path="/extensions/requests/{extension_request_id}/reviews",
                     id_name="extension_request_id", id_example="EXR-5401", record_or_404=exr_or_404,
                     field="review_drafts", label="extension_reviews", what="extension review",
                     list_op="list_extension_reviews", save_op="save_extension_review", for_whom="extensions officer",
                     marks=MARKS, proposals=PROPOSALS, item_words="an extension rule", model_name="ExtensionReview",
                     unchanged="The extension request and its status are unchanged; nothing is granted or refused.")

    def granting(r: dict, by: dict, days: int, reason: str) -> list:
        """What stops a grant of this many days: each rule not met, measured for the days granted and not for those asked."""
        faults = [f"{i}: {by[i]['sentence']}" for i in ("EX-1", "EX-2", "EX-5", "EX-6") if by[i]["standing"] in
                  ("not met", "missing")]
        if days > MOST_DAYS:
            faults.append(f"EX-3: {days} days is {plural(days - MOST_DAYS, 'day')} more than the most of {MOST_DAYS} days.")
        if days > r["days_asked"]:
            faults.append(f"RDR-4: {plural(days, 'day')} is more than the {plural(r['days_asked'], 'day')} {r['id']} asks "
                          "for, and never more is granted than is asked for.")
        if by["EX-4"]["standing"] == "rules silent" and not reason:
            faults.append(f"RDR-4: {r['id']} gives {r['grounds']} as its grounds, which the rules do not list, so the "
                          "extensions officer gives a reason.")
        return faults

    @reg(app, "post", "/extensions/requests/{extension_request_id}/decision", "decide_extension_request",
         "Grant, refuse or ask for evidence on an extension request (change)",
         "Record what the extensions officer decides on one extension request. grant stores the days granted and the new "
         "deadline, which the system works out, and sets the status to granted; fewer days than asked for may be granted. "
         "refuse sets it to refused and stores the rules the refusal rests on. ask_for_evidence sets it to waiting for "
         "evidence and leaves the request open. The deadline of the assessment itself does not change. A refusal of the "
         "call gives the reason and changes nothing. 404: an extension request or a member of staff not held. 422: "
         "decided_by blank, a grant without days_granted, days_granted with another decision, or refuse without a reason. "
         "409: the person is not the extensions officer (RDR-1); the request is granted or refused already (RDR-3); the "
         "draft version is not saved, or does not agree with the records: a mark that differs, a rule with no row, or a "
         "row about nothing the records measure (RDR-2); a grant when EX-1, EX-2 or "
         "EX-6 is not met, when the evidence of EX-5 is missing, for more than 7 days (EX-3) or more than were asked for, "
         "or on grounds the rules do not list without a reason (RDR-4); refuse when every rule is met or only evidence is "
         "missing (RDR-5); evidence asked for when none is missing, or asked for before.")
    def decide_extension_request(body: ExtensionDecision, extension_request_id: str = exr_p):
        with st.lock:
            r = exr_or_404(extension_request_id)
            reason = dc.said(body.reason)
            if body.decision == "grant" and body.days_granted is None:
                raise dc.not_valid("days_granted is missing. A grant gives the days granted.")
            if body.decision != "grant" and body.days_granted is not None:
                raise dc.not_valid("days_granted is given only with grant.")
            if body.decision == "refuse" and not reason:
                raise dc.not_valid("reason is blank. A refusal of an extension gives its reason.")
            person = dc.named_staff(d(), body.decided_by, field="decided_by", act="decides an extension request",
                                    roles=dc.roles_of(d(), "rc_decision_rules", "decide_extension_request"))
            if r.get("decision"):
                dc.only_once(r["decision"], f"{r['id']} was {r['status']}")
            draft = dc.saved_draft(r, "review_drafts", body.draft_version, "extension review")
            measures = measures_of(r)
            dc.draft_agrees(draft, measures, "extension review")
            by = {x["item"]: x for x in measures}
            facts = {"decision": body.decision, "draft_version": body.draft_version, "reason": reason}

            if body.decision == "ask_for_evidence":
                if by["EX-5"]["standing"] != "missing":
                    raise dc.refused(f"No evidence is missing on {r['id']}. EX-5: {by['EX-5']['sentence']}")
                need = EVIDENCE[r["grounds"]]
                dc.only_once(r.get("evidence_asked"), f"{need[0].upper()}{need[1:]} was asked for on {r['id']}")
                r["evidence_asked"] = note = dc.signed(st, person, asked_for=need, **facts)
                r["status"] = WAITING
                message = (f"{need[0].upper()}{need[1:]} is asked for on {r['id']} by {dc.signed_words(note)}. The request "
                           "stays open.")
            elif body.decision == "grant":
                faults = granting(r, by, body.days_granted, reason)
                if faults:
                    raise dc.refused(f"{r['id']} cannot be granted for {plural(body.days_granted, 'day')}. "
                                     + " ".join(faults))
                new = add_days(d()["rc_assessments"][r["assessment_id"]]["deadline"], body.days_granted)
                r["decision"] = note = dc.signed(st, person, **facts, days_granted=body.days_granted, new_deadline=new)
                r["status"] = "granted"
                message = (f"{r['id']} is granted for {plural(body.days_granted, 'day')}, to {long_date(new)}, by "
                           f"{dc.signed_words(note)}.")
            else:
                rests_on = [x["item"] for x in measures if x["standing"] in ("not met", "rules silent")]
                if not rests_on:
                    only = by["EX-5"]["standing"] == "missing"
                    raise dc.refused(f"{r['id']} cannot be refused under RDR-5: " + (
                        "the one rule in the way is EX-5, and missing evidence is asked for. " + by["EX-5"]["sentence"] if only
                        else "every rule EX-1 to EX-6 is met."))
                r["decision"] = note = dc.signed(st, person, **facts, rests_on=rests_on)
                r["status"] = "refused"
                message = f"{r['id']} is refused by {dc.signed_words(note)}, under {join(rests_on)}."
            st.save()
            return dc.applied(message, extension_request_id=r["id"], extension_request=received_only(r, DRAFTS))
