"""What every change shares: the staff and their roles, the rules AU-1 to AU-13, and the checks in systems/decisions.py."""
import copy
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from conftest import ALL_SYSTEMS, H, make_env
from utility_demo.app import create_app
from utility_demo.common import ForgivingModel, make_subapp, reg
from utility_demo.seed import build_all
from utility_demo.seed_outage_switching import AUTHORISED_PERSONS
from utility_demo.systems import decisions

PAGE = Path(__file__).resolve().parent.parent / "scenarios" / "staff-and-rules.md"
BLANKS = ("", " ", "\t", "\n", "\u00a0", "\u200b", " \u00a0\t", "-", "\u3164", "\u115f\u1160")


def refusal(call, *args, **kwargs):
    with pytest.raises(HTTPException) as caught:
        call(*args, **kwargs)
    return caught.value.status_code, caught.value.detail


# ------------------------------------------------------------ the data
def test_every_role_a_rule_names_is_held_and_every_person_has_a_role_in_a_rule(store):
    staff, rules = store.data["ut_staff"], store.data["ut_decision_rules"]
    assert list(rules) == [f"AU-{n}" for n in range(1, 14)] and len(staff) == 17
    named = {role for r in rules.values() for role in r["roles"]}
    assert named == {role for p in staff.values() for role in p["roles"]}
    assert len({p["name"] for p in staff.values()}) == len(staff)
    assert all(r["systems"] and set(r["systems"]) <= set(ALL_SYSTEMS) for r in rules.values())
    assert rules["AU-10"]["systems"] == ALL_SYSTEMS and rules["AU-4"]["figure"] == 40.0


def test_the_authorised_persons_of_the_switching_rules_are_staff_and_one_control_engineer_is_on_no_plan(store):
    staff = store.data["ut_staff"].values()
    assert set(AUTHORISED_PERSONS) <= {p["name"] for p in staff}
    on_a_plan = {n for p in store.data["ou_sw_plans"].values() for n in (p["author"], p["checked_by"], p["permit"]["holder"])}
    assert [p["name"] for p in staff if "control engineer" in p["roles"] and p["name"] not in on_a_plan] == ["Isolde Garran"]


def test_the_staff_and_the_rules_are_the_same_on_every_date_and_no_two_builds_share_them():
    first, other = build_all(date(2026, 11, 30)), build_all(date(2028, 2, 29))
    for name in ("ut_staff", "ut_decision_rules"):
        assert first[name] == other[name]
    first["ut_decision_rules"]["AU-10"]["systems"].clear()
    first["ut_staff"]["STF-201"]["roles"].clear()
    again = build_all(date(2026, 11, 30))
    assert again["ut_decision_rules"]["AU-10"]["systems"] == ALL_SYSTEMS and again["ut_staff"]["STF-201"]["roles"]


def test_the_page_lists_the_staff_and_the_rules_as_the_data_holds_them(store):
    text = PAGE.read_text(encoding="utf-8")
    for p in store.data["ut_staff"].values():
        assert f"| {p['id']} | {p['name']} | {', '.join(p['roles'])} |" in text, p["id"]
    for r in store.data["ut_decision_rules"].values():
        systems = "every system" if len(r["systems"]) == len(ALL_SYSTEMS) else ", ".join(r["systems"])
        assert f"| {r['id']} | {systems} | {r['text']} |" in text, r["id"]


# ------------------------------------------------------------ the checks
def test_a_member_of_staff_is_found_by_id_with_the_role_and_the_utility_date(store):
    assert decisions.holder(store, " stf-206 ", ("control engineer",)) == {
        "staff_id": "STF-206", "name": "Isolde Garran", "role": "control engineer", "on": "2026-11-30"}
    assert decisions.holder(store, "STF-201", ("control engineer", "switching planner"))["role"] == "control engineer"
    assert decisions.holder(store, "STF-201", ("switching planner", "control engineer"))["role"] == "switching planner"


def test_a_blank_an_unknown_and_a_wrong_member_of_staff_are_refused(store):
    before = copy.deepcopy(store.data)
    for blank in BLANKS:
        assert refusal(decisions.holder, store, blank, ("credit manager",)) == (
            422, "A change is made in the name of a member of staff, and no staff id is given. Nothing was changed."), repr(blank)
    for unknown in ("STF-299", "Isolde Garran", "agent", "9" * 400):
        status, text = refusal(decisions.holder, store, unknown, ("credit manager",))
        assert status == 404 and unknown.upper() in text and text.endswith("Nothing was changed.")
    assert refusal(decisions.holder, store, "STF-209", ("team leader", "credit manager"), "Nothing was approved.") == (
        409, "Sorrel Maddern (STF-209) holds the role of care agent. This is for the team leader or the credit manager. Nothing was approved.")
    assert store.data == before


def test_text_of_blanks_is_no_text():
    assert all(decisions.written(blank) == "" for blank in (*BLANKS, None))
    assert decisions.written("\u00a0 The fee is waived.\u200b\n") == "The fee is waived."
    assert decisions.needed(" yes ", "Grounds are needed.") == "yes"
    assert refusal(decisions.needed, "\t", "Grounds are needed.", "Nothing was agreed.") == (422, "Grounds are needed. Nothing was agreed.")


def test_a_name_that_is_nobodys_is_no_name():
    for nobody in (*BLANKS, None, "agent", "AGENT.", "AI agent", "an A I assistant", "bot-7", "\u3164agent"):
        assert decisions.person_named(nobody) == "", repr(nobody)
    for name in ("Ines Varga", "Ai Tanaka", "A. Duty Manager", "\u738b\u82b3"):
        assert decisions.person_named(f" {name}\u200b") == name


def test_a_day_is_read_in_its_one_form_or_refused():
    assert decisions.read_day(" 2028-02-29 ", "The planned day") == "2028-02-29"
    for bad in ("", "2027-02-29", "2026-11-31", "20261130", "2026-W49-1", "2026-11-30T09:00", "2026-11-30Z", "30 Nov 2026", "0000-01-01",
                "\u0662\u0660\u0662\u0666-11-30"):
        assert refusal(decisions.read_day, bad, "The planned day") == (
            422, "The planned day is a date of the calendar in the form YYYY-MM-DD, with no time and no zone. Nothing was changed."), bad


def test_a_draft_is_found_by_its_version_or_refused(store):
    plan = store.data["ou_sw_plans"]["SWP-8001"]
    assert decisions.saved_draft(plan, "review_drafts", None, "review") is None
    assert refusal(decisions.saved_draft, plan, "review_drafts", 1, "review") == (
        409, "SWP-8001 has no saved review with version 1. Nothing was changed.")
    store.add_draft(plan, "review_drafts", {"summary": "first"}, "agent")
    assert decisions.saved_draft(plan, "review_drafts", 1, "review")["summary"] == "first"
    for version in (0, -1, 2, 10 ** 30):
        assert refusal(decisions.saved_draft, plan, "review_drafts", version, "review")[0] == 409


def test_a_record_is_decided_once(store):
    plan = store.data["ou_sw_plans"]["SWP-8001"]
    assert decisions.decided_once(plan) is None and "decision" not in plan
    plan["decision"] = {"decision": "approved", **decisions.holder(store, "STF-206", ("control engineer",))}
    assert refusal(decisions.decided_once, plan) == (
        409, "SWP-8001 is already decided: approved, by Isolde Garran on 30 Nov 2026. A decision is made once (AU-10). "
             "Nothing was changed.")


# ------------------------------------------------------------ the read of the rules, and a change made with the checks
@pytest.fixture()
def trial():
    """A system made for this test, with the read of the rules and one change, on a store of its own."""
    ctx = create_app(make_env()).state.ctx
    app = make_subapp(ctx, key="outage", title="Trial", summary_line="Trial", description="A system made for a test.")

    class Decision(ForgivingModel):
        decided_by: str = decisions.staff_field("the control engineer who decides", "outage")

    @reg(app, "post", "/decide", "decide_trial_plan", "Decide (change)", "Decide on one plan, for the test only.")
    def decide_trial_plan(body: Decision):
        return {"applied": True, "by": decisions.holder(ctx.store, body.decided_by, ("control engineer",))}

    decisions.rules_read(app, ctx, "outage")
    with TestClient(app) as client:
        yield client


def test_the_read_gives_the_rules_of_its_system_and_the_staff_with_a_role_in_them(trial):
    body = trial.get("/decision-rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ["AU-1", "AU-2", "AU-10", "AU-12", "AU-13"] and body["count"] == 5
    assert [p["id"] for p in body["staff"]] == [f"STF-{n}" for n in range(201, 209)]
    assert body["sentence"].startswith("5 rules for deciding cover the outage system, and 8 members of staff hold a role in them.")
    assert trial.get("/decision-rules").status_code == 401
    doc = trial.get("/openapi.json").json()
    assert doc["paths"]["/decision-rules"]["get"]["operationId"] == "get_outage_decision_rules"
    assert "get_outage_decision_rules" in doc["components"]["schemas"]["Decision"]["properties"]["decided_by"]["description"]


def test_odd_values_in_the_staff_field_are_refused_and_never_an_error_of_the_service(trial):
    assert trial.post("/decide", headers=H, json={"decided_by": "STF-206"}).json()["by"]["name"] == "Isolde Garran"
    for sent, status in (({}, 422), ([], 422), ({"decided_by": None}, 422), ({"decided_by": 206}, 422), ({"decided_by": ["STF-206"]}, 422),
                         ({"decided_by": "\u00a0"}, 422), ({"decided_by": "STF-206\x00"}, 200), ({"decided_by": "STF-2\ufffd"}, 404)):
        answer = trial.post("/decide", headers=H, json=sent)
        assert answer.status_code == status, sent
    surrogate = trial.post("/decide", headers={**H, "Content-Type": "application/json"}, content=b'{"decided_by": "\\ud800"}')
    assert surrogate.status_code == 422 and surrogate.json()["applied"] is False
