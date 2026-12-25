"""The pieces every change shares (systems/decisions.py), tried on a small system made for the tests: a request decided
once, by a role within its authority, on a saved draft."""
import pytest
from fastapi import FastAPI, Path
from fastapi.testclient import TestClient
from pydantic import Field

from airline_demo.common import Ctx, ForgivingModel, make_subapp, not_found, reg
from airline_demo.config import load_settings
from airline_demo.seed_common import rules_by_id
from airline_demo.store import Store
from airline_demo.systems.decisions import (DraftVersion, StaffName, WrittenText, applied, check_authority, check_role,
                                            refuse, register_rules, same_person, saved_draft, stamp, taken_before)
from change_checks import EVERY_DAY, SOME_DAYS, accepted, check_what_every_change_keeps, refused, set_day
from conftest import H, make_env

LEVELS = [{"role": "officer", "limit_usd": 750}, {"role": "manager", "limit_usd": None}]
RULES = rules_by_id([("TST-1", "Authority", "An officer decides up to USD 750.", {"levels": LEVELS}),
                     ("TST-2", "Once", "A request is decided once.")])
DECIDE = "/small/requests/REQ-1/decision"
BODY = {"draft_version": 1, "reason": "Every rule is met.", "decided_by": "Nora Vale", "role": "officer"}


class Decision(ForgivingModel):
    draft_version: DraftVersion = Field(..., description="The version.")
    reason: WrittenText = Field(..., description="Why.")
    decided_by: StaffName = Field(..., description="The person.")
    role: str = Field(..., description="The role.")


@pytest.fixture()
def small():
    ctx = Ctx(load_settings(make_env()), None)
    ctx.store = Store(ctx.settings)
    st = ctx.store
    st.data["tst_requests"] = {"REQ-1": {"id": "REQ-1", "amount_usd": 750, "review_drafts": [{"version": 1}]}}
    st.data["tst_rules"] = RULES
    app = make_subapp(ctx, key="small", title="Small", summary_line="Small.", description="Small.")

    @reg(app, "post", "/requests/{request_id}/decision", "decide_request", "Decide a request (change)",
         "Refused with 404 for an id not held and with 409 when it was decided before.")
    def decide_request(body: Decision, request_id: str = Path(..., description="The id, for example REQ-1.")):
        with st.lock:
            rec = st.data["tst_requests"].get(request_id)
            if rec is None:
                raise not_found("request", request_id, "Nothing was decided.")
            if rec.get("decision"):
                raise taken_before(f"{rec['id']} was decided", rec["decision"], "Nothing was decided.")
            saved_draft(rec, "review_drafts", body.draft_version, "review")
            said = check_authority(rec["amount_usd"], body.role, LEVELS, RULES["TST-1"], rec["id"])
            rec["decision"] = stamp(ctx, body.decided_by, body.role, reason=body.reason)
            st.save()
            return applied(rec["id"], f"{rec['id']} is decided. {said}", decision=rec["decision"])

    register_rules(app, ctx, path="/rules", op="list_small_rules", record_set="tst_rules", title="small rules",
                   about="who decides a request.")
    outer = FastAPI()
    outer.mount("/small", app)
    with TestClient(outer) as client:
        yield client, st


def test_the_small_change_keeps_what_every_change_keeps(small):
    client, st = small
    assert check_what_every_change_keeps(client, st, "small") == 1


def test_a_change_goes_through_once_and_records_who_and_when(small):
    client, st = small
    answer = accepted(client, DECIDE, {**BODY, "decided_by": "  Nora \u00a0 Vale\n"})
    assert answer["decision"] == {"by": "Nora Vale", "role": "officer", "on": "2026-11-30", "reason": "Every rule is met."}
    assert answer["message"] == ("REQ-1 is decided. USD 750.00 is exactly the limit of an officer under TST-1, and within "
                                 "it.")
    why = refused(client, st, DECIDE, BODY)
    assert why == "REQ-1 was decided by Nora Vale on 30 Nov 2026. Nothing was decided."


def test_a_version_not_saved_is_refused_with_the_versions_there_are(small):
    client, st = small
    refused(client, st, DECIDE, {**BODY, "draft_version": 2}, "REQ-1 has no saved review with version 2: the one version "
                                                              "saved is 1. Nothing was changed.")
    refused(client, st, DECIDE, {**BODY, "draft_version": 10 ** 40}, "no saved review")
    rec = st.data["tst_requests"]["REQ-1"]
    rec["review_drafts"] = []
    refused(client, st, DECIDE, BODY, "with version 1: none is saved.")
    rec["review_drafts"] = [{"version": 1}, {"version": 2}]
    refused(client, st, DECIDE, {**BODY, "draft_version": 3}, "the versions saved are 1 to 2.")


def test_an_amount_above_the_role_names_the_role_that_may(small):
    client, st = small
    st.data["tst_requests"]["REQ-1"]["amount_usd"] = 750.01
    refused(client, st, DECIDE, BODY, "REQ-1 comes to USD 750.01, above the USD 750.00 an officer may decide under TST-1: "
                                      "it needs the manager. Nothing was changed.")
    refused(client, st, DECIDE, {**BODY, "role": "clerk"}, "needs the officer or the manager under TST-1; the role given is "
                                                          "clerk.")
    assert accepted(client, DECIDE, {**BODY, "role": "manager"})["message"].endswith("The manager has no limit under TST-1.")


def test_a_request_not_held_a_blank_reason_and_a_broken_character(small):
    client, st = small
    refused(client, st, DECIDE.replace("REQ-1", "REQ-9"), BODY, "No request with id REQ-9.", status=404)
    for blank in (" \u00a0 ...", "\u3164", "\u115f\u1160 \uffa0", "\ufe0f"):
        refused(client, st, DECIDE, {**BODY, "reason": blank}, "body.reason", status=422)
    r = client.post(DECIDE, headers={**H, "Content-Type": "application/json"}, content=(
        b'{"draft_version": 1, "reason": "met \\ud800", "decided_by": "Nora\\u0000 Vale \\ud800", "role": "officer"}'))
    assert r.status_code == 200 and r.json()["decision"]["by"] == "Nora Vale", r.text


def test_a_role_that_a_rule_does_not_name_is_refused():
    check_role("manager", ("manager",), RULES["TST-2"], "Voiding a payment")
    with pytest.raises(Exception) as refusal:
        check_role("officer", ("manager",), RULES["TST-2"], "Voiding a payment", "Nothing was voided.")
    assert refusal.value.status_code == 409 and refusal.value.detail == (
        "Voiding a payment needs the manager under TST-2; the role given is officer. Nothing was voided.")


def test_a_refusal_ends_its_reason_with_one_full_stop():
    assert refuse("The record is closed").detail == refuse("The record is closed. ").detail == (
        "The record is closed. Nothing was changed.")


def test_one_person_is_known_however_the_name_is_typed():
    assert same_person("Nora Vale", " nora\u00a0 VALE\u200b ")
    for unseen in ("\u115f", "\u1160", "\u3164", "\uffa0", "\u2800", "\u034f", "\u180b", "\ufe00", "\ufe0f", "\U000e0100"):
        for typed in (f"Nora Vale{unseen}", f"{unseen}Nora Vale", f"Nora{unseen} Vale", f"No{unseen}ra Vale"):
            assert same_person("Nora Vale", typed) and same_person(typed, "Nora Vale"), ascii(typed)
        assert not same_person(unseen, unseen)
    assert same_person("Nora Vale", "Nora\u3164Vale")
    assert not same_person("Nora Vale", "Nora Vane")
    assert not same_person("", " ") and not same_person(None, None)


def test_the_rules_read_lists_each_rule_with_its_figures(small):
    client, _ = small
    body = client.get("/small/rules", headers=H).json()
    assert body["count"] == 2 and body["items"][0]["levels"] == LEVELS
    assert body["sentence"] == "The system holds 2 rules: TST-1, TST-2."


def test_the_company_moves_to_another_day(store):
    assert (EVERY_DAY[0].isoformat(), EVERY_DAY[-1].isoformat(), len(EVERY_DAY)) == ("2026-12-25", "2028-12-31", 738)
    assert any((d.month, d.day) == (2, 29) for d in SOME_DAYS)
    set_day(store, SOME_DAYS[-1])
    assert store.data["ps_compensation_claims"]["CMC-5101"]["received_on"] == SOME_DAYS[-1].isoformat()
