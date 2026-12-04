"""Compliance, the policies part: the company's compliance policies, the policy update rules RX-PU-1 to RX-PU-5 and the
policy update requests.

Two reads serve Compliance Policy Update Draft. The question gives a request's impact note lines (N1 onwards), the
clauses of the policy being updated and of the policy beside it (C1 onwards) and the sections of the rule text (R1
onwards), and asks for the line that states the change, the clause it touches and the section that sets it. The review
takes the model's answer and measures each pick: one of the passages or not, and its words in it or not. It checks that
each pick is the kind of passage the step needs, and that the clause is in the policy being updated. Nothing here
approves or publishes a policy.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none found", "new clause", "check the source",
         "other policy")
PROPOSALS = ("for the policy owner, a pick is missing or not one of the passages: mark up the policy by hand",
             "for the policy owner, check the words a pick rests on, then the mark-up",
             "for the policy owner, a pick is not the kind of passage the step needs: tie that step by hand",
             "for the policy owner, the clause picked is in another policy: send the change to that policy's owner",
             "for the policy owner, the note or the rule text gives no passage for a step: ask legal before the mark-up",
             "for the policy owner, no clause of the policy covers the change: write a new clause, then send the draft "
             "for approval",
             "for the policy owner, the change is tied to a clause and the rule text: read the mark-up and send it for "
             "approval")
DRAFTS = {"update_drafts": "policy_update_drafts"}
KINDS = {"note": "a line of legal's impact note", "clause": "a clause of a policy", "rule": "a section of the rule text"}
ITEMS = {"change": ("RX-PU-1", "Change", "Which line of the impact note states the change?", "note",
                    "none found", "The answer says no line of the note states the change: legal is asked first."),
         "clause": ("RX-PU-2", "Clause", "Which clause of the policy does the change touch?", "clause",
                    "new clause", "The answer says no clause of the policy covers the change: a new clause is needed "
                                  "(RX-PU-2)."),
         "rule": ("RX-PU-3", "Rule text", "Which section of the rule text sets the change?", "rule",
                  "none found", "The answer says no section of the rule text sets the change: legal is asked first.")}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("cp_policy_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("policy update request", ident.strip().upper(),
                            "The compliance system holds no policy update request with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def passages(r: dict) -> list:
        out = [{"label": n["label"], "text": n["text"], "kind": "note", "where": "a line of legal's impact note"}
               for n in r["impact_note"]]
        i = 0
        for pid in (r["policy_id"], r["beside_policy_id"]):
            p = d()["cp_policies"][pid]
            for c in p["clauses"]:
                i += 1
                out.append({"label": f"C{i}", "text": c["text"], "kind": "clause", "policy": pid,
                            "where": f"clause {c['number']} of {pid} {p['title']}"})
        out += [{"label": s["label"], "text": s["text"], "kind": "rule",
                 "where": f"section {s['section']} of {r['reference']}"} for s in r["rule_text"]]
        return out

    def question_of(r: dict) -> dict:
        p = d()["cp_policies"][r["policy_id"]]
        listed = choices(passages(r))
        return {"request": r["id"], "policy": f"{p['id']} {p['title']}, version {p['version']}",
                "rule_change": f"{r['reference']} {r['rule_title']}",
                "items": [{"item": i, "ask": f"{ask} Where no passage does, answer none.", "choices": listed}
                          for i, (_, _, ask, _, _, _) in ITEMS.items()]}

    def judge_for(r: dict, kind: str):
        def check(p: dict):
            if p["kind"] != kind:
                return ("check the source", f"{p['label']} is {p['where']}, not {KINDS[kind]}.")
            if kind == "clause" and p["policy"] != r["policy_id"]:
                return ("other policy", f"{p['label']} is {p['where']}; this request updates {r['policy_id']}, so the "
                                        "change goes to that policy's owner (RX-PU-4).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="proposed", none_mark=none_mark,
                             none_sentence=none_sentence, judge=judge_for(r, kind))
                for item, (rule, title, _, kind, none_mark, none_sentence) in ITEMS.items()]
        p = d()["cp_policies"][r["policy_id"]]
        facts = [("request", r["id"]), ("policy", f"{p['id']} {p['title']}, version {p['version']}"),
                 ("policy owner", named(d(), p["owner_id"])),
                 ("rule change", f"{r['reference']} {r['rule_title']}, from the {r['regulator']}"),
                 ("in force on", long_date(r["in_force_on"])), ("asked on", long_date(r["asked_on"])),
                 ("approval and publishing (RX-PU-5)", "by the policy owner and the compliance committee"),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system approves and publishes nothing: the policy owner and the compliance committee "
                          "decide.")}

    @reg(app, "get", "/policy-updates/rules", "get_policy_update_rules", "Get the policy update rules",
         "Read the policy update rules RX-PU-1 to RX-PU-5, each with its id, title and words: the change, the clause, the "
         "rule text, the same policy, and that the policy owner and the committee approve. It approves nothing.")
    def get_policy_update_rules():
        return listing(list(d().get("cp_policy_rules", {}).values()),
                       sentence="The policy update rules are RX-PU-1 to RX-PU-5.")

    @reg(app, "get", "/policies", "list_policies", "List the compliance policies",
         "List the company's compliance policies: id, title, version, owner_id, approved_on and the clauses, each with "
         "its number and words. No filter. It reads only.")
    def list_policies():
        items = list(d().get("cp_policies", {}).values())
        return listing(items, sentence=f"The compliance system holds {len(items)} compliance policies.")

    rid_p = Path(..., description="The policy update request's id, for example RXPD-9301.")

    @reg(app, "get", "/policy-updates/{policy_request_id}/question", "get_policy_update_question",
         "Get the question of one policy update request",
         "Read one policy update request, in one call, with its question. First the request as asked: the policy, the "
         "policy beside it, the rule change and its regulator, the day in force, the impact note and the rule text. "
         "Then, under added_by_the_company: the day of the review and the question: the request's id, the policy and "
         "the rule change, and three items (change, clause, rule), each with what is asked and the closed list of "
         "passages: the impact note lines N1 onwards, the clauses of both policies C1 onwards and the rule text "
         "sections R1 onwards, each with its words. The read changes nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_policy_update_question(policy_request_id: str = rid_p):
        r = request_or_404(policy_request_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/policy-updates/{policy_request_id}/review", "get_policy_update_review",
         "Get one policy update request with an answer measured",
         "Read one policy update request whole, in one call, with an answer to its question measured. The answer is one "
         'JSON object, {"picks": [{"item": "clause", "choice": "C1", "quote": "words of that passage"}, ...]}, one pick '
         'for each of change, clause and rule; "none" as the choice says no passage does. First the request as asked. '
         "Then, under added_by_the_company: the day of the review; the facts the reply opens with (request, policy and "
         "version, policy owner, rule change and regulator, in force on, asked on, approval and publishing, status); "
         "and measures, one for each rule RX-PU-1 to RX-PU-3 in order, each with a standing in the words of the marks "
         "(proposed, check the words, not a choice, none found, new clause, check the source, other policy), a "
         "sentence and a source. The kind of each passage and the policy of each clause are checked by the system. The "
         "read changes nothing and approves nothing. An answer that is not one JSON object with a list of picks "
         "answers 422. An id the system does not hold answers 404 with the id written out.")
    def get_policy_update_review(policy_request_id: str = rid_p,
                                 answer: str = Query(..., description='The answer as JSON text, for example {"picks": '
                                                                      '[{"item": "change", "choice": "N1", "quote": '
                                                                      '"lowers the value"}]}.')):
        return whole(request_or_404(policy_request_id), answer)

    draft_operations(app, st, path="/policy-updates/{policy_request_id}/drafts", id_name="policy_request_id",
                     id_example="RXPD-9301", record_or_404=request_or_404, field="update_drafts",
                     label="policy_update_drafts", what="policy update draft", list_op="list_policy_update_drafts",
                     save_op="save_policy_update_draft", for_whom="policy owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a step of the mark-up", model_name="PolicyUpdateDraft",
                     unchanged="The policy is unchanged; nothing is approved or published.")
