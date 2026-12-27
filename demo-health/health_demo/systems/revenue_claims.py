"""Revenue, part 2: claims with their lines, claim responses with the amounts by category and the payers' reason codes, and
the denial rules DN-1 to DN-7 (Claim Denial Review), registered on the revenue app.

For each line of a claim the system reads the latest claim response: a line paid in full, or a denied or not covered amount
with the reason code's entry in the payer's table (words, track, who carries it), read against the records the rule names:
an approved authorisation covering the date of service and whether the line carried the reference (DN-4), another claim
for the same patient, date and code that was paid (DN-5), the agreed fee against the eligible amount (DN-6), and the coverage
record against the payer's eligibility replies (DN-7). It works out the filing limit (DN-3) and gives no chance of success.
The one change is made in the name of the billing officer or the revenue manager: the step the rules give for a denied claim,
an appeal, a corrected claim or the adjustment accepted, on or before the last filing date, once (AU-5).
"""

from __future__ import annotations

import copy
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_registry import name_of
from ..seed_revenue import ORG_CONTRACT, PATIENT
from .decisions import CHANGED, ChangeModel, OptionalText, StaffId, holder, once, refused, signed
from .flow_shared import DraftModel, clean_proposal, flat, join, plural, received_only, words
from .revenue_shared import (agreed_fee, approvals_for, coverage_active, coverage_of, coverage_whole,
                             covers, eligibility_differences, filing_limit, flag_measure, latest_response, line_state,
                             measure, money, patient_brief, payer_text, reason_entry, response_line,
                             responses_of, standings_sentence, window_text)

DRAFTS = {"review_drafts": "denial_reviews"}
MARK = Literal["paid", "records contradict", "records support", "disagree", "rules silent", "in time", "limit passed", "recorded"]
APPEAL, CORRECT, ACCEPT = ("for the billing officer, appeal", "for the billing officer, correct and resubmit",
                           "for the billing officer, accept the adjustment")
DISAGREE, SILENT = "for the billing officer, the records disagree", "for the billing officer, the rules are silent"
PROPOSAL = Literal["for the billing officer, appeal", "for the billing officer, correct and resubmit",
                   "for the billing officer, accept the adjustment", "for the billing officer, the records disagree",
                   "for the billing officer, the rules are silent"]
STEPS = {"appeal": APPEAL, "send a corrected claim": CORRECT, "accept the adjustment": ACCEPT}
APPEALED, CORRECTED, REPLACED, ACCEPTED = ("appeal sent", "corrected claim sent", "replaced by a corrected claim",
                                           "adjustment accepted")


class ReviewRow(DraftModel):
    claim_line: str = Field(..., min_length=1, description=(
        "The claim line, for example: line 1 HX-PE420. Filing limit (or a hyphen) for the filing limit row; the patient's id for a vulnerable "
        "patient's row."))
    payers_reason: str = Field("-", description="The payer's reason code and words as the system gave them, for example: MHF-01 "
                                                "no prior authorisation on file. A hyphen for a paid line or the limit row.")
    amount: str = Field("-", description="The amount as the system gave it, for example USD 1,850.00. A hyphen when none.")
    track: str = Field("-", description="clinical, administrative or cannot be told, as the payer's table gives it. A hyphen when "
                                        "none.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the records show against the reason, in one line, with the dates and figures as the system gave them. Where "
        "nothing was found, say so in plain words."))
    mark: MARK = Field(..., description="One of: paid, records contradict, records support, disagree, rules silent, in time, "
                                        "limit passed, recorded.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Review(DraftModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each claim line, a row for the filing limit, and a "
                                                                 "row of its own for a vulnerable patient.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies to any line: for the billing officer, the rules are silent; for the billing officer, the records "
        "disagree; for the billing officer, appeal (a denial the records contradict with the reference on the line); for the "
        "billing officer, correct and resubmit (the reference missing from the line); for the billing officer, accept the "
        "adjustment (every denial supported). Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the billing officer. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class DenialDecision(ChangeModel):
    decided_by: StaffId = Field(..., description="The staff id of the billing officer or the revenue manager who decides, for "
                                                 "example STF-9902.")
    decision: Literal["appeal", "send a corrected claim", "accept the adjustment"] = Field(..., description=(
        "The step: appeal, send a corrected claim, or accept the adjustment."))
    grounds: OptionalText = Field("", description="The grounds of the appeal. Needed for an appeal, and may be left empty for the "
                                                  "other two.")

    @model_validator(mode="after")
    def _an_appeal_has_grounds(self):
        if self.decision == "appeal" and not self.grounds:
            raise ValueError(f"grounds: the grounds are needed for an appeal. {self.NOTHING}")
        return self


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    clm_p = Path(..., description="The claim's id, for example CLM-8201.")

    def claim_or_404(claim_id: str, nothing: str = "Nothing else was looked up and nothing was saved.") -> dict:
        c = d().get("rv_claims", {}).get(claim_id.strip().upper())
        if c is None:
            raise not_found("claim", claim_id.strip().upper(), "The revenue system holds no claim with that id. "
                                                               f"{nothing}")
        return c

    def others_same(c: dict, code: str) -> list[dict]:
        out = []
        for o in d().get("rv_claims", {}).values():
            if o["id"] == c["id"] or o.get("patient_id") != c.get("patient_id") or o.get("service_on") != c.get("service_on"):
                continue
            for ln in o.get("lines", []):
                if ln.get("procedure_code") != code:
                    continue
                resp = latest_response(d(), o["id"])
                rl = response_line(resp, ln["line"])
                out.append({"claim_id": o["id"], "line": ln["line"], "status": o.get("status"), "state": line_state(rl),
                            "paid": money((rl or {}).get("paid")), "response_id": resp["id"] if resp else None,
                            "response_on": resp["received_on"] if resp else None})
        return out

    def read_line(c: dict, ln: dict, rl: dict | None, resp: dict | None) -> dict:
        n, code, payer = ln["line"], ln["procedure_code"], c.get("payer_id")
        label = f"line {n} {code}"
        state = line_state(rl)
        fee = agreed_fee(payer, code, ln.get("units", 1))
        base = {"line": n, "procedure_code": code, "billed": money(ln["billed"]), "state": state,
                "authorisation_ref_on_the_line": ln.get("authorisation_ref"), "agreed_fee": fee,
                "difference_from_the_agreed_fee": money(ln["billed"] - fee) if fee is not None else None}
        if rl is None:
            return measure("DN-1", "recorded", f"No claim response is held for {label} yet.", c["id"], item=label, **base)
        base.update({k: rl.get(k) for k in ("eligible", "paid", "patient_share", "patient_share_kind", "not_covered",
                                             "not_covered_code", "denied", "denied_code", "payer_words", "pended")})
        if state == "pended":
            return measure("DN-1", "recorded", f"{label} is pended by the payer, not refused: \"{rl.get('payer_words') or ''}\".",
                           resp["id"], item=label, **base)
        if state == "paid in full":
            return measure("DN-1", "paid", f"{label} is paid: {usd(rl.get('paid', 0))} by the payer"
                                           f"{', patient share ' + usd(rl['patient_share']) if rl.get('patient_share') else ''}.",
                           resp["id"], item=label, **base)
        code_sent = rl.get("denied_code") if rl.get("denied") else rl.get("not_covered_code")
        amount = money(rl.get("denied") or rl.get("not_covered"))
        entry = reason_entry(d(), code_sent, payer)
        base.update({"reason_code": code_sent, "amount": amount, "amount_written_out": usd(amount)})
        if entry is None:
            sent = f"the payer's words as sent: \"{rl['payer_words']}\"" if rl.get("payer_words") else "the payer sent no words with it"
            return measure("DN-2", "rules silent", f"{code_sent} on {label}, {usd(amount)}: this reason code is not in the payer's "
                                                   f"table ({payer}). The track cannot be told; {sent}.", resp["id"], item=label,
                           track="cannot be told", carried_by="cannot be told", step=None, **base)
        base.update({"payer_table_words": entry["words"], "track": entry["track"], "carried_by": entry["carried_by"]})
        head = (f"{code_sent} on {label}, {usd(amount)}: \"{entry['words']}\", {entry['track']}, carried by "
                f"{entry['carried_by']} in {payer}'s table.")
        kind = entry["reads_against"]
        if kind == "authorisation":
            found = [a for a in approvals_for(d(), c["patient_id"], payer, code) if covers(a, c["service_on"])]
            if not found:
                return measure("DN-4", "records support", f"{head} No approved authorisation from {payer} for "
                                                          f"{c['patient_id']} and {code} covers {long_date(c['service_on'])}.",
                               resp["id"], item=label, step=None, approvals=[], **base)
            a = found[0]
            on_line = ln.get("authorisation_ref") == a["id"]
            step = "appeal" if on_line else "correct and resubmit"
            where = (f"and the claim line carries the reference {a['id']}. The step the rule gives is an appeal." if on_line else
                     "and the reference is missing from the claim line. The step the rule gives is a corrected claim with the "
                     "reference.")
            return measure("DN-4", "records contradict", f"{head} The records contradict the denial: {a['id']}, approved by "
                                                         f"{payer} on {long_date(a['authorisation']['approved_on'])}, covers "
                                                         f"{long_date(c['service_on'])} (inside {window_text(a)}), {where}",
                           a["id"], item=label, step=step, approvals=[a["id"]], reference_on_the_line=on_line, **base)
        if kind == "duplicate":
            others = others_same(c, code)
            paid = [o for o in others if o["state"] in ("paid in full", "paid in part")]
            if paid:
                o = paid[0]
                return measure("DN-5", "records support", f"{head} The records support the denial: {o['claim_id']}, for the same "
                                                          f"patient, date of service and code, was paid {usd(o['paid'])} in "
                                                          f"{o['response_id']} on {long_date(o['response_on'])}.",
                               o["claim_id"], item=label, step=None, other_claims=others, **base)
            return measure("DN-5", "records contradict", f"{head} The records contradict the denial: no other claim for the same "
                                                         "patient, date of service and code has been paid.", c["id"],
                           item=label, step="appeal", other_claims=others, **base)
        if kind == "fee":
            if fee is None:
                return measure("DN-6", "rules silent", f"{head} The payer's fee table gives no agreed fee for {code}.", c["id"],
                               item=label, step=None, **base)
            if money(rl.get("eligible")) == fee:
                return measure("DN-6", "records support", f"{head} The records support the denial: the agreed fee is {usd(fee)} "
                                                          f"and the eligible amount is {usd(rl['eligible'])}; billed "
                                                          f"{usd(ln['billed'])}, difference {usd(ln['billed'] - fee)}. The "
                                                          "difference is carried by the organisation under the contract and "
                                                          "is never billed to the patient.", c["id"], item=label, step=None,
                               **base)
            return measure("DN-6", "records contradict", f"{head} The records contradict the denial: the agreed fee is "
                                                         f"{usd(fee)}, the eligible amount {usd(rl.get('eligible'))}.", c["id"],
                           item=label, step="appeal", **base)
        if kind == "coverage":
            cov = coverage_of(d(), c.get("coverage_id"))
            if cov is None:
                return measure("DN-7", "records support", f"{head} The revenue system holds no coverage record for the claim.",
                               c["id"], item=label, step=None, **base)
            active = coverage_active(cov, c["service_on"])
            differ = [r for r in eligibility_differences(cov) if r.get("last_day") and r["last_day"] < c["service_on"]]
            state_text = (f"{cov['id']} shows the coverage {'open' if not cov.get('last_day') else 'active'} on "
                          f"{long_date(c['service_on'])} (first day {long_date(cov['first_day'])}"
                          f"{', no last day' if not cov.get('last_day') else ', last day ' + long_date(cov['last_day'])})"
                          if active else f"{cov['id']} shows the coverage not active on {long_date(c['service_on'])}")
            if active and differ:
                r0 = differ[0]
                return measure("DN-7", "disagree", f"{head} {state_text}; {r0['payer_id']}'s eligibility reply of "
                                                   f"{long_date(r0['received_on'])} gives a last day of {long_date(r0['last_day'])}. "
                                                   "The coverage record and the payer's eligibility reply differ. Both stand; "
                                                   "neither is chosen.", cov["id"], item=label, step=None, **base)
            if not active:
                return measure("DN-7", "records support", f"{head} The records support the denial: {state_text}.", cov["id"],
                               item=label, step=None, **base)
            return measure("DN-7", "records contradict", f"{head} The records contradict the denial: {state_text}, and no "
                                                         "eligibility reply on file differs.", cov["id"], item=label,
                           step="appeal", **base)
        return measure("DN-2", "recorded", f"{head} The rules read this code against no record of the organisation: the billing "
                                           "officer reads it.", resp["id"], item=label, step=None, **base)

    def case_of(c: dict) -> dict:
        resp = latest_response(d(), c["id"])
        rows = [read_line(c, ln, response_line(resp, ln["line"]), resp) for ln in c.get("lines", [])]
        limit = filing_limit(c.get("payer_id"), resp["received_on"], today()) if resp else None
        if limit:
            rows.append(measure("DN-3", "limit passed" if limit["passed"] else "in time", limit["sentence"], resp["id"],
                                item="filing limit", **{k: v for k, v in limit.items() if k != "sentence"}))
        else:
            rows.append(measure("DN-3", "recorded", f"No claim response is held for {c['id']}, so no filing limit runs.", c["id"],
                                item="filing limit"))
        f = flag_measure(d(), c.get("patient_id"))
        if f:
            rows.append(f)
        lines = [r for r in rows if r["item"].startswith("line ")]
        denials = [r for r in lines if r["standing"] not in ("paid",) and r["facts"].get("state") in ("denied", "not covered",
                                                                                                      "paid in part")]
        if any(r["standing"] == "rules silent" for r in lines):
            proposal = SILENT
        elif any(r["standing"] == "disagree" for r in lines):
            proposal = DISAGREE
        elif any(r["facts"].get("step") == "appeal" for r in lines):
            proposal = APPEAL
        elif any(r["facts"].get("step") == "correct and resubmit" for r in lines):
            proposal = CORRECT
        elif denials and all(r["standing"] == "records support" for r in denials):
            proposal = ACCEPT
        else:
            proposal = None
        if c.get("denial_decision"):
            proposal = None  # the step is taken: there is nothing left to propose
        cov = coverage_of(d(), c.get("coverage_id"))
        return {"line_measures": rows, "denials": denials, "proposal": proposal, "response": resp, "limit": limit,
                "coverage": cov}

    def decided_sentence(c: dict) -> str:
        x = c["denial_decision"]
        tail = {"send a corrected claim": f" {x.get('corrected_claim_id')} was sent in its place.",
                "accept the adjustment": f" The adjustment is {usd(x['amount'])}."}.get(x["decision"], "")
        return (f"The denial of {c['id']} is decided: {x['decision']}, by {x['by']} {x['name']} on {long_date(x['on'])}.{tail} "
                "Nothing is left to propose.")

    def whole(c: dict) -> dict:
        m = case_of(c)
        resp = m["response"]
        codes = {ln["procedure_code"] for ln in c.get("lines", [])}
        return {**received_only(c, DRAFTS), "added_by_the_organisation": {
            "day_of_the_review": long_date(today()),
            "service_on_written_out": long_date(c["service_on"]),
            "patient": patient_brief(d(), c.get("patient_id")),
            "payer": {"id": c.get("payer_id"), "name": name_of(d(), c.get("payer_id"))},
            "latest_claim_response": ({**resp, "received_on_written_out": long_date(resp["received_on"])} if resp else None),
            "claim_responses_on_file": [x["id"] for x in responses_of(d(), c["id"])],
            "coverage": coverage_whole(d(), m["coverage"], c["service_on"]) if m["coverage"] else None,
            "approvals_on_file": [{"id": a["id"], "procedure_code": a["procedure_code"], **a["authorisation"],
                                   "window_written_out": window_text(a), "covers_the_date_of_service": covers(a, c["service_on"]),
                                   "reference_on_a_claim_line": any(ln.get("authorisation_ref") == a["id"]
                                                                    for ln in c.get("lines", []))}
                                  for code in sorted(codes) for a in approvals_for(d(), c.get("patient_id"), c.get("payer_id"), code)],
            "other_claims_same_patient_date_and_code": [o for code in sorted(codes) for o in others_same(c, code)],
            "filing_limit": m["limit"],
            "line_measures": m["line_measures"],
            "standing_by_item": {x["item"]: x["standing"] for x in m["line_measures"]},
            "standings_sentence": standings_sentence(m["line_measures"]),
            "proposal_the_rules_give": m["proposal"],
            **({"decision_sentence": decided_sentence(c)} if c.get("denial_decision") else {}),
            "note": "This read gives no chance of success and decides nothing. The billing officer or the revenue manager decides.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/claims", "list_claims", "List or search claims",
         "List the claims as sent: id, patient_id, payer_id, coverage_id, service_on, sent_on, status (responded, queued, "
         "corrected claim sent, replaced by a corrected claim, appeal sent, adjustment accepted), lines (line number, procedure "
         "code, units, amount billed, authorisation reference or empty), corrects_claim_id and, once a denial is decided, "
         "denial_decision. Filters, all optional: a patient, a payer, a status and "
         "words. The words match any word, never all of them, over the id, the patient, the payer and the procedure codes; "
         "with no words everything is listed. A list that finds nothing answers 200 with an empty list and a sentence. Saved "
         "reviews are not listed: drafts_on_file counts them. It reads only.")
    def list_claims(patient_id: str | None = Query(None, description="Only claims of this patient, for example PAT-1158."),
                    payer_id: str | None = Query(None, description="Only claims to this payer, for example ORG-503."),
                    status: str | None = Query(None, description="Only claims in this status, for example queued."),
                    q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = []
        for c in d().get("rv_claims", {}).values():
            if patient_id and c.get("patient_id") != patient_id.strip().upper():
                continue
            if payer_id and c.get("payer_id") != payer_id.strip().upper():
                continue
            if status and flat(c.get("status")) != flat(status):
                continue
            text = " ".join([c["id"], c.get("patient_id") or "", c.get("payer_id") or ""] +
                            [ln["procedure_code"] for ln in c.get("lines", [])])
            if want and not want & set(words(text)):
                continue
            items.append(received_only(c, DRAFTS))
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("payer", payer_id), ("status", status)) if v]
        if want:
            parts.append(f"any of the words {', '.join(sorted(want))}")
        looked = "; ".join(parts) or "every claim"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The revenue system holds no claim that matches."))

    @reg(app, "get", "/claims/{claim_id}", "get_claim", "Get one claim as sent",
         "Read one claim as sent: id, patient_id, payer_id, coverage_id, service_on, sent_on, status, lines (line number, "
         "procedure code, units, amount billed, authorisation reference or empty), corrects_claim_id and, once a denial is "
         "decided, denial_decision: the step, who took it and when, and the lines with their amounts. Nothing is worked out "
         "here: the denial review read does that. Saved reviews are not part of this read: drafts_on_file only counts them. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_claim(claim_id: str = clm_p):
        return received_only(claim_or_404(claim_id), DRAFTS)

    @reg(app, "get", "/claim-responses/{response_id}", "get_claim_response", "Get one claim response as the payer sent it",
         "Read one claim response as the payer sent it: id, claim_id, received_on, outcome (queued, complete, partial), the "
         "payer's sentence apart from the outcome, and lines, each by the claim's line number with the amounts by category: "
         "billed, eligible, paid by the payer, patient share with its kind (copay or deductible), not covered with its reason "
         "code, denied with its reason code, the payer's words (empty when the payer sent none) and pended (a pended line is "
         "not refused). An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_claim_response(response_id: str = Path(..., description="The claim response id, for example CRS-8301.")):
        r = d().get("rv_claim_responses", {}).get(response_id.strip().upper())
        if r is None:
            raise not_found("claim response", response_id.strip().upper(),
                            "The revenue system holds no claim response with that id. Nothing else was looked up.")
        return r

    @reg(app, "get", "/claims/{claim_id}/denial-review", "get_denial_review_case",
         "Get one claim with its latest response and every denied line read",
         "Read one claim whole, in one call. First the claim as sent. Then, under added_by_the_organisation: the date of service "
         "written out; the patient from the register with any vulnerability flag; the payer; the latest claim response with its "
         "outcome and each line's amounts by category and reason code; the coverage record with any eligibility reply and the "
         "system's sentence where they differ; the approved authorisations on file for the same patient, payer and procedure "
         "with their window, whether the date of service is inside it and whether a claim line carried the reference; other "
         "claims for the same patient, date of service and procedure code with their state; the filing limit (the last date, "
         "the days left after the organisation date in the payer's kind of day, and whether it has passed; the last date counts "
         "and is in time; a calendar-day limit is not moved); and line_measures, one per claim line with a standing in the words "
         "of the marks (paid, records contradict, records support, disagree, rules silent, recorded), the reason code's entry in "
         "the payer's table (words, track, who carries it) or the system's sentence \"this reason code is not in the payer's "
         "table\", the agreed fee and the difference from the amount billed, and the step the rule gives for a contradicted "
         "denial (appeal or correct and resubmit); a row for the filing limit (in time or limit passed) and a row of its own "
         "for a flagged patient. proposal_the_rules_give follows the order of the proposals. Once the denial is decided it is "
         "empty, and decision_sentence says what was decided, by whom and when. It gives no chance of success and "
         "appeals nothing. An id the system does not hold answers 404 with the id written out.")
    def get_denial_review_case(claim_id: str = clm_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/claims/{claim_id}/denial-reviews", "list_denial_reviews", "List the denial reviews saved on a claim",
         "Read every denial review saved on one claim, oldest first, each with its version number, who wrote it and when, its "
         "rows (claim line, payer's reason, amount, track, what the records show, mark), its proposal and its summary. A saved "
         "review is a proposal for the billing officer, not a decision. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_denial_reviews(claim_id: str = clm_p):
        c = claim_or_404(claim_id)
        items = c.get("review_drafts", [])
        return listing(items, claim_id=c["id"], sentence=(
            f"{plural(len(items), 'saved denial review')} on {c['id']}." if items else f"No denial review is saved on {c['id']}."))

    @reg(app, "post", "/claims/{claim_id}/denial-reviews", "save_denial_review",
         "Save a denial review for the billing officer (draft)",
         "Save the denial review of one claim: one row for each claim line, a row for the filing limit and a row of its own for "
         "a vulnerable patient, each with the payer's reason, the amount, the track, what the records show and a mark (paid, "
         "records contradict, records support, disagree, rules silent, in time, limit passed, recorded), then the proposal (for "
         "the billing officer, appeal; for the billing officer, correct and resubmit; for the billing officer, accept the "
         "adjustment; for the billing officer, the records disagree; for the billing officer, the rules are silent) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. "
         "It changes nothing else: nothing is appealed, resubmitted or written off. Refused with 422, and nothing saved, when a "
         "mark or the proposal is not one of the words above or no row is sent. An id the system does not hold answers 404 and "
         "nothing is saved.")
    def save_denial_review(body: Review, claim_id: str = clm_p):
        c = claim_or_404(claim_id)
        v = st.add_draft(c, "review_drafts", {"claim_id": c["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": f"Denial review version {v['version']} is saved on {c['id']} as a draft. The claim itself is "
                           "unchanged; nothing was appealed, resubmitted or written off."}

    # ------------------------------------------------------------ the decision on a denied claim
    @reg(app, "post", "/claims/{claim_id}/denial-decision", "decide_claim_denial",
         "Appeal, correct or accept a denied claim (change)",
         "Take the step the denial rules give for one denied claim, in the name of the billing officer or the revenue manager "
         "(decided_by, a staff id). The denial review is read again on the day (AU-3, AU-5). appeal, with grounds, sets the status "
         "to appeal sent. send a corrected claim adds a claim, from CLM-8301 upward, with the same lines and the authorisation "
         "reference the review found, and sets this one to replaced by a corrected claim. accept the adjustment sets the status "
         "to adjustment accepted and gives the amount, line by line, with who carries it: an amount above the agreed fee is never "
         "billed to the patient (DN-6). The decision is kept on the claim. The simulated organisation sends nothing real. Refused "
         "with 404 for a claim or a member of staff that is not held. Refused with 409 when the person holds neither role (AU-1); "
         "the denial is already decided (AU-2) or the claim already replaced by a corrected one; no claim response is held; "
         "nothing on the claim is denied; the payer's table does not hold the reason code or gives no agreed fee (DN-2, DN-6); the "
         "coverage record and the payer's reply disagree (DN-7); the rules give no step for the denial; the step asked for is not "
         "the one the rules give; the last filing date has passed (DN-3), a decision on that date being in time; or the whole "
         "adjustment of the claim is over what the person accepts, USD 300.00 for the billing officer, that amount included "
         "(AU-5). Refused with 422 when decided_by is missing or blank, the decision is not one of the three, or an appeal gives "
         "no grounds. Every refusal ends by saying that nothing was changed.")
    def decide_claim_denial(body: DenialDecision, claim_id: str = clm_p):
        with st.lock:
            c = claim_or_404(claim_id, CHANGED)
            holder(d(), body.decided_by, "AU-5")
            once(c, "denial_decision")
            claims = d()["rv_claims"]
            newer = next((x["id"] for x in claims.values() if x.get("corrects_claim_id") == c["id"]), None)
            if newer:
                raise refused(f"{c['id']} is already replaced by the corrected claim {newer} (AU-2).")
            m = case_of(c)
            if not m["response"]:
                raise refused(f"No claim response is held for {c['id']}, so nothing on it is denied.")
            if not m["denials"]:
                raise refused(f"Nothing on {c['id']} is denied in {m['response']['id']}, the latest claim response.")
            said = " ".join(f"{x['rule']}: {x['sentence']}" for x in m["denials"])
            if m["proposal"] not in STEPS.values():
                why = {SILENT: "The rules are silent", DISAGREE: "The records disagree"}.get(m["proposal"], "The rules give no step")
                raise refused(f"{why} on {c['id']}, so no step is taken (AU-5). {said}")
            step = next(k for k, v in STEPS.items() if v == m["proposal"])
            if body.decision != step:
                raise refused(f"The step the rules give for {c['id']} is: {step}. This decision is: {body.decision} (AU-5). {said}")
            if m["limit"]["passed"]:
                raise refused(f"The last filing date has passed (AU-5, DN-3). {m['limit']['sentence']}")
            lines = [{"line": x["facts"]["line"], "procedure_code": x["facts"]["procedure_code"],
                      "reason_code": x["facts"]["reason_code"], "amount": x["facts"]["amount"],
                      "carried_by": x["facts"]["carried_by"], "rule": x["rule"]} for x in m["denials"]]
            total = money(sum(x["amount"] for x in lines))
            person = holder(d(), body.decided_by, "AU-5", amount=total if body.decision == "accept the adjustment" else None)
            who = f"{person['id']} {person['name']}"
            listed = join(f"line {x['line']} {x['procedure_code']}, {usd(x['amount'])}" for x in lines)
            facts = {"decision": body.decision, "grounds": body.grounds, "amount": total, "lines": lines,
                     "last_filing_date": m["limit"]["last_date"]}
            answer = {}
            if body.decision == "appeal":
                c["status"] = APPEALED
                message = (f"The appeal of {c['id']} is recorded as sent to {payer_text(d(), c['payer_id'])} by {who} on "
                           f"{long_date(today())}, for {listed}. Nothing real was sent: the organisation is simulated.")
            elif body.decision == "send a corrected claim":
                new_id = st.next_free("corrected-claim", 8301, claims, lambda k: f"CLM-{k}")
                references = {x["facts"]["line"]: x["facts"]["approvals"][0] for x in m["denials"]
                              if x["facts"].get("step") == "correct and resubmit"}
                corrected = [{**copy.deepcopy(ln), "authorisation_ref": references.get(ln["line"], ln.get("authorisation_ref"))}
                             for ln in c["lines"]]
                claims[new_id] = {"id": new_id, "patient_id": c["patient_id"], "payer_id": c["payer_id"],
                                  "coverage_id": c["coverage_id"], "service_on": c["service_on"], "sent_on": today(),
                                  "status": CORRECTED, "lines": corrected, "corrects_claim_id": c["id"]}
                c["status"] = REPLACED
                facts["corrected_claim_id"] = new_id
                answer["corrected_claim"] = claims[new_id]
                message = (f"The corrected claim {new_id} is recorded as sent to {payer_text(d(), c['payer_id'])} by {who} on "
                           f"{long_date(today())}, with the reference " +
                           join(f"{ref} on line {n}" for n, ref in references.items()) +
                           f". It replaces {c['id']}. Nothing real was sent: the organisation is simulated.")
            else:
                c["status"] = ACCEPTED
                by_org = money(sum(x["amount"] for x in lines if x["carried_by"] == ORG_CONTRACT))
                by_patient = money(sum(x["amount"] for x in lines if x["carried_by"] == PATIENT))
                message = (f"{who} accepts the adjustment of {usd(total)} on {c['id']}: {listed}. " +
                           (f"{usd(by_org)} is carried by the organisation under the contract. " if by_org else "") +
                           (f"The payer's table gives {usd(by_patient)} of it as carried by the patient." if by_patient else
                            "None of it is billed to the patient."))
            c["denial_decision"] = signed(st, person, body.note, **facts)
            st.save()
            return {"applied": True, "kind": "change", "claim_id": c["id"], "claim": received_only(c, DRAFTS), **answer,
                    "message": message}
