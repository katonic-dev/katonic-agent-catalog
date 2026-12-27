"""Master data hub, the matches part: the match rules DT-MM-1 to DT-MM-4, the field weights, the golden records, the
candidate match pairs and the match reviews. One read gives each candidate pair of a review scored by the fields that
agree: a merge proposed, a keep proposed, or unclear. The part masterdata_decisions merges or keeps a pair; nothing here
changes a record.
"""

import re

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_masterdata_matches import KEEP_BELOW, MERGE_AT
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("merge proposed", "keep proposed", "unclear")
PROPOSALS = ("for the steward, look at each unclear pair, then merge or keep each pair",
             "for the steward, merge or keep each pair from the proposals")
DRAFTS = {"match_drafts": "match_proposals"}


def _norm(value: str) -> str:
    words = re.sub(r"[^a-z0-9 ]", " ", str(value).lower()).split()
    return "".join(w for w in words if w not in ("ltd", "limited"))


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("ma_match_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("match review", ident.strip().upper(),
                            "The master data hub holds no match review with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def whole(r: dict) -> dict:
        weights = next(w for w in d()["ma_match_weights"].values() if w["entity_id"] == r["entity_id"])["fields"]
        records = d()["ma_records"]
        pairs = [p for p in d().get("ma_match_pairs", {}).values() if p["review_id"] == r["id"]]
        rows = []
        for p in pairs:
            a, b = records[p["first_id"]], records[p["second_id"]]
            agree, differ, empty, score = [], [], [], 0
            for w in weights:
                f = w["field"]
                va, vb = a["fields"].get(f, ""), b["fields"].get(f, "")
                if not va or not vb:
                    empty.append(f)
                elif _norm(va) == _norm(vb):
                    agree.append(f)
                    score += w["weight"]
                else:
                    differ.append(f"{f} ({va}; {vb})")
            parts = [f"{join(agree)} agree" if agree else "no field agrees"]
            if differ:
                parts.append(f"{join(differ)} differ" if len(differ) > 1 else f"{differ[0]} differs")
            if empty:
                parts.append(f"{join(empty)} is empty on one side" if len(empty) == 1 else
                             f"{join(empty)} are empty on one side")
            if score >= MERGE_AT:
                standing = "merge proposed"
                why = (f"A score of exactly {MERGE_AT} proposes a merge." if score == MERGE_AT else
                       f"At {MERGE_AT} or more a merge is proposed.")
            elif score < KEEP_BELOW:
                standing, why = "keep proposed", f"Below {KEEP_BELOW} the records are proposed to stay apart."
            else:
                standing, why = "unclear", f"Between {KEEP_BELOW} and {MERGE_AT} the steward looks at the pair."
            title = f"{a['id']} and {b['id']}"
            rows.append(measure(p["id"], title, standing,
                                f"{a['id']} {a['fields'].get(list(a['fields'])[0])} and {b['id']} "
                                f"{b['fields'].get(list(b['fields'])[0])} score {score} of 100: "
                                + "; ".join(parts) + f". {why}", p["id"], score=score))
        e = d()["ma_entities"][r["entity_id"]]
        facts = [("review", r["id"]), ("entity", f"{e['id']} {e['name']}"), ("steward", named(d(), e["steward_id"])),
                 ("pairs", str(len(pairs))),
                 ("weights", ", ".join(f"{w['field']} {w['weight']}" for w in weights)),
                 ("opened", long_time(r["opened_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system merges, splits and changes no record: the steward decides each pair.")}

    @reg(app, "get", "/match-reviews/rules", "get_match_rules", "Get the rules of a master data match review",
         "Read the rules of a master data match review, DT-MM-1 to DT-MM-4, each with its id, title and words: fields "
         "that agree, score, proposal and decision. It judges no review.")
    def get_match_rules():
        return listing(list(d().get("ma_match_rules", {}).values()),
                       sentence="The rules of a master data match review are DT-MM-1 to DT-MM-4.")

    @reg(app, "get", "/match-pairs", "list_match_pairs", "List the candidate match pairs",
         "List the candidate match pairs: id, review_id, first_id and second_id (golden records). An open pair "
         "names the survivor once the record it named is merged in the same review. No filter. It reads only.")
    def list_match_pairs():
        items = list(d().get("ma_match_pairs", {}).values())
        return listing(items, sentence=f"The hub holds {len(items)} candidate match pairs.")

    rid_p = Path(..., description="The match review's id, for example DTMB-301.")

    @reg(app, "get", "/match-reviews/{match_review_id}/review", "get_match_review",
         "Get one match review with each candidate pair scored",
         "Read one master data match review whole, in one call. First the review as opened: its entity, when, its "
         "status and, once the steward has decided on a pair, pair_decisions. Then, under added_by_the_company: the day "
         "of the review; the facts the reply opens with (review, "
         "entity, steward, pairs, weights, opened, status); and measures, one for each candidate pair, each with the "
         "pair's id as the item, its two records as the title, a standing in the words of the marks (merge proposed, "
         "keep proposed, unclear), a sentence with the score and the fields that agree, differ or are empty, and a "
         "source. A score of exactly 80 proposes a merge. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_match_review(match_review_id: str = rid_p):
        return whole(review_or_404(match_review_id))

    draft_operations(app, st, path="/match-reviews/{match_review_id}/proposals", id_name="match_review_id",
                     id_example="DTMB-301", record_or_404=review_or_404, review_of=whole, field="match_drafts",
                     label="match_proposals", what="match proposal", list_op="list_match_proposals",
                     save_op="save_match_proposal", for_whom="steward", marks=MARKS, proposals=PROPOSALS,
                     item_words="a candidate pair", model_name="MatchProposal",
                     unchanged="Every record is unchanged; nothing is merged.")
