"""Model operations, the gaps part: the registry gap rules DT-RG-1 to DT-RG-4 and the registry gap reviews. One read
gives each registry entry deployed to the review's environment, checked for an owner, a validation and a signed model
record. Nothing here changes an entry or a deployment.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("complete", "gaps")
PROPOSALS = ("for the machine learning lead, decide what is done about each entry with gaps",
             "for the machine learning lead, note the review: no entry has a gap")
DRAFTS = {"gap_drafts": "registry_gap_lists"}
NEEDS_VALIDATION = ("production", "pilot")


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("mo_gap_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("registry gap review", ident.strip().upper(),
                            "The model operations system holds no registry gap review with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def check(e: dict, env: str) -> tuple:
        """(gaps, what is on file) of one entry deployed to env."""
        gaps, held = [], []
        if e["owner_id"]:
            held.append(f"owned by {named(d(), e['owner_id'])}")
        else:
            gaps.append("no owner (DT-RG-1)")
        vals = sorted((v for v in d().get("mo_validations", {}).values() if v["entry_id"] == e["id"]),
                      key=lambda v: v["on"])
        if vals:
            v = vals[-1]
            held.append(f"validated by {named(d(), v['by'])} on {long_date(v['on'])} ({v['id']})")
        elif env in NEEDS_VALIDATION:
            gaps.append(f"no validation on file, which {env} needs (DT-RG-2)")
        else:
            held.append(f"not validated, which {env} does not need")
        if e["record_signed_on"]:
            held.append(f"model record signed on {long_date(e['record_signed_on'])}")
        else:
            gaps.append("no signed model record (DT-RG-3)")
        return gaps, held

    def whole(r: dict) -> dict:
        env = r["environment"]
        deps = sorted((p for p in d().get("mo_deployments", {}).values() if p["environment"] == env),
                      key=lambda p: p["entry_id"])
        rows = []
        for p in deps:
            e = d()["mo_registry"][p["entry_id"]]
            m = d().get("mo_models", {}).get(e["model_id"], {})
            gaps, held = check(e, env)
            title = f"{e['model_id']} {m.get('name', '')} {e['version']}"
            since = f"In {env} since {long_date(p['since'])} ({p['id']})."
            on_file = f" On file: {'; '.join(held)}." if held else ""
            if gaps:
                rows.append(measure(e["id"], title, "gaps",
                                    f"{since} Gaps: {'; '.join(gaps)}.{on_file}", p["id"]))
            else:
                rows.append(measure(e["id"], title, "complete", f"{since} No gap.{on_file}", p["id"]))
        open_ = sum(1 for x in rows if x["standing"] == "gaps")
        facts = [("review", r["id"]), ("environment", env), ("entries deployed", f"{len(rows)}, {open_} with gaps"),
                 ("opened", long_time(r["opened_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system changes no entry and no deployment: the machine learning lead decides.")}

    @reg(app, "get", "/registry-gap-reviews/rules", "get_registry_gap_rules", "Get the rules of a registry gap review",
         "Read the rules of a model registry gap review, DT-RG-1 to DT-RG-4, each with its id, title and words: owner, "
         "validation, model record and decision. It judges no review.")
    def get_registry_gap_rules():
        return listing(list(d().get("mo_gap_rules", {}).values()),
                       sentence="The rules of a registry gap review are DT-RG-1 to DT-RG-4.")

    @reg(app, "get", "/model-deployments", "list_model_deployments", "List the model deployments",
         "List the model deployments: id, entry_id, environment and since. No filter. It reads only.")
    def list_model_deployments():
        items = list(d().get("mo_deployments", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} deployments.")

    rid_p = Path(..., description="The registry gap review's id, for example DTGP-501.")

    @reg(app, "get", "/registry-gap-reviews/{gap_review_id}/review", "get_registry_gap_review",
         "Get one registry gap review with each deployed entry checked",
         "Read one registry gap review whole, in one call. First the review as opened: its environment, when and its "
         "status. Then, under added_by_the_company: the day of the review; the facts the reply opens with (review, "
         "environment, entries deployed, opened, status); and measures, one for each registry entry deployed to the "
         "environment, each with the entry as the item, the model and version as the title, a standing in the words of "
         "the marks (complete, gaps), a sentence that names each gap against DT-RG-1 to DT-RG-3 and what is on file, "
         "and a source. Staging needs no validation. The read changes nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_registry_gap_review(gap_review_id: str = rid_p):
        return whole(review_or_404(gap_review_id))

    draft_operations(app, st, path="/registry-gap-reviews/{gap_review_id}/gap-lists", id_name="gap_review_id",
                     id_example="DTGP-501", record_or_404=review_or_404, review_of=whole, field="gap_drafts",
                     label="registry_gap_lists", what="registry gap list", list_op="list_registry_gap_lists",
                     save_op="save_registry_gap_list", for_whom="machine learning lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a registry entry", model_name="RegistryGapList",
                     unchanged="Every registry entry and every deployment is unchanged.")
