"""Receivables, part 2: the collections list, the dunning letters and the collections rules DN-1 to DN-9 (Collections
Prioritisation), registered on the receivables app.

For a day (today or earlier, from the records as they stood at 08:00 that day) and all entities or one, the system works
out per invoice the days past due and the bucket; per account the amount counted, each exclusion with its reason (a whole
dispute, a live promise to pay, a receipt not matched to an invoice), each payment short within the tolerance, the score by
its four parts, the place in the order, the stage due with its fee and pay-by date or the date the next stage falls due; the
figures each way where two records disagree or the rules are silent; and, for the account first in the order when its stage
is due and its records agree, the figures a letter names. The list is saved as a draft; the send of a letter is a change
for the credit controller, made only after approval.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, ForgivingModel, conflict, reg
from ..seed_common import days_between
from ..seed_receivables_dunning import FEES, PAY_DAYS
from ..seed_registry import customer_of, employee_of, entity_of, named
from ..store import now_iso
from .ledger_shared import amt, c, clean_proposal, found, long_date, looked_for, measure, money_c, plural, read_date
from .payables_shared import Author, NeededText, blank_or_hyphen, names_nobody
from .receivables_shared import late_payments

MARK = Literal["stage due", "no stage due", "excluded", "within tolerance", "control point", "disagree", "rules silent"]
LETTER = "for the credit controller to approve, a letter is drafted"
NO_LETTER = "for the credit controller, no letter is due"
CONTROL = "for the credit controller, a control point first"
DISAGREE = "for the credit controller, the records disagree"
SILENT = "for the credit controller, the rules do not cover it"
PROPOSAL = Literal["for the credit controller to approve, a letter is drafted", "for the credit controller, no letter is due",
                   "for the credit controller, a control point first", "for the credit controller, the records disagree",
                   "for the credit controller, the rules do not cover it"]
TOLERANCE = 500  # cents
FIRST_AFTER_DAYS = 15
NEXT_AFTER_DAYS = 14
NEXT_STAGE = {None: "first reminder", "first reminder": "second reminder", "second reminder": "final notice"}


class ListRow(ForgivingModel):
    account: NeededText = Field(..., min_length=1, description=(
        "The customer with its id (Corrin Building Supplies, CUS-602), or for a control point row the record (Credit note "
        "SI-9123, CUS-616). Never a hyphen."))
    overdue_ageing_and_score: NeededText = Field(..., min_length=1, description=(
        "The amount overdue, the buckets and the score as the system gave them, or the reason for an exclusion. Where "
        "nothing was found, say so in plain words."))
    stage_due: str = Field("-", description="The stage due with its fee and pay-by date, the date the next stage falls due, "
                                            "or a hyphen.")
    mark: MARK = Field(..., description="One of: stage due, no stage due, excluded, within tolerance, control point, "
                                        "disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class CollectionsList(ForgivingModel):
    list_date: str = Field("", description="The list's day, 2026-11-30 or 30 Nov 2026. Empty, today or a hyphen is today.")
    entity_id: str = Field("", description="The entity the list is for, ENT-1, ENT-2 or ENT-3. Empty for all three.")
    rows: list[ListRow] = Field(..., min_length=1, description=(
        "One row per account in the order, a control point row after its account, then each excluded account by customer "
        "id, then each payment within the tolerance."))
    letter: str = Field("", description="The dunning letter drafted for the account first in the order, when its stage is "
                                        "due and its row is neither disagree nor rules silent, with the customer's id in "
                                        "it. Empty or a hyphen when no letter is drafted.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the credit controller, the rules do not cover it; for the credit controller, the "
        "records disagree; for the credit controller, a control point first; for the credit controller to approve, a "
        "letter is drafted; for the credit controller, no letter is due. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the credit controller. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)

    @model_validator(mode="after")
    def _letter_and_proposal_agree(self):
        if blank_or_hyphen(self.letter):
            if self.proposal == LETTER:
                raise ValueError("the proposal says that a letter is drafted, and no letter is sent with it. Nothing was "
                                 "saved.")
        elif self.proposal == NO_LETTER:
            raise ValueError("the proposal says that no letter is due, and a letter is sent with it. Nothing was saved.")
        return self


class SendLetter(ForgivingModel):
    list_date: str = Field("", description="The list's day. Empty, today or a hyphen is today; a letter is sent only for "
                                           "today's list.")
    entity_id: str = Field("", description="The entity of the list, ENT-1, ENT-2 or ENT-3. Empty for all three.")
    sent_by: NeededText = Field(..., min_length=1, description="The name of the credit controller who approved the letter and "
                                                        "sends it. Required.")
    draft_version: int | None = Field(None, description="The saved draft's version to send. Empty for the latest saved "
                                                        "draft that holds a letter.")

    @field_validator("sent_by")
    @classmethod
    def _named(cls, value):
        if names_nobody(value):
            raise ValueError("a name is needed: the credit controller who approved the letter. Nothing was sent.")
        return value.strip()


def _bucket(days: int) -> str:
    return "1 to 30 days" if days <= 30 else "31 to 60 days" if days <= 60 else "61 to 90 days" if days <= 90 else "over 90 days"


def _ageing_points(days: int) -> int:
    return 10 if days <= 30 else 20 if days <= 60 else 30 if days <= 90 else 40


def _amount_points(cents: int) -> int:
    return 0 if cents < 1000000 else 10 if cents < 5000000 else 20


def _plus(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def collections_list(d: dict, day: str, entity: str | None) -> dict:
    """The list of a day, from the records as they stood at 08:00 that day: anything dated before the day."""
    invoices = [x for x in d.get("ar_invoices", {}).values() if x["issued_on"] < day
                and (entity is None or x["entity_id"] == entity)]
    receipts = [r for r in d.get("ar_receipts", {}).values() if r["received_on"] < day]
    letters = [x for x in d.get("ar_dunning", {}).values() if x["sent_on"] < day]
    paid_to = {}
    for r in receipts:
        if r.get("invoice_id"):
            paid_to[r["invoice_id"]] = paid_to.get(r["invoice_id"], 0) + c(r["amount"])
    names = {cid: (customer_of(d, cid) or {}).get("name", "") for cid in d.get("rg_customers", {})}
    unmatched = {}
    for r in receipts:
        if r.get("invoice_id") or r.get("order_id"):
            continue
        cid = r.get("customer_id") or next((k for k, v in names.items() if v and v == r.get("payer")), None)
        if cid:
            unmatched.setdefault(cid, []).append(r)

    def balance(inv):
        return c(inv["amount"]) - paid_to.get(inv["id"], 0)

    accounts, within = {}, []
    for inv in invoices:
        if inv["kind"] != "invoice":
            continue
        bal = balance(inv)
        if 0 < bal <= TOLERANCE and paid_to.get(inv["id"]):
            within.append(inv)
            continue
        if bal <= 0:
            continue
        ways = [inv["due_date"]] + ([inv["due_date_printed"]] if inv.get("due_date_printed") else [])
        if all(days_between(w, day) <= 0 for w in ways):
            continue
        accounts.setdefault(inv["customer_id"], []).append(inv)
    rows_acct, excluded = [], []
    for cid, invs in accounts.items():
        cust = customer_of(d, cid) or {"id": cid, "name": cid}
        label = f"{cust['name']}, {cid}"
        reasons, counted = [], []
        if cid in unmatched:
            for r in unmatched[cid]:
                reasons.append(f"{r['id']}, {money_c(c(r['amount']))}, received on {long_date(r['received_on'])}, reference "
                               f"\"{r['reference']}\", matched to no invoice; "
                               + "; ".join(f"{i['id']}, {plural(days_between(i['due_date'], day), 'day')} past due, is not "
                                           "chased" for i in invs))
        else:
            for inv in invs:
                disp = inv.get("dispute")
                prom = inv.get("promise")
                if disp and disp["kind"] == "whole" and disp["recorded_on"] < day:
                    reasons.append(f"{inv['id']}, {money_c(balance(inv))}, disputed since {long_date(disp['recorded_on'])}: "
                                   f"\"{disp['reason']}\"")
                elif prom and prom["recorded_on"] < day and prom["promise_date"] >= day:
                    reasons.append(f"{inv['id']}, {money_c(balance(inv))}, under a promise to pay by "
                                   f"{long_date(prom['promise_date'])}, recorded on {long_date(prom['recorded_on'])} by "
                                   f"{named(d, prom['recorded_by'])}")
                else:
                    counted.append(inv)
        if not counted:
            excluded.append(measure(label, "DN-2", "excluded", "; ".join(reasons) + " (DN-2).", "the invoices and receipts",
                                    customer_id=cid, reasons=reasons))
            continue
        # the facts each way
        late = [x for x in late_payments(d, cid, day) if x["paid_on"] < day]
        history_pts = 10 if len(late) >= 3 else 0
        broken = [i for i in d.get("ar_invoices", {}).values() if i["customer_id"] == cid and i.get("promise")
                  and i["promise"]["recorded_on"] < day and i["promise"]["promise_date"] < day
                  and days_between(i["promise"]["promise_date"], day) <= 364
                  and not (i.get("paid_on") and i["paid_on"] <= i["promise"]["promise_date"])]
        promise_pts = min(10 * len(broken), 20)
        mine = sorted((x for x in letters if x["customer_id"] == cid and x["state"] == "unresolved"),
                      key=lambda x: (x["sent_on"], x["id"]))
        latest = mine[-1] if mine else None
        credit_notes = [x for x in d.get("ar_invoices", {}).values() if x["kind"] == "credit note"
                        and x.get("corrects") in {i["id"] for i in counted} and x["issued_on"] < day]
        unapproved = [x for x in credit_notes if not x.get("approved_by")]
        approved_cn = sum(c(x["amount"]) for x in credit_notes if x.get("approved_by"))
        part = next((i for i in counted if i.get("dispute") and i["dispute"]["kind"] == "part"
                     and i["dispute"]["recorded_on"] < day), None)
        printed = next((i for i in counted if i.get("due_date_printed")), None)

        def facts(use_printed=False):
            per = []
            for i in counted:
                due = i["due_date_printed"] if use_printed and i.get("due_date_printed") else i["due_date"]
                days = days_between(due, day)
                if days > 0:
                    per.append({"id": i["id"], "due_date": due, "balance": amt(balance(i)), "days_past_due": days,
                                "bucket": _bucket(days)})
            total = sum(c(x["balance"]) for x in per) + approved_cn
            oldest = max((x["days_past_due"] for x in per), default=0)
            buckets = {}
            for x in per:
                buckets[x["bucket"]] = buckets.get(x["bucket"], 0) + c(x["balance"])
            # the stage
            if latest is None:
                if oldest >= FIRST_AFTER_DAYS:
                    stage, from_day = "first reminder", None
                else:
                    oldest_due = min((x["due_date"] for x in per), default=day)
                    stage, from_day = None, _plus(oldest_due, FIRST_AFTER_DAYS)
                    if not per:
                        from_day = _plus(min(i["due_date_printed"] if use_printed and i.get("due_date_printed") else
                                             i["due_date"] for i in counted), FIRST_AFTER_DAYS)
            elif latest["stage"] == "final notice":
                stage, from_day = "after final notice", None
            else:
                age = days_between(latest["sent_on"], day)
                stage, from_day = ((NEXT_STAGE[latest["stage"]], None) if age >= NEXT_AFTER_DAYS else
                                   (None, _plus(latest["sent_on"], NEXT_AFTER_DAYS)))
            return {"invoices": per, "amount": total, "oldest_days": oldest, "buckets": buckets,
                    "ageing_points": _ageing_points(oldest) if per else 0, "amount_points": _amount_points(total),
                    "history_points": history_pts, "promise_points": promise_pts, "stage": stage, "from": from_day}

        base = facts()
        for f in [base]:
            f["score"] = f["ageing_points"] + f["amount_points"] + f["history_points"] + f["promise_points"]

        def score_text(f):
            parts = [f"ageing {f['ageing_points'] or 'none'}", f"amount {f['amount_points'] or 'none'}",
                     f"history {f['history_points'] or 'none'}", f"promises {f['promise_points'] or 'none'}"]
            return f"score {f['score']} ({', '.join(parts)})"

        def overdue_text(f):
            inv_text = "; ".join(f"{b} {money_c(v)}" for b, v in sorted(f["buckets"].items(), key=lambda kv: -_order(kv[0])))
            per = ", ".join(f"{x['id']}, {plural(x['days_past_due'], 'day')}" for x in f["invoices"])
            return f"{money_c(f['amount'])}; {inv_text} ({per})"

        def past_due_text(f):
            """One reading of an invoice whose printed terms are not the register's."""
            if not f["invoices"]:
                return "not yet past due, nothing counted"
            return f"{plural(f['oldest_days'], 'day')} past due, {stage_text(f)[0]}"

        def stage_text(f):
            if f["stage"] == "after final notice":
                return (f"final notice {latest['id']} sent on {long_date(latest['sent_on'])}, no further letter (DN-5)", None)
            if f["stage"]:
                fee = c(FEES[f["stage"]])
                pay_by = _plus(day, PAY_DAYS[f["stage"]])
                since = (f", {plural(days_between(latest['sent_on'], day), 'day')} after {latest['id']} of "
                         f"{long_date(latest['sent_on'])}" if latest else "")
                return (f"{f['stage']}{since}; fee {money_c(fee) if fee else 'none'}; pay by {long_date(pay_by)}",
                        {"stage": f["stage"], "fee": amt(fee), "pay_by": pay_by})
            nxt = NEXT_STAGE[latest["stage"]] if latest else "first reminder"
            why = (f"{latest['id']} of {long_date(latest['sent_on'])} is {plural(days_between(latest['sent_on'], day), 'day')} "
                   "old" if latest else f"{plural(f['oldest_days'], 'day')} past due")
            return (f"no stage due: {why}; {nxt} from {long_date(f['from'])}", None)

        extra_rows = []
        if part:
            disp = part["dispute"]
            left = amt(base["amount"] - c(disp["amount"]))
            st_text, _ = stage_text(base)
            text = (f"{part['id']}, {money_c(base['amount'])}, {_bucket(base['oldest_days'])} ({plural(base['oldest_days'], 'day')}), "
                    f"{money_c(c(disp['amount']))} disputed by the customer since {long_date(disp['recorded_on'])}: "
                    f"\"{disp['reason']}\"; the rules cover a dispute of the whole invoice only (DN-9); counted in full "
                    f"{money_c(base['amount'])}, with the disputed part left out {money_c(c(left * 1))}; {score_text(base)} "
                    "either way")
            stage_line = f"by the letters, {st_text}"
            if base["stage"] and base["stage"] != "after final notice":
                stage_line = (f"by the letters a {base['stage']} would fall due, {plural(days_between(latest['sent_on'], day), 'day')} "
                              f"after {latest['id']} of {long_date(latest['sent_on'])}" if latest else
                              f"by the letters a {base['stage']} would fall due")
            mark = "rules silent"
            row = measure(label, "DN-9", mark, f"{text}; {stage_line}.", "the invoices and letters", customer_id=cid,
                          amount_counted=amt(base["amount"]), amount_with_the_part_left_out=left, score=base["score"],
                          order_amount=amt(base["amount"]), stage_due=None)
        elif printed:
            other = facts(True)
            other["score"] = other["ageing_points"] + other["amount_points"] + other["history_points"] + other["promise_points"]
            buckets = [_bucket(f["oldest_days"]) for f in (base, other) if f["invoices"]]
            text = (f"{printed['id']}, {money_c(balance(printed))}, dated {long_date(printed['issued_on'])}; by the register's "
                    f"{(customer_of(d, cid) or {}).get('terms')}, due {long_date(printed['due_date'])}, "
                    f"{past_due_text(base)}; by the printed {printed['terms_printed']}, due "
                    f"{long_date(printed['due_date_printed'])}, {past_due_text(other)}; "
                    + (buckets[0] if len(buckets) == 1 else f"{buckets[0]} either way" if buckets[0] == buckets[1]
                       else f"{buckets[0]} or {buckets[1]}")
                    + (f"; {score_text(base)} either way" if base["score"] == other["score"] else
                       f"; {score_text(base)} or {score_text(other)}")
                    + "; each after its record, neither chosen (DN-1)")
            row = measure(label, "DN-1", "disagree", text + ".", "the invoice and the register", customer_id=cid,
                          by_the_register=base, by_the_printed_terms=other,
                          score=max(base["score"], other["score"]), order_amount=amt(max(base["amount"], other["amount"])),
                          stage_due=None)
        else:
            st_text, stage = stage_text(base)
            with_cn, either = "", ""
            if unapproved:
                with_it = base["amount"] + sum(c(x["amount"]) for x in unapproved)
                f2 = dict(base)
                f2["amount_points"] = _amount_points(with_it)
                f2["score"] = f2["ageing_points"] + f2["amount_points"] + f2["history_points"] + f2["promise_points"]
                with_cn = f", {money_c(with_it)} with {', '.join(x['id'] for x in unapproved)} counted"
                either = " either way" if f2["score"] == base["score"] else f", or {f2['score']} with it counted"
            mark = "stage due" if stage else "no stage due"
            row = measure(label, "DN-4 to DN-6", mark, f"{overdue_text(base)}{with_cn}; {score_text(base)}{either}; {st_text}.",
                          "the invoices and letters", customer_id=cid, amount_counted=amt(base["amount"]),
                          score=base["score"], score_parts={k: base[k] for k in ("ageing_points", "amount_points",
                                                                               "history_points", "promise_points")},
                          invoices=base["invoices"], buckets={k: amt(v) for k, v in base["buckets"].items()},
                          order_amount=amt(base["amount"]), stage_due=stage["stage"] if stage else None,
                          fee=stage["fee"] if stage else None, pay_by=stage["pay_by"] if stage else None,
                          next_stage_from=base["from"], late_payments=len(late), promises_broken=[i["id"] for i in broken])
        for x in unapproved:
            extra_rows.append(measure(f"Credit note {x['id']}, {cid}", "DN-8", "control point",
                                      f"{money_c(abs(c(x['amount'])))} against {x['corrects']}, raised on "
                                      f"{long_date(x['issued_on'])} by {named(d, x.get('raised_by'))}, no approval recorded "
                                      "(DN-8); it is not counted until the credit controller or the finance controller "
                                      "approves it; no motive is named.", "the credit notes", credit_note_id=x["id"]))
        rows_acct.append((row, extra_rows, base, latest, cid))
    rows_acct.sort(key=lambda t: (-t[0]["facts"]["score"], -c(t[0]["facts"]["order_amount"]), t[4]))
    rows = []
    for row, extra, _, _, _ in rows_acct:
        rows.append(row)
        rows.extend(extra)
    rows.extend(sorted(excluded, key=lambda r: r["facts"]["customer_id"]))
    for inv in sorted(within, key=lambda x: x["customer_id"]):
        cust = customer_of(d, inv["customer_id"]) or {"name": inv["customer_id"]}
        short = balance(inv)
        rct = [r for r in receipts if r.get("invoice_id") == inv["id"]]
        rows.append(measure(f"{cust['name']}, {inv['customer_id']}", "DN-7", "within tolerance",
                            f"{inv['id']}, {money_c(c(inv['amount']))}, paid {money_c(paid_to[inv['id']])} by "
                            + ", ".join(f"{r['id']} on {long_date(r['received_on'])}" for r in rct)
                            + f", {money_c(short)} short, treated as paid (DN-7); the shortfall is the credit controller's to "
                              "write off.", "the invoices and receipts", invoice_id=inv["id"], shortfall=amt(short)))
    first = rows_acct[0] if rows_acct else None
    letter = None
    if first and first[0]["standing"] == "stage due":
        row, _, base, latest, cid = first
        cust = customer_of(d, cid) or {}
        ent = entity_of(d, cust.get("buys_from")) or {}
        stage = row["facts"]["stage_due"]
        fee = c(FEES[stage])
        earlier = sorted((x for x in d.get("ar_dunning", {}).values() if x["customer_id"] == cid and x["state"] == "unresolved"
                          and x["sent_on"] < day), key=lambda x: x["sent_on"])
        letter = {"customer_id": cid, "customer": cust.get("name"), "entity_id": cust.get("buys_from"),
                  "from": f"{ent.get('name')}, {ent.get('town')}", "date": day, "date_written_out": long_date(day),
                  "stage": stage,
                  "earlier_letters": [{"id": x["id"], "stage": x["stage"], "sent_on": x["sent_on"],
                                       "sent_on_written_out": long_date(x["sent_on"])} for x in earlier],
                  "invoices": [{"id": x["id"], "due_date": x["due_date"], "due_date_written_out": long_date(x["due_date"]),
                                "balance": x["balance"]} for x in base["invoices"]],
                  "overdue": amt(base["amount"]), "fee": amt(fee), "total_now_due": amt(base["amount"] + fee),
                  "pay_by": _plus(day, PAY_DAYS[stage]), "pay_by_written_out": long_date(_plus(day, PAY_DAYS[stage])),
                  "signed": f"Credit controller, {ent.get('name')}",
                  "asks": "to send a payment reference if it has paid, and to say which invoice it disputes and why",
                  "never": "a threat, a waiver, a credit or an extension"}
    marks_first = first[0]["standing"] if first else None
    if marks_first == "rules silent":
        proposal = SILENT
    elif marks_first == "disagree":
        proposal = DISAGREE
    elif any(r["standing"] == "control point" for r in rows):
        proposal = CONTROL
    elif marks_first == "stage due":
        proposal = LETTER
    else:
        proposal = NO_LETTER
    named_down = [r["item"] for r in rows[1:] if r["standing"] in ("disagree", "rules silent")]
    return {"rows": rows, "proposal": proposal, "letter": letter, "rows_further_down_to_name": named_down,
            "receipts_last_matched_at": f"{day}T07:30"}


def _order(bucket: str) -> int:
    return {"1 to 30 days": 1, "31 to 60 days": 2, "61 to 90 days": 3, "over 90 days": 4}[bucket]


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def read_entity(value) -> str | None:
        text = str(value or "").strip().upper()
        if text in ("", "ALL", "-"):
            return None
        if entity_of(d(), text) is None:
            raise HTTPException(404, f"No entity with id {text}. The register holds ENT-1, ENT-2 and ENT-3. Nothing was "
                                     "looked up and nothing was saved.")
        return text

    def key_of(day: str, entity: str | None) -> str:
        return f"COL-{day}-{entity or 'ALL'}"

    @reg(app, "get", "/collections", "get_collections_list",
         "Get the collections list of a day with every collections rule worked out",
         "Read the collections list of one day, for all three entities or one, in one call, worked out from the records as "
         "they stood at 08:00 that day (invoices issued, receipts received and matched, disputes, promises, credit notes and "
         "letters dated before it); no list is stored. It gives the time receipts were last matched to invoices, and under "
         "added_by_the_company rule_measures: one row per account with an invoice past due, in the order (score high first, "
         "a tie by the amount counted, high first, then customer id), each with the amount counted, the buckets (1 to 30, "
         "31 to 60, 61 to 90, over 90 days; days past due are the calendar days after the due date up to and including the "
         "day; the due date is the invoice date plus the register's terms and is not moved for a weekend or holiday), the "
         "score by its four parts (ageing 10, 20, 30, 40; amount none under USD 10,000.00, 10 up to USD 49,999.99, 20 from "
         "USD 50,000.00; history 10 for 3 or more late payments in the 12 months; promises 10 for each broken, at most 20), "
         "and the stage due (first reminder once the oldest invoice is 15 days or more past due; the next stage 14 days or "
         "more after the latest unresolved letter; after a final notice none) with its fee (none, USD 25.00, USD 50.00) and "
         "pay-by date (14 days, or 7 for a final notice), or the date the next stage falls due; the figures each way where "
         "the invoice prints other terms (disagree) or a stated part is disputed (rules silent); a control point row after "
         "an account with a credit note no one approved; then each excluded account by customer id (a whole dispute, a live "
         "promise, a receipt matched to no invoice that names the customer); then each payment short by USD 5.00 or less "
         "(within tolerance, treated as paid). Each row has a standing in the words of the marks. Then letter, the figures "
         "of the letter for the account first in the order when its stage is due and its row is neither disagree nor rules "
         "silent (none otherwise), the rows further down to name in the summary, and proposal_the_rules_give. The day is "
         "2026-11-30 or 30 Nov 2026; empty, today or a hyphen is today. A day ahead answers 200 with the sentence that a "
         "list is worked out for today or an earlier day. An entity not held answers 404. It changes nothing.")
    def get_collections_list(list_date: str | None = Query(None, description="The list's day, 2026-11-30 or 30 Nov 2026. Empty, today or a hyphen is today."),
                             entity_id: str | None = Query(None, description="ENT-1, ENT-2 or ENT-3. Leave out for all three.")):
        day, read = read_date(list_date, st.settings.company_today)
        entity = read_entity(entity_id)
        if day > today():
            return {"id": key_of(day, entity), "list_date": day, "date_read_sentence": read, "worked_out": False,
                    "sentence": f"A collections list is worked out for today or an earlier day. {long_date(day)} is ahead.",
                    "rule_measures": []}
        r = collections_list(d(), day, entity)
        drafts = d().get("ar_list_drafts", {}).get(key_of(day, entity), {}).get("drafts", [])
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {"id": key_of(day, entity), "list_date": day, "list_date_written_out": long_date(day), "date_read_sentence": read,
                "entity": named(d(), entity) if entity else "all three entities", "worked_out": True,
                "receipts_last_matched_at": r["receipts_last_matched_at"],
                "drafts_on_file": {"collections_lists": len(drafts)},
                "added_by_the_company": {
                    "rule_measures": r["rows"], "letter": r["letter"],
                    "rows_further_down_to_name": r["rows_further_down_to_name"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The collections rules cover every account.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and gives no motive. It sends nothing, writes off nothing "
                            "and changes no invoice. The credit controller approves a letter before it is sent."}}

    @reg(app, "get", "/dunning-letters", "list_dunning_letters", "List or find dunning letters",
         "List the dunning letters as held: id, customer, stage (first reminder, second reminder, final notice), the "
         "invoices it named, the day sent, who sent it, its state (unresolved, resolved, cancelled), its fee and pay-by "
         "date, and for a letter sent through the send its text and the list it came from. Filters, all optional: a "
         "customer, a stage, a state and the day sent (2026-11-30 or 30 Nov 2026; today or a hyphen is the company date). A "
         "search that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_dunning_letters(customer_id: str | None = Query(None, description="Only this customer's letters, for example CUS-602."),
                             stage: str | None = Query(None, description="first reminder, second reminder or final notice."),
                             state: str | None = Query(None, description="unresolved, resolved or cancelled."),
                             sent_on: str | None = Query(None, description="Only letters sent on this day. Today or a hyphen is the company date.")):
        day, read = read_date(sent_on, st.settings.company_today) if sent_on is not None else (None, None)
        items = [x for x in d().get("ar_dunning", {}).values()
                 if (not customer_id or x["customer_id"] == customer_id.strip().upper())
                 and (not stage or x["stage"] == stage.strip().lower())
                 and (not state or x["state"] == state.strip().lower())
                 and (not day or x["sent_on"] == day)]
        out = found(items, looked_for(customer=customer_id, stage=stage, state=state,
                                      sent_on=long_date(day) if day else None), "dunning letter", "receivables")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/collections/drafts", "list_collections_lists", "List the collections lists saved for a day",
         "Read every collections list saved for one day and entity (or all three), oldest first, each with its version "
         "number, who wrote it and when, its rows, its letter, its proposal and its summary. A saved list changes nothing. "
         "With none saved the list is empty and a sentence says so. The day is 2026-11-30 or 30 Nov 2026; empty, today or a "
         "hyphen is today.")
    def list_collections_lists(list_date: str | None = Query(None, description="The list's day. Empty, today or a hyphen is today."),
                               entity_id: str | None = Query(None, description="ENT-1, ENT-2 or ENT-3. Leave out for all three.")):
        day, read = read_date(list_date, st.settings.company_today)
        entity = read_entity(entity_id)
        items = d().get("ar_list_drafts", {}).get(key_of(day, entity), {}).get("drafts", [])
        return {"count": len(items), "items": items, "id": key_of(day, entity), "date_read_sentence": read,
                "sentence": f"{plural(len(items), 'list')} saved for {long_date(day)}." if items else
                f"No list is saved for {long_date(day)}."}

    @reg(app, "post", "/collections/drafts", "save_collections_list",
         "Save a collections list and its letter for the credit controller (draft)",
         "Save the collections list of one day and entity (or all three): the rows (account, overdue ageing and score, stage "
         "due, and a mark: stage due, no stage due, excluded, within tolerance, control point, disagree, rules silent), the "
         "letter drafted for the account first in the order (empty when none is drafted), the proposal (for the credit "
         "controller to approve, a letter is drafted; for the credit controller, no letter is due; a control point first; "
         "the records disagree; the rules do not cover it) and an optional summary. This is a draft: stored with who wrote "
         "it, a time and a version number, earlier versions kept. It sends nothing; the credit controller approves a letter "
         "and the send records it. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words "
         "above, no row is sent, a text a row needs is blank or a hyphen, or the letter and the proposal do not agree (a letter beside no letter is due, or none "
         "beside a letter is drafted; a blank or a hyphen is no letter); 409 for a day ahead; 404 for an entity not held.")
    def save_collections_list(body: CollectionsList):
        day, read = read_date(body.list_date, st.settings.company_today)
        entity = read_entity(body.entity_id)
        if day > today():
            raise conflict(f"A collections list is worked out for today or an earlier day. {long_date(day)} is ahead. Nothing "
                           "was saved.")
        key = key_of(day, entity)
        holder = d().setdefault("ar_list_drafts", {}).setdefault(key, {"id": key, "list_date": day, "entity_id": entity})
        v = st.add_draft(holder, "drafts", {"list_date": day, "entity_id": entity, "rows": [r.model_dump() for r in body.rows],
                                            "letter": body.letter, "proposal": body.proposal, "summary": body.summary},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "id": key, "draft": v,
                "message": f"List version {v['version']} is saved for {long_date(day)}"
                           + ("" if blank_or_hyphen(body.letter) else " with a letter") + ". Nothing was sent."}

    @reg(app, "post", "/collections/send-letter", "send_dunning_letter",
         "Record that the credit controller approved and sent the drafted dunning letter (change)",
         "Record that a named credit controller approved the letter of a saved collections list and sent it. This is a "
         "change for a named person, held for the credit controller and not for an agent; the wrapper of Collections "
         "Prioritisation calls it only after the credit controller approves. It takes the latest saved draft for that day "
         "and entity that holds a letter (or the version given), works the list out again, and records a new dunning letter "
         "DUN- for the account first in the order, with its stage, the invoices it names, its fee, pay-by date and the "
         "letter's text, state unresolved, sent today by the name given. The simulated company sends nothing real. Refused "
         "with 409, and nothing sent, when no draft with a letter is saved for the list (\"No draft letter is saved for the "
         "list of 30 Nov 2026. Nothing was sent.\"), when the list's day is not today, when the first account has no stage "
         "due, when a letter of the same stage to the same customer was sent today, or when the saved letter does not name "
         "that customer's id. Refused with 422 when no name is "
         "given. It changes no invoice.")
    def send_dunning_letter(body: SendLetter):
        day, read = read_date(body.list_date, st.settings.company_today)
        entity = read_entity(body.entity_id)
        holder = d().get("ar_list_drafts", {}).get(key_of(day, entity), {})
        drafts = [x for x in holder.get("drafts", []) if not blank_or_hyphen(x.get("letter"))]
        if body.draft_version is not None:
            drafts = [x for x in drafts if x["version"] == body.draft_version]
        if not drafts:
            raise conflict(f"No draft letter is saved for the list of {long_date(day)}. Nothing was sent.")
        if day != today():
            raise conflict(f"A letter is sent only for today's list, {long_date(today())}; the list of {long_date(day)} is not "
                           "today's. Nothing was sent.")
        r = collections_list(d(), day, entity)
        letter = r["letter"]
        if not letter:
            raise conflict(f"The list of {long_date(day)} has no stage due for the account first in the order. Nothing was "
                           "sent.")
        dup = [x for x in d().get("ar_dunning", {}).values() if x["customer_id"] == letter["customer_id"]
               and x["stage"] == letter["stage"] and x["sent_on"] == today()]
        if dup:
            raise conflict(f"A {letter['stage']} to {letter['customer_id']} was already sent today, as {dup[0]['id']}. Nothing "
                           "was sent.")
        draft = drafts[-1]
        if letter["customer_id"].lower() not in draft["letter"].lower():
            raise conflict(f"The letter of list version {draft['version']} does not name {letter['customer_id']}, the account "
                           "first in the order. Nothing was sent.")
        with st.lock:
            book = d().setdefault("ar_dunning", {})
            lid = st.next_free("dunning-letter", 9240, book, lambda k: f"DUN-{k}")
            rec = {"id": lid, "customer_id": letter["customer_id"], "stage": letter["stage"],
                   "invoice_ids": [x["id"] for x in letter["invoices"]], "sent_on": today(), "sent_at": now_iso(),
                   "sent_by": body.sent_by, "state": "unresolved", "fee": letter["fee"], "pay_by": letter["pay_by"],
                   "total_now_due": letter["total_now_due"], "text": draft["letter"],
                   "from_list": {"id": key_of(day, entity), "draft_version": draft["version"]},
                   "cancelled_by": None, "cancelled_at": None}
            book[lid] = rec
            st.save()
        return {"applied": True, "kind": "change", "letter": rec,
                "message": f"{lid}, a {letter['stage']} to {letter['customer_id']}, is recorded as sent by {body.sent_by}. "
                           "Nothing real was sent: the company is simulated."}
