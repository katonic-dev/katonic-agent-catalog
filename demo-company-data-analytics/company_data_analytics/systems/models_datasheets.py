"""Model operations, the datasheets part: the datasheet rules DT-DH-1 to DT-DH-7, the training data sets and the
datasheet requests. One read gives each field of a training data set's datasheet filled from the set and the data
catalogue, or marked blank where the records are silent. Nothing here publishes a datasheet or changes a data set.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("on file", "blank", "personal data", "no personal data")
PROPOSALS = ("for the data set owner, fill each blank field before the datasheet is published",
             "for the data set owner, confirm with the privacy steward that the permitted uses cover the personal data",
             "for the data set owner, read the datasheet and publish it")
DRAFTS = {"datasheet_drafts": "datasheets"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("mo_datasheet_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("datasheet request", ident.strip().upper(),
                            "The model operations system holds no datasheet request with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def personal(ts: dict) -> list:
        """(column, table) of each column of the set the catalogue holds as personal in a table of the set."""
        found = []
        for tid in ts["tables"]:
            t = d().get("ca_tables", {}).get(tid, {})
            for c in t.get("columns", []):
                if c["personal"] and c["name"] in ts["columns"]:
                    found.append((c["name"], tid))
        return found

    def field(rule: str, title: str, value, blank_words: str, source: str) -> dict:
        if value:
            return measure(rule, title, "on file", value, source)
        return measure(rule, title, "blank", blank_words, source)

    def whole(r: dict) -> dict:
        ts = d()["mo_training_sets"][r["training_set_id"]]
        sid = ts["id"]
        used_by = [e["id"] for e in d().get("mo_registry", {}).values() if e["training_set_id"] == sid]
        rows = [field("DT-DH-1", "Motivation", ts["permitted_uses"],
                      f"The training data set {sid} holds no permitted uses.", sid),
                measure("DT-DH-2", "Composition", "on file",
                        f"{ts['rows']:,} rows from {long_date(ts['period_from'])} to {long_date(ts['period_to'])}, "
                        f"from {join(ts['tables'])}, with the columns {join(ts['columns'])}.", sid),
                field("DT-DH-3", "Collection", ts["collection"],
                      f"The training data set {sid} holds no word on how the data was collected.", sid),
                field("DT-DH-4", "Known gaps", ts["known_gaps"],
                      f"The training data set {sid} holds no known gaps, not even none known.", sid)]
        found = personal(ts)
        if found:
            rows.append(measure("DT-DH-5", "Personal data", "personal data",
                                "The classification register holds "
                                + join(f"{c} of {t}" for c, t in found) + " as personal.", "classification register"))
        else:
            rows.append(measure("DT-DH-5", "Personal data", "no personal data",
                                "The classification register holds no column of the set as personal.",
                                "classification register"))
        rows.append(measure("DT-DH-6", "Owner", "on file", f"{named(d(), ts['owner_id'])}.", sid))
        blank = sum(1 for x in rows if x["standing"] == "blank")
        facts = [("request", r["id"]), ("training data set", f"{sid} {ts['name']}"),
                 ("used by", join(used_by) if used_by else "no registry entry"),
                 ("fields", f"{len(rows)}, {blank} blank"), ("opened", long_time(r["opened_at"])),
                 ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system publishes no datasheet and fills no blank: the data set owner decides.")}

    @reg(app, "get", "/datasheet-requests/rules", "get_datasheet_rules", "Get the rules of a training data datasheet",
         "Read the rules of a training data datasheet, DT-DH-1 to DT-DH-7, each with its id, title and words: "
         "motivation, composition, collection, known gaps, personal data, owner and decision. It judges no request.")
    def get_datasheet_rules():
        return listing(list(d().get("mo_datasheet_rules", {}).values()),
                       sentence="The rules of a training data datasheet are DT-DH-1 to DT-DH-7.")

    @reg(app, "get", "/training-data-sets", "list_training_data_sets", "List the training data sets",
         "List the training data sets: id, name, owner_id, tables, columns, period_from, period_to, rows, collection, "
         "known_gaps and permitted_uses, each None where the records are silent. No filter. It reads only.")
    def list_training_data_sets():
        items = list(d().get("mo_training_sets", {}).values())
        return listing(items, sentence=f"The system holds {len(items)} training data sets.")

    rid_p = Path(..., description="The datasheet request's id, for example DTDH-601.")

    @reg(app, "get", "/datasheet-requests/{datasheet_request_id}/review", "get_datasheet_request",
         "Get one datasheet request with each field of the datasheet filled or marked blank",
         "Read one datasheet request whole, in one call. First the request as opened: its training data set, when and "
         "its status. Then, under added_by_the_company: the day of the review; the facts the reply opens with (request, "
         "training data set, used by, fields, opened, status); and measures, one for each field of the datasheet in "
         "order (motivation, composition, collection, known gaps, personal data, owner), each with the rule as the item, "
         "the field as the title, a standing in the words of the marks (on file, blank, personal data, no personal "
         "data), a sentence and a source. Personal data is the classification register's. The read changes nothing. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_datasheet_request(datasheet_request_id: str = rid_p):
        return whole(request_or_404(datasheet_request_id))

    draft_operations(app, st, path="/datasheet-requests/{datasheet_request_id}/datasheets",
                     id_name="datasheet_request_id", id_example="DTDH-601",
                     record_or_404=request_or_404, review_of=whole,
                     field="datasheet_drafts", label="datasheets", what="training data datasheet",
                     list_op="list_datasheets", save_op="save_datasheet", for_whom="data set owner", marks=MARKS,
                     proposals=PROPOSALS, item_words="a field of the datasheet", model_name="Datasheet",
                     unchanged="The training data set and every table are unchanged; no datasheet is published.")
