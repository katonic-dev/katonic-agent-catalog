"""Internal audit, the closure part: the closure rules RX-FC-1 to RX-FC-4 and the closure requests. One read gives the
whole pack: one line for each part of the agreed action, with the evidence set against it and its date, evidence dated
before the action was agreed, or that no evidence is set against it. Nothing here confirms implementation or closes a
finding.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("no evidence", "dated before agreement", "evidenced")
PROPOSALS = ("for the action owner, a part of the agreed action has no evidence: submit it before the finding is closed",
             "for the auditor, evidence is dated before the action was agreed: decide whether it shows the action done",
             "for the auditor, every part has evidence set against it: confirm implementation and decide on closure")
DRAFTS = {"pack_drafts": "closure_evidence_packs"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("au_closure_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("closure request", ident.strip().upper(),
                            "The internal audit system holds no closure request with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def one(r: dict, part: dict) -> dict:
        items = [e for e in r["evidence"] if part["label"] in e["parts"]]
        head = f"{part['label']}, {part['words']}."
        if not items:
            return measure(part["label"], part["words"], "no evidence",
                           f"{head} No evidence is set against it (RX-FC-3).", r["id"])
        said = "; ".join(f"{e['label']}, {e['title']}, dated {long_date(e['dated'])}" for e in items)
        early = [e for e in items if e["dated"] < r["agreed_on"]]
        later = [e for e in items if e["dated"] >= r["agreed_on"]]
        if early and not later:
            return measure(part["label"], part["words"], "dated before agreement",
                           f"{head} Evidence: {said}. {', '.join(e['label'] for e in early)} is dated before the action "
                           f"was agreed on {long_date(r['agreed_on'])}, so it does not show the action done (RX-FC-2).",
                           r["id"])
        return measure(part["label"], part["words"], "evidenced", f"{head} Evidence: {said} (RX-FC-1).", r["id"],
                       evidence=[e["label"] for e in items])

    def whole(r: dict) -> dict:
        f = d()["au_findings"][r["finding_id"]]
        measures = [one(r, p) for p in r["parts"]]
        facts = [("finding", f"{f['id']} {f['title']}"), ("action owner", named(d(), r["action_owner_id"])),
                 ("action agreed on", long_date(r["agreed_on"])), ("parts of the action", str(len(r["parts"]))),
                 ("evidence submitted", str(len(r["evidence"]))), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system confirms no implementation and closes no finding: the auditor decides.")}

    @reg(app, "get", "/closure/rules", "get_closure_rules", "Get the finding closure rules",
         "Read the finding closure rules RX-FC-1 to RX-FC-4, each with its id, title and words: each part evidenced, "
         "evidence after the agreement, parts with no evidence, and that the auditor closes. It closes no finding.")
    def get_closure_rules():
        return listing(list(d().get("au_closure_rules", {}).values()),
                       sentence="The finding closure rules are RX-FC-1 to RX-FC-4.")

    rid_p = Path(..., description="The closure request's id, for example RXFC-9501.")

    @reg(app, "get", "/closure-requests/{closure_request_id}/review", "get_closure_request_review",
         "Get one closure request with every part of the agreed action measured",
         "Read one closure request whole, in one call, with every part of the agreed action measured. First the request "
         "as submitted: the finding, the action owner, the day the action was agreed, the parts of the action and the "
         "evidence, each item with its label, title, date and the parts it is set against. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (finding, action owner, action "
         "agreed on, parts of the action, evidence submitted, status); and measures, one for each part, each with a "
         "standing in the words of the marks (no evidence, dated before agreement, evidenced), a sentence with the "
         "evidence set against it, and a source. The read closes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_closure_request_review(closure_request_id: str = rid_p):
        return whole(request_or_404(closure_request_id))

    draft_operations(app, st, path="/closure-requests/{closure_request_id}/packs", id_name="closure_request_id",
                     id_example="RXFC-9501", record_or_404=request_or_404, field="pack_drafts",
                     label="closure_evidence_packs", what="closure evidence pack", list_op="list_closure_evidence_packs",
                     save_op="save_closure_evidence_pack", for_whom="auditor", marks=MARKS, proposals=PROPOSALS,
                     item_words="a part of the agreed action", model_name="ClosureEvidencePack",
                     unchanged="The finding, the action and the evidence are unchanged; no finding is closed.")
