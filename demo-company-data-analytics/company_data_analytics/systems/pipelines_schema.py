"""Pipelines and data quality, the schema changes part: the impact rules DT-SI-1 to DT-SI-3, the proposed schema changes
and the impact review of one change. One read gives every downstream table, dashboard and model feature, each with
whether it breaks, its owner and its use. Nothing here applies a change.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_columns import reads_of
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("breaks", "owner missing", "unaffected")
PROPOSALS = ("for the change approver, an asset that breaks has no owner on file: name one before the change is approved",
             "for the change approver, weigh the change against the assets that break and their owners",
             "for the change approver, no downstream asset reads the changed column")
DRAFTS = {"impact_drafts": "schema_impact_reports"}
USE_WORDS = {"table": "queries", "dashboard": "views", "model feature": "scoring runs"}


def asset_of(d: dict, read: dict) -> tuple:
    """name, owner id and the words that say what the asset is."""
    aid, kind = read["asset_id"], read["asset_kind"]
    if kind == "table":
        t = d.get("ca_tables", {}).get(aid, {})
        return t.get("name", aid), t.get("owner_id"), f"{aid} {t.get('name', '')}, a table"
    if kind == "dashboard":
        b = d.get("rp_dashboards", {}).get(aid, {})
        return b.get("name", aid), b.get("owner_id"), f"{aid} {b.get('name', '')}, a dashboard"
    m = d.get("mo_models", {}).get(aid, {})
    return (f"{m.get('name', aid)}, feature {read['feature']}", m.get("owner_id"),
            f"{aid} {m.get('name', '')}, the model feature {read['feature']},")

def change_words(c: dict) -> str:
    if c["change"] == "rename the column":
        return f"rename the column {c['column']} to {c['to']}"
    if c["change"] == "change the type of the column":
        return f"change the type of the column {c['column']} to {c['to']}"
    return f"drop the column {c['column']}"

def impact_of(d: dict, c: dict) -> list:
    """Every asset reached, in the order found: (read, how), how being the words of why it breaks or None."""
    found: dict = {}
    queue = [(c["table_id"], c["column"])]
    broken_tables = set()
    while queue:
        table, column = queue.pop(0)
        for r in reads_of(d, table):
            key = (r["asset_id"], r["feature"])
            if column is not None and column in r["columns"]:
                how = f"reads {column} of {table_words(d, table)}"
            elif column is None:
                how = f"reads {table_words(d, table)}, which breaks"
            else:
                how = None
            if how and (key not in found or found[key][1] is None):
                found[key] = (r, how)
                if r["asset_kind"] == "table" and r["asset_id"] not in broken_tables:
                    broken_tables.add(r["asset_id"])
                    queue.append((r["asset_id"], None))
            elif key not in found:
                found[key] = (r, None)
    return list(found.values())


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def change_or_404(ident: str) -> dict:
        c = d().get("pi_schema_changes", {}).get(ident.strip().upper())
        if c is None:
            raise not_found("schema change", ident.strip().upper(),
                            "The pipelines and data quality system holds no schema change with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return c

    def row(read: dict, how) -> dict:
        name, owner, words = asset_of(d(), read)
        many = USE_WORDS[read["asset_kind"]]
        n = read["uses_30_days"]
        used = f"{n:,} {many[:-1] if n == 1 else many}"
        owned = f"owned by {named(d(), owner)}" if owner else "with no owner on file"
        if how is None:
            return measure(read["asset_id"], name, "unaffected",
                           f"{words} {owned}, reads {join(read['columns'])} of {table_words(d(), read['table_id'])}, "
                           f"not the changed column: it is unaffected. It had {used} over the last 30 days (DT-SI-3).",
                           read["id"])
        rule = "DT-SI-2" if how.endswith("which breaks") else "DT-SI-1"
        return measure(read["asset_id"], name, "breaks" if owner else "owner missing",
                       f"{words} {owned}, {how}, so it breaks ({rule}). It had {used} over the last 30 days (DT-SI-3).",
                       read["id"])

    def whole(c: dict) -> dict:
        rows = [row(r, how) for r, how in impact_of(d(), c)]
        facts = [("table", table_words(d(), c["table_id"])), ("change", change_words(c)),
                 ("proposed", f"{long_time(c['proposed_at'])} by {named(d(), c['proposed_by'])}"),
                 ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system applies no change: the change approver decides.")}

    @reg(app, "get", "/schema-changes/rules", "get_schema_impact_rules", "Get the rules of a schema change impact report",
         "Read the rules of a schema change impact report, DT-SI-1 to DT-SI-3, each with its id, title and words: the "
         "assets that read the changed column, the assets downstream of a table that breaks, and their owners and use. It "
         "judges no change.")
    def get_schema_impact_rules():
        return listing(list(d().get("pi_schema_rules", {}).values()),
                       sentence="The rules of a schema change impact report are DT-SI-1 to DT-SI-3.")

    @reg(app, "get", "/schema-changes", "list_schema_changes", "List the proposed schema changes",
         "List the proposed schema changes: id, table_id, column, change (drop the column, rename the column or change "
         "the type of the column), to (the new name or type, or null), proposed_by, proposed_at, status and, for one decided "
         "by decide_schema_change, decision. No filter. It reads only.")
    def list_schema_changes():
        items = [{k: v for k, v in c.items() if not k.endswith("_drafts")}
                 for c in d().get("pi_schema_changes", {}).values()]
        return listing(items, sentence=f"The system holds {len(items)} proposed schema changes.")

    cid_p = Path(..., description="The schema change's id, for example DTS-601.")

    @reg(app, "get", "/schema-changes/{schema_change_id}/review", "get_schema_change_review",
         "Get one schema change with its impact worked out",
         "Read one proposed schema change whole, in one call, with its impact worked out. First the change as proposed: "
         "the table, the column, the change, who proposed it, when, its status and, once it is approved or sent back, the "
         "decision and who made it. Then, under added_by_the_company: the "
         "day of the review; the facts the reply opens with (table, change, proposed, status); and measures, one for each "
         "downstream asset by the column-level lineage, in the order found, each with the asset's id as the item, its "
         "name as the title, a standing in the words of the marks (breaks, owner missing, unaffected), a sentence and a "
         "source. The read applies nothing. An id the system does not hold answers 404 with the id written out.")
    def get_schema_change_review(schema_change_id: str = cid_p):
        return whole(change_or_404(schema_change_id))

    draft_operations(app, st, path="/schema-changes/{schema_change_id}/impact-reports", id_name="schema_change_id",
                     id_example="DTS-601", record_or_404=change_or_404, review_of=whole, field="impact_drafts",
                     label="schema_impact_reports", what="schema change impact report",
                     list_op="list_schema_impact_reports", save_op="save_schema_impact_report",
                     for_whom="change approver", marks=MARKS, proposals=PROPOSALS,
                     item_words="a downstream asset", model_name="SchemaImpactReport",
                     unchanged="The change, the table and its readers are unchanged; nothing is applied and no one is "
                               "told.")
