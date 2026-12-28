"""Risk, the decisions part: the changes a member of staff makes in this system, and the rules of who decides. The helper
of every change is decisions.py.

decide_regulator_notification records, for one regime of an incident, whether its regulator is notified. An incident may
fall under several regimes, so the case keeps a list, regime_decisions. set_self_assessment_ratings records the rating of
each risk of a unit and holds the self-assessment. Nothing here is sent to a regulator.
"""

import re
from datetime import datetime
from typing import Annotated, Literal

from fastapi import Path
from pydantic import BeforeValidator, Field

from ..common import Ctx, conflict, reg
from ..seed_common import MONTHS, at, long_date, long_time
from ..seed_risk_decisions import SET
from . import decisions as D
from .shared import join, plural, received_only

NOT_DECIDED, NOT_SET = "Nothing was decided.", "Nothing was set."


class NotificationDecision(D.StaffBody):
    draft_version: D.Version = Field(..., description="The version number of the saved notification readiness pack the decision rests on.")
    decision: Literal["notify", "do not notify"] = Field(..., description=(
        "notify, or do not notify. A regulator is not notified only where the regime's criteria are not met."))
    at: D.Clock = Field(..., description="The time of the decision on the company date, written HH:MM. The regime's clock is held against it.")
    reason: D.Reason = Field("", description=(
        f"Why, in at least {D.FEWEST_CHARACTERS} characters. Needed to notify after the clock ran out, and to notify while facts are missing."))
    note: D.Note = ""


def _by_risk(value):
    """A map from risk ids, each written as the register writes it and given once."""
    if not isinstance(value, dict):
        return value
    out = {}
    for ident, held in value.items():
        ident = D.shown(ident).strip().upper()
        if ident in out:
            raise ValueError(f'"{ident[:60]}" is given twice, and one is asked for. {D.CLOSING}')
        out[ident] = held
    return out


def _rating(value):
    return value.strip().lower() if isinstance(value, str) else value


Rating = Annotated[Literal["low", "medium", "high"], BeforeValidator(_rating)]


class SelfAssessmentRatings(D.StaffBody):
    draft_version: D.Version = Field(..., description="The version number of the saved self-assessment pre-read the ratings rest on.")
    ratings: Annotated[dict[str, Rating], BeforeValidator(_by_risk)] = Field(..., min_length=1, description=(
        "The rating of each open risk of the unit, by the risk's id: low, medium or high."), examples=[{"RXR-17": "medium"}])
    reasons: Annotated[dict[str, D.NeededReason], BeforeValidator(_by_risk)] = Field({}, description=(
        f"Why a risk has its rating, by the risk's id, in at least {D.FEWEST_CHARACTERS} characters each. Needed for each risk with a "
        "register gap, and may be left out for the others."), examples=[{"RXR-18": "No control treats it yet, so it stays high."}])
    note: D.Note = ""


def runs_out(measure: dict, clock: str) -> str:
    """When a regime's clock runs out, read from the sentence of its measure: "The clock runs <the regime's clock>: from
    25 Nov 2026 at 11:00, it runs out on 30 Nov 2026 at 11:00." The day and the time, as the records write one."""
    said = measure["sentence"].split(f"The clock runs {clock}: ")[1]
    day, month, year, hour = re.match(r".*?it runs out (?:at the latest )?on (\d+) (\w{3}) (\d{4}) at (\d\d:\d\d)", said).groups()
    return datetime.fromisoformat(f"{year}-{MONTHS.index(month) + 1:02d}-{int(day):02d}T{hour}").isoformat(timespec="minutes")


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "risk", SET)

    # -------------------------------------------------------------- whether a regulator is notified

    @reg(app, "post", "/notification-cases/{notification_case_id}/regimes/{regime_id}/decision",
         "decide_regulator_notification", "Decide whether a regulator is notified (change)",
         "Record, for one regime of an incident notification case, whether its regulator is notified, in the name of the "
         "compliance officer (RX-AU-21), on a saved notification readiness pack; only the pack's row on that regime is "
         "compared with the records. Where the compliance officer owns the incident, their line manager decides in their place "
         "(RX-AU-1). A regulator is notified where the criteria are met, or with a reason while facts are missing, and is not "
         "notified only where they are not met. The company has no clock, so the body gives the time of the decision, at, on the "
         "company date. A decision at the minute the regime's clock runs out is in time; to notify after it needs a reason. "
         "Each regime is decided on its own, in the list regime_decisions of the case, and the case is decided when every "
         "regime looked at is. The decision is recorded and nothing is sent to any regulator. An unknown regime answers 404 as "
         "well. "
         + D.refused_when("incident notification case", NOT_DECIDED, "the regime is decided already in the case",
                          "the person does not hold the decision, or owns the incident",
                          "the regime covers none of the kinds of the incident (RX-NP-1)",
                          "the draft version is not saved on the case",
                          "the draft's mark on the regime differs from the records as they stand",
                          "the time is before the company was aware of the incident or classified it",
                          "the decision is not to notify, and the criteria are met (RX-NP-2) or facts are missing (RX-NP-3)",
                          "the decision is to notify, and the criteria are not met",
                          "the decision is to notify with facts missing, or after the clock ran out, and no reason is given"))
    def decide_regulator_notification(
            body: NotificationDecision,
            notification_case_id: str = Path(..., description="The incident notification case's id, for example RXNC-9006."),
            regime_id: str = Path(..., description="The regime's id in the notification rule matrix, for example RXNM-4.")):
        with st.lock:
            d, end = st.data, NOT_DECIDED
            c = D.record_or_404(d["rk_notification_cases"], "incident notification case", notification_case_id, end)
            m = D.record_or_404(d["rk_notification_matrix"], "regime", regime_id, end)
            D.person_or_404(d, body.decided_by, end)
            D.once(d, c, end, field="regime_decisions", item=m["id"])
            who = D.who_decides(d, "RX-AU-21", c, body.decided_by, {c["owner_id"]: f"owns the incident of {c['id']}"}, end)
            measures = D.measured(app, "get_notification_case_review", c["id"])["added_by_the_company"]["measures"]
            found = next((x for x in measures if x["item"] == m["id"]), None)
            if found is None:
                raise conflict(f"{m['id']}, {m['title']}, covers incidents of the kind {join(m['kinds'])}, and {c['id']} is of the "
                               f"{'kind' if len(c['kinds']) == 1 else 'kinds'} {join(c['kinds'])}, so the regime is not looked at "
                               f"(RX-NP-1). {end}")
            draft = D.saved_draft(c, "pack_drafts", body.draft_version, "notification readiness pack", end)
            D.draft_agrees(draft, measures, end, item=m["id"])
            when, last = at(st.settings.company_today, 0, body.at), max(filter(None, (c["aware_at"], c["classified_at"])))
            if when < last:
                raise conflict(f"The last time on the record of {c['id']} is {long_time(last)}, after the time given, "
                               f"{long_time(when)}. {end}")
            notify, standing, rule = body.decision == "notify", found["standing"], []
            if notify and standing == "not met":
                raise conflict(f"{found['sentence']} A regulator is notified where the criteria are met or may be. {end}")
            if not notify and standing != "not met":
                raise conflict(f"{found['sentence']} So {m['regulator']} cannot be left without a notification. {end}")
            ends = runs_out(found, m["clock"]) if notify else None
            if notify:
                rule = ["RX-NP-2" if standing == "criteria met" else "RX-NP-3"]
                if standing == "facts missing" and not body.reason:
                    raise conflict(f"{found['sentence']} To notify while facts are missing needs a reason. {end}")
                if when > ends and not body.reason:
                    raise conflict(f"The clock of {m['id']} ran out on {long_time(ends)}, before the time given, {long_time(when)}. "
                                   f"To notify after it needs a reason. {end}")
            left = [x["item"] for x in measures if x["item"] != m["id"]
                    and x["item"] not in {y["item"] for y in c.get("regime_decisions", [])}]
            if not left:
                c["status"] = "decided"
            decision = D.decide(st, c, decision=body.decision, decided_by=body.decided_by, held_as=who["as"],
                                rule_ids=[*who["rule_ids"], *rule], draft_version=body.draft_version, reason=body.reason,
                                note=body.note, field="regime_decisions", item=m["id"], decided_at=when, clock_runs_out_at=ends,
                                in_time=when <= ends if notify else None)
            return {"applied": True, "kind": "change", "notification_case_id": c["id"], "regime_id": m["id"], "decision": decision,
                    "notification_case": received_only(c, {"pack_drafts": "notification_readiness_packs"}),
                    "message": f"For {c['id']} it is recorded in the simulated company that {m['regulator']} is "
                               f"{'to be notified' if notify else 'not notified'}, under {m['id']}. "
                               + (f"{join(left)} {'awaits' if len(left) == 1 else 'await'} a decision. " if left else
                                  "Every regime looked at is decided. ")
                               + "Nothing is sent to any regulator. get_notification_case_review shows it."}

    # -------------------------------------------------------------- the ratings of a risk unit

    @reg(app, "post", "/self-assessments/{self_assessment_id}/ratings", "set_self_assessment_ratings",
         "Set the ratings of a self-assessment (change)",
         "Set the rating of every open risk of a unit, low, medium or high, in the name of the head of the unit (RX-AU-22), on "
         "a saved pre-read. ratings gives one rating for each risk, by its id, and reasons says why: it is needed for each risk "
         "with a register gap (RX-SA-2 to RX-SA-5). The self-assessment is then held on the company date with these ratings, "
         "and the pre-read of the next one opened for the unit compares with them. The risks of the register are "
         "unchanged, and so are their "
         "gaps. A self-assessment that is held has no pre-read, so its review answers 404: list_self_assessments shows it. "
         + D.refused_when("self-assessment", NOT_SET, "the self-assessment is held already",
                          "the person is not the head of the unit", "the draft version is not saved on the self-assessment",
                          "a mark of the draft differs from the records as they stand",
                          "a rating or a reason is for something that is not an open risk of the unit",
                          "a risk of the unit has no rating (RX-SA-6)",
                          "a risk with a register gap has no reason"))
    def set_self_assessment_ratings(body: SelfAssessmentRatings, self_assessment_id: str = Path(
            ..., description="The self-assessment's id, for example RXW-3106.")):
        with st.lock:
            d, end = st.data, NOT_SET
            r = D.record_or_404(d["rk_self_assessments"], "self-assessment", self_assessment_id, end)
            D.person_or_404(d, body.decided_by, end)
            D.once(d, r, end)
            if r["status"] == "held":
                raise conflict(f"{r['id']} was held on {long_date(r['held_on'])}, and its ratings stand. {end}")
            held_as = D.must_hold(d, "RX-AU-22", r, body.decided_by, end)
            draft = D.saved_draft(r, "pre_read_drafts", body.draft_version, "self-assessment pre-read", end)
            measures = D.measured(app, "get_self_assessment_review", r["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            unit, risks = d["rk_units"][r["unit_id"]], [m["item"] for m in measures]
            for what, given in (("rating", body.ratings), ("reason", body.reasons)):
                other = [i for i in given if i not in risks]
                if other:
                    raise conflict(f"A {what} is given for {join(x[:60] for x in other)}, and the open risks of {unit['id']} "
                                   f"{unit['name']} are {join(risks)}. {end}")
            left = [i for i in risks if i not in body.ratings]
            if left:
                raise conflict(f"{join(left)} {'has' if len(left) == 1 else 'have'} no rating, and the unit head rates each open risk "
                               f"of {unit['id']} {unit['name']} (RX-SA-6). {end}")
            for m in measures:
                if m["standing"] == "register gap" and m["item"] not in body.reasons:
                    raise conflict(f"{m['item']}, {m['title']}. {m['sentence']} A risk with a register gap is rated with a reason. {end}")
            r["ratings"] = {i: body.ratings[i] for i in risks}
            r["held_on"], r["status"] = st.settings.company_today.isoformat(), "held"
            # The company date may not move between two of them, so the order is kept as a running number.
            r["held_order"] = 1 + max(x.get("held_order", 0) for x in d["rk_self_assessments"].values())
            decision = D.decide(st, r, decision="set", decided_by=body.decided_by, held_as=held_as, rule_ids=["RX-AU-22", "RX-SA-6"],
                                draft_version=body.draft_version, note=body.note, ratings=dict(r["ratings"]),
                                reasons={i: body.reasons[i] for i in risks if i in body.reasons})
            return {"applied": True, "kind": "change", "self_assessment_id": r["id"], "decision": decision,
                    "self_assessment": received_only(r, {"pre_read_drafts": "self_assessment_pre_reads"}),
                    "message": f"{r['id']} of {unit['id']} {unit['name']} is held in the simulated company, with "
                               f"{plural(len(risks), 'rating')}. The risks of the register are unchanged. list_self_assessments shows "
                               "it; get_self_assessment_review answers 404, as for every self-assessment that is held."}
