"""Customer, part 2: accounts proposed for disconnection and the protection rules DR-1 to DR-4, added to the customer app.

For a proposal the system measures each rule: life support, a payment arrangement kept, a dispute open on the arrears,
and the notices with the days from the final notice to the proposed date. Nothing here disconnects anyone, sends a
notice or changes an account.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import long_date
from ..seed_customer_disconnection import NOTICE_DAYS

DRAFT_SETS = ("disconnection_review_drafts",)
ABOUT = ""  # what this part adds to the description of the customer system; a text here starts with a blank
MARK = Literal["clear", "protected", "notice short", "cannot be told"]
PROPOSAL = Literal["for the credit manager, no protection found", "for the credit manager, a protected customer",
                   "for the credit manager, a record to settle first", "for the credit manager, the notice falls short"]
STANDINGS = ("clear", "protected", "notice short", "cannot be told")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class ReviewRow(ForgivingModel):
    rule: str = Field(..., min_length=1, description="The id of the protection rule, DR-1 to DR-4.")
    what_the_records_show: str = Field(..., min_length=1, description="What the records show for the rule, in one line, as the system gave it.")
    source: str = Field("-", description="The proposal's id.")
    mark: MARK = Field(..., description="clear, protected, notice short or cannot be told.")


class DisconnectionReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each protection rule, DR-1 to DR-4, in order.")
    proposal: PROPOSAL = Field(..., description=(
        "for the credit manager, a protected customer: any rule protects. for the credit manager, a record to settle first: "
        "none protects and one cannot be told. for the credit manager, the notice falls short: the notices fall short. for "
        "the credit manager, no protection found: every rule clear. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the credit manager. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    prop_p = Path(..., description="The disconnection proposal's id, for example DCN-4199.")

    def proposal_or_404(proposal_id: str) -> dict:
        p = d().get("cu_disconnection_proposals", {}).get(proposal_id.strip().upper())
        if p is None:
            raise not_found("disconnection proposal", proposal_id, "The customer system holds no disconnection proposal with "
                                                                   "that id. Nothing else was looked up and nothing was saved.")
        return p

    def received(p: dict) -> dict:
        return {**{k: v for k, v in p.items() if k not in DRAFT_SETS},
                "drafts_on_file": {"disconnection_reviews": len(p.get("disconnection_review_drafts", []))}}

    def title(rid):
        return d().get("cu_disconnection_rules", {}).get(rid, {}).get("title", rid)

    def m(rid, standing, sentence, p):
        return {"rule": rid, "rule_title": title(rid), "standing": standing, "sentence": sentence, "source": p["id"]}

    def whole(p: dict) -> dict:
        items = []
        ls = p.get("life_support_registered")
        if ls is None:
            items.append(m("DR-1", "cannot be told", f"The life support register has not answered for {p['premises']}, so whether "
                                                     "the premises is registered for life support cannot be told.", p))
        elif ls:
            items.append(m("DR-1", "protected", f"{p['premises']} is registered for life support.", p))
        else:
            items.append(m("DR-1", "clear", f"{p['premises']} is not registered for life support.", p))
        a = p.get("payment_arrangement")
        if not a:
            items.append(m("DR-2", "clear", f"{p['id']} has no payment arrangement.", p))
        elif a["instalments_missed"]:
            items.append(m("DR-2", "clear", f"The payment arrangement agreed on {long_date(a['agreed_on'])} is broken: "
                                            f"{a['instalments_missed']} of {a['instalments_due']} instalments due were missed, "
                                            "and a broken arrangement protects nothing.", p))
        else:
            items.append(m("DR-2", "protected", f"The payment arrangement agreed on {long_date(a['agreed_on'])} is kept: none "
                                                f"of {a['instalments_due']} instalments due was missed.", p))
        dsp = p.get("dispute")
        if not dsp:
            items.append(m("DR-3", "clear", f"No dispute is held on the arrears of {p['id']}.", p))
        elif dsp["status"] == "open":
            items.append(m("DR-3", "protected", f"A dispute on the arrears is open since {long_date(dsp['opened_on'])}: {dsp['about']}.", p))
        else:
            items.append(m("DR-3", "clear", f"The dispute opened on {long_date(dsp['opened_on'])} is closed and protects nothing.", p))
        by_kind = {n["kind"]: n for n in p.get("notices", [])}
        when = p["proposed_disconnection_date"]
        rem, fin = by_kind.get("reminder"), by_kind.get("final notice")
        if not rem or not fin:
            missing = _join([k for k, n in (("reminder", rem), ("final notice", fin)) if not n])
            items.append(m("DR-4", "notice short", f"No {missing} was sent before the proposed date of {long_date(when)}.", p))
        else:
            gap = (date.fromisoformat(when) - date.fromisoformat(fin["sent_on"])).days
            text = (f"The reminder went on {long_date(rem['sent_on'])} and the final notice on {long_date(fin['sent_on'])}, "
                    f"{gap} days before the proposed date of {long_date(when)}; DR-4 asks for at least {NOTICE_DAYS} days.")
            items.append(m("DR-4", "clear" if gap >= NOTICE_DAYS else "notice short", text, p))
        by: dict = {}
        for x in items:
            by.setdefault(x["standing"], []).append(x["rule"])
        return {**received(p), "added_by_the_utility": {
            "arrears_sentence": (f"{p['account_holder']} at {p['premises']}, {p['customer_class']} {p['service']}, owes USD "
                                 f"{p['arrears_usd']:,.2f}, in arrears since {long_date(p['arrears_since'])}; proposed for "
                                 f"disconnection on {long_date(p['proposed_on'])} for {long_date(when)}."),
            "rule_measures": items,
            "standings_sentence": " ".join(f"{s[0].upper() + s[1:]}: {_join(by.get(s, []))}." for s in STANDINGS),
            "protections": by.get("protected", []),
            "cannot_be_told": by.get("cannot be told", []),
        }}

    @reg(app, "get", "/disconnection-proposals", "list_disconnection_proposals", "List the accounts proposed for disconnection",
         "List the accounts proposed for disconnection for arrears, as proposed: id, status, the account holder, the premises, "
         "the service, the arrears in USD, the notices sent and the proposed date. The list holds nothing worked out and no "
         "saved review: drafts_on_file only counts them.")
    def list_disconnection_proposals():
        items = [received(p) for p in d().get("cu_disconnection_proposals", {}).values()]
        return listing(items, sentence=f"Disconnection proposals listed: {len(items)}.")

    @reg(app, "get", "/disconnection-proposals/{proposal_id}", "get_disconnection_proposal",
         "Get one disconnection proposal with each protection rule measured",
         "Read one account proposed for disconnection, whole, in one call. First the proposal as made: the account holder, the "
         "premises, the service, the customer class, the arrears in USD and since when, the date proposed and the proposed "
         "disconnection date, the notices sent with their dates, whether the premises is registered for life support (empty "
         "where the register has not answered), any payment arrangement with the instalments due and missed, and any dispute "
         "on the arrears with its status. Then, under added_by_the_utility: a sentence on the arrears; rule_measures, one for "
         "each protection rule DR-1 to DR-4 in order, each with the rule, its title, a standing (clear, protected, notice "
         "short, cannot be told), a sentence and a source; a sentence that lists the rules by standing; the rules that "
         "protect; and the rules that cannot be told. DR-1: life support protects; a register that has not answered cannot be "
         "told. DR-2: an arrangement with no instalment missed protects; a broken one protects nothing. DR-3: an open dispute "
         "protects; a closed one does not. DR-4: a reminder and a final notice, the final notice at least 14 days before the "
         "proposed date, the days counted by the system. The read disconnects nobody and changes nothing. Saved reviews are "
         "not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_disconnection_proposal(proposal_id: str = prop_p):
        return whole(proposal_or_404(proposal_id))

    @reg(app, "get", "/disconnection-proposals/{proposal_id}/reviews", "list_disconnection_reviews",
         "List the reviews saved on a disconnection proposal",
         "Read every review saved on one disconnection proposal, oldest first, each with its version number, who wrote it and "
         "when, its rows (rule, what the records show, source, mark), its proposal and its summary. A saved review is a "
         "proposal for the credit manager, not a decision. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    def list_disconnection_reviews(proposal_id: str = prop_p):
        p = proposal_or_404(proposal_id)
        items = p.get("disconnection_review_drafts", [])
        return listing(items, proposal_id=p["id"], sentence=(f"{len(items)} saved review{'' if len(items) == 1 else 's'} on {p['id']}."
                                                             if items else f"No disconnection review is saved on {p['id']}."))

    @reg(app, "post", "/disconnection-proposals/{proposal_id}/reviews", "save_disconnection_review",
         "Save a review of a disconnection proposal for the credit manager (draft)",
         "Save the review of one disconnection proposal: one row for each protection rule, DR-1 to DR-4, each with what the "
         "records show, the source and a mark (clear, protected, notice short, cannot be told), then the proposal (for the "
         "credit manager, no protection found; a protected customer; a record to settle first; the notice falls short) and an "
         "optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions "
         "kept. It disconnects nobody, sends no notice and leaves the account and the proposal as they were. Refused with 422, "
         "and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the system "
         "does not hold answers 404 and nothing is saved.")
    def save_disconnection_review(body: DisconnectionReview, proposal_id: str = prop_p):
        p = proposal_or_404(proposal_id)
        rows = [r.model_dump() for r in body.rows]
        v = st.add_draft(p, "disconnection_review_drafts", {"proposal_id": p["id"], "rows": rows, "proposal": body.proposal,
                                                            "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "proposal_id": p["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {p['id']} as a draft. Nobody was disconnected."}
