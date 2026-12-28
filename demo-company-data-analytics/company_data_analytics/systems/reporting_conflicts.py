"""Reporting and metrics, the conflicts part: the conflict rules DT-MC-1 to DT-MC-3, the metric uses and the conflict
scans. One read gives every metric name and every logic of a domain measured: consistent, a name clash or duplicate
logic, each use with its owner. Nothing here renames, changes or retires a metric.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("consistent", "name clash", "duplicate logic")
PROPOSALS = ("for the governance office, rule which logic each clashing name takes; the owners of the others align "
             "or rename",
             "for the governance office, rule which name each duplicated logic takes",
             "for the governance office, nothing to rule: every name has one logic and every logic one name")
DRAFTS = {"conflict_drafts": "conflict_lists"}


def _name(text: str) -> str:
    return "".join(str(text).lower().split())


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def scan_or_404(ident: str) -> dict:
        s = d().get("rp_conflict_scans", {}).get(ident.strip().upper())
        if s is None:
            raise not_found("conflict scan", ident.strip().upper(),
                            "The reporting and metrics system holds no metric conflict scan with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return s

    def logic(u: dict) -> str:
        return f"{u['expression']} on {table_words(d(), u['table_id'])}" + (f" where {u['filter']}" if u["filter"] else "")

    def use_words(u: dict) -> str:
        owner = f"owner {named(d(), u['owner_id'])}" if u["owner_id"] else "with no owner on file"
        return f"{u['id']}, the {u['where']} {u['source_id']} as \"{u['name']}\", {owner}"

    def whole(s: dict) -> dict:
        uses = [u for u in d().get("rp_metric_uses", {}).values() if u["domain"] == s["domain"]]
        by_name: dict = {}
        by_logic: dict = {}
        for u in uses:
            by_name.setdefault(_name(u["name"]), []).append(u)
            by_logic.setdefault(logic(u), []).append(u)
        rows, flagged = [], set()
        for group in by_name.values():
            logics = {logic(u) for u in group}
            if len(logics) > 1:
                parts = "; ".join(f"{logic(u)} in {use_words(u)}" for u in group)
                rows.append(measure(group[0]["id"], group[0]["name"], "name clash",
                                    f"The name \"{group[0]['name']}\" is worked out {len(logics)} ways: {parts}.",
                                    join(u["id"] for u in group)))
                flagged |= {u["id"] for u in group}
        for text, group in by_logic.items():
            names = {_name(u["name"]) for u in group}
            if len(names) > 1:
                shown = join(sorted({f'"{u["name"]}"' for u in group}))
                rows.append(measure(group[-1]["id"], join(sorted({u["name"] for u in group})), "duplicate logic",
                                    f"The logic {text} is shown under {len(names)} names, {shown}: "
                                    + "; ".join(use_words(u) for u in group) + ".", join(u["id"] for u in group)))
                flagged |= {u["id"] for u in group}
        for group in by_name.values():
            if any(u["id"] in flagged for u in group):
                continue
            spelled = len({u["name"] for u in group}) > 1
            note = " The spellings differ only in capitals or spaces, which is the same name." if spelled else ""
            rows.append(measure(group[0]["id"], group[0]["name"], "consistent",
                                f"The name \"{group[0]['name']}\" has one logic, {logic(group[0])}, in "
                                + "; ".join(use_words(u) for u in group) + f".{note}", join(u["id"] for u in group)))
        facts = [("domain", s["domain"]), ("uses", str(len(uses))), ("opened", long_time(s["opened_at"])),
                 ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system renames and changes no metric: the governance office rules.")}

    @reg(app, "get", "/conflict-scans/rules", "get_conflict_rules", "Get the rules of a metric conflict check",
         "Read the rules of a metric conflict check, DT-MC-1 to DT-MC-3, each with its id, title and words: same name, "
         "same logic and owners. It judges no scan.")
    def get_conflict_rules():
        return listing(list(d().get("rp_conflict_rules", {}).values()),
                       sentence="The rules of a metric conflict check are DT-MC-1 to DT-MC-3.")

    @reg(app, "get", "/metric-uses", "list_metric_uses", "List every place a metric is worked out",
         "List every place a metric is worked out: id, domain, where (semantic layer, dashboard or transformation), "
         "source_id, name, expression, table_id, filter and owner_id (null where none is on file). No filter. It reads "
         "only.")
    def list_metric_uses():
        items = list(d().get("rp_metric_uses", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} metric uses.")

    sid_p = Path(..., description="The conflict scan's id, for example DTMC-601.")

    @reg(app, "get", "/conflict-scans/{conflict_scan_id}/review", "get_conflict_scan_review",
         "Get one conflict scan with every name and logic of its domain measured",
         "Read one metric conflict scan whole, in one call, with every metric name and logic of its domain measured. "
         "First the scan as opened: its domain, when and its status. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (domain, uses, opened, status); and measures, first one for each name "
         "clash, then one for each duplicated logic, then one for each consistent name, each with a use's id as the "
         "item, the name as the title, a standing in the words of the marks (consistent, name clash, duplicate "
         "logic), a sentence with every use and its owner, and the uses as the source. Names that differ only in "
         "capitals or spaces are the same name. The read changes nothing. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_conflict_scan_review(conflict_scan_id: str = sid_p):
        return whole(scan_or_404(conflict_scan_id))

    draft_operations(app, st, path="/conflict-scans/{conflict_scan_id}/conflict-lists", id_name="conflict_scan_id",
                     id_example="DTMC-601", record_or_404=scan_or_404, review_of=whole,
                     field="conflict_drafts", label="conflict_lists",
                     what="metric conflict list", list_op="list_conflict_lists", save_op="save_conflict_list",
                     for_whom="governance office", marks=MARKS, proposals=PROPOSALS, item_words="a metric name",
                     model_name="ConflictList",
                     unchanged="Every metric, dashboard and transformation is unchanged; nothing is renamed.")
