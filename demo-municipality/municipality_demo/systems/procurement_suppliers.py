"""Procurement, part 2: suppliers. The due diligence on one supplier for one tender, the debarment list, the contracts with
the authority and the due diligence rules SD-1 to SD-7. Registered on the procurement app by procurement.build.

For a supplier and a tender the system works out whether each debarment entry is active on the day, whether each
certificate is in date and the days, each debt's days past its due date, the terminations for the supplier's default and
the late milestones in the 36 months, and each declaration whose identifier (scheme and id) matches a beneficial owner's,
with the staff member and whether they sit on the tender's evaluation committee. A declaration that matches on name alone
is not a match. Nothing here excludes or clears a supplier.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_procurement_papers import papers_of
from ..seed_procurement_suppliers import REVENUE_OFFICE
from ..seed_registry import business_of, money_owed_by, owed_measure, resident_of
from .given_text import DraftedBy, NeededText, quoted_in
from .licensing_shared import clean_proposal, join, same_date_months_before

MARK = Literal["met", "not met", "recorded", "declared interest", "not a match", "disagree", "rules silent"]
PROPOSAL = Literal["for the procurement officer, nothing found", "for the procurement officer, a finding to weigh",
                   "for the procurement manager, an active debarment entry",
                   "for the procurement officer, a declared interest to manage", "for the procurement officer, the records "
                                                                                 "disagree",
                   "for the procurement manager, the rules do not cover it"]
NOT_A_MATCH = "same name, different identifier: not a match"
LATE_LIMIT = 3


def _days(n: int) -> str:
    return f"{n} day{'' if n == 1 else 's'}"


def _usd0(x) -> str:
    return f"USD {x:,.0f}"


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description="The supplier's paper the words are taken from, by id, for example "
                                                       "SDP-2108-2.")
    words: str = Field(..., min_length=1, description="The words, copied exactly from the paper.")


class CheckRow(ForgivingModel):
    check: NeededText = Field(..., description=(
        "The rule or check the row is about, its id and a few words, for example: SD-1 debarment; SD-7 declared interests."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records show for the check, in one line, with the figures and dates as the system gave them. Where "
        "nothing was found, say so in plain words, for example: no contract held."))
    source: str = Field("-", description="The record the fact comes from, by id: a debarment entry, a certificate, a debt, a "
                                         "contract, a declaration. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met when the rule is kept; not met when it is not; recorded for an expired debarment entry, kept on the record and "
        "not counted; declared interest when a declaration's identifier matches a beneficial owner's; not a match when the "
        "names are the same and the identifiers differ; disagree when two records give different facts and neither is "
        "chosen; rules silent when the rules hold nothing for the case."))
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the supplier's papers the row rests on, each with the paper's id. Each must be in that "
        "paper, word for word."))


class DueDiligenceCheck(ForgivingModel):
    tender_id: str = Field(..., min_length=1, description="The tender the check is for, for example TND-9101.")
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each check, in the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement manager, the rules do not cover it; for the procurement officer, the "
        "records disagree; for the procurement manager, an active debarment entry (SD-1 not met); for the procurement "
        "officer, a declared interest to manage (SD-7 not met); for the procurement officer, a finding to weigh (another "
        "rule not met); for the procurement officer, nothing found. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the procurement officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")
    questions_for_the_supplier: list[str] = Field(default_factory=list, description=(
        "Optional. The questions the procurement officer may put to the supplier, where a paper is missing or unclear."))

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    tender_or_404 = app.state.tender_or_404
    sup_p = Path(..., description="The supplier's id: a business of the registry, for example BUS-2108.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def staff_name(sid):
        return d().get("rg_staff", {}).get(sid or "", {}).get("name")

    def supplier_or_404(supplier_id: str) -> dict:
        b = business_of(d(), supplier_id.strip().upper())
        if b is None:
            raise not_found("supplier", supplier_id, "The registry holds no business with that id, so the procurement system "
                                                     "holds no supplier by it. Nothing else was looked up and nothing was "
                                                     "saved.")
        return b

    def measure(rid, standing, sentence, source, **facts) -> dict:
        title = d().get("pr_due_diligence_rules", {}).get(rid, {}).get("title")
        return {"rule": rid, "title": title, "standing": standing, "sentence": sentence, "source": source, "facts": facts}

    def owners_of(b: dict) -> list[dict]:
        out = []
        for o in b.get("beneficial_owners", []):
            res = resident_of(d(), o.get("resident_id")) or {}
            out.append({"resident_id": o.get("resident_id"), "name": res.get("name") or o.get("name"),
                        "share_percent": o.get("share_percent"),
                        "personal_identifier": res.get("personal_identifier") or o.get("personal_identifier")})
        return out

    def committee_of(t: dict) -> list[str]:
        com = t.get("evaluation_committee") or {}
        return [x for x in [com.get("chair"), *com.get("members", [])] if x]

    # ------------------------------------------------------------ the measures
    def sd1(b):
        entries = [x for x in d().get("pr_debarments", {}).values() if x.get("supplier_id") == b["id"]]
        if not entries:
            return measure("SD-1", "met", f"The debarment list holds no entry naming {b['id']}.", "-", entries=[]), []
        rows, active = [], []
        for e in entries:
            start, end = e["start_date"], e["end_date"]
            span = f"{e['id']}, {long_date(start)} to {long_date(end)}, reason recorded \"{e['reason_recorded']}\""
            if start <= today() <= end:
                state = "active"
                text = f"{span}: active on the day of the check."
                active.append(e["id"])
            elif end < today():
                state = "expired"
                text = f"{span}: ended {long_date(end)} and has expired; it is recorded and does not count."
            else:
                state = "not yet started"
                text = f"{span}: not yet started on the day of the check."
            rows.append({**e, "state": state, "start_written_out": long_date(start), "end_written_out": long_date(end),
                         "sentence": text})
        text = " ".join(r["sentence"] for r in rows)
        standing = "not met" if active else ("recorded" if any(r["state"] == "expired" for r in rows) else "met")
        return measure("SD-1", standing, text, join([r["id"] for r in rows]), active=active), rows

    def docs_of(b, kind):
        return [x for x in d().get("pr_compliance_documents", {}).values()
                if x.get("supplier_id") == b["id"] and x.get("kind") == kind]

    def in_date(doc):
        exp = doc.get("expires_on")
        if exp is None:
            return None, "has no expiry date"
        if exp >= today():
            n = days_between(today(), exp)
            return True, (f"expires {long_date(exp)}, the day of the check, and is in date" if n == 0 else
                          f"expires {long_date(exp)}, in date, {_days(n)} left")
        n = days_between(exp, today())
        return False, f"expired {long_date(exp)}, {_days(n)} before the check"

    def sd2(b):
        certs = [x for x in docs_of(b, "tax clearance certificate") if x.get("issuer") == REVENUE_OFFICE]
        others = [x for x in d().get("pr_compliance_documents", {}).values()
                  if x.get("supplier_id") == b["id"] and x.get("kind") == "tax residence letter"]
        if certs:
            c = sorted(certs, key=lambda x: x.get("expires_on") or "")[-1]
            ok, text = in_date(c)
            return measure("SD-2", "met" if ok else "not met", f"Tax clearance certificate of the {REVENUE_OFFICE} "
                                                               f"{c['id']}: {text}.", c["id"],
                           expires_on=c.get("expires_on"), in_date=ok)
        if others:
            o = others[0]
            return measure("SD-2", "rules silent",
                           f"No tax clearance certificate of the {REVENUE_OFFICE} is held. A {o['kind']} from {o['issuer']} "
                           f"dated {long_date(o['issued_on'])} is held ({o['id']}). The rule names only the {REVENUE_OFFICE}'s "
                           "certificate and holds nothing on a letter from another country.", o["id"])
        return measure("SD-2", "not met", f"No tax clearance certificate of the {REVENUE_OFFICE} is held.", "-")

    def sd3(b, t):
        pols = docs_of(b, "public liability insurance")
        minimum = t.get("minimum_insurance_cover_usd")
        if not pols:
            return measure("SD-3", "not met", "No public liability insurance is held.", "-", minimum_usd=minimum)
        p = sorted(pols, key=lambda x: x.get("expires_on") or "")[-1]
        ok, text = in_date(p)
        cover = p.get("cover_usd") or 0
        enough = cover >= minimum
        cover_text = (f"cover {_usd0(cover)}, equal to the tender's minimum of {_usd0(minimum)}, which meets it" if cover == minimum
                      else f"cover {_usd0(cover)}, {'at least' if enough else 'under'} the tender's minimum of {_usd0(minimum)}")
        standing = "met" if ok and enough else "not met"
        return measure("SD-3", standing, f"Public liability insurance {p['id']}: {text}; {cover_text}.", p["id"],
                       cover_usd=cover, minimum_usd=minimum, in_date=ok, cover_at_least_the_minimum=enough)

    def sd4(b):
        owed = [owed_measure(o, today()) for o in money_owed_by(d(), b["id"], b.get("owner_resident_id"))]
        if not owed:
            return measure("SD-4", "met", f"No money owed to the authority by {b['id']} or its owner is held.", "-",
                           entries=[]), owed
        past = [o for o in owed if o["standing"] == "unpaid past due"]
        return (measure("SD-4", "not met" if past else "met", " ".join(o["sentence"] for o in owed),
                        join([o["id"] for o in owed]), unpaid_past_due=[o["id"] for o in past]), owed)

    def contracts_of(b):
        start = same_date_months_before(today(), 36)
        out = []
        for c in d().get("pr_contracts", {}).values():
            if c.get("supplier_id") != b["id"]:
                continue
            late = [m for m in c.get("milestones", []) if m.get("delivered_on") and m["delivered_on"] > m["due_on"]
                    and m["delivered_on"] >= start]
            term = c.get("termination")
            out.append({**c, "late_milestones_in_the_36_months": [
                {**m, "days_late": days_between(m["due_on"], m["delivered_on"]),
                 "sentence": (f"{c['id']} milestone {m['number']}, {m['title']}, due {long_date(m['due_on'])}, delivered "
                              f"{long_date(m['delivered_on'])}, {_days(days_between(m['due_on'], m['delivered_on']))} late.")}
                for m in late],
                "terminated_in_the_36_months": bool(term and term["terminated_on"] >= start),
                "other_accounts": [doc for doc in c.get("documents_attached", []) if doc.get("late_milestones") is not None]})
        return out, start

    def sd5(b, contracts, start):
        if not contracts:
            return measure("SD-5", "met", "No contract held with the authority.", "-", window_start=start)
        hits = [c for c in contracts if c["terminated_in_the_36_months"] and c["termination"].get("for_supplier_default")]
        if hits:
            text = " ".join(f"{c['id']} ({c['title']}) was terminated on {long_date(c['termination']['terminated_on'])}, "
                            f"reason recorded \"{c['termination']['reason_recorded']}\": inside the 36 months from "
                            f"{long_date(start)}." for c in hits)
            return measure("SD-5", "not met", text, join([c["id"] for c in hits]), window_start=start)
        return measure("SD-5", "met", f"No contract of {b['id']} with the authority was terminated for the supplier's "
                                      f"default in the 36 months from {long_date(start)}: "
                                      f"{join([c['id'] for c in contracts])} held.", join([c["id"] for c in contracts]),
                       window_start=start)

    def sd6(b, contracts, start):
        if not contracts:
            return measure("SD-6", "met", "No contract held with the authority, so no late milestone.", "-", late=0)
        late = [m for c in contracts for m in c["late_milestones_in_the_36_months"]]
        n = len(late)
        each = "; ".join(f"{c['id']}, {len(c['late_milestones_in_the_36_months'])} late of {len(c['milestones'])}"
                         for c in contracts)
        by_record = (f"{n} milestone{'' if n == 1 else 's'} delivered late in the 36 months from {long_date(start)} by the "
                     f"performance record ({each})")
        ok = n < LATE_LIMIT
        verdict = "under 3, which meets the rule" if ok else ("exactly 3, which does not meet the rule" if n == LATE_LIMIT
                                                               else "3 or more, which does not meet the rule")
        others = [(c, doc) for c in contracts for doc in c["other_accounts"]]
        for c, doc in others:
            other_n = n - len(c["late_milestones_in_the_36_months"]) + doc["late_milestones"]
            other_ok = other_n < LATE_LIMIT
            if other_ok != ok:
                text = (f"{by_record}: {verdict}. The {doc['title']} attached to {c['id']}, dated {long_date(doc['dated'])}, "
                        f"gives {doc['late_milestones']} late on {c['id']}, so {other_n} in all: "
                        f"{'under 3, which meets the rule' if other_ok else 'which does not meet the rule'}. It says: "
                        f"\"{doc['says']}\" The records disagree. Each stands after the record that gives it; neither is "
                        "chosen.")
                return measure("SD-6", "disagree", text, f"{c['id']}", late_by_the_performance_record=n,
                               late_by_the_other_record=other_n)
        return measure("SD-6", "met" if ok else "not met", f"{by_record}: {verdict}.",
                       join([c["id"] for c in contracts]), late=n)

    def sd7(b, t):
        owners = owners_of(b)
        com = committee_of(t)
        matches, name_only = [], []
        for dec in d().get("rg_interest_declarations", {}).values():
            ident = dec.get("person_identifier")
            for o in owners:
                oid = o.get("personal_identifier") or {}
                same_id = ident and (ident.get("scheme"), ident.get("id")) == (oid.get("scheme"), oid.get("id"))
                same_name = (dec.get("person_name") or "").strip().lower() == (o.get("name") or "").strip().lower()
                on = dec["staff_id"] in com
                if same_id:
                    matches.append({"declaration_id": dec["id"], "staff_id": dec["staff_id"],
                                    "staff_name": staff_name(dec["staff_id"]), "interest": dec.get("interest"),
                                    "owner": o, "sits_on_the_evaluation_committee": on,
                                    "sentence": (f"{dec['id']}: {dec['staff_id']} {staff_name(dec['staff_id'])} declared on "
                                                 f"{long_date(dec['declared_on'])} an interest in {dec.get('person_name')}, "
                                                 f"{ident['scheme']} {ident['id']} ({dec.get('interest')}). The identifier "
                                                 f"matches the beneficial owner {o.get('resident_id') or o.get('name')}"
                                                 f" ({o.get('share_percent')}%). {dec['staff_id']} "
                                                 + (f"sits on the evaluation committee of {t['id']}." if on else
                                                    f"does not sit on the evaluation committee of {t['id']}."))})
                elif same_name and dec.get("person_name"):
                    their = f"{ident['scheme']} {ident['id']}" if ident else "no identifier"
                    mine = f"{oid.get('scheme')} {oid.get('id')}" if oid else "no identifier"
                    name_only.append({"declaration_id": dec["id"], "staff_id": dec["staff_id"],
                                      "staff_name": staff_name(dec["staff_id"]), "owner": o,
                                      "sits_on_the_evaluation_committee": on,
                                      "sentence": (f"{dec['id']}: {dec['staff_id']} {staff_name(dec['staff_id'])} declared "
                                                   f"an interest in \"{dec.get('person_name')}\", {their}. The beneficial "
                                                   f"owner {o.get('resident_id')} {o.get('name')} has {mine}: {NOT_A_MATCH}.")})
        schemes = sorted({(o.get("personal_identifier") or {}).get("scheme") for o in owners} - {None})
        if matches:
            standing = "declared interest"
            text = " ".join(m["sentence"] for m in matches + name_only)
        elif name_only:
            standing = "not a match"
            text = " ".join(m["sentence"] for m in name_only) + " No declaration's identifier matches a beneficial owner's."
        else:
            standing = "met"
            text = (f"No interest declaration carries the identifier of a beneficial owner of {b['id']} "
                    f"({'; '.join((o.get('name') or '-') + ', ' + ((o.get('personal_identifier') or {}).get('scheme') or '') + ' ' + ((o.get('personal_identifier') or {}).get('id') or '') for o in owners) or 'none recorded'}).")
            if schemes and all(s != "MPR" for s in schemes):
                text += f" No declaration carries the scheme {join(schemes)}."
        return measure("SD-7", standing, text, join([m["declaration_id"] for m in matches + name_only]) or "-",
                       matches=[m["declaration_id"] for m in matches],
                       name_only=[m["declaration_id"] for m in name_only]), matches, name_only

    def due_diligence(b: dict, t: dict) -> dict:
        m1, debarments = sd1(b)
        m4, owed = sd4(b)
        contracts, start = contracts_of(b)
        m7, matches, name_only = sd7(b, t)
        measures = [m1, sd2(b), sd3(b, t), m4, sd5(b, contracts, start), sd6(b, contracts, start), m7]
        by: dict = {}
        for m in measures:
            by.setdefault(m["standing"], []).append(m["rule"])
        silent = [m for m in measures if m["standing"] == "rules silent"]
        owner = resident_of(d(), b.get("owner_resident_id")) or {}
        key = f"{b['id']}|{t['id']}"
        holder = d().get("pr_due_diligence_checks", {}).get(key, {})
        com = t.get("evaluation_committee") or {}
        bids = [x for x in d().get("pr_bids", {}).values()
                if x.get("tender_id") == t["id"] and x.get("tenderer", {}).get("id") == b["id"]]
        compliance = [x for x in d().get("pr_compliance_documents", {}).values() if x.get("supplier_id") == b["id"]]
        return {"id": b["id"], "supplier": {
            "id": b["id"], "trading_name": b.get("trading_name"), "legal_form": b.get("legal_form"),
            "registered_in": b.get("registered_in"), "premises_id": b.get("premises_id"),
            "owner_of_record": {"resident_id": owner.get("id"), "name": owner.get("name"),
                                "basis": b.get("owner_of_record_basis"),
                                "personal_identifier": owner.get("personal_identifier")} if owner else None,
            "beneficial_owners": owners_of(b)},
            "tender": {"id": t["id"], "title": t.get("title"), "minimum_insurance_cover_usd": t.get("minimum_insurance_cover_usd"),
                       "evaluation_committee": com},
            "bids_on_the_tender": [{"id": x["id"], "relatedLots": x.get("relatedLots"), "value": x.get("value"),
                                    "status": x.get("status")} for x in bids],
            "debarment_entries": debarments,
            "compliance_documents": compliance,
            "money_owed_by_the_supplier_or_its_owner": owed,
            "contracts_with_the_authority": contracts,
            "drafts_on_file": {"due_diligence_checks": len(holder.get("check_drafts", []))},
            "added_by_the_authority": {
                "day_of_the_check": long_date(today()),
                "thirty_six_months_from": start,
                "thirty_six_months_from_written_out": long_date(start),
                "evaluation_committee_named": [{"staff_id": s, "name": staff_name(s),
                                                "role": "chair" if s == com.get("chair") else "evaluator"}
                                               for s in committee_of(t)],
                "bids_sentence": (f"{b['id']} bid on {t['id']}: {join([x['id'] for x in bids])}." if bids else
                                  f"{b['id']} holds no bid on {t['id']}."),
                "declarations_matched_by_identifier": matches,
                "declarations_matched_by_name_only": name_only,
                "rule_measures": measures,
                "standing_by_rule": {m["rule"]: m["standing"] for m in measures},
                "standings_sentence": "; ".join(f"{s[0].upper() + s[1:]}: {join(r)}" for s, r in by.items()) + ".",
                "rules_silent_sentence": (" ".join(m["sentence"] for m in silent) if silent else
                                          "The rules cover every point of this check."),
            }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/due-diligence-rules", "get_due_diligence_rules", "Get the due diligence rules SD-1 to SD-7",
         "Read the supplier due diligence rules SD-1 to SD-7, each with its id, title and words. On a limit: a debarment entry "
         "runs to the end of its end date, and one that ended before the day of the check has expired and does not count; a "
         "certificate expiring on the day of the check is in date; insurance cover equal to the tender's minimum meets SD-3; "
         "a debt due on the day of the check is not past due; the 36 months run from the same date 36 months before, which "
         "is inside; exactly 3 late milestones does not meet SD-6; a match on name alone is not a match. It judges no "
         "supplier.")
    def get_due_diligence_rules():
        items = list(d().get("pr_due_diligence_rules", {}).values())
        return listing(items, sentence="The due diligence rules are SD-1 to SD-7.")

    @reg(app, "get", "/suppliers/{supplier_id}/due-diligence", "get_supplier_due_diligence",
         "Get one supplier checked for one tender against every due diligence rule",
         "Read the whole due diligence case of one supplier for one tender, in one call. The supplier from the registry with "
         "its legal form, owner of record and beneficial owners, each with the personal identifier's scheme and id; its bids "
         "on the tender; the debarment entries naming it with start date, end date and the reason as recorded; its tax "
         "clearance certificate and public liability insurance with expiry dates and cover; the money owed by it or its "
         "owner; its contracts with the authority with each milestone's due and delivered dates, any termination and its "
         "recorded reason, and any document attached that gives another account; the tender's minimum insurance cover and "
         "its evaluation committee. Under added_by_the_authority: the start of the 36 months; the declarations matched by "
         "identifier (scheme and id) with the staff member and whether they sit on the tender's evaluation committee; the "
         "declarations that match a beneficial owner by name only, each with the sentence 'same name, different identifier: "
         "not a match'; and rule_measures, one for each of SD-1 to SD-7 with a standing in the words of the marks (met, not "
         "met, recorded, declared interest, not a match, disagree, rules silent), a sentence, a source and the facts. On a "
         "limit: an expired debarment entry is recorded and does not count; a certificate expiring on the day of the check is "
         "in date; cover equal to the minimum meets SD-3; a debt due on the day is not past due; exactly 3 late milestones "
         "does not meet SD-6, and SD-6 stands as disagree when a document attached to a contract gives a count on the other "
         "side of the limit; SD-2 stands as rules silent when only another country's tax letter is held. It excludes and "
         "clears no supplier. A supplier the registry does not hold, or a tender the system does not hold, answers 404 with "
         "the id written out.")
    def get_supplier_due_diligence(supplier_id: str = sup_p,
                                   tender_id: str = Query(..., description="The tender the check is for, for example TND-9101.")):
        b = supplier_or_404(supplier_id)
        t = tender_or_404(tender_id)
        return due_diligence(b, t)

    @reg(app, "get", "/suppliers/{supplier_id}/due-diligence-checks", "list_due_diligence_checks",
         "List the due diligence checks saved on a supplier",
         "Read every due diligence check saved on one supplier, oldest first, for one tender or, with no tender given, for "
         "every tender: each with its version number, the tender, who wrote it and when, its rows (check, what the records "
         "show, source, mark), its proposal and its summary. A saved check is a proposal for the procurement officer, not a "
         "decision. With none saved the list is empty and a sentence says so. A supplier the registry does not hold answers "
         "404 with the id written out.")
    def list_due_diligence_checks(supplier_id: str = sup_p,
                                  tender_id: str | None = Query(None, description="Only checks for this tender.")):
        b = supplier_or_404(supplier_id)
        items = []
        for key, holder in d().get("pr_due_diligence_checks", {}).items():
            if holder.get("supplier_id") == b["id"] and (not tender_id or holder.get("tender_id") == tender_id.strip().upper()):
                items += holder.get("check_drafts", [])
        return listing(items, supplier_id=b["id"], sentence=(
            f"{len(items)} saved check{'' if len(items) == 1 else 's'} on {b['id']}." if items else
            f"No due diligence check is saved on {b['id']}."))

    @reg(app, "post", "/suppliers/{supplier_id}/due-diligence-checks", "save_due_diligence",
         "Save a supplier due diligence check for the procurement officer (draft)",
         "Save the due diligence check of one supplier for one tender: the tender's id, one row for each check, each with "
         "what the records show, the source and a mark (met, not met, recorded, declared interest, not a match, disagree, "
         "rules silent), the proposal (for the procurement officer, nothing found; for the procurement officer, a finding to "
         "weigh; for the procurement manager, an active debarment entry; for the procurement officer, a declared interest to "
         "manage; for the procurement officer, the records disagree; for the procurement manager, the rules do not cover it) "
         "and an optional summary. A row may carry the words of the supplier's papers it rests on (quotes, each with the "
         "paper's id), and the check may carry questions for the supplier. This is a draft: stored with who wrote it, a "
         "time and a version number, earlier versions kept. It changes nothing else: the supplier, its bids and the "
         "debarment list stay as they were, and no supplier is excluded or cleared. Refused with 422, and nothing saved, "
         "when a mark or the proposal is not one of the words above, no row is sent, or a quote is not in the paper it "
         "names. A supplier or a tender not held answers 404 and nothing is saved.")
    def save_due_diligence(body: DueDiligenceCheck, supplier_id: str = sup_p):
        b = supplier_or_404(supplier_id)
        t = tender_or_404(body.tender_id)
        texts = {x["paper_id"]: " ".join(x["text"].split()) for x in papers_of(d(), b["id"], st.settings.municipality_today)}
        wrong = [f"{q.source} is not a paper of {b['id']}" if q.source.strip().upper() not in texts else
                 f"the words given for {q.source.strip().upper()} are not in it"
                 for r in body.rows for q in r.quotes
                 if q.source.strip().upper() not in texts
                 or not quoted_in(q.words, texts[q.source.strip().upper()])]
        if wrong:
            raise HTTPException(422, "The check was not saved: " + "; ".join(dict.fromkeys(wrong)) + ". Nothing was saved.")
        checks = d().setdefault("pr_due_diligence_checks", {})
        holder = checks.setdefault(f"{b['id']}|{t['id']}", {"supplier_id": b["id"], "tender_id": t["id"]})
        draft = {"supplier_id": b["id"], "tender_id": t["id"],
                 "rows": [{k: v for k, v in r.model_dump().items() if k != "quotes" or v} for r in body.rows],
                 "proposal": body.proposal, "summary": body.summary}
        if body.questions_for_the_supplier:
            draft["questions_for_the_supplier"] = body.questions_for_the_supplier
        v = st.add_draft(holder, "check_drafts", draft, body.drafted_by)
        return {"applied": True, "kind": "draft", "supplier_id": b["id"], "tender_id": t["id"], "draft": v,
                "message": (f"Due diligence check version {v['version']} is saved on {b['id']} for {t['id']} as a draft. "
                            "Nothing else changed; no supplier was excluded or cleared.")}

    @reg(app, "get", "/debarments", "list_debarments", "List the debarment list",
         "List the entries of the debarment list (DEB-): id, the supplier, start date, end date and the reason as recorded, "
         "and worked out for the authority date whether each is active (an entry runs to the end of its end date), expired "
         "or not yet started. One filter, optional: a supplier id. A list that finds nothing answers 200 with an empty list "
         "and a sentence. It reads only.")
    def list_debarments(supplier_id: str | None = Query(None, description="A business id, for example BUS-2156.")):
        want = supplier_id.strip().upper() if supplier_id else ""
        items = []
        for e in d().get("pr_debarments", {}).values():
            if want and e.get("supplier_id") != want:
                continue
            state = ("active" if e["start_date"] <= today() <= e["end_date"] else
                     "expired" if e["end_date"] < today() else "not yet started")
            items.append({**e, "state": state, "start_written_out": long_date(e["start_date"]),
                          "end_written_out": long_date(e["end_date"])})
        looked = f"supplier {want}" if want else "every entry"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The debarment list holds no entry that matches."))

    @reg(app, "get", "/contracts", "list_contracts", "List the contracts with the authority",
         "List the contracts with the authority (CON-): id, title, supplier, tender (where one is held), value, period, "
         "status (completed or terminated), each milestone with its due and delivered dates, any termination with its "
         "recorded reason and whether it was for the supplier's default, and any document attached. One filter, optional: a "
         "supplier id. A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_contracts(supplier_id: str | None = Query(None, description="A business id, for example BUS-2108.")):
        want = supplier_id.strip().upper() if supplier_id else ""
        items = [c for c in d().get("pr_contracts", {}).values() if not want or c.get("supplier_id") == want]
        looked = f"supplier {want}" if want else "every contract"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The procurement system holds no contract that matches."))

    @reg(app, "get", "/contracts/{contract_id}", "get_contract", "Get one contract with its performance record",
         "Read one contract: id, title, supplier, tender, value, period, status, each milestone with its due and delivered "
         "dates, any termination with its recorded reason, and any document attached (for example a close-out report that "
         "gives its own count of late milestones). An id the system does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_contract(contract_id: str = Path(..., description="The contract's id, for example CON-9301.")):
        c = d().get("pr_contracts", {}).get(contract_id.strip().upper())
        if c is None:
            raise not_found("contract", contract_id, "The procurement system holds no contract with that id.")
        return c
