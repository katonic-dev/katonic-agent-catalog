"""The three changes on a release request, each made in the name of a member of staff: the decision, the lift of a hold and the
payment on a charge. Every case of scenarios/terminal-release.md, allowed and refused, the arrivals, odd input and other dates."""
import copy
import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from port_demo.app import create_app
from port_demo.seed import build_all
from port_demo.seed_registry import read_container_number
from conftest import H, TODAY, make_env

OFFICER, MANAGER, CASHIER = "STF-905", "STF-906", "STF-907"
BLOCKED = "for the release desk officer, release blocked: items to clear first"
COMPLETE = "for the release desk officer, records to complete first"
CLEAR = "for the release desk officer, nothing blocks release"
BLANK = ("", "   ", "\t", "\u00a0", "\u200b", "\u3164")
BASE = "/terminal/release-requests/"
NOT_DECIDED, NOT_LIFTED, NOT_RECORDED = "Nothing was decided or released.", "Nothing was lifted.", "No payment was recorded."
DATES = ["2026-12-25", "2026-12-26", "2026-12-31", "2027-01-01", "2027-01-31", "2027-02-28", "2027-03-09", "2027-04-01",
         "2027-04-03", "2027-10-31", "2028-02-29", "2028-03-01", "2028-04-02", "2028-12-31"]


def get(client, path, status=200):
    r = client.get(BASE + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def proposal(client, rid):
    return get(client, f"{rid}/check")["added_by_the_operator"]["proposal_the_rules_give"]


def standing(client, rid, item):
    rows = get(client, f"{rid}/check")["added_by_the_operator"]["rule_measures"]
    return next(r["standing"] for r in rows if r["item"] == item)


def check(client, rid, words=None):
    """The check saved as the agent saves it, with the proposal the rules give."""
    body = {"rows": [{"item": "an item", "what_the_records_show": "a sentence", "mark": "clear"}],
            "proposal": words or proposal(client, rid)}
    r = client.post(f"{BASE}{rid}/release-checks", headers=H, json=body)
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def change(client, path, body, status=200, says=()):
    """One change. A refusal says why, ends by saying that nothing was done, and leaves every record as it was."""
    held = client.app.state.ctx.store
    before = copy.deepcopy(held.data)
    r = client.post(BASE + path, headers=H, json=body)
    assert r.status_code == status, r.text
    out = r.json()
    for words in [says] if isinstance(says, str) else says:
        assert words in (out["message"] if status == 200 else out["detail"]), out
    if status == 200:
        assert out["applied"] is True and out["kind"] == "change"
        assert {k for k in held.data if held.data[k] != before[k]} == {"tm_release_requests"}
    else:
        assert out["applied"] is False and held.data == before
        if status != 422:
            assert out["detail"].endswith((NOT_DECIDED, NOT_LIFTED, NOT_RECORDED)), out
    return out


def decide(client, rid, who=OFFICER, decision="release", status=200, says=(), **more):
    return change(client, f"{rid}/decision", {"decision": decision, "decided_by": who, **more}, status, says)


def lift(client, rid, hold, when, who=OFFICER, status=200, says=(), **more):
    return change(client, f"{rid}/holds/{hold}/lift", {"lifted_at": when, "reference": "REL-88121", "lifted_by": who, **more},
                  status, says)


def pay(client, rid, charge, amount, ref, who=CASHIER, status=200, says=(), on=None, **more):
    today = client.app.state.ctx.settings.port_today.isoformat()
    return change(client, f"{rid}/charge-payments", {"charge": charge, "amount_usd": amount, "reference": ref, "received_by": who,
                                                     "received_on": on or today, **more}, status, says)


# ------------------------------------------------------------------ the decision
def test_rrq_5401_is_released_once_on_a_delivery_order_valid_to_the_day_itself(client):
    decide(client, "RRQ-5401", status=409, says=["No container release check is saved on RRQ-5401", "(DA-3)"])
    version = check(client, "RRQ-5401")
    done = decide(client, " rrq-5401 ", note="gate 4")
    entry = done["decision"]
    assert {k: v for k, v in entry.items() if k != "decided_at"} == {
        "decision": "release", "draft_version": version, "note": "gate 4", "decided_by": OFFICER,
        "decided_by_name": "Idris Fallowell", "role": "release desk officer", "decided_on": TODAY}
    held = get(client, "RRQ-5401")
    assert held["state"] == done["state"] == "released" and held["decision"] == entry
    assert get(client, "RRQ-5401/check")["decision"] == entry
    for who, decision in ((OFFICER, "release"), (MANAGER, "refuse")):
        decide(client, "RRQ-5401", who, decision, 409, ["RRQ-5401 is already decided (release)", "(DA-2)"], reasons="a reason")
    lift(client, "RRQ-5401", "HLD-5401", TODAY + "T09:00", status=409, says="already decided")
    pay(client, "RRQ-5401", "storage", 1, "R-1", status=409, says="already decided")


@pytest.mark.parametrize("rid, words", [
    ("RRQ-5402", ["Line hold HLD-5403: blocks release (CR-4)", "(DA-4)"]),
    ("RRQ-5403", ["Storage charge: blocks release (CR-5)", "USD 240.00 outstanding"]),
    ("RRQ-5404", ["Delivery order SRS-DO-77310: blocks release (CR-3)", "28 Nov 2026"]),
    ("RRQ-5405", ["Reefer power charge: cannot tell (CR-6)", "No amount is recorded"])])
def test_what_stands_in_the_way_stops_every_role_and_a_refusal_needs_reasons(client, rid, words):
    check(client, rid)
    for who in (OFFICER, MANAGER):
        decide(client, rid, who, status=409, says=words, grounds="the haulier is waiting")
    for blank in BLANK:
        decide(client, rid, decision="refuse", status=422, says="needs its reasons", reasons=blank)
    done = decide(client, rid, decision="refuse", reasons=" what the check names ")
    assert done["state"] == "refused" == get(client, rid)["state"] and done["decision"]["reasons"] == "what the check names"
    decide(client, rid, status=409, says="already decided (refuse)")


@pytest.mark.parametrize("lifted", [False, True])
def test_rrq_5406_belongs_to_the_duty_manager_with_grounds_also_when_the_hold_is_lifted(client, lifted):
    if lifted:
        lift(client, "RRQ-5406", "HLD-5406", TODAY + "T08:00", says="of port health")
    assert standing(client, "RRQ-5406", "Port health hold HLD-5406") == "rules silent"
    assert proposal(client, "RRQ-5406") == COMPLETE
    check(client, "RRQ-5406")
    for decision in ("release", "refuse"):
        decide(client, "RRQ-5406", decision=decision, status=409, says=["(CR-7)", "terminal duty manager (DA-4)"],
               grounds="g", reasons="r")
    for blank in BLANK:
        decide(client, "RRQ-5406", MANAGER, status=422, says=["needs its grounds (DA-4)", NOT_DECIDED], grounds=blank)
    done = decide(client, "RRQ-5406", MANAGER, grounds="the plant health office's clearance is on file")
    assert done["state"] == "released" and done["decision"]["role"] == "terminal duty manager"


def test_the_officer_refuses_where_a_row_blocks_beside_a_silent_one(client, store):
    x = store.data["tm_release_requests"]["RRQ-5406"]
    x["charges"][0]["paid"] = 0.0
    check(client, "RRQ-5406")
    decide(client, "RRQ-5406", MANAGER, status=409, says="Terminal handling charge: blocks release", grounds="g")
    decide(client, "RRQ-5406", decision="refuse", reasons="terminal handling is unpaid")


def test_who_may_decide_and_on_which_draft(client):
    check(client, "RRQ-5401", BLOCKED)
    decide(client, "RRQ-5401", status=409, says=["The rules give: " + CLEAR, "(DA-3)"])
    check(client, "RRQ-5401")
    decide(client, "RRQ-5401", status=409, says="Version 1", draft_version=1)
    decide(client, "RRQ-5401", status=409, says="no saved container release check with version 3", draft_version=3)
    decide(client, "RRQ-5401", CASHIER, status=409, says=["is the terminal cashier", "(DA-1)"])
    for nobody in ("STF-999", "Idris Fallowell"):
        decide(client, "RRQ-5401", nobody, status=404)
    for blank in BLANK:
        decide(client, "RRQ-5401", blank, status=422)
    decide(client, "RRQ-5499", status=404, says="RRQ-5499")
    decide(client, "RRQ-5401", MANAGER, draft_version=2)


# ------------------------------------------------------------------ the lift of a hold
def test_rrq_5402_hold_lifted_checked_again_and_released(client):
    check(client, "RRQ-5402")
    done = lift(client, "rrq-5402", " hld-5403 ", TODAY + " 09:15:40", says=["30 Nov 2026 at 09:15", "REL-88121 of the line"])
    assert done["hold"]["released_at"] == TODAY + "T09:15"
    assert {k: v for k, v in done["hold"]["lift"].items() if k != "recorded_at"} == {
        "reference": "REL-88121", "recorded_by": OFFICER, "recorded_by_name": "Idris Fallowell", "role": "release desk officer",
        "recorded_on": TODAY}
    assert get(client, "RRQ-5402")["holds"][1] == done["hold"] and get(client, "RRQ-5402")["state"] == "asked"
    assert proposal(client, "RRQ-5402") == CLEAR
    decide(client, "RRQ-5402", status=409, says="Save a new container release check first (DA-3)")
    check(client, "RRQ-5402")
    decide(client, "RRQ-5402")
    assert set(client.get("/admin/changes", headers=H).json()["record_sets"]["tm_release_requests"]["changed"]) == {"RRQ-5402"}


def test_when_a_hold_can_be_lifted_and_by_whom(client):
    lift(client, "RRQ-5402", "HLD-5402", TODAY + "T09:00", status=409, says="already lifted: released 27 Nov 2026 at 10:00")
    lift(client, "RRQ-5402", "HLD-5403", "2026-11-28T16:00", status=409, says="placed 28 Nov 2026 at 16:20")
    lift(client, "RRQ-5402", "HLD-5403", "2026-11-28T16:19", status=409, says="is before it")
    lift(client, "RRQ-5402", "HLD-5403", "2026-12-01T00:00", status=409, says="after the operator date, 30 Nov 2026")
    lift(client, "RRQ-5402", "HLD-5406", TODAY + "T09:00", status=404, says="HLD-5402 and HLD-5403")
    lift(client, "RRQ-5403", "HLD-5403", TODAY + "T09:00", status=404, says="The holds on RRQ-5403: none.")
    lift(client, "RRQ-5499", "HLD-5403", TODAY + "T09:00", status=404)
    lift(client, "RRQ-5402", "HLD-5403", TODAY + "T09:00", "STF-999", status=404)
    for who in (MANAGER, CASHIER):
        lift(client, "RRQ-5402", "HLD-5403", TODAY + "T09:00", who, status=409, says="(DA-1)")
    for blank in BLANK:
        lift(client, "RRQ-5402", "HLD-5403", TODAY + "T09:00", status=422, reference=blank)
        lift(client, "RRQ-5402", "HLD-5403", TODAY + "T09:00", blank, status=422)
    for wrong in ("2026-11-30", "2026-11-31T09:00", "2027-02-29T09:00", "2026-11-30T24:01", "2026-11-30T09:00Z",
                  "2026-11-30T09:00+02:00", "20261130T0900", "0000-01-01T00:00", "09:00", "", None, 5, {}, "9" * 400):
        lift(client, "RRQ-5402", "HLD-5403", wrong, status=422)
    lift(client, "RRQ-5402", "HLD-5403", "2026-11-28T16:20")  # the minute it was placed
    lift(client, "RRQ-5402", "HLD-5403", TODAY + "T09:00", status=409, says="already lifted")


def test_a_hold_can_be_lifted_to_the_last_minute_of_the_operator_date(client):
    lift(client, "RRQ-5402", "HLD-5403", TODAY + "T23:59")


# ------------------------------------------------------------------ the payment on a charge
def test_rrq_5403_paid_in_two_parts_to_the_cent_and_released(client):
    check(client, "RRQ-5403")
    pay(client, "RRQ-5403", "storage", 240.01, "TT-1", status=409, says=["USD 240.01 is more", "USD 240.00 outstanding (DA-6)"])
    first = pay(client, "RRQ-5403", "Storage charge", 239.99, "TT-4401", says="USD 0.01 outstanding")
    assert first["charge"]["paid"] == 239.99 and proposal(client, "RRQ-5403") == BLOCKED
    decide(client, "RRQ-5403", status=409, says="USD 0.01 outstanding")
    for again in ("TT-4401", "tt 4401", " TT4401 "):
        pay(client, "RRQ-5403", "storage", 0.01, again, status=409, says="The reference TT-4401 is already recorded: USD 239.99")
    pay(client, "RRQ-5403", "storage", 0.02, "TT-4402", status=409, says="USD 0.01 outstanding")
    second = pay(client, "RRQ-5403", "storage", 0.01, "TT-4402", says="USD 0.00 outstanding", on="2026-11-29")
    charge = get(client, "RRQ-5403")["charges"][0]
    assert charge == second["charge"] and charge["paid"] == charge["amount"] == 240.0 and charge["paid_on"] == TODAY
    assert [r["amount_usd"] for r in charge["receipts"]] == [239.99, 0.01]
    assert {k: v for k, v in second["receipt"].items() if k != "recorded_at"} == {
        "amount_usd": 0.01, "received_on": "2026-11-29", "reference": "TT-4402", "recorded_by": CASHIER,
        "recorded_by_name": "Piers Womack", "role": "terminal cashier", "recorded_on": TODAY}
    totals = get(client, "RRQ-5403/check")["added_by_the_operator"]["totals_sentence"]
    assert totals == "Charges due USD 485.00, paid USD 485.00, outstanding USD 0.00."
    assert proposal(client, "RRQ-5403") == CLEAR
    pay(client, "RRQ-5403", "storage", 0.01, "TT-4403", status=409, says="USD 0.00 outstanding (DA-6)")
    decide(client, "RRQ-5403", status=409, says="(DA-3)")
    check(client, "RRQ-5403")
    decide(client, "RRQ-5403")


def test_what_cannot_be_paid(client):
    pay(client, "RRQ-5405", "reefer power", 10, "TT-1", status=409, says="(CR-6)")
    pay(client, "RRQ-5401", "storage", 1.00, "TT-1", status=409, says=["USD 0.00 outstanding", "(DA-6)"])
    pay(client, "RRQ-5403", "reefer power", 10, "TT-1", status=404, says="storage, terminal handling and demurrage")
    pay(client, "RRQ-5499", "storage", 10, "TT-1", status=404)
    pay(client, "RRQ-5403", "storage", 10, "TT-1", "STF-999", status=404)
    for who in (OFFICER, MANAGER):
        pay(client, "RRQ-5403", "storage", 10, "TT-1", who, status=409, says="(DA-1)")
    pay(client, "RRQ-5403", "storage", 10, "TT-1", status=409, says="after the operator date", on="2026-12-01")
    for early in ("0001-01-01", "2016-11-30", "2026-11-26"):  # its terminal handling was paid on 27 Nov 2026
        pay(client, "RRQ-5403", "storage", 10, "TT-1", status=409, says=["is before 27 Nov 2026", "(DA-6)"], on=early)
    pay(client, "RRQ-5403", "storage", 1e300, "TT-1", status=409, says="(DA-6)")
    for wrong in (0, -0.01, -5, 0.001, 239.999, 1e-9, True, "ten", "", None, [], {}):
        pay(client, "RRQ-5403", "storage", wrong, "TT-1", status=422)
    for day in ("2026-11-31", "2027-02-29", "2026-11-30T10:00", "30 Nov 2026"):
        pay(client, "RRQ-5403", "storage", 10, "TT-1", status=422, on=day)
    for blank in BLANK:
        pay(client, "RRQ-5403", "storage", 10, blank, status=422)
        pay(client, "RRQ-5403", blank, 10, "TT-1", status=422)
        pay(client, "RRQ-5403", "storage", 10, "TT-1", blank, status=422)


def test_a_payment_is_taken_from_the_first_day_the_requests_records_give(client):
    pay(client, "RRQ-5403", "storage", 10, "TT-1", on="2026-11-27")
    pay(client, "RRQ-5403", "storage", 10, "TT-2", on="2026-11-27")
    arrived = [client.post("/admin/simulate/release-request", headers=H).json()["item_id"] for _ in range(2)][1]
    pay(client, arrived, "storage", 10, "TT-3", status=409, says="is before 30 Nov 2026", on="2026-11-29")
    pay(client, arrived, "storage", 10, "TT-3")


def test_one_reference_is_one_payment_on_any_request(client):
    arrived = [client.post("/admin/simulate/release-request", headers=H).json()["item_id"] for _ in range(2)][1]
    pay(client, "RRQ-5403", "storage", 100, "TT-7")
    pay(client, arrived, "storage", 100, "TT/7", status=409, says="on the storage charge of RRQ-5403")


# ------------------------------------------------------------------ odd input, reset, MCP
CALLS = {"decision": {"decision": "release", "decided_by": OFFICER},
         "holds/HLD-5403/lift": {"lifted_at": TODAY + "T09:00", "reference": "R", "lifted_by": OFFICER},
         "charge-payments": {"charge": "terminal handling", "amount_usd": 1, "received_on": TODAY, "reference": "R",
                             "received_by": CASHIER}}


@pytest.mark.parametrize("path", CALLS)
def test_a_body_that_is_not_what_is_asked_is_refused(client, store, path):
    good, before = CALLS[path], copy.deepcopy(store.data)
    odd = [b"[]", b"null", b'"text"', b"5", b"{", b"", b"{}", json.dumps({**good, "amount": 5}).encode(),
           json.dumps({**good, "draft_version": 10 ** 30}).encode()]
    odd += [json.dumps({**good, name: value}).encode() for name in good for value in (None, [], {}, True)]
    odd += [json.dumps({k: v for k, v in good.items() if k != name}).encode() for name in good]
    if path == "charge-payments":
        odd += [json.dumps({**good, "amount_usd": x}).encode() for x in (float("nan"), float("inf"), 10 ** 400)]
    for body in odd:
        r = client.post(f"{BASE}RRQ-5402/{path}", headers={**H, "Content-Type": "application/json"}, content=body)
        assert 400 <= r.status_code < 500 and r.json()["applied"] is False, (body[:80], r.status_code)
    for rid in ("RRQ", "%00", "RRQ-5402%27", "x" * 500):
        assert client.post(f"{BASE}{rid}/{path}", headers=H, json=good).status_code == 404
    assert store.data == before
    assert client.post(f"{BASE}RRQ-5402/{path}", json=good).status_code == 401


def test_a_reset_puts_every_change_back_and_untouched_requests_answer_as_before(client, store):
    others = {rid: get(client, f"{rid}/check") for rid in ("RRQ-5401", "RRQ-5404", "RRQ-5405")}
    lift(client, "RRQ-5402", "HLD-5403", TODAY + "T09:00")
    pay(client, "RRQ-5403", "storage", 240, "TT-1")
    check(client, "RRQ-5402")
    decide(client, "RRQ-5402")
    assert others == {rid: get(client, f"{rid}/check") for rid in others}
    changed = client.get("/admin/changes", headers=H).json()
    assert set(changed["record_sets"]) == {"tm_release_requests"} and set(changed["changed_by"]) == {"terminal"}
    assert set(changed["record_sets"]["tm_release_requests"]["changed"]) == {"RRQ-5402", "RRQ-5403"}
    client.post("/admin/reset/terminal", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


def test_the_same_changes_over_mcp(client):
    def call(tool, **args):
        r = client.post("/terminal/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                           "params": {"name": tool, "arguments": args}}).json()["result"]
        return r.get("isError", False), r["content"][0]["text"]

    failed, text = call("record_container_charge_payment", request_id="RRQ-5403", charge="storage", amount_usd=240,
                        received_on=TODAY, reference="TT-1", received_by=CASHIER)
    assert not failed and json.loads(text)["charge"]["paid"] == 240.0
    failed, text = call("lift_container_hold", request_id="RRQ-5402", hold_id="HLD-5403", lifted_at=TODAY + "T09:00",
                        reference="R", lifted_by=OFFICER)
    assert not failed and json.loads(text)["hold"]["released_at"] == TODAY + "T09:00"
    failed, text = call("decide_release_request", request_id="RRQ-5404", decision="release", decided_by=OFFICER)
    assert failed and NOT_DECIDED in text


# ------------------------------------------------------------------ the arrivals and other dates
def test_the_arrivals_one_clear_and_one_with_storage_unpaid(client, store):
    made = [client.post("/admin/simulate/release-request", headers=H).json() for _ in range(40)]
    ids = [m["item_id"] for m in made]
    assert ids[:2] == ["RRQ-5470", "RRQ-5471"] and "RRQ-5499" not in ids and len(set(ids)) == 40
    assert made[0]["message"] == (
        "A haulier asks to collect an import container: Copsey Road Freight (PTY-1130) for Ropewalk Electronics Trading "
        "(PTY-1114), ILVU 540170 0, collection planned for 30 Nov 2026. Check container release request RRQ-5470.")
    boxes = [x["container"] for x in store.data["tm_release_requests"].values()]
    assert len(set(boxes)) == 46 and all(read_container_number(b)["check_digit_right"] is True for b in boxes)
    assert [proposal(client, i) for i in ids] == [CLEAR, BLOCKED] * 20
    check(client, "RRQ-5470")
    decide(client, "RRQ-5470")
    pay(client, "RRQ-5471", "storage", 360, "TT-9", says="USD 0.00 outstanding")
    check(client, "RRQ-5471")
    decide(client, "RRQ-5471")


@pytest.mark.parametrize("day", DATES)
def test_the_cases_stand_on_other_dates(day):
    before = (date.fromisoformat(day) - timedelta(days=2)).isoformat()
    after = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
    with TestClient(create_app(make_env(PORT_TODAY=day))) as client:
        for rid in ("RRQ-5401", "RRQ-5402", "RRQ-5403", "RRQ-5404", "RRQ-5405", "RRQ-5406"):
            check(client, rid)
        decide(client, "RRQ-5401")
        lift(client, "RRQ-5402", "HLD-5402", day + "T09:00", status=409)
        lift(client, "RRQ-5402", "HLD-5403", before + "T16:19", status=409)
        lift(client, "RRQ-5402", "HLD-5403", after + "T00:00", status=409)
        lift(client, "RRQ-5402", "HLD-5403", before + "T16:20")
        pay(client, "RRQ-5403", "storage", 240.01, "A", status=409)
        pay(client, "RRQ-5403", "storage", 239.99, "A")
        pay(client, "RRQ-5403", "storage", 0.01, "B")
        for rid in ("RRQ-5402", "RRQ-5403"):
            decide(client, rid, status=409, says="(DA-3)")
            check(client, rid)
            decide(client, rid)
        for rid, rule in (("RRQ-5404", "CR-3"), ("RRQ-5405", "CR-6")):
            for who in (OFFICER, MANAGER):
                decide(client, rid, who, status=409, says=rule)
        decide(client, "RRQ-5404", decision="refuse", reasons="the delivery order has ended")
        decide(client, "RRQ-5406", status=409, says="CR-7")
        decide(client, "RRQ-5406", MANAGER, grounds="cleared by port health")
        arrived = [client.post("/admin/simulate/release-request", headers=H).json()["item_id"] for _ in range(2)]
        assert [proposal(client, i) for i in arrived] == [CLEAR, BLOCKED]
