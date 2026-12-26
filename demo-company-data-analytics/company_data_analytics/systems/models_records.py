"""Model operations, the records part: the model record rules DT-MR-1 to DT-MR-6, the registry entries with their
training data sets and evaluations, and the model record requests. One read gives each field of a model record filled
from the registry, or marked blank where the registry lacks it. The part models_decisions signs a
record; nothing here changes the registry.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("on file", "blank")
PROPOSALS = ("for the model owner, fill each blank field before signing the record",
             "for the model owner, read the record and sign it")
DRAFTS = {"record_drafts": "model_records"}


def number(v) -> str:
    return f"{v:,}" if isinstance(v, int) else f"{v:.2f}"


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("mo_record_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("model record request", ident.strip().upper(),
                            "The model operations system holds no model record request with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def whole(r: dict) -> dict:
        e = d()["mo_registry"][r["entry_id"]]
        m = d().get("mo_models", {}).get(e["model_id"], {})
        rows = []
        if e["intended_use"]:
            rows.append(measure("DT-MR-1", "Intended use", "on file", e["intended_use"], e["id"]))
        else:
            rows.append(measure("DT-MR-1", "Intended use", "blank",
                                f"The registry entry {e['id']} holds no intended use.", e["id"]))
        ts = d().get("mo_training_sets", {}).get(e["training_set_id"] or "")
        if ts:
            rows.append(measure("DT-MR-2", "Training data", "on file",
                                f"{ts['id']} {ts['name']}: {ts['rows']:,} rows from {long_date(ts['period_from'])} to "
                                f"{long_date(ts['period_to'])}, from {join(ts['tables'])}, owned by "
                                f"{named(d(), ts['owner_id'])}.", ts["id"]))
        else:
            rows.append(measure("DT-MR-2", "Training data", "blank",
                                f"The registry entry {e['id']} names no training data set the registry holds.", e["id"]))
        evals = [v for v in d().get("mo_evaluations", {}).values() if v["entry_id"] == e["id"]]
        for n, seg in enumerate(e["segments"], start=1):
            hit = [v for v in evals if v["segment"] == seg]
            if hit:
                v = hit[0]
                rows.append(measure(f"DT-MR-3.{n}", f"Metrics, {seg}", "on file",
                                    f"The {v['measure']} on the {seg} segment is {number(v['value'])}, over "
                                    f"{v['rows']:,} rows ({v['id']}).", v["id"]))
            else:
                rows.append(measure(f"DT-MR-3.{n}", f"Metrics, {seg}", "blank",
                                    f"No evaluation of {e['id']} on the {seg} segment is on file.", e["id"]))
        if e["limits"]:
            rows.append(measure("DT-MR-4", "Limits", "on file", e["limits"], e["id"]))
        else:
            rows.append(measure("DT-MR-4", "Limits", "blank", f"The registry entry {e['id']} holds no limits.", e["id"]))
        if e["owner_id"]:
            rows.append(measure("DT-MR-5", "Owner", "on file", f"{named(d(), e['owner_id'])}.", e["id"]))
        else:
            rows.append(measure("DT-MR-5", "Owner", "blank", f"The registry entry {e['id']} names no owner.", e["id"]))
        blank = sum(1 for x in rows if x["standing"] == "blank")
        facts = [("request", r["id"]), ("model", f"{e['model_id']} {m.get('name', '')} {e['version']}"),
                 ("registry entry", e["id"]), ("fields", f"{len(rows)}, {blank} blank"),
                 ("opened", long_time(r["opened_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system signs no record and fills no blank: the model owner decides.")}

    @reg(app, "get", "/model-record-requests/rules", "get_model_record_rules", "Get the rules of a model record",
         "Read the rules of a model record, DT-MR-1 to DT-MR-6, each with its id, title and words: intended use, "
         "training data, metrics, limits, owner and decision. It judges no request.")
    def get_model_record_rules():
        return listing(list(d().get("mo_record_rules", {}).values()),
                       sentence="The rules of a model record are DT-MR-1 to DT-MR-6.")

    @reg(app, "get", "/model-registry", "list_registry_entries", "List the model registry entries",
         "List the model registry entries: id, model_id, version, owner_id, intended_use, limits, training_set_id, "
         "segments and record_signed_on, each None where the registry lacks it. No filter. It reads only.")
    def list_registry_entries():
        items = list(d().get("mo_registry", {}).values())
        return listing(items, sentence=f"The registry holds {len(items)} entries.")

    rid_p = Path(..., description="The model record request's id, for example DTMD-701.")

    @reg(app, "get", "/model-record-requests/{record_request_id}/review", "get_model_record_request",
         "Get one model record request with each field of the record filled or marked blank",
         "Read one model record request whole, in one call. First the request as opened: its registry entry, when, "
         "its status and, once signed, the decision. Then, under "
         "added_by_the_company: the day of the review; the facts the reply opens with (request, "
         "model, registry entry, fields, opened, status); and measures, one for each field of the record in order "
         "(intended use, training data, one metrics field for each segment the entry expects, numbered DT-MR-3.1 on, "
         "limits, owner), each with "
         "the rule as the item, the field as the title, a standing in the words of the marks (on file, blank), a "
         "sentence with the registry's words and a source. The read changes nothing. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_model_record_request(record_request_id: str = rid_p):
        return whole(request_or_404(record_request_id))

    draft_operations(app, st, path="/model-record-requests/{record_request_id}/model-records",
                     id_name="record_request_id", id_example="DTMD-701", record_or_404=request_or_404, review_of=whole,
                     field="record_drafts", label="model_records", what="model record", list_op="list_model_records",
                     save_op="save_model_record", for_whom="model owner", marks=MARKS, proposals=PROPOSALS,
                     item_words="a field of the record", model_name="ModelRecord",
                     unchanged="The registry and the model are unchanged; no record is signed.")
