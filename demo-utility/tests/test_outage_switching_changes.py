"""The two changes on a switching plan: the decision, and the planned outage put on file. Every row of the case tables in
scenarios/outage-switching.md, every refusal, and the same answers on other utility dates."""
import copy
import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all
from utility_demo.seed_common import at, is_working_day, long_date
from utility_demo.systems.outage import last_day_to_send

TODAY_D = date.fromisoformat(TODAY)
BRENNICK, MORROW, CASTELL, LINDQVANE, ASKELY, GARRAN, ORRICK, CARE = (f"STF-{n}" for n in (201, 202, 203, 204, 205, 206, 207, 209))
REASON = "The plan is put right first."
BLANKS = ("", " ", "\t\n", "\u00a0", "\u200b", "-")
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-03-09", "2027-04-01", "2027-04-03", "2027-10-10", "2028-01-01",
         "2028-02-29", "2028-04-02", "2028-06-22", "2028-08-31", "2028-12-31"]


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


def decide(client, pid, who, decision="approve", status=200, **extra):
    r = client.post(f"/outage/switching-plans/{pid}/decision", headers=H, json={"decision": decision, "decided_by": who, **extra})
    assert r.status_code == status, r.text
    return r.json()


def schedule(client, pid, who=LINDQVANE, status=200, **extra):
    r = client.post(f"/outage/switching-plans/{pid}/planned-outage", headers=H, json={"scheduled_by": who, **extra})
    assert r.status_code == status, r.text
    return r.json()


def read(client, path):
    r = client.get(f"/outage{path}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def arrive(client):
    return client.post("/admin/simulate/switching-plan", headers=H).json()["item_id"]


def sr(client, pid):
    return {m["rule_id"]: m["standing"] for m in read(client, f"/switching-plans/{pid}")["added_by_the_utility"]["rule_measures"]}


def review(client, pid):
    rows = [{"rule_id": f"SR-{n}", "what_the_plan_shows": "As the system measured it.", "mark": "met"} for n in range(1, 9)]
    r = client.post(f"/outage/switching-plans/{pid}/reviews", headers=H,
                    json={"rows": rows, "proposal": "for the control engineer, complete"})
    assert r.status_code == 200, r.text


class Unchanged:
    """Nothing in the store, its counters included, differs after the block."""

    def __init__(self, store):
        self.store = store

    def __enter__(self):
        self.before = copy.deepcopy((self.store.data, self.store.counters))

    def __exit__(self, kind, *_):
        assert kind is not None or (self.store.data, self.store.counters) == self.before


def refused(store, call, *args, says=(), **kwargs):
    with Unchanged(store):
        body = call(*args, **kwargs)
    assert body["applied"] is False
    for words in says:
        assert words in body["detail"], body["detail"]
    if not body["detail"].startswith("The request is not valid."):
        assert body["detail"].endswith("Nothing was changed.")
    return body["detail"]


# ------------------------------------------------------------------ the decision
def test_swp_8001_is_approved_by_the_control_engineer_who_is_on_no_plan_and_only_once(client, store):
    others = copy.deepcopy({k: v for k, v in store.data.items() if k != "ou_sw_plans"})
    done = decide(client, "swp-8001", " stf-206 ", note=" Weather checked. ")
    assert done["kind"] == "change" and done["applied"] is True and done["status"] == "approved"
    assert done["decision"] == {"decision": "approved", "staff_id": GARRAN, "name": "Isolde Garran", "role": "control engineer",
                                "on": TODAY, "note": "Weather checked."}
    assert done["message"] == ("SWP-8001 is approved by Isolde Garran, control engineer, on 30 Nov 2026. No permit was issued and no "
                               "device was operated.")
    held = read(client, "/switching-plans/SWP-8001")
    assert held["status"] == "approved" and held["decision"] == done["decision"]
    assert [p["id"] for p in read(client, "/switching-plans?status=approved")["items"]] == ["SWP-8001"]
    assert client.get("/admin/state", headers=H).json()["counts"]["switching plans submitted for checking"] == 3
    assert {k: v for k, v in store.data.items() if k != "ou_sw_plans"} == others
    for decision in ("approve", "return"):
        refused(store, decide, client, "SWP-8001", GARRAN, decision, 409, reasons=REASON,
                says=["already decided: approved, by Isolde Garran on 30 Nov 2026", "(AU-10)"])


@pytest.mark.parametrize("who, part", [(BRENNICK, "Tomas Brennick is its author"), (MORROW, "Halde Morrow is its checker"),
                                       (ASKELY, "Ruben Askely is the holder of its permit")])
@pytest.mark.parametrize("decision", ["approve", "return"])
def test_a_control_engineer_on_the_plan_does_not_decide_on_it(client, store, who, part, decision):
    refused(store, decide, client, "SWP-8001", who, decision, 409, reasons=REASON, says=[part + " on SWP-8001.", "(AU-1)"])


@pytest.mark.parametrize("pid, against, met", [("SWP-8002", ["SR-1", "SR-2", "SR-6"], ["SR-3", "SR-4", "SR-5", "SR-7", "SR-8"]),
                                               ("SWP-8004", ["SR-5", "SR-8"], ["SR-1", "SR-2", "SR-3", "SR-4", "SR-6", "SR-7"])])
def test_a_plan_with_a_rule_against_it_is_returned_and_never_approved(client, store, pid, against, met):
    measures = {m["rule_id"]: m for m in read(client, f"/switching-plans/{pid}")["added_by_the_utility"]["rule_measures"]}
    text = refused(store, decide, client, pid, GARRAN, status=409, grounds="It is urgent.")
    for rule in against:
        assert f"{rule}, {measures[rule]['standing']}: {measures[rule]['sentence']}" in text
    assert not any(f"{rule}, " in text.split("against it.")[1] for rule in met)
    for blank in (*BLANKS, None):
        refused(store, decide, client, pid, GARRAN, "return", 422, reasons=blank, says=["no reasons are given"])
    outage = store.data["ou_sw_plans"][pid]["outage_id"]
    done = decide(client, pid, GARRAN, "Return", reasons=REASON)
    assert done["status"] == "returned to its author" and done["decision"]["reasons"] == REASON
    assert done["message"].endswith(f"The planned outage {outage} stays on file.") and store.data["ou_outages"][outage]["status"] == "open"
    refused(store, decide, client, pid, GARRAN, status=409, says=["already decided: returned"])
    refused(store, schedule, client, pid, status=409, says=["already decided: returned"])


def test_a_disagreement_is_told_as_one(client, store):
    assert "SR-5, disagree: SWP-8004 says 45 customers" in refused(store, decide, client, "SWP-8004", GARRAN, status=409)


def test_a_rule_that_cannot_be_told_stands_against_the_plan(client, store):
    store.data["ou_sw_plans"]["SWP-8001"]["customers_off_supply_in_the_plan"] = None
    refused(store, decide, client, "SWP-8001", GARRAN, status=409, says=["SR-5 stands against it", "SR-5, not stated:"])


def test_swp_8003_is_for_the_control_manager_with_grounds(client, store):
    for decision in ("approve", "return"):
        refused(store, decide, client, "SWP-8003", GARRAN, decision, 409, reasons=REASON, grounds="Known work.",
                says=["the gas network", "the control manager decides and gives grounds. (AU-2)"])
    for blank in (*BLANKS, None):
        refused(store, decide, client, "SWP-8003", ORRICK, status=422, grounds=blank, says=["(AU-2)", "no grounds are given"])
    done = decide(client, "SWP-8003", ORRICK, grounds="The bypass holds the supply.")
    assert done["status"] == "approved" and done["decision"]["role"] == "control manager"
    assert done["decision"]["grounds"] == "The bypass holds the supply."


def test_swp_8003_may_be_returned_by_the_control_manager_with_reasons(client, store):
    refused(store, decide, client, "SWP-8003", ORRICK, "return", 422, grounds="Known work.", says=["no reasons are given"])
    done = decide(client, "SWP-8003", ORRICK, "return", reasons=REASON)
    assert done["status"] == "returned to its author" and "stays on file" not in done["message"]


def test_the_control_manager_does_not_decide_on_a_plan_the_rules_cover(client, store):
    refused(store, decide, client, "SWP-8001", ORRICK, status=409, grounds="Mine to say.", says=["The switching rules cover SWP-8001", "(AU-1)"])


def test_who_is_named_must_be_staff_with_the_role(client, store):
    for call in (decide, schedule):
        for blank in BLANKS:
            refused(store, call, client, "SWP-8001", blank, status=422, says=["no staff id is given"])
        refused(store, call, client, "SWP-8001", "STF-299", status=404, says=["STF-299"])
        refused(store, call, client, "SWP-8001", CARE, status=409, says=["care agent"])
        refused(store, call, client, "SWP-8099", GARRAN, status=404, says=["No switching plan with id SWP-8099."])
    refused(store, decide, client, "SWP-8001", CASTELL, status=409, says=["switching planner"])
    refused(store, schedule, client, "SWP-8001", ORRICK, status=409, says=["control manager"])


def test_the_saved_review_a_change_rests_on_must_be_held(client, store):
    pid = arrive(client)
    refused(store, schedule, client, pid, status=409, draft_version=1, says=[f"{pid} has no saved review with version 1."])
    review(client, pid)
    assert schedule(client, pid, draft_version=1)["outage"]["put_on_file"]["review_version"] == 1
    refused(store, decide, client, pid, GARRAN, status=409, draft_version=2, says=["no saved review with version 2."])
    assert decide(client, pid, GARRAN, draft_version=1)["decision"]["review_version"] == 1


# ------------------------------------------------------------------ the planned outage
@pytest.mark.parametrize("n, tx, customers, starts, last", [
    (0, "TX-613", 77, "2026-12-21T09:00", "2026-12-15"), (1, "TX-642", 55, "2026-12-22T09:00", "2026-12-16"),
    (2, "TX-653", 70, "2026-12-23T09:00", "2026-12-17")])
def test_an_arrived_plan_waits_for_its_planned_outage_and_is_then_approved(client, store, n, tx, customers, starts, last):
    pid = [arrive(client) for _ in range(n + 1)][-1]
    assert pid == f"SWP-805{n + 1}"
    refused(store, decide, client, pid, GARRAN, status=409, says=[f"{pid} cannot be approved: SR-7 stands against it."])
    done = schedule(client, pid)
    o = done["outage"]
    assert done["kind"] == "change" and done["outage_id"] == "OUT-7051" and done["last_day_to_send_the_notices"] == last
    assert (o["kind"], o["status"], o["device_id"], o["customers_affected"], o["start"], o["end"], o["switching_plan_id"]) == (
        "planned", "open", tx, customers, starts, starts[:11] + "12:00", pid)
    assert o["put_on_file"] == {"staff_id": LINDQVANE, "name": "Pia Lindqvane", "role": "switching planner", "on": TODAY}
    held = read(client, f"/switching-plans/{pid}")
    assert held["outage_id"] == "OUT-7051" and held["status"] == "submitted for checking" and "decision" not in held
    assert set(sr(client, pid).values()) == {"met"}
    case = read(client, "/outages/OUT-7051/notice-case")["added_by_the_utility"]
    nr1 = case["rule_measures"][0]
    assert nr1["last_day_to_send"] == last and nr1["standing"] == "inside the term" and case["affected"][0]["customers"] == customers
    letter = next(r for r in case["rows"] if r["template_id"] == "TPL-U3")["template_text_with_the_values"]
    assert "to carry out work on the local electricity transformer at " in letter and "cannot be told" not in letter
    refused(store, schedule, client, pid, status=409, says=[f"{pid} already has the outage OUT-7051"])
    assert decide(client, pid, GARRAN)["status"] == "approved"


@pytest.mark.parametrize("pid, oid", [("SWP-8001", "OUT-7009"), ("SWP-8002", "OUT-7005"), ("SWP-8004", "OUT-7008")])
def test_a_plan_has_one_planned_outage(client, store, pid, oid):
    refused(store, schedule, client, pid, GARRAN, 409, says=[f"{pid} already has the outage {oid} on file"])


def test_the_gas_plan_asks_for_no_planned_outage(client, store):
    refused(store, schedule, client, "SWP-8003", status=409, says=["the gas network", "SR-7 asks for no planned outage"])


def test_the_term_of_nr_1_exactly_kept_and_missed_by_a_day(client, store):
    pid = arrive(client)
    p = store.data["ou_sw_plans"][pid]
    p["window_start"], p["window_end"] = at(TODAY_D, -3, "09:00"), at(TODAY_D, -3, "12:00")
    refused(store, schedule, client, pid, status=409,
            says=["starts on 3 Dec 2026 at 09:00", "(NR-1)", "The last day to send was 27 Nov 2026",
                  "The earliest day the work could start with the term kept is 4 Dec 2026."])
    p["window_start"], p["window_end"] = at(TODAY_D, -4, "09:00"), at(TODAY_D, -4, "12:00")
    assert schedule(client, pid)["last_day_to_send_the_notices"] == TODAY


def test_the_planned_outage_takes_an_id_of_its_own_beside_the_other_arrivals(client, store):
    client.post("/admin/simulate/outage", headers=H)
    pid = arrive(client)
    assert schedule(client, pid, GARRAN)["outage_id"] == "OUT-7052"
    assert store.data["ou_outages"]["OUT-7052"]["opened_by"] == "Isolde Garran, control engineer"
    assert client.post("/admin/simulate/outage", headers=H).json()["item_id"] == "OUT-7053"


# ------------------------------------------------------------------ odd input, the doors, reset, other dates
@pytest.mark.parametrize("path, who", [("decision", "decided_by"), ("planned-outage", "scheduled_by")])
def test_odd_input_is_refused_and_never_an_error_of_the_service(client, store, path, who):
    url = f"/outage/switching-plans/SWP-8001/{path}"
    good = {"decision": "approve", who: GARRAN} if path == "decision" else {who: GARRAN}
    odd = [[], "approve", None, 7, {}, {**good, who: None}, {**good, who: 206}, {**good, "draft_version": 0},
           {**good, "draft_version": -1}, {**good, "draft_version": 1.5}, {**good, "draft_version": "one"}, {**good, "note": ["x"]},
           {**good, "status": "approved"}]
    if path == "decision":
        odd += [{who: GARRAN}, {**good, "decision": "reject"}, {**good, "decision": None}, {**good, "reasons": 5}, {**good, "grounds": {}}]
    with Unchanged(store):
        for body in odd:
            assert client.post(url, headers=H, json=body).status_code == 422, body
        assert client.post(url, headers=H, json={**good, "draft_version": 10 ** 30}).status_code == 409
        for field in ("note", who):  # half of a character, which JSON can carry and no answer can write out
            raw = json.dumps({**good, field: "STF@206"}).replace("@", "\\ud800")
            assert client.post(url, headers={**H, "Content-Type": "application/json"}, content=raw).status_code == 422
        assert client.post(url, json=good).status_code == 401
        for plan in ("%00", "x" * 500, "%C2%A0", "8001"):
            assert client.post(f"/outage/switching-plans/{plan}/{path}", headers=H, json=good).status_code == 404


def test_the_changes_are_listed_and_reset_puts_the_outage_system_back(client, store):
    pid = arrive(client)
    schedule(client, pid)
    decide(client, pid, GARRAN)
    body = client.get("/admin/changes", headers=H).json()
    assert body["record_sets"]["ou_outages"]["added"] == ["OUT-7051"] and body["record_sets"]["ou_sw_plans"]["added"] == [pid]
    assert body["changed_by"] == {"outage": ["ou_outages", "ou_sw_plans"]}
    client.post("/admin/reset/outage", headers=H)
    assert store.data == build_all(TODAY_D)
    assert schedule(client, arrive(client))["outage_id"] == "OUT-7051"


def test_the_same_changes_over_mcp(client, store):
    def call(name, **arguments):
        reply = client.post("/outage/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                            "params": {"name": name, "arguments": arguments}}).json()
        return json.dumps(reply), reply["result"].get("isError", False)

    pid = arrive(client)
    assert call("schedule_planned_outage", plan_id=pid, scheduled_by=LINDQVANE)[1] is False
    text, wrong = call("decide_switching_plan", plan_id="SWP-8002", decision="approve", decided_by=GARRAN)
    assert wrong and "Nothing was changed." in text
    assert call("decide_switching_plan", plan_id=pid, decision="approve", decided_by=GARRAN)[1] is False
    assert store.data["ou_sw_plans"][pid]["status"] == "approved" and store.data["ou_sw_plans"]["SWP-8002"]["status"] == "submitted for checking"


def test_the_two_operations_are_changes_and_the_reads_change_nothing(client, store):
    doc = client.get("/outage/openapi.json").json()
    ops = {op["operationId"]: op for item in doc["paths"].values() for op in item.values()}
    for name in ("decide_switching_plan", "schedule_planned_outage"):
        assert ops[name]["x-effect"] == "change" and ops[name]["summary"].endswith("(change)")
    with Unchanged(store):
        for pid in store.data["ou_sw_plans"]:
            assert "decision" not in read(client, f"/switching-plans/{pid}")


@pytest.mark.parametrize("day", DATES)
def test_the_cases_stand_on_other_utility_dates(day):
    today = date.fromisoformat(day)
    app = create_app(make_env(UTILITY_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as c:
        refused(store, decide, c, "SWP-8001", MORROW, status=409, says=["its checker"])
        assert decide(c, "SWP-8001", GARRAN)["decision"]["on"] == day
        refused(store, decide, c, "SWP-8002", GARRAN, status=409, says=["SR-1, SR-2 and SR-6 stand"])
        refused(store, decide, c, "SWP-8004", GARRAN, status=409, says=["SR-5 and SR-8 stand"])
        refused(store, decide, c, "SWP-8003", GARRAN, status=409, says=["(AU-2)"])
        assert decide(c, "SWP-8003", ORRICK, grounds="The bypass holds the supply.")["status"] == "approved"
        for pid in ("SWP-8002", "SWP-8004"):
            refused(store, schedule, c, pid, status=409, says=["already has the outage"])
            assert decide(c, pid, GARRAN, "return", reasons=REASON)["status"] == "returned to its author"
        for _ in range(3):
            pid = arrive(c)
            refused(store, decide, c, pid, GARRAN, status=409, says=["SR-7 stands"])
            done = schedule(c, pid)
            assert done["last_day_to_send_the_notices"] == last_day_to_send(done["outage"]["start"]) >= day
            assert decide(c, pid, GARRAN)["status"] == "approved"
        # The earliest start NR-1 leaves, and the day before it, on this date.
        first = today
        while date.fromisoformat(last_day_to_send(first.isoformat())) < today:
            first += timedelta(days=1)
        assert is_working_day(first)
        pid = arrive(c)
        p = store.data["ou_sw_plans"][pid]
        for start, status in ((first - timedelta(days=1), 409), (first, 200)):
            p["window_start"], p["window_end"] = f"{start}T09:00", f"{start}T12:00"
            answer = schedule(c, pid, status=status)
            if status == 409:
                assert f"with the term kept is {long_date(first.isoformat())}." in answer["detail"]
