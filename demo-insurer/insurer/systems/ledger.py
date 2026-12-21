"""General ledger: accounts, journal entries posted from billing and claims, a trial balance, and a reconciliation."""

from __future__ import annotations

from ..company import C

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, make_subapp, not_found, paged, reg

KEY = "ledger"
TITLE = "General ledger"
LINE = ("The accounts, one journal entry for each movement of cash in billing and in claims, the trial balance, and the "
        "reconciliation of the ledger with the systems it is posted from.")

LIMIT = Query(50, ge=1, le=200, description="How many rows to return in one page, from 1 to 200.")
OFFSET = Query(0, ge=0, description="How many rows to skip. Use next_offset of the last answer.")


class Line(ForgivingModel):
    account: str = Field(..., description="The account number, for example 1000.")
    debit: float = Field(0.0, ge=0, description="The amount debited, or 0.")
    credit: float = Field(0.0, ge=0, description="The amount credited, or 0.")


class NewEntry(ForgivingModel):
    text: str = Field(..., min_length=1, description="What the entry is for, in a sentence.")
    source: str | None = Field(None, description="The id of the record the entry is posted from: a billing payment or a claim payment.")
    lines: list[Line] = Field(..., min_length=2, description="The lines. Total debits must equal total credits.")
    posted_by: str = Field(..., min_length=1, description="The person who posts the entry.")


class ReconciliationNote(ForgivingModel):
    finding: str = Field(..., min_length=1, description="What differs, with the ids of the source record and of the journal entries.")
    proposed_entry: str = Field("", description="The correcting entry proposed, in words: which account is debited, which is credited, and the amount.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


def expected(data: dict) -> dict:
    """What the ledger should hold for each source record, from billing and claims as they stand: (kind, signed cash amount)."""
    out = {}
    for p in data["bl_payments"].values():
        out[p["payment_id"]] = {"system": "billing", "status": p["status"], "amount": p["amount"],
                                "net_cash": 0.0 if p["status"] == "returned" else p["amount"]}
    for ledger in data["claim_money"].values():
        for cp in ledger["payments"].values():
            out[cp["payment_id"]] = {"system": "claims", "status": cp["status"], "amount": cp["amount"],
                                     "net_cash": 0.0 if cp["status"] in ("voided", "stopped") else -cp["amount"]}
    return out


def cash_of(entry: dict) -> float:
    return round(sum(line["debit"] - line["credit"] for line in entry["lines"] if line["account"] == "1000"), 2)


def reconcile(data: dict) -> dict:
    want = expected(data)
    by_source, no_source = {}, []
    for e in data["gl_entries"].values():
        (by_source.setdefault(e["source"], []) if e["source"] else no_source).append(e)
    breaks = []
    for source in sorted(set(want) | set(by_source)):
        entries = sorted(by_source.get(source, []), key=lambda e: e["entry_id"])
        ids = [e["entry_id"] for e in entries]
        in_ledger = round(sum(cash_of(e) for e in entries), 2)
        w = want.get(source)
        if w is None:
            breaks.append({"source": source, "kind": "no_such_source_record", "entries": ids, "cash_in_the_ledger": in_ledger,
                           "cash_by_the_source": None, "difference": in_ledger,
                           "sentence": f"The ledger holds entries for {source}, and neither billing nor claims holds that record."})
            continue
        diff = round(in_ledger - w["net_cash"], 2)
        if diff == 0:
            continue
        if not entries:
            kind, said = "not_posted", f"{source} ({w['system']}, {w['status']}) has no journal entry."
        elif w["net_cash"] == 0:
            kind, said = "reversal_not_posted", f"{source} is {w['status']} in {w['system']}, and the ledger has not reversed it."
        elif abs(in_ledger) == 2 * abs(w["net_cash"]):
            kind, said = "posted_twice", f"{source} is posted twice in the ledger."
        else:
            kind, said = "amount_differs", f"The ledger and {w['system']} hold different amounts for {source}."
        breaks.append({"source": source, "kind": kind, "entries": ids, "cash_in_the_ledger": in_ledger,
                       "cash_by_the_source": w["net_cash"], "difference": diff, "sentence": said})
    suspense = [{"entry_id": e["entry_id"], "posted_on": e["posted_on"], "amount": cash_of(e), "text": e["text"]}
                for e in sorted(no_source, key=lambda e: e["entry_id"]) if any(line["account"] == "2900" for line in e["lines"])]
    cash_ledger = round(sum(cash_of(e) for e in data["gl_entries"].values()), 2)
    cash_sources = round(sum(w["net_cash"] for w in want.values()), 2)
    unidentified = round(sum(s["amount"] for s in suspense), 2)
    total_breaks = round(sum(b["difference"] for b in breaks), 2)
    return {"cash_in_the_ledger": cash_ledger, "cash_by_billing_and_claims": cash_sources, "unidentified_receipts_in_suspense": unidentified,
            "difference": round(cash_ledger - cash_sources, 2), "breaks": breaks, "breaks_total": total_breaks, "suspense_items": suspense,
            "explained": round(cash_ledger - cash_sources - total_breaks - unidentified, 2) == 0,
            "working": [f"Cash in the ledger: {C.n(cash_ledger, 2)}", f"Cash by billing and claims: {C.n(cash_sources, 2)}",
                        f"Difference: {C.n(cash_ledger - cash_sources, 2)}",
                        f"Breaks {C.n(total_breaks, 2)} + unidentified receipts {C.n(unidentified, 2)} = {C.n(total_breaks + unidentified, 2)}"]}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description=f"Simulated. The general ledger of {C.name}, for cash: premium payments "
                                  "received and returned, claim payments issued and reversed, and receipts nobody has "
                                  "identified. It is posted from billing and claims, and the system reconciles it with them "
                                  "and does every sum. A note on the reconciliation is a draft; a journal entry is a change "
                                  "for a named person.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today.isoformat()
    names = lambda: {a["account"]: a for a in d()["gl_accounts"].values()}

    def balances() -> list:
        rows = []
        for number, a in sorted(names().items()):
            debit = round(sum(l["debit"] for e in d()["gl_entries"].values() for l in e["lines"] if l["account"] == number), 2)
            credit = round(sum(l["credit"] for e in d()["gl_entries"].values() for l in e["lines"] if l["account"] == number), 2)
            balance = round(debit - credit if a["normal_balance"] == "debit" else credit - debit, 2)
            rows.append({**a, "total_debits": debit, "total_credits": credit, "balance": balance})
        return rows

    @reg(app, "get", "/accounts", "list_ledger_accounts", "List the ledger accounts with their balances",
         "List the accounts of the ledger: the number, the name, the type (asset, liability or expense), the side its balance "
         "normally sits on, the total of debits and of credits posted to it, and the balance, worked out by the system. Use the "
         "account number in list_journal_entries.")
    def list_ledger_accounts():
        rows = balances()
        return {"count": len(rows), "items": rows, "as_at": today()}

    @reg(app, "get", "/trial-balance", "get_trial_balance", "Get the trial balance",
         "Read the trial balance: every account with its debit or credit balance, the two totals and whether they are equal. A "
         "ledger whose entries each balance always gives equal totals; that says the ledger adds up, not that it agrees with "
         "billing and claims. reconcile_ledger_with_sources answers that.")
    def get_trial_balance():
        rows = [{"account": r["account"], "name": r["name"],
                 "debit_balance": r["balance"] if r["normal_balance"] == "debit" else 0.0,
                 "credit_balance": r["balance"] if r["normal_balance"] == "credit" else 0.0} for r in balances()]
        debits, credits = round(sum(r["debit_balance"] for r in rows), 2), round(sum(r["credit_balance"] for r in rows), 2)
        return {"items": rows, "total_debit_balances": debits, "total_credit_balances": credits, "in_balance": debits == credits, "as_at": today()}

    @reg(app, "get", "/entries", "list_journal_entries", "List the journal entries",
         "List the journal entries, oldest first: the entry id, the date posted, the text, the id of the source record (a billing "
         "payment or a claim payment, or none), the kind and the lines. Filter by account number or by source. The list is "
         "paged: the answer gives count, total, limit, offset and next_offset, which is empty on the last page. There are more "
         "entries than one page holds.")
    def list_journal_entries(account: str | None = Query(None, description="Only entries with a line on this account number, for example 2900."),
                             source: str | None = Query(None, description="Only entries posted from this record, for example PAY-9105-02."),
                             limit: int = LIMIT, offset: int = OFFSET):
        rows = [e for e in sorted(d()["gl_entries"].values(), key=lambda e: e["entry_id"])
                if (account is None or any(l["account"] == account for l in e["lines"])) and (source is None or e["source"] == source)]
        return paged(rows, limit, offset)

    @reg(app, "get", "/entries/{entry_id}", "get_journal_entry", "Get one journal entry",
         "Read one journal entry: the date posted, the text, the source record, the kind, who posted it, and each line with its "
         "account, debit and credit.")
    def get_journal_entry(entry_id: str = Path(..., description="Entry id, for example GL-30001.")):
        e = d()["gl_entries"].get(entry_id)
        if not e:
            raise not_found("journal entry", entry_id, "Use list_journal_entries to find ids.")
        return e

    @reg(app, "get", "/reconciliation", "reconcile_ledger_with_sources", "Reconcile the cash in the ledger with billing and claims",
         "Set the ledger beside billing and claims as they stand now, source record by source record. For every billing payment "
         "and every claim payment the system works out the cash the ledger should hold (a returned premium payment and a voided "
         "or stopped claim payment come to nothing) and the cash it does hold, and lists each break with its kind: posted_twice, "
         "reversal_not_posted, not_posted, amount_differs or no_such_source_record, the journal entries involved, the difference "
         "and a sentence. It also lists receipts held in suspense with no source, and gives the totals with the working, and "
         "whether the breaks and the suspense items explain the whole difference. Use these figures and add up nothing yourself. "
         "It saves nothing and posts nothing: a person posts a correcting entry.")
    def reconcile_ledger_with_sources():
        return {**reconcile(d()), "as_at": today(), "saved": False}

    @reg(app, "get", "/reconciliation/notes", "list_reconciliation_notes", "List the reconciliation notes saved",
         "Read every note saved on the reconciliation, each with its version number, who wrote it and when. A note is somebody's "
         "draft and posts nothing.")
    def list_reconciliation_notes():
        drafts = d()["gl_reconciliations"]["REC-3900"]["note_drafts"]
        return {"count": len(drafts), "items": drafts}

    @reg(app, "post", "/reconciliation/notes", "save_reconciliation_note", "Save a note on the reconciliation (draft)",
         "Save a note on one break or suspense item of the reconciliation: the finding and the correcting entry proposed, in "
         "words. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It posts nothing "
         "to the ledger.")
    def save_reconciliation_note(body: ReconciliationNote):
        with st.lock:
            v = st.add_draft(d()["gl_reconciliations"]["REC-3900"], "note_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/entries", "post_journal_entry", "Post a journal entry (change)",
         "Post one journal entry. This is a change and needs the name of the person who posts it. Refused with 409, with the "
         "figures, when total debits do not equal total credits, when a line names an account the ledger does not have, or when "
         "a line has both a debit and a credit or neither. The entry is posted on the insurer date. Posting does not check the "
         "entry against billing or claims: reconcile_ledger_with_sources shows afterwards whether a break is gone.")
    def post_journal_entry(body: NewEntry):
        known = names()
        for line in body.lines:
            if line.account not in known:
                raise conflict(f"The ledger has no account {line.account}. The accounts are: {', '.join(sorted(known))}. Nothing was posted.")
            if (line.debit > 0) == (line.credit > 0):
                raise conflict(f"The line on account {line.account} must have a debit or a credit, and not both. Nothing was posted.")
        debits, credits = round(sum(l.debit for l in body.lines), 2), round(sum(l.credit for l in body.lines), 2)
        if debits != credits:
            raise conflict(f"The entry does not balance: debits {C.n(debits, 2)}, credits {C.n(credits, 2)}. Nothing was posted.")
        with st.lock:
            entry_id = st.next_free("journal", 30501, d()["gl_entries"], lambda k: f"GL-{k}")
            entry = {"entry_id": entry_id, "posted_on": today(), "text": body.text, "source": body.source, "kind": "manual",
                     "lines": [l.model_dump() for l in body.lines], "posted_by": {"name": body.posted_by}, "currency": C.currency}
            d()["gl_entries"][entry_id] = entry
            st.save()
        return {"applied": True, "kind": "change", "entry": entry}

    return app
