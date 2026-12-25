"""Finance, the ledger part: the entries on a student's fee account, and the three changes that write one. The student
finance officer posts a payment the bank received and credits what is short of a notified award; the student finance
manager reverses a payment or a credit. An entry is never deleted, and the entries of an account add up to its balance.
"""

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date, usd
from . import decisions as dc
from .shared import flat, join, plural

RULE_SET = "fn_decision_rules"
# What each kind of entry that can be reversed is held as on the account: the list, and the field that names the row.
ROWS = {"payment": ("payments_posted", "reference"), "credit": ("credits", "award")}


class PostBankPayment(ForgivingModel):
    bank_reference: str = Field(..., description="The reference of the bank line to post, for example BNK-90032. The amount "
                                                 "is the line's own.")
    posted_by: str = Field(..., description="The staff id of the student finance officer who posts it, for example STF-408.")


class CreditNotifiedAward(ForgivingModel):
    award: str = Field(..., description="The award as notified for the account, for example Hardship bursary. The system "
                                        "works out the amount.")
    credited_by: str = Field(..., description="The staff id of the student finance officer who credits it, for example "
                                              "STF-408.")


class ReverseAccountEntry(ForgivingModel):
    reason: str = Field(..., description="Why the entry is reversed. It is kept on the entry.")
    reversed_by: str = Field(..., description="The staff id of the student finance manager who reverses it, for example "
                                              "STF-419.")


def account_or_404(d: dict, ident: str) -> dict:
    a = d.get("fn_fee_accounts", {}).get(ident.strip().upper())
    if a is None:
        raise not_found("fee account", ident.strip().upper(), "The finance system holds no fee account with that "
                                                              "id. Nothing else was looked up and nothing was saved.")
    return a


def entries_of(d: dict, a: dict) -> list[dict]:
    return [e for e in d.get("fn_account_entries", {}).values() if e["fee_account_id"] == a["id"]]


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def person(ident, field, act, operation, nothing):
        return dc.named_staff(d(), ident, field=field, act=act, roles=dc.roles_of(d(), RULE_SET, operation), nothing=nothing)

    def enter(a: dict, who: dict, kind: str, what: str, reference: str, amount: float, change: float, **facts) -> dict:
        """Write one entry and move the balance by it."""
        entries = d()["fn_account_entries"]
        ident = st.next_free("fee account entry", 8051, entries, lambda n: f"FLE-{n}")
        note = dc.signed(st, who)
        entries[ident] = {"id": ident, "fee_account_id": a["id"], "kind": kind, "what": what, "reference": reference,
                          "amount": amount, "change_to_balance": change, "entered_on": note["on"], "entered_by": note, **facts}
        a["balance_shown"] = round(a["balance_shown"] + change, 2)
        return entries[ident]

    def answer(message: str, a: dict, entry: dict, before: float, **fields) -> dict:
        return dc.applied(f"{message} The balance of {a['id']} goes from {usd(before)} to {usd(a['balance_shown'])}.",
                          fee_account_id=a["id"], entry=dict(entry), balance_before=before,
                          balance_shown=a["balance_shown"], **fields)

    fee_p = Path(..., description="The fee account's id, for example FEE-5703.")

    @reg(app, "get", "/fees/accounts/{fee_account_id}/entries", "list_fee_account_entries",
         "List the entries on a fee account with the running balance",
         "Read every entry on one student's fee account, in the order they were made: its id, its kind (charge, credit, "
         "payment or reversal), what it is for, its reference, the amount, how it changes the balance, the day, and the "
         "balance after it. An entry made by a named member of staff gives them under entered_by, and an entry that was "
         "reversed gives who reversed it, why and by which entry under reversed. The sentence says what the entries add up "
         "to and whether that is the balance shown. It reads only. An id the system does not hold answers 404 with the id "
         "written out.")
    def list_fee_account_entries(fee_account_id: str = fee_p):
        a = account_or_404(d(), fee_account_id)
        total, items = 0.0, []
        for e in entries_of(d(), a):
            total = round(total + e["change_to_balance"], 2)
            items.append({**e, "balance_after": total})
        shown = a["balance_shown"]
        return listing(items, fee_account_id=a["id"], balance_shown=shown, sentence=(
            f"{a['id']} holds {plural(len(items), 'entry', 'entries')}. They add up to {usd(total)}, "
            + ("the balance shown." if total == shown else f"and the balance shown is {usd(shown)}.")))

    @reg(app, "post", "/fees/accounts/{fee_account_id}/payments", "post_bank_payment",
         "Post a payment the bank received to its fee account (change)",
         "Post one bank line to the fee account it is held on, in the name of the student finance officer (FDR-1). The amount "
         "is the line's, whole. The payment is added to the payments posted, the balance goes down by it, and an entry is "
         "written. The answer gives the entry and the balance before and after. Refused with 404 when the fee account, the "
         "bank line or the member of staff is not held. Refused with 409 when the member of staff is not the student finance "
         "officer, when the line is held on another fee account, which is named, or when it is posted already. Refused with "
         "422 when a field is blank or missing. A refusal posts nothing.")
    def post_bank_payment(body: PostBankPayment, fee_account_id: str = fee_p):
        nothing = "Nothing was posted."
        with st.lock:
            a = account_or_404(d(), fee_account_id)
            who = person(body.posted_by, "posted_by", "posts a payment to a fee account", "post_bank_payment", nothing)
            ref = dc.said(body.bank_reference).upper()
            if not ref:
                raise dc.not_valid("bank_reference is blank. Give the reference of the bank line to post.", nothing)
            held_on = next((x for x in d()["fn_fee_accounts"].values() if any(b["reference"] == ref for b in x["bank_lines"])),
                           None)
            if held_on is None:
                raise not_found("bank line", ref, f"The finance system holds no line with that reference on any fee account. {nothing}")
            if held_on is not a:
                raise dc.refused(f"{ref} is held on {held_on['id']}, not on {a['id']}. Under FDR-1 a bank line is posted to the "
                                 "fee account it is held on.", nothing)
            if any(p["reference"] == ref for p in a["payments_posted"]):
                entry = next((e for e in reversed(entries_of(d(), a)) if e["reference"] == ref and e["kind"] == "payment"
                              and "reversed" not in e), None)
                raise dc.refused(f"{ref} is posted to {a['id']} already" + (
                    f", as {entry['id']} on {long_date(entry['entered_on'])}" if entry else "") +
                    ". Under FDR-1 a bank line is posted once.", nothing)
            line, before = next(b for b in a["bank_lines"] if b["reference"] == ref), a["balance_shown"]
            entry = enter(a, who, "payment", "Payment received by the bank", ref, line["amount"], -line["amount"])
            a["payments_posted"].append({"reference": ref, "amount": line["amount"], "posted_on": entry["entered_on"]})
            st.save()
            return answer(f"{ref} for {usd(line['amount'])} is posted to {a['id']} as {entry['id']} by "
                          f"{dc.signed_words(entry['entered_by'])}.", a, entry, before)

    @reg(app, "post", "/fees/accounts/{fee_account_id}/credits", "credit_notified_award",
         "Credit what is short of a notified award (change)",
         "Credit a fee account with what is short of an award notified for it, in the name of the student finance officer "
         "(FDR-2). The system works out the amount: the award as notified less what is credited. The credit is added, the "
         "balance goes down by it, and an entry is written. The answer gives the entry and the balance before and after. "
         "Refused with 404 when the fee account or the member of staff is not held. Refused with 409 when the member of staff "
         "is not the student finance officer, when the award is not notified for the account, or when it is credited in full. "
         "Refused with 422 when a field is blank or missing. A refusal credits nothing.")
    def credit_notified_award(body: CreditNotifiedAward, fee_account_id: str = fee_p):
        nothing = "Nothing was credited."
        with st.lock:
            a = account_or_404(d(), fee_account_id)
            who = person(body.credited_by, "credited_by", "credits an award to a fee account", "credit_notified_award", nothing)
            asked = dc.said(body.award)
            if not asked:
                raise dc.not_valid("award is blank. Give the award as it is notified for the fee account.", nothing)
            notified = next((n for n in a["awards_notified"] if flat(n["award"]) == flat(asked)), None)
            if notified is None:
                held = join(f"{n['award']} of {usd(n['amount'])}" for n in a["awards_notified"])
                raise dc.refused(f'No award named "{asked}" is notified for {a["id"]} for {a["year"]}; the awards notified: '
                                 f"{held}. Under FDR-2 only a notified award is credited.", nothing)
            award, before = notified["award"], a["balance_shown"]
            credited = round(sum(c["amount"] for c in a["credits"] if c["award"] == award), 2)
            short = round(notified["amount"] - credited, 2)
            if short <= 0:
                raise dc.refused(f"The {award} of {usd(notified['amount'])} is credited to {a['id']} in full. Under FDR-2 an "
                                 "award is credited up to the amount notified.", nothing)
            entry = enter(a, who, "credit", "Award credited", award, short, -short)
            a["credits"].append({"award": award, "amount": short})
            st.save()
            return answer(f"{usd(short)} of the {award} is credited to {a['id']} as {entry['id']} by "
                          f"{dc.signed_words(entry['entered_by'])}, which brings it to the {usd(notified['amount'])} notified.",
                          a, entry, before)

    @reg(app, "post", "/fees/entries/{entry_id}/reversal", "reverse_account_entry",
         "Reverse a payment or a credit on a fee account (change)",
         "Reverse one payment or one credit on a fee account, in the name of the student finance manager, with a reason "
         "(FDR-4). No entry is deleted: an opposite entry is written, the first is marked as reversed, the payment or the "
         "credit is taken off the account, and the balance goes back up by its amount. A bank line whose payment is reversed "
         "is not posted, and can be posted again. The answer gives the opposite entry and the balance before and after. "
         "Refused with 404 when the entry or the member of staff is not held. Refused with 409 when the member of staff is not "
         "the student finance manager, when the entry is reversed already, is a tuition charge or is itself a reversal. "
         "Refused with 422 when a field is blank or missing. A refusal reverses nothing.")
    def reverse_account_entry(body: ReverseAccountEntry, entry_id: str = Path(..., description=(
            "The id of the entry, as list_fee_account_entries gives it, for example FLE-8002."))):
        nothing = "Nothing was reversed."
        with st.lock:
            first = d()["fn_account_entries"].get(entry_id.strip().upper())
            if first is None:
                raise not_found("fee account entry", entry_id.strip().upper(),
                                f"The finance system holds no entry with that id. {nothing}")
            who = person(body.reversed_by, "reversed_by", "reverses an entry on a fee account", "reverse_account_entry", nothing)
            dc.only_once(first.get("reversed"), f"{first['id']} was reversed", nothing)
            if first["kind"] not in ROWS:
                raise dc.refused(f"{first['id']} is " + (f"the reversal of {first['reverses']}" if first["kind"] == "reversal"
                                 else "a tuition charge") + ". Under FDR-4 only a payment or a credit is reversed.", nothing)
            reason = dc.said(body.reason)
            if not reason:
                raise dc.not_valid("reason is blank. Say why the entry is reversed.", nothing)
            a = d()["fn_fee_accounts"][first["fee_account_id"]]
            before = a["balance_shown"]
            entry = enter(a, who, "reversal", f"Reversal of {first['id']}, a {first['kind']}", first["reference"], first["amount"],
                          -first["change_to_balance"], reverses=first["id"], reason=reason)
            first["reversed"] = dc.signed(st, who, entry_id=entry["id"], reason=reason)
            field, name = ROWS[first["kind"]]
            for n in reversed(range(len(a[field]))):
                if a[field][n][name] == first["reference"] and a[field][n]["amount"] == first["amount"]:
                    del a[field][n]
                    break
            st.save()
            return answer(f"{first['id']}, the {first['kind']} {first['reference']} of {usd(first['amount'])}, is reversed as "
                          f"{entry['id']} by {dc.signed_words(first['reversed'])}.", a, entry, before)
