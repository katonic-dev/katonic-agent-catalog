"""Lending, part 5: the decision on a loan application. Registered on the lending app by lending.build.

A credit memo is a draft. Here a person of the bank's register approves the application, declines it or asks the
applicant for something, on one saved version of the memo. The documents on file and the ratios are worked out again
from the bank's own records at the decision, under the credit policy's decision_rules (LEND-RULE-001 to 005), and never
taken from the memo. It opens no loan and pays nothing out.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, not_found, reg
from ..fields import DraftVersion, PersonName, PlainText, ReadableText, shows_a_name
from .authority import draft_named, require, signed
from .lending_credit import RATIO_NAMES, STATEMENT_LINES, money, work_out

CREDIT_RULE = "MTB-AUTH-05"
OUTCOMES = {"approve": "approved", "decline": "declined"}
FIGURES = re.compile(r"\s+(-?\d[\d,]*(?:\s+-?\d[\d,]*)*)\s*$")
PAYSLIP_ROW = re.compile(r"^(Month -\d+)\s+(\d[\d,.]*)")
TAXABLE_PROFIT = re.compile(r"Taxable profit (\d[\d,]*)")


class LoanDecision(BaseModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved credit memo the decision rests on, as get_loan_application gives it.")
    decision: Literal["approve", "decline", "ask_applicant"] = Field(..., description=(
        "approve, decline, or ask_applicant: the application stays open and the applicant is asked for something."))
    decided_by: PersonName = Field(..., description="The person who decides, by the name or the staff_id of list_bank_staff. For the Credit "
                                                    "Committee, its chair.")
    reason: ReadableText = Field(..., description="Why, with the figures or the documents it rests on, in a sentence.")
    exception_reason: PlainText = Field("", description="Only for an approval by the Credit Committee outside a ratio of the credit policy: why the "
                                                  "committee makes the exception.")
    message_to_applicant: PlainText = Field("", description="Only for ask_applicant, and needed there: what the applicant is asked, in the words "
                                                      "the applicant reads.")


# ---------------------------------------------------------------- the figures, off the documents on file

def figures_on_file(docs: dict, notes: list[dict]) -> list[dict]:
    """The figures of an application's documents as work_out_credit_ratios takes them: the lines of the financial
    statements for each year, the gross pay of each payslip and the taxable profit of the latest tax return, read off
    their text, and the figures the bank holds from the notes to the accounts."""
    out = []

    def add(did, line, year, figure):
        out.append({"document_id": did, "line": line, "year": year, "value": float(figure.replace(",", ""))})

    for did, doc in docs.items():
        text = doc["text"]
        if doc["doc_type"] == "financial_statements":
            head = next((row for row in text.splitlines() if "Latest year" in row), "")
            years = [y.replace("Latest", "latest") for y in re.findall(r"Year -\d|Latest year", head)] or ["latest year"]
            for row in text.splitlines():
                found = FIGURES.search(row)
                line = row[:found.start()].strip().lower() if found else ""
                if line in STATEMENT_LINES:
                    for year, figure in zip(years, found.group(1).split()):
                        add(did, line, year, figure)
        elif doc["doc_type"] == "payslips_3_months":
            for found in filter(None, map(PAYSLIP_ROW.match, text.splitlines())):
                add(did, "gross pay", found.group(1), found.group(2))
        elif doc["doc_type"] == "tax_return" and "TAX RETURN, latest year" in text:
            found = TAXABLE_PROFIT.search(text)
            if found:
                add(did, "taxable profit", "latest year", found.group(1))
    return out + [{k: n[k] for k in ("document_id", "line", "year", "value")} for n in notes]


def ratio_tests(sums: dict) -> list[dict]:
    """Each ratio of the policy as the decision holds it to its limit, from the sums of work_out: the value, the limit,
    whether it is inside, the rule that shaped it and a sentence with the working."""
    out = []
    for r in sums["ratios"]:
        shown, working, inside, how, rule, beside = r["shown"], r["working"], r["inside_the_limit"], "", r["policy_id"], ""
        if r["name"] == "debt_service_cover":
            held = sums.get("without_one_off_items_with_the_new_loan") or sums.get("with_the_new_loan")
            shown, working, inside = (held["shown"], held["working"], held["inside_the_limit"]) if held else (None, None, None)
            how, rule = ", with the yearly debt service of the new loan", "LEND-RULE-002"
            if held and "one_off_items" in sums:
                once, whole = sums["one_off_items"]["one_off_items"], sums["with_the_new_loan"]
                how = f", without the one-off items of {sums['currency']} {money(once)} and" + how[1:]
                beside = f" With the one-off items in the earnings it is {whole['shown']}."
        elif r["name"] == "current_ratio" and "due_on_demand_as_current" in sums:
            held = sums["due_on_demand_as_current"]
            beside = f" With that debt left in long-term debt it is {shown}."
            shown, working, inside = held["shown"], held["working"], held["inside_the_limit"]
            how, rule = ", with the debt due on demand counted as current", "LEND-RULE-003"
        elif r["name"] == "debt_to_income" and r.get("differs"):
            held = max(r["differs"], key=lambda x: x["value"])
            shown, working, inside = f"{held['value']:.3f}", held["working"], held["inside_the_limit"]
            how, rule = f", on the lowest gross pay on file ({held['by']})", "LEND-RULE-005"
        name = RATIO_NAMES[r["name"]].capitalize()
        if shown is None:
            inside, rule = False, "LEND-RULE-004"
            sentence = f"{name} cannot be worked out from the documents on file, and under {rule} it counts as outside the limit, {r['limit']}."
        else:
            sentence = f"{name} is {working}{how}, against {r['limit']}: {'inside' if inside else 'outside'} the limit ({rule}).{beside}"
        out.append({"name": r["name"], "value": None if shown is None else float(shown), "limit": r["limit"], "inside_the_limit": inside,
                    "rule_id": rule, "sentence": sentence})
    return out


def missing_documents(required: list[dict], docs: dict, sums: dict) -> list[str]:
    """What the policy asks for and the file does not hold, in words: LEND-RULE-001."""
    have = {x["doc_type"] for x in docs.values()}
    out = [r["label"] for r in required if r["type"] not in have]
    years = sums.get("years_of_statements")
    if "financial_statements" in have and years and years["count_required"] == 3 and years["count_given"] < 3:
        out.append(f"three years of financial statements (the file gives {years['count_given']})")
    return out


# ---------------------------------------------------------------- the decision

def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/applications/{application_id}/decision", "decide_loan_application", "Decide a loan application (change)",
         "Approve or decline a loan application, or ask the applicant for something, on a saved credit memo. This is a change and needs the "
         "name of the person who decides, who is on the register of list_bank_staff and has the authority of MTB-AUTH-05 for the whole "
         "amount of the application: for a personal loan a lending officer up to USD 25,000.00, for a loan to a company the Business "
         "lending manager up to USD 100,000.00, and the Credit Committee above these. The bank works out the documents on file and the "
         "ratios again under the decision_rules of get_credit_policy; the figures of the memo decide nothing. An approval outside a ratio "
         "is for the Credit Committee only, with exception_reason. approve and decline set the status to approved or declined and write "
         "the decision on the application. ask_applicant sets it to in_review and records message_to_applicant as sent; the "
         "application can still be decided. It opens no loan and pays nothing out. Refused with 404: an application the system does "
         "not hold. Refused with 422: a value of the wrong kind; a name or a reason with no visible character; ask_applicant without "
         "message_to_applicant; message_to_applicant with another decision; exception_reason with a decision that is not approve. Refused "
         "with 409: the application is already approved or declined; no credit memo with that version; ask_applicant a second time on the "
         "same version; approve when a later memo is on file, because an approval rests on the latest; approve while a document the policy "
         "requires is missing (LEND-RULE-001); approve outside a ratio by anyone but the "
         "Credit Committee, or by the committee without exception_reason; approve with exception_reason while every ratio is inside; a "
         "person who is not on the register, whose role does not cover the amount, or who wrote the memo (MTB-AUTH-10).")
    def decide_loan_application(body: LoanDecision, application_id: str = Path(..., description="Application id, for example LAP-8001.")):
        message, exception = body.message_to_applicant.strip(), body.exception_reason.strip()
        if (body.decision == "ask_applicant") != shows_a_name(message):
            raise HTTPException(422, "message_to_applicant is needed for ask_applicant and is given with no other decision: approve and decline "
                                     "write to nobody. Nothing was changed.")
        if body.decision != "approve" and shows_a_name(exception):
            raise HTTPException(422, "exception_reason is given with approve only. Nothing was changed.")
        with st.lock:
            data = st.data
            a = data["applications"].get(application_id)
            if a is None:
                raise not_found("loan application", application_id, "Use list_loan_applications to find ids.")
            if a["status"] in OUTCOMES.values():
                made = a.get("decision") or {}
                raise conflict(f"{application_id} was already {a['status']}{' on ' + made['decided_on'] if made.get('decided_on') else ''}, and an "
                               "application is decided once. Nothing was changed.")
            memo = draft_named(a, "credit_memo_drafts", body.draft_version, f"credit memo on {application_id}")
            latest = a["credit_memo_drafts"][-1]["version"]
            if body.decision == "approve" and body.draft_version != latest:
                raise conflict(f"Version {body.draft_version} is not the latest credit memo on {application_id}: version {latest} is on file. An "
                               "approval rests on the latest. Nothing was changed.")
            asked = next((q for q in a.get("questions_sent", []) if q["draft_version"] == body.draft_version), None)
            if body.decision == "ask_applicant" and asked:
                raise conflict(f"The applicant of {application_id} was already asked on {asked['sent_on']}, on version {body.draft_version} of the "
                               "credit memo. Save the memo again with what is still open, and ask on that version. Nothing was changed.")
            part, docs = data["credit_policy"]["products"][a["product"]], data["application_docs"].get(application_id, {})
            sums = work_out(a, part, docs, figures_on_file(docs, data["credit_note_figures"].get(application_id, [])))
            missing, tests = missing_documents(part["required_documents"], docs, sums), ratio_tests(sums)
            outside = " ".join(t["sentence"] for t in tests if not t["inside_the_limit"])
            who = {"name": body.decided_by, "rule_id": CREDIT_RULE, "drafted_by": memo["drafted_by"]}
            if body.decision != "approve":
                person = require(data, **who, amount=a["amount"], case=a["product"], currency=a["currency"])
            elif missing:
                raise conflict(f"{application_id} cannot be approved: {part['policy_id']} asks for documents that are not on file: "
                               f"{'; '.join(missing)}. Under LEND-RULE-001 nobody approves without them; ask_applicant asks for them. "
                               "Nothing was changed.")
            elif outside:
                try:
                    person = require(data, **who, case="outside_a_ratio")
                except HTTPException as refusal:
                    raise conflict(f"{outside} {refusal.detail}")
                if not shows_a_name(exception):
                    raise conflict(f"{outside} An approval outside a ratio needs exception_reason, why the Credit Committee makes the exception. "
                                   "Nothing was changed.")
            else:
                person = require(data, **who, amount=a["amount"], case=a["product"], currency=a["currency"])
                if shows_a_name(exception):
                    raise conflict(f"Every ratio of {application_id} is inside {part['policy_id']}, so there is no exception to record. Leave "
                                   "exception_reason empty. Nothing was changed.")
            found = {"draft_version": body.draft_version, "memo_recommendation": memo["recommendation"], "missing_documents": missing,
                     "ratios": tests}
            if not sums.get("tax_return_compared", {"agree": True})["agree"]:
                found["tax_return_compared"] = sums["tax_return_compared"]["sentence"]
            if body.decision == "ask_applicant":
                a["status"] = "in_review"
                record = {"message": message, "reason": body.reason, **found, **signed(st, person, "sent", CREDIT_RULE)}
                a.setdefault("questions_sent", []).append(record)
            else:
                a["status"] = OUTCOMES[body.decision]
                record = {"decision": a["status"], "policy_id": part["policy_id"], "reason": body.reason, "exception_reason": exception,
                          "amount": a["amount"], "currency": a["currency"], **found, **signed(st, person, "decided", CREDIT_RULE)}
                a["decision"] = record
            st.save()
            return {"applied": True, "kind": "change", "application_id": application_id, "status": a["status"],
                    "question_sent" if body.decision == "ask_applicant" else "decision": record}
