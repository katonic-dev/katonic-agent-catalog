"""Legal, Vendor Data Processing Agreement Check, registered on the legal app: one whole-case read that works out every
rule (rule_measures in the order of the table, then proposal_the_rules_give), a listing of the drafts saved and one save
of a draft. Nothing here agrees a vendor's terms or sends anything."""

from __future__ import annotations

from datetime import date

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, reg
from .legal_shared import (ENTITY_NAMES, ROW_COLUMNS, RULES_HOLD_NOTHING, ahead, ahead_words, any_word, draft_model,
                           drafts_listing, first_that_applies, held_record, join, long_date, measure, money, named,
                           not_held, plural, plus, read_answer, save_draft, standings_sentence, upper, written_out)

SILENT = RULES_HOLD_NOTHING

DP_MARKS = ["as required", "altered", "missing", "not recorded"]
DP_PROPOSALS = ["for privacy counsel, the terms are not on record", "for privacy counsel, required clauses missing",
                "for privacy counsel, clauses altered", "for privacy counsel, the terms hold every required clause"]


def dp_check(d: dict, t: dict) -> dict:
    required = sorted(d.get("lg_required_data_clauses", {}).values(), key=lambda x: int(x["id"].split("-")[1]))
    rows = []
    if t.get("clauses") is None:
        rows.append(measure("Terms received", "DP-5", "not recorded", f"Received {long_date(t['received_on'])} without "
                            f"their clauses: {t.get('note') or 'no clause was received'} They cannot be checked (DP-5).",
                            "the vendor's terms"))
    else:
        by_heading = {c["heading"].lower(): c for c in t["clauses"]}
        for q in required:
            item = f"{q['id']} {q['heading']}"
            c = by_heading.get(q["heading"].lower())
            if c is None:
                rows.append(measure(item, "DP-4", "missing", f"No clause of the vendor's terms is headed "
                                    f"{q['heading']}. Required: \"{q['words']}\"", "the vendor's terms"))
            elif " ".join(c["words"].split()) == " ".join(q["words"].split()):
                rows.append(measure(item, "DP-2", "as required", f"The vendor's clause {c['number']} holds the required "
                                    "words.", "the vendor's terms", clause=c["number"]))
            else:
                rows.append(measure(item, "DP-3", "altered", f"Required: \"{q['words']}\" The vendor's clause "
                                    f"{c['number']}: \"{c['words']}\"", "the vendor's terms", clause=c["number"]))
    proposal = first_that_applies([x["standing"] for x in rows],
                                  [(("not recorded",), DP_PROPOSALS[0]), (("missing",), DP_PROPOSALS[1]),
                                   (("altered",), DP_PROPOSALS[2])], DP_PROPOSALS[3])
    return {"rows": rows, "proposal": proposal, "required_clauses_read": [q["id"] for q in required]}


TermsDraft = draft_model("VendorDpaCheck", ROW_COLUMNS, DP_MARKS, DP_PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.company_today

    def held(record_set, ident, kind, hint):
        return held_record(d(), record_set, ident, kind, hint)

    def written(added: dict, **dates) -> dict:
        return written_out(added, **dates)

    dpa_p = Path(..., description="The vendor data terms' id, for example DPA-5601.")

    def terms_of(ident):
        return held("lg_vendor_data_terms", ident, "set of vendor data terms", "Vendor data terms are DPA-5601 to "
                    "DPA-5698.")

    @reg(app, "get", "/vendor-data-terms", "list_vendor_data_terms", "List the vendors' data terms received",
         "List the vendors' data processing terms received, each with the vendor, the day received, who received it and "
         "the services. It gives no clause. It reads only.")
    def list_vendor_data_terms():
        items = [{k: t.get(k) for k in ("id", "vendor_id", "received_on", "received_by", "services")}
                 for t in d().get("lg_vendor_data_terms", {}).values()]
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'set', 'sets')} of terms."}

    @reg(app, "get", "/required-data-clauses", "list_required_data_clauses", "List the required data clauses",
         "List the required data clauses RDC-1 to RDC-7, each with its heading and its words. It reads only.")
    def list_required_data_clauses():
        items = sorted(d().get("lg_required_data_clauses", {}).values(), key=lambda x: int(x["id"].split("-")[1]))
        return {"count": len(items), "items": items, "sentence": f"Found {plural(len(items), 'required clause')}."}

    @reg(app, "get", "/vendor-dpa-checks/{terms_id}", "get_vendor_dpa_check",
         "Get a vendor's data terms with the required clauses worked out",
         "Read one vendor's data processing terms, whole, in one call: the vendor from the register, the day received, "
         "who received them, the services and each clause with its number, heading and words (or the note where no "
         "clause was received). Then under added_by_the_company: rule_measures, one row for each required clause RDC-1 "
         "to RDC-7 in order (or one row Terms received where no clause was received), each with a standing in the words "
         "of the marks (as required, altered, missing, not recorded), standings_sentence, the required clauses read and "
         "proposal_the_rules_give. A clause matches a required clause by its heading; the words are compared as written. "
         "Terms not held answer 404. It agrees and sends nothing.")
    def get_vendor_dpa_check(terms_id: str = dpa_p):
        t = terms_of(terms_id)
        r = dp_check(d(), t)
        return read_answer(t, {"check_drafts": "vendor data terms checks"},
                           written({"rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                                    "required_clauses_read": r["required_clauses_read"]}, received=t["received_on"]),
                           vendor=named(d(), t["vendor_id"]), received_by_name=named(d(), t["received_by"]),
                           required_clauses=sorted(d().get("lg_required_data_clauses", {}).values(),
                                                   key=lambda x: int(x["id"].split("-")[1])))

    @reg(app, "get", "/vendor-dpa-checks/{terms_id}/reviews", "list_vendor_dpa_checks",
         "List the vendor data terms checks saved",
         "Read every check saved on one vendor's data terms, oldest first, with version, author, time, rows, proposal "
         "and summary. With none saved the list is empty and a sentence says so. Terms not held answer 404.")
    def list_vendor_dpa_checks(terms_id: str = dpa_p):
        t = terms_of(terms_id)
        return drafts_listing(t.get("check_drafts", []), t["id"], "vendor data terms check")

    @reg(app, "post", "/vendor-dpa-checks/{terms_id}/reviews", "save_vendor_dpa_check",
         "Save a vendor data terms check for privacy counsel (draft)",
         "Save the check of one vendor's data terms: the rows in the order of the table, each with the check, what the "
         "records show, the rule and a mark (as required, altered, missing, not recorded), the proposal and an optional "
         "summary. A draft kept on the terms. It agrees and sends nothing. Refused with 422 when a mark or the proposal "
         "is not one of the words given; 404 for terms not held.")
    def save_vendor_dpa_check(body: TermsDraft, terms_id: str = dpa_p):
        t = terms_of(terms_id)
        return save_draft(st, t, "check_drafts", body, "terms_id", t["id"], "Vendor data terms check",
                          "Nothing was agreed or sent.")
