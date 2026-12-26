"""Core banking: the sums of the fees on an account, and a check of the passages a reply means to cite.

Both only read. The save of a draft contact note uses the same two, so a draft that cites words a source does not
hold, or gives a fee total the records do not give, is refused before anything is stored.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg
from ..fields import FiniteNumber

PAID_BY_THE_BANK = ("fee_refund", "payment_refund", "chargeback_credit", "redress")  # money the bank gives back is not money paid in
FIGURE_MEASURES = ("fees_charged", "fees_refunded", "fees_net", "paid_in_counted", "paid_in_own_accounts", "paid_in_total")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


class Passage(BaseModel):
    source: str = Field(..., min_length=1, description="Where the words are: a document code such as MTB-PRD-051, or a contact id such as CNT-5013.")
    clause: str = Field("", description="Optional. The clause number of the document, for example 2.2. When given, the words must be in that clause.")
    words: str = Field(..., min_length=1, description="The words to cite, exactly as the source gives them.")


class PassagesToCheck(BaseModel):
    passages: list[Passage] = Field(..., min_length=1, description="The passages a reply means to cite, each with its source and its words.")


class FeeFigure(BaseModel):
    label: str = Field(..., min_length=1, description="What the figure is, in plain words, for example Monthly account fees, net, since September.")
    value: FiniteNumber = Field(..., description="The figure as a number, in the account's currency.")
    account_id: str = Field(..., min_length=1, description="The account the figure is of, for example ACC-1016-01.")
    measure: str = Field(..., description="Which sum it is: " + ", ".join(FIGURE_MEASURES) + ".")
    date_from: str = Field("", description="First date of the period, YYYY-MM-DD. Leave empty for the first record.")
    date_to: str = Field("", description="Last date of the period, YYYY-MM-DD. Leave empty for the bank's date today.")
    month: str = Field("", description="Optional. One calendar month of the period, YYYY-MM.")
    kind: str = Field("", description="Optional. One kind of fee, as the fee sums name it, for example Monthly account fee.")


def words(text: str) -> str:
    return " ".join(str(text or "").translate(QUOTES).split())


def clean_quote(text: str) -> str:
    return words(text).strip(" .,;:\"'")


def _month_end(month: str) -> str:
    y, m = int(month[:4]), int(month[5:7])
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return date.fromordinal(nxt.toordinal() - 1).isoformat()


def _iso(text: str, name: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        raise HTTPException(422, f"{name} {text!r} is not a date written YYYY-MM-DD. Nothing was worked out.")


def _usd(x: float) -> str:
    return f"USD {x:,.2f}"


def fee_kind(narrative: str) -> str:
    return (narrative or "").split(",")[0].strip()


def fee_sums(data: dict, account_id: str, date_from: str, date_to: str, today: str) -> dict:
    """The fees charged to one account and the refunds of fees, by kind and by month, and what was paid into the account
    each month, split into payments from others and from the customer's own accounts."""
    acc = data["accounts"][account_id]
    own = {a["account_id"] for a in data["accounts"].values() if a["customer_id"] == acc["customer_id"]} | {acc["customer_id"]}
    rows = sorted((t for t in data["transactions"].values() if t["account_id"] == account_id), key=lambda t: (t["date"], t["transaction_id"]))
    first = rows[0]["date"] if rows else None
    lo, hi = date_from or (first or today), date_to or today
    if hi < lo:
        raise HTTPException(422, f"The period ends on {hi}, before it starts on {lo}. Nothing was worked out.")
    inside = [t for t in rows if lo <= t["date"] <= hi]
    by_id = {t["transaction_id"]: t for t in rows}
    fees, refunds = [], []
    for t in inside:
        if t["type"] == "fee" and t["direction"] == "debit":
            fees.append({"transaction_id": t["transaction_id"], "date": t["date"], "kind": fee_kind(t["narrative"]), "amount": t["amount"],
                         "narrative": t["narrative"]})
        elif t["type"] == "fee_refund" and t["direction"] == "credit":
            m = re.search(r"TXN-[0-9A-Z]+-[0-9A-Z]+", t["narrative"])
            of = m.group(0) if m and m.group(0) in by_id else ""
            refunds.append({"transaction_id": t["transaction_id"], "date": t["date"], "amount": t["amount"], "refund_of": of or None,
                            "kind": fee_kind(by_id[of]["narrative"]) if of else "Refund of a fee", "narrative": t["narrative"]})
    refunded_by = {}
    for r in refunds:
        if r["refund_of"]:
            refunded_by.setdefault(r["refund_of"], []).append(r["transaction_id"])
    for f in fees:
        f["refunded_by"] = refunded_by.get(f["transaction_id"], [])

    def sums(fee_rows, refund_rows, credit_rows):
        charged = round(sum(f["amount"] for f in fee_rows), 2)
        back = round(sum(r["amount"] for r in refund_rows), 2)
        counted = round(sum(t["amount"] for t in credit_rows if t["counterparty_id"] not in own), 2)
        mine = round(sum(t["amount"] for t in credit_rows if t["counterparty_id"] in own), 2)
        return {"fees_charged": charged, "fees_charged_count": len(fee_rows), "fees_refunded": back, "fees_refunded_count": len(refund_rows),
                "fees_net": round(charged - back, 2), "paid_in_counted": counted, "paid_in_own_accounts": mine, "paid_in_total": round(counted + mine, 2)}

    credits = [t for t in inside if t["direction"] == "credit" and t["type"] not in PAID_BY_THE_BANK]
    kinds = sorted({f["kind"] for f in fees} | {r["kind"] for r in refunds})
    by_kind = []
    for k in kinds:
        s = sums([f for f in fees if f["kind"] == k], [r for r in refunds if r["kind"] == k], [])
        by_kind.append({"kind": k, **{x: s[x] for x in ("fees_charged", "fees_charged_count", "fees_refunded", "fees_refunded_count", "fees_net")}})
    months = []
    from_held, to_held = max(lo, first or today), min(hi, today)  # the months of the records held, whatever the period asked
    y, m = int(from_held[:4]), int(from_held[5:7])
    while f"{y:04d}-{m:02d}" <= to_held[:7]:
        key = f"{y:04d}-{m:02d}"
        in_m = lambda rs: [r for r in rs if r["date"][:7] == key]
        s = sums(in_m(fees), in_m(refunds), in_m(credits))
        whole = bool(first) and first <= f"{key}-01" and _month_end(key) <= today and lo <= f"{key}-01" and _month_end(key) <= hi
        months.append({"month": key, "whole_month_in_records": whole, **s,
                       "by_kind": [{"kind": k, **{x: v for x, v in sums([f for f in in_m(fees) if f["kind"] == k],
                                                                       [r for r in in_m(refunds) if r["kind"] == k], []).items()
                                                  if x.startswith("fees")}} for k in kinds
                                   if any(f["kind"] == k for f in in_m(fees)) or any(r["kind"] == k for r in in_m(refunds))]})
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    total = sums(fees, refunds, credits)
    sentences = [f"From {lo} to {hi}, the fees charged to {account_id} come to {_usd(total['fees_charged'])} in {total['fees_charged_count']} "
                 f"entr{'y' if total['fees_charged_count'] == 1 else 'ies'}, and the refunds of fees to {_usd(total['fees_refunded'])} in "
                 f"{total['fees_refunded_count']} entr{'y' if total['fees_refunded_count'] == 1 else 'ies'}: {_usd(total['fees_net'])} net."]
    sentences += [f"{k['kind']}: charged {_usd(k['fees_charged'])} ({k['fees_charged_count']}), refunded {_usd(k['fees_refunded'])} "
                  f"({k['fees_refunded_count']}), {_usd(k['fees_net'])} net." for k in by_kind]
    sentences += [f"{r['transaction_id']} on {r['date']} refunds {r['refund_of']}, {_usd(r['amount'])}." for r in refunds if r["refund_of"]]
    for mo in months:
        part = "" if mo["whole_month_in_records"] else " The records read do not cover the whole month."
        sentences.append(f"{mo['month']}: paid in {_usd(mo['paid_in_total'])}, of which {_usd(mo['paid_in_own_accounts'])} from the customer's "
                         f"own accounts and {_usd(mo['paid_in_counted'])} from others; fees charged {_usd(mo['fees_charged'])}, refunded "
                         f"{_usd(mo['fees_refunded'])}.{part}")
    if first:
        sentences.append(f"The records of {account_id} begin on {first}.")
    return {"account_id": account_id, "customer_id": acc["customer_id"], "product": acc["product"], "currency": acc["currency"],
            "date_from": lo, "date_to": hi, "records_from": first, "fees": fees, "refunds": refunds, "by_kind": by_kind,
            "by_month": months, "totals": total, "sentences": sentences, "read_on": today}


def figure_value(sums: dict, fig: FeeFigure) -> float | None:
    """The value the fee sums give for one figure of a draft, or None when its month or kind is not in them."""
    if fig.month:
        rows = [m for m in sums["by_month"] if m["month"] == fig.month.strip()]
        if not rows:
            return None
        if fig.kind:
            k = [x for x in rows[0]["by_kind"] if x["kind"].lower() == fig.kind.strip().lower()]
            return (k[0][fig.measure] if k else 0.0) if fig.measure.startswith("fees") else None
        return rows[0][fig.measure]
    if fig.kind:
        k = [x for x in sums["by_kind"] if x["kind"].lower() == fig.kind.strip().lower()]
        return (k[0][fig.measure] if k else 0.0) if fig.measure.startswith("fees") else None
    return sums["totals"][fig.measure]


def document_texts(data: dict, policy_id: str) -> dict | None:
    """The clauses of one document of the policy library, each as plain words, and the whole document."""
    pol = data["policy_library"].get(policy_id)
    if not pol:
        return None
    clauses = {c["clause"]: words(c["text"]) for s in pol["sections"] for c in s["clauses"]}
    whole = " ".join([words(pol["issued"])] + [words(f"{s['section']}. {s['heading']}") + " " + " ".join(
        words(f"{c['clause']} {c['text']}") for c in s["clauses"]) for s in pol["sections"]])
    return {"clauses": clauses, "whole": whole}


def check_passage(data: dict, p: Passage, customer_id: str = "") -> dict:
    """Whether one passage is in its source letter for letter, with one sentence that says so."""
    src, clause = p.source.strip().upper(), p.clause.strip()
    said = clean_quote(p.words)
    out = {"source": src, "clause": clause or None, "words": p.words, "found": False, "found_in_clause": None}
    if src.startswith("CNT-"):
        c = data["contacts"].get(src)
        if not c or (customer_id and c["customer_id"] != customer_id):
            out["sentence"] = (f"{src} is not a contact of {customer_id}." if c else f"The bank holds no contact {src}.")
            return out
        out["found"] = bool(said) and said in words(c["summary"])
        out["sentence"] = (f"The words are in {src}, letter for letter." if out["found"]
                           else f"The words {p.words!r} are not in {src}, letter for letter.")
        return out
    doc = document_texts(data, src)
    if doc is None:
        out["sentence"] = f"The bank holds no document {src}."
        return out
    said = re.sub(r"^\d+\.\d+\s+", "", said)
    if clause:
        if clause not in doc["clauses"]:
            out["sentence"] = f"{src} has no clause {clause}."
            return out
        out["found"] = bool(said) and said in doc["clauses"][clause]
        out["found_in_clause"] = clause if out["found"] else None
        if not out["found"]:
            elsewhere = [k for k, v in doc["clauses"].items() if said and said in v]
            out["sentence"] = (f"The words are in {src} clause {elsewhere[0]}, not in clause {clause}." if elsewhere
                               else f"The words {p.words!r} are not in {src} clause {clause}, letter for letter.")
            return out
        out["sentence"] = f"The words are in {src} clause {clause}, letter for letter."
        return out
    hit = [k for k, v in doc["clauses"].items() if said and said in v]
    out["found"] = bool(said) and (bool(hit) or said in doc["whole"])
    out["found_in_clause"] = hit[0] if hit else None
    out["sentence"] = ((f"The words are in {src} clause {hit[0]}, letter for letter." if hit else f"The words are in {src}, letter for letter.")
                       if out["found"] else f"The words {p.words!r} are not in {src}, letter for letter.")
    return out


def register_core_checks(app, ctx: Ctx) -> None:
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.bank_today.isoformat()

    @reg(app, "get", "/accounts/{account_id}/fees", "work_out_account_fees", "Work out the fees on an account (reads only)",
         "Work out the sums of the fees on one account over a period, so that no total is added up by hand. It gives every fee "
         "charged (transaction id, date, kind, amount and the refunds of it), every refund of a fee with the fee it refunds, the "
         "totals by kind of fee (charged, refunded and net, each with its count), and for each calendar month of the period the "
         "fees charged and refunded and what was paid into the account: from others (paid_in_counted), from the customer's own "
         "accounts with the bank (paid_in_own_accounts) and in all. What the bank gives back, a refund, a redress or the credit of a "
         "chargeback, is not counted as paid in. whole_month_in_records says whether the records cover the whole month. The kind of a fee is its narrative up to the first comma. sentences says the same in plain words. It reads "
         "only, decides nothing about what is due and changes nothing. read_on is the bank's date today, the date of this reading.")
    def work_out_account_fees(account_id: str = Path(..., description="Account id, for example ACC-1016-01."),
                              date_from: str = Query("", description="First date to include, YYYY-MM-DD. Leave empty for the first record."),
                              date_to: str = Query("", description="Last date to include, YYYY-MM-DD. Leave empty for the bank's date today.")):
        if account_id not in d()["accounts"]:
            raise not_found("account", account_id, "Use list_customer_accounts to find account ids.")
        return fee_sums(d(), account_id, _iso(date_from, "date_from"), _iso(date_to, "date_to"), today())

    @reg(app, "post", "/passages/check", "check_cited_passages", "Check the passages a reply means to cite (reads only)",
         "Before a reply cites a document or a customer's message, give each passage it means to cite: the source (a document "
         "code of the bank's product and policy documents, such as MTB-PRD-051, or a contact id such as CNT-5013), the clause "
         "number where it is a document (optional) and the words. For each passage it says whether the words are in that source, "
         "and that clause, letter for letter (spaces and the kind of quotation mark aside, and a clause number at the start of the "
         "words is allowed), in which clause they are when they are elsewhere, or that the bank holds no such source. all_found "
         "is true only when every passage was found. It reads only and saves nothing.")
    def check_cited_passages(body: PassagesToCheck):
        rows = [{"n": k, **check_passage(d(), p)} for k, p in enumerate(body.passages, start=1)]
        return {"count": len(rows), "items": rows, "all_found": all(r["found"] for r in rows),
                "sentences": [f"Passage {r['n']}: {r['sentence']}" for r in rows]}


def check_note(data: dict, customer_id: str, citations: list, figures: list, record_ids: list, today: str) -> None:
    """Refuses with 422 a draft note whose passage is not in its source, whose id the system does not hold for this
    customer, or whose fee figure differs from what the fee sums give."""
    for k, p in enumerate(citations, start=1):
        r = check_passage(data, p, customer_id)
        if not r["found"]:
            raise HTTPException(422, f"Citation {k}: {r['sentence']} Nothing was saved.")
    accounts = {a["account_id"] for a in data["accounts"].values() if a["customer_id"] == customer_id}
    for rid in record_ids:
        x = rid.strip().upper()
        ok = (x == customer_id or x in accounts or (x in data["transactions"] and data["transactions"][x]["account_id"] in accounts)
              or (x in data["contacts"] and data["contacts"][x]["customer_id"] == customer_id) or x in data["policy_library"])
        if not ok:
            raise HTTPException(422, f"The id {rid} is not a record of {customer_id} that the bank holds. Nothing was saved.")
    for k, f in enumerate(figures, start=1):
        if f.measure not in FIGURE_MEASURES:
            raise HTTPException(422, f"Figure {k} ({f.label}): the measure {f.measure!r} is not one of {', '.join(FIGURE_MEASURES)}. Nothing was saved.")
        acc = f.account_id.strip().upper()
        if acc not in accounts:
            raise HTTPException(422, f"Figure {k} ({f.label}): {f.account_id} is not an account of {customer_id}. Nothing was saved.")
        sums = fee_sums(data, acc, _iso(f.date_from, "date_from"), _iso(f.date_to, "date_to"), today)
        want = figure_value(sums, f)
        if want is None:
            raise HTTPException(422, f"Figure {k} ({f.label}): the fee sums of {acc} from {sums['date_from']} to {sums['date_to']} give no "
                                     f"{f.measure} for the month or kind named. Nothing was saved.")
        if abs(round(f.value, 2) - want) > 0.004:
            raise HTTPException(422, f"Figure {k} ({f.label}) is {_usd(f.value)}, but the fee sums of {acc} from {sums['date_from']} to "
                                     f"{sums['date_to']} give {_usd(want)} for {f.measure}"
                                     + (f" in {f.month}" if f.month else "") + (f" for {f.kind}" if f.kind else "") + ". Nothing was saved.")
