"""Admissions, the offers part: the condition rules OCR-1 to OCR-4 and the conditional offers. One read measures every
condition of an offer against the results and any English test score received, and one change records what the
admissions officer decides: the offer confirmed or withdrawn.
"""

from datetime import date
from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_offers import ENGLISH_YEARS
from ..seed_records import programme_of
from . import decisions as dc
from .shared import StoredModel, draft_operations, join, measure, received_only, worked

MARKS = ("met", "not met", "still awaited", "cannot tell")
PROPOSALS = ("for the admissions officer, a result to confirm",
             "for the admissions officer, conditions not met",
             "for the admissions officer, results still awaited",
             "for the admissions officer, every condition is met")
DRAFTS = {"check_drafts": "offer_conditions_checks"}
OPEN = ("still awaited", "cannot tell")  # the standings that hold an offer open under OCR-4


class OfferDecision(StoredModel):
    decision: Literal["confirm", "withdraw"] = Field(..., description="confirm or withdraw.")
    reason: str = Field("", description="Why. Needed with withdraw.")
    draft_version: int = Field(..., ge=1, description="The version of the saved offer conditions check the decision follows.")
    decided_by: str = Field(..., description="The staff id of the admissions officer, for example STF-402.")


def _years_before(day: str, years: int) -> str:
    d = date.fromisoformat(day)
    try:
        return d.replace(year=d.year - years).isoformat()
    except ValueError:
        return d.replace(year=d.year - years, day=28).isoformat()


def _score(x) -> str:
    return f"{x:.1f}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def offer_or_404(ident: str) -> dict:
        o = d().get("ad_conditional_offers", {}).get(ident.strip().upper())
        if o is None:
            raise not_found("conditional offer", ident.strip().upper(),
                            "The admissions system holds no conditional offer with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return o

    def condition_row(o, c):
        rule = d()["ad_condition_rules"][c["rule"]]
        res, eng = o["results_received"], o["english_test_received"]
        if c["rule"] == "OCR-3":
            title = f"English test {_score(c['minimum'])} overall, {_score(c['minimum_lowest_component'])} in each component"
            said = (f"{c['id']}: an English test score of at least {_score(c['minimum'])} overall and "
                    f"{_score(c['minimum_lowest_component'])} in the lowest component, taken no more than "
                    f"{ENGLISH_YEARS} years before the programme starts on {long_date(o['programme_starts_on'])}")
            if eng is None:
                return measure(c["id"], title, "still awaited", f"{said}. No English test score is received, so the "
                               "condition is still awaited under OCR-4.", o["id"])
            got = (f"the score received is {_score(eng['overall'])} overall and {_score(eng['lowest_component'])} in the "
                   f"lowest component, from a test taken on {long_date(eng['taken_on'])}")
            faults = []
            if eng["overall"] < c["minimum"]:
                faults.append(f"{_score(eng['overall'])} overall is below {_score(c['minimum'])}")
            if eng["lowest_component"] < c["minimum_lowest_component"]:
                faults.append(f"{_score(eng['lowest_component'])} in the lowest component is below "
                              f"{_score(c['minimum_lowest_component'])}")
            if eng["taken_on"] < _years_before(o["programme_starts_on"], ENGLISH_YEARS):
                faults.append(f"the test was taken more than {ENGLISH_YEARS} years before the programme starts")
            if faults:
                return measure(c["id"], title, "not met", f"{said}; {got}. Not met under OCR-3: {'; '.join(faults)}.",
                               o["id"])
            return measure(c["id"], title, "met", f"{said}; {got}. Met under OCR-3.", o["id"])
        what = "overall result" if c["rule"] == "OCR-1" else f"result in {c['subject']}"
        title = f"{rule['title']} {c['minimum']}" if c["rule"] == "OCR-1" else f"{c['subject']} {c['minimum']}"
        said = f"{c['id']}: {'an' if c['rule'] == 'OCR-1' else 'a'} {what} of at least {c['minimum']} in the {o['qualification']}"
        if res is None:
            return measure(c["id"], title, "still awaited", f"{said}. No results are received, so the condition is "
                           "still awaited under OCR-4.", o["id"])
        value = res["overall"] if c["rule"] == "OCR-1" else res["subjects"].get(c["subject"])
        if value is None:
            return measure(c["id"], title, "still awaited", f"{said}. The results received on "
                           f"{long_date(res['received_on'])} hold no result in {c['subject']}, so the condition is still "
                           "awaited under OCR-4.", o["id"])
        got = f"the {what} received on {long_date(res['received_on'])} is {value}"
        if res["status"] != "confirmed by the awarding body":
            return measure(c["id"], title, "cannot tell", f"{said}; {got}, and the result is {res['status']}. Under "
                           "OCR-4 it cannot be judged until the awarding body confirms it.", o["id"])
        if value < c["minimum"]:
            return measure(c["id"], title, "not met", f"{said}; {got}, {c['minimum'] - value} below the minimum. Not met "
                           f"under {c['rule']}.", o["id"])
        on = ", exactly the minimum" if value == c["minimum"] else ""
        return measure(c["id"], title, "met", f"{said}; {got}{on}. Met under {c['rule']}.", o["id"])

    def measures_of(o: dict) -> list:
        return [condition_row(o, c) for c in o["conditions"]]

    def whole(o: dict) -> dict:
        prog = programme_of(d(), o["programme_id"]) or {}
        measures = measures_of(o)
        facts = [("applicant", o["applicant_name"]), ("programme", f"{prog.get('id')} {prog.get('name')}"),
                 ("offer made", long_date(o["made_on"])), ("programme starts", long_date(o["programme_starts_on"])),
                 ("status:", o["status"])]
        return {**received_only(o, DRAFTS), "added_by_the_university": worked(
            long_date(st.settings.university_today.isoformat()), facts, measures,
            decision_note="This read confirms, changes and withdraws no offer: the admissions officer decides.")}

    @reg(app, "get", "/offers/condition-rules", "get_offer_condition_rules", "Get the offer condition rules",
         "Read the condition rules OCR-1 to OCR-4, each with its id, title and words. It judges no offer.")
    def get_offer_condition_rules():
        return listing(list(d().get("ad_condition_rules", {}).values()),
                       sentence="The offer condition rules are OCR-1 to OCR-4.")

    ofc_p = Path(..., description="The conditional offer's id, for example OFC-6501.")

    @reg(app, "get", "/offers/{offer_id}/review", "get_offer_conditions_review",
         "Get one conditional offer with every condition measured",
         "Read one conditional offer whole, in one call. First the offer as held: the applicant, the programme, the day "
         "the offer was made, the day the programme starts, the qualification, each condition with its rule and minimum, "
         "the results received from the awarding body with their status, and any English test score received. Then, "
         "under added_by_the_university: the day of the review; the facts the reply opens with (applicant, programme, "
         "offer made, programme starts, status); and measures, one for each condition in the offer's order, each with a "
         "standing in the words of the marks (met, not met, still awaited, cannot tell), a sentence with the minimum and "
         "the result received, and a source. A result exactly on the minimum meets it. An offer that has been confirmed "
         "or withdrawn carries the decision with who made it and when. The read changes nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_offer_conditions_review(offer_id: str = ofc_p):
        return whole(offer_or_404(offer_id))

    draft_operations(app, st, path="/offers/{offer_id}/checks", id_name="offer_id", id_example="OFC-6501",
                     record_or_404=offer_or_404, field="check_drafts", label="offer_conditions_checks",
                     what="offer conditions check", list_op="list_offer_conditions_checks",
                     save_op="save_offer_conditions_check", for_whom="admissions officer", marks=MARKS,
                     proposals=PROPOSALS, item_words="a condition of the offer", model_name="OfferConditionsCheck",
                     unchanged="The offer is unchanged; no offer is confirmed, changed or withdrawn.")

    @reg(app, "post", "/offers/{offer_id}/decision", "decide_conditional_offer",
         "Confirm or withdraw a conditional offer (change)",
         "Record what the admissions officer decides on one conditional offer. confirm sets the status of the offer to "
         "confirmed. withdraw sets it to withdrawn and stores the conditions the withdrawal rests on. The conditions and "
         "the results stay as they are, and nothing is sent to the applicant. A refusal of the call gives the reason and "
         "changes nothing. 404: a conditional offer or a member of staff not held. 422: decided_by blank, or withdraw "
         "without a reason. 409: the person is not the admissions officer (ADR-1); the offer is confirmed or withdrawn "
         "already, the draft version is not saved, or does not agree with the records: a mark that differs, a condition "
         "with no row, or a row about nothing the records measure (ADR-2); either "
         "decision while a result is awaited or not confirmed by the awarding body (OCR-4, ADR-4), also when another "
         "condition is not met; confirm with a condition not met (ADR-3); withdraw with every condition met (ADR-4).")
    def decide_conditional_offer(body: OfferDecision, offer_id: str = ofc_p):
        with st.lock:
            o = offer_or_404(offer_id)
            reason = dc.said(body.reason)
            if body.decision == "withdraw" and not reason:
                raise dc.not_valid("reason is blank. A withdrawal of an offer gives its reason.")
            person = dc.named_staff(d(), body.decided_by, field="decided_by", act="decides a conditional offer",
                                    roles=dc.roles_of(d(), "ad_decision_rules", "decide_conditional_offer"))
            dc.only_once(o.get("decision"), f"{o['id']} was {o['status']}")
            draft = dc.saved_draft(o, "check_drafts", body.draft_version, "offer conditions check")
            measures = measures_of(o)
            dc.draft_agrees(draft, measures, "offer conditions check")

            waiting = [m for m in measures if m["standing"] in OPEN]
            not_met = [m for m in measures if m["standing"] == "not met"]
            done = "confirmed" if body.decision == "confirm" else "withdrawn"
            if waiting:
                raise dc.refused(f"{o['id']} is neither confirmed nor withdrawn under ADR-4 while a result is awaited or "
                                 "not confirmed. " + " ".join(m["sentence"] for m in waiting))
            if body.decision == "confirm" and not_met:
                raise dc.refused(f"{o['id']} cannot be confirmed under ADR-3. " + " ".join(m["sentence"] for m in not_met))
            if body.decision == "withdraw" and not not_met:
                raise dc.refused(f"{o['id']} cannot be withdrawn under ADR-4: every condition, "
                                 f"{join(m['item'] for m in measures)}, is met.")
            rests_on = [m["item"] for m in not_met]
            o["decision"] = note = dc.signed(st, person, decision=body.decision, draft_version=body.draft_version,
                                             reason=reason, rests_on=rests_on)
            o["status"] = done
            st.save()
            under = f", because {join(rests_on)} {'is' if len(rests_on) == 1 else 'are'} not met" if rests_on else (
                ": every condition is met")
            return dc.applied(f"{o['id']} is {done} by {dc.signed_words(note)}{under}.", offer_id=o["id"],
                              conditional_offer=received_only(o, DRAFTS))
