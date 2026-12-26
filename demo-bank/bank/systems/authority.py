"""Who may decide what: the two reads of the core system, and what every change that needs an authority shares.

A change names a person. The bank looks the name up in its register of staff and takes the role from there, so a caller
cannot give itself an authority by writing a role beside a name.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from fastapi import Query

from ..common import Ctx, conflict, listing, not_found, reg
from ..fields import LARGEST_AMOUNT, SMALLEST_AMOUNT
from ..store import Store, now_iso

OWN_DRAFT_RULE = "MTB-AUTH-10"
DASHES = "[-\u2010-\u2015\u2212]"  # the characters a writer may put for the hyphen of a name or an id


# ---------------------------------------------------------------- the person

def _shown(text: str) -> str:
    """A text without what a reader does not see: letter case, the kind and number of spaces and characters that show nothing."""
    text = "".join(ch for ch in unicodedata.normalize("NFKC", text or "") if unicodedata.category(ch) != "Cf")
    return " ".join(text.split()).casefold()


def _folded(text: str) -> str:
    """A name as it is compared: as it is shown, and the kind of dash does not count."""
    return re.sub(DASHES, "-", _shown(text))


def names_id(text: str, *ids: str) -> bool:
    """Whether a text names a record by one of these ids, whole and not as a part of another id. Letter case, the kind of
    dash and the marks around the id (_CBK-5005_, **CBK-5005**) do not count."""
    wanted = "|".join(re.escape(_folded(i)).replace(r"\-", DASHES) for i in ids)
    return re.search(rf"(?<![^\W_])(?<![^\W_][-\u2010])(?:{wanted})(?![-\u2010]?[^\W_])", _shown(text)) is not None


def find_staff(data: dict, name: str) -> dict | None:
    """The person of the register with this name or this staff id, or None."""
    wanted = _folded(name)
    return next((p for p in data["bank_staff"].values() if wanted in (_folded(p["name"]), p["staff_id"].casefold())), None)


def wrote(person: dict, drafted_by: str) -> bool:
    """Whether a draft's drafted_by, which is free text, names this person: 'Analyst R. Teague' names R. Teague."""
    text = _folded(drafted_by)
    return any(re.search(rf"(?<![^\W_]){re.escape(_folded(x))}(?![^\W_])", text) for x in (person["name"], person["staff_id"]))


def limit_for(rule: dict, amount: float | None = None, case: str = "") -> dict:
    """The row of a rule that covers a case and an amount. An amount exactly at a limit is within it."""
    rows = [r for r in rule["limits"] if r["case"] == case]
    if not rows:
        raise ValueError(f"{rule['rule_id']} has no case {case!r}")
    if amount is None:
        if any(r["up_to"] is not None for r in rows):
            raise ValueError(f"{rule['rule_id']} needs an amount")
        return rows[0]
    return next(r for r in rows if r["up_to"] is None or round(amount, 2) <= r["up_to"])


def require(data: dict, name: str, rule_id: str, amount: float | None = None, drafted_by: str = "", case: str = "",
            currency: str = "USD") -> dict:
    """The person of the register who may decide this under a rule, or a refusal with 409.

    Refused: a name not on the register, a role without the authority, and the person who wrote the draft. Call it before
    the first write. The amount is the whole amount of the record, never the part one call pays.
    """
    person = find_staff(data, name)
    if person is None:
        raise conflict(f"{name.strip()} is not on the bank's register of staff who may decide. Use list_bank_staff to find who may. "
                       "Nothing was changed.")
    row = limit_for(data["bank_authorities"][rule_id], amount, case)
    roles = [row["role"], *row["also"]]
    if person["role"] not in roles:
        of = "" if amount is None else f" of {currency} {amount:,.2f}"
        raise conflict(f"{row['what']}{of} needs the {' or the '.join(roles)} under {rule_id}. {person['name']} is on the register as "
                       f"{person['role']}. Nothing was changed.")
    if wrote(person, drafted_by):
        raise conflict(f"{person['name']} wrote the draft, and under {OWN_DRAFT_RULE} the person who decides is not the person who wrote "
                       "it. Nothing was changed.")
    return person


def signed(st: Store, person: dict, verb: str, rule_id: str) -> dict:
    """Who did it, in what role, under which rule and when, to be kept on the record: verb is decided, approved, agreed,
    sent or corrected, and gives decided_by, decided_on (the bank's date) and decided_at (the time of the call)."""
    return {f"{verb}_by": person["name"], "staff_id": person["staff_id"], "role": person["role"], "authority": rule_id,
            f"{verb}_on": st.settings.bank_today.isoformat(), f"{verb}_at": now_iso()}


# ---------------------------------------------------------------- the draft and the money

def draft_named(holder: dict | None, key: str, version: int, what: str) -> dict:
    """The saved version a call names, or a refusal with 409. what says whose draft it is: 'refund claim on mandate DDM-4001'."""
    drafts = (holder or {}).get(key) or []
    found = next((v for v in drafts if v["version"] == version), None)
    if found is None:
        held = f"The versions on file: {', '.join(str(v['version']) for v in drafts)}." if drafts else "No version is on file: save one first."
        raise conflict(f"There is no {what} with version {version}. {held} Nothing was changed.")
    return found


def credit_account(st: Store, account_id: str, amount: float, kind: str, narrative: str) -> dict:
    """Pay an amount to a customer's account on the bank's date: books the entry, raises the balance and returns the entry.

    kind is the entry's type. work_out_account_fees counts a fee_refund as a refund, and reads the fee's id from the
    narrative. Refused with nothing changed: an unknown account, one that is not open, less than one cent. The caller
    holds st.lock, has made every other check first, and calls st.save().
    """
    with st.lock:
        account = st.data["accounts"].get(account_id)
        if account is None:
            raise not_found("account", account_id, "Use list_customer_accounts to find account ids. Nothing was changed.")
        amount = round(amount, 2)
        if account["status"] != "open":
            raise conflict(f"Account {account_id} is {account['status']}, so nothing can be paid to it. Nothing was changed.")
        if not SMALLEST_AMOUNT <= amount <= LARGEST_AMOUNT:
            raise conflict(f"An amount of {amount:,.2f} cannot be paid. Nothing was changed.")
        stem = account_id.replace("ACC-", "").replace("-", "")
        tid = st.next_free("redress", 1, st.data["transactions"], lambda n: f"TXN-{stem}-R{n:03d}")
        entry = {"transaction_id": tid, "account_id": account_id, "date": st.settings.bank_today.isoformat(), "amount": amount,
                 "currency": account["currency"], "direction": "credit", "type": kind, "counterparty": "Meridian Trust Bank",
                 "counterparty_id": "", "counterparty_country": "XM", "narrative": narrative}
        st.data["transactions"][tid] = entry
        account["balance"] = round(account["balance"] + amount, 2)
        return entry


# ---------------------------------------------------------------- the two reads

def register_authority(app, ctx: Ctx) -> None:
    def d():
        return ctx.store.data

    def named_in(role: str) -> list:
        return [r["rule_id"] for r in d()["bank_authorities"].values() if any(role in (x["role"], *x["also"]) for x in r["limits"])]

    @reg(app, "get", "/staff", "list_bank_staff", "List the bank's staff who may decide",
         "List the register of staff who may decide, each with staff_id, name, role, team and rule_ids, the authority rules that "
         "name the role. A change that needs an authority takes the name, or the staff_id, exactly as it stands here and looks the "
         "role up itself. Use this to find the person to hand a case to; get_decision_authorities says which role a case needs. "
         "A role or a team that matches nobody gives an empty list.")
    def list_bank_staff(role: str | None = Query(None, description="Part of the role, for example team lead. Not case sensitive."),
                        team: str | None = Query(None, description="Part of the team, for example Account servicing. Not case sensitive.")):
        rows = [{**p, "rule_ids": named_in(p["role"])} for p in d()["bank_staff"].values()
                if _folded(role) in p["role"].casefold() and _folded(team) in p["team"].casefold()]
        return listing(rows, read_on=ctx.settings.bank_today.isoformat())

    @reg(app, "get", "/authorities", "get_decision_authorities", "Get who may decide what",
         "Read the bank's authority rules, MTB-AUTH-01 to MTB-AUTH-10: rule_id, subject, the rule in words, the currency of its limits "
         "and the limits. Each limit has the case it is for (empty when the rule has one case), up_to (the most it covers, null for no "
         "limit), role (the role that decides) and also (other roles that may). An amount exactly at a limit is within it. Give a "
         "subject to read one rule. Give an amount as well and each rule with limits in money also has needed: the limit that "
         "covers the amount, for each case. A rule whose limits are not in money has no needed. A subject the bank has no "
         "rule for is refused with 422, with the list of subjects.")
    def get_decision_authorities(
            subject: Literal["refunds", "loan_arrangements", "charge_claims", "referred_breaks", "credit", "suppliers", "monitoring_alerts",
                             "watchlist_matches", "cardholder_credits", "own_drafts"] | None = Query(
                None, description="Only the rule on this subject."),
            amount: float | None = Query(None, gt=0, allow_inf_nan=False, description="An amount of money, for example 50.01.")):
        rows = []
        for rule in d()["bank_authorities"].values():
            if subject is not None and rule["subject"] != subject:
                continue
            limits = [{k: x[k] for k in ("case", "up_to", "role", "also")} for x in rule["limits"]]
            row = {**rule, "limits": limits}
            if amount is not None and any(x["up_to"] is not None for x in limits):
                row["needed"] = [{k: v for k, v in limit_for(rule, amount, case).items() if k != "what"}
                                 for case in dict.fromkeys(x["case"] for x in limits)]
            rows.append(row)
        return listing(rows, read_on=ctx.settings.bank_today.isoformat())
