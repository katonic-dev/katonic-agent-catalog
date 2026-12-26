"""Card processing: authorisations, how each one cleared, and the chargebacks raised with the card scheme."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import NameOrAgent, PersonName, PlainText
from ..seed_processing import BANK_ANSWERS_WITHIN_DAYS, MERCHANT_ANSWERS_WITHIN_DAYS, RAISE_WITHIN_DAYS
from ..store import now_iso
from .authority import credit_account, names_id, require, signed

KEY = "processing"
TITLE = "Card processing"
LINE = ("Card authorisations and how each one cleared, the chargebacks raised with the card scheme with their time limits and "
        "the merchant's evidence, the credit to a cardholder whose chargeback was won, and a check of them.")

CATEGORY = Literal["fraud", "authorisation", "processing_error", "consumer_dispute"]
OPEN_STAGES = ("raised", "represented", "pre_arbitration")
CREDIT_RULE = "MTB-AUTH-09"


class Point(BaseModel):
    evidence_id: str = Field(..., description="The piece of the merchant's evidence the point is about, for example CBK-5002-E1.")
    finding: str = Field(..., min_length=1, description="What that piece shows and whether it answers the reason of the chargeback, in a sentence.")


class Assessment(BaseModel):
    recommendation: Literal["accept_representment", "pre_arbitration"] = Field(
        ..., description="accept_representment: the merchant's evidence answers the reason, and the case closes for the merchant. "
                         "pre_arbitration: it does not, and the bank contests it.")
    points: list[Point] = Field(..., min_length=1, description="One point for each piece of evidence read.")
    summary: str = Field(..., min_length=1, description="The reasoning in plain sentences, with the ids, the amounts and the dates it rests on.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text. Default is agent.")


class Decision(BaseModel):
    decision: Literal["accept_representment", "pre_arbitration"] = Field(..., description="What the bank answers to the representment.")
    decided_by: PersonName = Field(..., description="The person who decides.")
    reason: str = Field(..., min_length=1, description="Why, in a sentence.")


class NewChargeback(BaseModel):
    dispute_id: str = Field(..., description="The open dispute of the cards system the chargeback is for, for example DSP-6002.")
    category: CATEGORY = Field(..., description="The category of the chargeback, as get_chargeback_rules gives them.")
    reason: str = Field(..., min_length=1, description="The reason in a few words, for example duplicate_processing or refund_not_given.")
    raised_by: PersonName = Field(..., description="The person who raises it.")


class CloseUnanswered(BaseModel):
    closed_by: PersonName = Field(..., description="The person who closes the case.")


class CardholderCredit(BaseModel):
    approved_by: PersonName = Field(..., description="The person who approves the credit, by name or staff id as list_bank_staff gives it.")
    note: PlainText = Field("", description="Optional note.")


def plus(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def days_between(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def deadlines(c: dict, today: str) -> dict:
    """The dates the scheme rules give for a chargeback, and where today stands against each."""
    out = {"raise_by": plus(c["transaction_date"], RAISE_WITHIN_DAYS),
           "raised_days_after_the_payment": days_between(c["transaction_date"], c["raised_on"]),
           "merchant_answers_by": plus(c["raised_on"], MERCHANT_ANSWERS_WITHIN_DAYS)}
    if c["represented_on"]:
        out["bank_answers_by"] = plus(c["represented_on"], BANK_ANSWERS_WITHIN_DAYS)
    waiting = "merchant_answers_by" if c["stage"] == "raised" else "bank_answers_by" if c["stage"] == "represented" else None
    if waiting:
        left = days_between(today, out[waiting])
        out.update(waiting_for="the merchant" if c["stage"] == "raised" else "the bank", days_left=left, passed=left < 0,
                   sentence=(f"{'The merchant' if c['stage'] == 'raised' else 'The bank'} has until {out[waiting]} to answer: "
                             + (f"{left} days from {today}." if left >= 0 else f"that was {-left} days before {today}.")))
    else:
        out.update(waiting_for=None, days_left=None, passed=False, sentence="Nothing is waited for: the case is closed or with the scheme.")
    return out


def credits_from_the_merchant(data: dict, c: dict) -> list[dict]:
    """The credits on the cardholder's account since the payment that name the merchant."""
    account = data["cards"][c["card_id"]]["account_id"]
    return [{k: x[k] for k in ("transaction_id", "date", "amount", "narrative")}
            for x in data["transactions"].values()
            if x["account_id"] == account and x["direction"] == "credit" and x["date"] >= c["transaction_date"]
            and c["merchant"].lower() in (x["counterparty"] + " " + x["narrative"]).lower()]


def words_of(response: dict) -> str:
    """What a complaint's response says of its redress, saved or sent."""
    return " ".join(response.get(k) or "" for k in ("response_text", "log_entry", "redress_description"))


def names_card_payment(data: dict, said: str, card_transaction_id: str) -> bool:
    """Whether a text names a card payment, by its own id or by the id of its chargeback."""
    ids = [card_transaction_id, *(c["chargeback_id"] for c in data["cp_chargebacks"].values() if c["card_transaction_id"] == card_transaction_id)]
    return names_id(said, *ids)


def bank_paid(data: dict, card_transaction_id: str) -> str:
    """How the bank already paid a card payment back to the cardholder, in a sentence, or an empty text when it did not."""
    t = data["card_transactions"][card_transaction_id]
    if t["status"] == "refunded":
        return f"Card payment {card_transaction_id} was already refunded under fraud case {t['refund']['case_id']}."
    for c in data["cp_chargebacks"].values():
        had = c.get("cardholder_credit")
        if had and c["card_transaction_id"] == card_transaction_id:
            return (f"Chargeback {c['chargeback_id']} of card payment {card_transaction_id} was already credited with {had['transaction_id']} on "
                    f"{had['approved_on']}: {c['currency']} {had['amount']:,.2f}.")
    return ""


def complaint_naming(data: dict, card_transaction_id: str, but: str = "") -> dict | None:
    """The answered complaint of the cardholder, other than the one of the id given, that credited a redress and names the card
    payment or its chargeback, or None."""
    customer = data["cards"][data["card_transactions"][card_transaction_id]["card_id"]]["customer_id"]
    for x in sorted(data["complaints"].values(), key=lambda x: x["complaint_id"]):
        sent = x.get("sent") or {}
        if x["complaint_id"] != but and x["customer_id"] == customer and sent.get("redress_amount", 0) > 0 \
                and names_card_payment(data, words_of(sent), card_transaction_id):
            return x
    return None


def complaint_paid(data: dict, card_transaction_id: str, but: str = "") -> str:
    """What complaint_naming finds, in a sentence, or an empty text."""
    x = complaint_naming(data, card_transaction_id, but)
    return "" if x is None else (f"Complaint {x['complaint_id']} names card payment {card_transaction_id} or its chargeback and was answered on "
                                 f"{x['sent']['sent_on']} with a redress of {x['sent']['redress_currency']} {x['sent']['redress_amount']:,.2f}.")


def left_by_the_redress(data: dict, c: dict, complaint: dict) -> str:
    """Why the redress of an answered complaint does not cover a won chargeback it names, in a sentence, or an empty text when
    it does. A refund of an entry pays that entry, and the rest is held against every won chargeback the answer names."""
    sent = complaint["sent"]
    paid = round(sent["redress_amount"] - sum(e["amount"] for e in sent.get("redress_entries", []) if e["type"] in ("fee_refund", "payment_refund")), 2)
    won = [x for x in data["cp_chargebacks"].values() if x["customer_id"] == c["customer_id"] and x["stage"] == "closed_for_cardholder"
           and not bank_paid(data, x["card_transaction_id"]) and names_card_payment(data, words_of(sent), x["card_transaction_id"])]
    total = round(sum(x["amount"] for x in won), 2)
    if sent["redress_currency"] == c["currency"] and paid >= total:
        return ""
    return (f"It pays {sent['redress_currency']} {paid:,.2f} towards the {c['currency']} {total:,.2f} of "
            f"{', '.join(sorted(x['chargeback_id'] for x in won))}. A person looks at what is still owed to the cardholder.")


def card_payments_already_paid(data: dict, complaint: dict, response: dict) -> list[str]:
    """Why the redress of a response would pay a card payment a second time: a sentence for each payment of this customer that
    the response names and that was already paid back."""
    said, mine = words_of(response), {k for k, c in data["cards"].items() if c["customer_id"] == complaint["customer_id"]}
    named = [k for k, t in data["card_transactions"].items() if t["card_id"] in mine and names_card_payment(data, said, k)]
    return [paid for paid in (bank_paid(data, k) or complaint_paid(data, k, complaint["complaint_id"]) for k in sorted(named)) if paid]


def findings(data: dict, today: str) -> list[dict]:
    out = []
    for a in sorted(data["cp_authorisations"].values(), key=lambda a: a["authorisation_id"]):
        if len(a["cleared_by"]) > 1:
            total = round(sum(data["card_transactions"][t]["amount"] for t in a["cleared_by"]), 2)
            out.append({"kind": "authorisation_cleared_twice", "record_ids": [a["authorisation_id"], *a["cleared_by"]], "amount": round(total - a["amount"], 2),
                        "sentence": f"Authorisation {a['authorisation_id']} of USD {a['amount']:,.2f} at {a['merchant']} was cleared by "
                                    f"{len(a['cleared_by'])} card payments, {' and '.join(a['cleared_by'])}, USD {total:,.2f} in all: "
                                    f"USD {total - a['amount']:,.2f} more than the cardholder approved."})
        hold = data["dep_holds"].get(a["hold_id"]) if a["hold_id"] else None
        if a["status"] == "expired" and hold and hold["status"] == "active":
            out.append({"kind": "authorisation_expired_hold_active", "record_ids": [a["authorisation_id"], hold["hold_id"]], "amount": hold["amount"],
                        "sentence": f"Authorisation {a['authorisation_id']} expired on {a['expires_on']} without being cleared, and its "
                                    f"hold {hold['hold_id']} of USD {hold['amount']:,.2f} on {hold['account_id']} is still active."})
    for c in sorted(data["cp_chargebacks"].values(), key=lambda c: c["chargeback_id"]):
        dl = deadlines(c, today)
        if c["stage"] == "raised" and dl["passed"]:
            out.append({"kind": "merchant_deadline_passed", "record_ids": [c["chargeback_id"]], "amount": c["amount"],
                        "sentence": f"Chargeback {c['chargeback_id']} was raised on {c['raised_on']} and no representment arrived by "
                                    f"{dl['merchant_answers_by']}, {-dl['days_left']} days before {today}. By rule CB-2 it stands, and "
                                    "the case is still open."})
        if c["stage"] == "represented" and dl["passed"]:
            out.append({"kind": "bank_deadline_passed", "record_ids": [c["chargeback_id"]], "amount": c["amount"],
                        "sentence": f"The representment on {c['chargeback_id']} was received on {c['represented_on']} and the bank did not "
                                    f"answer by {dl['bank_answers_by']}, {-dl['days_left']} days before {today}. By rule CB-3 the "
                                    "representment stands, and the bank can no longer contest it."})
        if c["stage"] == "closed_for_cardholder" and not bank_paid(data, c["card_transaction_id"]):
            x = complaint_naming(data, c["card_transaction_id"])
            left = left_by_the_redress(data, c, x) if x else ""
            if left or not x:
                closed = (f"Chargeback {c['chargeback_id']} closed for the cardholder on {c['decision']['decided_on']}, and its "
                          f"{c['currency']} {c['amount']:,.2f} has not been credited")
                out.append({"kind": "cardholder_not_credited", "record_ids": [c["chargeback_id"], *([x["complaint_id"]] if x else [])], "amount": c["amount"],
                            "sentence": f"{closed} in full. {complaint_paid(data, c['card_transaction_id'])} {left}" if x else
                                        f"{closed} to the cardholder's account."})
    return out


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds what happens to a card payment behind the card: the authorisation a merchant "
                                  "asked for, whether it was cleared, reversed, declined or left to expire, and the chargeback the bank "
                                  "raises with the card scheme when a customer disputes a payment. It works out every time limit of "
                                  "the scheme rules. An assessment of the merchant's evidence is a draft; raising a chargeback, "
                                  "answering a representment, closing an unanswered case and crediting the cardholder are changes "
                                  "for a named person.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.bank_today.isoformat()
    cbk_path = Path(..., description="Chargeback id, for example CBK-5002.")

    def case_or_404(chargeback_id: str) -> dict:
        c = d()["cp_chargebacks"].get(chargeback_id)
        if not c:
            raise not_found("chargeback", chargeback_id, "Use list_chargebacks to find ids.")
        return c

    def close_dispute_when_done(c: dict, by: str) -> dict | None:
        """Close the dispute a chargeback came from, once every payment of it was credited or lost to the merchant."""
        dispute = d()["disputes"].get(c["dispute_id"] or "")
        if not dispute or dispute["status"] != "open":
            return dispute
        cases = {x["card_transaction_id"]: x for x in d()["cp_chargebacks"].values() if x["dispute_id"] == dispute["dispute_id"]}
        if all(t in cases and (cases[t].get("cardholder_credit") or cases[t]["stage"] == "closed_for_merchant") for t in dispute["transaction_ids"]):
            dispute.update(status="closed", closed_on=today(), closed_by=by)
        return dispute

    # ---------------------------------------------------------------- authorisations
    @reg(app, "get", "/authorisations", "list_card_authorisations", "List card authorisations",
         "List card authorisations, newest first, optionally for one card or one status. An authorisation is the approval a "
         "merchant asks for before a payment: it sets the amount aside with a hold and books nothing. Each row has "
         "authorisation_id, card_id, account_id, amount, merchant, channel, date, time, status, expires_on, cleared_by (the card "
         "payments of the cards system that cleared it) and hold_id (the hold of the account servicing system). The statuses: "
         "pending (approved and not yet cleared), cleared, reversed (the merchant gave it up), expired (never cleared in 7 "
         "days) and declined (refused, with the reason in the note).")
    def list_card_authorisations(
            card_id: str | None = Query(None, description="Only authorisations on this card, for example CRD-2002."),
            status: Literal["pending", "cleared", "reversed", "expired", "declined"] | None = Query(None, description="Only authorisations with this status.")):
        rows = [a for a in d()["cp_authorisations"].values()
                if (card_id is None or a["card_id"] == card_id) and (status is None or a["status"] == status)]
        rows.sort(key=lambda a: (a["date"], a["time"], a["authorisation_id"]), reverse=True)
        return listing(rows, read_on=today())

    @reg(app, "get", "/authorisations/{authorisation_id}", "get_card_authorisation", "Get one card authorisation",
         "Read one authorisation with the card payments that cleared it, each with its amount, and the total cleared set "
         "beside the amount authorised. One authorisation is cleared by one card payment: two payments on one authorisation "
         "means the merchant cleared it twice.")
    def get_card_authorisation(authorisation_id: str = Path(..., description="Authorisation id, for example AUT-8005.")):
        a = d()["cp_authorisations"].get(authorisation_id)
        if not a:
            raise not_found("authorisation", authorisation_id, "Use list_card_authorisations to find ids.")
        pays = [{k: d()["card_transactions"][t][k] for k in ("card_transaction_id", "date", "time", "amount", "merchant")} for t in a["cleared_by"]]
        total = round(sum(p["amount"] for p in pays), 2)
        return {**a, "clearing_payments": pays, "total_cleared": total,
                "cleared_above_authorised": round(max(0.0, total - a["amount"]), 2) if pays else 0.0}

    # ---------------------------------------------------------------- chargebacks
    @reg(app, "get", "/rules", "get_chargeback_rules", "Get the card scheme's chargeback rules",
         "Read the rules of the card scheme for chargebacks, CB-1 to CB-5: the days to raise one, the days the merchant has to "
         "answer, the days the bank has to answer a representment, the four categories and what evidence must do. Quote a rule "
         "by its id. The time limits are also given as numbers.")
    def get_chargeback_rules():
        rows = sorted(d()["cp_rules"].values(), key=lambda r: r["rule_id"])
        return listing(rows, raise_within_days=RAISE_WITHIN_DAYS, merchant_answers_within_days=MERCHANT_ANSWERS_WITHIN_DAYS,
                       bank_answers_within_days=BANK_ANSWERS_WITHIN_DAYS)

    def row(c: dict) -> dict:
        dl = deadlines(c, today())
        return {**{k: c[k] for k in ("chargeback_id", "dispute_id", "card_id", "customer_id", "card_transaction_id", "merchant", "amount",
                                     "category", "reason", "stage", "raised_on", "represented_on")},
                "waiting_for": dl["waiting_for"], "days_left": dl["days_left"], "deadline_passed": dl["passed"]}

    @reg(app, "get", "/chargebacks", "list_chargebacks", "List chargebacks",
         "List chargebacks, optionally for one card or one stage. Each row has chargeback_id, the dispute of the cards system "
         "it came from where there is one, the card, the customer, the card payment, the merchant, the amount, the category, "
         "the reason, the stage, and who is waited for with the days left, worked out on the bank's date (a negative number "
         "means the time limit has passed). The stages: raised (waiting for the merchant), represented (the merchant answered, "
         "waiting for the bank), pre_arbitration (the bank contested the answer), closed_for_cardholder and "
         "closed_for_merchant.")
    def list_chargebacks(card_id: str | None = Query(None, description="Only chargebacks on this card, for example CRD-2010."),
                         stage: Literal["raised", "represented", "pre_arbitration", "closed_for_cardholder", "closed_for_merchant"] | None = Query(
                             None, description="Only chargebacks at this stage.")):
        rows = [row(c) for c in sorted(d()["cp_chargebacks"].values(), key=lambda c: c["chargeback_id"])
                if (card_id is None or c["card_id"] == card_id) and (stage is None or c["stage"] == stage)]
        return listing(rows, read_on=today())

    @reg(app, "get", "/chargebacks/{chargeback_id}", "get_chargeback", "Get one chargeback",
         "Read one chargeback whole: the card payment, what the customer said, the category and the reason, the stage, the "
         "events with their dates, the merchant's evidence (each piece with its id, kind and words), the decision once a "
         "person has made one, and cardholder_credit: who approved the credit to the cardholder and the entry that paid it, null "
         "until then. Under worked_out the bank gives the time limits of the scheme rules as dates with the days left, "
         "the authorisation of the payment with the amount authorised beside the amount cleared, and the credits from the "
         "merchant that reached the account since the payment, with their total: a refund the merchant says it sent is only "
         "in the records when it is listed there. A saved assessment is not part of this read: assessments_on_file gives the "
         "count.")
    def get_chargeback(chargeback_id: str = cbk_path):
        c = case_or_404(chargeback_id)
        t = d()["card_transactions"][c["card_transaction_id"]]
        auth = next((a for a in d()["cp_authorisations"].values() if c["card_transaction_id"] in a["cleared_by"]), None)
        account = d()["cards"][c["card_id"]]["account_id"]
        credits = credits_from_the_merchant(d(), c)
        worked = {"deadlines": deadlines(c, today()),
                  "authorisation": None if auth is None else {
                      "authorisation_id": auth["authorisation_id"], "amount_authorised": auth["amount"], "amount_cleared": t["amount"],
                      "card_payments_that_cleared_it": auth["cleared_by"], "channel": auth["channel"]},
                  "credits_from_the_merchant_since_the_payment": credits,
                  "credits_from_the_merchant_total": round(sum(x["amount"] for x in credits), 2), "account_id": account}
        return {**{k: v for k, v in c.items() if k != "assessments"}, "assessments_on_file": len(c["assessments"]),
                "worked_out": worked, "read_on": today()}

    @reg(app, "get", "/chargebacks/{chargeback_id}/assessments", "list_chargeback_assessments", "List the assessments saved on a chargeback",
         "Read every assessment of the merchant's evidence saved on one chargeback, each with its version number, who wrote it "
         "and when, the recommendation, the points and the summary. An assessment is somebody's draft and answers nothing to "
         "the scheme.")
    def list_chargeback_assessments(chargeback_id: str = cbk_path):
        return listing(case_or_404(chargeback_id)["assessments"], chargeback_id=chargeback_id)

    @reg(app, "post", "/chargebacks/{chargeback_id}/assessments", "save_chargeback_assessment", "Save an assessment of a representment (draft)",
         "Save an assessment of the merchant's evidence on a represented chargeback: a point for each piece of evidence, a "
         "summary and a recommendation, accept_representment or pre_arbitration. This is a draft: stored with who wrote it, a "
         "time and a version number, earlier versions kept. It answers nothing to the scheme and changes no stage: a person "
         "decides. Refused with 409 when the chargeback is not at the stage represented, and with 422 when a point names a "
         "piece of evidence the chargeback does not hold.")
    def save_chargeback_assessment(body: Assessment, chargeback_id: str = cbk_path):
        c = case_or_404(chargeback_id)
        if c["stage"] != "represented":
            raise conflict(f"Chargeback {chargeback_id} is at the stage {c['stage']}: there is no representment waiting for an answer. Nothing was saved.")
        held = {e["evidence_id"] for e in c["evidence"]}
        wrong = [p.evidence_id for p in body.points if p.evidence_id.strip().upper() not in held]
        if wrong:
            raise HTTPException(422, f"{', '.join(wrong)} is not evidence on {chargeback_id}. Its evidence is: {', '.join(sorted(held))}. Nothing was saved.")
        with st.lock:
            v = st.add_draft(c, "assessments", {"recommendation": body.recommendation, "points": [p.model_dump() for p in body.points],
                                                "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/chargebacks/{chargeback_id}/decision", "decide_chargeback_response", "Answer a representment (change)",
         "Answer the merchant's representment on one chargeback. This is a change and needs the name of the person who decides "
         "and the reason. accept_representment closes the case for the merchant, and closes the dispute of the cards system it came "
         "from when no other payment of it is waited for; pre_arbitration contests it. Refused with "
         "409, with the dates, and nothing changes, when the chargeback is not at the stage represented, and when the time the "
         "scheme gives the bank to answer has passed.")
    def decide_chargeback_response(body: Decision, chargeback_id: str = cbk_path):
        c = case_or_404(chargeback_id)
        with st.lock:
            if c["stage"] != "represented":
                raise conflict(f"Chargeback {chargeback_id} is at the stage {c['stage']}: there is no representment to answer. Nothing was changed.")
            dl = deadlines(c, today())
            if dl["passed"]:
                raise conflict(f"The representment on {chargeback_id} was received on {c['represented_on']} and the bank had until "
                               f"{dl['bank_answers_by']} to answer, {-dl['days_left']} days before {today()}. By rule CB-3 the "
                               "representment stands. Nothing was changed.")
            c["stage"] = "closed_for_merchant" if body.decision == "accept_representment" else "pre_arbitration"
            c["decision"] = {"decision": body.decision, "decided_by": body.decided_by, "reason": body.reason, "decided_on": today(),
                             "decided_at": now_iso()}
            c["events"].append({"date": today(), "event": body.decision, "by": body.decided_by, "note": body.reason})
            close_dispute_when_done(c, body.decided_by)
            st.save()
        return {"applied": True, "kind": "change", "chargeback": {k: v for k, v in c.items() if k != "assessments"}}

    @reg(app, "post", "/chargebacks/{chargeback_id}/close-unanswered", "close_unanswered_chargeback", "Close a chargeback that was not answered in time (change)",
         "Close one chargeback whose time limit passed with no answer. A raised chargeback the merchant did not answer closes for the "
         "cardholder (rule CB-2); a representment the bank did not answer closes for the merchant (rule CB-3), and closes the dispute of "
         "the cards system it came from when no other payment of it is waited for. This is a change and needs the name of the person who "
         "closes it. It moves no money: a chargeback closed for the cardholder is paid with credit_cardholder. Refused with 409, with the "
         "dates, and nothing changes, when the chargeback is at the stage pre_arbitration or closed, and when the time of the side that is "
         "waited for has not yet passed.")
    def close_unanswered_chargeback(body: CloseUnanswered, chargeback_id: str = cbk_path):
        c = case_or_404(chargeback_id)
        with st.lock:
            if c["stage"] not in ("raised", "represented"):
                raise conflict(f"Chargeback {chargeback_id} is at the stage {c['stage']}, not raised or represented: no answer is waited "
                               "for. Nothing was changed.")
            dl = deadlines(c, today())
            merchant_late = c["stage"] == "raised"
            last_day = dl["merchant_answers_by" if merchant_late else "bank_answers_by"]
            if not dl["passed"]:
                raise conflict(f"The {'merchant' if merchant_late else 'bank'} has until {last_day} to answer {chargeback_id}, {dl['days_left']} days "
                               f"from {today()}. Nothing was changed.")
            c["stage"] = "closed_for_cardholder" if merchant_late else "closed_for_merchant"
            c["decision"] = {"decision": "closed_unanswered", "decided_by": body.closed_by, "decided_on": today(), "decided_at": now_iso(),
                             "reason": f"No representment by {last_day} (rule CB-2)." if merchant_late else
                                       f"No answer of the bank to the representment by {last_day} (rule CB-3)."}
            c["events"].append({"date": today(), "event": c["stage"], "by": body.closed_by, "note": c["decision"]["reason"]})
            close_dispute_when_done(c, body.closed_by)
            st.save()
        return {"applied": True, "kind": "change", "chargeback": {k: v for k, v in c.items() if k != "assessments"}}

    @reg(app, "post", "/chargebacks/{chargeback_id}/cardholder-credit", "credit_cardholder", "Credit the cardholder for a chargeback won (change)",
         "Pay the amount of one chargeback that closed for the cardholder to the account of the card. This is a change and needs the name "
         "of the person who approves it: a person of the bank's register with the authority of MTB-AUTH-09 for the amount. The amount is the "
         "chargeback's own, so the call sends none, and the money goes to the account, never to the card: the answer gives the card with "
         "its status and block note. The dispute of the cards system the chargeback came from is closed when no other payment of it is "
         "waited for. Refused with 404 for an unknown chargeback, and with 409, and nothing changes, when the chargeback is not at the "
         "stage closed_for_cardholder; when it was already credited; when the card payment was already refunded by a fraud case, by the "
         "redress of an answered complaint that names it, or by the merchant with a credit that reached the account; when the account is "
         "not open or is held in another currency; and when the person is not on the register or has not the authority for the amount.")
    def credit_cardholder(body: CardholderCredit, chargeback_id: str = cbk_path):
        c = case_or_404(chargeback_id)
        with st.lock:
            if c["stage"] != "closed_for_cardholder":
                raise conflict(f"Chargeback {chargeback_id} is at the stage {c['stage']}. Only a chargeback closed for the cardholder is paid, "
                               "under rule CB-2. Nothing was changed.")
            paid = bank_paid(d(), c["card_transaction_id"]) or complaint_paid(d(), c["card_transaction_id"])
            if paid:
                raise conflict(f"{paid} Nothing was changed.")
            back = credits_from_the_merchant(d(), c)
            if back:
                raise conflict(f"{c['merchant']} already paid {c['currency']} {sum(x['amount'] for x in back):,.2f} to the account since the payment, with "
                               f"{', '.join(x['transaction_id'] for x in back)}. A person reads what it was for first. Nothing was changed.")
            card = d()["cards"][c["card_id"]]
            account = d()["accounts"][card["account_id"]]
            if account["currency"] != c["currency"]:
                raise conflict(f"Chargeback {chargeback_id} is in {c['currency']} and account {account['account_id']} is held in "
                               f"{account['currency']}. Nothing was changed.")
            person = require(d(), body.approved_by, CREDIT_RULE, amount=c["amount"], currency=c["currency"])
            entry = credit_account(st, card["account_id"], c["amount"], "chargeback_credit",
                                   f"Chargeback {chargeback_id} won, card payment {c['card_transaction_id']}")
            c["cardholder_credit"] = {"transaction_id": entry["transaction_id"], "account_id": card["account_id"], "amount": entry["amount"],
                                      "currency": entry["currency"], "note": body.note, **signed(st, person, "approved", CREDIT_RULE)}
            c["events"].append({"date": today(), "event": "cardholder_credited", "by": person["name"],
                                "note": f"{entry['currency']} {entry['amount']:,.2f} credited to {card['account_id']} with {entry['transaction_id']}."})
            dispute = close_dispute_when_done(c, person["name"])
            st.save()
        return {"applied": True, "kind": "change", "chargeback": {k: v for k, v in c.items() if k != "assessments"}, "credit": dict(entry),
                "balance_after": account["balance"],
                "card": {"card_id": card["card_id"], "status": card["status"], "block_note": card.get("block_note", "")},
                "dispute": None if dispute is None else {"dispute_id": dispute["dispute_id"], "status": dispute["status"]}}

    @reg(app, "post", "/chargebacks", "raise_chargeback", "Raise a chargeback for an open dispute (change)",
         "Raise a chargeback with the card scheme for one open dispute of the cards system. This is a change and needs the name "
         "of the person who raises it, the category and the reason. One chargeback is raised for each card payment of the "
         "dispute. Refused with 409, with the figures, and nothing changes, when the dispute is not open, when one of its "
         "payments already has a chargeback or was already refunded by a fraud case, and when a payment is older than the days rule CB-1 allows. Refused with 404 "
         "when the cards system has no such dispute.")
    def raise_chargeback(body: NewChargeback):
        did = body.dispute_id.strip().upper()
        dispute = d()["disputes"].get(did)
        if not dispute:
            raise not_found("dispute", did, "Use list_card_disputes of the cards system to find dispute ids.")
        with st.lock:
            if dispute["status"] != "open":
                raise conflict(f"Dispute {did} is {dispute['status']}, not open. Nothing was changed.")
            for tid in dispute["transaction_ids"]:
                had = next((c["chargeback_id"] for c in d()["cp_chargebacks"].values() if c["card_transaction_id"] == tid), None)
                if had:
                    raise conflict(f"Card payment {tid} of dispute {did} already has chargeback {had}. Nothing was changed.")
                t = d()["card_transactions"][tid]
                if t["status"] == "refunded":
                    raise conflict(f"Card payment {tid} of dispute {did} was already refunded under fraud case "
                                   f"{t['refund']['case_id']}. Nothing was changed.")
                age = days_between(t["date"], today())
                if age > RAISE_WITHIN_DAYS:
                    raise conflict(f"Card payment {tid} was made on {t['date']}, {age} days before {today()}. Rule CB-1 allows "
                                   f"{RAISE_WITHIN_DAYS} days. Nothing was changed.")
            made = []
            for tid in dispute["transaction_ids"]:
                t = d()["card_transactions"][tid]
                cid = st.next_free("chargeback", 5501, d()["cp_chargebacks"], lambda n: f"CBK-{n}")
                d()["cp_chargebacks"][cid] = {
                    "chargeback_id": cid, "dispute_id": did, "card_id": t["card_id"], "customer_id": dispute["customer_id"],
                    "card_transaction_id": tid, "merchant": t["merchant"], "amount": t["amount"], "currency": t["currency"],
                    "transaction_date": t["date"], "category": body.category, "reason": body.reason, "stage": "raised",
                    "raised_on": today(), "represented_on": None, "customer_said": dispute.get("note", ""), "evidence": [],
                    "events": [{"date": today(), "event": "raised", "by": body.raised_by,
                                "note": "Chargeback raised with the scheme for the card payment."}],
                    "assessments": [], "decision": None, "cardholder_credit": None}
                made.append(row(d()["cp_chargebacks"][cid]))
            st.save()
        return {"applied": True, "kind": "change", "chargebacks": made}

    # ---------------------------------------------------------------- the check
    @reg(app, "get", "/processing-check", "check_card_processing", "Check authorisations and chargeback time limits",
         "Go through every authorisation and every open chargeback as they stand now and list each finding with its kind, the "
         "ids of the records, the amount and a sentence. The kinds: authorisation_cleared_twice (one authorisation cleared by "
         "two card payments), authorisation_expired_hold_active (an authorisation that expired and whose hold in the account "
         "servicing system is still active), merchant_deadline_passed (a raised chargeback the merchant did not answer in "
         "time, which by rule CB-2 stands), bank_deadline_passed (a representment the bank did not answer in time, which "
         "by rule CB-3 stands) and cardholder_not_credited (a chargeback closed for the cardholder whose amount the bank did not pay to the "
         "account, by credit_cardholder, by a fraud case or by the redress of an answered complaint that names it; when that redress does not cover "
         "the chargeback the finding stays, and names the complaint and both amounts). It is worked out "
         "afresh on every call, so a finding goes when its record is put right. It "
         "saves nothing and changes nothing.")
    def check_card_processing():
        rows = findings(d(), today())
        by_kind: dict = {}
        for f in rows:
            by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
        return {"count": len(rows), "items": rows, "by_kind": by_kind, "read_on": today(), "saved": False}

    return app
