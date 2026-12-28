"""Master data hub, the decisions part: the changes a member of staff makes in this system, a pair of records merged or
kept apart and a new version of a code list taken or held, and the rules of who decides. The helper of every change is
decisions.py.
"""

from typing import Annotated, ClassVar, Literal

from fastapi import Path
from pydantic import AfterValidator, Field, model_validator

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import long_date
from ..seed_masterdata_decisions import SET
from . import decisions as D
from .shared import join

END = "Nothing was changed."


class PairDecision(D.StaffBody):
    decision: Literal["merge", "keep"] = Field(..., description="merge, to make one record of the two, or keep, to leave "
                                                                "them apart.")
    draft_version: D.Version
    survivor_id: D.Note = Field("", description="To merge: the record of the pair that stays, for example DTMR-15. Left "
                                                "out to keep the records apart.")
    reason: D.Reason = Field("", description="Why, in at least 10 characters. Needed for an unclear pair and for a decision "
                                             "against the proposal.")
    note: D.Note = ""

    @model_validator(mode="after")
    def _survivor_of_a_merge(self):
        if (self.decision == "merge") != bool(self.survivor_id):
            raise ValueError(f"survivor_id: it names the record that stays when a pair is merged, and is left out when the "
                             f"records are kept apart. {END}")
        return self


class Replacement(D.RowBody):
    retired_code: D.RecordId = Field(..., description="A code the new version retires, for example OT.")
    new_code: D.RecordId = Field(..., description="The code of the new version it becomes, for example GQ.")


class VersionDecision(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("hold",)
    decision: Literal["take", "hold"] = Field(..., description="take, to accept the new version, or hold, to stay on the "
                                                               "version in use.")
    draft_version: D.Version
    replacements: Annotated[list[Replacement], AfterValidator(D.each_once("retired_code"))] = Field(
        default_factory=list, description="To take the version: what each retired code becomes, one row for each. A row is "
                                          "needed for each retired code in use. Left out to hold it.")
    reason: D.Reason = Field("", description="Why, in at least 10 characters. Needed to hold the version.")
    note: D.Note = ""

    @model_validator(mode="after")
    def _nothing_replaced_on_hold(self):
        if self.decision == "hold" and self.replacements:
            raise ValueError(f"replacements: they are for a version that is taken. {END}")
        return self


def install(app, ctx: Ctx):
    st = ctx.store

    def decide_match_pair(
            body: PairDecision,
            match_review_id: str = Path(..., description="The match review's id, for example DTMB-304."),
            pair_id: str = Path(..., description="The candidate pair's id, for example DTMP-8.")):
        with st.lock:
            d = st.data
            review = D.record_or_404(d["ma_match_reviews"], "match review", match_review_id, END)
            pair = D.record_or_404(d["ma_match_pairs"], "candidate pair", pair_id, END)
            if pair["review_id"] != review["id"]:
                raise not_found("candidate pair", pair["id"], f"{review['id']} holds no candidate pair with that id. {END}")
            D.person_or_404(d, body.decided_by, END)
            D.once(d, review, END, field="pair_decisions", item=pair["id"])
            records = d["ma_records"]

            def merged_away(p: dict) -> dict | None:
                """The record of a pair that is merged into another. Such a pair holds nothing more to decide."""
                return next((records[p[s]] for s in ("first_id", "second_id") if records[p[s]].get("merged_into")), None)

            gone = merged_away(pair)
            if gone:
                raise conflict(f"{gone['id']} was merged into {gone['merged_into']} on {long_date(gone['merged_on'])}, so "
                               f"{pair['id']} holds nothing to decide. {END}")
            held_as = D.must_hold(d, "DT-AU-51", review, body.decided_by, END)
            draft = D.saved_draft(review, "match_drafts", body.draft_version, "match proposal", END)
            measures = D.measured(app, "get_match_review", review["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, END, item=pair["id"])
            m = next(m for m in measures if m["item"] == pair["id"])
            ids, survivor_id = (pair["first_id"], pair["second_id"]), body.survivor_id.strip().upper()
            if body.decision == "merge" and survivor_id not in ids:
                raise conflict(f"{survivor_id[:40]} is not a record of {pair['id']}, whose records are {join(ids)}. {END}")
            if m["standing"] != f"{body.decision} proposed" and not body.reason:
                raise conflict(f"{m['sentence']} To {body.decision} a pair marked {m['standing']} needs a reason (DT-MM-3, "
                               f"DT-AU-51). {END}")
            more: dict = {"score": m["facts"]["score"]}
            said = f"{join(ids)} are kept apart."
            if body.decision == "merge":
                survivor, other = records[survivor_id], records[next(i for i in ids if i != survivor_id)]
                filled = [{"field": f, "value": v} for f, v in other["fields"].items()
                          if v and not survivor["fields"].get(f)]
                survivor["fields"].update({x["field"]: x["value"] for x in filled})
                other.update({"merged_into": survivor_id, "merged_on": st.settings.company_today.isoformat()})
                decided = {x["item"] for x in review.get("pair_decisions", [])} | {pair["id"]}
                moved = []
                for p in d["ma_match_pairs"].values():
                    if (p["review_id"] != review["id"] or p["id"] in decided
                            or survivor_id in (p["first_id"], p["second_id"])):
                        continue
                    for side in ("first_id", "second_id"):
                        if p[side] == other["id"]:
                            p[side] = survivor_id
                            moved.append(p["id"])
                more.update({"survivor_id": survivor_id, "merged_id": other["id"], "filled": filled, "pairs_moved": moved})
                said = (f"{other['id']} is merged into {survivor_id}: it is marked as merged and is not deleted. "
                        + (f"{join(x['field'] for x in filled)} of {survivor_id} {'is' if len(filled) == 1 else 'are'} filled from it. "
                           if filled
                           else f"No field of {survivor_id} was filled from it. ")
                        + (f"{join(moved)} now {'names' if len(moved) == 1 else 'name'} {survivor_id} in its place."
                           if moved else "No other open pair of the review named it."))
            to_decide = [p["id"] for p in d["ma_match_pairs"].values()
                         if p["review_id"] == review["id"] and not merged_away(p)]
            if body.decision == "merge":
                def still_open(r: dict) -> list:
                    done = {x["item"] for x in r.get("pair_decisions", [])}
                    return [p["id"] for p in d["ma_match_pairs"].values()
                            if p["review_id"] == r["id"] and p["id"] not in done and not merged_away(p)]

                naming = {p["review_id"] for p in d["ma_match_pairs"].values() if other["id"] in (p["first_id"], p["second_id"])}
                said += D.decided_elsewhere([r for r in d["ma_match_reviews"].values()
                                             if r["id"] in naming and r is not review], still_open)
            made = D.decide(st, review, decision=body.decision, decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["DT-AU-51"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                            field="pair_decisions", item=pair["id"], items=to_decide, **more)
            return {"applied": True, "kind": "change", "match_review_id": review["id"], "pair_id": pair["id"], "decision": made,
                    "review_status": review["status"],
                    "message": f"The decision on {pair['id']} is recorded in the simulated company. {said} "
                               "get_match_review shows it."}

    reg(app, "post", "/match-reviews/{match_review_id}/pairs/{pair_id}/decision", "decide_match_pair",
        "Merge or keep apart a pair of master records (change)",
        "Decide one candidate pair of a match review, in the name of the steward of its entity (DT-AU-51), resting on a saved "
        "match proposal. To merge, survivor_id names the record that stays: its empty fields are filled from the other, the "
        "other is marked merged_into, and each open pair of the same review that named the other names the survivor. To keep "
        "leaves both records as they are. The decision is added to pair_decisions of the review with the score it was made "
        "on, since a filled field can change the score read afterwards. The review's status is decided once every pair has a "
        "decision or a record merged elsewhere, and so is the status of another review whose last open pair a merge "
        "closes. A merge without survivor_id, or a keep with one, answers 422. "
        + D.refused_when("match review, or the review no such pair,", END, "the pair is already decided",
                         "a record of the pair is already merged into another", "the person is not the steward of the entity",
                         "the draft version is not saved or its row on the pair no longer agrees with the records",
                         "the survivor is not a record of the pair",
                         "the pair is unclear or the decision goes against the proposal and no reason is given (DT-MM-3)")
        )(decide_match_pair)

    def decide_code_list_version(
            body: VersionDecision,
            code_review_id: str = Path(..., description="The code list review's id, for example DTRL-604.")):
        with st.lock:
            d = st.data
            review = D.record_or_404(d["ma_code_reviews"], "code list review", code_review_id, END)
            D.person_or_404(d, body.decided_by, END)
            D.once(d, review, END)
            held = d["ma_code_lists"][review["list_id"]]
            version, codes = held["new"]["version"], held["new"]["codes"]
            earlier = held.get("new_version_decision")
            if earlier and earlier["decision"] == "take":
                raise conflict(f"{version} of {held['id']} was already taken on {earlier['review_id']}, on "
                               f"{long_date(earlier['decided_on'])}. {END}")
            held_as = D.must_hold(d, "DT-AU-52", review, body.decided_by, END)
            draft = D.saved_draft(review, "code_drafts", body.draft_version, "code list change list", END)
            measures = D.measured(app, "get_code_list_review", review["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, END)
            becomes = {x.retired_code: x.new_code for x in body.replacements}
            if body.decision == "take":
                retired = {m["item"]: m for m in measures if m["standing"].startswith("retired")}
                for old, new in becomes.items():
                    if old not in retired:
                        raise conflict(f"{old[:40]} is not a code that {version} retires: it retires {join(retired)}. {END}")
                    if new not in codes:
                        raise conflict(f"{new[:40]} is not a code of {version}, so {old} cannot become it. The codes of "
                                       f"{version} are {join(codes)}. {END}")
                for code, m in retired.items():
                    if m["standing"] == "retired in use" and code not in becomes:
                        raise conflict(f"{m['sentence']} What {code} becomes is decided before {version} is taken "
                                       f"(DT-CL-4). {END}")
            rows = [{"retired_code": a, "new_code": b} for a, b in becomes.items()]
            held["new_version_decision"] = {"review_id": review["id"], "version": version, "decision": body.decision,
                                            "decided_by": body.decided_by,
                                            "decided_on": st.settings.company_today.isoformat(),
                                            "replacements": [dict(x) for x in rows]}
            review["status"] = "decided"
            closed = D.decided_elsewhere([r for r in d["ma_code_reviews"].values()
                                          if r["list_id"] == held["id"] and r is not review],
                                         lambda r: []) if body.decision == "take" else ""
            made = D.decide(st, review, decision=body.decision, decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["DT-AU-52"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                            version=version, replacements=rows)
            said = "; ".join(f"{a} becomes {b}" for a, b in becomes.items()) or "no code is replaced"
            in_use = held["in_use"]["version"]
            return {"applied": True, "kind": "change", "code_review_id": review["id"], "decision": made,
                    "code_list": dict(held),
                    "message": f"The decision on {review['id']} is recorded in the simulated company: {version} of "
                               f"{held['id']} is " + (f"taken, and {said}. {in_use} stays in use until {version} is loaded, "
                                                      "which this system does not do." if body.decision == "take"
                                                      else f"held, and {in_use} stays in use.")
                               + closed + " No table is changed. get_code_list_review and list_code_lists show the decision."}

    reg(app, "post", "/code-list-reviews/{code_review_id}/decision", "decide_code_list_version",
        "Take or hold a new version of a code list (change)",
        "Decide the new version of a code list on its review, in the name of the owner of the list (DT-AU-52), resting on a "
        "saved change list. To take it, replacements says what each retired code becomes: a row for each retired code in "
        "use, and one for a retired code not in use if wanted. The decision is written on the review and, as "
        "new_version_decision, on the code list. The version in use stays, and the review keeps its measures, until the new "
        "version is loaded, which is not done here; no table changes. A version held may be decided again on a later review "
        "of the list, and a version taken may not: the status of every other open review of the list is then decided, and so "
        "is that of a review opened later. A hold with no reason, or with replacements, answers 422. "
        + D.refused_when("code list review", END, "the review is already decided",
                         "the version was already taken on another review", "the person is not the owner of the code list",
                         "the draft version is not saved or no longer agrees with the records",
                         "a code named is not one the new version retires", "a replacement is not a code of the new version",
                         "a retired code in use has no replacement (DT-CL-4)"))(decide_code_list_version)

    D.authority_read(app, st, "masterdata", SET)
