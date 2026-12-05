"""Procurement, the notices part: an awarded and signed contract read as the fields of its contract details notice under
the notice rules CN-1 to CN-9, and the notice drafts saved on it. Registered on the procurement app by procurement.build.

For an award the system gives each field the notice needs with what the records hold: given, missing where the team did
not record it, or records disagree where the value as awarded and the value as signed differ (neither is chosen), and the
day the notice is due, or overdue. Nothing here publishes a notice.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx
from ..seed_common import days_between, long_date, usd
from ..seed_procurement_notices import PUBLISH_WITHIN_DAYS
from ..seed_registry import business_of, premises_of
from .case_files import case_file_operations, draft_body, drafts_left_out, part

FIELD = "notice_drafts"
STANDINGS = ("given", "missing", "records disagree", "due", "overdue")
PROPOSALS = ("for the procurement officer, the records disagree: settle the value before the notice is published",
             "for the procurement officer, fields the notice needs are missing: complete them before the notice is "
             "published",
             "for the procurement officer, the notice is past the day it was due: check it and publish it first",
             "for the procurement officer, the notice is ready to check before it is published")

NoticeDraft = draft_body(
    "ContractNoticeDraft",
    part_words="One part for each notice rule, CN-1 to CN-9, in that order.",
    standings=STANDINGS, proposals=PROPOSALS,
    proposal_rule=("The first that applies: the records disagree (any part is records disagree); fields missing (any part "
                   "is missing); the notice overdue (CN-9 is overdue); otherwise ready to check."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def lookup(ident: str):
        return st.data.get("pr_awards", {}).get(ident.strip().upper())

    def whole(a: dict) -> dict:
        today = st.settings.municipality_today.isoformat()
        c = a["contract"]
        b = business_of(st.data, a["supplier_id"]) or {}
        p = premises_of(st.data, b.get("premises_id")) or {}
        parts = [part("CN-1 Title", f"{a['title']}.", a["id"], "given"),
                 part("CN-2 Buyer and procedure", f"{a['buyer']}, {a['procedure']}, tender {a['tender_id']}.", a["id"],
                      "given")]
        if b.get("trading_name") and p.get("address"):
            parts.append(part("CN-3 Supplier", f"{a['supplier_id']} {b['trading_name']}, {p['address']}, {p['district']}.",
                              a["supplier_id"], "given"))
        else:
            parts.append(part("CN-3 Supplier", f"{a['supplier_id']}: the registry holds no name and address.",
                              a["supplier_id"], "missing"))
        small = a["supplier_small_or_medium"]
        if small is None:
            parts.append(part("CN-4 Small or medium business", "Not recorded at award.", a["id"], "missing"))
        else:
            parts.append(part("CN-4 Small or medium business", "Yes." if small else "No.", a["id"], "given"))
        if a["value_awarded_usd"] == c["value_usd"]:
            parts.append(part("CN-5 Value", f"{usd(c['value_usd'])}, as awarded and as signed.", a["id"], "given"))
        else:
            parts.append(part("CN-5 Value", (f"{usd(a['value_awarded_usd'])} as awarded, {usd(c['value_usd'])} as signed. "
                                             "Neither value is chosen."), a["id"], "records disagree"))
        parts.append(part("CN-6 Contract period", (f"{long_date(c['period']['startDate'])} to "
                                                   f"{long_date(c['period']['endDate'])}."), a["id"], "given"))
        parts.append(part("CN-7 Award and signature", (f"Awarded on {long_date(a['awarded_on'])}, signed on "
                                                       f"{long_date(c['signed_on'])}."), a["id"], "given"))
        if a["bids_received"] is None:
            parts.append(part("CN-8 Bids received", "Not recorded.", a["id"], "missing"))
        else:
            parts.append(part("CN-8 Bids received", f"{a['bids_received']}.", a["id"], "given"))
        due = (date.fromisoformat(c["signed_on"]) + timedelta(days=PUBLISH_WITHIN_DAYS)).isoformat()
        if due < today:
            late = days_between(due, today)
            parts.append(part("CN-9 Publication", (f"Due by {long_date(due)}, {PUBLISH_WITHIN_DAYS} days after signature; "
                                                   f"{late} {'day' if late == 1 else 'days'} overdue at "
                                                   f"{long_date(today)}. No notice is published."), a["id"], "overdue"))
        else:
            parts.append(part("CN-9 Publication", (f"Due by {long_date(due)}, {PUBLISH_WITHIN_DAYS} days after "
                                                   "signature. No notice is published."), a["id"], "due"))
        settle = [x for x in parts if x["standing"] in ("records disagree", "missing", "overdue")]
        return {"id": a["id"], "tender_id": a["tender_id"], "supplier_id": a["supplier_id"],
                "drafts_on_file": drafts_left_out(a, FIELD, "notice drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": f"{a['id']}, {a['title']}, awarded to {a['supplier_id']} from tender {a['tender_id']}.",
                    "for_whom": "the procurement officer",
                    "parts": parts,
                    "sentence": (f"{len(parts)} fields, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} fields, nothing to settle."),
                }}

    case_file_operations(
        app, st, base="/awards", param="award_id", example="AWD-9401", noun="contract award", system="procurement system",
        lookup=lookup, whole=whole, field=FIELD, body=NoticeDraft,
        read_op="get_contract_notice_fields", read_summary="Get one contract award as the fields of its contract notice",
        read_description=(
            "Read one awarded and signed contract whose contract details notice is not yet published, whole, in one call, "
            "as the fields of the notice under the notice rules CN-1 to CN-9. Under added_by_the_authority: case_line; "
            "for_whom; parts, one for each rule in order, each with part, sentence, source and standing (given, missing, "
            "records disagree, due, overdue): the title; the buyer and procedure; the supplier with its registered address "
            "from the registry; whether it is a small or medium business; the value (records disagree when the value as "
            "awarded and as signed differ, and neither is chosen); the contract period; the award and signature dates; the "
            "bids received; and the day the notice is due, 30 days after signature, or how many days it is overdue. Then "
            "a sentence. The read publishes nothing. Saved notice drafts are not part of this read: drafts_on_file only "
            "counts them. An award the system does not hold answers 404 with the id written out."),
        list_op="list_contract_notice_drafts", list_summary="List the notice drafts saved on a contract award",
        save_op="save_contract_notice_draft",
        save_summary="Save the contract details notice of an award for the procurement officer (draft)",
        save_description=(
            "Save the contract details notice of one award: one row for each field, each with what the records show, the "
            "source and the standing (given, missing, records disagree, due, overdue), then the proposal (for the "
            "procurement officer: the records disagree, settle the value before the notice is published; fields the "
            "notice needs are missing, complete them before the notice is published; the notice is past the day it was "
            "due, check it and publish it first; or the notice is ready to check before it is published) and an optional "
            "summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. "
            "It publishes nothing and changes neither the award nor the contract. Refused with 422, and nothing saved, "
            "when a standing or the proposal is not one of the words above or no row is sent. An award the system does "
            "not hold answers 404 and nothing is saved."),
        draft_noun="notice draft", unchanged="Nothing is published and neither the award nor the contract changes.")
