"""Revenue, part 1: the payers' rules and tables, coverage, and prior authorisation requests (Prior Authorisation Check).
The other parts register their operations on the same app: revenue_claims (claims, claim responses and Claim Denial
Review), revenue_coding (coding queries and Coding Query Review) and revenue_letters (patient bills, letters and Patient
Bill Explanation).

For a prior authorisation request the system measures each payer rule PR-1 to PR-9: the coverage on the planned date, the
payer's answer for the procedure, an approved authorisation that already covers it with the units left, each document the
payer asks for, the referral's procedure code against the request's, the units against the limit, self-pay and a pended
reply. The check sends nothing and never writes that a request is refused. The one change here is made in the name of the
authorisation officer: a request the check says is ready to send goes to the payer, once (AU-4).
"""

from __future__ import annotations

import re
from typing import ClassVar, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date
from ..seed_registry import name_of
from ..seed_revenue import DOC_KIND, FEES, FILING_LIMITS, NEEDED, POLICY_TOPICS, documents_asked, unit_limit
from . import revenue_claims, revenue_coding, revenue_letters
from .check_shared import as_date
from .decisions import SENT, ChangeModel, StaffId, holder, once, refused, signed
from .flow_shared import DraftModel, clean_proposal, flat, join, plural, received_only, words
from .revenue_shared import (approvals_for, coverage_active, coverage_of, coverage_whole, covers, flag_measure, measure,
                             patient_brief, payer_text, procedure_text, standings_sentence, window_text)

KEY = "revenue"
TITLE = "Revenue"
LINE = ("Coverage, prior authorisation requests with the payers' rules, claims and claim responses with the payers' reason "
        "codes, coding queries with the code table, patient bills and letters.")

DRAFTS = {"check_drafts": "authorisation_checks"}
MARK = Literal["met", "not met", "needed", "not needed", "satisfied", "complete", "incomplete", "missing", "pended", "disagree",
               "rules silent", "recorded", "does not apply"]
READY, BACK, NOT_NEEDED = ("for the authorisation officer, ready to send", "back to the clinic for documents",
                           "for the authorisation officer, not needed")
DISAGREE, SILENT = "for the authorisation officer, the records disagree", "for the authorisation officer, the rules are silent"
PROPOSAL = Literal["for the authorisation officer, ready to send", "back to the clinic for documents",
                   "for the authorisation officer, not needed", "for the authorisation officer, the records disagree",
                   "for the authorisation officer, the rules are silent"]
RULES = [f"PR-{n}" for n in range(1, 10)]
BOOKED = "booked, not sent"
CAUSES = {  # what makes the check give each proposal but ready to send
    SILENT: lambda m: m["standing"] == "rules silent",
    DISAGREE: lambda m: m["standing"] == "disagree",
    NOT_NEEDED: lambda m: (m["rule"], m["standing"]) in (("PR-8", "recorded"), ("PR-2", "not needed"), ("PR-3", "satisfied")),
    BACK: lambda m: (m["rule"], m["standing"]) in (("PR-1", "not met"), ("PR-4", "incomplete"), ("PR-4", "missing"),
                                                   ("PR-7", "not met"), ("PR-9", "pended")),
}


class CheckRow(DraftModel):
    check: str = Field(..., min_length=1, description=(
        "What the row checks, with the rule where there is one, for example: coverage on the planned date, or documents. A row "
        "for a vulnerable patient names the patient, for example: PAT-1153 vulnerability."))
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show, in one line, with the dates, units and figures as the system gave them. Where nothing was "
        "found, say so in plain words, for example: no earlier authorisation is on file."))
    rule: str = Field("-", description="The payer rule the row turns on, for example PR-1. A hyphen when there is none.")
    source: str = Field("-", description="The record the fact comes from, by id: the request, the coverage, the referral, an "
                                         "earlier authorisation, the patient. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "One of: met, not met, needed, not needed, satisfied, complete, incomplete, missing, pended, disagree, rules silent, "
        "recorded, does not apply."))

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Check(DraftModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each check, and a row of its own for a vulnerable "
                                                                "patient.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the authorisation officer, the rules are silent; for the authorisation officer, the records "
        "disagree; for the authorisation officer, not needed (self-pay, not needed or already satisfied); back to the clinic for "
        "documents (coverage not active on the planned date, a document incomplete or missing, units over the limit, or a "
        "pended request); for the authorisation officer, ready to send. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the authorisation officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class SendRequest(ChangeModel):
    NOTHING: ClassVar[str] = SENT
    sent_by: StaffId = Field(..., description="The staff id of the authorisation officer who sends the request, for example "
                                              "STF-9901.")


def units_text(code: str, n: int) -> str:
    return plural(n, "session") if code == "HX-PT105" else plural(n, "unit")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The revenue system of the simulated hospital and clinic network. It holds the coverage records with any eligibility "
        "reply from the payer; the prior authorisation requests with the payers' rules PR-1 to PR-9; the claims with their "
        "lines and the claim responses with the amounts by category and the payers' reason codes, with the denial rules DN-1 "
        "to DN-7; the coding queries with the documents and codes of each encounter, the simulated HX- code table and the coding "
        "rules CO-1 to CO-6; and the patient bills with the payments, the patient's question and the billing rules BL-1 to "
        "BL-7, and the letters sent. The three payers are ORG-501 Meridia Health Fund, ORG-502 Harbourline Health Insurance and "
        "ORG-503 Tallowby Mutual Health. For each case one read gives the whole case with every rule measured under "
        "added_by_the_organisation. The saves are drafts. Four changes are made in the name of a member of staff and refused "
        "when a rule forbids them: the authorisation officer sends a prior authorisation request (AU-4), the billing officer or "
        "the revenue manager decides a denied claim (AU-5), and the billing team leader corrects a bill to the claim response "
        "(AU-14) and sends an approved letter. Nothing here assigns a code."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    req_p = Path(..., description="The prior authorisation request's id, for example PA-8101.")

    def req_or_404(request_id: str, nothing: str = "Nothing else was looked up and nothing was saved.") -> dict:
        r = d().get("rv_authorisation_requests", {}).get(request_id.strip().upper())
        if r is None:
            raise not_found("prior authorisation request", request_id.strip().upper(),
                            "The revenue system holds no prior authorisation request with that id. "
                            f"{nothing}")
        return r

    # ------------------------------------------------------------ the measures of a request
    def check_of(r: dict) -> dict:
        pid, payer, code, planned, units = r.get("patient_id"), r.get("payer_id"), r.get("procedure_code"), r["planned_on"], r["units"]
        self_pay = payer is None
        cov = coverage_of(d(), r.get("coverage_id"))
        ref = d().get("ac_referrals", {}).get((r.get("referral_id") or "").upper())
        on = long_date(planned)
        out: list[dict] = []

        # PR-1 coverage
        if self_pay:
            out.append(measure("PR-1", "does not apply", f"{pid} has no coverage and pays for themselves (PR-8), so the rule "
                                                         "does not apply.", pid))
        elif cov is None:
            out.append(measure("PR-1", "not met", f"The revenue system holds no coverage record for {r['id']}.", r["id"]))
        else:
            active = coverage_active(cov, planned)
            last = cov.get("last_day")
            if active:
                tail = (" The planned date is the coverage's last day, and a coverage is active on its last day." if last == planned
                        else (f" Its last day is {long_date(last)}." if last else " It has no last day."))
                sentence = f"{cov['id']} with {payer_text(d(), cov['payer_id'])} is active on {on}, the planned date.{tail}"
            elif last and last < planned:
                sentence = (f"{cov['id']} is not active on {on}, the planned date: its last day was {long_date(last)}, "
                            f"{plural(days_between(last, planned), 'day')} before. The proof of coverage on that date is missing.")
            else:
                sentence = (f"{cov['id']} is not active on {on}, the planned date: its first day is "
                            f"{long_date(cov['first_day'])}. The proof of coverage on that date is missing.")
            out.append(measure("PR-1", "met" if active else "not met", sentence, cov["id"], coverage_id=cov["id"],
                               last_day=last, last_day_written_out=long_date(last) if last else None, active=active))

        # PR-2 whether authorisation is needed
        answer = None if self_pay else NEEDED.get(code, {}).get(payer)
        ref_code = (ref or {}).get("procedure_code")
        also = ""
        if ref_code and ref_code != code and not self_pay:
            other = NEEDED.get(ref_code, {}).get(payer)
            also = (f" For {procedure_text(ref_code)}, the code {ref['id']} names, {payer}'s rules say {other}." if other else
                    f" For {procedure_text(ref_code)}, the code {ref['id']} names, {payer}'s rules give no entry.")
        if self_pay:
            out.append(measure("PR-2", "does not apply", f"{pid} pays for themselves, so no payer's table applies (PR-8).", pid))
        elif answer is None:
            out.append(measure("PR-2", "rules silent", f"{payer}'s rules give no entry for {procedure_text(code)}: the payer's "
                                                       "rules do not say whether authorisation is needed for this procedure. "
                                                       "Whether it is needed cannot be told." + also, "the payer's rules",
                               answer="no entry"))
        else:
            out.append(measure("PR-2", answer, f"{payer}'s rules: authorisation is {answer} for {procedure_text(code)}.{also}",
                               "the payer's rules", answer=answer))

        # PR-3 and PR-6 an approval already on file
        own = r.get("status") == "approved" and bool(r.get("authorisation"))  # an approved request rests on its own approval
        approvals = [] if self_pay else [r] if own else approvals_for(d(), pid, payer, code, leave_out=r["id"])
        satisfied = None
        if self_pay:
            out.append(measure("PR-3", "does not apply", "No payer rule applies to a patient who pays for themselves.", pid))
            out.append(measure("PR-6", "does not apply", "No payer rule applies to a patient who pays for themselves.", pid))
        elif not approvals:
            none = f"No approved authorisation from {payer} for {pid} and {code} is on file, so the rule does not apply."
            out.append(measure("PR-3", "does not apply", none, r["id"]))
            out.append(measure("PR-6", "does not apply", none, r["id"]))
        else:
            for a in approvals:
                auth = a["authorisation"]
                inside = covers(a, planned)
                left = auth["units_approved"] - auth["units_used"]
                ok = inside and (auth["units_approved"] if own else left) >= units
                satisfied = satisfied or (a["id"] if ok else None)
                out.append(measure("PR-6", "met" if inside else "not met",
                                   f"{a['id']} covers {on}, inside {window_text(a)}." if inside else
                                   f"{a['id']} does not cover {on}: its window is {window_text(a)}.", a["id"],
                                   approval_id=a["id"], first_day=auth["first_day"], last_day=auth["last_day"], inside=inside))
                rest = ("is this request's own approval" if own else
                        f"has {left} left after {auth['units_used']} used; {units} asked")
                out.append(measure("PR-3", "satisfied" if ok else "not met", (
                    f"{a['id']}, approved by {payer} on {long_date(auth['approved_on'])} for "
                    f"{units_text(code, auth['units_approved'])}, {rest}. "
                    + ("Authorisation is satisfied and no new request is needed." if ok else
                       "It does not satisfy this request.")), a["id"], approval_id=a["id"], units_left=left,
                    units_asked=units, inside=inside))

        # PR-4 documents
        docs_asked: list[dict] = []
        if self_pay:
            out.append(measure("PR-4", "does not apply", "No payer asks for documents for a patient who pays for themselves.", pid))
        elif answer == "not needed":
            out.append(measure("PR-4", "does not apply", "Authorisation is not needed, so no documents are asked for.", r["id"]))
        elif satisfied:
            out.append(measure("PR-4", "does not apply", f"Authorisation is satisfied by {satisfied}, so no documents are asked "
                                                         "for.", satisfied))
        elif answer is None:
            out.append(measure("PR-4", "rules silent", f"{payer}'s rules give no entry for {code}, so the documents {payer} asks "
                                                       "for cannot be told. Held: " + join(x["document"] for x in r["documents"]) +
                               ".", "the payer's rules"))
        else:
            asked_for = " ".join(x.get("words", "") for x in r.get("payer_replies", []) if x.get("outcome") == "pended").lower()
            held = {x["document"]: x for x in r.get("documents", [])}
            for name in documents_asked(payer, code):
                h = held.get(name)
                state = "missing" if h is None else ("incomplete" if h.get("lacking") else "complete")
                kind = h["kind"] if h else DOC_KIND[name]
                if h is None:
                    sentence = f"The {name} ({kind}) that {payer} asks for is not held."
                elif h.get("lacking"):
                    sentence = (f"The {name} ({kind}) by {h['by']} is held but incomplete: it lacks {h['lacking']}.")
                else:
                    sentence = f"The {name} ({kind}) by {h['by']}, dated {long_date(h['dated'])}, is held and complete."
                if h is not None and name in asked_for:
                    sentence += f" This is the item {payer} asked for when it pended the request."
                docs_asked.append({"document": name, "kind": kind, "state": state, "sentence": sentence})
            counts: dict = {}
            for x in docs_asked:
                counts.setdefault(x["state"], []).append(x)
            overall = "missing" if "missing" in counts else ("incomplete" if "incomplete" in counts else "complete")
            kinds = {}
            for x in docs_asked:
                kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
            if overall == "complete":
                sentence = (f"{plural(len(docs_asked), 'document')} complete: " +
                            join(f"{n} {k}" for k, n in kinds.items()) + ".")
            else:
                sentence = " ".join(x["sentence"] for x in docs_asked if x["state"] != "complete")
            out.append(measure("PR-4", overall, sentence, r["id"], documents=docs_asked))

        # PR-5 referral and request
        if not r.get("referral_id"):
            out.append(measure("PR-5", "not met", f"No referral is named on {r['id']}.", r["id"]))
        elif ref is None:
            out.append(measure("PR-5", "not met", f"The access system holds no referral {r['referral_id']} for {r['id']}.",
                               r["id"]))
        elif ref_code == code:
            out.append(measure("PR-5", "met", f"{ref['id']} names {procedure_text(code)}, the code {r['id']} names.", ref["id"],
                               referral_code=ref_code, request_code=code))
        else:
            out.append(measure("PR-5", "disagree", f"{ref['id']} gives {procedure_text(ref_code)}; {r['id']} gives "
                                                   f"{procedure_text(code)}. Both stand; neither is chosen.", ref["id"],
                               referral_code=ref_code, request_code=code))

        # PR-7 units
        if self_pay:
            out.append(measure("PR-7", "does not apply", "No payer limit applies to a patient who pays for themselves.", pid))
        else:
            limit = unit_limit(payer, code)
            within = units <= limit
            exact = " exactly the limit; units equal to the limit are within it" if units == limit else ""
            out.append(measure("PR-7", "met" if within else "not met",
                               f"{units_text(code, units)} asked against {payer}'s limit of {limit} for one authorisation:"
                               f"{exact or (' within it' if within else ' over it by ' + str(units - limit))}.", r["id"],
                               units_asked=units, limit=limit))

        # PR-8 self-pay
        if self_pay:
            out.append(measure("PR-8", "recorded", f"{pid} has no coverage and pays for themselves. No payer rule applies and no "
                                                   "request goes to any payer.", pid))
        else:
            out.append(measure("PR-8", "does not apply", f"{pid} is covered by {payer_text(d(), payer)}, so the rule does not "
                                                         "apply.", r.get("coverage_id") or pid))

        # PR-9 pended
        pended = [x for x in r.get("payer_replies", []) if x.get("outcome") == "pended"]
        if r.get("status") == "pended" and pended:
            last = pended[-1]
            out.append(measure("PR-9", "pended", f"{payer} pended {r['id']} on {long_date(last['on'])} and asked for: "
                                                 f"\"{last['words']}\". The request stays open and is not refused. No new "
                                                 "request is sent for the same item while it is pended.", r["id"],
                               pended_on=last["on"], asked_for=last["words"]))
        elif r.get("status") == "sent":
            by_whom = f" by {r['sending']['by']} {r['sending']['name']}" if r.get("sending") else ""
            out.append(measure("PR-9", "recorded", f"{r['id']} was sent to {payer_text(d(), payer)} on {long_date(r['sent_on'])}"
                                                   f"{by_whom} and waits for the payer's answer. No second request is sent while "
                                                   "it waits.", r["id"], sent_on=r["sent_on"]))
        else:
            out.append(measure("PR-9", "does not apply", f"{r['id']} is not pended.", r["id"]))

        f = flag_measure(d(), pid)
        if f:
            out.append(f)

        by = {m["rule"]: m["standing"] for m in out if m["rule"].startswith("PR-") and m["rule"] not in ("PR-3", "PR-6")}
        pr3 = [m["standing"] for m in out if m["rule"] == "PR-3"]
        pr6 = [m["standing"] for m in out if m["rule"] == "PR-6"]
        by["PR-3"] = "satisfied" if "satisfied" in pr3 else pr3[0]
        by["PR-6"] = "met" if "met" in pr6 else pr6[0]
        by = {k: by[k] for k in RULES}
        if r.get("status") == "sent":
            proposal = None  # it is with the payer: there is nothing to propose until the answer comes
        elif "rules silent" in by.values():
            proposal = SILENT
        elif by["PR-5"] == "disagree":
            proposal = DISAGREE
        elif self_pay or by["PR-2"] == "not needed" or by["PR-3"] == "satisfied":
            proposal = NOT_NEEDED
        elif (by["PR-1"] == "not met" or by["PR-4"] in ("incomplete", "missing") or by["PR-7"] == "not met"
              or by["PR-9"] == "pended"):
            proposal = BACK
        else:
            proposal = READY
        return {"rule_measures": out, "standing_by_rule": by, "documents_asked": docs_asked,
                "approvals_on_file": [{"id": a["id"], **a["authorisation"], "window_written_out": window_text(a),
                                       "covers_the_planned_date": covers(a, planned),
                                       "units_left": a["authorisation"]["units_approved"] - a["authorisation"]["units_used"]}
                                      for a in approvals],
                "proposal_the_rules_give": proposal}

    def whole(r: dict) -> dict:
        m = check_of(r)
        cov = coverage_of(d(), r.get("coverage_id"))
        ref = d().get("ac_referrals", {}).get((r.get("referral_id") or "").upper())
        return {**received_only(r, DRAFTS), "added_by_the_organisation": {
            "day_of_the_check": long_date(today()),
            "planned_on_written_out": long_date(r["planned_on"]),
            "booked_on_written_out": long_date(r["booked_on"]),
            "patient": patient_brief(d(), r.get("patient_id")),
            "payer": {"id": r.get("payer_id"), "name": name_of(d(), r.get("payer_id"))} if r.get("payer_id") else None,
            "procedure": {"code": r.get("procedure_code"), "name": procedure_text(r.get("procedure_code"))},
            "clinic": {"id": r.get("clinic_id"), "name": name_of(d(), r.get("clinic_id"))},
            "coverage": coverage_whole(d(), cov, r["planned_on"]) if cov else None,
            "referral": ({"id": ref["id"], "procedure_code": ref.get("procedure_code"), "service": ref.get("service"),
                          "received_on": ref.get("received_on"), "referring_practitioner": ref.get("referring_practitioner"),
                          "referring_organisation": ref.get("referrer_organisation_id")} if ref else None),
            "payer_replies_written_out": [{"on": long_date(x["on"]), "outcome": x["outcome"], "words": x["words"]}
                                          for x in r.get("payer_replies", [])],
            "rule_measures": m["rule_measures"],
            "standing_by_rule": m["standing_by_rule"],
            "standings_sentence": standings_sentence(m["rule_measures"]),
            "documents_asked": m["documents_asked"],
            "approvals_on_file": m["approvals_on_file"],
            "proposal_the_rules_give": m["proposal_the_rules_give"],
            "note": "This read sends no request and decides none. A pended request is open, not refused.",
        }}

    # ------------------------------------------------------------ rules and tables
    @reg(app, "get", "/payer-rules", "get_payer_rules", "Get the payers' prior authorisation rules PR-1 to PR-9",
         "Read the payers' rules for prior authorisation, PR-1 to PR-9, each with its id, title and words; the table of whether "
         "authorisation is needed per procedure and payer (needed, not needed, or no entry when the payer's row is empty); the "
         "documents each payer asks for per procedure, by kind (clinical, administrative, from the patient); and the unit limit "
         "per payer for one authorisation. A coverage is active on its last day; units equal to the limit are within it. It "
         "judges no request: the check of a request does that.")
    def get_payer_rules():
        table = [{"procedure_code": c, "procedure": procedure_text(c),
                  **{p: NEEDED[c].get(p, "no entry") for p in ("ORG-501", "ORG-502", "ORG-503")}} for c in NEEDED]
        docs = [{"procedure_code": c, **{p: documents_asked(p, c) for p in ("ORG-501", "ORG-502", "ORG-503")}} for c in NEEDED]
        limits = [{"procedure_code": c, **{p: unit_limit(p, c) for p in ("ORG-501", "ORG-502", "ORG-503")}} for c in NEEDED]
        return listing(list(d().get("rv_payer_rules", {}).values()), authorisation_table=table, documents_asked=docs,
                       unit_limits=limits, sentence="The payers' rules are PR-1 to PR-9.")

    @reg(app, "get", "/payer-tables", "get_payer_tables", "Get the payers' reason codes, fee tables, filing limits and the denial rules",
         "Read each payer's reason codes (code, the payer's words, track clinical or administrative, and who carries the amount: "
         "the organisation under the contract, the patient, or the payer's own correction), each payer's agreed fee per "
         "procedure for one unit, each payer's filing limit for an appeal or a corrected claim (ORG-501 20 working days, ORG-502 "
         "60 calendar days, ORG-503 45 calendar days, from the day after the claim response; the last date counts), and the "
         "denial rules DN-1 to DN-7. It reads only.")
    def get_payer_tables():
        return listing(list(d().get("rv_reason_codes", {}).values()), fee_tables=FEES,
                       filing_limits={p: {"limit": n, "kind_of_day": k} for p, (n, k) in FILING_LIMITS.items()},
                       denial_rules=list(d().get("rv_denial_rules", {}).values()),
                       sentence=f"{len(d().get('rv_reason_codes', {}))} reason codes across the three payers.")

    @reg(app, "get", "/coding-rules", "get_code_table_and_coding_rules", "Get the HX- code table and the coding rules CO-1 to CO-6",
         "Read the organisation's simulated HX- code table, each code with its kind (procedure or diagnosis), its name and, for a "
         "diagnosis, the documentation it requires (empty when the table gives none), and the coding rules CO-1 to CO-6. An open "
         "query on its 7th working day is not overdue; more than 7 is overdue. It suggests no code.")
    def get_code_table_and_coding_rules():
        return listing(list(d().get("rv_codes", {}).values()), coding_rules=list(d().get("rv_coding_rules", {}).values()),
                       sentence=f"{len(d().get('rv_codes', {}))} codes in the table and the coding rules CO-1 to CO-6.")

    @reg(app, "get", "/billing-rules", "get_billing_rules", "Get the billing rules BL-1 to BL-7",
         "Read the billing rules BL-1 to BL-7 that a patient bill is explained by, each with its id, title and words, and the "
         "list of questions the rules answer, in the words the billing desk logs a patient's question with. A balance of exactly "
         "USD 200.00 can be paid in instalments; the due date is 30 calendar days after the bill date and is not moved. It reads "
         "only.")
    def get_billing_rules():
        return listing(list(d().get("rv_billing_rules", {}).values()), questions_the_rules_answer=POLICY_TOPICS,
                       sentence="The billing rules are BL-1 to BL-7.")

    # ------------------------------------------------------------ coverage
    @reg(app, "get", "/coverage", "list_coverage", "List coverage records",
         "List the coverage records: id, patient_id, payer_id, member_number, first_day, last_day (empty when open) and any "
         "eligibility replies from the payer. Filters, both optional: a patient and a payer. A list that finds nothing answers "
         "200 with an empty list and a sentence. It reads only.")
    def list_coverage(patient_id: str | None = Query(None, description="Only this patient's coverage, for example PAT-1151."),
                      payer_id: str | None = Query(None, description="Only coverage with this payer, for example ORG-501.")):
        items = [c for c in d().get("rv_coverage", {}).values()
                 if (not patient_id or c.get("patient_id") == patient_id.strip().upper())
                 and (not payer_id or c.get("payer_id") == payer_id.strip().upper())]
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("payer", payer_id)) if v]
        looked = "; ".join(parts) or "every coverage record"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The revenue system holds no coverage record that matches."))

    @reg(app, "get", "/coverage/{coverage_id}", "get_coverage", "Get one coverage record, active on a date",
         "Read one coverage record: id, patient_id, payer_id, member_number, first_day, last_day and eligibility_replies. Under "
         "added_by_the_organisation: the payer by name, the window written out, each eligibility reply written out, whether the "
         "record and a reply differ with the system's sentence \"the coverage record and the payer's eligibility reply differ\", "
         "and, when a date is given, whether the coverage is active on it (a coverage is active on its last day). A text that "
         "is not a date is refused with 422. An id the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_coverage(coverage_id: str = Path(..., description="The coverage id, for example COV-8002."),
                     on: str | None = Query(None, description="A date as YYYY-MM-DD or 1 Nov 2026 to say whether the coverage is "
                                                                   "active on it.")):
        c = coverage_of(d(), coverage_id)
        if c is None:
            raise not_found("coverage record", coverage_id.strip().upper(),
                            "The revenue system holds no coverage record with that id. Nothing else was looked up.")
        day = as_date(re.split(r"[Tt ](?=\d\d:)", on.strip())[0]) if on else None  # a time after the date is left out
        if on and day is None:
            raise HTTPException(422, f"{on} is not a date. Write it as 1 Nov 2026 or 2026-11-01. Nothing else was looked up.")
        return coverage_whole(d(), c, day)

    # ------------------------------------------------------------ prior authorisation
    @reg(app, "get", "/authorisation-requests", "list_authorisation_requests", "List or search prior authorisation requests",
         "List the prior authorisation requests as held: id, patient_id, payer_id (empty for a patient who pays for themselves), "
         "coverage_id, procedure_code, units, planned_on, booked_on, referral_id, clinic_id, documents, status (booked, not "
         "sent; sent; pended; approved), sent_on, payer_replies and, for an approved one, the authorisation with its window and "
         "units. A request sent here also gives sending: who sent it, when, to which payer and with which documents. "
         "Filters, all optional: a patient, a payer, a status and words. The words match any word, never all of them, over the "
         "id, the patient, the payer and the procedure code and name; with no words everything is listed. A list that finds "
         "nothing answers 200 with an empty list and a sentence. Saved checks are not listed: drafts_on_file counts them. It "
         "reads only.")
    def list_authorisation_requests(
            patient_id: str | None = Query(None, description="Only requests of this patient, for example PAT-1151."),
            payer_id: str | None = Query(None, description="Only requests to this payer, for example ORG-501."),
            status: str | None = Query(None, description="booked, not sent; sent; pended; or approved."),
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = []
        for r in d().get("rv_authorisation_requests", {}).values():
            if patient_id and r.get("patient_id") != patient_id.strip().upper():
                continue
            if payer_id and r.get("payer_id") != payer_id.strip().upper():
                continue
            if status and flat(r.get("status")) != flat(status):
                continue
            if want and not want & set(words(" ".join([r["id"], r.get("patient_id") or "", r.get("payer_id") or "",
                                                       procedure_text(r.get("procedure_code"))]))):
                continue
            items.append(received_only(r, DRAFTS))
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("payer", payer_id), ("status", status)) if v]
        if want:
            parts.append(f"any of the words {', '.join(sorted(want))}")
        looked = "; ".join(parts) or "every request"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The revenue system holds no prior authorisation request that "
                                        "matches."))

    @reg(app, "get", "/authorisation-requests/{request_id}", "get_prior_authorisation", "Get one prior authorisation request as held",
         "Read one prior authorisation request as held: id, patient_id, payer_id (empty for self-pay), coverage_id, "
         "procedure_code, units, planned_on, booked_on, referral_id, clinic_id, documents (each with its name, kind, who it is by, "
         "its date and what it lacks, empty when nothing), status, sent_on, payer_replies (each with its date, outcome approved "
         "or pended, and the payer's words) and authorisation (the approved window and units, empty unless approved). A request "
         "sent here also gives sending: who sent it, when, to which payer and with which documents. Nothing is "
         "worked out here: the check read measures each rule. Saved checks are not part of this read: drafts_on_file only "
         "counts them. An id the system does not hold answers 404 with the id written out.")
    def get_prior_authorisation(request_id: str = req_p):
        return received_only(req_or_404(request_id), DRAFTS)

    @reg(app, "get", "/authorisation-requests/{request_id}/check", "get_authorisation_check",
         "Get one prior authorisation request with every payer rule measured",
         "Read one request whole, in one call, with each of PR-1 to PR-9 measured. First the request as held. Then, under "
         "added_by_the_organisation: the planned and booked dates written out; the patient from the register with the contact "
         "preference and any vulnerability flag with its reason; the payer, the procedure and the clinic by name; the coverage "
         "record with whether it is active on the planned date (active on its last day) and any eligibility reply; the referral "
         "with the procedure code it names; the payer's replies written out; rule_measures, one or more for each rule with a "
         "standing in the words of the marks (met, not met, needed, not needed, satisfied, complete, incomplete, missing, "
         "pended, disagree, rules silent, recorded, does not apply), a sentence, a source and the facts: the coverage's last "
         "day, the payer's answer (or the system's sentence that the payer's rules do not say), each approved authorisation with "
         "whether its window covers the planned date and the units left (an approved request is measured against its own "
         "approval), each document asked with complete, incomplete or missing, the "
         "referral's code against the request's, the units against the limit (equal to the limit is within it), "
         "and a pended reply with what the payer asked for; a row of its own for a flagged patient. standing_by_rule gives one "
         "standing per rule; proposal_the_rules_give follows the order of the proposals. For a request that is sent and waits for "
         "the payer, PR-9 says when it was sent and the proposal is empty. The read sends nothing and never "
         "says a request is refused. An id the system does not hold answers 404 with the id written out.")
    def get_authorisation_check(request_id: str = req_p):
        return whole(req_or_404(request_id))

    @reg(app, "get", "/authorisation-requests/{request_id}/checks", "list_authorisation_checks",
         "List the authorisation checks saved on a request",
         "Read every check saved on one prior authorisation request, oldest first, each with its version number, who wrote it "
         "and when, its rows (check, what the records show, rule, source, mark), its proposal and its summary. A saved check is "
         "a proposal for the authorisation officer, not a decision. With none saved the list is empty and a sentence says so. An "
         "id the system does not hold answers 404 with the id written out.")
    def list_authorisation_checks(request_id: str = req_p):
        r = req_or_404(request_id)
        items = r.get("check_drafts", [])
        return listing(items, request_id=r["id"], sentence=(
            f"{plural(len(items), 'saved check')} on {r['id']}." if items else f"No authorisation check is saved on {r['id']}."))

    @reg(app, "post", "/authorisation-requests/{request_id}/checks", "save_authorisation_check",
         "Save a prior authorisation check for the authorisation officer (draft)",
         "Save the check of one prior authorisation request: one row for each check and a row of its own for a vulnerable "
         "patient, each with what the records show, the rule, the source and a mark (met, not met, needed, not needed, "
         "satisfied, complete, incomplete, missing, pended, disagree, rules silent, recorded, does not apply), then the "
         "proposal (for the authorisation officer, ready to send; back to the clinic for documents; for the authorisation "
         "officer, not needed; for the authorisation officer, the records disagree; for the authorisation officer, the rules "
         "are silent) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with "
         "earlier versions kept. It changes nothing else: the request's status stays as it was and nothing is sent to a payer. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An "
         "id the system does not hold answers 404 and nothing is saved.")
    def save_authorisation_check(body: Check, request_id: str = req_p):
        r = req_or_404(request_id)
        v = st.add_draft(r, "check_drafts", {"request_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": f"Check version {v['version']} is saved on {r['id']} as a draft. The request itself is unchanged and "
                           "nothing was sent."}

    @reg(app, "post", "/authorisation-requests/{request_id}/send", "send_authorisation_request",
         "Send a prior authorisation request to the payer (change)",
         "Record that the authorisation officer (sent_by, a staff id) sent one prior authorisation request to its payer. The check "
         "of the request is read again, and the request goes only when it says ready to send (AU-3, AU-4). It sets the status to "
         "sent and sent_on to the organisation's day, and keeps who sent it, to which payer and with which documents. The "
         "simulated organisation sends nothing real. Refused with 404 for a request or a member of staff that is not held. "
         "Refused with 409 when the person is not the authorisation officer (AU-1); the request was sent here already (AU-2); it "
         "is approved, as only a request that is booked and not sent goes to the payer; the payer's rules are silent (PR-2); the "
         "referral and the request disagree (PR-5); no authorisation is needed, because the patient pays for themselves (PR-8), "
         "the payer asks for none (PR-2) or an approval covers it (PR-3); or the coverage is not active on the planned date "
         "(PR-1), a document is incomplete or missing (PR-4), the units are over the limit (PR-7) or the payer has pended it "
         "(PR-9). The refusal quotes the sentence of each rule that stands in the way. Refused with 422 when sent_by is missing "
         "or blank. Every refusal ends by saying that nothing was sent.")
    def send_authorisation_request(body: SendRequest, request_id: str = req_p):
        with st.lock:
            r = req_or_404(request_id, SENT)
            person = holder(d(), body.sent_by, "AU-4", nothing=SENT)
            once(r, "sending", "The sending", SENT)
            if r.get("status") not in (BOOKED, "pended"):
                raise refused(f"The status of {r['id']} is {r.get('status')}. Only a request that is booked and not sent goes to the "
                              "payer (AU-4).", SENT)
            m = check_of(r)
            if m["proposal_the_rules_give"] != READY:
                why = [f"{x['rule']}: {x['sentence']}" for x in m["rule_measures"] if CAUSES[m["proposal_the_rules_give"]](x)]
                raise refused(f"{r['id']} is not ready to send (AU-4). {' '.join(why)}", SENT)
            documents = [x["document"] for x in m["documents_asked"]]
            r["status"], r["sent_on"] = "sent", today()
            r["sending"] = signed(st, person, body.note, payer_id=r["payer_id"], documents=documents)
            st.save()
            return {"applied": True, "kind": "change", "request_id": r["id"], "request": received_only(r, DRAFTS),
                    "message": f"{r['id']} is recorded as sent to {payer_text(d(), r['payer_id'])} on {long_date(today())} by "
                               f"{person['id']} {person['name']}, with {plural(len(documents), 'document')}: {join(documents)}. It "
                               "waits for the payer's answer. Nothing real was sent: the organisation is simulated."}

    revenue_claims.register(app, ctx)
    revenue_coding.register(app, ctx)
    revenue_letters.register(app, ctx)
    return app
