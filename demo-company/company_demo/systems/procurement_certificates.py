"""Procurement, part 6: Supplier Insurance and Certificate Check (CE-1 to CE-5).

A supplier's certificates (CRT-) against the kinds its supply kind needs, each worked out as valid, expiring, expired,
missing or cannot tell, and the check saved as a draft for the supplier onboarding officer. Nothing here asks a supplier
for anything or changes a supplier.

register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_procurement_certificates import EXPIRING_DAYS
from ..seed_registry import cost_centre_of, named, vendor_of
from .procurement_checks_shared import (AUTHOR, NOTE, SUMMARY, cents, helpers, mark_validator, proposal_validator, qty,
                                        result, sentences_of, vendor_name)
from .procurement_contracts import read_review_month, review_line
from .procurement_shared import (Author, NeededText,
                                 amt, c, days_between, dec, flat, found, join, long_date, long_time, looked_for, measure,
                                 money, money_c, plural, received_only, standings_sentence, two, upper)
from .procurement_suppliers import month_words

# ------------------------------------------------------------------ words of the area file
CEC_MARK = Literal["valid", "expiring", "expired", "missing", "cannot tell"]
CEC_CANNOT = "for the supplier onboarding officer, the records cannot tell"
CEC_EXPIRED = "for the supplier onboarding officer, expired certificates to renew"
CEC_MISSING = "for the supplier onboarding officer, missing certificates to obtain"
CEC_EXPIRING = "for the supplier onboarding officer, certificates expiring soon"
CEC_ALL = "for the supplier onboarding officer, every certificate in date"
CEC_PROPOSAL = Literal["for the supplier onboarding officer, the records cannot tell",
                       "for the supplier onboarding officer, expired certificates to renew",
                       "for the supplier onboarding officer, missing certificates to obtain",
                       "for the supplier onboarding officer, certificates expiring soon",
                       "for the supplier onboarding officer, every certificate in date"]
CEC_ORDER = [(("cannot tell",), CEC_CANNOT), (("expired",), CEC_EXPIRED), (("missing",), CEC_MISSING),
             (("expiring",), CEC_EXPIRING)]


# ------------------------------------------------------------------ request body
class CertificateRow(ForgivingModel):
    certificate: NeededText = Field(..., min_length=1, description="The kind of certificate the row is about. Never a hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description="The certificate read and its dates, as the system gave them.")
    rule: str = Field("-", description="The rule, CE-1 to CE-5.")
    mark: CEC_MARK = Field(..., description="One of: valid, expiring, expired, missing, cannot tell.")
    check_mark = mark_validator(CEC_MARK.__args__)


class CertificateCheck(ForgivingModel):
    rows: list[CertificateRow] = Field(..., min_length=1, description="One row per kind the supply kind needs, in its order.")
    proposal: CEC_PROPOSAL = Field(..., description=(
        "The first that applies: for the supplier onboarding officer, the records cannot tell; expired certificates to "
        "renew; missing certificates to obtain; certificates expiring soon; every certificate in date."))
    summary: str = SUMMARY
    drafted_by: Author = AUTHOR
    check_proposal = proposal_validator(CEC_PROPOSAL.__args__)



# ------------------------------------------------------------------ the rules worked out
def certificate_check(d: dict, vendor_id: str, kind: str, today: str) -> dict:
    required = (d.get("pc_certificate_requirements", {}).get(kind) or {}).get("required") or []
    held = [x for x in d.get("pc_supplier_certificates", {}).values() if x["vendor_id"] == vendor_id]
    rows = []
    for k in required:
        mine = sorted((x for x in held if x["kind"] == k), key=lambda x: (x.get("valid_until") or "9999", x["id"]))
        if not mine:
            rows.append(measure(k, "CE-1, CE-4", "missing", f"No {k} is held for {vendor_id}; the supply kind {kind} needs "
                                                            "one (CE-4).", "the certificates held", kind=k))
            continue
        undated = [x for x in mine if not x.get("valid_until")]
        if undated:
            x = undated[0]
            rows.append(measure(k, "CE-5", "cannot tell",
                                f"{x['id']}, {x['issuer']}, number {x['number']}, issued {long_date(x['issued_on'])}: no "
                                "valid-until date is recorded, so whether it is in date cannot be told (CE-5).",
                                "the certificate", certificate_id=x["id"], kind=k))
            continue
        x = mine[-1]
        older = [y["id"] for y in mine[:-1]]
        left = days_between(today, x["valid_until"])
        cover = f", cover {money(x['cover'])}" if x.get("cover") else ""
        head = f"{x['id']}, {x['issuer']}, number {x['number']}{cover}, valid until {long_date(x['valid_until'])}"
        also = f" {join(older)} of the same kind, valid until an earlier date, is not read (CE-4)." if older else ""
        if left < 0:
            rows.append(measure(k, "CE-2", "expired", f"{head}, expired {plural(-left, 'day')} ago (CE-2).{also}",
                                "the certificate", certificate_id=x["id"], kind=k, days=left))
        elif left <= EXPIRING_DAYS:
            exact = ", exactly the 60 days of the window," if left == EXPIRING_DAYS else ""
            rows.append(measure(k, "CE-3", "expiring", f"{head}, {plural(left, 'day')} ahead{exact} within the 60 days, "
                                                       f"expiring (CE-3).{also}", "the certificate", certificate_id=x["id"],
                                kind=k, days=left))
        else:
            one_past = " one day past the 60-day window," if left == EXPIRING_DAYS + 1 else ""
            rows.append(measure(k, "CE-2, CE-3", "valid", f"{head}, {plural(left, 'day')} ahead,{one_past or ''} in date "
                                                          f"(CE-3).{also}", "the certificate", certificate_id=x["id"],
                                kind=k, days=left))
    return {**result(rows, CEC_ORDER, CEC_ALL), "required": required}



# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d, today, held, closed, versions = helpers(st)

    # ---------------------------------------------------------------- agent 3
    ven_p = Path(..., description="The supplier's vendor id, for example VEN-510.")

    def supplier(ident) -> tuple[dict, str]:
        vid = upper(ident)
        v = vendor_of(d(), vid)
        if v is None:
            raise not_found("vendor", vid, "The register holds no vendor with that id. Nothing else was looked up and "
                                           "nothing was saved.")
        kind = (d().get("pc_vendor_supply_kinds", {}).get(f"VSK-{vid}") or {}).get("supply_kind")
        if not kind:
            raise HTTPException(409, f"No supply kind is recorded for {vid}, so the certificates it must hold are not set "
                                     "(CE-1). Nothing was checked or saved.")
        return v, kind

    @reg(app, "get", "/certificate-checks/{vendor_id}", "get_certificate_check",
         "Get a supplier's insurance and certificates against those its supply kind needs, with every rule worked out",
         "Read one supplier's certificates in one call: the vendor from the register with its supply kind (goods delivered "
         "or services on site) and the kinds of certificate that kind needs; every certificate held (CRT-) with its kind, "
         "issuer, number, issued and valid-until dates and cover. Then under added_by_the_company: rule_measures, one row "
         "per kind needed, in the order CE-1 lists them, each with a standing (valid, expiring, expired, missing, cannot "
         "tell) and a sentence with the days ahead or ago (CE-3: exactly 60 days ahead is expiring, 61 is not; CE-4: of two "
         "of one kind the later is read; CE-5: no valid-until date recorded cannot be told), then "
         "proposal_the_rules_give. A vendor not held answers 404 with the id written out; a vendor with no supply kind "
         "recorded answers 409. It asks no supplier for anything and blocks no supplier.")
    def get_certificate_check(vendor_id: str = ven_p):
        v, kind = supplier(vendor_id)
        r = certificate_check(d(), v["id"], kind, today())
        rid = f"SCC-{v['id']}"
        rec = d().get("pc_certificate_checks", {}).get(rid) or {}
        return {"id": rid, "vendor": {k: v.get(k) for k in ("id", "name", "supplies", "country")}, "supply_kind": kind,
                "required": r["required"], "company_date": today(), "company_date_written_out": long_date(today()),
                "certificates": sorted((x for x in d().get("pc_supplier_certificates", {}).values()
                                        if x["vendor_id"] == v["id"]), key=lambda x: x["id"]),
                "drafts_on_file": {"certificate_checks": len(rec.get("drafts", []))},
                "added_by_the_company": {"rule_measures": r["rows"], "standings_sentence": r["standings_sentence"],
                                         "proposal_the_rules_give": r["proposal_the_rules_give"],
                                         "note": NOTE + " It asks no supplier for anything. The supplier onboarding "
                                                        "officer decides."}}

    @reg(app, "get", "/certificate-checks", "list_certificate_checks", "List the certificate checks saved",
         "List the certificate checks saved as drafts (SCC-<vendor>): one item for each version saved, check by check and "
         "oldest first, each with its id, the vendor, its version number, who wrote it and when, its rows, its proposal "
         "and its summary, so the last item of a check is its newest. Filter, optional: vendor_id (VEN-510). With none "
         "saved the list is empty and a sentence says so. It reads only.")
    def list_certificate_checks(vendor_id: str | None = Query(None, description="Only this vendor's checks, for example VEN-510.")):
        items = versions("pc_certificate_checks", f"SCC-{upper(vendor_id)}" if vendor_id else None)
        return found(items, looked_for(None, vendor=vendor_id), "certificate check")

    @reg(app, "post", "/certificate-checks/{vendor_id}", "save_certificate_check",
         "Save a supplier certificate check for the supplier onboarding officer (draft)",
         "Save the certificate check of one supplier as SCC-<vendor>: one row per kind its supply kind needs, in the order "
         "CE-1 lists them, each with the certificate, what the records show, the rule and a mark (valid, expiring, expired, "
         "missing, cannot tell), then the proposal (for the supplier onboarding officer, the records cannot tell; expired "
         "certificates to renew; missing certificates to obtain; certificates expiring soon; every certificate in date) "
         "and an optional summary. This is a draft, kept with who wrote it, a time and a version number, earlier versions "
         "kept. It asks no supplier for anything and changes no supplier. Refused with 422, and nothing saved, when a mark "
         "or the proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a vendor not held.")
    def save_certificate_check(body: CertificateCheck, vendor_id: str = ven_p):
        v, _ = supplier(vendor_id)
        rid = f"SCC-{v['id']}"
        rec = d().setdefault("pc_certificate_checks", {}).setdefault(rid, {"id": rid, "vendor_id": v["id"], "drafts": []})
        ver = st.add_draft(rec, "drafts", {"check_id": rid, "rows": [x.model_dump() for x in body.rows],
                                           "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "check_id": rid, "draft": ver,
                "message": f"Certificate check version {ver['version']} is saved as {rid}. No supplier was asked for "
                           "anything."}
