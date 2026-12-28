"""Data catalogue, the data products part: the data product specification rules DT-PS-1 to DT-PS-7, the refresh history
of each table and the data product specification requests. One read gives the product's schema, service level,
quality checks, consumers, permitted uses and owner, each measured. Nothing here publishes a specification or changes
a table.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_register import named
from .shared import draft_operations, join, measure, received_only, worked

MARKS = ("certified", "not certified", "met", "missed", "checked", "no check", "on file")
PROPOSALS = ("for the domain owner, settle each point marked before the specification is published",
             "for the domain owner, read the specification and publish it")
DRAFTS = {"product_drafts": "product_specifications"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def request_or_404(ident: str) -> dict:
        r = d().get("ca_product_requests", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("data product request", ident.strip().upper(),
                            "The data catalogue holds no data product specification request with that id. Nothing else "
                            "was looked up and nothing was saved.")
        return r

    def whole(r: dict) -> dict:
        tables = [d()["ca_tables"][t] for t in r["table_ids"]]
        dom = d()["ca_domains"][r["domain_id"]]
        rows = []
        schema = "; ".join(f"{t['id']} {t['name']}, {t['classification']}, with {join(c['name'] for c in t['columns'])}"
                           for t in tables)
        uncert = [t["id"] for t in tables if not t["certified"]]
        rows.append(measure("DT-PS-1", "Schema", "not certified" if uncert else "certified",
                            f"{schema}. " + (f"Not certified: {join(uncert)}." if uncert else "Every table is certified."),
                            join(r["table_ids"])))
        hist = {h["table_id"]: h for h in d().get("ca_product_refreshes", {}).values()}
        want = r["proposed_on_time"]
        parts, short = [], []
        for t in tables:
            h = hist.get(t["id"])
            if h is None:
                parts.append(f"{t['id']} ({t['refresh']}) has no refresh history")
                short.append(t["id"])
                continue
            parts.append(f"{t['id']} ({t['refresh']}) on time on {h['on_time']} of {h['of_days']} days")
            if h["on_time"] < want:
                short.append(t["id"])
        rows.append(measure("DT-PS-2", "Service level", "missed" if short else "met",
                            f"Proposed: each table on time on at least {want} of 30 days. " + "; ".join(parts) + ". "
                            + (f"Below the proposed level: {join(short)}." if short else
                               "Every table meets the proposed level."), "refresh history"))
        mons = d().get("pi_monitors", {}).values()
        tests = d().get("pi_model_tests", {}).values()
        parts, bare = [], []
        for t in tables:
            m = [x["id"] for x in mons if x["table_id"] == t["id"]]
            ts = [x["id"] for x in tests if x["table_id"] == t["id"]]
            if m or ts:
                parts.append(f"{t['id']} by {join(m + ts)}")
            else:
                bare.append(t["id"])
        rows.append(measure("DT-PS-3", "Quality checks", "no check" if bare else "checked",
                            ("Checked: " + "; ".join(parts) + ". " if parts else "")
                            + (f"No monitor or test covers {join(bare)}." if bare else "Every table is checked."),
                            "monitors and tests"))
        boards = [b for b in d().get("rp_dashboards", {}).values() if set(b["reads"]) & set(r["table_ids"])]
        rows.append(measure("DT-PS-4", "Consumers", "on file",
                            ("Read by " + join(f"{b['id']} {b['name']}" for b in boards) + ".") if boards else
                            "No dashboard reads a table of the product.", "dashboards"))
        pols = []
        for cls in dict.fromkeys(t["classification"] for t in tables):
            p = next((x for x in d().get("wh_access_policy", {}).values() if x["classification"] == cls), None)
            if p is None:
                continue
            who = p["departments"] if isinstance(p["departments"], str) else join(p["departments"])
            appr = ("approved by " + join(named(d(), a) for a in p["approvers"])) if p["approvers"] else "with no approver"
            uses = (" for " + join(p["purposes"])) if p["purposes"] else ""
            pols.append(f"{cls} ({p['id']}): {who}, for at most {p['most_days']} days, {appr}{uses}")
        rows.append(measure("DT-PS-5", "Permitted uses", "on file", "; ".join(pols) + ".", "access policy"))
        rows.append(measure("DT-PS-6", "Owner", "on file", f"{named(d(), dom['owner_id'])}, owner of the {dom['name']} "
                                                           f"domain.", dom["id"]))
        facts = [("request", r["id"]), ("product", r["name"]), ("domain", f"{dom['id']} {dom['name']}"),
                 ("tables", join(r["table_ids"])), ("opened", long_time(r["opened_at"])), ("status", r["status"])]
        return {**received_only(r, DRAFTS), "added_by_the_company": worked(
            long_date(st.settings.company_today.isoformat()), facts, rows,
            decision_note="The system publishes no specification and changes no table: the domain owner decides.")}

    @reg(app, "get", "/data-product-requests/rules", "get_data_product_rules",
         "Get the rules of a data product specification",
         "Read the rules of a data product specification, DT-PS-1 to DT-PS-7, each with its id, title and words: "
         "schema, service level, quality checks, consumers, permitted uses, owner and decision. It judges no request.")
    def get_data_product_rules():
        return listing(list(d().get("ca_product_rules", {}).values()),
                       sentence="The rules of a data product specification are DT-PS-1 to DT-PS-7.")

    @reg(app, "get", "/table-refreshes", "list_table_refreshes", "List the refresh history of the tables",
         "List the refresh history of each table over the 30 days before the company date: id, table_id, on_time and "
         "of_days. No filter. It reads only.")
    def list_table_refreshes():
        items = list(d().get("ca_product_refreshes", {}).values())
        return listing(items, sentence=f"The catalogue holds the refresh history of {len(items)} tables.")

    rid_p = Path(..., description="The data product request's id, for example DTPS-301.")

    @reg(app, "get", "/data-product-requests/{product_request_id}/review", "get_data_product_request",
         "Get one data product specification request with each part measured",
         "Read one data product specification request whole, in one call. First the request as opened: its domain, "
         "product name, tables, proposed service level, when and its status. Then, under added_by_the_company: the day "
         "of the review; the facts the reply opens with (request, product, domain, tables, opened, status); and "
         "measures, one for each rule DT-PS-1 to DT-PS-6 in order, each with a standing in the words of the marks "
         "(certified, not certified, met, missed, checked, no check, on file), a sentence and a source. A table on time "
         "on exactly the proposed number of days meets the level. The read changes nothing. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_data_product_request(product_request_id: str = rid_p):
        return whole(request_or_404(product_request_id))

    draft_operations(app, st, path="/data-product-requests/{product_request_id}/specifications",
                     id_name="product_request_id", id_example="DTPS-301", record_or_404=request_or_404, review_of=whole,
                     field="product_drafts", label="product_specifications", what="data product specification",
                     list_op="list_product_specifications", save_op="save_product_specification",
                     for_whom="domain owner", marks=MARKS, proposals=PROPOSALS, item_words="a rule of the specification",
                     model_name="ProductSpecification",
                     unchanged="Every table, monitor, test and policy is unchanged; no specification is published.")
