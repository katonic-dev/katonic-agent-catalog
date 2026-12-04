"""Data catalogue, the column reads part: which columns of which table each table, dashboard and model feature reads,
with how often it was used over the last 30 days. One read, the list. Nothing here changes the lineage.
"""

from ..common import Ctx, listing, reg
from ..seed_catalogue_columns import SET


def install(app, ctx: Ctx):
    st = ctx.store

    @reg(app, "get", "/column-reads", "list_column_reads", "List the column reads of the lineage",
         "List the column-level lineage: id, asset_id (a table, a dashboard or a model), asset_kind (table, dashboard or "
         "model feature), feature (the model feature's name, or null), table_id (the table read), columns (the columns "
         "it reads) and uses_30_days (queries, views or scoring runs over the last 30 days). No filter. It reads only.")
    def list_column_reads():
        items = list(st.data.get(SET, {}).values())
        return listing(items, sentence=f"The catalogue holds {len(items)} column reads.")
