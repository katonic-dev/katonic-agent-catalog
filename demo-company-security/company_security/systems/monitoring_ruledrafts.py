"""Security monitoring, the rule draft part: the rule draft rules SE-DD-1 to SE-DD-5, the log schema and the rule
requests.

Two reads serve Detection Rule Draft. The question gives one rule request with the passage of the threat report as
text, and two closed lists a model picks from: the company's techniques, and the fields of the log schema. The review
takes the model's answer, measures each pick against its list and the passage's words, drafts a rule on the field's log
source with two test cases, and names the rules already tagged with the technique. Nothing here deploys a rule or
changes one.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, measure, pick_fault, pick_for, picks_of, plain, received_only, worked

MARKS = ("not a choice", "check the words", "not worked out", "rule exists", "stated", "drafted", "no rule")
PROPOSALS = (
    "for the detection engineer, a pick is missing or not on its list: write the rule by hand",
    "for the detection engineer, check the words a pick rests on against the passage, then review the draft",
    "for the detection engineer, compare the draft with the existing rules before deciding on it",
    "for the detection engineer, review the draft rule and its test cases, and decide whether to deploy it")
DRAFTS = {"rule_drafts": "detection_rule_drafts"}
FAULTS = ("not a choice", "check the words")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def request_or_404(ident: str) -> dict:
        rid = ident.strip().upper()
        r = d().get("mo_rule_requests", {}).get(rid)
        if r is None:
            raise not_found("rule request", rid, "Security monitoring holds no rule request with that id. Nothing "
                                                 "else was looked up and nothing was saved.")
        return r

    def techniques() -> list:
        return sorted(d().get("mo_techniques", {}).values(), key=lambda t: t["id"])

    def fields() -> list:
        out = []
        for key in sorted(d().get("mo_log_schema", {}), key=lambda s: int(s.split("-")[1])):
            sid = d()["mo_log_schema"][key]["log_source_id"]
            source = d()["mo_log_sources"][sid]
            for f in d()["mo_log_schema"][key]["fields"]:
                out.append({"choice": f"{sid} {f['name']}", "source": source, "name": f["name"], "holds": f["holds"]})
        return out

    def question_of(r: dict) -> dict:
        said = f'The passage reads: "{r["passage"]}"'
        return {"rule_request": r["id"], "items": [
            {"item": "technique",
             "ask": f"Which technique does the passage describe? {said} Pick the one technique.",
             "choices": [{"choice": t["id"], "means": t["name"]} for t in techniques()]},
            {"item": "field",
             "ask": f"In which field of the log schema would the behaviour be seen? {said} Pick the one field, and "
                    "as its quote give the value the passage names for that field, word for word.",
             "choices": [{"choice": f["choice"], "means": f"{f['source']['name']}: {f['holds']}."}
                         for f in fields()]}]}

    def whole(r: dict, answer: str) -> dict:
        picks, said, rows = picks_of(answer), r["passage"], []
        # SE-DD-1, the technique
        listed = {plain(t["id"]): t for t in techniques()}
        state, tech, quote, raw = pick_for(picks, "technique", listed, said)
        fault = pick_fault("off" if state == "none" else state, "technique", len(listed), quote, raw, "passage")
        if fault:
            rows.append(measure("SE-DD-1", "Technique", fault[0], fault[1], r["id"]))
        else:
            rows.append(measure("SE-DD-1", "Technique", "stated",
                                f'{tech["id"]}, {tech["name"][0].lower()}{tech["name"][1:]}. The passage reads: '
                                f'"{quote}".', tech["id"], picked=tech["id"], quote=quote))
        tech_ok = rows[-1]["standing"] == "stated"
        # SE-DD-2, the log field
        known = {plain(f["choice"]): f for f in fields()}
        state, field, value, raw = pick_for(picks, "field", known, said, longest=80)
        fault = pick_fault("off" if state == "none" else state, "field", len(known), value, raw, "passage")
        if fault:
            rows.append(measure("SE-DD-2", "Log field", fault[0], fault[1], r["id"]))
        else:
            rows.append(measure("SE-DD-2", "Log field", "stated",
                                f'The field {field["name"]} of {field["source"]["id"]} {field["source"]["name"]}, '
                                f'which holds {field["holds"]}. The value the passage gives: "{value}".',
                                field["source"]["id"], picked=field["choice"], value=value))
        field_ok = rows[-1]["standing"] == "stated"
        # SE-DD-3 and SE-DD-4, the draft rule and its test cases
        if tech_ok and field_ok:
            src = field["source"]
            rows.append(measure("SE-DD-3", "Draft rule", "drafted",
                                f'Name: {tech["name"]}, seen in {field["name"]}. Log source: {src["id"]} '
                                f'{src["name"]}. Matches an event where {field["name"]} contains "{value}". Tagged '
                                f'{tech["id"]}. The rule is a draft and is switched on nowhere.', src["id"],
                                technique=tech["id"], log_source=src["id"], field=field["name"], contains=value))
            rows.append(measure("SE-DD-4", "Test cases", "drafted",
                                f'(1) Must match: an event of {src["id"]} with {field["name"]} set to "{value}". '
                                f'(2) Must not match: an event of {src["id"]} with {field["name"]} set to a value '
                                f'that does not hold "{value}".', src["id"]))
        else:
            rows.append(measure("SE-DD-3", "Draft rule", "not worked out",
                                "No rule is drafted, because a pick above is not settled.", r["id"]))
            rows.append(measure("SE-DD-4", "Test cases", "not worked out",
                                "No test case is drafted, because no rule is drafted.", r["id"]))
        # SE-DD-5, the existing rules
        if not tech_ok:
            rows.append(measure("SE-DD-5", "Existing rules", "not worked out",
                                "The existing rules are not looked up, because the technique is not settled.",
                                r["id"]))
        else:
            tagged = sorted((x for x in d()["mo_detections"].values() if x["technique_id"] == tech["id"]),
                            key=lambda x: int(x["id"].split("-")[1]))
            if tagged:
                shown = "; ".join(f"{x['id']} {x['name']}, on {x['log_source_id']}, switched "
                                  f"{'on' if x['switched_on'] else 'off'}" for x in tagged)
                rows.append(measure("SE-DD-5", "Existing rules", "rule exists",
                                    f"Already tagged {tech['id']}: {shown}.", ", ".join(x["id"] for x in tagged),
                                    rules=[x["id"] for x in tagged]))
            else:
                rows.append(measure("SE-DD-5", "Existing rules", "no rule",
                                    f"No detection rule is tagged {tech['id']}.", tech["id"], rules=[]))
        facts = [("asked", long_time(r["asked_at"])), ("asked by", named(d(), r["asked_by_id"])),
                 ("engineer", named(d(), r["engineer_id"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(today()), facts, rows,
            decision_note="The system deploys no rule and changes none: the detection engineer decides.")}

    @reg(app, "get", "/rule-requests/rules", "get_rule_draft_rules", "Get the rule draft rules",
         "Read the rule draft rules SE-DD-1 to SE-DD-5, each with its id, title and words, with the log schema: the "
         "fields of each log source. It drafts no rule.")
    def get_rule_draft_rules():
        return listing(list(d().get("mo_rule_draft_rules", {}).values()),
                       log_schema=[{"field": f["choice"], "log_source": f["source"]["name"], "holds": f["holds"]}
                                   for f in fields()],
                       sentence="The rule draft rules are SE-DD-1 to SE-DD-5. A draft rule matches where one field "
                                "of one log source contains one value.")

    rid_p = Path(..., description="The rule request's id, for example SEDQ-9901.")

    @reg(app, "get", "/rule-requests/{request_id}/question", "get_rule_request_question",
         "Get the question of one rule request",
         "Read one rule request, in one call, with its question. First the request as held: who asked, the engineer "
         "and the passage of the threat report as text. Then, under added_by_the_company: the day of the review and "
         "the question: two items (technique, field), each with what is asked and a closed list of choices: the "
         "company's techniques by id, and the fields of the log schema, each written as its log source's id and the "
         "field's name. The read changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_rule_request_question(request_id: str = rid_p):
        r = request_or_404(request_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(today()), "question": question_of(r)}}

    @reg(app, "get", "/rule-requests/{request_id}/review", "get_rule_request_review",
         "Get one rule request with an answer measured",
         "Read one rule request whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "technique", "choice": "SETQ-109", "quote": "words of the passage"}, {"item": '
         '"field", "choice": "SELS-1 task_name", "quote": "the value the passage names"}]}. First the request as '
         "held. Then, under added_by_the_company: the day of the review; the facts the reply opens with (asked, asked "
         "by, engineer, status); and measures, one for each rule SE-DD-1 to SE-DD-5 in order (technique, log field, "
         "draft rule, test cases, existing rules), each with a standing in the words of the marks (not a choice, "
         "check the words, not worked out, rule exists, stated, drafted, no rule), a sentence, a source and the "
         "facts. The read changes nothing. An answer that is not one JSON object with a list of picks answers 422; "
         "an id the system does not hold answers 404 with the id written out.")
    def get_rule_request_review(request_id: str = rid_p,
                                answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                     '[{"item": "field", "choice": "SELS-1 '
                                                                     'task_name", "quote": "SysHealthCheck"}]}.')):
        return whole(request_or_404(request_id), answer)

    draft_operations(app, st, path="/rule-requests/{request_id}/drafts", id_name="request_id",
                     id_example="SEDQ-9901", record_or_404=request_or_404, field="rule_drafts",
                     label="detection_rule_drafts", what="detection rule draft",
                     list_op="list_detection_rule_drafts", save_op="save_detection_rule_draft",
                     for_whom="detection engineer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a rule draft rule", model_name="DetectionRuleDraft",
                     unchanged="The rule request and the detection rules are unchanged; no rule is deployed.")
