"""Security monitoring, the briefing part: the briefing rules SE-TB-1 to SE-TB-4 and the weekly briefings with their
stored intelligence reports.

Two reads serve Threat Intelligence Briefing. The question gives one briefing with its three reports as text, and for
each report the company's list of techniques as a closed list a model picks from. The review takes the model's answer,
measures each pick against the list and the report's words, says whether the technique is in one of the company's threat
profiles and which detection rules are tagged with it, and lists the points for the briefing, each citing its report.
Nothing here issues a briefing or changes a rule.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_monitoring_briefings import PLACES
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, plural, received_only, worked

MARKS = ("not a choice", "check the words", "points", "relevant", "not worked out", "not relevant", "none stated",
         "none")
PROPOSALS = (
    "for the threat intelligence analyst, a pick is missing or not on its list: read that report by hand",
    "for the threat intelligence analyst, check the words a pick rests on against its report, then issue the briefing",
    "for the threat intelligence analyst, review the points and issue the briefing",
    "for the threat intelligence analyst, issue the briefing with no point for the company, or change it")
DRAFTS = {"briefing_drafts": "threat_briefings"}
FAULTS = ("not a choice", "check the words")
ORDER = {"high": 0, "medium": 1, "low": 2}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def briefing_or_404(ident: str) -> dict:
        bid = ident.strip().upper()
        r = d().get("mo_briefings", {}).get(bid)
        if r is None:
            raise not_found("briefing", bid, "Security monitoring holds no briefing with that id. Nothing else was "
                                             "looked up and nothing was saved.")
        return r

    def techniques() -> list:
        return sorted(d().get("mo_techniques", {}).values(), key=lambda t: t["id"])

    def question_of(b: dict) -> dict:
        choices = [{"choice": t["id"], "means": t["name"]} for t in techniques()]
        return {"briefing": b["id"], "items": [
            {"item": place,
             "ask": f'Which technique does the {place} describe? The report, {r["id"]} from the {r["source"]}, '
                    f'reads: "{r["text"]}" Pick the one technique the report describes. Where it describes none of '
                    "them, answer none.",
             "choices": choices} for place, r in zip(PLACES, b["reports"])]}

    def profiles_of(tid: str) -> list:
        found = []
        for p in sorted(d()["mo_threat_profiles"].values(), key=lambda p: p["id"]):
            for t in p["techniques"]:
                if t["technique_id"] == tid:
                    found.append((p, t["priority"]))
        return found

    def rules_of(tid: str) -> str:
        on = sorted((r["id"] for r in d()["mo_detections"].values()
                     if r["technique_id"] == tid and r["switched_on"]), key=lambda x: int(x.split("-")[1]))
        off = sorted((r["id"] for r in d()["mo_detections"].values()
                      if r["technique_id"] == tid and not r["switched_on"]), key=lambda x: int(x.split("-")[1]))
        if on:
            return f"Detection {'rule' if len(on) == 1 else 'rules'} switched on for it: {', '.join(on)}."
        if off:
            return f"No detection rule is switched on for it; {', '.join(off)} is switched off."
        return "No detection rule is tagged with it."

    def whole(b: dict, answer: str) -> dict:
        picks, rows, points = picks_of(answer), [], []
        listed = {plain(t["id"]): t for t in techniques()}
        for n, (place, r) in enumerate(zip(PLACES, b["reports"]), 1):
            rule, title = f"SE-TB-{n}", f"{place[0].upper()}{place[1:]}"
            state, tech, quote, raw = pick_for(picks, place, listed, r["text"])
            fault = pick_fault(state, f"the {place}", len(listed), quote, raw, "report")
            if fault:
                rows.append(measure(rule, title, fault[0], fault[1], r["id"]))
                continue
            if state == "none":
                rows.append(measure(rule, title, "none stated",
                                    f"{r['id']}, from the {r['source']}, describes none of the {len(listed)} "
                                    "techniques of the company's list, by the answer given.", r["id"]))
                continue
            what = f'{r["id"]}, from the {r["source"]}: {tech["id"]}, {tech["name"][0].lower()}{tech["name"][1:]}'
            inside = profiles_of(tech["id"])
            if not inside:
                rows.append(measure(rule, title, "not relevant",
                                    f'{what}. The report reads: "{quote}". The technique is in none of the company\'s '
                                    "threat profiles.", r["id"], picked=tech["id"], quote=quote))
                continue
            where = " and ".join(f"{p['id']} {p['name']} ({priority} priority)" for p, priority in inside)
            rows.append(measure(rule, title, "relevant",
                                f'{what}. The report reads: "{quote}". The technique is in the threat profile '
                                f"{where}. {rules_of(tech['id'])}", r["id"], picked=tech["id"], quote=quote))
            best = min(inside, key=lambda x: ORDER.get(x[1], 9))
            points.append((ORDER.get(best[1], 9), n, f"{tech['id']} {tech['name']}, {best[1]} priority in "
                                                     f"{best[0]['id']} {best[0]['name']}, from {r['id']}"))
        if any(m["standing"] in FAULTS for m in rows):
            rows.append(measure("SE-TB-4", "Points for the briefing", "not worked out",
                                "The points are not complete, because a pick above is not settled.", b["id"]))
        elif points:
            points.sort()
            rows.append(measure("SE-TB-4", "Points for the briefing", "points",
                                f"{plural(len(points), 'point')} for the company: " +
                                " ".join(f"({i}) {p[2]}." for i, p in enumerate(points, 1)),
                                ", ".join(r["id"] for r in b["reports"]), points=[p[2] for p in points]))
        else:
            rows.append(measure("SE-TB-4", "Points for the briefing", "none",
                                "No report of the week describes a technique of the company's threat profiles.",
                                b["id"], points=[]))
        facts = [("week ending", long_date(b["week_ending"])),
                 ("reports", ", ".join(r["id"] for r in b["reports"])),
                 ("analyst", named(d(), b["analyst_id"])), ("status", b["status"])]
        return {**received_only(b, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system issues no briefing and changes no rule: the threat intelligence analyst "
                          "decides.")}

    @reg(app, "get", "/briefings/rules", "get_briefing_rules", "Get the briefing rules",
         "Read the briefing rules SE-TB-1 to SE-TB-4, each with its id, title and words. It briefs on no report.")
    def get_briefing_rules():
        return listing(list(d().get("mo_briefing_rules", {}).values()),
                       sentence="The briefing rules are SE-TB-1 to SE-TB-4. A report is relevant when the technique "
                                "it describes is in one of the company's threat profiles.")

    bid_p = Path(..., description="The briefing's id, for example SEBF-9801.")

    @reg(app, "get", "/briefings/{briefing_id}/question", "get_briefing_question",
         "Get the question of one briefing",
         "Read one weekly briefing, in one call, with its question. First the briefing as held: the day its week ends, "
         "the analyst and its three stored reports, each with its id, source, the day it was received and its text. "
         "Then, under added_by_the_company: the day of the review and the question: three items (first report, second "
         "report, third report), each with what is asked, the report's text in it, and the company's list of "
         "techniques by id as a closed list of choices. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_briefing_question(briefing_id: str = bid_p):
        b = briefing_or_404(briefing_id)
        return {**received_only(b, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(b)}}

    @reg(app, "get", "/briefings/{briefing_id}/review", "get_briefing_review",
         "Get one briefing with an answer measured",
         "Read one weekly briefing whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "first report", "choice": "SETQ-102", "quote": "words of the report"}, '
         '{"item": "second report", "choice": "none", "quote": ""}, {"item": "third report", "choice": "SETQ-117", '
         '"quote": "..."}]}; "none" says the report describes no technique of the list. First the briefing as held. '
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (week ending, "
         "reports, analyst, status); and measures, one for each rule SE-TB-1 to SE-TB-4 in order (first report, "
         "second report, third report, points for the briefing), each with a standing in the words of the marks (not "
         "a choice, check the words, points, relevant, not worked out, not relevant, none stated, none), a sentence, "
         "a source and the facts. The read changes nothing. An answer that is not one JSON object with a list of "
         "picks answers 422; an id the system does not hold answers 404 with the id written out.")
    def get_briefing_review(briefing_id: str = bid_p,
                            answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                 '[{"item": "first report", "choice": "SETQ-102", '
                                                                 '"quote": "attachments that carry a macro"}]}.')):
        return whole(briefing_or_404(briefing_id), answer)

    draft_operations(app, st, path="/briefings/{briefing_id}/drafts", id_name="briefing_id",
                     id_example="SEBF-9801", record_or_404=briefing_or_404, field="briefing_drafts",
                     label="threat_briefings", what="threat briefing",
                     list_op="list_threat_briefings", save_op="save_threat_briefing",
                     for_whom="threat intelligence analyst", marks=MARKS, proposals=PROPOSALS,
                     item_words="a briefing rule", model_name="ThreatBriefing",
                     unchanged="The briefing's reports are unchanged; no briefing is issued and no rule is changed.")
