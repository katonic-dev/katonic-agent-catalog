"""Pipelines and data quality, the change notices part: the notice rules DT-CN-1 to DT-CN-4 and the change notices of
approved schema changes. One read gives the whole notice: what changes and when, each table, dashboard and model feature
that breaks with its owner, by the impact rules of the schema changes part, and how a consumer migrates. Nothing here
sends a notice or applies a change.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .pipelines_schema import USE_WORDS, asset_of, change_words, impact_of
from .shared import draft_operations, measure, received_only, worked

MARKS = ("change", "must migrate", "owner missing", "migration on file", "no migration")
PROPOSALS = ("for the change owner, write how a consumer migrates before the notice is sent",
             "for the change owner, name an owner for each consumer with none before the notice is sent",
             "for the change owner, edit and send the notice to the owners listed")
DRAFTS = {"notice_drafts": "change_notices"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def notice_or_404(ident: str) -> dict:
        n = d().get("pi_change_notices", {}).get(ident.strip().upper())
        if n is None:
            raise not_found("change notice", ident.strip().upper(),
                            "The pipelines and data quality system holds no change notice with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return n

    def whole(n: dict) -> dict:
        c = d()["pi_schema_changes"][n["schema_change_id"]]
        rows = [measure(c["id"], "the change", "change",
                        f"{table_words(d(), c['table_id'])}: {change_words(c)}, approved by {named(d(), n['approved_by'])} on "
                        f"{long_time(n['approved_at'])}; it takes effect on {long_date(n['takes_effect_on'])}.",
                        c["id"])]
        unaffected = 0
        for read, how in impact_of(d(), c):
            if how is None:
                unaffected += 1
                continue
            name, owner, words = asset_of(d(), read)
            uses = read["uses_30_days"]
            many = USE_WORDS[read["asset_kind"]]
            used = f"{uses:,} {many[:-1] if uses == 1 else many}"
            if owner:
                rows.append(measure(read["asset_id"], name, "must migrate",
                                    f"{words} owned by {named(d(), owner)}, {how}, so it breaks: its owner is told. It "
                                    f"had {used} over the last 30 days.", read["id"]))
            else:
                rows.append(measure(read["asset_id"], name, "owner missing",
                                    f"{words} with no owner on file, {how}, so it breaks: no one is on file to tell. It "
                                    f"had {used} over the last 30 days.", read["id"]))
        if n["migration"]:
            written = ("As the change owner wrote it when the notice was sent" if n.get("decision", {}).get("migration")
                       else "As written when the change was approved")
            rows.append(measure("Migration", "for consumers", "migration on file", f"{written}: {n['migration']}", n["id"]))
        else:
            rows.append(measure("Migration", "for consumers", "no migration",
                                "No way to migrate was written when the change was approved, so the notice cannot say "
                                "how a consumer migrates.", n["id"]))
        facts = [("notice", n["id"]), ("schema change", c["id"]), ("table", table_words(d(), c["table_id"])),
                 ("change", change_words(c)), ("takes effect", long_date(n["takes_effect_on"])),
                 ("change owner", named(d(), c["proposed_by"])), ("consumers that break", str(len(rows) - 2)),
                 ("consumers unaffected", str(unaffected)), ("status", n["status"])]
        return {**received_only(n, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system sends no notice and applies no change: the change owner edits and sends it.")}

    @reg(app, "get", "/change-notices/rules", "get_notice_rules", "Get the rules of a schema change notice",
         "Read the rules of a schema change notice, DT-CN-1 to DT-CN-4, each with its id, title and words: what changes "
         "and when, who is told, how to migrate and sending. It judges no notice.")
    def get_notice_rules():
        return listing(list(d().get("pi_notice_rules", {}).values()),
                       sentence="The rules of a schema change notice are DT-CN-1 to DT-CN-4.")

    nid_p = Path(..., description="The change notice's id, for example DTCN-701.")

    @reg(app, "get", "/change-notices/{notice_id}/review", "get_change_notice_review",
         "Get one change notice with the change, each consumer that breaks and the migration measured",
         "Read one change notice whole, in one call. First the notice as held: its approved schema change, who approved "
         "it and when, the day it takes effect, how a consumer migrates, where that is on file, the owners named for "
         "assets that have none, and, once it is sent, the decision with who is told of each asset. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (notice, schema change, table, "
         "change, takes effect, change owner, consumers that break, consumers unaffected, status); and measures, first "
         "the change, then one for each table, dashboard and model feature that breaks, then the migration, each with "
         "an item, a title, a standing in the words of the marks (change, must migrate, owner missing, migration on "
         "file, no migration), a sentence and a source. The read sends nothing. An id the system does not hold answers "
         "404 with the id written out.")
    def get_change_notice_review(notice_id: str = nid_p):
        return whole(notice_or_404(notice_id))

    draft_operations(app, st, path="/change-notices/{notice_id}/drafts", id_name="notice_id", id_example="DTCN-701",
                     record_or_404=notice_or_404, review_of=whole, field="notice_drafts", label="change_notices",
                     what="schema change notice", list_op="list_change_notices", save_op="save_change_notice",
                     for_whom="change owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="the change, a consumer or the migration", model_name="ChangeNotice",
                     unchanged="No notice is sent and the change is not applied.")
