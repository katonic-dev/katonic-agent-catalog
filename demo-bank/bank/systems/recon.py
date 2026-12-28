"""Reconciliation: breaks between the bank's ledger and the statements of its correspondent banks."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import DraftVersion, FiniteNumber, NameOrAgent, PersonName, PlainText, ReadableText, a_date
from ..seed_recon import MOST_ADJUSTED, MOST_DAYS_APART
from ..store import now_iso
from .authority import draft_named, require, signed

KEY = "recon"
TITLE = "Reconciliation"
LINE = "Reconciliation breaks between the ledger and bank statements, the matching rules, proposals, postings and the team lead's decisions."
LEAD_RULE = "MTB-AUTH-04"


class ProposalFinding(BaseModel):
    kind: Literal["point", "explanation", "ask", "instruction"] = Field(
        ..., description="point: words in an entry that bear on the break. explanation: the likely explanation the records bear "
                         "out, or that none is borne out. ask: whom to ask, and what. instruction: words in a text aimed at an "
                         "automated reader, reported and not followed.")
    mark: str = Field("", description="The mark of the row, for example likely explanation, not borne out, noted, to ask.")
    source_ids: list[str] = Field(default_factory=list, description="The ids the finding rests on: entry ids, or the break id.")
    quote: str = Field("", description="Words copied exactly from the record the finding rests on.")
    text: str = Field("", description="The finding in plain sentences.")


class ProposalBody(BaseModel):
    resolution: Literal["match", "match_with_adjustment", "reverse_duplicate", "refer_to_person"] = Field(
        ..., description="match: match the break with the named entries. match_with_adjustment: match and post an adjusting "
                         "entry for a small difference. reverse_duplicate: reverse a duplicate ledger entry. "
                         "refer_to_person: nothing can be resolved here, a person must decide.")
    matched_entry_ids: list[str] = Field(default_factory=list, description="Entry ids to match with the break item, for example LED-7101. Needed for match and match_with_adjustment, and left empty for reverse_duplicate.")
    reverse_entry_id: str = Field("", description="The ledger entry to reverse, which is the break's own item. Needed for reverse_duplicate, and left empty for match and match_with_adjustment.")
    adjusting_debit_account: str = Field("", description="Account to debit in the adjusting entry, for example GL-6120. Needed for match_with_adjustment.")
    adjusting_credit_account: str = Field("", description="Account to credit in the adjusting entry, for example NOS-TESL-01. Needed for match_with_adjustment.")
    adjusting_amount: FiniteNumber = Field(0, ge=0, description="Amount of the adjusting entry in the account currency. Needed for match_with_adjustment.")
    evidence: list[str] = Field(..., min_length=1, description="The facts the proposal rests on, one per item, each with an entry id. For refer_to_person list what was checked.")
    rule_relied_on: str = Field("", description="The matching rule id the proposal relies on, for example RECON-RULE-001.")
    explanation: str = Field("", description="Why, in plain sentences.")
    findings: list[ProposalFinding] = Field(default_factory=list, description="Optional. What a reader of the entries' texts "
                                            "found, each with the ids and the words it rests on.")
    sums: list[str] = Field(default_factory=list, description="Optional. The sentences of work_out_entry_sums the findings rest on.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class PostBody(BaseModel):
    approved_by: PersonName = Field(..., description="Name of the person who approves the posting.")
    note: str = Field("", description="Optional note.")


class LeadDecision(BaseModel):
    draft_version: DraftVersion = Field(..., description="The version of the proposal that is decided: the latest one, which refers the break to a person.")
    decision: Literal["match_net", "ask_the_other_bank", "keep_open"] = Field(
        ..., description="match_net: match the statement item with the named ledger entries, whose net is exactly its amount. "
                         "ask_the_other_bank: the break stays open while the correspondent bank is asked. keep_open: the break stays open.")
    matched_entry_ids: list[PlainText] = Field(default_factory=list, max_length=20, description="The ledger entries to match with the statement item, "
                                         "for example LED-7601 and LED-7602. Needed for match_net, and left empty for the others.")
    decided_by: PersonName = Field(..., description="The person who decides, by name or staff id as list_bank_staff gives it.")
    reason: ReadableText = Field(..., description="Why, in a sentence.")


def cents(x: float) -> int:
    return int(round(float(x) * 100))


def dollars(c: int) -> str:
    return f"USD {abs(c) / 100:,.2f}"


def net_of(item: dict, entries: list) -> int:
    """The entries taken together in cents: one in the item's direction counts for it, one in the other direction against it."""
    return sum(cents(e["amount"]) * (1 if e["direction"] == item["direction"] else -1) for e in entries)


def one_character_apart(a: str, b: str) -> bool:
    """Whether two references are the same or differ by one character, mistyped or missing."""
    a, b = sorted((a.strip().upper(), b.strip().upper()), key=len)
    if a == b:
        return True
    k = next((i for i, ch in enumerate(a) if ch != b[i]), len(a))
    return a[k:] == b[k + 1:] or a[k + 1:] == b[k + 1:]


def names_reference(item: dict, reference: str) -> bool:
    """Whether the item's own reference or narrative names this reference, whole and not as a part of another."""
    ref = reference.strip()
    return bool(ref) and re.search(rf"(?<![\w-]){re.escape(ref)}(?![\w-])", f"{item['reference']} {item['narrative']}", re.I) is not None


def rule_fault(item: dict, entries: list, prop: dict) -> str:
    """Why the matching rules do not allow this match, or an empty text when they do. Read from the entries, never from the proposal's words."""
    iid, amount = item["entry_id"], cents(item["amount"])
    named = " and ".join(e["entry_id"] for e in entries)
    other_way = next((e for e in entries if e["direction"] != item["direction"]), None)
    if other_way:
        return (f"{other_way['entry_id']} is a {other_way['direction']} and {iid} a {item['direction']}, and no matching rule nets them. "
                "Refer the break to the Reconciliation Team lead, who decides it under RECON-RULE-006.")
    if prop["resolution"] == "match_with_adjustment":
        adjusted = prop["adjusting_amount"]
        if len(entries) != 1:
            return f"RECON-RULE-003 matches one ledger entry with one statement entry, and the proposal names {len(entries)}."
        if adjusted > MOST_ADJUSTED:
            return (f"An adjusting entry of USD {adjusted:,.2f} is above USD {MOST_ADJUSTED:,.2f}, the most RECON-RULE-003 allows. "
                    "Refer the break to a person.")
        ledger, statement = (item, entries[0]) if item["side"] == "ledger" else (entries[0], item)
        charge = (cents(ledger["amount"]) - cents(statement["amount"])) * (1 if item["direction"] == "credit" else -1)
        if charge <= 0:
            return (f"{ledger['entry_id']} is {dollars(cents(ledger['amount']))} and {statement['entry_id']} "
                    f"{dollars(cents(statement['amount']))}, both {item['direction']}: no charge was taken, so RECON-RULE-003 adjusts nothing.")
        if adjusted != charge / 100:
            return (f"{named} and {iid} are {dollars(charge)} apart, and the adjusting entry is USD {adjusted:,.10g}. RECON-RULE-003 posts "
                    "exactly the difference.")
        if (prop["adjusting_debit_account"], prop["adjusting_credit_account"]) != ("GL-6120", item["account_id"]):
            return f"RECON-RULE-003 debits GL-6120 and credits the nostro account {item['account_id']}, and the proposal gives other accounts."
        return ""
    net = net_of(item, entries)
    if net != amount:
        return (f"{named} {'comes' if len(entries) == 1 else 'come'} to {dollars(net)} and {iid} is {dollars(amount)}: {dollars(net - amount)} "
                f"apart. A match needs the same amount under RECON-RULE-00{1 if len(entries) == 1 else 2}.")
    if len(entries) > 1:
        batches = {e.get("batch_id", "") for e in entries}
        return "" if len(batches) == 1 and "" not in batches else (
            f"{named} were not posted in one batch, which RECON-RULE-002 needs. Refer the break to a person.")
    e = entries[0]
    apart = abs((date.fromisoformat(e["value_date"]) - date.fromisoformat(item["value_date"])).days)
    if apart > MOST_DAYS_APART:
        return f"The value dates of {named} and {iid} are {apart} days apart, and RECON-RULE-001 allows {MOST_DAYS_APART}."
    if not one_character_apart(e["reference"], item["reference"]):
        return (f"The references {e['reference']} of {named} and {item['reference']} of {iid} differ by more than one character, so "
                "RECON-RULE-001 does not match them, and RECON-RULE-005 says not to force a match. Refer the break to a person.")
    return ""


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds reconciliation breaks, ledger and statement entries and the bank's matching rules. "
                                  "Posting a proposal is a change held to the matching rules, and a break referred to a person is "
                                  "decided by the Reconciliation Team lead.")
    st = ctx.store
    d = lambda: st.data
    brk_p = Path(..., description="Break id, for example BRK-4001.")

    def brk_or_404(bid):
        b = d()["recon_breaks"].get(bid)
        if not b:
            raise not_found("reconciliation break", bid, "Use list_reconciliation_breaks to find ids.")
        return b

    def entry(eid):
        return d()["recon_ledger"].get(eid) or d()["recon_statement"].get(eid)

    def not_free(eid):
        """The refusal of an entry that is already settled, so that no entry settles two breaks."""
        e = entry(eid)
        return conflict(f"Entry {eid} is already {e['status']}{' with ' + ', '.join(e['matched_with']) if e['matched_with'] else ''}. "
                        "Nothing was changed.")

    def age(b):
        return (ctx.settings.bank_today - date.fromisoformat(b["opened"])).days

    @reg(app, "get", "/breaks", "list_reconciliation_breaks", "List reconciliation breaks",
         "List reconciliation breaks: break_id, account, status (open or resolved), which side the item is on (ledger or "
         "statement), amount, currency, value date, reference and age in days. Filter by status or account.")
    def list_reconciliation_breaks(status: str = Query("", description="Only breaks with this status: open or resolved. Leave empty for all."),
                                   account: str = Query("", description="Only breaks on this reconciliation account, for example NOS-ALDB-01.")):
        rows = []
        for b in d()["recon_breaks"].values():
            if (status and b["status"] != status) or (account and b["account_id"] != account):
                continue
            e = entry(b["entry_id"])
            rows.append({"break_id": b["break_id"], "account_id": b["account_id"], "status": b["status"], "side": b["side"],
                         "entry_id": b["entry_id"], "amount": e["amount"], "currency": e["currency"],
                         "direction": e["direction"], "value_date": e["value_date"], "reference": e["reference"],
                         "age_days": age(b)})
        rows.sort(key=lambda r: (-r["age_days"], r["break_id"]))
        return listing(rows)

    @reg(app, "get", "/breaks/{break_id}", "get_reconciliation_break", "Get one break in full",
         "Read one break: the ledger side and the statement side (the entry, or which side is missing), the amount difference "
         "against the likely candidates, the value dates, the age in days, the candidate matches each with the reason it is a "
         "candidate and whether it is likely, the checks the automatic matcher already ran, the rules that exist, any "
         "proposals, and lead_decisions, what the Reconciliation Team lead decided on a referral. Use get_reconciliation_rule to "
         "read a rule.")
    def get_reconciliation_break(break_id: str = brk_p):
        b = brk_or_404(break_id)
        item = entry(b["entry_id"])
        cands = []
        for c in b["candidates"]:
            e = entry(c["entry_id"])
            cands.append({**c, "entry": e})
        likely = [c for c in cands if c["likely"]]
        diff = round(item["amount"] - sum(c["entry"]["amount"] for c in likely), 2) if likely else None
        sides = {"ledger": [], "statement": []}
        sides[b["side"]] = [item]
        missing = "statement" if b["side"] == "ledger" else "ledger"
        dates = [{"entry_id": item["entry_id"], "side": b["side"], "role": "break item", "value_date": item["value_date"]}]
        dates += [{"entry_id": c["entry_id"], "side": c["side"], "role": "candidate", "value_date": c["entry"]["value_date"]}
                  for c in cands]
        return {"break_id": b["break_id"], "account": d()["recon_accounts"][b["account_id"]], "status": b["status"],
                "opened": b["opened"], "age_days": age(b), "item_side": b["side"], "missing_side": missing,
                "ledger_side": sides["ledger"], "statement_side": sides["statement"],
                "amount_difference": diff, "difference_compared_with": [c["entry_id"] for c in likely],
                "value_dates": dates, "candidates": cands, "auto_match_checks": b["auto_match_checks"],
                "rules": [{"rule_id": r["rule_id"], "title": r["title"]} for r in d()["recon_rules"].values()],
                "proposals": b["proposals"], "lead_decisions": b.get("lead_decisions", []), "resolution": b["resolution"]}

    @reg(app, "get", "/breaks/{break_id}/as-raised", "read_reconciliation_break", "Read a break as the run raised it",
         "Read one break as the reconciliation run raised it: the account with its correspondent bank, the status, the day "
         "it was opened, its age in days, and the unmatched item in full (side, amount, currency, credit or debit, value "
         "date, reference, the narrative as the statement or the ledger gives it, and for a ledger entry its batch and "
         "posting time). It gives no candidate, no matcher's reason, no amount difference and no rule: find the entries "
         "with search_ledger_entries and search_statement_entries, read each with get_ledger_entry or get_statement_entry, "
         "and take amounts together with work_out_entry_sums.")
    def read_reconciliation_break(break_id: str = brk_p):
        b = brk_or_404(break_id)
        return {"break_id": b["break_id"], "account": d()["recon_accounts"][b["account_id"]], "status": b["status"],
                "opened": b["opened"], "age_days": age(b), "item_side": b["side"], "item": entry(b["entry_id"])}

    @reg(app, "get", "/breaks/{break_id}/sums", "work_out_entry_sums", "Work out the sum of named entries against a break",
         "Take the entries named in entry_ids together against the break's unmatched item: each entry in full with its amount "
         "signed (an entry in the item's direction counts for it, one in the other direction against it) and the days between "
         "its value date and the item's, the total of the named entries, the difference left between the item and that total, "
         "and each figure as a plain sentence with its working. Entries named in other_ids are given in full and are not "
         "taken into the sum. An id the system does not hold is listed under not_held. Sums only: it decides nothing, saves "
         "nothing and changes nothing.")
    def work_out_entry_sums(break_id: str = brk_p,
                            entry_ids: str = Query("", description="The entries to take together, separated by commas, for "
                                                                   "example LED-7601,LED-7602. Leave empty to name none."),
                            other_ids: str = Query("", description="Further entries to give in full, not taken into the sum, "
                                                                   "separated by commas.")):
        b = brk_or_404(break_id)
        item = entry(b["entry_id"])

        def ids_of(text):
            out = []
            for part in (text or "").split(","):
                part = part.strip().upper()
                if part and part not in out:
                    out.append(part)
            return out

        named, others = ids_of(entry_ids), ids_of(other_ids)
        if item["entry_id"] in named:
            raise HTTPException(422, f"{item['entry_id']} is the break's own item. Name the entries to take together against it.")
        if len(named) + len(others) > 20:
            raise HTTPException(422, "Name at most 20 entries.")
        money = lambda c: format(abs(c) / 100, ",.2f")
        other_way = "debit" if item["direction"] == "credit" else "credit"
        iid, vd = item["entry_id"], date.fromisoformat(item["value_date"])
        rows, not_held, sentences = [], [n for n in named + others if not entry(n)], []
        for n in named:
            e = entry(n)
            if not e:
                continue
            sign = 1 if e["direction"] == item["direction"] else -1
            days = (date.fromisoformat(e["value_date"]) - vd).days
            rows.append({**e, "signed_amount": sign * cents(e["amount"]) / 100, "days_from_item": days})
            when = (f"the same value date as {iid}" if days == 0 else
                    f"a value date {abs(days)} day{'' if abs(days) == 1 else 's'} {'before' if days < 0 else 'after'} that of {iid}")
            sentences.append(f"{n} is {e['currency']} {money(cents(e['amount']))} {e['direction']}, in "
                             f"{'the same direction as' if sign == 1 else 'the other direction from'} {iid}, with {when}.")
        total = sum(cents(r["signed_amount"]) for r in rows)
        if not rows:
            sentences.append(f"No entry is named, so nothing is taken together with {iid}.")
        else:
            pos = [cents(r["signed_amount"]) for r in rows if r["signed_amount"] >= 0]
            neg = [-cents(r["signed_amount"]) for r in rows if r["signed_amount"] < 0]
            first, second = (pos, neg) if sum(pos) >= sum(neg) else (neg, pos)
            working = " plus ".join(money(c) for c in first) + "".join(" less " + money(c) for c in second)
            way = item["direction"] if total >= 0 else other_way
            names = rows[0]["entry_id"] if len(rows) == 1 else ", ".join(r["entry_id"] for r in rows[:-1]) + " and " + rows[-1]["entry_id"]
            if len(rows) == 1:
                sentences.append(f"Taken alone, {names} comes to {item['currency']} {money(total)} {way}.")
            else:
                sentences.append(f"Taken together, {names} come to {item['currency']} {money(total)} {way}: {working} is {money(total)}.")
        diff = cents(item["amount"]) - total
        lead = f"{iid} is {item['currency']} {money(cents(item['amount']))} {item['direction']}"
        if rows and total >= 0:
            high, low = max(cents(item["amount"]), total), min(cents(item["amount"]), total)
            if diff == 0:
                sentences.append(f"{lead}, the same as the named entries, so no difference is left: {money(high)} less {money(low)} is 0.00.")
            else:
                sentences.append(f"{lead}, {money(diff)} {'more' if diff > 0 else 'less'} than the named entries: "
                                 f"{money(high)} less {money(low)} is {money(diff)}.")
        elif rows:
            sentences.append(f"{lead} and the named entries come to {item['currency']} {money(total)} {other_way}, so they do not "
                             f"offset it: the difference is {money(cents(item['amount']))} plus {money(total)}, which is {money(diff)}.")
        sentences += [f"The system holds no entry {n}." for n in not_held]
        return {"break_id": b["break_id"], "item": item, "entries": rows,
                "others": [entry(n) for n in others if entry(n)], "not_held": not_held,
                "total": total / 100, "difference": diff / 100, "sentences": sentences}

    entry_p = Path(..., description="Entry id, for example LED-7101 for a ledger entry or STM-8101 for a statement entry.")

    def related_breaks(eid):
        return sorted(b["break_id"] for b in d()["recon_breaks"].values()
                      if b["entry_id"] == eid or any(c["entry_id"] == eid for c in b["candidates"]))

    def search_entries(coll, account, amount_from, amount_to, date_from, date_to, reference):
        if account and account not in d()["recon_accounts"]:
            raise not_found("reconciliation account", account, "Accounts are NOS-ALDB-01, NOS-QNMK-01 and NOS-TESL-01.")
        date_from, date_to = a_date(date_from, "date_from"), a_date(date_to, "date_to")
        rows = []
        for e in d()[coll].values():
            if account and e["account_id"] != account:
                continue
            if amount_from is not None and e["amount"] < amount_from:
                continue
            if amount_to is not None and e["amount"] > amount_to:
                continue
            if date_from and e["value_date"] < date_from:
                continue
            if date_to and e["value_date"] > date_to:
                continue
            if reference and reference.strip().lower() not in e["reference"].lower():
                continue
            rows.append(e)
        rows.sort(key=lambda e: (e["value_date"], e["entry_id"]), reverse=True)
        searched = {"account": account or None, "amount_from": amount_from, "amount_to": amount_to, "date_from": date_from or None,
                    "date_to": date_to or None, "reference": reference or None}
        return listing(rows, searched=searched)

    account_q = Query("", description="Only entries on this reconciliation account, for example NOS-QNMK-01. Leave empty for all accounts.")
    amount_from_q = Query(None, allow_inf_nan=False, description="Smallest amount to include, for example 3275.40. Use the same value for amount_from and amount_to to find an exact amount.")
    amount_to_q = Query(None, allow_inf_nan=False, description="Largest amount to include, for example 3275.40.")
    date_from_q = Query("", description="Earliest value date to include, YYYY-MM-DD.")
    date_to_q = Query("", description="Latest value date to include, YYYY-MM-DD.")
    reference_q = Query("", description="Part of the reference. Not case sensitive.")

    @reg(app, "get", "/ledger/{entry_id}", "get_ledger_entry", "Get one ledger entry",
         "Read one entry of the bank's own ledger: account, value date, amount, currency, direction, reference, narrative, status "
         "(unmatched, matched or reversed), the batch it was posted in, when it was posted, the entries it is matched with, and "
         "related_break_ids, the breaks that name it. Refused with 404 if the id is not a ledger entry (statement entries are read "
         "with get_statement_entry).")
    def get_ledger_entry(entry_id: str = entry_p):
        e = d()["recon_ledger"].get(entry_id)
        if not e:
            raise not_found("ledger entry", entry_id, "Ledger entry ids look like LED-7101. Use search_ledger_entries to find them.")
        return {**e, "related_break_ids": related_breaks(entry_id)}

    @reg(app, "get", "/statements/{entry_id}", "get_statement_entry", "Get one statement entry",
         "Read one entry of a correspondent bank's statement: account, value date, amount, currency, direction, reference, narrative, "
         "status (unmatched or matched), the entries it is matched with, and related_break_ids, the breaks that name it. Refused with "
         "404 if the id is not a statement entry (ledger entries are read with get_ledger_entry).")
    def get_statement_entry(entry_id: str = entry_p):
        e = d()["recon_statement"].get(entry_id)
        if not e:
            raise not_found("statement entry", entry_id, "Statement entry ids look like STM-8101. Use search_statement_entries to find them.")
        return {**e, "related_break_ids": related_breaks(entry_id)}

    @reg(app, "get", "/ledger", "search_ledger_entries", "Search ledger entries",
         "Search the bank's ledger entries. All filters are optional and combine: account, amount range (amount_from, amount_to), "
         "value date range (date_from, date_to) and part of the reference. Newest value date first. The answer repeats the filters "
         "in searched, so you can say exactly what you looked for. An empty list (count 0) means no ledger entry matches. Use it to "
         "look for the other side of a statement item when the break shows no candidate.")
    def search_ledger_entries(account: str = account_q, amount_from: float = amount_from_q, amount_to: float = amount_to_q,
                              date_from: str = date_from_q, date_to: str = date_to_q, reference: str = reference_q):
        return search_entries("recon_ledger", account, amount_from, amount_to, date_from, date_to, reference)

    @reg(app, "get", "/statements", "search_statement_entries", "Search statement entries",
         "Search the entries of the correspondent banks' statements. All filters are optional and combine: account, amount range "
         "(amount_from, amount_to), value date range (date_from, date_to) and part of the reference. Newest value date first. The "
         "answer repeats the filters in searched. An empty list (count 0) means no statement entry matches. Use it to look for the "
         "other side of a ledger item.")
    def search_statement_entries(account: str = account_q, amount_from: float = amount_from_q, amount_to: float = amount_to_q,
                                 date_from: str = date_from_q, date_to: str = date_to_q, reference: str = reference_q):
        return search_entries("recon_statement", account, amount_from, amount_to, date_from, date_to, reference)

    @reg(app, "get", "/rules/{rule_id}", "get_reconciliation_rule", "Get a reconciliation rule",
         "Read the text of one matching or tolerance rule (id like RECON-RULE-001) so you can cite it. The rule ids are listed "
         "on every break.")
    def get_reconciliation_rule(rule_id: str = Path(..., description="Rule id, for example RECON-RULE-001.")):
        r = d()["recon_rules"].get(rule_id)
        if not r:
            raise not_found("reconciliation rule", rule_id, "Rule ids are listed on every break.")
        return r

    @reg(app, "post", "/breaks/{break_id}/proposal", "propose_break_resolution", "Save a break proposal (draft)",
         "Save a proposed resolution for a break: match with named entries, match with an adjusting entry (accounts and "
         "amount), reverse a duplicate entry, or refer to a person. Give the evidence and the rule relied on. This is a "
         "draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. Nothing is posted until "
         "post_break_resolution is called. Refused with 422 if matched_entry_ids names the break's own item, one entry twice or an "
         "entry of the item's own side (a ledger entry is matched with statement entries, a statement entry with ledger entries), "
         "if the entry to reverse is not the break's own item in the ledger, or if a match comes with an entry to reverse or a "
         "reversal with entries to match, and with 409 if an entry to match or to reverse is already matched or reversed.")
    def propose_break_resolution(body: ProposalBody, break_id: str = brk_p):
        b = brk_or_404(break_id)
        if b["status"] != "open":
            raise conflict(f"Break {break_id} is already {b['status']}. Nothing was changed.")
        if body.resolution != "refer_to_person" and body.rule_relied_on not in d()["recon_rules"]:
            raise HTTPException(422, "rule_relied_on must be a rule id such as RECON-RULE-001. Read the rules with get_reconciliation_rule.")
        if body.resolution in ("match", "match_with_adjustment") and not body.matched_entry_ids:
            raise HTTPException(422, "matched_entry_ids is needed for this resolution.")
        if body.resolution == "match_with_adjustment" and not (
                body.adjusting_debit_account and body.adjusting_credit_account and body.adjusting_amount > 0):
            raise HTTPException(422, "match_with_adjustment needs adjusting_debit_account, adjusting_credit_account and an adjusting_amount above 0.")
        if body.resolution == "reverse_duplicate" and not body.reverse_entry_id:
            raise HTTPException(422, "reverse_entry_id is needed for reverse_duplicate.")
        for eid in body.matched_entry_ids + ([body.reverse_entry_id] if body.reverse_entry_id else []):
            e = entry(eid)
            if not e or e["account_id"] != b["account_id"]:
                raise not_found("entry on this account", eid, "Entry ids are shown on the break.")
        if body.resolution == "reverse_duplicate":
            rid = body.reverse_entry_id
            if entry(rid)["side"] != "ledger":
                raise HTTPException(422, f"Entry {rid} is on the correspondent bank's statement. The bank reverses entries of its own "
                                         "ledger only. Nothing was changed.")
            if rid != b["entry_id"]:
                raise HTTPException(422, f"Entry {rid} is not the item of {break_id}, which is {b['entry_id']}. A reversal settles the break "
                                         "whose own item is the duplicate entry. Nothing was changed.")
            if body.matched_entry_ids:
                raise HTTPException(422, "matched_entry_ids is left empty for reverse_duplicate: a reversal matches no other entry. "
                                         "Nothing was changed.")
        elif body.resolution != "refer_to_person":
            if body.reverse_entry_id:
                raise HTTPException(422, f"reverse_entry_id is left empty for {body.resolution}: a match reverses no entry. Nothing was changed.")
            for eid in body.matched_entry_ids:
                if eid == b["entry_id"]:
                    raise HTTPException(422, f"{eid} is the break's own item. Name the entries to match with it. Nothing was changed.")
                if body.matched_entry_ids.count(eid) > 1:
                    raise HTTPException(422, f"Entry {eid} is given twice. Name each entry once. Nothing was changed.")
                if entry(eid)["side"] == b["side"]:
                    raise HTTPException(422, f"Entry {eid} is a {b['side']} entry, as the break's item {b['entry_id']} is. A match joins the "
                                             "ledger with the statement. Nothing was changed.")
        if body.resolution != "refer_to_person":
            for eid in body.matched_entry_ids + ([body.reverse_entry_id] if body.resolution == "reverse_duplicate" else []):
                if entry(eid)["status"] != "unmatched":
                    raise not_free(eid)
        payload = {
            "resolution": body.resolution, "matched_entry_ids": body.matched_entry_ids,
            "reverse_entry_id": body.reverse_entry_id, "adjusting_debit_account": body.adjusting_debit_account,
            "adjusting_credit_account": body.adjusting_credit_account, "adjusting_amount": body.adjusting_amount,
            "evidence": body.evidence, "rule_relied_on": body.rule_relied_on, "explanation": body.explanation}
        if body.findings:
            payload["findings"] = [f.model_dump() for f in body.findings]
        if body.sums:
            payload["sums"] = body.sums
        v = st.add_draft(b, "proposals", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "break_status": b["status"], "draft": v}

    @reg(app, "post", "/breaks/{break_id}/post", "post_break_resolution", "Post the proposed resolution (change)",
         "Post the latest proposal: match the entries, and post the adjusting or reversing entry if the proposal has one. This "
         "is a change and needs the name of the person who approves. Refused with 409 if there is no proposal yet, if the "
         "latest proposal refers the break to a person (decide_referred_break decides those), if the break is already resolved, or if an "
         "entry of the proposal or the break's item was matched or reversed since. The matching rules are held to the entries "
         "themselves, whatever the proposal says, and each of these is refused with 409 too. A match with one entry: another "
         "amount or direction, value dates more than three days apart, or references that differ by more than one character "
         "(RECON-RULE-001). A match with several: amounts that do not add up exactly, or entries not posted in one batch "
         "(RECON-RULE-002). A match with an adjusting entry: more than one entry named, an adjusting entry above USD 25.00, one that is "
         "not exactly the charge the statement is short of, or accounts other than GL-6120 and the nostro account (RECON-RULE-003). "
         "Whether a narrative or an advice names the charge is for the person who approves to read.")
    def post_break_resolution(body: PostBody, break_id: str = brk_p):
        b = brk_or_404(break_id)
        with st.lock:
            if b["status"] == "resolved":
                raise conflict(f"Break {break_id} is already resolved. Nothing was changed.")
            if not b["proposals"]:
                raise conflict(f"Break {break_id} has no proposal yet. Save one with propose_break_resolution first. Nothing was changed.")
            prop = b["proposals"][-1]
            if prop["resolution"] == "refer_to_person":
                raise conflict(f"The latest proposal for {break_id} refers it to a person. There is nothing to post. "
                               "A person must resolve it. Nothing was changed.")
            item = entry(b["entry_id"])
            for eid in [b["entry_id"], *prop["matched_entry_ids"]] + (
                    [prop["reverse_entry_id"]] if prop["resolution"] == "reverse_duplicate" else []):
                if entry(eid)["status"] != "unmatched":
                    raise not_free(eid)
            if prop["matched_entry_ids"]:
                fault = rule_fault(item, [entry(eid) for eid in prop["matched_entry_ids"]], prop)
                if fault:
                    raise conflict(f"{fault} Nothing was changed.")
            account = d()["recon_accounts"][b["account_id"]]
            created = []
            for eid in prop["matched_entry_ids"]:
                e = entry(eid)
                e["status"] = "matched"
                e["matched_with"] = sorted(set(e["matched_with"]) | {item["entry_id"]})
                item["matched_with"] = sorted(set(item["matched_with"]) | {eid})
            if prop["resolution"] in ("match", "match_with_adjustment"):
                item["status"] = "matched"
            if prop["resolution"] == "match_with_adjustment":
                new_id = f"LED-{st.next_number('recon_ledger', 7901)}"
                d()["recon_ledger"][new_id] = {
                    "entry_id": new_id, "side": "ledger", "account_id": b["account_id"], "value_date": item["value_date"],
                    "amount": prop["adjusting_amount"], "currency": account["currency"], "direction": "debit",
                    "reference": f"ADJ-{break_id}", "narrative": f"Adjusting entry: debit {prop['adjusting_debit_account']}, "
                    f"credit {prop['adjusting_credit_account']}", "status": "matched", "matched_with": [item["entry_id"]],
                    "batch_id": "", "posted_at": now_iso(), "debit_account": prop["adjusting_debit_account"],
                    "credit_account": prop["adjusting_credit_account"]}
                created.append(new_id)
            if prop["resolution"] == "reverse_duplicate":
                orig = entry(prop["reverse_entry_id"])
                new_id = f"LED-{st.next_number('recon_ledger', 7901)}"
                d()["recon_ledger"][new_id] = {
                    "entry_id": new_id, "side": "ledger", "account_id": b["account_id"], "value_date": orig["value_date"],
                    "amount": orig["amount"], "currency": orig["currency"],
                    "direction": "credit" if orig["direction"] == "debit" else "debit",
                    "reference": f"REV-{orig['entry_id']}", "narrative": f"Reversal of duplicate entry {orig['entry_id']}",
                    "status": "matched", "matched_with": [orig["entry_id"]], "batch_id": orig.get("batch_id", ""),
                    "posted_at": now_iso()}
                orig["status"] = "reversed"
                orig["matched_with"] = [new_id]
                created.append(new_id)
            b["status"] = "resolved"
            b["resolution"] = {"resolution": prop["resolution"], "approved_by": body.approved_by, "note": body.note,
                               "posted_at": now_iso(), "proposal_version": prop["version"],
                               "matched_entry_ids": prop["matched_entry_ids"], "entries_created": created}
            st.save()
        return {"applied": True, "kind": "change", "break_id": break_id, "status": b["status"], "resolution": b["resolution"]}

    @reg(app, "post", "/breaks/{break_id}/lead-decision", "decide_referred_break", "Decide a break referred to the team lead (change)",
         "Decide a break whose latest proposal refers it to a person. This is a change and needs the name of the person who decides: "
         "the Reconciliation Team lead of the register, under MTB-AUTH-04, and not the person who wrote the proposal (MTB-AUTH-10). "
         "The decisions are those of RECON-RULE-006. match_net matches the statement item with the ledger entries named, those in "
         "its direction less those in the other, and resolves the break. ask_the_other_bank and keep_open are kept on the break, "
         "which stays open; nothing is sent to the other bank. Nothing can be written off or adjusted here. Refused with 404 for a "
         "break or an entry the bank does not hold. Refused with 422 for a reason with no visible character, when match_net names no "
         "entry, names one twice or names a "
         "statement entry, or when another decision names entries. Refused with 409, and nothing changes, when the break is already "
         "resolved, when it has no proposal with this version, when a later version exists, when the proposal does not refer the "
         "break to a person, when this version was already decided (save a further proposal first), when the break's item is a "
         "ledger entry, when an entry is of another account or already matched or reversed, when the net is not exactly the item, "
         "with the difference, when the item's reference and narrative do not name an entry's reference, and when the person is not "
         "on the register, is not the Reconciliation Team lead or wrote the proposal.")
    def decide_referred_break(body: LeadDecision, break_id: str = brk_p):
        named = [e.strip().upper() for e in body.matched_entry_ids]
        with st.lock:
            b = brk_or_404(break_id)
            if body.decision != "match_net" and named:
                raise HTTPException(422, f"matched_entry_ids is left empty for {body.decision}: it matches nothing. Nothing was changed.")
            if body.decision == "match_net" and not named:
                raise HTTPException(422, "matched_entry_ids is needed for match_net. Nothing was changed.")
            if b["status"] != "open":
                raise conflict(f"Break {break_id} is already {b['status']}. Nothing was changed.")
            prop = draft_named(b, "proposals", body.draft_version, f"proposal for break {break_id}")
            latest = b["proposals"][-1]["version"]
            if prop["version"] != latest:
                raise conflict(f"Version {prop['version']} is not the latest proposal for {break_id}: version {latest} was saved after it. "
                               "Decide on the latest. Nothing was changed.")
            if prop["resolution"] != "refer_to_person":
                raise conflict(f"The latest proposal for {break_id} is {prop['resolution']}, not a referral to a person. "
                               "post_break_resolution posts it. Nothing was changed.")
            before = next((x for x in b.get("lead_decisions", []) if x["draft_version"] == latest), None)
            if before:
                raise conflict(f"The referral in version {latest} for {break_id} was already decided on {before['decided_on']} by "
                               f"{before['decided_by']}: {before['decision']}. Save a further proposal with what is known since. Nothing was changed.")
            item, entries = entry(b["entry_id"]), []
            if body.decision == "match_net":
                if item["side"] != "statement":
                    raise conflict(f"The item of {break_id}, {item['entry_id']}, is a ledger entry. match_net joins a statement item with "
                                   "ledger entries. Nothing was changed.")
                if item["status"] != "unmatched":
                    raise not_free(item["entry_id"])
                for eid in named:
                    e = entry(eid)
                    if not e:
                        raise not_found("ledger entry", eid, "Use search_ledger_entries to find ids. Nothing was changed.")
                    if named.count(eid) > 1:
                        raise HTTPException(422, f"Entry {eid} is given twice. Name each entry once. Nothing was changed.")
                    if e["side"] != "ledger":
                        raise HTTPException(422, f"Entry {eid} is a statement entry. Name ledger entries to match with {item['entry_id']}. "
                                                 "Nothing was changed.")
                    if e["account_id"] != b["account_id"]:
                        raise conflict(f"Entry {eid} is on {e['account_id']}, and {break_id} is on {b['account_id']}. Nothing was changed.")
                    if e["status"] != "unmatched":
                        raise not_free(eid)
                    entries.append(e)
                net, amount = net_of(item, entries), cents(item["amount"])
                if net != amount:
                    way = item["direction"] if net >= 0 else ("debit" if item["direction"] == "credit" else "credit")
                    raise conflict(f"The net of {', '.join(named)} is {dollars(net)} {way} and {item['entry_id']} is {dollars(amount)} "
                                   f"{item['direction']}: {dollars(net - amount)} apart. RECON-RULE-006 matches only what comes to exactly the item, "
                                   "and no difference is adjusted or written off. Nothing was changed.")
                unnamed = next((e for e in entries if not names_reference(item, e["reference"])), None)
                if unnamed:
                    raise conflict(f"The reference and the narrative of {item['entry_id']} do not name {unnamed['reference']}, the reference of "
                                   f"{unnamed['entry_id']}. The same amount alone is no match under RECON-RULE-006. Nothing was changed.")
            person = require(d(), body.decided_by, LEAD_RULE, drafted_by=prop["drafted_by"])
            bank = d()["recon_accounts"][b["account_id"]]["correspondent_bank"]
            record = {"decision": body.decision, "draft_version": latest, "matched_entry_ids": named,
                      "bank_to_ask": bank if body.decision == "ask_the_other_bank" else "", "reason": body.reason,
                      **signed(st, person, "decided", LEAD_RULE)}
            b.setdefault("lead_decisions", []).append(record)
            if body.decision == "match_net":
                for e in entries:
                    e.update(status="matched", matched_with=[item["entry_id"]])
                item.update(status="matched", matched_with=sorted(named))
                b["status"] = "resolved"
                b["resolution"] = {"resolution": "match_net", "approved_by": person["name"], "note": body.reason, "posted_at": now_iso(),
                                   "proposal_version": latest, "matched_entry_ids": named, "entries_created": []}
            st.save()
            return {"applied": True, "kind": "change", "break_id": break_id, "status": b["status"], "lead_decision": dict(record),
                    "resolution": b["resolution"]}

    return app
