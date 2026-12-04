"""Third-party risk, the register part: the register rules RX-RI-1 to RX-RI-4, the function map, the entity identifiers,
the ICT service contracts and the batches of the register of information. One read gives the whole batch: one line
for each contract, with the draft register row and any data-quality exception, and the concentration view of the
whole register. Nothing here submits the register or changes a contract.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("not in the vendor master", "missing identifier", "unmapped function", "ready")
PROPOSALS = ("for the third-party risk analyst, a provider is not in the vendor master: have it onboarded or the "
             "contract corrected before the row is used",
             "for the third-party risk analyst, ask the provider for its entity identifier",
             "for the third-party risk analyst, map the contract to a function with its owner",
             "for the third-party risk analyst, every row of the batch is ready: check the rows and the concentration "
             "view")
DRAFTS = {"batch_drafts": "register_batches"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def batch_or_404(ident: str) -> dict:
        r = d().get("tp_register_preparations", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("register batch", ident.strip().upper(),
                            "The third-party risk system holds no batch of the register of information with that id. "
                            "Nothing else was looked up and nothing was saved.")
        return r

    def concentration() -> list:
        """(third party, its critical functions) for each provider that supports more than one, across the register."""
        by: dict = {}
        for c in d()["tp_ict_contracts"].values():
            f = d()["tp_functions"].get(c["function_id"] or "")
            if c["third_party_id"] and f and f["criticality"] == "critical":
                by.setdefault(c["third_party_id"], set()).add(f["id"])
        return [(v, sorted(fs)) for v, fs in sorted(by.items()) if len(fs) > 1]

    def one(c: dict) -> dict:
        v = d()["tp_parties"].get(c["third_party_id"] or "")
        ident = next((e["identifier"] for e in d()["tp_entity_identifiers"].values()
                      if e["third_party_id"] == c["third_party_id"]), None)
        f = d()["tp_functions"].get(c["function_id"] or "")
        provider = f"{v['id']} {v['name']}" if v else c["provider_name"]
        row = (f"Draft row: {c['id']}, {c['service']}, from {provider}"
               + (f" (entity identifier {ident})" if ident else "")
               + (f", supporting {f['id']} {f['name']}, {f['criticality']}" if f else "")
               + f", since {long_date(c['started_on'])}.")
        if v is None:
            return measure(c["id"], c["service"], "not in the vendor master",
                           f"{row} The provider, {c['provider_name']}, is not a third party of the vendor master "
                           "(RX-RI-1).", c["id"])
        gaps = []
        if not ident:
            gaps.append(("missing identifier", f"No entity identifier is on file for {v['id']} {v['name']} (RX-RI-2)."))
        if not f:
            gaps.append(("unmapped function", "The contract is mapped to no function of the function map (RX-RI-3)."))
        if gaps:
            return measure(c["id"], c["service"], gaps[0][0], " ".join([row] + [g[1] for g in gaps]), c["id"])
        return measure(c["id"], c["service"], "ready", f"{row} The row is complete.", c["id"])

    def whole(r: dict) -> dict:
        measures = [one(d()["tp_ict_contracts"][c]) for c in r["contract_ids"]]
        exceptions = sum(1 for x in measures if x["standing"] != "ready")
        view = "; ".join(f"{v} {d()['tp_parties'][v]['name']} supports {len(fs)} critical functions ({', '.join(fs)})"
                         for v, fs in concentration()) or "no provider supports more than one critical function"
        facts = [("contracts in the batch", str(len(measures))),
                 ("data-quality exceptions", str(exceptions) if exceptions else "none"),
                 ("concentration view (RX-RI-4)", view), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, measures,
            decision_note="The system submits no register and changes no contract: the third-party risk analyst "
                          "decides.")}

    @reg(app, "get", "/register-of-information/rules", "get_register_rules", "Get the register of information rules",
         "Read the register of information rules RX-RI-1 to RX-RI-4, each with its id, title and words: the vendor "
         "master, the entity identifier, the function map and the concentration view. It submits nothing.")
    def get_register_rules():
        return listing(list(d().get("tp_register_rules", {}).values()),
                       sentence="The register of information rules are RX-RI-1 to RX-RI-4.")

    @reg(app, "get", "/ict-contracts", "list_ict_contracts", "List the ICT service contracts",
         "List the contracts for ICT services: id, the provider (third_party_id, or provider_name where it is not in "
         "the vendor master), service, function_id and started_on. No filter. It reads only.")
    def list_ict_contracts():
        items = list(d().get("tp_ict_contracts", {}).values())
        return listing(items, sentence=f"The system holds {plural(len(items), 'ICT service contract')}.")

    @reg(app, "get", "/functions", "list_functions", "List the function map",
         "List the functions of the company's function map: id, name and criticality (critical or important). No "
         "filter. It reads only.")
    def list_functions():
        items = list(d().get("tp_functions", {}).values())
        return listing(items, sentence=f"The function map holds {plural(len(items), 'function')}.")

    bid_p = Path(..., description="The register batch's id, for example RXRI-8101.")

    @reg(app, "get", "/register-batches/{register_batch_id}/review", "get_register_batch_review",
         "Get one batch of the register of information with every contract measured",
         "Read one batch of the register of information whole, in one call, with every contract measured. First the "
         "batch as opened: the day and the contracts it covers. Then, under added_by_the_company: the day of the "
         "review; the facts the reply opens with (contracts in the batch, data-quality exceptions, the concentration "
         "view of the whole register, status); and measures, one for each contract in the batch's order, each with a "
         "standing in the words of the marks (not in the vendor master, missing identifier, unmapped function, ready), "
         "a sentence with the draft register row and the exception, if any, and a source. The read submits nothing. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_register_batch_review(register_batch_id: str = bid_p):
        return whole(batch_or_404(register_batch_id))

    draft_operations(app, st, path="/register-batches/{register_batch_id}/drafts", id_name="register_batch_id",
                     id_example="RXRI-8101", record_or_404=batch_or_404, field="batch_drafts",
                     label="register_batches", what="register of information batch", list_op="list_register_batches",
                     save_op="save_register_batch", for_whom="third-party risk analyst", marks=MARKS,
                     proposals=PROPOSALS, item_words="a contract of the batch", model_name="RegisterBatch",
                     unchanged="The contracts, the vendor master and the function map are unchanged; the register is "
                               "not submitted.")
