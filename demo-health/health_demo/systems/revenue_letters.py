"""Revenue, part 4: patient bills with their lines, payments and the patient's question, the billing rules BL-1 to BL-7,
and letters (Patient Bill Explanation), registered on the revenue app.

For a bill the system reads the claim and its latest response and works out whether the response is complete, the amount
the patient owes per line and in total (the patient share and any amount not covered that the payer's table gives as
carried by the patient; never an amount carried by the organisation under the contract), the balance after payments, where
the bill and the response differ with the difference, whether a payment plan is open with the instalments, the due date, who
the letter goes to and in what format, and whether the billing rules cover the patient's question. The letter is saved as a
draft. Two changes are the billing team leader's: a bill is corrected to the amounts the complete claim response gives, which
the caller never names (AU-14), and an approved letter is recorded as sent.
"""

from __future__ import annotations

from decimal import Decimal
from datetime import date, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..seed_common import long_date, usd
from ..seed_registry import name_of, patient_of
from ..seed_revenue import DUE_AFTER_DAYS, PATIENT, PLAN_FROM, PLAN_INSTALMENTS, POLICY_TOPICS
from ..store import now_iso
from .decisions import CHANGED, ChangeModel, StaffId, Text, holder, once, refused, signed
from .flow_shared import DraftModel, as_sent, clean_proposal, flat, is_a_name, join, only_what_can_be_written, plural, received_only
from .revenue_shared import (ceil_cent, contract_difference, flag_measure, latest_response, measure, money, patient_brief,
                             procedure_text, reason_entry, response_complete, response_line, said, standings_sentence)

DRAFTS = {"letter_drafts": "patient_letters"}
MARK = Literal["recorded", "in the letter", "not yet", "disagree", "followed", "does not apply", "rules silent"]
APPROVE, HOLDING = "for the billing team leader to approve and send", "for the billing team leader, a holding letter; the full letter waits"
DISAGREE, SILENT = "for the billing team leader, the amounts disagree", "for the billing team leader, the policy is silent"
PROPOSAL = Literal["for the billing team leader to approve and send",
                   "for the billing team leader, a holding letter; the full letter waits",
                   "for the billing team leader, the amounts disagree", "for the billing team leader, the policy is silent"]
NO_DRAFT = "No draft letter is saved for this bill. Nothing was sent."


class LetterRow(DraftModel):
    what_the_letter_must_hold: str = Field(..., min_length=1, description=(
        "What the letter must hold, for example: the balance, the payment plan, the format. A row for a vulnerable patient "
        "names the patient, for example: PAT-1167 vulnerability."))
    what_the_record_shows: str = Field(..., min_length=1, description=(
        "What the record shows, in one line, with the amounts and dates as the system gave them. Where nothing was found, say so "
        "in plain words, for example: the claim response is not complete."))
    source: str = Field("-", description="The record the fact comes from: the bill, the claim response, the register, the billing "
                                         "rules. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: recorded, in the letter, not yet, disagree, followed, does not apply, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class Letter(DraftModel):
    rows: list[LetterRow] = Field(..., min_length=1, description="One row for each thing the letter must hold, and a row of its own "
                                                                 "for a vulnerable patient.")
    letter_text: str = Field(..., min_length=1, description="The text of the letter to the patient, as the agent wrote it under "
                                                            "the heading The letter.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the billing team leader, a holding letter; the full letter waits (the claim response not "
        "complete); for the billing team leader, the amounts disagree (the bill and the claim response differ); for the billing "
        "team leader, the policy is silent (the patient asks something the billing rules do not cover); for the billing team "
        "leader to approve and send. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the billing team leader. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


class SendLetter(ForgivingModel):
    sent_by: str = Field(..., min_length=1, description="The name of the billing team leader who approved the letter and sends it "
                                                        "in their name. Required.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved draft letter to send. Leave empty for the "
                                                              "latest saved version.")
    approval_note: str = Field("", description="The team leader's note from the approval. May be left empty.")

    @field_validator("sent_by", "approval_note", mode="before")
    @classmethod
    def _characters_that_can_be_written(cls, value):
        try:
            return only_what_can_be_written(value)
        except ValueError as problem:
            raise ValueError(f"{problem} Nothing was sent.") from None

    @field_validator("sent_by")
    @classmethod
    def _a_name(cls, value):
        if not is_a_name(value):
            raise ValueError("a name is needed: the billing team leader who sends the letter. Nothing was sent.")
        return as_sent(value)

    @field_validator("draft_version", mode="before")
    @classmethod
    def _a_number(cls, value):
        if isinstance(value, bool):
            raise ValueError("a version is a number, for example 1. Nothing was sent.")
        return value


class Correction(ChangeModel):
    corrected_by: StaffId = Field(..., description="The staff id of the billing team leader who corrects the bill, for example "
                                                   "STF-9904.")
    reason: Text = Field(..., description="Why the bill is corrected. No amount is sent: the system takes it from the claim "
                                          "response.")


def by_format(fmt: str) -> str:
    return {"large print": "as a large print letter", "email": "by email"}.get(fmt, "by letter")


def instalments(balance: float) -> dict:
    each = ceil_cent(Decimal(str(balance)) / PLAN_INSTALMENTS)
    last = Decimal(str(balance)) - each * (PLAN_INSTALMENTS - 1)
    return {"instalments": PLAN_INSTALMENTS, "each": float(each), "count_of_equal": PLAN_INSTALMENTS - 1, "last": float(last),
            "sentence": f"{PLAN_INSTALMENTS - 1} instalments of {usd(float(each))} and a last of {usd(float(last))}, free of "
                        "interest."}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.health_today.isoformat()

    bil_p = Path(..., description="The bill's id, for example BIL-8501.")

    def bill_or_404(bill_id: str, nothing: str = "Nothing else was looked up and nothing was saved.") -> dict:
        b = d().get("rv_bills", {}).get(bill_id.strip().upper())
        if b is None:
            raise not_found("patient bill", bill_id.strip().upper(), "The revenue system holds no patient bill with that id. "
                                                                     f"{nothing}")
        return b

    def recipients(p: dict | None) -> dict:
        pref = (p or {}).get("contact_preference") or ""
        to = ["the patient", "the carer"] if "carer" in pref else ["the patient"]
        fmt = "large print" if "large print" in pref else ("email" if "email" in pref else "letter")
        return {"to": to, "format": fmt, "format_line": "Format: large print" if fmt == "large print" else None,
                "contact_preference": pref}

    def lines_of(b: dict, claim: dict | None, resp: dict | None) -> list[dict]:
        out = []
        for bl in b.get("lines", []):
            code = bl["procedure_code"]
            row = {"line": bl["line"], "procedure_code": code, "procedure": procedure_text(code), "on_the_bill": money(bl["amount"])}
            if claim is None:
                row.update({"state": "self-pay", "owed_by_the_response": None, "owed": money(bl["amount"]),
                            "carried_by_the_organisation": 0.0, "differ": False,
                            "sentence": f"Line {bl['line']}, {procedure_text(code)}: {usd(bl['amount'])} billed to a patient who "
                                        "pays for themselves, owed in full."})
                out.append(row)
                continue
            rl = response_line(resp, bl.get("claim_line"))
            if rl is None or rl.get("pended"):
                words = f" The payer's words: \"{rl['payer_words']}\"." if rl and rl.get("payer_words") else ""
                row.update({"state": "pended" if rl else "no response yet", "owed_by_the_response": None, "owed": None,
                            "carried_by_the_organisation": None, "differ": False,
                            "sentence": f"Line {bl['line']}, {procedure_text(code)}: "
                                        f"{'pended by the payer, not refused' if rl else 'no claim response yet'}; the amount "
                                        f"is not known and no payment is asked for it.{words}"})
                out.append(row)
                continue
            payer = claim.get("payer_id")
            owed = Decimal(str(rl.get("patient_share") or 0))
            carried = Decimal(str(contract_difference(rl)))
            not_covered = []
            for amt_key, code_key in (("not_covered", "not_covered_code"), ("denied", "denied_code")):
                amt = rl.get(amt_key) or 0
                if not amt:
                    continue
                entry = reason_entry(d(), rl.get(code_key), payer)
                by = entry["carried_by"] if entry else "cannot be told"
                not_covered.append({"amount": money(amt), "payer_words": (entry or {}).get("words") or rl.get("payer_words"),
                                    "carried_by": by})
                if by == PATIENT:
                    owed += Decimal(str(amt))
                elif by == "the organisation under the contract":
                    carried += Decimal(str(amt))
            owed_f = money(owed)
            differ = money(bl["amount"]) != owed_f
            parts = []
            if rl.get("patient_share"):
                parts.append(f"patient share ({rl.get('patient_share_kind') or 'share'}) {usd(rl['patient_share'])}")
            parts += [f"{usd(x['amount'])} not covered, \"{x['payer_words']}\", carried by {x['carried_by']}" for x in not_covered]
            if carried:
                parts.append(f"{usd(float(carried))} above the agreed fee, carried by the organisation under the contract, not owed")
            sentence = (f"Line {bl['line']}, {procedure_text(code)}: billed {usd(rl.get('billed', 0))}, eligible "
                        f"{usd(rl.get('eligible', 0))}, paid by the payer {usd(rl.get('paid', 0))}; " + "; ".join(parts) +
                        f". Owed by the claim response: {usd(owed_f)}.")
            if differ:
                sentence += (f" The bill gives {usd(bl['amount'])}; the claim response gives {usd(owed_f)}; difference "
                             f"{usd(abs(bl['amount'] - owed_f))}. Both stand; neither is chosen.")
            row.update({"state": "processed", "billed": money(rl.get("billed")), "eligible": money(rl.get("eligible")),
                        "paid_by_the_payer": money(rl.get("paid")), "patient_share": money(rl.get("patient_share")),
                        "patient_share_kind": rl.get("patient_share_kind"), "not_covered": not_covered,
                        "owed_by_the_response": owed_f, "owed": None if differ else owed_f,
                        "carried_by_the_organisation": money(carried), "differ": differ,
                        "difference": money(abs(bl["amount"] - owed_f)) if differ else 0.0, "sentence": sentence})
            out.append(row)
        return out

    def case_of(b: dict) -> dict:
        claim = d().get("rv_claims", {}).get(b.get("claim_id") or "")
        resp = latest_response(d(), claim["id"]) if claim else None
        p = patient_of(d(), b.get("patient_id"))
        self_pay = claim is None
        complete = None if self_pay else response_complete(resp)
        lines = lines_of(b, claim, resp)
        paid = money(sum(x["amount"] for x in b.get("payments", [])))
        differ = [x for x in lines if x.get("differ")]
        due = (date.fromisoformat(b["dated"]) + timedelta(days=DUE_AFTER_DAYS)).isoformat()
        to = recipients(p)
        rows: list[dict] = []
        totals: dict = {"payments": paid, "balance": None, "plan": None, "due_date": None}

        # BL-1 and the balance
        if not self_pay and not complete:
            known = [x for x in lines if x.get("owed") is not None]
            rows.append(measure("BL-1", "not yet", "The claim response is not complete, so no balance is given. Known: " +
                                ("; ".join(f"line {x['line']} owed {usd(x['owed'])}" for x in known) or "nothing") + ".",
                                (resp or {}).get("id") or b["id"], item="what the patient owes",
                                known_lines={x["line"]: x["owed"] for x in known}))
        elif differ:
            by_bill = money(sum(x["on_the_bill"] for x in lines))
            by_resp = money(sum((x["owed_by_the_response"] if x["owed_by_the_response"] is not None else x["on_the_bill"])
                                for x in lines))
            totals.update({"total_by_the_bill": by_bill, "total_by_the_response": by_resp,
                           "balance_by_the_bill": money(by_bill - paid), "balance_by_the_response": money(by_resp - paid)})
            rows.append(measure("BL-1", "disagree", f"The balance cannot be told: {usd(by_bill - paid)} by the bill, "
                                                    f"{usd(by_resp - paid)} by the claim response.", b["id"],
                                item="what the patient owes", balance_by_the_bill=money(by_bill - paid),
                                balance_by_the_response=money(by_resp - paid)))
        else:
            total = money(sum(x["owed"] for x in lines))
            balance = money(total - paid)
            totals.update({"total_owed": total, "balance": balance})
            carried = money(sum(x.get("carried_by_the_organisation") or 0 for x in lines))
            not_owed = f" {usd(carried)} is carried by the organisation under the contract and is not owed." if carried else ""
            rows.append(measure("BL-1", "in the letter", f"Owed {usd(total)}" + (f", less {usd(paid)} paid" if paid else "") +
                                f": balance {usd(balance)}.{not_owed}", b["id"], item="what the patient owes",
                                total_owed=total, payments=paid, balance=balance, carried_by_the_organisation=carried))

        # BL-2 holding letter
        if self_pay:
            rows.append(measure("BL-2", "does not apply", "A self-pay bill has no claim response, so the rule does not apply.",
                                b["id"], item="holding letter"))
        elif not complete:
            open_lines = [x for x in lines if x.get("owed") is None]
            rows.append(measure("BL-2", "not yet", f"The claim response {(resp or {}).get('id', '')} is not complete: " +
                                "; ".join(x["sentence"] for x in open_lines) + " The letter is a holding letter: no balance and "
                                "no due date.", (resp or {}).get("id") or b["id"], item="holding letter"))
        else:
            rows.append(measure("BL-2", "does not apply", f"The claim response {resp['id']} is complete.", resp["id"],
                                item="holding letter"))

        # BL-3 payment plan
        if not self_pay and not complete:
            rows.append(measure("BL-3", "not yet", "No balance is given while the payer has not finished, so no payment plan is "
                                                   "set out.", b["id"], item="payment plan"))
        elif differ:
            rows.append(measure("BL-3", "disagree", "The balance cannot be told, so whether a payment plan is open cannot be told.",
                                b["id"], item="payment plan"))
        else:
            bal = totals["balance"]
            if bal >= PLAN_FROM:
                plan = instalments(bal)
                totals["plan"] = plan
                exact = " A balance of exactly USD 200.00 can be paid in instalments." if bal == PLAN_FROM else ""
                rows.append(measure("BL-3", "in the letter", f"A balance of {usd(bal)} can be paid in {PLAN_INSTALMENTS} monthly "
                                                             f"instalments: {plan['sentence']}{exact}", b["id"],
                                    item="payment plan", **{k: v for k, v in plan.items() if k != "sentence"}))
            else:
                rows.append(measure("BL-3", "in the letter", "Nothing is owed after the payments, so no payment plan is needed."
                                    if bal <= 0 else f"A balance of {usd(bal)} is under USD 200.00 and is paid in full by the "
                                                     "due date.", b["id"], item="payment plan"))

        # BL-4 contact preference
        fmt = f" The letter carries the line \"{to['format_line']}\"." if to["format_line"] else ""
        rows.append(measure("BL-4", "followed", f"The register's contact preference is \"{to['contact_preference']}\": the letter "
                                                f"goes to {join(to['to'])}, {by_format(to['format'])}.{fmt}", b.get("patient_id"),
                            item="contact preference", **to))

        # BL-5 amounts that differ
        if differ:
            rows.append(measure("BL-5", "disagree", " ".join(x["sentence"] for x in differ) + " The letter asks for no payment of "
                                "that line, says the amount is being checked, and gives the undisputed lines only.", b["id"],
                                item="amounts that differ", lines=[x["line"] for x in differ]))
        else:
            fixed = "".join(f" Line {x['line']} was corrected from {usd(x['from'])} to {usd(x['to'])} on "
                            f"{long_date(b['correction']['on'])}." for x in (b.get("correction") or {}).get("lines", []))
            rows.append(measure("BL-5", "does not apply", "The bill and the claim response give the same amounts." + fixed
                                if not self_pay else "A self-pay bill has no claim response to differ from.", b["id"],
                                item="amounts that differ"))

        # BL-6 due date
        if not self_pay and not complete:
            rows.append(measure("BL-6", "not yet", "A holding letter gives no due date.", b["id"], item="due date"))
        else:
            totals["due_date"] = due
            only = (" for " + join(f"line {x['line']}" for x in lines if not x.get("differ")) if differ else "")
            rows.append(measure("BL-6", "in the letter", f"Due {long_date(due)}{only}: 30 calendar days after the bill date of "
                                                         f"{long_date(b['dated'])}, not moved.", b["id"], item="due date",
                                due_date=due, due_date_written_out=long_date(due)))

        # BL-7 the payer's words
        words_ = [(x["line"], nc) for x in lines for nc in x.get("not_covered", []) if nc.get("carried_by") == PATIENT]
        if words_:
            rows.append(measure("BL-7", "in the letter", "; ".join(f"line {n}: {usd(nc['amount'])} not covered, in the payer's "
                                                                   f"words \"{nc['payer_words']}\"" for n, nc in words_) +
                                ". The letter gives the payer's words without the code.", (resp or {}).get("id") or b["id"],
                                item="the payer's reason"))
        else:
            rows.append(measure("BL-7", "does not apply", "No line holds an amount the payer does not cover.", b["id"],
                                item="the payer's reason"))

        # the patient's question
        q = b.get("question") or {}
        topics = q.get("topics_logged_by_the_billing_desk", [])
        outside = [t for t in topics if t not in POLICY_TOPICS]
        if not q:
            rows.append(measure("question", "does not apply", "No question from the patient is held on the bill.", b["id"],
                                item="the patient's question"))
        elif outside:
            rows.append(measure("question", "rules silent", f"The patient asked on {long_date(q['asked_on'])}: {said(q['text'])} The "
                                                            f"billing rules hold nothing on {join(outside)}. The letter promises "
                                                            "nothing and says the billing team will reply to that question.",
                                b["id"], item="the patient's question", topics=topics, not_covered_by_the_rules=outside))
        else:
            rows.append(measure("question", "recorded", f"The patient asked on {long_date(q['asked_on'])}: {said(q['text'])} The "
                                                        f"billing rules cover it ({join(topics)}).", b["id"],
                                item="the patient's question", topics=topics, not_covered_by_the_rules=[]))
        f = flag_measure(d(), b.get("patient_id"))
        if f:
            rows.append(f)

        if not self_pay and not complete:
            proposal = HOLDING
        elif differ:
            proposal = DISAGREE
        elif outside:
            proposal = SILENT
        else:
            proposal = APPROVE
        return {"rows": rows, "lines": lines, "totals": totals, "complete": complete, "claim": claim, "resp": resp, "to": to,
                "proposal": proposal}

    def whole(b: dict) -> dict:
        m = case_of(b)
        resp, totals = m["resp"], m["totals"]
        sent = [x for x in d().get("rv_letters", {}).values() if x.get("bill_id") == b["id"]]
        return {**received_only(b, DRAFTS), "added_by_the_organisation": {
            "day_of_the_explanation": long_date(today()),
            "dated_written_out": long_date(b["dated"]),
            "patient": patient_brief(d(), b.get("patient_id")),
            "claim": m["claim"],
            "latest_claim_response": ({**resp, "received_on_written_out": long_date(resp["received_on"])} if resp else None),
            "claim_response_complete": m["complete"],
            "payments_written_out": [{"on": long_date(x["on"]), "amount": usd(x["amount"])} for x in b.get("payments", [])],
            "lines_worked_out": m["lines"],
            "totals": {**totals, "balance_written_out": usd(totals["balance"]) if totals.get("balance") is not None else
                       "cannot be told", "due_date_written_out": long_date(totals["due_date"]) if totals.get("due_date") else None},
            "letter_goes_to": m["to"],
            "letters_sent_for_the_bill": [x["id"] for x in sent],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "proposal_the_rules_give": m["proposal"],
            "note": "This read sends nothing and changes no amount. The billing team leader corrects a bill, and approves and "
                    "sends the letter.",
        }}

    def letter_ids() -> set:
        taken = set(d().get("rv_letters", {}))
        for b in d().get("rv_bills", {}).values():
            taken |= {x.get("letter_id") for x in b.get("letter_drafts", [])}
        return taken

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/bills", "list_bills", "List patient bills",
         "List the patient bills as held: id, patient_id, claim_id (empty for a patient who pays for themselves), dated, status "
         "(sent, drafted, not sent, paid in full), lines (line number, the claim line, procedure code, the amount the bill asks "
         "for), payments (date and amount) and question (the patient's question with its date and the topics the billing desk "
         "logged; empty when none). A corrected bill also gives correction, with the amount each line held before. Filters, both "
         "optional: a patient and a status. A list that finds nothing answers 200 with an "
         "empty list and a sentence. Saved letters are not listed: drafts_on_file counts them. It reads only.")
    def list_bills(patient_id: str | None = Query(None, description="Only bills of this patient, for example PAT-1165."),
                   status: str | None = Query(None, description="Only bills in this status, for example paid in full.")):
        items = [received_only(b, DRAFTS) for b in d().get("rv_bills", {}).values()
                 if (not patient_id or b.get("patient_id") == patient_id.strip().upper())
                 and (not status or flat(b.get("status")) == flat(status))]
        parts = [f"{k} {v}" for k, v in (("patient", patient_id), ("status", status)) if v]
        looked = "; ".join(parts) or "every bill"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The revenue system holds no patient bill that matches."))

    @reg(app, "get", "/bills/{bill_id}", "get_bill", "Get one patient bill as held",
         "Read one patient bill as held: id, patient_id, claim_id, dated, status, lines, payments and the patient's question. A "
         "corrected bill also gives correction: who corrected it, when and why, and the amount each line held before. "
         "Nothing is worked out here: the explanation read does that. Saved draft letters are not part of this read: "
         "drafts_on_file only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_bill(bill_id: str = bil_p):
        return received_only(bill_or_404(bill_id), DRAFTS)

    @reg(app, "get", "/bills/{bill_id}/explanation", "get_bill_explanation_case",
         "Get one patient bill with the claim response and every billing rule measured",
         "Read one patient bill whole, in one call. First the bill as held, with the patient's question. Then, under "
         "added_by_the_organisation: the patient from the register with the contact preference and any vulnerability flag; the "
         "claim and its latest claim response with the outcome and each line's amounts by category, reason codes and the "
         "payer's words; whether the claim response is complete (queued or a pended line is not complete; empty for self-pay); "
         "lines_worked_out, each bill line with the amounts, the amount owed by the claim response (the patient share and any "
         "amount not covered that the payer's table gives as carried by the patient), the amount carried by the organisation "
         "under the contract (never owed), and where the bill and the response differ the difference; the totals (total owed, "
         "payments, the balance or \"cannot be told\", the instalments when the balance is USD 200.00 or more, exactly USD 200.00 "
         "included: 5 equal instalments of the balance divided by 6 rounded up to the cent and a last of what remains; the due "
         "date, 30 calendar days after the bill date, not moved; a holding letter gives no balance and no due date); who the "
         "letter goes to and its format line; and rule_measures BL-1 to BL-7 and the patient's question, each with a standing "
         "in the words of the marks (recorded, in the letter, not yet, disagree, followed, does not apply, rules silent), a "
         "sentence and a source, and a row of its own for a flagged patient. proposal_the_rules_give follows the order of the "
         "proposals. It sends nothing and changes no amount. An id the system does not hold answers 404 with the id written "
         "out.")
    def get_bill_explanation_case(bill_id: str = bil_p):
        return whole(bill_or_404(bill_id))

    @reg(app, "post", "/bills/{bill_id}/correction", "correct_patient_bill",
         "Correct a bill to the payer's claim response (change)",
         "Set each line of one bill that differs from its claim response to the amount the patient owes by that response, in the "
         "name of the billing team leader (corrected_by, a staff id) and with a reason (AU-14, BL-1, BL-5). The caller names no "
         "amount. The amount each line held before is kept in correction, with who corrected it and when. The bill date, and with "
         "it the due date, is not moved (BL-6). Payments, letters and drafts stay as they are: a draft letter saved before the "
         "correction still gives the old amount, and the answer says so. Refused with 404 for a bill or a member of staff that is "
         "not held. Refused with 409 when the person is not the billing team leader (AU-1); the bill is already corrected (AU-2); "
         "it is a self-pay bill, which has no claim response; the claim response is not complete (BL-2); or the bill and the "
         "response give the same amounts (BL-5). Refused with 422 when corrected_by or the reason is missing or blank. Every "
         "refusal ends by saying that nothing was changed.")
    def correct_patient_bill(body: Correction, bill_id: str = bil_p):
        with st.lock:
            b = bill_or_404(bill_id, CHANGED)
            person = holder(d(), body.corrected_by, "AU-14")
            once(b, "correction", "A correction")
            m = case_of(b)
            by = {x["rule"]: x["sentence"] for x in m["rows"]}
            if m["claim"] is None:
                raise refused(f"{by['BL-5']} A bill is corrected only to a claim response (AU-14).")
            if not m["complete"]:
                raise refused(f"{by['BL-2']} A bill is corrected only to a complete claim response (AU-14, BL-2).")
            fixes = [{"line": x["line"], "procedure_code": x["procedure_code"], "from": x["on_the_bill"],
                      "to": x["owed_by_the_response"]} for x in m["lines"] if x["differ"]]
            if not fixes:
                raise refused(f"{by['BL-5']} There is nothing to correct on {b['id']} (AU-14).")
            to = {x["line"]: x["to"] for x in fixes}
            for bl in b["lines"]:
                bl["amount"] = to.get(bl["line"], bl["amount"])
            b["correction"] = signed(st, person, body.note, reason=body.reason, claim_response_id=m["resp"]["id"], lines=fixes)
            after = {x["rule"]: x["sentence"] for x in case_of(b)["rows"]}
            old = len(b.get("letter_drafts", []))
            st.save()
            return {"applied": True, "kind": "change", "bill_id": b["id"], "bill": received_only(b, DRAFTS),
                    "message": f"{b['id']} is corrected to {m['resp']['id']} by {person['id']} {person['name']}: " +
                               join(f"line {x['line']} from {usd(x['from'])} to {usd(x['to'])}" for x in fixes) +
                               f". {after['BL-1']} {after['BL-6']}" +
                               (f" {plural(old, 'draft letter')} saved before the correction still "
                                f"{'gives' if old == 1 else 'give'} the old amount." if old else "")}

    @reg(app, "get", "/bills/{bill_id}/letters", "list_patient_letters", "List the draft letters saved on a bill",
         "Read every draft letter saved on one bill, oldest first, each with its version number, its draft letter id (LTR-8621 "
         "upward), who wrote it and when, its rows, the letter's text, its proposal and its summary. A draft letter is not sent: "
         "the billing team leader approves and sends it. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    def list_patient_letters(bill_id: str = bil_p):
        b = bill_or_404(bill_id)
        items = b.get("letter_drafts", [])
        return listing(items, bill_id=b["id"], sentence=(
            f"{plural(len(items), 'draft letter')} on {b['id']}." if items else f"No draft letter is saved on {b['id']}."))

    @reg(app, "post", "/bills/{bill_id}/letters", "save_patient_letter",
         "Save a bill explanation and its letter for the billing team leader (draft)",
         "Save the explanation of one bill: one row for each thing the letter must hold and a row of its own for a vulnerable "
         "patient, each with what the record shows, the source and a mark (recorded, in the letter, not yet, disagree, followed, "
         "does not apply, rules silent), the letter's text, then the proposal (for the billing team leader to approve and send; "
         "for the billing team leader, a holding letter; the full letter waits; for the billing team leader, the amounts "
         "disagree; for the billing team leader, the policy is silent) and an optional summary. This is a draft: stored with a "
         "draft letter id from LTR-8621 upward, who wrote it, a time and a version number, with earlier versions kept. It sends "
         "nothing and changes no amount. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above, or no row or no letter text, or a blank one, is sent. An id the system does not hold answers 404 and nothing "
         "is saved.")
    def save_patient_letter(body: Letter, bill_id: str = bil_p):
        b = bill_or_404(bill_id)
        with st.lock:
            lid = st.next_free("letter-draft", 8621, letter_ids(), lambda k: f"LTR-{k}")
            v = st.add_draft(b, "letter_drafts", {"bill_id": b["id"], "letter_id": lid,
                                                  "rows": [x.model_dump() for x in body.rows], "letter_text": body.letter_text,
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "bill_id": b["id"], "draft": v,
                "message": f"Draft letter {lid}, version {v['version']}, is saved on {b['id']}. Nothing was sent and no amount "
                           "changed."}

    @reg(app, "post", "/bills/{bill_id}/letters/send", "send_patient_letter",
         "Record that the billing team leader approved and sent a patient letter (change)",
         "Record that a named billing team leader approved one saved draft letter of a bill and sent it in their name. This is a "
         "change for a named person, held for the billing team leader and not for an agent; the wrapper of Patient Bill "
         "Explanation calls it only after the team leader approves. The simulated organisation sends nothing real: it records a "
         "letter from LTR-8601 upward with the bill, the patient, who sent it, when, to whom, in what format, the draft it came "
         "from and the text. With no version given, the latest saved draft is sent. Refused with 409 and \"No draft letter is "
         "saved for this bill. Nothing was sent.\" when no draft is saved; refused with 409, and nothing changed, when no saved "
         "draft has the version given or that version is already recorded as sent. Refused with 422 when no name is given, or "
         "one with no letter in it. It changes no amount on the bill.")
    def send_patient_letter(body: SendLetter, bill_id: str = bil_p):
        b = bill_or_404(bill_id)
        drafts = b.get("letter_drafts", [])
        if not drafts:
            raise conflict(NO_DRAFT)
        version = body.draft_version or len(drafts)
        if version > len(drafts):
            raise conflict(f"{b['id']} has no saved draft letter with version {version}. Nothing was sent.")
        draft = drafts[version - 1]
        letters = d().setdefault("rv_letters", {})
        if any(x.get("bill_id") == b["id"] and x.get("draft_version") == version for x in letters.values()):
            raise conflict(f"Version {version} of the draft letter of {b['id']} is already recorded as sent. Nothing was changed.")
        to = recipients(patient_of(d(), b.get("patient_id")))
        with st.lock:
            lid = st.next_free("letter", 8601, letter_ids(), lambda k: f"LTR-{k}")
            letters[lid] = {"id": lid, "bill_id": b["id"], "patient_id": b.get("patient_id"), "sent_by": body.sent_by,
                            "role": "billing team leader", "sent_on": today(), "sent_at": now_iso(), "to": to["to"],
                            "format": to["format"], "draft_letter_id": draft["letter_id"], "draft_version": version,
                            "approval_note": body.approval_note, "text": draft["letter_text"]}
            st.save()
        return {"applied": True, "kind": "change", "bill_id": b["id"], "letter": letters[lid],
                "message": f"Letter {lid} for {b['id']} is recorded as sent by {body.sent_by}, from draft {draft['letter_id']} "
                           f"version {version}, to {join(to['to'])}, {by_format(to['format'])}. Nothing real was sent: the organisation is "
                           "simulated."}

    @reg(app, "get", "/letters", "list_letters_sent", "List the letters sent",
         "List the letters recorded as sent: id, bill_id, patient_id, sent_by (the billing team leader), role, sent_on, to, "
         "format, the draft letter id and version it came from, and the text. Filters, both optional: a bill and a patient. A "
         "list that finds nothing answers 200 with an empty list and a sentence. Draft letters are not listed here. It reads "
         "only.")
    def list_letters_sent(bill_id: str | None = Query(None, description="Only letters for this bill, for example BIL-8511."),
                          patient_id: str | None = Query(None, description="Only letters to this patient, for example PAT-1161.")):
        items = [x for x in d().get("rv_letters", {}).values()
                 if (not bill_id or x.get("bill_id") == bill_id.strip().upper())
                 and (not patient_id or x.get("patient_id") == patient_id.strip().upper())]
        parts = [f"{k} {v}" for k, v in (("bill", bill_id), ("patient", patient_id)) if v]
        looked = "; ".join(parts) or "every letter sent"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The revenue system holds no letter sent that matches."))

    @reg(app, "get", "/letters/{letter_id}", "get_letter", "Get one letter sent",
         "Read one letter recorded as sent: id, bill_id, patient_id, sent_by, role, sent_on, to, format, the draft it came from "
         "and the text. A draft letter id (LTR-8621 upward) is not a letter sent and answers 404; the draft letters of a bill are "
         "listed on the bill. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_letter(letter_id: str = Path(..., description="The letter id, for example LTR-8601.")):
        x = d().get("rv_letters", {}).get(letter_id.strip().upper())
        if x is None:
            raise not_found("letter sent", letter_id.strip().upper(), "The revenue system holds no letter sent with that id. "
                                                                      "Nothing else was looked up.")
        return {**x, "added_by_the_organisation": {"sent_on_written_out": long_date(x["sent_on"]),
                                                   "patient_name": name_of(d(), x.get("patient_id"))}}
