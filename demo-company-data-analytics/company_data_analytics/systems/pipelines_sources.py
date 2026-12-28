"""Pipelines and data quality, the new sources part: the onboarding rules DT-NS-1 to DT-NS-5 and the new sources. One
read gives the whole ingestion plan of a source from the profile of its sample: the key, each column with its empty
values, range and the check proposed, each column that is likely personal data, and the load pattern. Nothing here
builds a pipeline, loads data or classifies a column.
"""

import re

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, percent
from ..seed_register import named
from ..seed_pipelines_sources import CHANGE_COLUMNS, NAME_COLUMNS
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("key", "no key", "personal data", "has empty values", "never empty", "incremental", "full reload")
PROPOSALS = ("for the data engineer, the sample shows no key: settle one with the source owner before accepting",
             "for the data engineer, have the privacy steward classify each likely personal data field before "
             "accepting",
             "for the data engineer, accept or reject the source from the plan")
DRAFTS = {"plan_drafts": "onboarding_plans"}
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]+$")
PHONE = re.compile(r"^\+?[0-9][0-9 ]{7,}$")
NUMERIC = ("integer", "decimal")


def _num(v) -> str:
    return f"{v:,.2f}" if isinstance(v, float) else f"{v:,}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def source_or_404(ident: str) -> dict:
        s = d().get("pi_new_sources", {}).get(ident.strip().upper())
        if s is None:
            raise not_found("new source", ident.strip().upper(),
                            "The pipelines and data quality system holds no new source with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return s

    def personal_why(c: dict) -> str | None:
        if c["name"] in NAME_COLUMNS:
            return "its name is one used for a person's name"
        if c["samples"] and all(EMAIL.match(v) for v in c["samples"]):
            return "every sampled value matches the pattern of an email address"
        if c["samples"] and all(PHONE.match(v) for v in c["samples"]):
            return "every sampled value matches the pattern of a phone number"
        return None

    def whole(s: dict) -> dict:
        n = s["sampled_rows"]
        keys = [c for c in s["columns"] if c["distinct"] == n and c["empty"] == 0]
        rows = []
        if keys:
            k = keys[0]
            rows.append(measure("Key", "of the sample", "key",
                                f"{k['name']} holds a value in every one of the {n:,} sampled rows and no two are the "
                                f"same, so it can be the key; check proposed: unique and not null on {k['name']}.",
                                s["id"], column=k["name"]))
        else:
            near = max(s["columns"], key=lambda c: c["distinct"])
            rows.append(measure("Key", "of the sample", "no key",
                                f"No column holds a different value in every one of the {n:,} sampled rows: the "
                                f"nearest, {near['name']}, holds {near['distinct']:,} distinct values.", s["id"]))
        key_name = keys[0]["name"] if keys else None
        for c in s["columns"]:
            if c["name"] == key_name:
                continue
            head = f"{c['name']} ({c['type']})"
            rng = (f" Values range from {_num(c['lowest'])} to {_num(c['highest'])}."
                   if c["type"] in NUMERIC and c["lowest"] is not None else "")
            if c["empty"]:
                share = percent(c["empty"], n)
                empties = (f"{c['empty']:,} of the {n:,} sampled rows leave it empty, {share:.1f}%; check proposed: "
                           f"at most {max(share * 2, 0.5):.1f}% empty.")
            else:
                empties = (f"it is never empty in the {n:,} sampled rows, with {c['distinct']:,} distinct values; "
                           f"check proposed: not null.")
            why = personal_why(c)
            if why:
                rows.append(measure(c["name"], c["type"], "personal data",
                                    f"{head} is likely personal data, as {why}; the catalogue entry proposes the "
                                    f"classification {s['classification']}. {empties[0].upper()}{empties[1:]}{rng}",
                                    s["id"]))
            else:
                rows.append(measure(c["name"], c["type"], "has empty values" if c["empty"] else "never empty",
                                    f"{head}: {empties}{rng}", s["id"]))
        change = next((c for c in s["columns"] if c["name"] in CHANGE_COLUMNS and c["empty"] == 0), None)
        if change:
            rows.append(measure("Load", "pattern", "incremental",
                                f"{change['name']} is held by every sampled row, so the load can be incremental on "
                                f"{change['name']}.", s["id"]))
        else:
            rows.append(measure("Load", "pattern", "full reload",
                                f"The source has no time of change ({join(CHANGE_COLUMNS).replace(' and ', ' or ')}) "
                                f"held by every sampled row, so it is reloaded whole each time.", s["id"]))
        dom = d()["ca_domains"][s["domain_id"]]
        facts = [("source", f"{s['id']} {s['name']}"), ("proposed table", s["proposed_table"]),
                 ("domain", f"{dom['id']} {dom['name']}"), ("owner", named(d(), s["owner_id"])),
                 ("steward", named(d(), s["steward_id"])), ("classification proposed", s["classification"]),
                 ("sampled rows", f"{n:,}"), ("profiled", long_time(s["profiled_at"])),
                 ("engineer", named(d(), s["engineer_id"])), ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system builds no pipeline, loads nothing and classifies no column: the data engineer "
                          "accepts or rejects the source.")}

    @reg(app, "get", "/new-sources/rules", "get_onboarding_rules", "Get the rules of a new source onboarding plan",
         "Read the rules of a new source onboarding plan, DT-NS-1 to DT-NS-5, each with its id, title and words: key, "
         "empty values, likely personal data, load pattern and acceptance. It judges no source.")
    def get_onboarding_rules():
        return listing(list(d().get("pi_source_rules", {}).values()),
                       sentence="The rules of a new source onboarding plan are DT-NS-1 to DT-NS-5.")

    sid_p = Path(..., description="The new source's id, for example DTNS-301.")

    @reg(app, "get", "/new-sources/{source_id}/review", "get_new_source_review",
         "Get one new source with its key, columns and load pattern measured",
         "Read one new source whole, in one call, with the profile of its sample measured. First the source as "
         "profiled: its name, the catalogue entry as proposed (table, domain, owner, steward, classification), the "
         "rows sampled and each column's type, distinct and empty values, range and sampled values. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (source, proposed table, domain, "
         "owner, steward, classification proposed, sampled rows, profiled, engineer, status); and measures, first the "
         "key, then one for each other column in order, then the load pattern, each with an item, a title, a standing "
         "in the words of the marks (key, no key, personal data, has empty values, never empty, incremental, full "
         "reload), a sentence with the check proposed and a source. The read changes nothing. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_new_source_review(source_id: str = sid_p):
        return whole(source_or_404(source_id))

    draft_operations(app, st, path="/new-sources/{source_id}/onboarding-plans", id_name="source_id",
                     id_example="DTNS-301", record_or_404=source_or_404, review_of=whole,
                     field="plan_drafts", label="onboarding_plans",
                     what="onboarding plan", list_op="list_onboarding_plans", save_op="save_onboarding_plan",
                     for_whom="data engineer", marks=MARKS, proposals=PROPOSALS,
                     item_words="the key, a column or the load pattern", model_name="OnboardingPlan",
                     unchanged="No pipeline is built, nothing is loaded and no column is classified.")
