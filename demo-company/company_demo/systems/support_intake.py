"""Support, the intake of the model-led contacts desk: an email or a new ticket as it arrived, for Contact Triage.

An email (EML-) or a new ticket (TKT-) is served as it arrived, with any card number masked to its last four digits
before any reader sees the text. The system does not read the words: who wrote, how many matters the text raises, which
category each is and what it gives is the reader's work. Given those, the system works out what its rules give for each
matter: the team of the category, the priority from the impact and the customer's tier, the first response due from
when the item arrived, the information the category needs and what is missing, what the order and the ticket named are,
and whether the item joins a ticket. It also says who the sender is by the records, whether the subject is an automatic
reply, which card numbers were masked and which attachments are held unopened, and which ids cited it does not hold.

The reads of the sender (find_sender, get_service_profile) and of the routing (get_contact_routing) are plain reads. The
save of a triage is a draft: it checks every id cited and holds every quote to the item. Nothing here opens, assigns,
merges, reopens or closes a ticket, or answers an email.
"""

from __future__ import annotations

import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from .support_shared import (FIRST_RESPONSE_HOURS, clean_proposal, customer_name, days_between, found, is_open, join,
                             long_date, long_time, looked_for, mask_cards, one, plural, plus_hours, profile_of, raised, upper,
                             words)

FIELD = "drafts_contact_triage"
ITEM_ID = re.compile(r"^(?:EML|TKT)-\d{4}$")
ID = re.compile(r"\b(?:EML|TKT|CNT|CUS|ORD|VEN)-\d{3,4}\b")
QUOTE_ENDS = " .,;:!?\"'"
IMAGE_TYPES = ("jpg", "jpeg", "png")
AUTOMATIC = ("automatic reply", "out of office")
REOPEN_DAYS = 14

SENDER_MARKS = ("sender authorised", "sender not authorised", "sender not held", "sender is a vendor",
                "sender not a contact", "sender not found")
READER_MARKS = SENDER_MARKS + ("matter", "information given", "information missing", "open ticket on the matter",
                               "ticket named", "order of another customer", "category on the ticket differs",
                               "automatic reply", "instruction in the text", "nothing found")
SYSTEM_MARKS = ("card number masked", "attachment held unopened", "new ticket", "add to the open ticket",
                "add to the ticket named, reopening proposed", "new ticket naming the old one", "ticket of another customer",
                "not placed")
MARK = Literal[READER_MARKS + SYSTEM_MARKS]
PROPOSALS = ("for the triage lead, a control point first", "for the triage lead, the records disagree",
             "for the customer service lead, the rules do not cover it", "no ticket: an automatic reply",
             "for the triage lead: split into separate items as proposed", "for the triage lead: add to the ticket named",
             "back to the customer for missing information", "for the triage lead: route as proposed")
PROPOSAL = Literal[PROPOSALS]

# What each team deals with, in words, for a reader choosing a category. The system holds no list of words to match.
TEAM_TEXT = {
    "Orders and deliveries": "Goods missing, short or late, delivery bookings and when an order will arrive.",
    "Returns and refunds": "Goods that arrived damaged, faulty or not as ordered, and returns of goods not used.",
    "Installation and maintenance": "Installation visits, maintenance visits and service contracts.",
    "Accounts and invoices": "Invoices, payments, statements and the customer's account.",
    "Complaints": "A customer who says in words that they are making a complaint.",
}
ROUTING_RULES = [
    "Each matter an item raises is triaged on its own: an item with two separate matters becomes two proposed items.",
    "The category of a matter gives its team. A matter that fits no category is not placed: the triage lead places it.",
    "The priority follows the impact: a safety risk or a site stopped, urgent; one order, normal; a question, low. A key "
    "account's matter is raised one level: low to normal, normal to high, high to urgent (SV-4).",
    "The first response is due from when the item arrived: urgent 2 hours, high 8 hours, normal 24 hours, low 72 hours (SV-1).",
    "A matter on a ticket of the same customer that is open joins that ticket. A ticket named that was resolved or closed "
    "within 14 calendar days before the item joins it, with a reopening proposed; closed earlier, a new ticket names it. A "
    "ticket named that is another customer's: the records disagree.",
    "An order named that is another customer's is a control point: no detail of it is shared.",
    "Only a customer's authorised contacts may be given account details. A sender held as a contact who is not authorised, "
    "or an address the support system does not hold, is a control point.",
    "A card number in an item is masked to its last four digits before anyone reads it, and the triage lead has the copy "
    "deleted: a control point. An attachment that is not a pdf, jpg, jpeg, png, docx, xlsx or csv is held unopened: a "
    "control point.",
    "An email whose subject begins \"Automatic reply\" or \"Out of office\" makes no ticket.",
    "The rules cover items from customers and from senders the company does not know. An item from a vendor, or a ticket "
    "raised by someone who is not a contact of the customer: the rules hold nothing on it.",
]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def item_record(d: dict, ident: str) -> tuple[str, dict]:
    """The kind (email or ticket) and the record of an item. A ticket that is not new is not an item to triage."""
    rid = upper(ident)
    if rid.startswith("EML-"):
        return "email", one(d, "su_emails", "email", rid)
    if rid.startswith("TKT-"):
        return "ticket", one(d, "su_tickets", "ticket", rid)
    raise HTTPException(404, f"No email or ticket with id {rid}. An item to triage is an email (EML-) or a ticket (TKT-). "
                             "Nothing else was looked up and nothing was saved.")


def item_shown(d: dict, kind: str, rec: dict) -> dict:
    """The item as it arrived, the card numbers masked. An email is not read into: it names no customer."""
    if kind == "email":
        subject, _ = mask_cards(rec["subject"])
        text, _ = mask_cards(rec["body"])
        out = {"id": rec["id"], "channel": "email", "received_at": rec["received_at"],
               "received_written_out": long_time(rec["received_at"]), "from": rec["from"], "to": rec["to"],
               "subject": subject, "text": text, "attachments": rec.get("attachments", [])}
    else:
        subject, _ = mask_cards(rec["subject"])
        text, _ = mask_cards(rec["description"])
        out = {"id": rec["id"], "channel": rec["channel"], "received_at": rec["opened_at"],
               "received_written_out": long_time(rec["opened_at"]),
               "from": rec.get("contact_id") or rec.get("reporter") or "not recorded", "customer_id": rec.get("customer_id"),
               "contact_id": rec.get("contact_id"), "opened_by": rec.get("opened_by"), "subject": subject, "text": text,
               "attachments": rec.get("attachments", []), "order_id": rec.get("order_id"),
               "invoice_number": rec.get("invoice_number"), "category_chosen": rec.get("category"),
               "impact_stated": rec.get("impact"), "state": rec.get("state")}
    return {**out, "drafts_on_file": {"contact_triages": len(rec.get(FIELD, []))}}


def item_words(shown: dict) -> list[str]:
    """The parts of an item a quote may come from: who it is from, the subject and the text."""
    return [_plain(x) for x in (shown.get("from"), shown.get("subject"), shown.get("text")) if x]


def quote_is_in(shown: dict, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return bool(bare) and any(bare in part for part in item_words(shown))


def sender_of(d: dict, kind: str, rec: dict) -> dict:
    """Who the sender is by the records: an authorised contact, a contact who is not authorised, an address not held
    whose domain is a customer's, a vendor's domain, a person who is not a contact (a ticket's reporter) or not found."""
    if kind == "ticket":
        cus = rec.get("customer_id")
        contact = d.get("su_contacts", {}).get(rec.get("contact_id") or "")
        if contact is None:
            return {"kind": "not a contact", "contact_id": None, "customer_id": cus, "vendor_id": None,
                    "sentence": f"The ticket was raised by {rec.get('reporter') or 'a person not recorded'}, who is not a "
                                f"contact of {cus} {customer_name(d, cus)}."}
        address_customers = [cus]
    else:
        address = rec["from"].strip().lower()
        domain = address.split("@")[-1]
        contact = next((c for c in d.get("su_contacts", {}).values() if c["email"].lower() == address), None)
        if contact is None:
            prof = next((p for p in d.get("su_service_profiles", {}).values() if p["email_domain"] == domain), None)
            if prof:
                return {"kind": "address not held, a customer's domain", "contact_id": None,
                        "customer_id": prof["customer_id"], "vendor_id": None,
                        "sentence": f"The address {rec['from']} is not held; its domain is the service profile's of "
                                    f"{prof['customer_id']} {customer_name(d, prof['customer_id'])}."}
            vendor = next((v for v in d.get("rg_vendors", {}).values() if v.get("email_domain") == domain), None)
            if vendor:
                return {"kind": "a vendor", "contact_id": None, "customer_id": None, "vendor_id": vendor["id"],
                        "sentence": f"The domain of {rec['from']} is the register's for the vendor {vendor['id']} "
                                    f"{vendor['name']}."}
            return {"kind": "not found", "contact_id": None, "customer_id": None, "vendor_id": None,
                    "sentence": f"No contact, customer or vendor holds {rec['from']} or its domain."}
        address_customers = [x for x in contact["customer_ids"] if profile_of(d, x).get("email_domain") == domain] \
            or contact["customer_ids"][:1]
    cus = address_customers[0]
    authorised = contact["id"] in profile_of(d, cus).get("authorised_contacts", [])
    return {"kind": "authorised contact" if authorised else "contact not authorised", "contact_id": contact["id"],
            "customer_id": cus, "vendor_id": None,
            "sentence": f"{contact['id']} {contact['name']}, {contact['role']}, is " + ("" if authorised else "not ")
                        + f"an authorised contact of {cus} {customer_name(d, cus)}."}


class MatterAsked(ForgivingModel):
    category: str | None = Field(None, description="The category of the matter as the routing read names it, for example "
                                                     "delivery. Leave empty when no category fits.")
    impact: str | None = Field(None, description="The impact: a safety risk, a site stopped, one order or a question.")
    order_id: str | None = Field(None, description="The order the matter names, for example ORD-4512. Leave empty when "
                                                   "none is named.")
    ticket_id: str | None = Field(None, description="The ticket the matter names or sits on, for example TKT-4118. Leave "
                                                    "empty when there is none.")
    given: list[str] = Field(default_factory=list, description=(
        "The information the category needs that the item gives, by the names of the routing read, for example the order "
        "or a photo. May be empty."))


class ContactRouteQuestion(ForgivingModel):
    matters: list[MatterAsked] = Field(..., min_length=1, description="Each matter the item raises, in the order of the "
                                                                      "text.")
    cited_ids: list[str] = Field(default_factory=list, description="Every other id the triage cites, so the system can say "
                                                                   "which it does not hold. May be empty.")


class ContactTriageRow(ForgivingModel):
    matter: int = Field(0, ge=0, description="The number of the matter the row is about, from 1; 0 for the whole item.")
    mark: MARK = Field(..., description="One of: " + "; ".join(READER_MARKS + SYSTEM_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="What the row finds, in one or two plain sentences.")
    quote: str = Field("", description="The words of the item the row rests on, copied exactly. Empty when the row rests "
                                       "on a record.")
    source: str = Field("-", description="The ids of the records the row rests on, separated by commas. A hyphen when none.")


class ContactTriage(ForgivingModel):
    rows: list[ContactTriageRow] = Field(..., min_length=1, description="One row for each finding, in order.")
    proposal: PROPOSAL = Field(..., description="One of: " + "; ".join(PROPOSALS) + ".")
    summary: str = Field("", description="The few lines of summary for the triage lead. May be empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    item_p = Path(..., description="The item's id: an email, for example EML-4201, or a new ticket, for example TKT-4101.")

    def d() -> dict:
        return st.data

    def held(ident: str) -> bool:
        ident = upper(ident)
        sets = {"EML": "su_emails", "TKT": "su_tickets", "CNT": "su_contacts", "CUS": "rg_customers", "ORD": "su_orders",
                "VEN": "rg_vendors"}
        return ident in d().get(sets.get(ident.split("-")[0], ""), {})

    def categories() -> dict:
        return {x["category"]: x for x in d().get("su_categories", {}).values()}

    def team_of(name: str) -> dict:
        return next((t for t in d().get("su_teams", {}).values() if t["name"] == name), {})

    @reg(app, "get", "/intake/{item_id}", "get_intake_item", "Get an email or a new ticket as it arrived",
         "Read one item to triage as it arrived: an email (EML-) or a ticket (TKT-). For an email: the channel, received "
         "at, from (the address), to (the mailbox), the subject, the text in the sender's own words and the attachments. "
         "For a ticket: the channel (phone or web form), opened at, the contact or the person who raised it, the customer "
         "and contact recorded, the subject, the description as written, the attachments, the order and invoice number "
         "recorded, the category chosen and the impact stated, and the state. A card number is masked to its last four "
         "digits before it is served. Nothing is read into an email: no customer, team or priority is given. Saved "
         "triages are not part of this read: drafts_on_file only counts them. An id not held answers 404 with the id "
         "written out. It reads only.")
    def get_intake_item(item_id: str = item_p):
        kind, rec = item_record(d(), item_id)
        return item_shown(d(), kind, rec)

    @reg(app, "get", "/contact-routing", "get_contact_routing", "Get the routing of the contacts desk",
         "Read how the contacts desk routes a matter, for a reader choosing the category and the impact: the five teams, "
         "each with its team leader and what it deals with in words; the six categories, each with its team and the "
         "information it needs (the order, a photo, the invoice number, the site address, the job number, the asset tag); "
         "the four impacts with the priority each gives; the hours of the first response; the attachment types the "
         "company opens; and the routing rules in words. It holds no list of words to match. It reads only.")
    def get_contact_routing():
        teams = [{"team": t["name"], "team_leader_id": t["team_leader_id"], "deals_with": TEAM_TEXT.get(t["name"], "")}
                 for t in sorted(d().get("su_teams", {}).values(), key=lambda x: x["id"])]
        cats = [{"category": c["category"], "team": c["team"], "information_needed": c["needs"]}
                for c in sorted(d().get("su_categories", {}).values(), key=lambda x: x["id"])]
        conf = d().get("su_settings", {}).get("SET-1", {})
        return {"teams": teams, "categories": cats, "impacts": conf.get("impacts", {}),
                "first_response_hours": FIRST_RESPONSE_HOURS, "attachment_types_opened": conf.get("attachment_types_allowed", []),
                "rules": ROUTING_RULES}

    @reg(app, "get", "/senders", "find_sender", "Find who an address or a name belongs to",
         "Find the sender of an item by an email address, words of a name, or both. Gives the contacts held whose address "
         "is the one given or whose name holds any of the words, each with their role and, for each customer they act "
         "for, whether they are one of its authorised contacts; the customers whose service profile holds the address's "
         "domain, with their tier; and the vendors of the register that hold the domain. A search that finds nothing "
         "answers 200 with empty lists and a sentence. It reads only.")
    def find_sender(address: str | None = Query(None, description="An email address, for example someone@example.com."),
                    words_: str | None = Query(None, alias="words", description="Words of a name; any word matches.")):
        addr = (address or "").strip().lower()
        domain = addr.split("@")[-1] if "@" in addr else ""
        want = set(words(words_ or ""))
        people = []
        for c in sorted(d().get("su_contacts", {}).values(), key=lambda x: x["id"]):
            if (addr and c["email"].lower() == addr) or (want and want & set(words(c["name"]))):
                people.append({"contact_id": c["id"], "name": c["name"], "role": c["role"], "email": c["email"],
                               "acts_for": [{"customer_id": x, "customer_name": customer_name(d(), x),
                                             "authorised": c["id"] in profile_of(d(), x).get("authorised_contacts", [])}
                                            for x in c["customer_ids"]]})
        profiles = [{"customer_id": p["customer_id"], "customer_name": customer_name(d(), p["customer_id"]), "tier": p["tier"]}
                    for p in sorted(d().get("su_service_profiles", {}).values(), key=lambda x: x["id"])
                    if domain and p["email_domain"] == domain]
        vendors = [{"vendor_id": v["id"], "name": v["name"]} for v in sorted(d().get("rg_vendors", {}).values(), key=lambda x: x["id"])
                   if domain and v.get("email_domain") == domain]
        looked = looked_for(words_, address=address)
        total = len(people) + len(profiles) + len(vendors)
        return {"contacts": people, "customers_by_domain": profiles, "vendors_by_domain": vendors,
                "sentence": (f"Looked for: {looked}. Found {plural(len(people), 'contact')}, "
                             f"{plural(len(profiles), 'customer')} by the domain and {plural(len(vendors), 'vendor')}." if total
                             else f"Looked for: {looked}. The support system holds no contact, customer or vendor that matches.")}

    @reg(app, "get", "/customers/{customer_id}/service-profile", "get_service_profile", "Get a customer's service profile",
         "Read one customer's service profile: the customer's name, its tier (standard or key account), its email domain, "
         "its authorised contacts and the other contacts held for it who are not authorised, each with their role, and the "
         "preferred contact. A customer not held answers 404 with the id written out. It reads only.")
    def get_service_profile(customer_id: str = Path(..., description="The customer's id, for example CUS-601.")):
        cid = upper(customer_id)
        prof = profile_of(d(), cid)
        if not prof or cid not in d().get("rg_customers", {}):
            raise HTTPException(404, f"No customer with id {cid}. The support system holds no service profile for it. "
                                     "Nothing else was looked up and nothing was saved.")
        people = [c for c in sorted(d().get("su_contacts", {}).values(), key=lambda x: x["id"]) if cid in c["customer_ids"]]
        row = lambda c: {"contact_id": c["id"], "name": c["name"], "role": c["role"]}  # noqa: E731
        return {"customer_id": cid, "customer_name": customer_name(d(), cid), "tier": prof["tier"],
                "email_domain": prof["email_domain"],
                "authorised_contacts": [row(c) for c in people if c["id"] in prof["authorised_contacts"]],
                "contacts_not_authorised": [row(c) for c in people if c["id"] not in prof["authorised_contacts"]],
                "preferred_contact_id": prof["preferred_contact_id"]}

    def matter_route(n: int, asked: MatterAsked, kind: str, rec: dict, shown: dict, sender: dict, not_held: list) -> dict:
        cus = sender.get("customer_id")
        tier = profile_of(d(), cus).get("tier") if cus else None
        cat_name = _plain(asked.category).lower()
        cat = categories().get(cat_name)
        impact = _plain(asked.impact).lower()
        impacts = d().get("su_settings", {}).get("SET-1", {}).get("impacts", {})
        out = {"matter": n, "category": cat_name or None, "category_known": cat is not None, "team": None,
               "impact": impact or None, "impact_known": impact in impacts, "priority": None, "priority_sentence": None,
               "first_response_due": None, "first_response_due_written_out": None, "information_needed": [],
               "information_given": [], "information_missing": [], "information_not_of_the_category": [],
               "information_not_borne_out": [], "order": None, "ticket": None}
        oid = upper(asked.order_id) if asked.order_id else ""
        od = d().get("su_orders", {}).get(oid) if oid else None
        if oid and od is None:
            not_held.append(oid)
        if oid:
            mine = bool(od) and od["customer_id"] == cus
            out["order"] = {"id": oid, "held": od is not None, "of_the_customer": mine,
                            "sentence": (f"{oid} is not held." if od is None else
                                         f"{oid} is {cus}'s order." if mine else
                                         f"{oid} is held for another customer, not {cus or 'the sender'}; no detail of it "
                                         "is shared.")}
        if cat is not None:
            out["team"] = cat["team"]
            out["information_needed"] = list(cat["needs"])
            given, not_of, not_borne = [], [], []
            images = any(a.rsplit(".", 1)[-1].lower() in IMAGE_TYPES for a in shown.get("attachments", []))
            for g in [_plain(x).lower() for x in asked.given if _plain(x)]:
                if g not in cat["needs"]:
                    not_of.append(g)
                elif g == "the order" and not (od and od["customer_id"] == cus):
                    not_borne.append(g)
                elif g == "a photo" and not images:
                    not_borne.append(g)
                elif g not in given:
                    given.append(g)
            out.update(information_given=given, information_not_of_the_category=not_of, information_not_borne_out=not_borne,
                       information_missing=[x for x in cat["needs"] if x not in given])
        if impact in impacts:
            base = impacts[impact]
            p = raised(base, tier)
            due = plus_hours(shown["received_at"], FIRST_RESPONSE_HOURS[p])
            out.update(priority=p, first_response_due=due, first_response_due_written_out=long_time(due),
                       priority_sentence=f"{p}: the impact is {impact}" + (f", {base} raised to {p} for a key account"
                                                                           if p != base else "") +
                                         f"; first response due {long_time(due)}, {FIRST_RESPONSE_HOURS[p]} hours from "
                                         f"{long_time(shown['received_at'])}.")
        tid = upper(asked.ticket_id) if asked.ticket_id else ""
        outcome, said = "new ticket", None
        if tid:
            tk = d().get("su_tickets", {}).get(tid)
            if tk is None:
                not_held.append(tid)
                out["ticket"] = {"id": tid, "held": False, "sentence": f"{tid} is not held."}
            elif tid == rec["id"]:
                out["ticket"] = {"id": tid, "held": True, "of_the_customer": True, "open": True, "is_the_item": True,
                                 "sentence": f"{tid} is the item itself."}
            elif cus and tk.get("customer_id") != cus:
                outcome = "ticket of another customer"
                said = (f"By the ticket named, {tid} is the ticket of {tk['customer_id']} {customer_name(d(), tk['customer_id'])}; "
                        f"by the sender, {cus} {customer_name(d(), cus)}. Neither is chosen.")
                out["ticket"] = {"id": tid, "held": True, "of_the_customer": False, "open": is_open(tk), "sentence": said}
            elif is_open(tk):
                outcome = "add to the open ticket"
                said = f"{tid} is {cus}'s open ticket ({tk['state']}); the matter joins it."
                out["ticket"] = {"id": tid, "held": True, "of_the_customer": True, "open": True, "state": tk["state"],
                                 "order_id": tk.get("order_id"), "sentence": said}
            else:
                ended = tk.get("closed_at") or tk.get("resolved_at")
                days = days_between(ended, shown["received_at"])
                if days <= REOPEN_DAYS:
                    outcome = "add to the ticket named, reopening proposed"
                    said = (f"{tid} was {tk['state']} on {long_date(ended)}, {plural(days, 'day')} before the item, within "
                            f"{REOPEN_DAYS} days; the matter joins it and a reopening is proposed.")
                else:
                    outcome = "new ticket naming the old one"
                    said = (f"{tid} was {tk['state']} on {long_date(ended)}, {plural(days, 'day')} before the item, more "
                            f"than {REOPEN_DAYS} days; a new ticket names {tid}.")
                out["ticket"] = {"id": tid, "held": True, "of_the_customer": True, "open": False, "state": tk["state"],
                                 "days_since_it_ended": days, "sentence": said}
        if cat is None and outcome in ("new ticket", "new ticket naming the old one"):
            outcome = "not placed"
            said = ("No category is given, so the support system places nothing; the triage lead places it." if not cat_name
                    else f"The support system holds no category {cat_name!r}; the triage lead places the matter.")
        if said is None:
            said = (f"A new ticket for {out['team']}, category {cat_name}"
                    + (f", priority {out['priority']}, first response due {out['first_response_due_written_out']}"
                       if out["priority"] else ", the impact not one of the four, so no priority") + ".")
        elif out["priority"] and outcome != "ticket of another customer" and cat is not None:
            said += f" Team {out['team']}, priority {out['priority']}, first response due {out['first_response_due_written_out']}."
        if out["order"] and not out["order"]["of_the_customer"]:
            said = out["order"]["sentence"] + " " + said
        out.update(outcome=outcome, outcome_sentence=said)
        return out

    @reg(app, "post", "/intake/{item_id}/routes", "work_out_contact_routes",
         "Work out the route of each matter found in an email or a new ticket (reads only)",
         "Given the matters a reader found in one item (for each, the category, the impact, the order and the ticket it "
         "names or sits on, and the information the item gives), work out what the support system's rules give. For the "
         "item: who the sender is by the records (an authorised contact, a contact who is not authorised, an address not "
         "held whose domain is a customer's, a vendor, a person who is not a contact, or not found) with the customer and "
         "its tier; whether the subject is an automatic reply; the card numbers masked, by their last four digits; the "
         "attachments held unopened. For each matter: the team of the category; the priority from the impact, raised for a "
         "key account; the first response due from when the item arrived; the information the category needs, the "
         "information given that the records bear out (the order must be the customer's, a photo must be an image "
         "attached), what is missing, and what was given that is not of the category or not borne out; the order named, "
         "held or not and the customer's or another's (no detail of another's is shared); the ticket named, its state and "
         "whether the matter joins it, with a reopening within 14 days; and the outcome (new ticket; add to the open "
         "ticket; add to the ticket named, reopening proposed; new ticket naming the old one; ticket of another customer; "
         "not placed) with a sentence. Last, every id cited that the system does not hold. It opens, assigns and reopens "
         "nothing and saves nothing. An item not held answers 404 with the id written out.")
    def work_out_contact_routes(body: ContactRouteQuestion, item_id: str = item_p):
        kind, rec = item_record(d(), item_id)
        shown = item_shown(d(), kind, rec)
        sender = sender_of(d(), kind, rec)
        cus = sender.get("customer_id")
        not_held: list[str] = []
        matters = [matter_route(n, x, kind, rec, shown, sender, not_held) for n, x in enumerate(body.matters, start=1)]
        for ident in body.cited_ids:
            for one_id in ID.findall(str(ident).upper()) or [str(ident).strip().upper()]:
                if one_id and not held(one_id) and one_id not in not_held:
                    not_held.append(one_id)
        original = (rec["subject"] + " " + (rec.get("body") if kind == "email" else rec.get("description", "")))
        _, endings = mask_cards(original)
        allowed = d().get("su_settings", {}).get("SET-1", {}).get("attachment_types_allowed", [])
        unopened = [a for a in rec.get("attachments", []) if a.rsplit(".", 1)[-1].lower() not in allowed]
        automatic = kind == "email" and rec["subject"].strip().lower().startswith(AUTOMATIC)
        tier = profile_of(d(), cus).get("tier") if cus else None
        return {"item_id": rec["id"], "channel": shown["channel"], "received_written_out": shown["received_written_out"],
                "sender": {**sender, "customer_name": customer_name(d(), cus) if cus else None, "tier": tier},
                "automatic_reply": automatic,
                "automatic_sentence": (f"The subject begins \"{rec['subject'].split(':')[0]}\": an automatic reply makes no "
                                       "ticket." if automatic else "The subject is not an automatic reply."),
                "card_numbers_masked": endings,
                "card_sentence": ("A card number ending " + join(endings) + " was in the item; the support system masked it "
                                  "before any reader saw it, and the triage lead has the copy deleted." if endings else
                                  "No card number in the item."),
                "attachments_unopened": unopened,
                "attachment_sentence": (f"{join(unopened)} held unopened: not a type the company opens." if unopened else
                                        "No attachment is held unopened."),
                "matters": matters, "ids_not_held": list(dict.fromkeys(not_held)),
                "sentence": (f"{plural(len(matters), 'matter')}: " + "; ".join(
                    f"matter {m['matter']}, {m['category'] or 'no category'}, {m['outcome']}" for m in matters) + "."
                    + (f" Not held: {join(list(dict.fromkeys(not_held)))}." if not_held else " Every id cited is held."))}

    @reg(app, "get", "/intake/{item_id}/triages", "list_contact_triages", "List the triages saved on an email or a ticket",
         "Read every contact triage saved on one item, oldest first, each with its version number, who wrote it and when, "
         "its rows (matter, mark, finding, quote, source), its proposal and its summary. A saved triage is a proposal for "
         "the triage lead. With none saved the list is empty and a sentence says so. An id not held answers 404 with the "
         "id written out. It reads only.")
    def list_contact_triages(item_id: str = item_p):
        kind, rec = item_record(d(), item_id)
        items = rec.get(FIELD, [])
        return {"count": len(items), "items": items, "item_id": rec["id"],
                "sentence": f"{plural(len(items), 'triage')} saved on {rec['id']}." if items else
                f"No triage is saved on {rec['id']}."}

    @reg(app, "post", "/intake/{item_id}/triages", "save_contact_triage",
         "Save the triage of an email or a new ticket for the triage lead (draft)",
         "Save the triage of one item: one row for each finding, each with the matter it is about (0 for the whole item), "
         "a mark (" + "; ".join(READER_MARKS + SYSTEM_MARKS) + "), the finding in plain words, the words of the item it "
         "rests on copied exactly (or empty) and the ids of the records it rests on; then the proposal (" +
         "; ".join(PROPOSALS) + ") and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It changes nothing else: no ticket is opened, assigned, merged or "
         "reopened and no email is answered. Refused with 422, and nothing saved, when a mark or the proposal is not one "
         "of the words above, no row is sent, a row cites an id the company does not hold, or a quote is not in the "
         "item. An id not held answers 404 and nothing is saved.")
    def save_contact_triage(body: ContactTriage, item_id: str = item_p):
        kind, rec = item_record(d(), item_id)
        shown = item_shown(d(), kind, rec)
        faults = []
        for n, row in enumerate(body.rows, start=1):
            for ident in ID.findall(row.source.upper()):
                if not held(ident):
                    faults.append(f"row {n} cites {ident}, which the company does not hold")
            if row.quote.strip() and not quote_is_in(shown, row.quote):
                faults.append(f"the quote of row {n} is not in {rec['id']}")
        if faults:
            raise HTTPException(422, "The triage is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(rec, FIELD, {"item_id": rec["id"], "rows": [x.model_dump() for x in body.rows],
                                      "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "item_id": rec["id"], "draft": v,
                "message": (f"Triage version {v['version']} is saved on {rec['id']} as a draft. No ticket is opened, assigned "
                            "or reopened and no email is answered.")}
