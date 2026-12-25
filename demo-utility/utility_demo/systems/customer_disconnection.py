"""Customer, part 2: accounts proposed for disconnection and the protection rules DR-1 to DR-4, added to the customer app.

For a proposal the system measures each rule: life support, a payment arrangement kept, a dispute open on the arrears,
and the notices with the days from the final notice to the proposed date. One change is made in the name of the credit
manager: the decision on a proposal, which calls the same measures again. Nothing here disconnects anyone, sends a
notice or changes an account.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import is_working_day, long_date
from ..seed_customer_disconnection import NOTICE_DAYS
from . import decisions

DRAFT_SETS = ("disconnection_review_drafts",)
# What this part adds to the description of the customer system; a text here starts with a blank.
ABOUT = (" A proposal to disconnect an account is approved, given a later date or withdrawn as a change in the name of the credit "
         "manager; the decision cuts no supply off.")
DATE_AHEAD = 365  # a new date further ahead than this many days is taken for a slip of the pen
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


class DisconnectionDecision(decisions.ChangeRequest):
    decision: Literal["approve", "give a later date", "withdraw"] = Field(..., description=(
        "approve: the disconnection may go ahead on the proposed date. give a later date: it may go ahead on new_date and not "
        "before. withdraw: it does not go ahead."))
    decided_by: str = decisions.staff_field("the credit manager who decides", "customer")
    new_date: str | None = Field(None, description=(
        "The later date, YYYY-MM-DD: a working day after the proposed date, at least 14 days after the final notice. Required to "
        "give a later date, and sent with no other decision."))
    reasons: str | None = Field(None, description="Why the date is later or the proposal is withdrawn. Required for both; may be "
                                                  "left out for approve.")
    draft_version: int | None = Field(None, ge=1, description=(
        "The version of the saved review of the proposal this rests on, as the save returned it. Leave empty when it rests on none."))
    note: str | None = Field(None, description="A short note kept with the record. May be left out.")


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

    def standing_date(p: dict) -> str:
        """The date the disconnection stands for: the later date where one was given, else the proposed date."""
        return (p.get("decision") or {}).get("disconnection_date") or p["proposed_disconnection_date"]

    def measures_of(p: dict, when: str) -> list[dict]:
        """The measure of DR-1 to DR-4 for a disconnection on one date: what the read gives, and what a decision turns on."""
        named = "proposed date" if when == p["proposed_disconnection_date"] else "date"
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
        rem, fin = notices_of(p)
        if not rem or not fin:
            missing = _join([k for k, n in (("reminder", rem), ("final notice", fin)) if not n])
            items.append(m("DR-4", "notice short", f"No {missing} was sent before the {named} of {long_date(when)}.", p))
        else:
            gap = (date.fromisoformat(when) - date.fromisoformat(fin["sent_on"])).days
            text = (f"The reminder went on {long_date(rem['sent_on'])} and the final notice on {long_date(fin['sent_on'])}, "
                    f"{gap} days before the {named} of {long_date(when)}; DR-4 asks for at least {NOTICE_DAYS} days.")
            items.append(m("DR-4", "clear" if gap >= NOTICE_DAYS else "notice short", text, p))
        return items

    def notices_of(p: dict) -> tuple[dict | None, dict | None]:
        by_kind = {n["kind"]: n for n in p.get("notices", [])}
        return by_kind.get("reminder"), by_kind.get("final notice")

    def earliest_later_date(p: dict) -> str | None:
        """The first working day after the proposed date that keeps DR-4. None when a notice was never sent."""
        rem, fin = notices_of(p)
        if not rem or not fin:
            return None
        day = max(date.fromisoformat(fin["sent_on"]) + timedelta(days=NOTICE_DAYS),
                  date.fromisoformat(p["proposed_disconnection_date"]) + timedelta(days=1))
        while not is_working_day(day):
            day += timedelta(days=1)
        return day.isoformat()

    def decision_sentence(p: dict) -> str:
        made = p["decision"]
        day = long_date(made["disconnection_date"]) if made.get("disconnection_date") else ""
        what = {"approved": f"approved for {day}", "given a later date": f"given the later date of {day}"}.get(made["decision"], made["decision"])
        return f"{p['id']} is {what} by {made['name']}, {made['role']}, on {long_date(made['on'])}."

    def whole(p: dict) -> dict:
        items = measures_of(p, standing_date(p))
        by: dict = {}
        for x in items:
            by.setdefault(x["standing"], []).append(x["rule"])
        return {**received(p), "added_by_the_utility": {
            "arrears_sentence": (f"{p['account_holder']} at {p['premises']}, {p['customer_class']} {p['service']}, owes USD "
                                 f"{p['arrears_usd']:,.2f}, in arrears since {long_date(p['arrears_since'])}; proposed for "
                                 f"disconnection on {long_date(p['proposed_on'])} for "
                                 f"{long_date(p['proposed_disconnection_date'])}."),
            "rule_measures": items,
            "standings_sentence": " ".join(f"{s[0].upper() + s[1:]}: {_join(by.get(s, []))}." for s in STANDINGS),
            "protections": by.get("protected", []),
            "cannot_be_told": by.get("cannot be told", []),
            **({"decision_sentence": decision_sentence(p)} if p.get("decision") else {}),
        }}

    @reg(app, "get", "/disconnection-proposals", "list_disconnection_proposals", "List the accounts proposed for disconnection",
         "List the accounts proposed for disconnection for arrears, as proposed: id, status, the account holder, the premises, "
         "the service, the arrears in USD, the notices sent and the proposed date. The status is proposed, approved, given a later "
         "date or withdrawn; a proposal decided on also holds decision. The list holds nothing worked out and no "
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
         "on the arrears with its status. A proposal decided on also holds decision: approved, given a later date or withdrawn, with "
         "who decided, the role, the date, the date of the disconnection where it goes ahead, and the reasons given; "
         "decision_sentence then says so, and DR-4 is measured to the date the decision gives. Then, under added_by_the_utility: a sentence on the arrears; rule_measures, one for "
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
         "and nothing saved, when a mark or the proposal is not one of the words above, a rule is not DR-1 to DR-4, or no row "
         "is sent. An id the system does not hold answers 404 and nothing is saved.")
    def save_disconnection_review(body: DisconnectionReview, proposal_id: str = prop_p):
        p = proposal_or_404(proposal_id)
        rows = [r.model_dump() for r in body.rows]
        for r in rows:
            r["rule"] = r["rule"].strip().upper()
        bad = list(dict.fromkeys(r["rule"] for r in rows if r["rule"] not in d().get("cu_disconnection_rules", {})))
        if bad:
            raise HTTPException(422, f"The review names {_join(bad)}, which is not a protection rule. Use DR-1 to DR-4. Nothing was saved.")
        v = st.add_draft(p, "disconnection_review_drafts", {"proposal_id": p["id"], "rows": rows, "proposal": body.proposal,
                                                            "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "proposal_id": p["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {p['id']} as a draft. Nobody was disconnected."}

    @reg(app, "post", "/disconnection-proposals/{proposal_id}/decision", "decide_disconnection_proposal",
         "Approve a disconnection proposal, give it a later date or withdraw it (change)",
         "Record the decision of the credit manager on one disconnection proposal (AU-5). This is a change, made by a person and "
         "never by an agent. approve: the disconnection may go ahead on the proposed date. give a later date: it may go ahead on "
         "new_date and not before; this is the decision, and no second one follows it. withdraw: it does not go ahead. The status "
         "becomes approved, given a later date or withdrawn, and the proposal keeps the decision with who made it, the role, the "
         "utility date, the date of the disconnection where it goes ahead, the reasons, and the version of the saved review it "
         "rests on where one is given. It cuts no supply off, sends no notice and leaves the account and its arrears as they are. "
         "To approve or to give a later date, the system measures DR-1 to DR-4 as the read of the proposal does, DR-4 to the date "
         "asked for, and each must be clear. A proposal may be withdrawn whatever the measures say. The test of a working day is "
         "for a new date only: not a Saturday, not a Sunday and not a public holiday of Meridia. Refused, and nothing changed. "
         "With 404: the system does not hold the proposal, or does not hold the staff id. With 422: the decision is missing or is "
         "not one of the three; the staff id is missing or blank; a later date or a withdrawal is asked with no reasons; a later "
         "date is asked with no new_date, or new_date is not a date in the form YYYY-MM-DD, is more than 365 days after the "
         "utility date, or is sent with another decision; or a field is unknown or of the wrong form. With 409: the member of "
         "staff is not the credit manager; the proposal is already decided (AU-10); no saved review has the version given; the "
         "new date is not after the proposed date; a rule protects the household, cannot be told or finds the notice short, and "
         "the refusal gives each such rule with the system's sentence; or the new date is not a working day.")
    def decide_disconnection_proposal(body: DisconnectionDecision, proposal_id: str = prop_p):
        with st.lock:
            pid = proposal_id.strip().upper()
            p = d().get("cu_disconnection_proposals", {}).get(pid)
            if p is None:
                raise decisions.refused(404, f"No disconnection proposal with id {pid}. The customer system holds no disconnection "
                                             "proposal with that id.")
            later, withdraw = body.decision == "give a later date", body.decision == "withdraw"
            when = p["proposed_disconnection_date"]
            reasons = decisions.written(body.reasons)
            if later or withdraw:
                reasons = decisions.needed(body.reasons, f"{p['id']} is {'given a later date' if later else 'withdrawn'} with the "
                                                         "reasons, and no reasons are given.")
            if later:
                when = decisions.read_day(decisions.needed(body.new_date, "A later date is asked for and no new date is given."),
                                          "The new date")
                last = ctx.settings.utility_today + timedelta(days=DATE_AHEAD)
                if date.fromisoformat(when) > last:
                    raise decisions.refused(422, f"The new date of {long_date(when)} is more than {DATE_AHEAD} days after the utility date.")
            elif body.new_date is not None:
                raise decisions.refused(422, f"A new date goes with the decision to give a later date, and the decision sent is to "
                                             f"{body.decision}.")
            who = decisions.holder(st, body.decided_by, ("credit manager",))
            decisions.decided_once(p)
            review = decisions.saved_draft(p, "disconnection_review_drafts", body.draft_version, "review")
            if later and when <= p["proposed_disconnection_date"]:
                raise decisions.refused(409, f"The new date of {long_date(when)} is not after the proposed date of "
                                             f"{long_date(p['proposed_disconnection_date'])}.")
            if not withdraw:
                against = [x for x in measures_of(p, when) if x["standing"] != "clear"]
                earliest = earliest_later_date(p)
                hint = f" The first working day after the proposed date that keeps DR-4 is {long_date(earliest)}." if earliest else ""
                if against:
                    au5 = f" {decisions.rule(st, 'AU-5')['text']} (AU-5)" if any(x["standing"] == "protected" for x in against) else ""
                    raise decisions.refused(409, f"{p['id']} cannot be {'given that date' if later else 'approved'}. "
                                                 + " ".join(f"{x['rule']}, {x['standing']}: {x['sentence']}" for x in against) + au5
                                                 + (hint if {x["standing"] for x in against} == {"notice short"} else ""))
                if later and not is_working_day(date.fromisoformat(when)):
                    raise decisions.refused(409, f"{long_date(when)} is not a working day: it is a Saturday, a Sunday or a public "
                                                 f"holiday of Meridia, and a new date is a working day.{hint}")
            record = {"decision": "withdrawn" if withdraw else "given a later date" if later else "approved", **who}
            for name, value in (("disconnection_date", "" if withdraw else when), ("reasons", reasons),
                                ("note", decisions.written(body.note)), ("review_version", review and review["version"])):
                if value:
                    record[name] = value
            p["decision"] = record
            p["status"] = record["decision"]
            st.save()
            return {"applied": True, "kind": "change", "proposal_id": p["id"], "status": p["status"], "decision": record,
                    "message": f"{decision_sentence(p)} No supply was cut off and no notice was sent."}
