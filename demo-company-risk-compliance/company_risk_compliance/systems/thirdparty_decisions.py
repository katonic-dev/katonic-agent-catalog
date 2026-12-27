"""Third-party risk, the decisions part: the changes a member of staff makes in this system, and the rules of who
decides. The helper of every change is decisions.py.

decide_intake_request takes a third party on, with its service, or refuses the request. rate_third_party rates a third
party on its due diligence file and dates its assessment. Nothing here writes to a requester or a third party.
"""

import re
from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, reg
from ..seed_common import usd
from ..seed_register import named
from ..seed_thirdparty_decisions import SET
from . import decisions as D
from .shared import join, received_only

NOT_DECIDED, NOT_RATED = "Nothing was changed.", "Nothing was rated."
FIRST_PARTY, FIRST_SERVICE, FIRST_ASSESSMENT = 7, 7, 7  # an id the starting data holds is passed over
TIER_RULE = "RX-AU-43"
UNREAD = ("not a choice", "check the words")  # the standings of a pick that reads nothing in the file


class IntakeDecision(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("refuse",)
    draft_version: D.Version = Field(..., description="The version number of the saved intake pre-screen the decision rests on.")
    decision: Literal["accept", "refuse"] = Field(..., description="accept, to take the third party on, or refuse.")
    tier: Literal["tier 1", "tier 2", "tier 3"] | None = Field(None, description=(
        "The tier the third party is accepted at, tier 1 the strictest. Needed to accept, and left out to refuse."))
    reason: D.Reason = Field("", description=(
        f"Why, in at least {D.FEWEST_CHARACTERS} characters. Needed to refuse, and to accept a possible duplicate."))
    note: D.Note = ""

    @model_validator(mode="after")
    def _tier_given(self):
        if self.decision == "accept" and self.tier is None:
            raise ValueError(f"tier: to accept needs a tier. {D.CLOSING}")
        if self.decision == "refuse" and self.tier is not None:
            raise ValueError(f"tier: a request that is refused has no tier. {D.CLOSING}")
        return self


class PartyRating(D.StaffBody):
    draft_version: D.Version = Field(..., description="The version number of the saved due diligence summary the rating rests on.")
    picks: D.Picks
    rating: Literal["satisfactory", "satisfactory with actions", "not satisfactory"] = Field(..., description=(
        "satisfactory, where every point of the file is cited; satisfactory with actions; or not satisfactory."))
    reason: D.Reason = Field("", description=(
        f"Why, in at least {D.FEWEST_CHARACTERS} characters, with the actions asked for. Needed for every rating but satisfactory."))
    note: D.Note = ""

    @model_validator(mode="after")
    def _reason_of_the_rating(self):
        if self.rating != "satisfactory" and not self.reason:
            raise ValueError(f"reason: to rate {self.rating} needs a reason. {D.CLOSING}")
        return self


def says_no(answer) -> bool:
    """Whether an answer of the intake form opens with the word no: "no; the paper diary is kept"."""
    return bool(re.match(r"\s*no\b", str(answer), re.I))


def rests_on_the_picks(draft: dict, measures: list, labels: list, closing: str) -> None:
    """409 when a row of the draft names another document than the one picked for it. Two documents may have the same
    standing, so the marks alone would let a draft carry a rating on a file read in another way."""
    for m in measures:
        picked = m["facts"].get("passage")
        if not picked:  # a pick of none names no document
            continue
        for row in draft["rows"]:
            if D.starts_with(row["item"], m["item"]):
                text = f"{row['what_the_records_show']} {row['source']}"
                if [x for x in labels if re.search(rf"\b{re.escape(x)}\b", text, re.I)] != [picked]:
                    raise conflict(f"Version {draft['version']} does not rest on the picks sent: its row on {m['item']} does "
                                   f"not stand on {picked} alone, which the picks give. {closing}")


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "thirdparty", SET)

    # -------------------------------------------------------------- a request for a new third party

    def tier_allowed(d: dict, r: dict, tier: str) -> None:
        """409 when RX-AU-43 does not allow the tier on the request's own answers."""
        a, line = r["answers"], d[SET][TIER_RULE]["limit"]["usd"]
        if tier != "tier 1" and not says_no(a["critical_operation"]):
            raise conflict(f'{r["id"]} answers "{a["critical_operation"]}" to whether the company\'s operations would stop if '
                           f"the service stopped, and such a third party is accepted at tier 1 ({TIER_RULE}, RX-TI-3). "
                           f"{NOT_DECIDED}")
        if tier == "tier 3":
            why = ["it holds or sees personal data (RX-TI-1)"] if not says_no(a["personal_data"]) else []
            why += ["it has access to a system of the company (RX-TI-2)"] if not says_no(a["system_access"]) else []
            why += [f"it is expected to cost {usd(a['annual_spend_usd'])} a year, at or above USD {line:,} (RX-TI-4)"] \
                if a["annual_spend_usd"] >= line else []
            if why:
                raise conflict(f"{r['vendor_name']} is never accepted at tier 3 ({TIER_RULE}): {join(why)}. {NOT_DECIDED}")

    @reg(app, "post", "/intake-requests/{intake_request_id}/decision", "decide_intake_request",
         "Take on a third party or refuse the request (change)",
         "Accept one request for a new third party at a tier, or refuse it, on a saved intake pre-screen. The third-party risk "
         "analyst accepts at tier 2 or tier 3 and refuses (RX-AU-41); the third-party risk manager accepts at tier 1 "
         "(RX-AU-42). Where the holder raised the request, their line manager decides in their place (RX-AU-1). A third "
         "party is accepted at tier 1 where the company's operations stop if its service stops, and never at tier 3 where it "
         "holds personal data, has access to a system of the company or costs USD 50,000 a year or more (RX-AU-43); a "
         "stricter tier than the rule asks for is allowed. An accepted request writes the third party in the register, owned "
         "by the requester, and its service, each with intake_request_id. The third party has no assessment yet, so the "
         "requester's reassessment due list shows it overdue. A refusal of the request writes its status and the decision "
         "alone. No contract is made and nobody is written to. A body that accepts with no tier, refuses with a tier, or "
         "refuses with no reason answers 422. "
         + D.refused_when("intake request", NOT_DECIDED, "the request is decided already",
                          "the person does not hold the decision, or raised the request",
                          "the draft version is not saved on the request",
                          "a mark of the draft differs from the records as they stand",
                          "a request with a question not answered is accepted (RX-TI-1 to RX-TI-6)",
                          "a possible duplicate is accepted with no reason (RX-TI-7, RX-TI-8)",
                          "the tier is one RX-AU-43 does not allow"))
    def decide_intake_request(body: IntakeDecision, intake_request_id: str = Path(
            ..., description="The intake request's id, for example RXN-2106.")):
        with st.lock:
            d, end = st.data, NOT_DECIDED
            r = D.record_or_404(d["tp_intake_requests"], "intake request", intake_request_id, end)
            D.person_or_404(d, body.decided_by, end)
            D.once(d, r, end)
            who = D.who_decides(d, "RX-AU-42" if body.tier == "tier 1" else "RX-AU-41", r, body.decided_by,
                                {r["requester_id"]: f"raised {r['id']}"}, end)
            draft = D.saved_draft(r, "prescreen_drafts", body.draft_version, "intake pre-screen", end)
            measures = D.measured(app, "get_intake_request_review", r["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            made = {"decided_by": body.decided_by, "held_as": who["as"], "draft_version": body.draft_version,
                    "reason": body.reason, "note": body.note}
            answer = {"applied": True, "kind": "change", "intake_request_id": r["id"]}
            if body.decision == "refuse":
                r["status"] = "refused"
                decision = D.decide(st, r, decision="refuse", rule_ids=who["rule_ids"], **made)
                return {**answer, "decision": decision, "intake_request": received_only(r, {"prescreen_drafts": "intake_prescreens"}),
                        "message": f"{r['id']} is refused in the simulated company, and {r['vendor_name']} is not taken on. "
                                   "The register of third parties and the services are unchanged, and nobody is written to. "
                                   "get_intake_request_review shows it."}
            for standing, needs in (("not answered", "A third party is taken on once every question is answered."),
                                    ("possible duplicate", "To accept a possible duplicate needs a reason.")):
                found = [f"{m['sentence']} ({m['item']})" for m in measures if m["standing"] == standing]
                if found and not (standing == "possible duplicate" and body.reason):
                    raise conflict(f"{' '.join(found)} {needs} {end}")
            tier_allowed(d, r, body.tier)
            party_id = st.next_free("third_party", FIRST_PARTY, d["tp_parties"], "RXV-{}".format)
            service_id = st.next_free("third_party_service", FIRST_SERVICE, d["tp_services"], "RXSV-{}".format)
            party = d["tp_parties"][party_id] = {
                "id": party_id, "name": r["vendor_name"], "tier": body.tier, "owner_id": r["requester_id"],
                "company_number": r["company_number"], "intake_request_id": r["id"]}
            service = d["tp_services"][service_id] = {
                "id": service_id, "third_party_id": party_id, "service": r["service"], "category": r["category"],
                "intake_request_id": r["id"]}
            r["status"] = "accepted"
            decision = D.decide(st, r, decision="accept", rule_ids=[*who["rule_ids"], TIER_RULE], tier=body.tier,
                                third_party_id=party_id, service_id=service_id, **made)
            return {**answer, "decision": decision, "intake_request": received_only(r, {"prescreen_drafts": "intake_prescreens"}),
                    "third_party": dict(party), "service": dict(service),
                    "message": f"{party_id} {party['name']} is in the register of third parties of the simulated company at "
                               f"{body.tier}, owned by {named(d, party['owner_id'])}, with the service {service_id}. It has never "
                               "been assessed. No contract is made and nobody is written to. get_third_party and "
                               "list_current_services show it, and the owner's list in get_reassessment_list_review."}

    # -------------------------------------------------------------- the rating of a third party

    @reg(app, "post", "/diligence/{file_id}/rating", "rate_third_party",
         "Rate a third party on its due diligence file (change)",
         "Record the rating of the third party of one due diligence file and date its assessment on the company date, so that "
         "its reassessment cycle starts again (RX-RD-1). The third-party risk analyst rates a third party of tier 2 or tier 3 "
         "(RX-AU-44), the third-party risk manager one of tier 1 (RX-AU-45). Where the holder is the relationship owner, their "
         "line manager rates it in their place (RX-AU-1). The rating rests on a saved due diligence summary: the picks it was "
         "made from are sent again and measured again, and each row is compared with what they give. The system measures that a "
         "document holds the words, its date and the company number, and not whether the words say the point: the person "
         "answers for that. A file is rated once. The tier, the file's documents and the contract are unchanged, and nobody is "
         "written to. A rating other than satisfactory with no reason answers 422. "
         + D.refused_when("due diligence file", NOT_RATED, "the file is rated already",
                          "the person does not hold the decision, or is the relationship owner",
                          "the draft version is not saved on the file",
                          "a mark of the draft differs from what the picks and the records show",
                          "a row of the draft names another document than the one picked",
                          "a pick is not one of the documents, or its words are not in the document picked",
                          "the entity in the file is not the one in the vendor master, for any rating but not satisfactory "
                          "(RX-DD-1)",
                          "the rating is satisfactory, and the file has a gap or a document out of date"))
    def rate_third_party(body: PartyRating, file_id: str = Path(
            ..., description="The due diligence file's id, for example RXG-9106.")):
        with st.lock:
            d, end = st.data, NOT_RATED
            f = D.record_or_404(d["tp_diligence_files"], "due diligence file", file_id, end)
            D.person_or_404(d, body.decided_by, end)
            D.once(d, f, end)
            party = d["tp_parties"][f["third_party_id"]]
            who = D.who_decides(d, "RX-AU-45" if party["tier"] == "tier 1" else "RX-AU-44", f, body.decided_by,
                                {party["owner_id"]: f"is the relationship owner of {party['id']}"}, end)
            draft = D.saved_draft(f, "summary_drafts", body.draft_version, "due diligence summary", end)
            measures = D.measured(app, "get_diligence_review", f["id"],
                                  answer=D.answer_of(body.picks))["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            rests_on_the_picks(draft, measures, [p["label"] for p in f["documents"]], end)

            def those(standings, needs: str) -> None:
                found = [f"{m['sentence']} ({m['item']})" for m in measures if m["standing"] in standings]
                if found:
                    raise conflict(f"{' '.join(found)} {needs} {end}")

            those(UNREAD, "A third party is rated once every point of its file is read.")
            if body.rating != "not satisfactory":
                those(("check the entity",), f"The file is of another entity, so {party['id']} cannot be rated {body.rating} on it.")
            if body.rating == "satisfactory":
                those(("gap", "out of date"), f"{party['id']} is rated satisfactory only where the file lacks nothing.")
            day = st.settings.company_today.isoformat()
            held = next((a for a in d["tp_assessments"].values() if a["third_party_id"] == party["id"]), None)
            if held is None:
                ident = st.next_free("third_party_assessment", FIRST_ASSESSMENT, d["tp_assessments"], "RXAS-{}".format)
                held = d["tp_assessments"][ident] = {"id": ident, "third_party_id": party["id"]}
            held.update(last_assessed_on=day, file_id=f["id"], rating=body.rating)
            f["status"] = f"rated {body.rating}"
            decision = D.decide(st, f, decision=body.rating, decided_by=body.decided_by, held_as=who["as"],
                                rule_ids=who["rule_ids"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                                assessment_id=held["id"])
            return {"applied": True, "kind": "change", "file_id": f["id"], "decision": decision,
                    "file": received_only(f, {"summary_drafts": "diligence_summaries"}), "assessment": dict(held),
                    "message": f"{party['id']} {party['name']} is rated {body.rating} in the simulated company, and its assessment "
                               f"{held['id']} is dated on the company date, so its cycle starts again. Its tier and its contract "
                               "are unchanged, and nobody is written to. get_diligence_review shows the decision, and "
                               "get_reassessment_list_review the owner's list."}
