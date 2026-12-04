"""The security incident register, the post-incident part: the post-incident rules SE-PI-1 to SE-PI-5, the company's
controls and the closing reviews.

Two reads serve Security Post-Incident Report. The question gives one closing review with the lead's closing account in
the lead's words, and three closed lists a model picks from: what worked, the control gap and the root cause. The review
takes the model's answer, measures each pick against its list and the account's words, writes the timeline from the
minutes held, and proposes the standard action of the control gap with its owner and the day it is due. Nothing here
issues a report or assigns an action.
"""

from datetime import date, timedelta

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_incidents_postincident import ACTION_DAYS, CAUSES, WORKED
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, received_only, worked

MARKS = ("not a choice", "check the words", "not established", "not worked out", "none stated", "stated", "proposed")
PROPOSALS = (
    "for the incident response lead, a pick is missing or not on its list: write that part of the report by hand",
    "for the incident response lead, check the words a pick rests on, then issue or change the report",
    "for the incident response lead, establish the root cause, or issue the report with it not established",
    "for the incident response lead, review the report and assign the proposed action")
DRAFTS = {"report_drafts": "post_incident_reports"}
FAULTS = ("not a choice", "check the words")


def spell(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    parts = ([f"{hours} hour{'' if hours == 1 else 's'}"] if hours else []) + \
            ([f"{rest} minute{'' if rest == 1 else 's'}"] if rest or not hours else [])
    return " ".join(parts)


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def review_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get("ir_closing_reviews", {}).get(rid)
        if r is None:
            raise not_found("closing review", rid, "The security incident register holds no closing review with that "
                                                   "id. Nothing else was looked up and nothing was saved.")
        return r

    def controls() -> list:
        return sorted(d().get("ir_controls", {}).values(), key=lambda c: c["id"])

    def question_of(r: dict) -> dict:
        said = f'The incident lead wrote: "{r["closing_account"]}"'
        return {"closing_review": r["id"], "items": [
            {"item": "worked",
             "ask": f"What does the closing account say worked? {said} Pick the one thing the account says worked. "
                    "Where it says nothing worked, answer none.",
             "choices": [{"choice": w, "means": f"The account says the {w} worked."} for w in WORKED]},
            {"item": "gap",
             "ask": f"Which control does the closing account say was missing or did not hold? {said} Pick the one "
                    "control. Where the account states no gap, answer none.",
             "choices": [{"choice": c["id"], "means": c["name"]} for c in controls()]},
            {"item": "cause",
             "ask": f"What root cause does the closing account state? {said} Pick the one root cause the account "
                    "states. Where the account says the cause is not known, pick not established.",
             "choices": [{"choice": c, "means": "The account says the root cause is not known." if c ==
                          "not established" else f"The account states this root cause: {c}."} for c in CAUSES]}]}

    def whole(r: dict, answer: str) -> dict:
        picks, said = picks_of(answer), r["closing_account"]
        to_detect = minutes_between(r["earliest_activity_at"], r["detected_at"])
        to_contain = minutes_between(r["detected_at"], r["contained_at"])
        rows = [measure("SE-PI-1", "Timeline", "stated",
                        f"Earliest known activity {long_time(r['earliest_activity_at'])}; detected "
                        f"{long_time(r['detected_at'])}, {spell(to_detect)} later; contained "
                        f"{long_time(r['contained_at'])}, {spell(to_contain)} after detection; closed "
                        f"{long_time(r['closed_at'])}.", r["id"], minutes_to_detect=to_detect,
                        minutes_to_contain=to_contain)]
        # SE-PI-2, what worked
        listed = {plain(w): w for w in WORKED}
        state, what, quote, raw = pick_for(picks, "worked", listed, said)
        fault = pick_fault(state, "worked", len(listed), quote, raw, "closing account")
        if fault:
            rows.append(measure("SE-PI-2", "What worked", fault[0], fault[1], r["id"]))
        elif state == "none":
            rows.append(measure("SE-PI-2", "What worked", "none stated",
                                "The closing account names nothing that worked, by the answer given.", r["id"]))
        else:
            rows.append(measure("SE-PI-2", "What worked", "stated",
                                f'The {what} worked. The incident lead wrote: "{quote}".', r["id"], picked=what,
                                quote=quote))
        # SE-PI-3, the control gap
        listed = {plain(c["id"]): c for c in controls()}
        state, gap, quote, raw = pick_for(picks, "gap", listed, said)
        fault = pick_fault(state, "gap", len(listed), quote, raw, "closing account")
        if fault:
            rows.append(measure("SE-PI-3", "Control gap", fault[0], fault[1], r["id"]))
        elif state == "none":
            rows.append(measure("SE-PI-3", "Control gap", "none stated",
                                f"The closing account states no gap in any of the {len(listed)} controls, by the "
                                "answer given.", r["id"]))
        else:
            rows.append(measure("SE-PI-3", "Control gap", "stated",
                                f'{gap["id"]}, {gap["name"]}. The incident lead wrote: "{quote}".', gap["id"],
                                picked=gap["id"], quote=quote))
        gap_state = rows[-1]["standing"]
        # SE-PI-4, the root cause
        listed = {plain(c): c for c in CAUSES}
        state, cause, quote, raw = pick_for(picks, "cause", listed, said)
        if state == "none" or (state in ("ok", "words") and cause == "not established"):
            state, cause = "ok", "not established"
        fault = pick_fault(state, "cause", len(listed), quote, raw, "closing account")
        if fault:
            rows.append(measure("SE-PI-4", "Root cause", fault[0], fault[1], r["id"]))
        elif cause == "not established":
            rows.append(measure("SE-PI-4", "Root cause", "not established",
                                "The root cause is not established, by the answer given. The report says so and "
                                "names none.", r["id"], picked=cause))
        else:
            rows.append(measure("SE-PI-4", "Root cause", "stated",
                                f'{cause[0].upper()}{cause[1:]}. The incident lead wrote: "{quote}".', r["id"],
                                picked=cause, quote=quote))
        # SE-PI-5, the proposed action
        if gap_state in FAULTS:
            rows.append(measure("SE-PI-5", "Proposed action", "not worked out",
                                "No action is proposed, because the control gap is not settled.", r["id"]))
        elif gap_state == "none stated":
            rows.append(measure("SE-PI-5", "Proposed action", "none stated",
                                "No action is proposed, because the closing account states no control gap.", r["id"]))
        else:
            due = (date.fromisoformat(today()) + timedelta(days=ACTION_DAYS)).isoformat()
            rows.append(measure("SE-PI-5", "Proposed action", "proposed",
                                f"{gap['standard_action']} Owner: {named(d(), gap['owner_id'])}, who owns "
                                f"{gap['name']}. Due {long_date(due)}, {ACTION_DAYS} days after the day of the "
                                "review. The action is proposed, not assigned.", gap["id"], owner=gap["owner_id"],
                                due=due))
        facts = [("incident", r["title"]), ("lead", named(d(), r["lead_id"])),
                 ("closed", long_time(r["closed_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system issues no report and assigns no action: the incident response lead decides.")}

    @reg(app, "get", "/closing-reviews/rules", "get_post_incident_rules", "Get the post-incident rules",
         "Read the post-incident rules SE-PI-1 to SE-PI-5, each with its id, title and words, with the company's "
         "controls (id, name, owner, standard action) and the days an action is given. It reports on no incident.")
    def get_post_incident_rules():
        return listing(list(d().get("ir_post_incident_rules", {}).values()), controls=controls(),
                       action_days=ACTION_DAYS,
                       sentence=f"The post-incident rules are SE-PI-1 to SE-PI-5, with the controls SEKC-1 to SEKC-5. "
                                f"A proposed action is due {ACTION_DAYS} days after the day of the review.")

    rid_p = Path(..., description="The closing review's id, for example SEPI-7601.")

    @reg(app, "get", "/closing-reviews/{review_id}/question", "get_closing_review_question",
         "Get the question of one closing review",
         "Read one closing review, in one call, with the question of its report. First the review as held: the "
         "incident's title, its lead, the minutes of the earliest known activity, the detection, the containment and "
         "the close, and the lead's closing account in the lead's words. Then, under added_by_the_company: the day of "
         "the review and the question: three items (worked, gap, cause), each with what is asked and a closed list of "
         "choices: what worked, the company's controls by id, and the root causes. The read changes nothing. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_closing_review_question(review_id: str = rid_p):
        r = review_or_404(review_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(r)}}

    @reg(app, "get", "/closing-reviews/{review_id}/review", "get_closing_review_report",
         "Get one closing review with an answer measured",
         "Read one closing review whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "worked", "choice": "detection", "quote": "words of the closing account"}, '
         '{"item": "gap", "choice": "SEKC-1", "quote": "..."}, {"item": "cause", "choice": "not established", '
         '"quote": ""}]}; "none" says the account states none. First the review as held. Then, under '
         "added_by_the_company: the day of the review; the facts the reply opens with (incident, lead, closed, "
         "status); and measures, one for each rule SE-PI-1 to SE-PI-5 in order (timeline, what worked, control gap, "
         "root cause, proposed action), each with a standing in the words of the marks (not a choice, check the "
         "words, not established, not worked out, none stated, stated, proposed), a sentence, a source and the "
         "facts. The read changes nothing. An answer that is not one JSON object with a list of picks answers 422; "
         "an id the system does not hold answers 404 with the id written out.")
    def get_closing_review_report(review_id: str = rid_p,
                                  answer: str = Query(..., description='The answer as JSON text, for example '
                                                                       '{"picks": [{"item": "worked", "choice": '
                                                                       '"detection", "quote": "The sign-in alert '
                                                                       'fired"}]}.')):
        return whole(review_or_404(review_id), answer)

    draft_operations(app, st, path="/closing-reviews/{review_id}/report-drafts", id_name="review_id",
                     id_example="SEPI-7601", record_or_404=review_or_404, field="report_drafts",
                     label="post_incident_reports", what="post-incident report",
                     list_op="list_post_incident_reports", save_op="save_post_incident_report",
                     for_whom="incident response lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a post-incident rule", model_name="PostIncidentReport",
                     unchanged="The closing review is unchanged; no report is issued and no action is assigned.")
