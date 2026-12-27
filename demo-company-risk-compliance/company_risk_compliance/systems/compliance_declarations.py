"""Compliance, the declarations part: the declaration rules RX-GC-1 to RX-GC-4, the customer list, the live tenders, the
gift, hospitality and conflict declarations, and the weekly reviews. One read gives the whole week: one line for each
declaration, with the other party as the vendor or customer list holds it, the value against the threshold, the
approval on file and any live tender that names the party as a bidder. Nothing here approves a declaration or reaches a
view about the person who made it.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_compliance_declarations import THRESHOLDS
from ..seed_register import named
from .shared import draft_operations, measure, plural, received_only, worked

MARKS = ("live tender", "missing approval", "over threshold", "within")
PROPOSALS = ("for the compliance officer, a declaration names a bidder in a live tender: tell the tender's owner",
             "for the compliance officer, ask the declarant's manager to approve or decline each declaration missing "
             "approval",
             "for the compliance officer, check the declarations over threshold against their approvals",
             "for the compliance officer, every declaration of the week is within threshold: nothing to raise")
DRAFTS = {"review_drafts": "declaration_reviews"}


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    def week_or_404(ident: str) -> dict:
        r = d().get("cp_declaration_weeks", {}).get(ident.strip().upper())
        if r is None:
            raise not_found("declaration week", ident.strip().upper(),
                            "The compliance system holds no week of declarations with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return r

    def party_of(g: dict) -> str:
        p = g["party"]
        if p in d()["tp_parties"]:
            return f"{p} {d()['tp_parties'][p]['name']}, a third party of the vendor master"
        if p in d()["cp_customers"]:
            return f"{p} {d()['cp_customers'][p]['name']}, a customer"
        return f"{p}, on neither the vendor nor the customer list"

    def live_tenders(party: str) -> list:
        today = st.settings.company_today.isoformat()
        return [t for t in sorted(d()["cp_tenders"].values(), key=lambda t: t["id"])
                if party in t["bidder_ids"] and t["closes_on"] >= today]

    def one(g: dict) -> dict:
        declarant = named(d(), g["declarant_id"])
        if g["kind"] == "conflict":
            head = f"A conflict of interest declared by {declarant} on {long_date(g['declared_on'])}, about " \
                   f"{party_of(g)}: {g['what']}"
            over = True
            value = " A conflict needs the manager's approval whatever its value."
        else:
            limit = THRESHOLDS[g["kind"]]
            head = (f"{g['kind'].capitalize()} {g['direction']} by {declarant} on {long_date(g['declared_on'])}, "
                    f"{'from' if g['direction'] == 'received' else 'to'} {party_of(g)}: {g['what']}")
            over = g["value_usd"] > limit
            value = (f" USD {g['value_usd']:,}, over the threshold of USD {limit} (RX-GC-1)." if over else
                     f" USD {g['value_usd']:,}, " + ("at" if g["value_usd"] == limit else "within") +
                     f" the threshold of USD {limit}, so not over it (RX-GC-1).")
        made = g.get("decision")  # by a change of the decisions part, which writes approved_by when it approves
        refused = made and made["decision"] == "refuse"
        approval = (f" Approved by {named(d(), g['approved_by'])}." if g["approved_by"] else
                    f" Refused by {named(d(), made['decided_by'])} on {long_date(made['decided_on'])} (RX-GC-2)." if refused else
                    " No approval is on file" + (" (RX-GC-2)." if over else ", and none is needed."))
        cash = " It is recorded as cash or a cash equivalent." if g.get("cash_equivalent") else ""
        text = head + value + cash + approval
        tenders = live_tenders(g["party"])
        if tenders:
            t = tenders[0]
            return measure(g["id"], g["kind"], "live tender",
                           f"{text} {g['party']} is a bidder in the live tender {t['id']}, {t['title']}, which closes on "
                           f"{long_date(t['closes_on'])} (RX-GC-3).", g["id"])
        if over and not g["approved_by"] and not refused:
            return measure(g["id"], g["kind"], "missing approval", text, g["id"])
        if over:
            return measure(g["id"], g["kind"], "over threshold", text, g["id"])
        return measure(g["id"], g["kind"], "within", text, g["id"])

    def whole(r: dict) -> dict:
        measures = [one(d()["cp_declarations"][g]) for g in r["declaration_ids"]]
        count = {m: sum(1 for x in measures if x["standing"] == m) for m in MARKS}
        today = st.settings.company_today.isoformat()
        live = [t for t in sorted(d()["cp_tenders"].values(), key=lambda t: t["id"]) if t["closes_on"] >= today]
        facts = [("week ending", long_date(r["week_ending"])), ("declarations", str(len(measures))),
                 ("naming a bidder in a live tender", str(count["live tender"]) if count["live tender"] else "none"),
                 ("missing approval", str(count["missing approval"]) if count["missing approval"] else "none"),
                 ("live tenders", "; ".join(f"{t['id']} {t['title']}" for t in live) or "none"),
                 ("status", r["status"])]
        made = [{"declaration_id": g, **d()["cp_declarations"][g]["decision"]} for g in r["declaration_ids"]
                if d()["cp_declarations"][g].get("decision")]
        return {**received_only(r, DRAFTS), **({"decisions": made} if made else {}), "added_by_the_company": worked(
            long_date(today), facts, measures,
            decision_note="The system approves no declaration and reaches no view about the person who made one: the "
                          "compliance officer and the declarant's manager decide.")}

    @reg(app, "get", "/declarations/rules", "get_declaration_rules", "Get the declaration rules",
         "Read the declaration rules RX-GC-1 to RX-GC-4, each with its id, title and words: the thresholds, the "
         "approval, the live tenders, and that no view is reached about a person. It judges no declaration.")
    def get_declaration_rules():
        return listing(list(d().get("cp_declaration_rules", {}).values()),
                       sentence="The declaration rules are RX-GC-1 to RX-GC-4.")

    @reg(app, "get", "/tenders", "list_tenders", "List the tenders",
         "List the company's tenders: id, title, the bidders (bidder_ids, third parties of the vendor master) and the "
         "day it closes (closes_on). A tender is live until it closes. No filter. It reads only.")
    def list_tenders():
        items = list(d().get("cp_tenders", {}).values())
        return listing(items, sentence=f"The compliance system holds {plural(len(items), 'tender')}.")

    @reg(app, "get", "/customers", "list_customers", "List the customers",
         "List the customer list: id and name. No filter. It reads only.")
    def list_customers():
        items = list(d().get("cp_customers", {}).values())
        return listing(items, sentence=f"The customer list holds {plural(len(items), 'customer')}.")

    wid_p = Path(..., description="The declaration week's id, for example RXGW-9101.")

    @reg(app, "get", "/declaration-weeks/{declaration_week_id}/review", "get_declaration_week_review",
         "Get one week of declarations with every declaration measured",
         "Read one week of gift, hospitality and conflict declarations whole, in one call, with every declaration "
         "measured. First the week as gathered: the week's end and its declarations, and, once decide_declaration has decided on "
         "one of them, decisions, a list with each decision, its declaration_id and its reason. Then, under added_by_the_company: "
         "the day of the review; the facts the reply opens with (week ending, declarations, naming a bidder in a live "
         "tender, missing approval, live tenders, status); and measures, one for each declaration in the week's order, "
         "each with a standing in the words of the marks (live tender, missing approval, over threshold, within), a "
         "sentence with the declarant, the other party as the vendor or customer list holds it, the value against the "
         "threshold, whether it is recorded as cash or a cash equivalent, the approval on file or the "
         "manager's refusal, and any live tender, and a source. A value at the "
         "threshold is not over it, and a closed tender is not live. The read reaches no view about any person and "
         "changes nothing. An id the "
         "system does not hold answers 404 with the id written out.")
    def get_declaration_week_review(declaration_week_id: str = wid_p):
        return whole(week_or_404(declaration_week_id))

    draft_operations(app, st, path="/declaration-weeks/{declaration_week_id}/drafts", id_name="declaration_week_id",
                     id_example="RXGW-9101", record_or_404=week_or_404, field="review_drafts",
                     label="declaration_reviews", what="declaration review", list_op="list_declaration_reviews",
                     save_op="save_declaration_review", for_whom="compliance officer", marks=MARKS, proposals=PROPOSALS,
                     item_words="a declaration of the week", model_name="DeclarationReview",
                     unchanged="The declarations, the lists and the tenders are unchanged; no declaration is approved.")
