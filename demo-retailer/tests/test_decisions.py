"""retailer/decisions.py: what every change made by a named person needs. And the supplier payment rules as data."""
from datetime import date

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, ValidationError

from change_checks import EVERY_DAY, HALF, check_change, refused, set_day
from conftest import TODAY
from retailer.common import make_subapp, not_found, reg
from retailer.decisions import (NOTHING, Amount, DraftVersion, Text, applied, day_done, does_not_fit, latest_draft, real_day,
                                refuse, same_amount, who_and_when, working_days_after)
from retailer.seed_payment_rules import PAYMENT_RULES
from retailer.systems import MOST, Filled


def raised(status, make, *args, **kwargs):
    with pytest.raises(HTTPException) as stop:
        make(*args, **kwargs)
    assert stop.value.status_code == status and NOTHING in stop.value.detail
    return stop.value.detail


class Body(BaseModel):
    signed_by: Filled = Field(..., min_length=1, description="The person.")
    draft_version: DraftVersion = Field(..., description="The version.")
    amount: Amount = Field(..., description="The amount.")
    note: Text = Field("", description="A note.")


GOOD = {"signed_by": "Ann Lee", "draft_version": 1, "amount": 12.5}


# ---------------------------------------------------------------- the types

def test_a_version_an_amount_and_a_text_take_what_can_be_kept():
    assert Body(**GOOD).note == ""
    assert Body(**{**GOOD, "draft_version": MOST, "amount": MOST, "note": "李 \u00e9"}).amount == MOST
    assert Body(**{**GOOD, "amount": 0}).amount == 0
    for field, odd in [("draft_version", x) for x in (0, -1, True, False, 1.5, "one", None, MOST + 1, 10 ** 400)] + [
            ("amount", x) for x in (-0.01, True, "ten", None, MOST + 1, float("nan"), float("inf"), 10 ** 400)] + [
            ("note", x) for x in (HALF, 7, None)] + [("signed_by", x) for x in ("", " ", "\t", "\u00a0", HALF)]:
        with pytest.raises(ValidationError) as stop:
            Body(**{**GOOD, field: odd})
        assert [e["loc"] for e in stop.value.errors()] == [(field,)], (field, odd)


def test_the_limits_of_a_version_and_an_amount_are_in_the_schema():
    fields = Body.model_json_schema()["properties"]
    assert (fields["draft_version"]["minimum"], fields["draft_version"]["maximum"]) == (1, MOST)
    assert (fields["amount"]["minimum"], fields["amount"]["maximum"]) == (0, MOST)
    assert not {"ge", "le", "allow_inf_nan"} & (set(fields["draft_version"]) | set(fields["amount"]))


# ---------------------------------------------------------------- refusals and checks

def test_a_refusal_gives_the_reason_then_that_nothing_was_changed_then_what_to_use():
    paid = refuse("The refund is already paid")
    assert (paid.status_code, paid.detail) == (409, "The refund is already paid. Nothing was changed.")
    assert refuse("It is not approved.", "Use approve_return first.").detail == (
        "It is not approved. Nothing was changed. Use approve_return first.")
    fit = does_not_fit("The amount is above the claim")
    assert (fit.status_code, fit.detail) == (422, "The amount is above the claim. Nothing was changed.")


def test_a_change_rests_on_the_latest_draft_only():
    words = ("assessment", "return request RR-2611-01", "save_return_assessment")
    versions = [{"version": 1}, {"version": 2}]
    assert latest_draft(versions, 2, *words) is versions[1]
    assert raised(409, latest_draft, [], 1, *words) == (
        "No assessment is saved for return request RR-2611-01. Nothing was changed. Use save_return_assessment first.")
    for other in (1, 3):
        said = raised(409, latest_draft, versions, other, *words)
        assert f"Version {other} is not the latest assessment" in said and "the latest is version 2" in said


def test_a_day_exists_and_is_not_after_the_retailer_date_nor_before_the_step_it_follows(store):
    assert real_day("2028-02-29", "due") == "2028-02-29"
    for odd in ("", "2027-02-29", "2026-11-31", "20261124", "2026-11-24T10:00:00+02:00", "24 November 2026", "0000-01-01"):
        assert "is not a date" in raised(422, real_day, odd, "answered_on")
        assert "is not a date" in raised(422, day_done, store, odd, "answered_on")
    assert day_done(store, TODAY, "answered_on", TODAY, "the day the claim was sent") == TODAY
    assert f"is after the retailer date, {TODAY}" in raised(422, day_done, store, "2026-11-25", "answered_on")
    assert raised(422, day_done, store, "2026-11-19", "answered_on", "2026-11-20", "the day the claim was sent") == (
        "answered_on 2026-11-19 is before 2026-11-20, the day the claim was sent. Nothing was changed.")


def test_working_days_are_monday_to_friday():
    # the refund of RM-58118: approved on Thursday 2026-11-12, last day under 6.1 of the returns policy 2026-11-19
    assert working_days_after("2026-11-12", 5) == "2026-11-19"
    assert working_days_after("2026-11-24", 2) == "2026-11-26" and working_days_after("2026-11-27", 2) == "2026-12-01"
    assert working_days_after("2026-11-28", 1) == "2026-11-30" == working_days_after("2026-11-29", 1)
    assert working_days_after("2026-11-28", 0) == "2026-11-28"
    for day in EVERY_DAY:
        later = date.fromisoformat(working_days_after(day.isoformat(), 5))
        assert later.weekday() < 5 and (later - day).days == {5: 6, 6: 5}.get(day.weekday(), 7), day


def test_an_amount_is_compared_to_the_cent():
    assert same_amount(39.45, 34.50 + 4.95) and same_amount(0.1 + 0.2, 0.3)
    assert not same_amount(39.46, 39.45) and not same_amount(39.44, 39.45)


# ---------------------------------------------------------------- the record and the answer

def test_the_record_of_a_step_carries_the_retailer_date_beside_the_clock(store):
    set_day(store, date(2028, 2, 29))
    step = who_and_when(store, "paid", "Ann Lee", amount=28.0, note="")
    assert list(step) == ["paid_by", "paid_on", "paid_at", "amount", "note"]
    assert (step["paid_by"], step["paid_on"], step["amount"]) == ("Ann Lee", "2028-02-29", 28.0)
    assert step["paid_at"].endswith("+00:00")
    assert applied("paid", order={"id": 1}) == {"applied": True, "kind": "change", "status": "paid", "order": {"id": 1}}


# ---------------------------------------------------------------- a small change built from the helpers

def test_a_change_built_from_the_helpers_passes_the_checks_every_change_must_pass(app, store):
    """It proves both: the helpers are enough for a change, and check_change sees one that is made."""
    ctx = app.state.ctx
    small = make_subapp(ctx, key="small", title="Small", summary_line="Small.", description="A system for a test.")
    store.data["small"] = {"SM-1": {"drafts": [{"version": 1}], "signed": None}}

    @reg(small, "post", "/things/{thing_id}/sign", "sign_thing", "Sign a thing (change)", "Sign one thing.")
    def sign_thing(body: Body, thing_id: str):
        with store.lock:
            thing = store.data["small"].get(thing_id)
            if not thing:
                raise not_found("thing", thing_id)
            draft = latest_draft(thing["drafts"], body.draft_version, "draft", f"thing {thing_id}", "save_thing")
            if thing["signed"]:
                raise refuse(f"Thing {thing_id} is already signed by {thing['signed']['signed_by']}")
            thing["signed"] = who_and_when(store, "signed", body.signed_by, version=draft["version"], note=body.note)
            store.save()
        return applied("signed", thing=thing)

    with TestClient(small) as client:
        assert client.post("/things/SM-1/sign", json=GOOD).status_code == 401
        check_change(client, store, "/things/SM-1/sign", GOOD, {"signed_by"})
        assert "is already signed by Ann Lee" in refused(client, store, "/things/SM-1/sign", GOOD)
    assert store.data["small"]["SM-1"]["signed"]["signed_on"] == TODAY


# ---------------------------------------------------------------- the supplier payment rules

def test_the_supplier_payment_rules_carry_the_terms_and_the_tax_of_the_records(store):
    rules = {r["rule_id"]: r["text"] for r in PAYMENT_RULES["rules"]}
    assert list(rules) == ["AP-1", "AP-2", "AP-3", "AP-4", "AP-5"]
    assert (PAYMENT_RULES["document"], PAYMENT_RULES["version"]) == ("Supplier Payment Rules", "1.0")
    assert "15 percent tax" in rules["AP-2"] and "45 days from the invoice date" in rules["AP-3"]
    for inv in store.data["supplier_invoices"].values():
        days = (date.fromisoformat(inv["due_date"]) - date.fromisoformat(inv["invoice_date"])).days
        assert days == PAYMENT_RULES["payment_terms_days"], inv["invoice_number"]
        assert abs(inv["tax"] - inv["net"] * PAYMENT_RULES["tax_percent"] / 100) < 0.006, inv["invoice_number"]
