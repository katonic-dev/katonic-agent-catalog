"""Privacy and AI governance, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

Two changes. conclude_impact_assessment records the conclusion of a data protection impact assessment. It rests on a
saved draft and on the picks the draft was made from: the picks are measured again by the review of the assessment, and
the draft is compared with what the review finds, down to the passage each section rests on. classify_ai_system records
one member's class in `approvals`; the class stands, in `decision`, when both members have given the same one.
"""

from typing import Annotated, ClassVar, Literal

from fastapi import Path
from pydantic import AfterValidator, Field, create_model, model_validator

from ..common import Ctx, conflict, reg
from ..seed_privacy_decisions import SET
from ..seed_register import named
from .decisions import (CLOSING, Note, Picks, Reason, StaffBody, Text, Version, answer_of, authority_read, authority_rules,
                        decide, draft_agrees, holders, measured, not_twice, once, person_or_404, quotes_hold, record_or_404,
                        refused_when, rests_on_the_picks, saved_draft, who_decides)
from .picking import not_shown
from .shared import join, plural

GO, CONDITIONS, STOP = "may go ahead", "may go ahead with conditions", "may not go ahead"
WEIGHED = ("special category", "transfer")  # the standings of a section the review gives no words for
SOURCED = ("proposed", *WEIGHED)  # the standings of a section that has its source
UNCONCLUDED, UNCLASSIFIED = "Nothing was concluded.", "Nothing was classified."
# The class each kind of criterion asks for, lowest first.
CLASSES = {"touches none": "no duty", "transparency duty": "transparency duty", "high-risk area": "high risk",
           "prohibited practice": "prohibited"}
RANK = list(CLASSES.values())


def _each_once(conditions: list) -> list:
    seen = set()
    for c in conditions:
        words = " ".join(c.lower().split())
        if words in seen:
            raise ValueError(f'the condition "{c[:60]}" is given twice. {CLOSING}')
        seen.add(words)
    return conditions


class ImpactAssessmentConclusion(StaffBody):
    reason_needed_to: ClassVar[tuple] = (STOP,)
    draft_version: Version = Field(..., description="The version number of the saved impact assessment it rests on.")
    picks: Picks
    decision: Literal["may go ahead with conditions", "may go ahead", "may not go ahead"] = Field(
        ..., description="The conclusion.")
    conditions: Annotated[list[Text], AfterValidator(_each_once)] = Field(
        [], description="What the project must keep to, one text for each condition. Needed for may go ahead with "
                        "conditions, and sent with no other conclusion.")
    reason: Reason = Field("", description="Why, in at least 10 characters. Needed for may not go ahead.")
    note: Note = ""

    @model_validator(mode="after")
    def _conditions_of_a_conclusion(self):
        if self.decision == CONDITIONS and not self.conditions:
            raise ValueError(f"conditions: {CONDITIONS} needs one condition or more. {CLOSING}")
        if self.decision != CONDITIONS and self.conditions:
            raise ValueError(f"conditions: conditions are sent only for {CONDITIONS}. {CLOSING}")
        return self


# The field is named class, which Python keeps for itself, so the form is made by name.
AiClassification = create_model("AiClassification", __base__=StaffBody, **{
    "draft_version": (Version, Field(..., description="The version number of the saved AI classification preparation it rests "
                                                      "on.")),
    "class": (Literal["prohibited", "high risk", "transparency duty", "no duty"], Field(
        ..., description="The class this member gives the AI system.")),
    "reason": (Reason, Field("", description="Why, in at least 10 characters. Needed for a class above what the answers touch.")),
    "note": (Note, "")})


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "privacy", SET)

    def draft_rests_on(draft: dict, r: dict, measures: list) -> None:
        """409 when a row of the draft names another passage than the one picked, or quotes words its passage does not
        hold. The review gives the words of a section marked proposed, and none for special category data or a transfer,
        so a row of those two may quote none."""
        words = {p["label"]: p["text"] for p in r["passages"]}
        rests_on_the_picks(draft, measures, list(words), UNCONCLUDED)
        quotes_hold(draft, words, UNCONCLUDED, not_shown, may=WEIGHED, measures=measures)

    @reg(app, "post", "/impact-assessments/{assessment_id}/conclusion", "conclude_impact_assessment",
         "Conclude a data protection impact assessment (change)",
         "Conclude one impact assessment, in the name of the data protection officer: the project may go ahead, may go ahead "
         "with conditions, or may not go ahead. It rests on a saved draft and on the picks the draft was made from, which the "
         "system measures again. The assessment is then concluded, and its review shows the decision with its conditions. "
         "The project and its system are unchanged, and no one is told. It is refused with 422 when may go ahead with "
         "conditions has no condition, another conclusion has one, a condition is given twice, or may not go ahead has no "
         "reason. "
         + refused_when("impact assessment", UNCONCLUDED,
                        "the assessment is concluded already",
                        "the person is not the data protection officer, or asked for the assessment, and then the line manager "
                        "of the data protection officer decides (RX-AU-61, RX-AU-1)",
                        "the assessment has no saved draft with that version, a mark of the draft differs from what the picks "
                        "and the records show, a row rests on another passage than the pick or quotes words its passage does "
                        "not hold, or a row marked proposed quotes no run of three letters or figures or more",
                        "the project is to go ahead and a section has no source: an open question, or a pick that does not "
                        "show it (RX-DP-1 to RX-DP-4)",
                        "the project is to go ahead with no condition and it uses special category data (RX-DP-2) or the data "
                        "leaves Meridia (RX-DP-3)"))
    def conclude_impact_assessment(body: ImpactAssessmentConclusion,
                                   assessment_id: str = Path(..., description="The impact assessment's id, for example "
                                                                              "RXDA-9306.")):
        with st.lock:
            d = st.data
            r = record_or_404(d["pv_dpia_requests"], "impact assessment", assessment_id, UNCONCLUDED)
            person_or_404(d, body.decided_by, UNCONCLUDED)
            once(d, r, UNCONCLUDED)
            held = who_decides(d, "RX-AU-61", r, body.decided_by, {r["asked_by"]: f"asked for {r['id']}"}, UNCONCLUDED)
            draft = saved_draft(r, "assessment_drafts", body.draft_version, "impact assessment", UNCONCLUDED)
            measures = measured(app, "get_impact_assessment_review", r["id"],
                                answer=answer_of(body.picks))["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, UNCONCLUDED)
            draft_rests_on(draft, r, measures)
            if body.decision != STOP:
                for m in measures:
                    if m["standing"] not in SOURCED:
                        raise conflict(f"The project goes ahead only when every section has a source (RX-AU-61), and {m['item']} "
                                       f"{m['title']} is marked {m['standing']}: {m['sentence']} {UNCONCLUDED}")
            if body.decision == GO:
                for m in measures:
                    if m["standing"] != "proposed":
                        raise conflict(f"{m['sentence']} The project then goes ahead only with a condition (RX-AU-61): the "
                                       f"conclusion is {CONDITIONS}, or {STOP}. {UNCONCLUDED}")
            conditions = [" ".join(c.split()) for c in body.conditions]
            r["status"] = "concluded"
            made = decide(st, r, decision=body.decision, decided_by=body.decided_by, held_as=held["as"], rule_ids=held["rule_ids"],
                          draft_version=body.draft_version, reason=body.reason, note=body.note, conditions=conditions)
            under = f", with {plural(len(conditions), 'condition')}" if conditions else ""
            return {"applied": True, "kind": "change", "assessment_id": r["id"], "decision": made,
                    "assessment": {k: v for k, v in r.items() if k != "assessment_drafts"},
                    "message": f"{r['id']} is concluded: {r['project']} {body.decision}{under}. The project and its system are "
                               "unchanged, and no one was told. get_impact_assessment_review shows the decision."}

    @reg(app, "post", "/classification-requests/{classification_request_id}/classification", "classify_ai_system",
         "Classify an AI system under the Act (change)",
         "Give one member's class for the AI system of a classification request, in the name of a member of the AI governance "
         "committee: the AI governance lead or the data protection officer. The class stands when both members have given the "
         "same one. The first is kept in approvals and the request stays open; the second classifies the request, and "
         "decision then holds the class and, but for a prohibited system, a condition for each control of the AI management "
         "standard with no evidence. The AI system, its answers and the evidence are unchanged, and no one is told. "
         + refused_when("classification request", UNCLASSIFIED,
                        "the request is classified already, or the person has given a class on it",
                        "the person is not a member of the committee, or owns the AI system, and then the line manager of that "
                        "member decides (RX-AU-62, RX-AU-1)",
                        "the request has no saved draft with that version, or a mark of the draft differs from what the records "
                        "show",
                        "a use-case question is not answered (RX-AC-3)",
                        "the class is below what an answer touches (RX-AU-62)",
                        "the class is above what the answers touch and no reason is given (RX-AU-62)",
                        "the other member gave another class. A class given is not taken back, so the request stays open "
                        "until the other member gives the same class"))
    def classify_ai_system(body: AiClassification,  # type: ignore[valid-type]
                           classification_request_id: str = Path(..., description="The classification request's id, for "
                                                                                  "example RXCQ-9306.")):
        with st.lock:
            d, given = st.data, getattr(body, "class")
            r = record_or_404(d["pv_classification_requests"], "classification request", classification_request_id, UNCLASSIFIED)
            person_or_404(d, body.decided_by, UNCLASSIFIED)
            once(d, r, UNCLASSIFIED)
            not_twice(d, r, body.decided_by, UNCLASSIFIED)
            ai, rule = d["pv_ai_systems"][r["ai_system_id"]], authority_rules(d)["RX-AU-62"]
            held = who_decides(d, rule["id"], r, body.decided_by, {ai["owner_id"]: f"owns {ai['id']} {ai['name']}"}, UNCLASSIFIED)
            draft = saved_draft(r, "preparation_drafts", body.draft_version, "AI classification preparation", UNCLASSIFIED)
            measures = measured(app, "get_classification_request_review", r["id"])["added_by_the_company"]["measures"]
            draft_agrees(draft, measures, UNCLASSIFIED)
            for m in measures:
                if m["standing"] == "not answered":
                    raise conflict(f"{m['item']}: {m['sentence']} The owner of the AI system answers it before the committee "
                                   f"classifies. {UNCLASSIFIED}")
            top = max(measures, key=lambda m: RANK.index(CLASSES[m["standing"]]))
            least, called = CLASSES[top["standing"]], given[0].upper() + given[1:]
            if RANK.index(given) < RANK.index(least):
                raise conflict(f"{called} is below what the answers touch. {top['item']}: {top['sentence']} The "
                               f"class is {least} or above (RX-AU-62). {UNCLASSIFIED}")
            if RANK.index(given) > RANK.index(least) and not body.reason:
                raise conflict(f"{called} is above what the answers touch, which is {least}, and a class above it needs a reason "
                               f"(RX-AU-62). {UNCLASSIFIED}")
            other = next((x for x in r.get("approvals", []) if x["decision"] != given), None)
            if other:
                raise conflict(f"{named(d, other['decided_by'])} gave {r['id']} the class {other['decision']}, and "
                               f"{named(d, body.decided_by)} gives {given}. A class stands when both members give the same one "
                               f"(RX-AU-62), so the request stays open. {UNCLASSIFIED}")
            same = dict(decision=given, decided_by=body.decided_by, held_as=held["as"], rule_ids=held["rule_ids"],
                        draft_version=body.draft_version, reason=body.reason, note=body.note)
            vote = decide(st, r, field="approvals", one_of_several=True, **same)
            asked, gave = rule["limit"]["members"], [x["decided_by"] for x in r["approvals"]]
            if len(gave) < asked:
                left = " or ".join(f"the {h['as']}, {named(d, h['employee_id'])}" for h in holders(d, rule, r)
                                   if h["employee_id"] not in gave and h["employee_id"] != ai["owner_id"])
                said = (f"{len(gave)} of {asked} members gave {r['id']} the class {given}. The request stays open until the other "
                        f"member gives the same class{': ' + left if left else ''}.")
            else:
                have = {e["control_id"] for e in d["pv_ai_evidence"].values() if e["ai_system_id"] == ai["id"]}
                conditions = [{"control_id": c["id"], "condition": f"{c['title']}: put the evidence on file"}
                              for _, c in sorted(d["pv_ai_controls"].items()) if c["id"] not in have and given != "prohibited"]
                r["status"] = "classified"
                vote = decide(st, r, **same, approved_by=gave, conditions=conditions)
                under = (f", with {plural(len(conditions), 'condition')}: {join(c['control_id'] for c in conditions)}"
                         if conditions else "")
                said = f"{r['id']} is classified: {ai['id']} {ai['name']} is {given}{under}."
            return {"applied": True, "kind": "change", "classification_request_id": r["id"], "decision": vote,
                    "classification_request": {k: v for k, v in r.items() if k != "preparation_drafts"},
                    "message": f"{said} The AI system, its answers and the evidence are unchanged, and no one was told. "
                               "get_classification_request_review shows the request."}
