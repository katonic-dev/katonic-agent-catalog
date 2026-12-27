"""Data warehouse, the scans part: the personal data rules DT-PD-1 to DT-PD-4, the patterns and the field scans. One
read gives each column of a new or changed table measured against the personal data patterns and the classification
register: classified, not classified, or matching no pattern. Nothing here classifies a column or changes the register.
"""

import re

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import table_words
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, measure, received_only, worked

MARKS = ("classified", "not classified", "no pattern")
PROPOSALS = ("for the privacy steward, confirm whether each column not classified is personal data",
             "for the privacy steward, nothing to confirm: every column that matches a pattern is classified")
DRAFTS = {"field_drafts": "field_check_lists"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def scan_or_404(ident: str) -> dict:
        s = d().get("wh_field_scans", {}).get(ident.strip().upper())
        if s is None:
            raise not_found("field scan", ident.strip().upper(),
                            "The data warehouse holds no field scan with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return s

    def pattern_of(column: dict) -> tuple | None:
        """(pattern, how it matched) of the first pattern the column matches, or None."""
        for p in d().get("wh_field_patterns", {}).values():
            if p["matched_by"] == "name" and column["name"] in p["match"]:
                return p["id"], f"its name is one used for a {p['id']}"
            if p["matched_by"] == "values" and column["samples"] and all(re.match(p["match"], v)
                                                                          for v in column["samples"]):
                article = "an" if p["id"][0] in "aeiou" else "a"
                return p["id"], (f"every one of its {len(column['samples'])} sampled values has the form of {article} "
                                 f"{p['id']}")
        return None

    def whole(s: dict) -> dict:
        t = d()["ca_tables"][s["table_id"]]
        register = {c["name"]: c for c in t["columns"]}
        rows = []
        for c in s["columns"]:
            found = pattern_of(c)
            held = register.get(c["name"])
            if found is None:
                rows.append(measure(c["name"], "column", "no pattern",
                                    f"{c['name']} matches no personal data pattern.", s["id"]))
                continue
            pattern, how = found
            if held and held["personal"]:
                rows.append(measure(c["name"], "column", "classified",
                                    f"{c['name']} matches the {pattern} pattern: {how}. The classification "
                                    f"register holds it as personal.", s["id"], pattern=pattern))
            else:
                where = ("the classification register holds it, but not as personal" if held else
                         "the classification register does not hold it: the column is new")
                rows.append(measure(c["name"], "column", "not classified",
                                    f"{c['name']} matches the {pattern} pattern: {how}. {where[0].upper()}"
                                    f"{where[1:]}.", s["id"], pattern=pattern))
        facts = [("scan", s["id"]), ("table", f"{table_words(d(), t['id'])}, classified {t['classification']}"),
                 ("why scanned", s["why"]), ("owner", named(d(), t["owner_id"])),
                 ("columns scanned", str(len(s["columns"]))), ("scanned", long_time(s["scanned_at"])),
                 ("privacy steward", named(d(), s["steward_id"])), ("status", s["status"])]
        return {**received_only(s, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system classifies no column and changes no register: the privacy steward confirms.")}

    @reg(app, "get", "/field-scans/rules", "get_field_rules", "Get the rules of a personal data field check",
         "Read the rules of a personal data field check, DT-PD-1 to DT-PD-4, each with its id, title and words: "
         "patterns, classified, not classified and no pattern. It judges no scan.")
    def get_field_rules():
        return listing(list(d().get("wh_field_rules", {}).values()),
                       sentence="The rules of a personal data field check are DT-PD-1 to DT-PD-4.")

    @reg(app, "get", "/field-patterns", "list_field_patterns", "List the personal data patterns",
         "List the personal data patterns: id (the pattern's name), matched_by (name or values) and match (the column "
         "names, or the regular expression every sampled value matches). No filter. It reads only.")
    def list_field_patterns():
        items = list(d().get("wh_field_patterns", {}).values())
        return listing(items, sentence=f"The warehouse holds {len(items)} personal data patterns.")

    sid_p = Path(..., description="The field scan's id, for example DTPF-401.")

    @reg(app, "get", "/field-scans/{field_scan_id}/review", "get_field_scan_review",
         "Get one field scan with each column measured against the patterns and the register",
         "Read one field scan whole, in one call. First the scan as made: its table, why it was scanned, when, its "
         "privacy steward and its status, and each column with a few sampled values. Then, under added_by_the_company: "
         "the day of the review; the facts the reply opens with (scan, table, why scanned, owner, columns scanned, "
         "scanned, privacy steward, status); and measures, one for each column in order, each with the column's name as "
         "the item, a title, a standing in the words of the marks (classified, not classified, no pattern), a sentence "
         "with the pattern matched and what the classification register holds, and a source. What the privacy steward "
         "decided on a column is in column_decisions, once there is a decision. The read changes "
         "nothing. An id the system does not hold answers 404 with the id written out.")
    def get_field_scan_review(field_scan_id: str = sid_p):
        return whole(scan_or_404(field_scan_id))

    draft_operations(app, st, path="/field-scans/{field_scan_id}/check-lists", id_name="field_scan_id",
                     id_example="DTPF-401", record_or_404=scan_or_404, review_of=whole, field="field_drafts",
                     label="field_check_lists", what="personal data field check", list_op="list_field_check_lists",
                     save_op="save_field_check_list", for_whom="privacy steward", marks=MARKS, proposals=PROPOSALS,
                     item_words="a column", model_name="FieldCheckList",
                     unchanged="No column is classified and the register is unchanged.")
