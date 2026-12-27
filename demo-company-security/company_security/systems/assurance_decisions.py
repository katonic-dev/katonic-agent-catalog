"""Security assurance, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

Two changes: the answers to a customer's questionnaire are released, and a supplier's evidence is accepted or sent back.
Both rest on a read that measures the picks of a model. The caller sends the picks again, the read measures them again,
and each row of the draft is compared with what they give. Nothing here writes to a customer or a supplier.
"""

import re
from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, reg
from ..seed_assurance_decisions import SET
from ..seed_register import named
from . import decisions as D
from .shared import plain, plural, received_only

NOT_RELEASED, NOT_RECORDED = "Nothing was released.", "Nothing was recorded."
TO_ASK = ("out of date", "gap", "exclusion", "exception")  # the standings that leave a question to the supplier
PICKED = ("answer drafted", "source out of date", "exclusion", "exception")  # the standings that name a choice of the list


class AnswerRelease(D.StaffBody):
    draft_version: D.Version = Field(..., description="The version number of the saved questionnaire answer set that is released.")
    picks: D.Picks
    note: D.Note = ""


class EvidenceSignOff(D.StaffBody):
    draft_version: D.Version = Field(..., description="The version number of the saved supplier evidence memo the decision rests on.")
    picks: D.Picks
    decision: Literal["accept", "send back"] = Field(..., description="accept or send back.")
    reason: D.Reason = Field("", description="Why the evidence is accepted although something in it is out of date, missing, "
                                             "excluded or an exception, in at least 10 characters. Needed only then.")
    note: D.Note = ""


def rests_on_the_picks(draft: dict, measures: list, closing: str) -> None:
    """409 when a row of the draft does not name the choice picked for it, or names another. Two choices of
    one list may have the same standing, so the marks alone would let a draft carry an answer it does not hold."""
    for m in measures:
        if m["standing"] not in PICKED:  # no choice is named: a pick of none, or a standing the rule refuses
            continue
        picked = m["facts"]["picked"]
        for row in draft["rows"]:
            if not re.match(re.escape(m["item"]) + r"(?!\w)", " ".join(row["item"].split()), re.I):
                continue
            text = f"{row['what_the_records_show']} {row['source']}"
            named_in_row = {x.upper() for x in re.findall(r"\bSEAN-\d+\b", text, re.I)}
            if named_in_row - {picked} or plain(picked) not in plain(text):
                raise conflict(f"Version {draft['version']} does not rest on the picks sent: its row on {m['item']} does not "
                               f"stand on {picked} alone, which the picks give. {closing}")


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "assurance", SET)

    # -------------------------------------------------------------- the answers to a questionnaire

    @reg(app, "post", "/questionnaires/{questionnaire_id}/release", "release_questionnaire_answers",
         "Release the answers to a customer's questionnaire (change)",
         "Release the answers of one saved answer set to the customer, in the name of the security assurance lead (SE-AU-61). "
         "The picks the answer set rests on are sent again and measured again, and each row of the set is compared with what "
         "they give. Every one of the four areas needs an approved answer with a current source (SE-QQ-1 to SE-QQ-4). What is "
         "released is the approved answer of each area, word for word from the records and not from the draft, with its source. "
         "The system does not judge whether an approved answer answers the question: the lead does. The answer gives the "
         "decision, the released answers and the questionnaire. No message is sent. " + D.refused_when(
             "questionnaire", NOT_RELEASED, "the answers are already released", "the person does not hold the decision",
             "no answer set is saved with that version",
             "a mark of the answer set differs from what the picks and the records show, an area has no row in it, "
             "or a row is about something else",
             "a row of the answer set does not name the approved answer picked, or names another",
             "an area has no approved answer, a pick that is not on its list, words the question does not hold, or a source "
             "that is not current"))
    def release_questionnaire_answers(body: AnswerRelease, questionnaire_id: str = Path(
            ..., description="The questionnaire's id, for example SEQN-401.")):
        with st.lock:
            d = st.data
            q = D.record_or_404(d["sa_questionnaires"], "questionnaire", questionnaire_id, NOT_RELEASED)
            who = D.person_or_404(d, body.decided_by, NOT_RELEASED)
            D.once(d, q, NOT_RELEASED)
            role, rule_ids = D.must_decide(d, ("SE-AU-61",), q, {}, who["id"], NOT_RELEASED)
            draft = D.saved_draft(q, "answer_drafts", body.draft_version, "questionnaire answer set", NOT_RELEASED)
            measures = D.measured(app, "get_questionnaire_review", q["id"],
                                  answer=D.answer_of(body.picks))["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, NOT_RELEASED)
            rests_on_the_picks(draft, measures, NOT_RELEASED)
            without = [m for m in measures if m["standing"] != "answer drafted"]
            if without:
                raise conflict(f"The answers of {q['id']} cannot be released. " + " ".join(
                    f"{m['item']}, {m['standing']}: {m['sentence']}" for m in without) + f" {NOT_RELEASED}")
            approved = [d["sa_approved_answers"][m["facts"]["picked"]] for m in measures]
            answers = [{"area": a["area"], "answer_id": a["id"], "answer": a["answer"], "source_id": a["source_id"],
                        "section": a["section"]} for a in approved]
            q["status"] = "answers released"
            decision = D.decide(st, q, decision="release", decided_by=who["id"], held_as=role, rule_ids=rule_ids,
                                draft_version=body.draft_version, note=body.note, answers=answers)
            return {"applied": True, "kind": "change", "questionnaire_id": q["id"], "decision": decision,
                    "questionnaire": received_only(q, {"answer_drafts": "questionnaire_answers"}),
                    "message": f"The {len(answers)} answers of {q['id']} are recorded as released to {q['customer']} by "
                               f"{named(d, who['id'])}, {role}, in the simulated company. No message is sent. "
                               "get_questionnaire_question and get_questionnaire_review show it."}

    # -------------------------------------------------------------- the evidence of a supplier

    @reg(app, "post", "/supplier-evidence/{set_id}/sign-off", "sign_off_supplier_evidence",
         "Accept a supplier's security evidence or send it back (change)",
         "Accept one supplier evidence set for the year, or send it back with the follow-up questions, in the name of the "
         "security assurance lead (SE-AU-62). The picks the memo rests on are sent again and measured again, and each row of the "
         "memo is compared with what they give; a row on a pick of none is compared by its mark alone. "
         "Evidence with a period out of date, a gap, a scope exclusion or an exception is "
         "accepted only with a reason, and the questions left open are kept with the decision. Evidence sent back carries the "
         "standard questions of SE-SE-6. A set is decided once: what the supplier sends next is held as another set. The answer "
         "gives the decision, with its questions, and the evidence set. No message is sent. " + D.refused_when(
             "supplier evidence set", NOT_RECORDED, "the evidence is already accepted or sent back",
             "the person does not hold the decision", "no memo is saved with that version",
             "a mark of the memo differs from what the picks and the records show, a rule has no row in it, or "
             "a row is about something else",
             "a row of the memo does not name the service or control area picked",
             "a pick is not on its list or rests on words the report does not hold, so the questions are not worked out",
             "evidence with something out of date, a gap, an exclusion or an exception is accepted with no reason",
             "evidence is sent back with no question to ask"))
    def sign_off_supplier_evidence(body: EvidenceSignOff, set_id: str = Path(
            ..., description="The supplier evidence set's id, for example SESE-9701.")):
        with st.lock:
            d = st.data
            s = D.record_or_404(d["sa_supplier_evidence"], "supplier evidence set", set_id, NOT_RECORDED)
            who = D.person_or_404(d, body.decided_by, NOT_RECORDED)
            D.once(d, s, NOT_RECORDED)
            role, rule_ids = D.must_decide(d, ("SE-AU-62",), s, {}, who["id"], NOT_RECORDED)
            draft = D.saved_draft(s, "memo_drafts", body.draft_version, "supplier evidence memo", NOT_RECORDED)
            measures = D.measured(app, "get_supplier_evidence_review", s["id"],
                                  answer=D.answer_of(body.picks))["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, NOT_RECORDED)
            rests_on_the_picks(draft, measures, NOT_RECORDED)
            last = measures[-1]
            if last["standing"] == "not worked out":
                raise conflict(f"{s['id']} cannot be decided. " + " ".join(
                    f"{m['item']}, {m['standing']}: {m['sentence']}" for m in measures
                    if m["standing"] in ("not a choice", "check the words", "not worked out")) + f" {NOT_RECORDED}")
            found, questions = [m for m in measures if m["standing"] in TO_ASK], list(last["facts"]["questions"])
            if body.decision == "accept" and found and not body.reason:
                raise conflict(f"A reason is needed to accept {s['id']} as it stands. " + " ".join(
                    f"{m['item']}, {m['standing']}: {m['sentence']}" for m in found) + f" {NOT_RECORDED}")
            if body.decision == "send back" and not questions:
                raise conflict(f"{s['id']} has nothing to send back (SE-SE-6). {last['sentence']} {NOT_RECORDED}")
            s["status"] = "evidence accepted" if body.decision == "accept" else "sent back with questions"
            decision = D.decide(st, s, decision=body.decision, decided_by=who["id"], held_as=role, rule_ids=rule_ids,
                                draft_version=body.draft_version, reason=body.reason, note=body.note, questions=questions)
            asked = plural(len(questions), "question")
            said = (f"sent back to {s['supplier']} with {asked}" if body.decision == "send back" else
                    "accepted" + (f" with {asked} left open" if questions else ""))
            return {"applied": True, "kind": "change", "set_id": s["id"], "decision": decision,
                    "supplier_evidence": received_only(s, {"memo_drafts": "supplier_evidence_memos"}),
                    "message": f"The evidence of {s['id']} is recorded as {said} by {named(d, who['id'])}, {role}, in the "
                               "simulated company. No message is sent. get_supplier_evidence_question and "
                               "get_supplier_evidence_review show it."}
