"""Master data hub, the code lists part: the code list rules DT-CL-1 to DT-CL-4, the external code lists with their
versions, the internal code list, where each internal code is used and the code list reviews. One read gives each
external code a new version adds, renames or retires, with the internal codes that map to it and the tables and
dashboards that use them. The part masterdata_decisions takes or holds a new version; nothing here changes a code list or data.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import downstream
from ..seed_common import long_date, long_time
from ..seed_register import named
from ..seed_reporting import dashboards_reading
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("added", "renamed", "retired", "retired in use")
PROPOSALS = ("for the reference data owner, decide what each retired code still in use becomes before the new version "
             "is taken",
             "for the reference data owner, take or hold the new version from the changes listed")
DRAFTS = {"code_drafts": "code_change_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def review_or_404(ident: str) -> dict:
        r = d().get("ma_code_reviews", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("code list review", ident.strip().upper(),
                            "The master data hub holds no code list review with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def used_by(list_id: str, ext: str) -> tuple:
        """(internal codes, uses, tables, dashboards) of one external code."""
        internal = [c["code"] for c in d().get("ma_internal_codes", {}).values()
                    if c["list_id"] == list_id and c["maps_to"] == ext]
        uses = [u for u in d().get("ma_code_uses", {}).values() if u["list_id"] == list_id and u["code"] in internal]
        tables = []
        for u in uses:
            for t in [u["table_id"]] + downstream(d(), u["table_id"]):
                if t not in tables:
                    tables.append(t)
        boards = [b["id"] for b in dashboards_reading(d(), tables)]
        return internal, uses, tables, boards

    def use_words(list_id: str, ext: str) -> str:
        internal, uses, tables, boards = used_by(list_id, ext)
        if not internal:
            return "No internal code maps to it."
        held = "; ".join(f"{u['rows']:,} rows of {u['table_id']} {u['column']} hold \"{u['code']}\"" for u in uses)
        if not uses:
            return f"The internal code {join(chr(34) + c + chr(34) for c in internal)} maps to it, and no table holds it."
        return (f"The internal code {join(chr(34) + c + chr(34) for c in internal)} maps to it: {held}. Tables that use "
                f"it: {join(tables)}; dashboards: {join(boards) if boards else 'none'}.")

    def whole(r: dict) -> dict:
        lst = d()["ma_code_lists"][r["list_id"]]
        old, new = lst["in_use"]["codes"], lst["new"]["codes"]
        v0, v1 = lst["in_use"]["version"], lst["new"]["version"]
        rows = []
        for code, label in old.items():
            if code not in new:
                _, uses, _, _ = used_by(lst["id"], code)
                rows.append(measure(code, label, "retired in use" if uses else "retired",
                                    f"{code} {label} is in {v0} and not in {v1}. {use_words(lst['id'], code)}",
                                    lst["id"]))
        for code, label in old.items():
            if code in new and new[code] != label:
                rows.append(measure(code, new[code], "renamed",
                                    f"{code} is \"{label}\" in {v0} and \"{new[code]}\" in {v1}. "
                                    f"{use_words(lst['id'], code)}", lst["id"]))
        for code, label in new.items():
            if code not in old:
                rows.append(measure(code, label, "added",
                                    f"{code} {label} is new in {v1}. {use_words(lst['id'], code)}", lst["id"]))
        facts = [("review", r["id"]), ("code list", f"{lst['id']} {lst['name']}"),
                 ("versions", f"{v0} in use, {v1} new"), ("owner", named(d(), lst["owner_id"])),
                 ("codes", f"{len(old)} in {v0}, {len(new)} in {v1}"), ("opened", long_time(r["opened_at"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system changes no code list and no data: the reference data owner decides.")}

    @reg(app, "get", "/code-list-reviews/rules", "get_code_list_rules", "Get the rules of a code list change review",
         "Read the rules of a reference code list change review, DT-CL-1 to DT-CL-4, each with its id, title and words: "
         "added and retired, renamed, in use and decision. It judges no review.")
    def get_code_list_rules():
        return listing(list(d().get("ma_code_rules", {}).values()),
                       sentence="The rules of a code list change review are DT-CL-1 to DT-CL-4.")

    @reg(app, "get", "/code-lists", "list_code_lists", "List the external code lists with their versions",
         "List the external code lists: id, name, owner_id, in_use and new (each a version and its codes with their "
         "labels) and, once the owner has taken or held the new version, new_version_decision. No filter. It reads only.")
    def list_code_lists():
        items = list(d().get("ma_code_lists", {}).values())
        return listing(items, sentence=f"The hub holds {len(items)} external code lists.")

    rid_p = Path(..., description="The code list review's id, for example DTRL-601.")

    @reg(app, "get", "/code-list-reviews/{code_review_id}/review", "get_code_list_review",
         "Get one code list review with each code added, renamed or retired measured",
         "Read one code list review whole, in one call. First the review as opened: its external code list, when, its "
         "status and, once the owner has decided, the decision. Then, under added_by_the_company: the "
         "day of the review; the facts the reply opens with (review, code "
         "list, versions, owner, codes, opened, status); and measures, first one for each code retired, then one for "
         "each renamed, then one for each added, each with the code as the item, its label as the title, a standing in "
         "the words of the marks (added, renamed, retired, retired in use), a sentence with the internal codes that map "
         "to it and the tables and dashboards that use it, and a source. The read changes nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_code_list_review(code_review_id: str = rid_p):
        return whole(review_or_404(code_review_id))

    draft_operations(app, st, path="/code-list-reviews/{code_review_id}/change-lists", id_name="code_review_id",
                     id_example="DTRL-601", record_or_404=review_or_404, review_of=whole, field="code_drafts",
                     label="code_change_lists", what="code list change list", list_op="list_code_change_lists",
                     save_op="save_code_change_list", for_whom="reference data owner", marks=MARKS,
                     proposals=PROPOSALS, item_words="a code", model_name="CodeChangeList",
                     unchanged="Every code list and every table is unchanged.")
