"""Security assurance, the board part: the board report rules SE-BD-1 to SE-BD-6 and the quarter packs.

Two reads serve Board Security Report. The question gives one quarter pack with its three risk register extracts, each
with its owner's assessment as text, and for each risk a closed list of directions a model picks from. The review takes
the model's answer, measures each pick against the list and the assessment's words, writes the incidents and the
operational figures of the quarter beside the quarter before, and lists the points for the board. Nothing here approves
a report or sends one.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_assurance_board import DIRECTIONS, PLACES, SEVERITIES, TRIAGE_TARGET_MINUTES
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, plural, received_only, worked

MARKS = ("not a choice", "check the words", "not worked out", "points", "rising", "outside target", "not said",
         "steady", "falling", "within target", "stated", "none")
PROPOSALS = (
    "for the head of information security, a pick is missing or not on its list: write that risk's line by hand",
    "for the head of information security, check the words a pick rests on against the risk register, then approve",
    "for the head of information security, review the narrative with its points for the board, and approve it",
    "for the head of information security, review the narrative, which has no point for the board, and approve it")
DRAFTS = {"narrative_drafts": "board_report_narratives"}
FAULTS = ("not a choice", "check the words")


def figure(value) -> str:
    return f"{value:g}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def pack_or_404(ident: str) -> dict:
        pid = ident.strip().upper()
        r = d().get("sa_quarter_packs", {}).get(pid)
        if r is None:
            raise not_found("quarter pack", pid, "Security assurance holds no quarter pack with that id. Nothing "
                                                 "else was looked up and nothing was saved.")
        return r

    def question_of(p: dict) -> dict:
        means = {"rising": "The owner judges the risk higher than in the quarter before.",
                 "steady": "The owner judges the risk unchanged.",
                 "falling": "The owner judges the risk lower than in the quarter before.",
                 "not said": "The owner's assessment gives no direction."}
        return {"quarter_pack": p["id"], "items": [
            {"item": place,
             "ask": f'Which direction does the owner\'s assessment give the {place}, {r["id"]} {r["title"]}? The '
                    f'owner wrote: "{r["assessment"]}" Pick the one direction the assessment states. Where it '
                    "states none, pick not said.",
             "choices": [{"choice": c, "means": means[c]} for c in DIRECTIONS]}
            for place, r in zip(PLACES, p["risks"])]}

    def whole(p: dict, answer: str) -> dict:
        picks, rows, points = picks_of(answer), [], []
        now, was = p["incidents"], p["incidents_quarter_before"]
        total, total_was = sum(now.values()), sum(was.values())
        rows.append(measure("SE-BD-1", "Incidents of the quarter", "stated",
                            f"{plural(total, 'incident')} in the quarter, {total_was} in the quarter before: " +
                            ", ".join(f"{now[s]} {s} ({was[s]} before)" for s in SEVERITIES) + ".", p["id"],
                            incidents=now, before=was))
        if now["critical"]:
            points.append(f"{plural(now['critical'], 'critical incident')} in the quarter, against "
                          f"{was['critical']} in the quarter before")
        triage, clicks, clicks_was = (p["median_triage_minutes"], p["phishing_click_percent"],
                                      p["phishing_click_percent_quarter_before"])
        inside = triage <= TRIAGE_TARGET_MINUTES
        edge = ", exactly the target" if triage == TRIAGE_TARGET_MINUTES else ""
        moved = ("down from" if clicks < clicks_was else "up from" if clicks > clicks_was else "the same as")
        rows.append(measure("SE-BD-2", "Operational figures", "within target" if inside else "outside target",
                            f"The median time to triage an alert was {triage} minutes against a target of "
                            f"{TRIAGE_TARGET_MINUTES}{edge}. {figure(clicks)} percent of staff clicked a simulated "
                            f"phishing mail, {moved} {figure(clicks_was)} percent in the quarter before.", p["id"],
                            median_triage_minutes=triage, click_percent=clicks))
        if not inside:
            points.append(f"the median time to triage an alert was {triage} minutes, outside the target of "
                          f"{TRIAGE_TARGET_MINUTES}")
        listed = {plain(c): c for c in DIRECTIONS}
        for n, (place, r) in enumerate(zip(PLACES, p["risks"]), 3):
            rule, title = f"SE-BD-{n}", f"{place[0].upper()}{place[1:]}"
            state, way, quote, raw = pick_for(picks, place, listed, r["assessment"])
            if state == "none" or (state in ("ok", "words") and way == "not said"):
                state, way = "ok", "not said"
            fault = pick_fault(state, f"the {place}", len(listed), quote, raw, "owner's assessment")
            who = f"{r['id']} {r['title']}, owner {named(d(), r['owner_id'])}"
            if fault:
                rows.append(measure(rule, title, fault[0], fault[1], r["id"]))
            elif way == "not said":
                rows.append(measure(rule, title, "not said",
                                    f"{who}: the owner's assessment gives no direction, by the answer given.",
                                    r["id"], picked=way))
            else:
                rows.append(measure(rule, title, way, f'{who}: {way}. The owner wrote: "{quote}".', r["id"],
                                    picked=way, quote=quote))
                if way == "rising":
                    points.append(f"{r['id']} {r['title']} is rising")
        if any(m["standing"] in FAULTS for m in rows):
            rows.append(measure("SE-BD-6", "Points for the board", "not worked out",
                                "The points are not complete, because a pick above is not settled.", p["id"]))
        elif points:
            rows.append(measure("SE-BD-6", "Points for the board", "points",
                                f"{plural(len(points), 'point')} for the board: " +
                                " ".join(f"({i}) {x[0].upper()}{x[1:]}." for i, x in enumerate(points, 1)), p["id"],
                                points=points))
        else:
            rows.append(measure("SE-BD-6", "Points for the board", "none",
                                "No point for the board: no critical incident, every figure within its target and "
                                "no risk rising.", p["id"], points=[]))
        facts = [("quarter ended", long_date(p["quarter_ended_on"])), ("presenter", named(d(), p["presenter_id"])),
                 ("risks", ", ".join(r["id"] for r in p["risks"])), ("status", p["status"])]
        return {**received_only(p, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system approves no report and sends none: the head of information security approves "
                          "and presents it.")}

    @reg(app, "get", "/quarter-packs/rules", "get_board_report_rules", "Get the board report rules",
         "Read the board report rules SE-BD-1 to SE-BD-6, each with its id, title and words, with the target for the "
         "median time to triage an alert. It reports on no quarter.")
    def get_board_report_rules():
        return listing(list(d().get("sa_board_report_rules", {}).values()),
                       triage_target_minutes=TRIAGE_TARGET_MINUTES,
                       sentence=f"The board report rules are SE-BD-1 to SE-BD-6. The target for the median time to "
                                f"triage an alert is {TRIAGE_TARGET_MINUTES} minutes.")

    pid_p = Path(..., description="The quarter pack's id, for example SEBQ-9401.")

    @reg(app, "get", "/quarter-packs/{pack_id}/question", "get_quarter_pack_question",
         "Get the question of one quarter pack",
         "Read one quarter pack, in one call, with its question. First the pack as held: the day the quarter ended, "
         "the presenter, the incidents of the quarter and of the quarter before by severity, the median time to "
         "triage an alert, the share of staff who clicked a simulated phishing mail, and three risks of the register, "
         "each with its id, title, owner and the owner's assessment as text. Then, under added_by_the_company: the "
         "day of the review and the question: three items (first risk, second risk, third risk), each with what is "
         "asked, the owner's assessment in it, and a closed list of choices: rising, steady, falling and not said. "
         "The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_quarter_pack_question(pack_id: str = pid_p):
        p = pack_or_404(pack_id)
        return {**received_only(p, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(p)}}

    @reg(app, "get", "/quarter-packs/{pack_id}/review", "get_quarter_pack_review",
         "Get one quarter pack with an answer measured",
         "Read one quarter pack whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "first risk", "choice": "rising", "quote": "words of the owner\'s assessment"}, '
         '{"item": "second risk", "choice": "steady", "quote": "..."}, {"item": "third risk", "choice": "not said", '
         '"quote": ""}]}. First the pack as held. Then, under added_by_the_company: the day of the review; the facts '
         "the reply opens with (quarter ended, presenter, risks, status); and measures, one for each rule SE-BD-1 to "
         "SE-BD-6 in order (incidents of the quarter, operational figures, first risk, second risk, third risk, "
         "points for the board), each with a standing in the words of the marks (not a choice, check the words, not "
         "worked out, points, rising, outside target, not said, steady, falling, within target, stated, none), a "
         "sentence, a source and the facts. The read changes nothing. An answer that is not one JSON object with a "
         "list of picks answers 422; an id the system does not hold answers 404 with the id written out.")
    def get_quarter_pack_review(pack_id: str = pid_p,
                                answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                     '[{"item": "first risk", "choice": "rising", '
                                                                     '"quote": "higher than in the quarter '
                                                                     'before"}]}.')):
        return whole(pack_or_404(pack_id), answer)

    draft_operations(app, st, path="/quarter-packs/{pack_id}/narratives", id_name="pack_id",
                     id_example="SEBQ-9401", record_or_404=pack_or_404, field="narrative_drafts",
                     label="board_report_narratives", what="board report narrative",
                     list_op="list_board_report_narratives", save_op="save_board_report_narrative",
                     for_whom="head of information security", marks=MARKS, proposals=PROPOSALS,
                     item_words="a board report rule", model_name="BoardReportNarrative",
                     unchanged="The quarter pack is unchanged; no report is approved and nothing is sent to the "
                               "board.")
