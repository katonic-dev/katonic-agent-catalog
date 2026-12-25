"""The decision on a disconnection proposal, and the arrival of the life support register's answer: every case of
scenarios/customer-disconnection.md allowed and refused, on dates to the end of 2028."""
import copy
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all
from utility_demo.seed_common import is_working_day, long_date

CREDIT = "STF-213"
DATES = ["2026-11-30", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-06-30", "2027-10-31", "2027-12-31",
         "2028-01-01", "2028-02-29", "2028-04-02", "2028-08-13", "2028-10-06", "2028-12-31"]
BLANKS = ("", " ", "\t", "\n", "\u00a0", "\u200b", " \u00a0\t", "-")


@pytest.fixture()
def on():
    """The service with its store on one utility date; every one opened is closed after the test."""
    opened = []

    def start(day=TODAY):
        app = create_app(make_env(UTILITY_TODAY=day))
        client = TestClient(app)
        client.__enter__()
        opened.append(client)
        return client, app.state.ctx.store

    yield start
    for client in opened:
        client.__exit__(None, None, None)


def refused(client, store, path, body, status, *words):
    """The call is refused with this status, the detail holds the words, and no record is touched."""
    before = copy.deepcopy(store.data)
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    answer = r.json()
    assert answer["applied"] is False and store.data == before
    for word in words:
        assert word in answer["detail"], answer["detail"]
    if not answer["detail"].startswith("The request is not valid."):
        assert answer["detail"].endswith(("Nothing was changed.", "Nothing was read, saved or changed.")), answer["detail"]
    return answer["detail"]


def mcp(client, system, name, arguments):
    r = client.post(f"/{system}/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                      "params": {"name": name, "arguments": arguments}})
    return r.json()["result"]


def path_of(pid):
    return f"/customer/disconnection-proposals/{pid}/decision"


def body(decision="approve", **more):
    if decision != "approve":
        more = {"reasons": "The notice must run its term.", **more}
    return {"decision": decision, "decided_by": CREDIT, **more}


def done(client, pid, sent):
    r = client.post(path_of(pid), headers=H, json=sent)
    assert r.status_code == 200, r.text
    return r.json()


def read(client, pid):
    return client.get(f"/customer/disconnection-proposals/{pid}", headers=H).json()


def first_working_day(day):
    while not is_working_day(day):
        day += timedelta(days=1)
    return day


# ------------------------------------------------------------ the cases, on every date
@pytest.mark.parametrize("day", DATES)
def test_every_case_on_every_date(on, day):
    client, store = on(day)
    today = date.fromisoformat(day)
    refused(client, store, path_of("DCN-4102"), body(), 409, "DR-1, protected: 12 Ferry Lane, Port Ilvane is registered", "(AU-5)")
    refused(client, store, path_of("DCN-4103"), body(), 409, "DR-3, protected: A dispute on the arrears is open since", "(AU-5)")
    earliest = first_working_day(today + timedelta(days=6))
    refused(client, store, path_of("DCN-4104"), body(), 409, "DR-4, notice short", "11 days before the proposed date",
            f"The first working day after the proposed date that keeps DR-4 is {long_date(earliest.isoformat())}.")
    refused(client, store, path_of("DCN-4105"), body(), 409, "DR-1, cannot be told: The life support register has not answered")
    for pid in ("DCN-4102", "DCN-4103", "DCN-4105"):
        far = first_working_day(today + timedelta(days=30)).isoformat()
        refused(client, store, path_of(pid), body("give a later date", new_date=far), 409, f"{pid} cannot be given that date.")

    short = (today + timedelta(days=5)).isoformat()
    refused(client, store, path_of("DCN-4104"), body("give a later date", new_date=short), 409, "13 days before the date of")
    if not is_working_day(today + timedelta(days=6)):
        refused(client, store, path_of("DCN-4104"), body("give a later date", new_date=(today + timedelta(days=6)).isoformat()), 409,
                "is not a working day")
    given = done(client, "DCN-4104", body("give a later date", new_date=earliest.isoformat()))
    assert given["status"] == "given a later date" and given["decision"]["disconnection_date"] == earliest.isoformat()
    assert read(client, "DCN-4104")["added_by_the_utility"]["rule_measures"][3]["standing"] == "clear"

    approved = done(client, "DCN-4101", body())
    assert approved["decision"]["disconnection_date"] == (today + timedelta(days=3)).isoformat()
    for pid in ("DCN-4102", "DCN-4103"):
        assert done(client, pid, body("withdraw"))["status"] == "withdrawn"
    assert client.post("/admin/simulate/register-answer", headers=H).json()["item_id"] == "DCN-4105"
    assert done(client, "DCN-4105", body())["status"] == "approved"
    assert {p["status"] for p in store.data["cu_disconnection_proposals"].values()} == {"approved", "given a later date", "withdrawn"}


def test_the_new_date_of_the_page_is_7_dec_and_exactly_14_days_is_enough_on_a_working_day(on):
    client, store = on()
    refused(client, store, path_of("DCN-4104"), body("give a later date", new_date="2026-12-06"), 409, "6 Dec 2026 is not a working day")
    done(client, "DCN-4104", body("give a later date", new_date="2026-12-07"))
    client, store = on("2026-12-02")  # 14 days after the final notice is 8 Dec 2026, a working day
    refused(client, store, path_of("DCN-4104"), body("give a later date", new_date="2026-12-07"), 409, "13 days before")
    done(client, "DCN-4104", body("give a later date", new_date="2026-12-08"))
    assert ", 14 days before the date of 8 Dec 2026" in read(client, "DCN-4104")["added_by_the_utility"]["rule_measures"][3]["sentence"]


def test_a_public_holiday_of_meridia_is_not_a_working_day_for_a_new_date(on):
    client, store = on("2027-06-16")  # 22 Jun 2027 is Harbour Day, 14 days after the final notice
    refused(client, store, path_of("DCN-4104"), body("give a later date", new_date="2027-06-22"), 409, "is not a working day", "23 Jun 2027")
    done(client, "DCN-4104", body("give a later date", new_date="2027-06-23"))


def test_a_proposed_date_that_is_no_working_day_is_still_approved(on):
    client, _ = on("2026-12-02")
    assert not is_working_day(date(2026, 12, 5))
    assert done(client, "DCN-4101", body())["decision"]["disconnection_date"] == "2026-12-05"


# ------------------------------------------------------------ one decision, and what the reads show
@pytest.mark.parametrize("first", [body(), body("give a later date", new_date="2026-12-10"), body("withdraw")])
def test_a_proposal_is_decided_once(on, first):
    client, store = on()
    done(client, "DCN-4101", first)
    for again in (body(), body("give a later date", new_date="2026-12-11"), body("withdraw")):
        refused(client, store, path_of("DCN-4101"), again, 409, "DCN-4101 is already decided", "by Maren Tolvey on 30 Nov 2026", "(AU-10)")


def test_the_reads_show_the_decision_and_nothing_else_moves(on):
    client, store = on()
    before = read(client, "DCN-4104")
    others = {pid: read(client, pid) for pid in ("DCN-4101", "DCN-4102", "DCN-4103", "DCN-4105")}
    answer = done(client, "dcn-4104 ", body("give a later date", new_date="2026-12-07", note=" Letter sent again. "))
    assert answer["applied"] is True and answer["kind"] == "change" and answer["proposal_id"] == "DCN-4104"
    assert answer["message"] == ("DCN-4104 is given the later date of 7 Dec 2026 by Maren Tolvey, credit manager, on 30 Nov 2026. "
                                 "No supply was cut off and no notice was sent.")
    after = read(client, "DCN-4104")
    assert after["decision"] == {"decision": "given a later date", "staff_id": CREDIT, "name": "Maren Tolvey", "role": "credit manager",
                                 "on": TODAY, "disconnection_date": "2026-12-07", "reasons": "The notice must run its term.",
                                 "note": "Letter sent again."}
    assert after["proposed_disconnection_date"] == before["proposed_disconnection_date"] == "2026-12-03"
    added = after["added_by_the_utility"]
    assert added["arrears_sentence"] == before["added_by_the_utility"]["arrears_sentence"]
    assert "15 days before the date of 7 Dec 2026" in added["rule_measures"][3]["sentence"] and added["decision_sentence"] in answer["message"]
    assert {pid: read(client, pid) for pid in others} == others
    listed = client.get("/customer/disconnection-proposals", headers=H).json()["items"]
    assert [p["id"] for p in listed if p["status"] != "proposed"] == ["DCN-4104"]
    changed = client.get("/admin/changes", headers=H).json()
    assert changed["record_sets"] == {"cu_disconnection_proposals": {"added": [], "removed": [], "changed": {"DCN-4104": ["decision", "status"]}}}
    client.post("/admin/reset/customer", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_a_withdrawal_holds_no_date(on):
    client, _ = on()
    made = done(client, "DCN-4102", body("Withdraw", reasons="Life support."))["decision"]
    assert made["decision"] == "withdrawn" and "disconnection_date" not in made
    assert "DCN-4102 is withdrawn by Maren Tolvey" in read(client, "DCN-4102")["added_by_the_utility"]["decision_sentence"]


def test_a_decision_may_rest_on_a_saved_review(on):
    client, store = on()
    refused(client, store, path_of("DCN-4101"), body(draft_version=1), 409, "DCN-4101 has no saved review with version 1.")
    client.post("/customer/disconnection-proposals/DCN-4101/reviews", headers=H, json={
        "rows": [{"rule": "DR-1", "what_the_records_show": "Shows.", "mark": "clear"}],
        "proposal": "for the credit manager, no protection found"})
    refused(client, store, path_of("DCN-4101"), body(draft_version=2), 409, "no saved review with version 2")
    assert done(client, "DCN-4101", body(draft_version=1))["decision"]["review_version"] == 1


# ------------------------------------------------------------ who, and odd input
def test_only_the_credit_manager_decides(on):
    client, store = on()
    for person in store.data["ut_staff"]:
        if person != CREDIT:
            refused(client, store, path_of("DCN-4101"), {**body(), "decided_by": person}, 409, "This is for the credit manager.")
    for blank in BLANKS:
        refused(client, store, path_of("DCN-4101"), {**body(), "decided_by": blank}, 422, "no staff id is given")
    refused(client, store, path_of("DCN-4101"), {**body(), "decided_by": "Maren Tolvey"}, 404)


def test_blank_reasons_and_a_missing_or_stray_date_are_refused(on):
    client, store = on()
    for blank in (*BLANKS, None):
        refused(client, store, path_of("DCN-4102"), body("withdraw", reasons=blank), 422, "no reasons are given")
        refused(client, store, path_of("DCN-4104"), body("give a later date", new_date="2026-12-07", reasons=blank), 422, "no reasons are given")
        refused(client, store, path_of("DCN-4104"), body("give a later date", new_date=blank), 422, "no new date is given")
    refused(client, store, path_of("DCN-4101"), body(new_date="2026-12-07"), 422, "the decision sent is to approve")
    refused(client, store, path_of("DCN-4101"), body("withdraw", new_date="2026-12-07"), 422, "the decision sent is to withdraw")


def test_a_new_date_out_of_form_or_out_of_range_is_refused(on):
    client, store = on()
    for bad in ("2026-12-07T09:00", "2026-12-07Z", "20261207", "2027-02-29", "7 Dec 2026", "0000-01-01", "9" * 300):
        refused(client, store, path_of("DCN-4104"), body("give a later date", new_date=bad), 422, "The new date is a date of the calendar")
    refused(client, store, path_of("DCN-4104"), body("give a later date", new_date="9999-12-31"), 409, "more than 365 days")
    refused(client, store, path_of("DCN-4104"), body("give a later date", new_date="2027-12-01"), 409, "more than 365 days")
    for early in ("0001-01-01", "2026-12-02", "2026-12-03"):
        refused(client, store, path_of("DCN-4104"), body("give a later date", new_date=early), 409, "is not after the proposed date of 3 Dec 2026")
    done(client, "DCN-4104", body("give a later date", new_date="2027-11-30"))


def test_odd_input_is_refused_and_never_an_error_of_the_service(on):
    client, store = on()
    refused(client, store, path_of("DCN-4199"), body(), 404, "No disconnection proposal with id DCN-4199.")
    for sent in ({}, [], "approve", None, 7, {"decision": "approve"}, {"decided_by": CREDIT}, body("cut off"), {**body(), "decision": None},
                 {**body(), "decided_by": 213}, {**body(), "reasons": ["a"]}, {**body(), "role": "credit manager"},
                 body(draft_version=0), body(draft_version="one"), body("give a later date", new_date=20261207)):
        refused(client, store, path_of("DCN-4101"), sent, 422)
    refused(client, store, path_of("DCN-4101"), body(draft_version=10 ** 30), 409, "has no saved review with version")
    for raw in (b"{", b'{"decision": "withdraw", "decided_by": "STF-213", "reasons": "\\ud800"}'):
        r = client.post(path_of("DCN-4101"), headers={**H, "Content-Type": "application/json"}, content=raw)
        assert r.status_code == 422 and r.json()["applied"] is False


def test_a_notice_never_sent_can_be_given_no_date(on):
    client, store = on()
    store.data["cu_disconnection_proposals"]["DCN-4101"]["notices"].pop()
    refused(client, store, path_of("DCN-4101"), body(), 409, "No final notice was sent before the proposed date")
    refused(client, store, path_of("DCN-4101"), body("give a later date", new_date="2026-12-21"), 409, "No final notice was sent before the date of 21 Dec 2026")


# ------------------------------------------------------------ the arrival, and the same call over MCP
def test_the_register_answers_and_may_answer_again(on):
    client, store = on()
    first = client.post("/admin/simulate/register-answer", headers=H).json()
    assert first["system"] == "customer" and "5 Beacon Hill, Port Ilvane is not registered for life support." in first["message"]
    p = read(client, "DCN-4105")
    assert p["life_support_registered"] is False and p["register_answers"][0]["answered_at"] == f"{TODAY}T09:10"
    assert p["added_by_the_utility"]["standings_sentence"].startswith("Clear: DR-1, DR-2, DR-3 and DR-4.") and p["status"] == "proposed"
    client.post("/admin/simulate/register-answer", headers=H)
    again = read(client, "DCN-4105")
    assert [a["answer"] for a in again["register_answers"]] == [1, 2] and again["life_support_registered"] is False
    client.post("/admin/reset/customer", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_the_same_change_over_mcp(on):
    client, store = on()
    no = mcp(client, "customer", "decide_disconnection_proposal", {"proposal_id": "DCN-4102", **body()})
    assert no["isError"] is True and "DR-1, protected" in str(no["content"])
    assert store.data["cu_disconnection_proposals"]["DCN-4102"]["status"] == "proposed"
    yes = mcp(client, "customer", "decide_disconnection_proposal", {"proposal_id": "DCN-4101", **body()})
    assert not yes.get("isError") and store.data["cu_disconnection_proposals"]["DCN-4101"]["status"] == "approved"
