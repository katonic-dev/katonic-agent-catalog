"""Privacy, the AI inventory part: the inventory record rules RX-AN-1 to RX-AN-5 and the AI systems found with no
inventory record.

Two reads serve AI System Inventory Record. The question gives the passages of the sources a system was found in
(procurement lines Q, the cloud agent registry G, project documents J, survey answers V), and asks for the passage
that gives each field of the record: the purpose, the owner, the data and the vendor. The review takes the model's
answer and measures each pick: one of the passages or not, and its words in it or not. It checks the owner against the
register, personal data against the processing records of the system it runs in, and the vendor against the
third-party register. Nothing here writes the inventory.
"""

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_register import employee_of, named
from .picking import choices, measure_pick, parsed
from .shared import draft_operations, received_only, worked

MARKS = ("proposed", "check the words", "not a choice", "none found", "owner unknown", "no processing record",
         "no vendor record")
PROPOSALS = ("for the AI governance lead, a pick is missing or not one of the passages: write the record by hand",
             "for the AI governance lead, check the words a pick rests on, then the record",
             "for the AI governance lead, the owner named is not in the register: find who runs the system",
             "for the AI governance lead, the system uses personal data with no processing record: ask the data "
             "protection officer",
             "for the AI governance lead, the vendor is not in the third-party register: start a third-party intake",
             "for the AI governance lead, the sources give no passage for a field: ask the business unit",
             "for the AI governance lead, every field has a source: read the record and accept it into the inventory")
DRAFTS = {"record_drafts": "inventory_records"}
ITEMS = {"purpose": ("RX-AN-1", "Purpose", "Which passage says what the system does?"),
         "owner": ("RX-AN-2", "Owner", "Which passage names the person who runs the system?"),
         "data": ("RX-AN-3", "Data", "Which passage says what data the system uses?"),
         "vendor": ("RX-AN-4", "Vendor", "Which passage names the vendor, or says it is built in house?")}
WHERE = {"Q": "a procurement line", "G": "an entry of the cloud agent registry", "J": "a project document",
         "V": "a survey answer"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def found_or_404(ident: str) -> dict:
        r = d().get("pv_ai_found", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("AI system found", ident.strip().upper(),
                            "The privacy system holds no AI system found with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return r

    def passages(r: dict) -> list:
        return [{**s, "where": WHERE[s["label"][0]]} for s in r["sources"]]

    def question_of(r: dict) -> dict:
        listed = choices(passages(r))
        return {"found": r["id"], "name_as_found": r["name_as_found"],
                "items": [{"item": i, "ask": f"{ask} Where no passage does, answer none.", "choices": listed}
                          for i, (_, _, ask) in ITEMS.items()]}

    def covered(system_id) -> list:
        return [p["id"] for p in d().get("pv_processing_records", {}).values() if system_id in p["system_ids"]]

    def judge_for(r: dict, item: str):
        def check(p: dict):
            f = p.get("facts", {})
            if item == "owner" and f.get("owner_id") and employee_of(d(), f["owner_id"]) is None:
                return ("owner unknown", f"{p['label']} names {f['owner_id']} as the owner, whom the register does not "
                                         "hold (RX-AN-2).")
            if item == "data" and f.get("personal") and not covered(r["system_id"]):
                return ("no processing record", f"{p['label']} shows personal data, and no processing record covers "
                                                f"{r['system_id']}, the system it runs in (RX-AN-3).")
            vendor = f.get("vendor")
            if item == "vendor" and vendor and vendor != "in house" and vendor not in {
                    v["name"] for v in d().get("tp_parties", {}).values()}:
                return ("no vendor record", f"{p['label']} names {vendor}, which the third-party register does not "
                                            "hold (RX-AN-4).")
            return None
        return check

    def whole(r: dict, answer: str) -> dict:
        picks = parsed(answer)
        rows = [measure_pick(rule, title, picks, item, passages(r), r["id"], ok_mark="proposed",
                             none_mark="none found",
                             none_sentence=f"The answer says no source gives the {title.lower()}: the business unit is "
                                           f"asked ({rule}).",
                             judge=judge_for(r, item))
                for item, (rule, title, _) in ITEMS.items()]
        system = d().get("pv_systems", {}).get(r["system_id"], {})
        records = covered(r["system_id"])
        facts = [("found", r["id"]), ("name as found", r["name_as_found"]),
                 ("runs in", f"{r['system_id']} {system.get('name', '')}".strip()),
                 ("processing records of that system", ", ".join(records) if records else "none"),
                 ("found on", long_date(r["found_on"])), ("sources", str(len(r["sources"]))),
                 ("inventory", "no record held"),
                 ("acceptance (RX-AN-5)", "by the AI governance lead"), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system writes nothing in the inventory: the AI governance lead accepts each record.")}

    @reg(app, "get", "/ai-inventory/rules", "get_inventory_record_rules", "Get the inventory record rules",
         "Read the AI inventory record rules RX-AN-1 to RX-AN-5, each with its id, title and words: the purpose, the "
         "owner, the data, the vendor, and that the AI governance lead accepts each record. It writes nothing.")
    def get_inventory_record_rules():
        return listing(list(d().get("pv_inventory_rules", {}).values()),
                       sentence="The AI inventory record rules are RX-AN-1 to RX-AN-5.")

    @reg(app, "get", "/ai-inventory/found", "list_ai_systems_found", "List the AI systems found with no record",
         "List the AI systems found with no inventory record: id, name_as_found, system_id, found_on and status. No "
         "filter. It reads only.")
    def list_ai_systems_found():
        items = [{k: v for k, v in f.items() if k in ("id", "name_as_found", "system_id", "found_on", "status")}
                 for f in d().get("pv_ai_found", {}).values()]
        return listing(items, sentence=f"The privacy system holds {len(items)} AI systems found with no record.")

    fid_p = Path(..., description="The id of the AI system found, for example RXAD-9201.")

    @reg(app, "get", "/ai-inventory/found/{found_id}/question", "get_inventory_record_question",
         "Get the question of one AI system found",
         "Read one AI system found with no inventory record, in one call, with its question. First the system as "
         "found: the name, the system it runs in, the day found and the passages of its sources, each with its label "
         "and words. Then, under added_by_the_company: the day of the review and the question: the id, the name as "
         "found, and four items (purpose, owner, data, vendor), each with what is asked and the closed list of the "
         "passages: procurement lines Q, registry entries G, project documents J and survey answers V. The read "
         "changes nothing. An id the system does not hold answers 404 with the id written out.")
    def get_inventory_record_question(found_id: str = fid_p):
        r = found_or_404(found_id)
        return {**received_only(r, DRAFTS), "added_by_the_company": {
            "day_of_the_review": long_date(st.settings.company_today.isoformat()), "question": question_of(r)}}

    @reg(app, "get", "/ai-inventory/found/{found_id}/review", "get_inventory_record_review",
         "Get one AI system found with an answer measured",
         "Read one AI system found whole, in one call, with an answer to its question measured. The answer is one JSON "
         'object, {"picks": [{"item": "owner", "choice": "G1", "quote": "words of that passage"}, ...]}, one pick for '
         'each of purpose, owner, data and vendor; "none" as the choice says no passage does. First the system as '
         "found. Then, under added_by_the_company: the day of the review; the facts the reply opens with (found, name "
         "as found, runs in, the processing records of that system, found on, sources, inventory, acceptance, status); "
         "and measures, one for each rule RX-AN-1 to RX-AN-4 in order, each with a standing in the words of the marks "
         "(proposed, check the words, not a choice, none found, owner unknown, no processing record, no vendor "
         "record), a sentence and a source. The owner, the processing records and the vendor are checked by the "
         "system. The read changes nothing and writes nothing in the inventory. An answer that is not one JSON object "
         "with a list of picks answers 422. An id the system does not hold answers 404 with the id written out.")
    def get_inventory_record_review(found_id: str = fid_p,
                                    answer: str = Query(..., description='The answer as JSON text, for example '
                                                                         '{"picks": [{"item": "owner", "choice": "G1", '
                                                                         '"quote": "run by Idris Kellaway"}]}.')):
        return whole(found_or_404(found_id), answer)

    draft_operations(app, st, path="/ai-inventory/found/{found_id}/records", id_name="found_id",
                     id_example="RXAD-9201", record_or_404=found_or_404, field="record_drafts",
                     label="inventory_records", what="inventory record", list_op="list_inventory_records",
                     save_op="save_inventory_record", for_whom="AI governance lead", marks=MARKS, proposals=PROPOSALS,
                     item_words="a field of the record", model_name="InventoryRecord",
                     unchanged="The AI inventory is unchanged; no record is accepted.")
