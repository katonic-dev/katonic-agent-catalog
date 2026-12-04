"""Privacy, the AI part: the classification rules RX-AC-1 to RX-AC-5, the AI system inventory, the use-case questions
and answers, the criteria of the simulated Meridia Artificial Intelligence Act, the controls of the company's AI
management standard with their evidence, and the classification requests. One read gives the whole preparation: one
line for each use-case question, with the answer and the criteria of the Act it touches; and as facts the controls
evidenced. Nothing here proposes or sets a class.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("prohibited practice", "not answered", "high-risk area", "transparency duty", "touches none")
PROPOSALS = ("for the AI governance committee, an answer touches a prohibited practice of the Act: classify the system "
             "before any use",
             "for the system owner, a use-case question has no answer: answer it before the committee classifies",
             "for the AI governance committee, an answer touches a high-risk area of the Act: classify the system",
             "for the AI governance committee, an answer touches a transparency duty of the Act: classify the system",
             "for the AI governance committee, no answer touches a criterion of the Act: classify the system")
DRAFTS = {"preparation_drafts": "ai_classification_preparations"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("pv_classification_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("classification request", ident.strip().upper(),
                            "The privacy and AI governance system holds no classification request with that id. Nothing "
                            "else was looked up and nothing was saved.")
        return r

    def one(ans: dict) -> dict:
        q = d()["pv_ai_questions"][ans["question_id"]]
        crit = [c for c in d()["pv_ai_criteria"].values() if c["question_id"] == q["id"]]
        cw = "; ".join(f"{c['id']} {c['words']}, a {c['kind']}" for c in crit)
        if ans["answer"] is None:
            return measure(q["id"], q["words"], "not answered",
                           f"{q['words']} Not answered, so this cannot be set aside: {cw} (RX-AC-3).", q["id"])
        if ans["answer"] == "yes":
            kind = crit[0]["kind"]
            rule = " (RX-AC-2)" if kind == "prohibited practice" else " (RX-AC-1)"
            return measure(q["id"], q["words"], kind, f"{q['words']} Answered yes, which touches {cw}{rule}.", q["id"],
                           criteria=[c["id"] for c in crit])
        return measure(q["id"], q["words"], "touches none", f"{q['words']} Answered no.", q["id"])

    def whole(r: dict) -> dict:
        ai = d()["pv_ai_systems"][r["ai_system_id"]]
        measures = [one(a) for a in ai["answers"]]
        ev = sorted((e for e in d()["pv_ai_evidence"].values() if e["ai_system_id"] == ai["id"]),
                    key=lambda e: e["control_id"])
        have = {e["control_id"] for e in ev}
        without = [c for c in sorted(d()["pv_ai_controls"]) if c not in have]
        host = d()["pv_systems"].get(ai["system_id"] or "")
        touched = [x["item"] for x in measures if x["standing"] not in ("touches none", "not answered")]
        facts = [("AI system", f"{ai['id']} {ai['name']}, version {ai['version']}"),
                 ("owner", named(d(), ai["owner_id"])), ("runs in", f"{host['id']} {host['name']}" if host else "a "
                                                                                                         "system of its own"),
                 ("questions touching a criterion", join(touched) if touched else "none"),
                 ("controls evidenced (RX-AC-4)", "; ".join(f"{e['control_id']} {e['document']}, dated "
                                                            f"{long_date(e['dated'])}" for e in ev) if ev else "none"),
                 ("controls with no evidence", join(without) if without else "none"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system proposes no class: the AI governance committee classifies.")}

    @reg(app, "get", "/ai/rules", "get_classification_rules", "Get the AI classification rules",
         "Read the classification rules RX-AC-1 to RX-AC-5, each with its id, title and words: each answer, prohibited "
         "practices, unanswered questions, controls evidenced, and that no class is proposed. It classifies nothing.")
    def get_classification_rules():
        return listing(list(d().get("pv_ai_rules", {}).values()), sentence="The classification rules are RX-AC-1 to RX-AC-5.")

    @reg(app, "get", "/ai/systems", "list_ai_systems", "List the AI system inventory",
         "List the AI system inventory: id, name, owner_id, the system it runs in, version and the use-case answers. No "
         "filter. It reads only.")
    def list_ai_systems():
        items = list(d().get("pv_ai_systems", {}).values())
        return listing(items, sentence=f"The inventory holds {plural(len(items), 'AI system')}.")

    @reg(app, "get", "/ai/criteria", "list_ai_criteria", "List the criteria of the Act",
         "List the criteria of the simulated Meridia Artificial Intelligence Act: id, kind (prohibited practice, "
         "high-risk area or transparency duty), words and the use-case question that touches it. No filter. It reads "
         "only.")
    def list_ai_criteria():
        items = list(d().get("pv_ai_criteria", {}).values())
        return listing(items, sentence=f"The system holds {plural(len(items), 'criterion', 'criteria')} of the Act.")

    rid_p = Path(..., description="The classification request's id, for example RXCQ-9301.")

    @reg(app, "get", "/classification-requests/{classification_request_id}/review", "get_classification_request_review",
         "Get one classification request with every use-case answer measured",
         "Read one classification request whole, in one call, with every use-case answer of the AI system measured "
         "against the criteria of the simulated Meridia Artificial Intelligence Act. First the request as asked: the AI "
         "system. Then, under added_by_the_company: the day of the review; the facts the reply opens with (AI system, "
         "owner, runs in, questions touching a criterion, the controls of the AI management standard evidenced with "
         "their documents, controls with no evidence, status); and measures, one for each use-case question, each with "
         "a standing in the words of the marks (prohibited practice, not answered, high-risk area, transparency duty, "
         "touches none), a sentence with the answer and the criteria it touches, and a source. The read proposes no "
         "class. An id the system does not hold answers 404 with the id written out.")
    def get_classification_request_review(classification_request_id: str = rid_p):
        return whole(request_or_404(classification_request_id))

    draft_operations(app, st, path="/classification-requests/{classification_request_id}/drafts",
                     id_name="classification_request_id", id_example="RXCQ-9301", record_or_404=request_or_404,
                     field="preparation_drafts", label="ai_classification_preparations",
                     what="AI classification preparation", list_op="list_ai_classification_preparations",
                     save_op="save_ai_classification_preparation", for_whom="AI governance committee", marks=MARKS,
                     proposals=PROPOSALS, item_words="a use-case question", model_name="AiClassificationPreparation",
                     unchanged="The AI system, its answers and the evidence are unchanged; no class is set.")
