"""Privacy, the records part: the records rules RX-PR-1 to RX-PR-5, the data maps, the records of processing and the
update checks. One read gives the whole check: one line for each system of the scope, with the records that name it,
a retired system still named, a system holding personal data with no record, or a vendor that processes its personal
data missing from the records. Nothing here changes a record.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .shared import draft_operations, join, measure, plural, received_only, worked

MARKS = ("retired system", "no record", "processor missing", "up to date")
PROPOSALS = ("for the data protection officer, a record names a retired system: decide whether to change or close the "
             "record",
             "for the system owner, a system holds personal data with no record of processing: draft one for the data "
             "protection officer",
             "for the data protection officer, a vendor that processes personal data is missing from a record: decide "
             "whether to add it",
             "for the data protection officer, every record of the scope is up to date: nothing to change")
DRAFTS = {"check_drafts": "processing_records_checks"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def check_or_404(ident: str) -> dict:
        r = d().get("pv_update_checks", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("update check", ident.strip().upper(),
                            "The privacy and AI governance system holds no update check with that id. Nothing else was "
                            "looked up and nothing was saved.")
        return r

    def vendor(v: str) -> str:
        p = d()["tp_parties"].get(v)
        return f"{v} {p['name']}" if p else v

    def one(s: dict) -> dict | None:
        m = next(x for x in d()["pv_data_maps"].values() if x["system_id"] == s["id"])
        records = sorted((r for r in d()["pv_processing_records"].values() if s["id"] in r["system_ids"]),
                         key=lambda r: r["id"])
        named_in = "; ".join(f"{r['id']} {r['purpose']}" for r in records)
        if s["status"] == "retired":
            if not records:
                return None
            return measure(s["id"], s["name"], "retired system",
                           f"{s['name']}, retired. Still named in {named_in} (RX-PR-2).", m["id"])
        if not m["personal_data"]:
            return None
        head = (f"{s['name']}, in use. Its data map holds {join(m['personal_data'])} of {m['whose']}"
                + (f", processed by {join([vendor(v) for v in m['vendor_ids']])}." if m["vendor_ids"] else "."))
        if not records:
            return measure(s["id"], s["name"], "no record", f"{head} No record of processing names it (RX-PR-1).", m["id"])
        named = {v for r in records for v in r["processor_ids"]}
        missing = [v for v in m["vendor_ids"] if v not in named]
        if missing:
            return measure(s["id"], s["name"], "processor missing",
                           f"{head} Named in {named_in}, which does not name the processor {join([vendor(v) for v in missing])} "
                           "(RX-PR-3).", m["id"], missing=missing)
        return measure(s["id"], s["name"], "up to date", f"{head} Named in {named_in} (RX-PR-1).", m["id"])

    def whole(c: dict) -> dict:
        systems = [d()["pv_systems"][s] for s in c["system_ids"]]
        measures = [x for x in (one(s) for s in systems) if x]
        none_held = [s["id"] for s in systems if s["status"] != "retired" and not next(
            m for m in d()["pv_data_maps"].values() if m["system_id"] == s["id"])["personal_data"]]
        facts = [("update check", f"{c['id']} {c['title']}"), ("systems in the scope", str(len(systems))),
                 ("measured", str(len(measures))),
                 ("no personal data on the data map, so no record needed (RX-PR-4)", join(none_held) if none_held
                  else "none"), ("status", c["status"])]
        return {**received_only(c, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system changes no record: the data protection officer approves every change.")}

    @reg(app, "get", "/records/rules", "get_records_rules", "Get the records of processing rules",
         "Read the records of processing rules RX-PR-1 to RX-PR-5, each with its id, title and words: a record for "
         "each system, no retired system, every processor named, no personal data, and that the data protection officer "
         "approves. It changes nothing.")
    def get_records_rules():
        return listing(list(d().get("pv_records_rules", {}).values()),
                       sentence="The records of processing rules are RX-PR-1 to RX-PR-5.")

    @reg(app, "get", "/processing-records", "list_processing_records", "List the records of processing",
         "List the records of processing: id, purpose, system_ids, processor_ids, owner_id and last_reviewed_on. No "
         "filter. It reads only.")
    def list_processing_records():
        items = list(d().get("pv_processing_records", {}).values())
        return listing(items, sentence=f"The system holds {plural(len(items), 'record of processing', 'records of processing')}.")

    @reg(app, "get", "/data-maps", "list_data_maps", "List the data maps",
         "List the data maps, one for each system: id, system_id, the personal data it holds, whose it is, and the "
         "vendor_ids that process it. No filter. It reads only.")
    def list_data_maps():
        items = list(d().get("pv_data_maps", {}).values())
        return listing(items, sentence=f"The system holds {plural(len(items), 'data map')}.")

    cid_p = Path(..., description="The update check's id, for example RXPU-9101.")

    @reg(app, "get", "/records-checks/{records_check_id}/review", "get_records_check_review",
         "Get one update check of the records with every system measured",
         "Read one update check of the records of processing whole, in one call, with every system of its scope "
         "measured. First the check as opened: its title and its systems. Then, under added_by_the_company: the day of "
         "the review; the facts the reply opens with (update check, systems in the scope, measured, systems with no "
         "personal data, status); and measures, one for each system that holds personal data or is retired and still "
         "named, each with a standing in the words of the marks (retired system, no record, processor missing, up to "
         "date), a sentence with the personal data on its data map, its vendors and the records that name it, and a "
         "source. The read changes no record. An id the system does not hold answers 404 with the id written out.")
    def get_records_check_review(records_check_id: str = cid_p):
        return whole(check_or_404(records_check_id))

    draft_operations(app, st, path="/records-checks/{records_check_id}/drafts", id_name="records_check_id",
                     id_example="RXPU-9101", record_or_404=check_or_404, field="check_drafts",
                     label="processing_records_checks", what="processing records check",
                     list_op="list_processing_records_checks", save_op="save_processing_records_check",
                     for_whom="data protection officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a system of the scope", model_name="ProcessingRecordsCheck",
                     unchanged="The records of processing and the data maps are unchanged; no record is changed.")
