"""The company's rules as this door applies them to a change of a record.

The company's own checks (systems/sales_*.py) name the records and give each rule a standing: met, not met, control
point, disagree, rules silent. This module asks them about the records as they are and as the change would leave them.
A change is refused where a row is "not met" after it and either was not so before or rests on a value the change
wrote. A control point, two records that disagree and a matter the rules are silent on are never a reason to refuse:
the company's own checks go on showing them.

ASKS says in one sentence of ours what each rule asks. OF_OBJECT names the functions that look at a change, by object;
each function names its rules. changes.py makes the change on a copy of the records and calls breaks().
Three more things a change needs are here as well: unreadable() lets the company's own checks read the records after
the change, stage_move() knows the order of the stages, and pointing_at() says what a delete would leave hanging.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Iterable, NamedTuple

from ...seed_registry import named
from ...seed_sales_deals import STAGES
from ...seed_sales_leads import MOST_OPEN_LEADS
from ...systems.sales_accounts import account_plan, discount_approval, win_loss
from ...systems.sales_deals import deal_approval, order_form_check, quote_check, record_check
from ...systems.sales_leads import candidates, duplicate_check, lead_check, open_leads, routing
from ...systems.sales_pipeline import forecast, quarter_of
from ...systems.sales_shared import join
from .objects import CLOSED, NOT_GIVEN
from .shared import shown

READY, HELD = "sales-ready", "with owner"  # the states of a lead after new
NOT_MET = ("not met", "nurture")           # nurture: the score of a lead under 80 points
NET_DAYS = re.compile(r"net [0-9]+")       # the one way the company's code can read payment terms

ASKS = {
    "SLP-3": "a lead is held with where it came from: its channel and a reference.",
    "QL-2": "a sales-ready lead is in a country the company serves.",
    "QL-3": "a sales-ready lead has 20 employees or more.",
    "QL-4": "a sales-ready lead is in an industry the company serves.",
    "QL-5": "consent to be contacted is held, with its date and where it was given.",
    "QL-6": "the contact of a sales-ready lead writes from the company's own web domain.",
    "QL-9": "a sales-ready lead scores 80 points or more.",
    "RT-8": "only a lead that is sales-ready is given to an owner.",
    "SLP-6": "a lead has one owner when it is with owner, and none before.",
    "RT-1": "the number of employees decides between key accounts and trade.",
    "RT-2": "the owner comes from the list of the lead's segment and region.",
    "RT-3": "a lead of a company already held as an account goes to the owner of that account.",
    "QL-8": "a lead of a company already held goes to the owner of that record.",
    "RT-4": f"an owner holds at most {MOST_OPEN_LEADS} open leads.",
    "DU-2": ("a company is held once: two accounts with the same web domain or the same registration number are a "
             "duplicate, unless their registration numbers differ or one is the parent of the other."),
    "RC-1": "at each stage a deal holds the fields that stage needs.",
    "RC-2": "the close date of an open deal is not in the past.",
    "RC-3": "the amount of a deal equals the total of its lines.",
    "RC-4": "a deal goes through qualify, propose and negotiate in that order, leaves none out, and then closes.",
    "RC-5": "at negotiate the next step is dated today or later.",
    "RC-6": "the owner of a deal works in sales or in service planning.",
    "FO-3": "only a deal at negotiate is in commit.",
    "SLP-25": "an open deal has the forecast category commit, best case or pipeline.",
    "WL-2": "a closed deal holds one of the six reasons.",
    "WL-4": "a closed deal holds the reason it was won or lost.",
    "QC-1": "the list price on a quote's line is the price book's on the quote's date.",
    "QC-2": "each product on a quote is still sold on the quote's date.",
    "QC-4": "the size of the discount names the approver.",
    "QC-6": "a quote is valid for at most 30 days from its date.",
    "QC-7": "the payment terms of a quote are no longer than the customer's own, or net 30 for a prospect.",
    "QC-8": "the approver on a quote is the one the matrix names.",
    "DQ-3": "the approver on a quote is the person the matrix names for its discount.",
    "DA-6": "an approval counts only for the quote as it was approved, so changed lines need a new quote.",
    "SLP-16": "a customer accepts a quote by signing its order form.",
    "SLP-14": "an order is booked from an order form that is in order.",
    "OFC-1": "an order form gives the lines and the prices of its quote.",
    "OFC-2": "an order form gives the customer's name as the register does.",
    "OFC-3": "an order form is signed by a signatory of the account.",
    "OFC-4": "an order form is signed by the date the quote is valid until.",
    "OFC-5": "an order form gives the payment terms of its quote.",
    "OFC-6": "a discount above 5% has a recorded approval before the order is booked.",
    "OFC-7": "the deal desk manager or the sales director countersigns an order form.",
}


@dataclass(frozen=True)
class Change:
    """One change, already made on a copy of the records. For a line, was and now are the deal or the quote it is in."""

    action: str                              # "create", "update" or "delete"
    name: str                                # the object
    key: str                                 # the company's key of the record, or of the parent of a line
    before: dict                             # the company's data as it is
    after: dict                              # the company's data as the change leaves it
    today: str
    values: dict = field(default_factory=dict)  # what the call wrote: {field name: value}
    places: tuple = (None, None)             # for a line: where it stands in the parent before and after

    def record(self, data: dict, record_set: str, key=None) -> dict:
        return data.get(record_set, {}).get(key or self.key) or {}

    def wrote(self, *names: str) -> bool:
        return any(name in self.values for name in names)

    def written(self, *names: str) -> tuple:
        """Those of the names that the call wrote: the fields at fault when a rule reads several."""
        return tuple(name for name in names if name in self.values)


class Break(NamedTuple):
    """A rule the change would break: its ids, what the records would then say, what to do instead, the fields."""

    rules: str
    shows: str
    hint: str = ""
    fields: tuple = ()
    code: str = "FIELD_CUSTOM_VALIDATION_EXCEPTION"


def say(found: list) -> str:
    """The message of a refusal: the rule ids, what each asks, what the record would hold, what to give instead."""
    rules = list(dict.fromkeys(rule for b in found for rule in b.rules.split(", ")))
    asks = " ".join(ASKS[rule][:1].upper() + ASKS[rule][1:] for rule in rules if rule in ASKS)
    shows = " ".join(dict.fromkeys(b.shows for b in found if b.shows))
    hints = ""
    for b in found:
        if b.hint and b.hint not in hints:
            hints = f"{hints} {b.hint}".strip()
    return " ".join(part for part in (f"{', '.join(rules)}: {asks}", f"After this change: {shows}" if shows else "",
                                      hints) if part)


# ------------------------------------------------------------------ asking the company's checks
def ask(check: Callable, data: dict, rec: dict, today: str) -> list:
    """The rows of one check of the company, or none when the check cannot read the record (see unreadable)."""
    try:
        return check(data, rec, today)["rows"] if rec else []
    except Exception:
        return []


def item(rows: list, name: str) -> dict | None:
    return next((row for row in rows if row["item"] == name), None)


def fails(row: dict | None) -> bool:
    return row is not None and row["standing"] in NOT_MET


def row_breaks(rules: str, before: list, after: list, name: str, wrote: bool, hint: str = "", fields: tuple = ()) -> list:
    """The one comparison: not met after, and either not so before or resting on a value the change wrote."""
    row, held = item(after, name), item(before, name)
    if fails(row) and (wrote or not fails(held) or held["rule"] != row["rule"]):
        return [Break(rules or row["rule"], row["sentence"], hint, fields)]
    return []


# ------------------------------------------------------------------ leads
READY_ROWS = (  # rule, the item of lead_check, the fields it reads
    ("QL-2", "Country", ("Country",)),
    ("QL-3", "Company size", ("NumberOfEmployees",)),
    ("QL-4", "Industry", ("Industry",)),
    ("QL-5", "Consent", ("Consent_Given__c", "Consent_Date__c", "Consent_Where__c")),
    ("QL-6", "Email domain", ("Email", "Website")),
    ("QL-9", "Score", ("Country", "NumberOfEmployees", "Industry", "Budget_Stated__c", "Timing_Date__c")),
)


def _lead(ch: Change) -> tuple[dict, dict]:
    return ch.record(ch.before, "sl_leads"), ch.record(ch.after, "sl_leads")


def lead_source(ch: Change) -> Iterable[Break]:
    """SLP-3: a new lead, or one whose source is written, says where it came from."""
    _, now = _lead(ch)
    lacks = tuple(name for name, key in (("LeadSource", "channel"), ("Source_Reference__c", "source_reference"))
                  if (ch.action == "create" or ch.wrote(name)) and str(now[key] or "").lower() in ("", NOT_GIVEN))
    if lacks:
        yield Break("SLP-3", f"{join(lacks)} would not be given.", "Give both: LeadSource and Source_Reference__c.", lacks)


def lead_ready(ch: Change) -> Iterable[Break]:
    """QL-2, QL-3, QL-4, QL-5, QL-6, QL-9: a lead that becomes sales-ready, or is and has one of their fields written."""
    was, now = _lead(ch)
    if now["state"] not in (READY, HELD) or (was.get("state") == HELD and now["state"] == HELD):
        return
    becomes = was.get("state") not in (READY, HELD)
    before = [] if becomes else ask(lead_check, ch.before, was, ch.today)
    after = ask(lead_check, ch.after, now, ch.today)
    for rule, name, fields in READY_ROWS:
        yield from row_breaks(rule, before, after, name, becomes or ch.wrote(*fields), fields=fields)


def lead_consent(ch: Change) -> Iterable[Break]:
    """QL-5: the consent of a lead that is sales-ready or with an owner is not taken away."""
    was, now = _lead(ch)
    if was.get("state") == HELD and now["state"] == HELD and was.get("consent") and not now["consent"]:
        yield Break("QL-5", "The lead would have an owner and no consent.", "", ("Consent_Given__c",))


def lead_owner(ch: Change) -> Iterable[Break]:
    """RT-8, SLP-6: owner and state go together, and only a sales-ready lead gets an owner."""
    was, now = _lead(ch)
    ready = was.get("state") in (READY, HELD) or ch.values.get("Status") == READY
    if not ready and (now["owner_id"] or now["state"] == HELD):
        yield Break("RT-8, SLP-6", "The lead would be with an owner and was never sales-ready.",
                    "Make it sales-ready first, or give Status sales-ready together with OwnerId.", ("Status", "OwnerId"))
    elif now["state"] == HELD and not now["owner_id"]:
        yield Break("SLP-6", "The lead would be with owner and have none.", "Give OwnerId.", ("OwnerId",))
    elif now["state"] != HELD and now["owner_id"]:
        yield Break("SLP-6", f"The lead would be {now['state']} and have an owner.",
                    "To take the owner off, give OwnerId null.", ("Status", "OwnerId"))


def lead_routing(ch: Change) -> Iterable[Break]:
    """RT-1, RT-2, RT-3 (QL-8): a new owner is one the routing names, by any way the records can be read.
    RT-4: that owner has room."""
    was, now = _lead(ch)
    owner = now["owner_id"]
    if not owner or owner == was.get("owner_id"):
        return
    rows = ask(routing, ch.before, now, ch.today)
    kind, capacity, held = item(rows, "Kind of lead"), item(rows, "Capacity"), item(rows, "Existing account")
    if capacity and kind["standing"] != "rules silent":
        ways = [[h["owner_id"] for h in way] for way in capacity["facts"]["owners_by_record"].values()]
        allowed = list(dict.fromkeys(o for way in ways for o in way))
        if all(ways) and owner not in allowed:  # a way that names no one leaves the matter open
            by_account = held["standing"] == "found" and named(ch.before, allowed[0]) in held["sentence"]
            yield Break("RT-3, QL-8" if by_account else "RT-1, RT-2",
                        f"The owner would be {named(ch.before, owner)}.",
                        f"The rules name {join(named(ch.before, o) for o in allowed)}.", ("OwnerId",))
    number = open_leads(ch.before, owner)
    if number >= MOST_OPEN_LEADS:
        yield Break("RT-4", f"{named(ch.before, owner)} holds {number} open leads already.", "Name an owner with room.",
                    ("OwnerId",))


# ------------------------------------------------------------------ accounts and contacts
def one_account(ch: Change) -> Iterable[Break]:
    """DU-2: a change of what tells two accounts apart makes no duplicate, as the company's own check reads it.

    The check reads the web domain, the registration number and the parent. A duplicate stands against the change
    when the call wrote the very value two accounts share, or when it was no duplicate before and the call wrote one
    of the three: taking away the registration number or the parent that kept two accounts apart is such a change.
    """
    asked = {"web domain": "Website", "registration number": "Registration_Number__c"}
    wrote = ch.written(*asked.values(), "ParentId")
    if ch.action != "create" and not wrote:
        return

    def duplicates(data: dict) -> set:
        rows = ask(duplicate_check, data, ch.record(data, "sl_accounts"), ch.today)
        return {row["item"] for row in rows if row["rule"] == "DU-2" and row["standing"] == "duplicate"}

    same, held = duplicates(ch.after), duplicates(ch.before)
    for other in candidates(ch.after, ch.record(ch.after, "sl_accounts")):
        shared = [key for key in other["keys"] if key in asked]
        direct = [key for key in shared if ch.action == "create" or ch.wrote(asked[key])]
        if f"Candidate {other['id']}" in same and (direct or f"Candidate {other['id']}" not in held):
            yield Break("DU-2", f"{other['id']} {shown(other['name'])} holds the same {join(direct or shared)}.",
                        "Use that account.", tuple(asked[key] for key in direct) or wrote, "DUPLICATES_DETECTED")


def deals_of_contact(ch: Change) -> Iterable[Break]:
    """RC-1: the only decision maker of an account stays while an open deal of it needs one."""
    accounts = {ch.record(d, "sl_contacts").get("account_id") for d in (ch.before, ch.after)}
    for key, deal in ch.after["sl_opportunities"].items():
        if deal["account_id"] in accounts and deal["state"] == "open":
            yield from stage_fields(ch, key)


def forms_of_contact(ch: Change) -> Iterable[Break]:
    """OFC-3 (with OFC-1, OFC-4, OFC-5, OFC-6): the order forms this contact signed stay in order."""
    for key, form in ch.after["sl_order_forms"].items():
        if form["signed_by_contact_id"] == ch.key:
            yield from form_breaks(ch, key)


# ------------------------------------------------------------------ opportunities
STAGE_NEEDS = {  # what record_check says is missing -> the field, and what to do about it
    "account": ("AccountId", ""), "primary contact": ("ContactId", "Give ContactId."),
    "lead source": ("LeadSource", "Give LeadSource."), "amount": ("Amount", "Give Amount."),
    "close date": ("CloseDate", "Give CloseDate."),
    "product lines": ("", "Add an OpportunityLineItem."), "quote sent": ("", "The deal needs a Quote with Status sent."),
    "decision maker": ("", "The account needs a Contact with the Title decision maker."),
    "next step": ("NextStep", "Give NextStep and Next_Step_Date__c."),
}

STAGE_FAULT = {"Opportunity": ("StageName",), "Contact": ("Title", "AccountId"), "Quote": ("Status",)}  # else the field written


def _deal(ch: Change) -> tuple[dict, dict]:
    return ch.record(ch.before, "sl_opportunities"), ch.record(ch.after, "sl_opportunities")


def stage_fields(ch: Change, key: str, whole: bool = False) -> Iterable[Break]:
    """RC-1 on one deal: a field its stage needs would go missing. whole: every field missing counts, as at a new stage."""
    was, now = (ch.record(d, "sl_opportunities", key) for d in (ch.before, ch.after))
    row = item(ask(record_check, ch.after, now, ch.today), "Stage fields")
    if not fails(row):
        return
    held = item(ask(record_check, ch.before, was, ch.today), "Stage fields")
    old = [] if whole or not held else held["facts"].get("missing", [])
    new = [name for name in row["facts"]["missing"] if name not in old]
    if new:
        whose = "" if ch.name in ("Opportunity", "OpportunityLineItem") else f"On the deal {key}: "
        lacks = tuple(STAGE_NEEDS[name][0] for name in new if STAGE_NEEDS[name][0])
        yield Break("RC-1", whose + row["sentence"], " ".join(STAGE_NEEDS[name][1] for name in new if STAGE_NEEDS[name][1]),
                    lacks or ch.written(*STAGE_FAULT.get(ch.name, ())))


def deal_stage_fields(ch: Change) -> Iterable[Break]:
    """RC-1: a new deal, a new stage, or a field emptied that the stage needs."""
    was, now = _deal(ch)
    return stage_fields(ch, ch.key, whole=was.get("stage") != now["stage"])


def deal_close_date(ch: Change) -> Iterable[Break]:
    """RC-2: the close date given to an open deal is not in the past."""
    _, now = _deal(ch)
    if now["state"] == "open" and (ch.action == "create" or ch.wrote("CloseDate")):
        yield from row_breaks("RC-2", [], ask(record_check, ch.after, now, ch.today), "Close date", True, "", ("CloseDate",))


def deal_amount(ch: Change) -> Iterable[Break]:
    """RC-3: an amount given to a deal with lines equals their total."""
    _, now = _deal(ch)
    if ch.wrote("Amount") and now["lines"]:
        yield from row_breaks("RC-3", [], ask(record_check, ch.after, now, ch.today), "Amount", True,
                              "Change the lines: the amount follows them.", ("Amount",))


def deal_stage(ch: Change) -> Iterable[Break]:
    """RC-4: the stages in their order (stage_move), and the company's own reading of the history."""
    was, now = _deal(ch)
    if was.get("stage") == now["stage"]:
        return
    problem = stage_move(was, now["stage"])
    if problem:
        yield Break("RC-4", problem, "", ("StageName",))
    else:
        yield from row_breaks("RC-4", ask(record_check, ch.before, was, ch.today),
                              ask(record_check, ch.after, now, ch.today), "Stage history", False, "", ("StageName",))


def deal_next_step(ch: Change) -> Iterable[Break]:
    """RC-5: a deal that comes to negotiate, or has its next step written there, has one dated today or later."""
    was, now = _deal(ch)
    if was.get("stage") != now["stage"] or ch.wrote("NextStep", "Next_Step_Date__c"):
        yield from row_breaks("RC-5", [], ask(record_check, ch.after, now, ch.today), "Next step", True,
                              "Give NextStep and Next_Step_Date__c.", ("NextStep", "Next_Step_Date__c"))


def deal_owner(ch: Change) -> Iterable[Break]:
    """RC-6: the owner given to a deal works in sales or in service planning."""
    _, now = _deal(ch)
    if ch.action == "create" or ch.wrote("OwnerId"):
        yield from row_breaks("RC-6", [], ask(record_check, ch.after, now, ch.today), "Owner", True, "", ("OwnerId",))


def deal_category(ch: Change) -> Iterable[Break]:
    """FO-3: commit only at negotiate. SLP-25: closed only on a closed deal."""
    was, now = _deal(ch)
    moved = was.get("stage") != now["stage"]
    if now["state"] != "open" or not (moved or ch.wrote("ForecastCategoryName")):
        return
    # The company's forecast is asked about this deal alone, as if it closed today: the quarter plays no part in FO-3.
    alone = {**ch.after, "sl_opportunities": {ch.key: {**now, "close_date": ch.today}}}
    case = {"id": "", "owner_id": now["owner_id"], "quarter": quarter_of(date.fromisoformat(ch.today))}
    yield from row_breaks("FO-3", [], ask(forecast, alone, case, ch.today), "Commit stages", True,
                          "Give ForecastCategoryName pipeline or best case.", ("ForecastCategoryName",))
    if now["forecast_category"] == "closed":
        yield Break("SLP-25", f"The deal would be at {now['stage']} with the category closed.",
                    "Give commit, best case or pipeline.", ("ForecastCategoryName",))


def deal_reason(ch: Change) -> Iterable[Break]:
    """WL-2, WL-4: a deal that closes holds its reason, and a closed deal keeps it."""
    was, now = _deal(ch)
    emptied = was.get("close_reason") and not now["close_reason"]
    if now["state"] not in CLOSED or not (was.get("state") != now["state"] or emptied):
        return
    alone = {**ch.after, "sl_opportunities": {ch.key: {**now, "close_date": ch.today}}}
    case = {"month": ch.today[:7], "month_written_out": "this month"}
    yield from row_breaks("WL-2, WL-4", [], ask(win_loss, alone, case, ch.today), "No reason recorded", True,
                          "Give Close_Reason__c.", ("Close_Reason__c",))


def stage_move(was: dict, new: str) -> str:
    """RC-4: why a deal cannot go from the stage it stands at to this one, or "" when it can. The present stage counts,
    not the history. On hold is outside the order (RC-9): a deal comes back to where it was, or one stage further."""
    here = was.get("stage")
    if here is None:
        return "" if new == STAGES[0] else f"A new deal would start at {new}. It starts at {STAGES[0]}."
    if here in CLOSED:
        return f"The deal is {here}. A closed deal keeps its stage: it is not opened again here."
    if new in CLOSED or (new == "on hold" and here != "on hold"):
        return ""
    held = here
    if here == "on hold":
        held = next((h["stage"] for h in reversed(was["stage_history"]) if h["stage"] in STAGES), STAGES[0])
        if new == held:
            return ""
    place = STAGES.index(held)
    if place < 2 and new == STAGES[place + 1]:
        return ""
    can = [held] * (here == "on hold") + ([STAGES[place + 1]] if place < 2 else []) + list(CLOSED)
    can += ["on hold"] * (here != "on hold")
    return f"The deal would go from {here} to {new}. From {here} it can go to {join(can)}."


# ------------------------------------------------------------------ quotes
def _quote(ch: Change) -> tuple[dict, dict]:
    return ch.record(ch.before, "sl_quotes"), ch.record(ch.after, "sl_quotes")


def quote_lines(ch: Change) -> Iterable[Break]:
    """QC-1, QC-2: each line of a new quote, and a line created or changed, has the price book's list price and a
    product still sold. The company's check names a line by its place, which is not the same before and after."""
    was, now = _quote(ch)
    if ch.action == "delete" or (ch.name == "Quote" and ch.action == "update"):
        return
    places = [ch.places] if ch.name == "QuoteLineItem" else [(None, i) for i in range(len(now["lines"]))]
    before, after = ask(quote_check, ch.before, was, ch.today), ask(quote_check, ch.after, now, ch.today)

    def row_at(rows: list, place) -> dict | None:
        return next((r for r in rows if place is not None and r["item"].startswith(f"Line {place + 1}, ")), None)

    for old, new in places:
        row = row_at(after, new)
        if fails(row) and (not fails(row_at(before, old)) or ch.wrote("ListPrice", "Product2Id")):
            price = row["rule"] == "QC-1"
            hint, name = (("Leave ListPrice out: the price book's price is then written.", "ListPrice") if price else
                          ("Name another product.", "Product2Id"))
            if ch.name == "Quote":  # a new quote copies its lines: they are put right on the opportunity
                hint, name = "A new quote takes the lines of its opportunity: change them there first.", "OpportunityId"
            yield Break(row["rule"], row["sentence"], hint, (name,))


def quote_validity(ch: Change) -> Iterable[Break]:
    """QC-6: at most 30 days from the quote's date."""
    _, now = _quote(ch)
    if ch.action == "create" or ch.wrote("ExpirationDate"):
        yield from row_breaks("QC-6", [], ask(quote_check, ch.after, now, ch.today), "Validity", True, "",
                              ("ExpirationDate",))


def quote_terms(ch: Change) -> Iterable[Break]:
    """QC-7: no longer than the customer's terms, written so that the company's code can read them."""
    _, now = _quote(ch)
    if not (ch.action == "create" or ch.wrote("Payment_Terms__c")):
        return
    if not NET_DAYS.fullmatch(now["payment_terms"]):
        yield Break("QC-7", f"The terms would read {shown(now['payment_terms'])!r}, which names no number of days.",
                    "Write them as net and a whole number, for example net 30.", ("Payment_Terms__c",))
        return
    yield from row_breaks("QC-7", [], ask(quote_check, ch.after, now, ch.today), "Payment terms", True, "",
                          ("Payment_Terms__c",))


def quote_approver(ch: Change) -> Iterable[Break]:
    """QC-4, QC-8, DQ-3: an approver written on a quote is the one the matrix names. Two checks of the company are
    asked: the first calls it a control point, whoever the matrix names, when the approver prepared the quote.

    Where a quote can be counted in more than one way (the quote record and the document sent give different prices;
    a line is at no charge), each way stands (QC-8) and the second check counts one of them only. So the approver
    that any of the ways names is taken, and the company's own checks then show how the ways differ.
    """
    _, now = _quote(ch)
    if ch.values.get("Approver__c"):
        ways = ((item(ask(quote_check, ch.after, now, ch.today), "Discount") or {}).get("facts") or {}).get("by_way") or {}
        if len(ways) > 1 and now.get("approver_id") in {way.get("approver_id") for way in ways.values()}:
            return
        found = [each for check, name in ((quote_check, "Approver"), (discount_approval, "Approver named"))
                 for each in row_breaks("QC-4, QC-8, DQ-3", [], ask(check, ch.after, now, ch.today), name, True, "",
                                        ("Approver__c",))]
        yield from found[:1]  # said once when both say it


def quote_approved(ch: Change) -> Iterable[Break]:
    """DA-6: the lines of a quote with a recorded deal approval stay as they were approved."""
    was, now = _quote(ch)
    held = [a["id"] for a in ch.before["sl_deal_approvals"].values() if a["quote_id"] == ch.key]
    if held and was["lines"] != now["lines"]:
        yield Break("DA-6", f"{join(held)} would stand for lines that were never approved.", "Make a new quote.")


def quote_accepted(ch: Change) -> Iterable[Break]:
    """SLP-16: a quote becomes accepted only when an order form names it."""
    was, now = _quote(ch)
    if now["state"] == "accepted" and was.get("state") != "accepted" \
            and not any(f["quote_id"] == ch.key for f in ch.after["sl_order_forms"].values()):
        yield Break("SLP-16", "The quote would be accepted and no order form names it.", "", ("Status",))


def quote_forms(ch: Change) -> Iterable[Break]:
    """OFC-1, OFC-3, OFC-4, OFC-5, OFC-6: the order forms of the quote stay in order."""
    for key, form in ch.after["sl_order_forms"].items():
        if form["quote_id"] == ch.key:
            yield from form_breaks(ch, key)


def quote_deal(ch: Change) -> Iterable[Break]:
    """RC-1: a deal that needs a sent quote keeps one, a won deal as well."""
    was, now = _quote(ch)
    key = was.get("opportunity_id") or now.get("opportunity_id")  # a quote never moves to another deal
    if key:
        yield from stage_fields(ch, key)


# ------------------------------------------------------------------ order forms and booked orders
FORM_ROWS = {  # the items of order_form_check for OFC-1, OFC-3, OFC-4, OFC-5, OFC-6 -> the fields a change breaks them with
    "Lines": ("Product2Id", "Quantity", "UnitPrice"), "Signatory": ("Signatory__c", "AccountId"),
    "Signed date": ("ExpirationDate",), "Payment terms": ("Payment_Terms__c",),
    "Deal approval": ("Product2Id", "Quantity", "UnitPrice"),
}


def form_breaks(ch: Change, key: str) -> Iterable[Break]:
    """OFC-1, OFC-3, OFC-4, OFC-5, OFC-6 on one order form: a row that the change makes "not met"."""
    before, after = (ask(order_form_check, d, ch.record(d, "sl_order_forms", key), ch.today)
                     for d in (ch.before, ch.after))
    for name, fields in FORM_ROWS.items():
        for found in row_breaks("", before, after, name, False, "", ch.written(*fields)):
            yield found._replace(shows=f"On the order form {key}: {found.shows}")


def order_form(ch: Change) -> Iterable[Break]:
    """SLP-14, OFC-1 to OFC-7: an order is booked for an account with an order form that is in order. A booked order
    names no form, so any such form of the account serves."""
    was, now = ch.record(ch.before, "sl_booked_orders"), ch.record(ch.after, "sl_booked_orders")
    if was.get("account_id") == now["account_id"]:
        return
    failing: list = []
    for form in ch.after["sl_order_forms"].values():
        if form["account_id"] == now["account_id"]:
            rows = [r for r in ask(order_form_check, ch.after, form, ch.today) if fails(r)]
            if not rows:
                return
            failing += [Break(r["rule"], f"On the order form {form['id']}: {r['sentence']}", "", ("AccountId",))
                        for r in rows]
    yield Break("SLP-14", "" if failing else f"The company holds no order form of {now['account_id']}.", "", ("AccountId",))
    yield from failing


# ------------------------------------------------------------------ which rules look at which object
OF_OBJECT: dict = {
    "Lead": (lead_source, lead_owner, lead_ready, lead_consent, lead_routing),
    "Account": (one_account,),
    "Contact": (deals_of_contact, forms_of_contact),
    "Opportunity": (deal_stage, deal_stage_fields, deal_close_date, deal_amount, deal_next_step, deal_owner,
                    deal_category, deal_reason),
    "OpportunityLineItem": (lambda ch: stage_fields(ch, ch.key),),  # RC-1; RC-3 is kept by the door itself
    "Quote": (quote_lines, quote_validity, quote_terms, quote_approver, quote_accepted, quote_forms, quote_deal),
    "QuoteLineItem": (quote_lines, quote_approved, quote_forms),
    "Order": (order_form,),
}
ON_DELETE: dict = {  # what a delete is asked: what other records of the company need
    "Contact": (deals_of_contact,), "Quote": (quote_deal,),
    "OpportunityLineItem": OF_OBJECT["OpportunityLineItem"], "QuoteLineItem": (quote_approved, quote_forms),
}


def breaks(ch: Change) -> list:
    """Every rule the change would break, in the order above."""
    looks = (ON_DELETE if ch.action == "delete" else OF_OBJECT).get(ch.name, ())
    found = [each for look in looks for each in look(ch)]
    order = [each for each in found if each.rules in ("RC-4", "RT-8, SLP-6", "SLP-6")]
    return order or found  # a stage or a state that is out of order is the whole matter: the rest follows from it


# ------------------------------------------------------------------ can the company still read the records?
READS: dict = {  # the company's own checks, by the record set they read a record of
    "sl_leads": (lead_check, routing), "sl_accounts": (duplicate_check, account_plan),
    "sl_opportunities": (record_check, deal_approval), "sl_quotes": (quote_check, discount_approval),
    "sl_order_forms": (order_form_check,),
}


def _around(data: dict, record_set: str, key: str) -> set:
    """The records whose checks read this one: itself, its account, the deals and the order forms it is in."""
    rec = data.get(record_set, {}).get(key)
    if rec is None:
        return set()
    out = {(record_set, key)}
    account, deal = rec.get("account_id"), rec.get("opportunity_id")
    if deal:
        out.add(("sl_opportunities", deal))
        account = account or data["sl_opportunities"].get(deal, {}).get("account_id")
    if account:
        out.add(("sl_accounts", account))
    if record_set == "sl_contacts":
        out |= {("sl_opportunities", k) for k, o in data["sl_opportunities"].items()
                if o["account_id"] == account and o["state"] == "open"}
    if record_set in ("sl_contacts", "sl_quotes"):
        out |= {("sl_order_forms", k) for k, f in data["sl_order_forms"].items()
                if key in (f["quote_id"], f["signed_by_contact_id"])}
    return out


def unreadable(before: dict, after: dict, changed: list, today: str) -> str:
    """The first check of the company that can no longer read a record the change touches, in one sentence, or ""."""
    near = sorted({pair for data in (before, after) for place in changed for pair in _around(data, *place)})
    for record_set, key in near:
        for check in READS.get(record_set, ()):
            fault = _fault(check, after, record_set, key, today)
            if fault and not _fault(check, before, record_set, key, today):
                return f"The company's {check.__name__.replace('_', ' ')} could not read {key} after this change: {fault}."
    return ""


def _fault(check: Callable, data: dict, record_set: str, key: str, today: str) -> str:
    rec = data[record_set].get(key)
    try:
        if rec is not None:
            check(data, rec, today)
    except Exception as failed:
        return f"{type(failed).__name__}: {failed}"
    return ""


# ------------------------------------------------------------------ what points at a record
POINTS_AT: dict = {  # object -> (record set, where the key stands in its records, what such a record is called)
    "Account": (
        ("sl_accounts", "parent_id", "subsidiary account"), ("sl_contacts", "account_id", "contact"),
        ("sl_opportunities", "account_id", "opportunity"), ("sl_quotes", "account_id", "quote"),
        ("sl_activities", "account_id", "activity"), ("sl_meeting_notes", "account_id", "meeting note"),
        ("sl_support_cases", "account_id", "case"), ("sl_booked_orders", "account_id", "booked order"),
        ("sl_order_forms", "account_id", "order form"), ("sl_subscriptions", "account_id", "subscription"),
        ("sl_references", "account_id", "customer reference"),
        ("sl_deal_registrations", "account_id", "deal registration"),
        ("mk_audience_accounts", "account_id", "audience account of marketing"),
        ("mk_company_signals", "account_id", "company signal of marketing"),
        ("mk_target_list", "account_id", "target of marketing"),
        ("mk_case_study_requests", "account_id", "case study request"),
        ("mk_proposal_requests", "account_id", "proposal request"),
        ("mk_content_briefs", "customer_account_id", "content brief"),
        ("mk_content_library", "customer_account_id", "content item"),
        ("mk_source_assets", "customer_account_id", "source asset")),
    "Opportunity": (
        ("sl_quotes", "opportunity_id", "quote"), ("sl_activities", "opportunity_id", "activity"),
        ("sl_calendar_meetings", "opportunity_id", "calendar meeting"),
        ("sl_meeting_notes", "opportunity_id", "meeting note"),
        ("sl_deal_approvals", "opportunity_id", "deal approval"),
        ("sl_request_documents", "opportunity_id", "request document"),
        ("sl_commission_statements", "lines.opportunity_id", "commission statement"),
        ("mk_battlecards", "sections.record_ids", "battlecard"),
        ("mk_campaigns", "source_of_opportunities", "campaign")),
    "Quote": (("sl_order_forms", "quote_id", "order form"), ("sl_deal_approvals", "quote_id", "deal approval")),
    "Contact": (("sl_opportunities", "primary_contact_id", "opportunity"),
                ("sl_order_forms", "signed_by_contact_id", "order form")),
}


def _held_at(value, path: list) -> Iterable:
    """The values at a path, through any list on the way."""
    if isinstance(value, list):
        for each in value:
            yield from _held_at(each, path)
    elif path and isinstance(value, dict):
        yield from _held_at(value.get(path[0]), path[1:])
    elif not path:
        yield value


def pointing_at(data: dict, name: str, key: str) -> list:
    """What points at a record: a phrase for each kind, with how many there are and up to five keys."""
    out = []
    for record_set, path, kind in POINTS_AT.get(name, ()):
        found = [k for k, rec in data.get(record_set, {}).items()
                 if (record_set, k) != ("sl_accounts", key) and key in _held_at(rec, path.split("."))]
        if found:
            more = f" and {len(found) - 5} more" if len(found) > 5 else ""
            out.append(f"{kind}: {len(found)} ({', '.join(found[:5])}{more})")
    return out
