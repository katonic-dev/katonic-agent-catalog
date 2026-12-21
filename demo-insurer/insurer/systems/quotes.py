"""Quoting: the product model, the rating tables, and a quote from draft through rating, referral and binding to an issued policy."""

from __future__ import annotations

from ..company import C

from datetime import date, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..seed_quotes import PRODUCTS, START_WITHIN_DAYS, VALID_DAYS, policy_from, problems, rate

KEY = "quotes"
TITLE = "Quoting and new business"
LINE = ("The product model and the rating tables, and each quote from draft through rating, referral to an underwriter and "
        "binding to an issued policy.")

QUOTE = Path(..., description="Quote id, for example QTE-3101.")


class NewQuote(ForgivingModel):
    product: Literal["private_motor", "home"] = Field(..., description="The product quoted for.")
    applicant_name: str = Field(..., min_length=1, description="The person who asks for the quote.")
    applicant_address: str = Field(..., min_length=1, description="Their address. For home, the home to be insured.")
    risk: dict = Field(..., description="The risk, with the fields get_product_model lists for the product.")
    created_by: str = Field(..., min_length=1, description="The person who records the quote.")


class By(ForgivingModel):
    by: str = Field(..., min_length=1, description="The person who does this.")


class Referral(ForgivingModel):
    decision: Literal["approved", "declined"] = Field(..., description="approved: the quote may be bound. declined: it may not.")
    reason: str = Field(..., min_length=1, description="Why, in a sentence.")
    underwriter: str = Field(..., min_length=1, description="The underwriter who decides.")


class Bind(ForgivingModel):
    start_date: date = Field(..., description="The day cover starts, as YYYY-MM-DD.")
    accepted_by: str = Field(..., min_length=1, description="The applicant who accepts the quote.")
    by: str = Field(..., min_length=1, description="The person who binds the quote.")


class Recommendation(ForgivingModel):
    recommendation: str = Field(..., min_length=1, description="What should happen to the quote, with the rule numbers and the figures of calculate_quote_premium.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


def measure(q: dict, today: date) -> dict:
    """Where a quote stands on a date: what the tables give now, whether it has expired, and the one next step."""
    now = rate(q["product"], q["risk"], today)
    expired = q["status"] == "quoted" and q["valid_until"] < today.isoformat()
    differs = q["status"] in ("quoted", "referred") and now["premium"] is not None and q["premium"] != now["premium"]
    if q["status"] == "draft":
        step, why = (("complete_the_risk", " ".join(now["problems"])) if not now["can_be_rated"] else
                     ("rate_quote", "The risk is complete and has not been rated."))
    elif q["status"] == "referred":
        step, why = "decide_quote_referral", "An underwriter decides: " + " ".join(f"{r}." for r in q["referral_reasons"])
    elif q["status"] == "quoted":
        step, why = (("rate_quote", f"QR-6: the quote was valid until {q['valid_until']}.") if expired else
                     ("rate_quote", f"QR-9: the quote holds {C.n(q['premium'], 2)} and the tables give {C.n(now['premium'], 2)}.") if differs else
                     ("bind_quote", f"The quote is valid until {q['valid_until']}."))
    elif q["status"] == "bound":
        step, why = "issue_policy_from_quote", f"Bound to start on {q['bound']['start_date']}."
    else:
        step, why = "none", f"The quote is {q['status']}."
    return {"expired": expired, "days_left_valid": (date.fromisoformat(q["valid_until"]) - today).days if q["status"] == "quoted" else None,
            "premium_by_the_tables_now": now["premium"], "stored_premium_differs": differs, "next_step": step, "reason": why}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description=f"Simulated. New business at {C.name} for private motor and home: what a risk "
                                  "must say, the rating tables and rules QR-1 to QR-9, and each quote. A quote is a draft, then "
                                  "rated and so quoted, referred or declined, then bound, then issued as a policy of the policy "
                                  "system. The system works out every premium. Each step is a change for a named person; a "
                                  "recommendation is a draft.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today

    def quote(quote_id: str) -> dict:
        q = d()["qt_quotes"].get(quote_id)
        if not q:
            raise not_found("quote", quote_id, "Use list_quotes to find ids.")
        return q

    def log(q: dict, step: str, by: str, **more) -> None:
        q["history"].append({"step": step, "on": today().isoformat(), "by": {"name": by}, **more})

    def view(q: dict) -> dict:
        return {k: v for k, v in q.items() if k != "recommendation_drafts"} | measure(q, today()) | {"drafts_saved": len(q["recommendation_drafts"])}

    @reg(app, "get", "/products/{product}", "get_product_model", "Get what a risk must say for a product",
         "Read the product model of private_motor or home: the wording it is sold on, the length of the period, and each field a "
         "risk must have with its type, the choices allowed and what it means. create_quote refuses a field that is not listed.")
    def get_product_model(product: str = Path(..., description="private_motor or home.")):
        if product not in PRODUCTS:
            raise not_found("product", product, "The products are private_motor and home.")
        return d()["qt_products"][f"TMI-QTE-PM-{product}"]

    @reg(app, "get", "/rating", "get_rating_tables", "Get the rating tables and the quoting rules",
         "Read the rating tables: the base premium of each product, every factor with its values, the minimum premium, and the "
         "rules QR-1 to QR-9 that say what is referred, what is declined, how long a quote is valid and when cover may start. "
         "calculate_quote_premium applies them; quote the rule number it gives.")
    def get_rating_tables():
        return d()["qt_tables"]["TMI-QTE-RT-1"]

    @reg(app, "get", "/quotes", "list_quotes", "List the quotes",
         "List the quotes: the id, the product, the applicant, the status (draft, quoted, referred, declined, bound or issued), "
         "the premium held, the date it is valid until, whether it has expired, and the one next step. Filter by status.")
    def list_quotes(status: str | None = Query(None, description="Only quotes with this status, for example referred.")):
        rows = [{k: q[k] for k in ("quote_id", "product", "applicant", "status", "premium", "valid_until", "policy_id")}
                | {k: v for k, v in measure(q, today()).items() if k in ("expired", "next_step")}
                for q in d()["qt_quotes"].values() if status is None or q["status"] == status]
        return listing(rows)

    @reg(app, "get", "/quotes/{quote_id}", "get_quote", "Get one quote",
         "Read one quote: the applicant, the risk, the status, the premium held with the factors it was rated on, the reasons it "
         "was referred and the underwriter's decision, the binding, the policy issued, and the steps taken with who took them. "
         "The system adds whether the quote has expired, the days it is still valid, the premium the tables give now, whether "
         "the premium held differs from it, and the one next step with its reason.")
    def get_quote(quote_id: str = QUOTE):
        return view(quote(quote_id))

    @reg(app, "get", "/quotes/{quote_id}/premium", "calculate_quote_premium", "Work out the premium of a quote",
         "Work out what the tables give for the risk of one quote on the insurer date: whether the risk can be rated and what is "
         "missing if not, the base premium, every factor with the value it was read from, the premium, the working line by line, "
         "and the rules that refer or decline the risk. Use these figures and work out nothing yourself. It saves nothing and "
         "does not change the quote: rate_quote does.")
    def calculate_quote_premium(quote_id: str = QUOTE):
        q = quote(quote_id)
        return {"quote_id": quote_id, "premium_held": q["premium"], **rate(q["product"], q["risk"], today()), "as_at": today().isoformat(), "saved": False}

    @reg(app, "post", "/quotes", "create_quote", "Record a new quote as a draft (change)",
         "Record a quote for an applicant and a risk. This is a change and needs the name of the person who records it. Refused "
         "with 409 when the risk has a field the product does not have or a value that is not allowed: the answer lists each "
         "problem. A risk with a field missing is accepted as a draft and cannot be rated until it is complete. The quote starts "
         "as a draft with no premium. The risk of a quote is not edited afterwards: record a new quote.")
    def create_quote(body: NewQuote):
        wrong = [p for p in problems(body.product, body.risk) if "is missing" not in p]
        if wrong:
            raise conflict("The risk cannot be recorded. " + " ".join(wrong) + " Nothing was saved.")
        with st.lock:
            qid = st.next_free("quote", 3201, d()["qt_quotes"], lambda k: f"QTE-{k}")
            q = {"quote_id": qid, "product": body.product, "applicant": {"name": body.applicant_name, "address": body.applicant_address},
                 "risk": dict(body.risk), "status": "draft", "created_on": today().isoformat(), "rated_on": None, "valid_until": None,
                 "premium": None, "rating": None, "referral_reasons": [], "referral": None, "bound": None, "policy_id": None,
                 "recommendation_drafts": [], "history": [], "currency": C.currency}
            log(q, "created", body.created_by)
            d()["qt_quotes"][qid] = q
            st.save()
        return {"applied": True, "kind": "change", "quote": view(q)}

    @reg(app, "post", "/quotes/{quote_id}/rate", "rate_quote", "Rate a quote (change)",
         "Rate a draft quote, or rate a quoted one again. This is a change and needs the name of the person who does it. The "
         "system works out the premium and sets the status: declined when a rule declines the risk, referred when a rule refers "
         "it and no underwriter has approved it, quoted otherwise. The quote is then valid for 30 days. Refused with 409 when "
         "the risk is not complete, with what is missing, and when the quote is referred, declined, bound or issued.")
    def rate_quote(body: By, quote_id: str = QUOTE):
        q = quote(quote_id)
        if q["status"] not in ("draft", "quoted"):
            raise conflict(f"Quote {quote_id} is {q['status']} and cannot be rated. Nothing was changed.")
        r = rate(q["product"], q["risk"], today())
        if not r["can_be_rated"]:
            raise conflict(f"Quote {quote_id} cannot be rated. " + " ".join(r["problems"]) + " Nothing was changed.")
        approved = bool(q["referral"]) and q["referral"]["decision"] == "approved"
        with st.lock:
            q.update(status="declined" if r["declines"] else "referred" if r["referrals"] and not approved else "quoted",
                     rated_on=today().isoformat(), valid_until=(today() + timedelta(days=VALID_DAYS)).isoformat(), premium=r["premium"],
                     rating={"base_premium": r["base_premium"], "factors": r["factors"]}, referral_reasons=[x["rule"] for x in r["referrals"]])
            log(q, "rated", body.by, premium=r["premium"], status=q["status"], rules=[x["rule"] for x in r["declines"] + r["referrals"]])
            st.save()
        return {"applied": True, "kind": "change", "quote": view(q), "working": r["working"], "declines": r["declines"], "referrals": r["referrals"]}

    @reg(app, "post", "/quotes/{quote_id}/referral", "decide_quote_referral", "Decide a referred quote (change)",
         "Record an underwriter's decision on a referred quote. This is a change and needs the underwriter's name and the reason. "
         "approved makes the quote quoted, so that it can be bound; declined ends it. Refused with 409 when the quote is not "
         "referred. An agent does not decide a referral: it saves a recommendation with save_quote_recommendation.")
    def decide_quote_referral(body: Referral, quote_id: str = QUOTE):
        q = quote(quote_id)
        if q["status"] != "referred":
            raise conflict(f"Quote {quote_id} is {q['status']}, not referred. Nothing was changed.")
        with st.lock:
            q["referral"] = {"decision": body.decision, "reason": body.reason, "by": {"name": body.underwriter}, "on": today().isoformat()}
            q["status"] = "quoted" if body.decision == "approved" else "declined"
            log(q, "referral_" + body.decision, body.underwriter)
            st.save()
        return {"applied": True, "kind": "change", "quote": view(q)}

    @reg(app, "post", "/quotes/{quote_id}/bind", "bind_quote", "Bind a quote (change)",
         "Bind a quoted quote: the applicant accepts it and cover is agreed from the start date. This is a change and needs the "
         "names of the applicant who accepts and of the person who binds. Refused with 409, with the rule, when the quote is not "
         "quoted, when it has expired (QR-6), when the premium held differs from what the tables give now (QR-9), and when the "
         "start date is before the insurer date or more than 30 days after it (QR-7). In each case nothing is bound. Binding "
         "does not issue the policy: issue_policy_from_quote does.")
    def bind_quote(body: Bind, quote_id: str = QUOTE):
        q = quote(quote_id)
        if q["status"] != "quoted":
            raise conflict(f"Quote {quote_id} is {q['status']}, not quoted. Nothing was bound.")
        m = measure(q, today())
        if m["next_step"] != "bind_quote":
            raise conflict(f"Quote {quote_id} cannot be bound. {m['reason']} Rate it again. Nothing was bound.")
        if not today() <= body.start_date <= today() + timedelta(days=START_WITHIN_DAYS):
            raise conflict(f"QR-7: cover starts between {today().isoformat()} and {(today() + timedelta(days=START_WITHIN_DAYS)).isoformat()}. "
                           f"{body.start_date.isoformat()} is outside that. Nothing was bound.")
        with st.lock:
            q["bound"] = {"start_date": body.start_date.isoformat(), "accepted_by": body.accepted_by, "bound_on": today().isoformat(), "by": {"name": body.by}}
            q["status"] = "bound"
            log(q, "bound", body.by, start_date=body.start_date.isoformat())
            st.save()
        return {"applied": True, "kind": "change", "quote": view(q)}

    @reg(app, "post", "/quotes/{quote_id}/issue", "issue_policy_from_quote", "Issue the policy of a bound quote (change)",
         "Issue a bound quote as a policy. This is a change and needs the name of the person who issues it. The policy system "
         "then holds a new policy for the applicant on the product's wording, for one period from the start date, and a "
         "new_business transaction with the premium of the quote. The answer gives both ids. Refused with 409 when the quote is "
         "not bound. No billing account is opened and no document is sent: those are steps for the billing and documents teams.")
    def issue_policy_from_quote(body: By, quote_id: str = QUOTE):
        q = quote(quote_id)
        if q["status"] != "bound":
            raise conflict(f"Quote {quote_id} is {q['status']}, not bound. Nothing was issued.")
        with st.lock:
            pid = st.next_free("policy", 2101, d()["policies"], lambda k: f"POL-{k}")
            tid = st.next_free("policy_tx", 5101, d()["policy_transactions"], lambda k: f"PTX-{k}")
            policy = policy_from(q, pid)
            d()["policies"][pid] = policy
            d()["policy_transactions"][tid] = {
                "transaction_id": tid, "policy_id": pid, "type": "new_business", "status": "issued", "effective_date": policy["period_start"],
                "created_on": today().isoformat(), "term": 1, "premium_change": q["premium"], "annual_premium_after": q["premium"],
                "reason": None, "source": None, "refund_method": None, "note": f"Issued from quote {quote_id}.",
                "by": {"name": body.by, "role": "new business"}, "currency": C.currency}
            q.update(status="issued", policy_id=pid)
            log(q, "issued", body.by, policy_id=pid, transaction_id=tid)
            st.save()
        return {"applied": True, "kind": "change", "quote_id": quote_id, "status": "issued", "policy_id": pid, "transaction_id": tid,
                "premium": q["premium"], "period_start": policy["period_start"], "period_end": policy["period_end"]}

    @reg(app, "get", "/quotes/{quote_id}/recommendations", "list_quote_recommendation_drafts", "List the recommendations saved on a quote",
         "Read every recommendation saved on one quote, each with its version number, who wrote it and when. A recommendation is "
         "somebody's draft and changes nothing on the quote.")
    def list_quote_recommendation_drafts(quote_id: str = QUOTE):
        return listing(quote(quote_id)["recommendation_drafts"])

    @reg(app, "post", "/quotes/{quote_id}/recommendations", "save_quote_recommendation", "Save a recommendation on a quote (draft)",
         "Save a recommendation on one quote, for the underwriter or the sales desk. This is a draft: stored with who wrote it, a "
         "time and a version number, earlier versions kept. It does not rate, refer, bind or issue the quote.")
    def save_quote_recommendation(body: Recommendation, quote_id: str = QUOTE):
        q = quote(quote_id)
        with st.lock:
            v = st.add_draft(q, "recommendation_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    return app
