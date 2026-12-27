"""Funds: a pension scheme's funds, members, holdings and contribution processing."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import NameOrAgent, PersonName, a_date
from ..seed_funds import MIN_EMPLOYER_RATE, PERIODS
from ..store import now_iso

KEY = "funds"
TITLE = "Pension funds"
LINE = "A pension scheme run by the bank's trust arm: funds and fact sheets, members and holdings, contribution batches and transfer forms."


class RowResult(BaseModel):
    row_no: int = Field(..., ge=1, description="The row number in the batch.")
    outcome: Literal["passed", "failed"] = Field(..., description="passed or failed.")
    failed_rules: list[int] = Field(default_factory=list, description="The rule numbers (1 to 4) that the row fails. Required for a failed row, empty for a passed row.")
    note: str = Field("", description="Why, in one plain sentence.")


class BatchResult(BaseModel):
    rows: list[RowResult] = Field(..., min_length=1, description="One entry for every row of the batch.")
    summary: str = Field("", description="A short plain summary of the result.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class CheckRow(BaseModel):
    row_no: int = Field(..., ge=1, description="The row number in the batch.")
    outcome: Literal["passed", "failed", "held"] = Field(..., description="passed, failed (breaks a rule from 1 to 4) or held (a person "
                                                                         "looks at it before it is posted).")
    failed_rules: list[int] = Field(default_factory=list, description="The rule numbers (1 to 4) a failed row breaks. Empty otherwise.")
    checks: list[str] = Field(default_factory=list, description="What holds the row, in a few words each, for example employer, "
                                                               "already posted, member left, provisional.")
    note: str = Field("", description="Why, in one plain sentence. Required for a held row.")


class CheckQuote(BaseModel):
    source: str = Field(..., min_length=1, description="The id of the text the words come from: the form (FRM-) or the batch's covering note (BNT-).")
    words: str = Field(..., min_length=1, description="The words, copied exactly from that text.")


class CheckPoint(BaseModel):
    kind: str = Field(..., min_length=1, description="What the point is, for example member left, earlier period, provisional, doubtful, "
                                                     "former name, instruction or other.")
    point: str = Field(..., min_length=1, description="The point in plain words.")
    rows: list[int] = Field(default_factory=list, description="The batch rows the point names. Empty for a form.")
    sources: list[str] = Field(default_factory=list, description="The ids of the records the point rests on.")
    quotes: list[CheckQuote] = Field(default_factory=list, description="The words the point rests on, each with its source.")


class CheckField(BaseModel):
    field: str = Field(..., min_length=1, description="The field of the form, for example account number or member name.")
    form_value: str = Field("", description="The value as the form's text gives it, with any mark of doubt.")
    register_value: str = Field("", description="The value the register or the system gives, where one is compared.")
    quote: str = Field("", description="The line of the form the value is read from.")
    doubtful: list[str] = Field(default_factory=list, description="The marks of doubt in the value, as the text writes them.")
    result: Literal["passed", "failed", "needs a person"] = Field(..., description="passed, failed or needs a person.")
    rule: str = Field("", description="The rule number the field is checked against, or empty.")
    note: str = Field("", description="Why, in one plain sentence.")


class CaseCheck(BaseModel):
    rows: list[CheckRow] = Field(default_factory=list, description="For a batch: one entry for every row. Empty for a form.")
    fields: list[CheckField] = Field(default_factory=list, description="For a form: one entry for every field checked. Empty for a batch.")
    points: list[CheckPoint] = Field(default_factory=list, description="What the reader found in the note or the form, each with its words.")
    proposal: str = Field(..., min_length=1, description="What the processing team could do next, in one sentence. It never says anything was done.")
    summary: list[str] = Field(default_factory=list, description="The summary lines of the check.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class PostBody(BaseModel):
    approved_by: PersonName = Field(..., description="Name of the person who approves the posting.")
    note: str = Field("", description="Optional note.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds the funds, members, holdings, contribution batches and transfer forms of a pension scheme run by the bank's "
                                  "trust arm. One operation posts contributions: it needs a saved result and the name of the person who approves.")
    st = ctx.store
    d = lambda: st.data
    batch_p = Path(..., description="Batch id, for example BAT-4001.")

    def batch_or_404(i):
        b = d()["pension_batches"].get(i)
        if not b:
            raise not_found("batch", i, "Use list_contribution_batches to find ids.")
        return b

    def holdings_of(member_id):
        rows, total = [], 0.0
        for fid, units in d()["pension_holdings"].get(member_id, {}).items():
            f = d()["pension_funds"][fid]
            value = round(units * f["unit_price"], 2)
            total += value
            rows.append({"fund_id": fid, "fund_name": f["name"], "units": units, "unit_price": f["unit_price"], "price_date": f["price_date"],
                         "value": value, "currency": "USD"})
        return rows, round(total, 2)

    def row_total(r):
        return round(r["employee_amount"] + r["employer_amount"], 2)

    def batch_totals(b, rows):
        """Counts and totals of a saved result, worked out from the batch's rows and the outcomes given."""
        outcome = {r["row_no"]: r["outcome"] for r in rows}
        amounts = {r["row_no"]: row_total(r) for r in b["rows"]}
        passed = [n for n in amounts if outcome.get(n) == "passed"]
        failed = [n for n in amounts if outcome.get(n) == "failed"]
        all_rows = round(sum(amounts.values()), 2)
        return {"rows_passed": len(passed), "rows_failed": len(failed),
                "total_passed": round(sum(amounts[n] for n in passed), 2), "total_failed": round(sum(amounts[n] for n in failed), 2),
                "total_all_rows": all_rows, "control_total": b["control_total"],
                "control_total_difference": round(b["control_total"] - all_rows, 2)}

    def rule_failures(b):
        """Rows that break rules 1 to 4, worked out from the data. Used to guard posting."""
        bad, seen = {}, set()
        for r in b["rows"]:
            fails = []
            if r["member_id"] not in d()["pension_members"]:
                fails.append(1)
            if r["employee_amount"] < 0 or r["employer_amount"] < 0:
                fails.append(2)
            if r["member_id"] in seen:
                fails.append(3)
            seen.add(r["member_id"])
            if r["employer_amount"] < round(MIN_EMPLOYER_RATE * r["pensionable_salary"], 2):
                fails.append(4)
            if fails:
                bad[r["row_no"]] = fails
        return bad

    @reg(app, "get", "/funds", "list_funds", "List the funds",
         "List the funds of the scheme: fund_id, name, risk level (1 to 7), the annual management charge and the date of the latest fact sheet. "
         "Read a fact sheet with get_fund_fact_sheet.")
    def list_funds():
        keys = ("fund_id", "name", "risk_level", "annual_management_charge_pct", "ongoing_charges_pct", "launched", "unit_price", "price_date")
        return listing([{k: f[k] for k in keys} for f in d()["pension_funds"].values()])

    @reg(app, "get", "/funds/{fund_id}/fact-sheet", "get_fund_fact_sheet", "Get a fund fact sheet",
         "Read the fact sheet of one fund as text with its date, the fees, the returns by period and the risk level, and the same figures as fields. "
         "The sheet shows only the periods it lists: 1 month, 3 months, 6 months, 1 year, 3 years a year, 5 years a year and since launch a year. "
         "A period it does not list, or a fund too young for a period, is not answered by the sheet.")
    def get_fund_fact_sheet(fund_id: str = Path(..., description="Fund id, for example FND-3001.")):
        f = d()["pension_funds"].get(fund_id)
        if not f:
            raise not_found("fund", fund_id, "Use list_funds to find ids.")
        return {**{k: f[k] for k in ("fund_id", "name", "as_of", "risk_level", "annual_management_charge_pct", "ongoing_charges_pct", "launched", "unit_price")},
                "returns_pct": {p: v for p, v in zip(PERIODS, f["returns_pct"])}, "fact_sheet_text": f["fact_sheet_text"]}

    @reg(app, "get", "/members/{member_id}", "get_member", "Get one scheme member",
         "Read one member of the pension scheme: name, date of birth, address, employer, when they joined, status, the fund their contributions go to and "
         "the customer id if the member is also a customer of the bank.")
    def get_member(member_id: str = Path(..., description="Member id, for example MEM-5001.")):
        m = d()["pension_members"].get(member_id)
        if not m:
            raise not_found("member", member_id, "Member ids look like MEM-5001.")
        return m

    @reg(app, "get", "/members/{member_id}/holdings", "get_member_holdings", "Get a member's holdings",
         "Read what one member holds: for each fund the units, the unit price, the price date and the value, and the total value. "
         "Values use the unit prices of the latest fact sheets.")
    def get_member_holdings(member_id: str = Path(..., description="Member id, for example MEM-5001.")):
        m = d()["pension_members"].get(member_id)
        if not m:
            raise not_found("member", member_id, "Member ids look like MEM-5001.")
        rows, total = holdings_of(member_id)
        return {"member_id": member_id, "member_name": m["name"], "holdings": rows, "total_value": total, "currency": "USD"}

    @reg(app, "get", "/batches", "list_contribution_batches", "List contribution batches",
         "List contribution batches: batch_id, employer, the period, the date received, the number of rows, the control total and the status "
         "(received or posted). Filter by status. A received batch has not been posted and needs its rows checked.")
    def list_contribution_batches(status: str = Query("", description="Only batches with this status: received or posted. Leave empty for all.")):
        rows = [{"batch_id": b["batch_id"], "employer": b["employer"], "period": b["period"], "received_on": b["received_on"], "row_count": len(b["rows"]),
                 "control_total": b["control_total"], "status": b["status"]} for b in d()["pension_batches"].values() if not status or b["status"] == status]
        rows.sort(key=lambda r: r["batch_id"])
        return listing(rows)

    @reg(app, "get", "/batches/{batch_id}", "get_contribution_batch", "Get one contribution batch",
         "Read one batch: the employer, the period, the control total and every row (member id, the name on the row, the pensionable salary, the employee "
         "amount, the employer amount and row_total, the employee amount plus the employer amount rounded to cents). Also any saved results and, if "
         "posted, who approved the posting and which rows were posted. Check each row against the rules of get_processing_procedure.")
    def get_contribution_batch(batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        return {**b, "rows": [{**r, "row_total": row_total(r)} for r in b["rows"]]}

    @reg(app, "get", "/forms/{form_id}", "get_transfer_form", "Get a transfer form",
         "Read a transfer form as text read by machine from a scan. Marks in square brackets are the reader's doubts, such as an unreadable digit. "
         "Check it against rules 5 to 8 of get_processing_procedure. A form that cannot be read with confidence goes to a person.")
    def get_transfer_form(form_id: str = Path(..., description="Form id, for example FRM-4001.")):
        f = d()["pension_forms"].get(form_id)
        if not f:
            raise not_found("form", form_id, "Form ids look like FRM-4001.")
        return f

    @reg(app, "get", "/procedures", "get_processing_procedure", "Get the processing procedure",
         "Read the written rules that a contribution row (rules 1 to 4) and a transfer form (rules 5 to 8) must pass, numbered, and what happens to a "
         "failed row. Use the rule numbers when you save a result.")
    def get_processing_procedure():
        return d()["pension_procedure"]

    @reg(app, "post", "/batches/{batch_id}/result", "save_batch_result", "Save the result of checking a batch (draft)",
         "Save what you found for every row of a batch: passed, or failed with the rule number of each failure. Every row must be given once. This is a "
         "draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. Nothing is posted. The system works out the "
         "totals from the batch's rows and the outcomes you give, stores them in the draft and returns them: rows_passed, rows_failed, total_passed "
         "(the amount of the passed rows), total_failed (the amount of the failed rows), total_all_rows, control_total, and "
         "control_total_difference (the control total minus the sum of all rows; 0.0 when they agree). Report these as returned. Refused with 409 if "
         "the batch was already posted and with 422 if a row is missing, repeated or unknown, or a failed row has no rule number.")
    def save_batch_result(body: BatchResult, batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        if b["status"] == "posted":
            raise conflict(f"Batch {batch_id} was already posted. Nothing was changed.")
        numbers = [r.row_no for r in body.rows]
        want = {r["row_no"] for r in b["rows"]}
        if len(numbers) != len(set(numbers)) or set(numbers) != want:
            raise HTTPException(422, f"Give every row of {batch_id} exactly once: rows {sorted(want)}.")
        for r in body.rows:
            if r.outcome == "failed" and not r.failed_rules:
                raise HTTPException(422, f"Row {r.row_no} is failed and needs at least one rule number from get_processing_procedure.")
            if r.outcome == "passed" and r.failed_rules:
                raise HTTPException(422, f"Row {r.row_no} is passed and must not have rule numbers.")
            if any(n < 1 or n > 4 for n in r.failed_rules):
                raise HTTPException(422, f"Row {r.row_no}: rule numbers for a contribution row are 1 to 4.")
        payload = {k: val for k, val in body.model_dump().items() if k != "drafted_by"}
        totals = batch_totals(b, payload["rows"])
        v = st.add_draft(b, "results", {**payload, "totals": totals}, body.drafted_by)
        return {"applied": True, "kind": "draft", "batch_status": b["status"], **totals, "draft": v}

    @reg(app, "post", "/batches/{batch_id}/post", "post_contribution_batch", "Post a contribution batch (change)",
         "Post the rows of a batch that passed, and only those: units are bought in each member's contribution fund at the latest unit price. This is a "
         "change and needs the name of the person who approves. Refused with 409 if the batch was already posted, if no result is saved, if the latest "
         "saved result passes a row that breaks a rule, or if no row passed. Failed rows are not posted.")
    def post_contribution_batch(body: PostBody, batch_id: str = batch_p):
        b = batch_or_404(batch_id)
        with st.lock:
            if b["status"] == "posted":
                raise conflict(f"Batch {batch_id} was already posted. Nothing was changed.")
            if not b["results"]:
                raise conflict(f"Batch {batch_id} has no saved result. Check the rows and save the result with save_batch_result first. Nothing was changed.")
            result = b["results"][-1]
            passed = [r["row_no"] for r in result["rows"] if r["outcome"] == "passed"]
            failed = [r["row_no"] for r in result["rows"] if r["outcome"] == "failed"]
            real = rule_failures(b)
            wrong = [n for n in passed if n in real]
            if wrong:
                raise conflict(f"Row {wrong[0]} is saved as passed but it breaks rule {real[wrong[0]][0]}. Save a corrected result. Nothing was changed.")
            if not passed:
                raise conflict(f"No row of batch {batch_id} passed, so there is nothing to post. Nothing was changed.")
            total = 0.0
            for r in b["rows"]:
                if r["row_no"] not in passed:
                    continue
                m = d()["pension_members"][r["member_id"]]
                fund = d()["pension_funds"][m["contribution_fund_id"]]
                amount = round(r["employee_amount"] + r["employer_amount"], 2)
                units = round(amount / fund["unit_price"], 4)
                held = d()["pension_holdings"].setdefault(r["member_id"], {})
                held[fund["fund_id"]] = round(held.get(fund["fund_id"], 0.0) + units, 4)
                total += amount
            b["status"] = "posted"
            b["posted"] = {"posted_on": ctx.settings.bank_today.isoformat(), "approved_by": body.approved_by, "note": body.note, "rows_posted": passed,
                           "rows_not_posted": failed, "amount_posted": round(total, 2), "result_version": result["version"], "posted_at": now_iso()}
            st.save()
        return {"applied": True, "kind": "change", "batch_id": batch_id, "status": b["status"], "posted": b["posted"]}

    register_case_reads(app, ctx, batch_totals, rule_failures)
    return app


# ------------------------------------------------------------------ a case as it arrived, the checks of a case, a check's draft

CASE_P = Path(..., description="A contribution batch id (BAT-4001) or a transfer form id (FRM-4001).")
RULE_WORDS = {1: "the member id is not in the scheme register", 2: "an amount is below zero",
              3: "the member is on an earlier row of the batch", 4: "the employer amount is less than 3 percent of the pensionable salary"}


def _iso_day(text: str) -> str:
    """A date written 10/11/2026 or 2026-11-10, as 2026-11-10. Anything else gives an empty string."""
    text = (text or "").strip()
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", text)
    try:
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        return date.fromisoformat(text).isoformat() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) else ""
    except ValueError:
        return ""


def _ids(text: str, prefix: str) -> list:
    return sorted({x.strip().upper() for x in (text or "").split(",") if re.fullmatch(prefix + r"-\d{4}", x.strip().upper())})


def _words(text: str) -> str:
    return " ".join(str(text or "").split())


def register_case_reads(app, ctx: Ctx, batch_totals, rule_failures) -> None:
    st = ctx.store
    d = lambda: st.data

    def case_or_404(case_id):
        case_id = (case_id or "").strip().upper()
        if case_id.startswith("BAT-") and case_id in d()["pension_batches"]:
            return case_id, "contribution batch", d()["pension_batches"][case_id]
        if case_id.startswith("FRM-") and case_id in d()["pension_forms"]:
            return case_id, "transfer form", d()["pension_forms"][case_id]
        raise not_found("contribution batch or transfer form", case_id,
                        "Batch ids look like BAT-4001 and form ids like FRM-4001. Use list_contribution_batches to find batch ids.")

    def form_drafts(form_id):
        return d()["pension_form_checks"].get(form_id, {}).get("checks", [])

    def member_view(mid):
        m = d()["pension_members"].get(mid)
        if not m:
            return None
        return {**m, "former_names": m.get("former_names", []), "funds_held": sorted(d()["pension_holdings"].get(mid, {}))}

    @reg(app, "get", "/cases/{case_id}", "get_funds_case", "Get a batch or a form as it arrived",
         "Read a contribution batch or a transfer form as it arrived, with nothing worked out by the scheme's rules. A batch gives the "
         "employer, the period, the date received, the status, the control total and every row (member id, the name on the row, the "
         "pensionable salary, the employee amount, the employer amount and row_total, the two added), and the covering note the "
         "employer's payroll office sent with it, as text (note is null when none came). A posted batch also gives who approved the "
         "posting. A form gives the date received, the scan quality and the text read from the scan by machine, in which marks in "
         "square brackets are the scan reader's doubts. A form does not say which member it is for: read that from its text. "
         "drafts lists the checks saved as drafts for the case.")
    def get_funds_case(case_id: str = CASE_P):
        cid, kind, x = case_or_404(case_id)
        if kind == "contribution batch":
            note = d()["pension_batch_notes"].get(cid)
            return {"case_id": cid, "case_kind": kind, **{k: x[k] for k in ("batch_id", "employer", "period", "received_on", "status", "control_total")},
                    "rows": [{**r, "row_total": round(r["employee_amount"] + r["employer_amount"], 2)} for r in x["rows"]],
                    "note": dict(note) if note else None, "posted": x["posted"], "drafts": x["results"]}
        return {"case_id": cid, "case_kind": kind, "form_id": cid, "received_on": x["received_on"], "scan_quality": x["scan_quality"],
                "text": x["text"], "drafts": form_drafts(cid)}

    @reg(app, "get", "/members", "list_scheme_members", "Find scheme members by name and date of birth",
         "Find members of the scheme by name, by date of birth, or both. A name matches a member's name now or any former name the "
         "register holds, when every word given is in it, whatever the capital letters. The date of birth is written 1983-03-14. Each "
         "member found gives the member id, the name, the former names, the date of birth, the employer, the status and matched_on "
         "(name or former name). Give a name or a date of birth.")
    def list_scheme_members(name: str = Query("", description="All or part of a member's name, now or former, for example Quarrington."),
                            date_of_birth: str = Query("", description="A date of birth as YYYY-MM-DD, for example 1993-06-07.")):
        words = _words(name).lower().split()
        dob = a_date(date_of_birth, "date_of_birth")
        if not words and not dob:
            raise HTTPException(422, "Give a name, a date of birth, or both.")
        out = []
        for m in d()["pension_members"].values():
            if dob and m["date_of_birth"] != dob:
                continue
            matched = "name"
            if words:
                now = all(w in m["name"].lower().split() for w in words)
                former = [f for f in m.get("former_names", []) if all(w in f.lower().split() for w in words)]
                if not now and not former:
                    continue
                matched = "name" if now else "former name"
            out.append({"member_id": m["member_id"], "name": m["name"], "former_names": m.get("former_names", []),
                        "date_of_birth": m["date_of_birth"], "employer": m["employer"], "status": m["status"], "matched_on": matched})
        return listing(sorted(out, key=lambda r: r["member_id"]))

    @reg(app, "get", "/cases/{case_id}/checks", "get_funds_case_checks", "Work out the checks of a batch or a form",
         "Apply the scheme's checks to a contribution batch or a transfer form and give the results, with a plain sentence for each. "
         "It reads only and changes nothing. For a batch, each row gives the rules from 1 to 4 it breaks, whether the member's "
         "employer in the register is the batch's employer, and the posted batches that already carry the member for the same period; "
         "and the batch gives the sum of all rows against the control total and the difference. For a form, give the member ids to "
         "compare (the register's record of each, with its former names and the funds it holds, or null where the register holds "
         "none), the fund ids the form names (open, closed with the date, or not a fund of the scheme) and the date signed as the form "
         "writes it (the days from the date signed to the date received, and whether that is within the 90 days of rule 6). For a "
         "batch, member ids given are read from the register as well.")
    def get_funds_case_checks(case_id: str = CASE_P,
                              member_ids: str = Query("", description="Member ids to read, separated by commas, for example MEM-5011,MEM-5017."),
                              fund_ids: str = Query("", description="Fund ids the form names, separated by commas, for example FND-3002,FND-3009."),
                              date_signed: str = Query("", description="The date signed as the form writes it, for example 10/11/2026.")):
        cid, kind, x = case_or_404(case_id)
        asked = _ids(member_ids, "MEM")
        if kind == "contribution batch":
            bad = rule_failures(x)
            seen_periods = {}
            for other in d()["pension_batches"].values():
                if other["batch_id"] != cid and other["status"] == "posted" and other["period"] == x["period"]:
                    posted_rows = set((other["posted"] or {}).get("rows_posted", []))
                    for r in other["rows"]:
                        if r["row_no"] in posted_rows:
                            seen_periods.setdefault(r["member_id"], []).append(other["batch_id"])
            rows, sentences = [], []
            for r in x["rows"]:
                m = d()["pension_members"].get(r["member_id"])
                fails = bad.get(r["row_no"], [])
                employer_ok = None if not m else m["employer"] == x["employer"]
                before = sorted(seen_periods.get(r["member_id"], []))
                reasons = ["Rule %d: %s." % (n, RULE_WORDS[n]) for n in fails]
                if employer_ok is False:
                    reasons.append("The register gives %s as the employer of %s, not %s." % (m["employer"], r["member_id"], x["employer"]))
                if before:
                    reasons.append("Period %s is already posted for %s in %s." % (x["period"], r["member_id"], ", ".join(before)))
                rows.append({"row_no": r["row_no"], "member_id": r["member_id"], "member_held": bool(m),
                             "row_total": round(r["employee_amount"] + r["employer_amount"], 2), "failed_rules": fails,
                             "register_employer": m["employer"] if m else None, "employer_matches": employer_ok,
                             "posted_before": before, "sentences": reasons})
                sentences += ["Row %d: %s" % (r["row_no"], s) for s in reasons]
            totals = batch_totals(x, [])
            agrees = totals["control_total_difference"] == 0.0
            sentences.append("The sum of all rows is USD {:,.2f} and the control total is USD {:,.2f}: {}.".format(
                totals["total_all_rows"], totals["control_total"],
                "they agree" if agrees else "they differ by USD {:,.2f}".format(totals["control_total_difference"])))
            members = {mid: member_view(mid) for mid in sorted(set(asked) | {r["member_id"] for r in x["rows"]})}
            return {"case_id": cid, "case_kind": kind, "status": x["status"], "employer": x["employer"], "period": x["period"],
                    "rows": rows, "total_all_rows": totals["total_all_rows"], "control_total": totals["control_total"],
                    "control_total_difference": totals["control_total_difference"], "control_total_agrees": agrees,
                    "members": members, "sentences": sentences}
        funds, sentences = {}, []
        for fid in _ids(fund_ids, "FND"):
            if fid in d()["pension_funds"]:
                funds[fid] = {"fund_id": fid, "name": d()["pension_funds"][fid]["name"], "status": "open", "closed_on": None}
                sentences.append("%s is an open fund of the scheme." % fid)
            elif fid in d()["pension_closed_funds"]:
                c = d()["pension_closed_funds"][fid]
                funds[fid] = {"fund_id": fid, "name": c["name"], "status": "closed", "closed_on": c["closed_on"], "note": c["note"]}
                sentences.append("%s, %s, was closed by the scheme on %s. %s" % (fid, c["name"], c["closed_on"], c["note"]))
            else:
                funds[fid] = {"fund_id": fid, "name": None, "status": "not a fund of the scheme", "closed_on": None}
                sentences.append("%s is not a fund of the scheme." % fid)
        dates = {}
        signed = _iso_day(date_signed)
        if signed:
            days = (date.fromisoformat(x["received_on"]) - date.fromisoformat(signed)).days
            dates = {"date_signed": signed, "date_received": x["received_on"], "days_signed_before_received": days,
                     "within_90_days": 0 <= days <= 90}
            sentences.append("Signed on %s and received on %s: %d day%s before it was received, %s the 90 days of rule 6." % (
                signed, x["received_on"], days, "" if days == 1 else "s", "within" if 0 <= days <= 90 else "outside"))
        elif date_signed.strip():
            sentences.append("The date signed %r is not a date the system can read. Nothing was worked out from it." % date_signed.strip())
        members = {mid: member_view(mid) for mid in asked}
        sentences += ["The register holds no member %s." % mid for mid, m in members.items() if m is None]
        return {"case_id": cid, "case_kind": kind, "received_on": x["received_on"], "members": members, "funds": funds, "dates": dates,
                "sentences": sentences}

    @reg(app, "post", "/cases/{case_id}/check", "save_funds_case_check", "Save the check of a batch or a form (draft)",
         "Save the check of a contribution batch or a transfer form as a draft: stored with who wrote it, a time and a version number, "
         "earlier versions kept. Nothing is posted and no holding moves. For a batch give every row once: passed, failed with its rule "
         "numbers (1 to 4), or held for a person with a note. A held row is not posted when a person later posts the batch. The "
         "system works out and returns the counts and totals: rows_passed, rows_failed, rows_held, total_passed, total_failed, "
         "total_held, total_all_rows, control_total and control_total_difference. For a form give the fields checked and no rows. "
         "Every quote of a point must be in the form's text or the batch's covering note, word for word. Refused with 409 if the "
         "batch was already posted and with 422 if a row is missing, repeated or unknown, a passed row breaks a rule from 1 to 4, "
         "a failed row has no rule number, a held row has no note, or a quote is not in its text.")
    def save_funds_case_check(body: CaseCheck, case_id: str = CASE_P):
        cid, kind, x = case_or_404(case_id)
        texts = {}
        if kind == "contribution batch":
            if x["status"] == "posted":
                raise conflict(f"Batch {cid} was already posted. Nothing was changed.")
            note = d()["pension_batch_notes"].get(cid)
            if note:
                texts[note["note_id"]] = _words(note["text"])
            numbers = [r.row_no for r in body.rows]
            want = {r["row_no"] for r in x["rows"]}
            if len(numbers) != len(set(numbers)) or set(numbers) != want:
                raise HTTPException(422, f"Give every row of {cid} exactly once: rows {sorted(want)}.")
            real = rule_failures(x)
            for r in body.rows:
                if r.outcome == "failed" and (not r.failed_rules or any(n < 1 or n > 4 for n in r.failed_rules)):
                    raise HTTPException(422, f"Row {r.row_no} is failed and needs its rule numbers, from 1 to 4.")
                if r.outcome != "failed" and r.failed_rules:
                    raise HTTPException(422, f"Row {r.row_no} is {r.outcome} and must not have rule numbers.")
                if r.outcome == "passed" and r.row_no in real:
                    raise HTTPException(422, f"Row {r.row_no} is given as passed but it breaks rule {real[r.row_no][0]}. Nothing was saved.")
                if r.outcome == "held" and not r.note.strip():
                    raise HTTPException(422, f"Row {r.row_no} is held and needs a note that says why.")
            if body.fields:
                raise HTTPException(422, f"{cid} is a batch: give its rows, and no fields.")
        else:
            texts[cid] = _words(x["text"])
            if body.rows:
                raise HTTPException(422, f"{cid} is a form: give its fields, and no rows.")
            if not body.fields:
                raise HTTPException(422, f"Give the fields of {cid} that were checked.")
        for k, p in enumerate(body.points, start=1):
            for q in p.quotes:
                src = q.source.strip().upper()
                if src not in texts:
                    raise HTTPException(422, f"Point {k} quotes {q.source}, which is not the text of {cid}. Nothing was saved.")
                if _words(q.words).strip(" .,;:") not in texts[src]:
                    raise HTTPException(422, f"Point {k}: the words {q.words!r} are not in {src}. Nothing was saved.")
        payload = {k: v for k, v in body.model_dump().items() if k != "drafted_by"}
        if kind == "contribution batch":
            amounts = {r["row_no"]: round(r["employee_amount"] + r["employer_amount"], 2) for r in x["rows"]}
            held = [r["row_no"] for r in payload["rows"] if r["outcome"] == "held"]
            totals = {**batch_totals(x, payload["rows"]), "rows_held": len(held), "total_held": round(sum(amounts[n] for n in held), 2)}
            v = st.add_draft(x, "results", {**payload, "totals": totals}, body.drafted_by)
            return {"applied": True, "kind": "draft", "case_id": cid, "case_kind": kind, "batch_status": x["status"], **totals, "draft": v}
        holder = d()["pension_form_checks"].setdefault(cid, {"form_id": cid, "checks": []})
        v = st.add_draft(holder, "checks", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "case_id": cid, "case_kind": kind, "draft": v}
