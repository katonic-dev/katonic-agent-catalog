"""The outcome of a read exception: every case of scenarios/meter-reads.md allowed and refused, on dates to the end of 2028."""
import copy
from datetime import date

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all

ANALYST = "STF-214"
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


def path_of(xid):
    return f"/meter/read-exceptions/{xid}/outcome"


def body(outcome, **more):
    return {"outcome": outcome, "settled_by": ANALYST, "reason": "As the records show.", **more}


def done(client, xid, sent):
    r = client.post(path_of(xid), headers=H, json=sent)
    assert r.status_code == 200, r.text
    return r.json()


def batch(client, bid):
    return client.get(f"/meter/read-exception-batches/{bid}", headers=H).json()


def exception(client, bid, xid):
    return next(x for x in batch(client, bid)["exceptions"] if x["id"] == xid)


# ------------------------------------------------------------ the cases, on every date
@pytest.mark.parametrize("day", DATES)
def test_every_case_on_every_date(on, day):
    client, store = on(day)
    for xid, words in (("RX-6102", "The read is 90 kWh lower than the last actual read"), ("RX-6108", "The read is 81 kWh lower"),
                       ("RX-6103", "No use on 3 reads in a row")):
        refused(client, store, path_of(xid), body("accept the read"), 409, words, "(AU-9)")
    refused(client, store, path_of("RX-6104"), body("accept the read"), 409, "WO-9010 records the exchange: the records disagree")
    refused(client, store, path_of("RX-6107"), body("accept the read"), 409, "There is no value to accept.")
    for xid in ("RX-6101", "RX-6102", "RX-6103", "RX-6104", "RX-6108"):
        refused(client, store, path_of(xid), body("estimate"), 409, "A read is estimated only when it has no value.")
    for xid in ("RX-6105", "RX-6106"):
        for outcome in ("accept the read", "estimate", "send a reader", "meter check"):
            refused(client, store, path_of(xid), body(outcome), 409, f"{xid} is already settled, by the meter data team on", "(AU-10)")

    assert done(client, "RX-6101", body("accept the read"))["read"]["status"] == "accepted after review"
    assert done(client, "RX-6102", body("send a reader"))["batch_status"] == "awaiting review"
    assert done(client, "RX-6103", body("meter check"))["exception"]["outcome"]["decision"] == "meter check ordered"
    assert done(client, "RX-6104", body("meter check"))["batch_status"] == "settled"
    estimated = done(client, "RX-6107", body("estimate"))
    assert (estimated["read"]["value"], estimated["read"]["kind"]) == (67300, "estimated") and estimated["batch_status"] == "awaiting review"
    assert done(client, "RX-6108", body("send a reader"))["batch_status"] == "settled"
    assert client.get("/admin/state", headers=H).json()["counts"]["read exception batches awaiting review"] == 0


# ------------------------------------------------------------ what each outcome does
def test_an_accepted_read_changes_its_status_and_no_measure(on):
    client, store = on()
    before = exception(client, "RXB-611", "RX-6101")
    answer = done(client, " rx-6101", body("accept the read", note=" Seen. "))
    assert answer["applied"] is True and answer["kind"] == "change" and answer["exception_id"] == "RX-6101"
    assert answer["message"] == ("RX-6101 is settled by Quillan Dray, meter data analyst, on 30 Nov 2026. The read of 13,534 kWh was accepted. "
                                 "RXB-611 still waits for RX-6102, RX-6103 and RX-6104. No work order was raised and no bill was changed.")
    after = exception(client, "RXB-611", "RX-6101")
    assert after["status"] == "settled" and after["outcome"] == {
        "decided_on": TODAY, "decided_by": "Quillan Dray", "text": "The read of 13,534 kWh was accepted. As the records show.",
        "decision": "read accepted", "staff_id": ANALYST, "role": "meter data analyst", "reason": "As the records show.", "note": "Seen."}
    was, now = before["added_by_the_utility"], after["added_by_the_utility"]
    assert {k: v for k, v in was.items() if k != "read"} == {k: v for k, v in now.items() if k != "read"}
    listed = client.get("/meter/reads?status=accepted after review&meter_id=MTR-5101", headers=H).json()
    assert [r["id"] for r in listed["items"]] == ["RD-80007"]
    changed = client.get("/admin/changes", headers=H).json()["record_sets"]
    assert changed == {"md_exceptions": {"added": [], "removed": [], "changed": {"RX-6101": ["outcome", "status"]}},
                       "md_reads": {"added": [], "removed": [], "changed": {"RD-80007": ["status"]}}}


def test_an_estimate_is_the_last_actual_read_and_the_days_at_the_daily_average(on):
    client, _ = on()
    before = exception(client, "RXB-613", "RX-6107")["added_by_the_utility"]
    done(client, "RX-6107", body("estimate"))
    after = exception(client, "RXB-613", "RX-6107")["added_by_the_utility"]
    read = after["read"]
    assert (read["value"], read["kind"], read["source"], read["status"]) == (67300, "estimated", "worked out by the meter system", "estimated after review")
    assert read["note"] == ("Estimated as the last actual read, 64,250 on 27 Sep 2026 (RD-80099), and 61 days at the daily average of 50.0 kWh a day.")
    assert read["as_recorded"]["value"] is None and "recorded no access" in read["as_recorded"]["note"]
    assert after["no_read_can_be_used"] is True and after["what_the_records_show"][:-1] == before["what_the_records_show"]
    assert after["what_the_records_show"][-1].startswith("The read was estimated after review: 67,300 kWh.")
    assert {k: v for k, v in before.items() if k not in ("read", "what_the_records_show")} == {
        k: v for k, v in after.items() if k not in ("read", "what_the_records_show")}
    assert client.get("/meter/reads?kind=no value", headers=H).json()["count"] == 0
    assert client.get("/meter/reads?status=estimated after review", headers=H).json()["count"] == 1


@pytest.mark.parametrize("outcome, word, ordered", [("send a reader", "meter reader sent", "a visit by a meter reader at UP-4108"),
                                                    ("Meter_check", "meter check ordered", "a check of the meter at UP-4108")])
def test_a_visit_or_a_check_leaves_the_read_held_back(on, outcome, word, ordered):
    client, store = on()
    reads, orders = copy.deepcopy(store.data["md_reads"]), copy.deepcopy(store.data["am_work_orders"])
    made = done(client, "RX-6102", body(outcome))["exception"]["outcome"]
    assert made["decision"] == word and made["ordered"] == ordered
    assert store.data["md_reads"] == reads and store.data["am_work_orders"] == orders


def test_an_exception_is_settled_once_and_a_batch_when_its_last_one_is(on):
    client, store = on()
    done(client, "RX-6108", body("meter check"))
    for outcome in ("accept the read", "estimate", "send a reader", "meter check"):
        refused(client, store, path_of("RX-6108"), body(outcome), 409, "RX-6108 is already settled, by Quillan Dray on 30 Nov 2026", "(AU-10)")
    assert batch(client, "RXB-613")["status"] == "awaiting review"
    assert "Every exception of RXB-613 is settled." in done(client, "RX-6107", body("send a reader"))["message"]
    assert batch(client, "RXB-613")["added_by_the_utility"]["sentence"].startswith("RXB-613, settled: 2 exceptions")
    assert batch(client, "RXB-611")["status"] == "awaiting review"
    client.post("/admin/reset/meter", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))


# ------------------------------------------------------------ the edges of the rules, on records moved in the test's own store
def test_the_edges_of_what_is_accepted(on):
    client, store = on()
    reads = store.data["md_reads"]
    reads["RD-80043"]["value"] = 8759  # one below the last actual read of 8,760
    refused(client, store, path_of("RX-6102"), body("accept the read"), 409, "The read is 1 kWh lower")
    reads["RD-80043"]["value"] = 8760  # the same as the last actual read: not lower, and the first read with no use
    done(client, "RX-6102", body("accept the read"))
    reads["RD-80059"]["value"] = 5119  # use on the first of the three intervals: the second read in a row with no use
    done(client, "RX-6103", body("accept the read"))


def test_an_estimate_needs_no_later_read_a_last_actual_read_and_a_daily_average(on):
    client, store = on()
    reads = store.data["md_reads"]
    reads["RD-80999"] = {**reads["RD-80099"], "id": "RD-80999", "read_on": "2026-11-29", "value": 67400}
    refused(client, store, path_of("RX-6107"), body("estimate"), 409, "A later read can stand in its place: RD-80999, 67,400 kWh on 29 Nov 2026.")
    del reads["RD-80999"], reads["RD-80098"]
    refused(client, store, path_of("RX-6107"), body("estimate"), 409, "cannot give both for MTR-5120")
    del reads["RD-80099"]
    refused(client, store, path_of("RX-6107"), body("estimate"), 409, "cannot give both for MTR-5120")
    done(client, "RX-6107", body("send a reader"))


# ------------------------------------------------------------ who, the draft and odd input
def test_only_the_meter_data_analyst_settles_and_with_a_reason(on):
    client, store = on()
    for person in store.data["ut_staff"]:
        if person != ANALYST:
            refused(client, store, path_of("RX-6101"), body("accept the read", settled_by=person), 409, "This is for the meter data analyst.")
    for blank in BLANKS:
        refused(client, store, path_of("RX-6101"), body("accept the read", settled_by=blank), 422, "no staff id is given")
        refused(client, store, path_of("RX-6101"), body("accept the read", reason=blank), 422, "no reason is given")
    refused(client, store, path_of("RX-6101"), body("accept the read", settled_by="STF-299"), 404, "STF-299")


def test_an_outcome_may_rest_on_a_saved_review_of_the_batch(on):
    client, store = on()
    refused(client, store, path_of("RX-6101"), body("accept the read", draft_version=1), 409, "RXB-611 has no saved review with version 1.")
    client.post("/meter/read-exception-batches/RXB-611/reviews", headers=H, json={
        "rows": [{"exception_id": "RX-6101", "what_the_records_show": "Explained.", "proposed_action": "accept the read"}],
        "proposal": "for the meter data team, every exception has an action"})
    assert done(client, "RX-6101", body("accept the read", draft_version=1))["exception"]["outcome"]["review_version"] == 1


def test_odd_input_is_refused_and_never_an_error_of_the_service(on):
    client, store = on()
    refused(client, store, path_of("RX-6199"), body("meter check"), 404, "No read exception with id RX-6199.")
    ok = body("accept the read")
    for sent in ({}, [], "accept", None, 7, {"outcome": "accept the read"}, body("records disagree"), {**ok, "outcome": None},
                 {**ok, "settled_by": 214}, {**ok, "reason": None}, {**ok, "reason": {"a": 1}}, {**ok, "value": 67300},
                 {**ok, "draft_version": 0}, {**ok, "draft_version": "one"}):
        refused(client, store, path_of("RX-6101"), sent, 422)
    refused(client, store, path_of("RX-6101"), {**ok, "draft_version": 10 ** 30}, 409, "has no saved review with version")
    for raw in (b"{", b'{"outcome": "meter check", "settled_by": "STF-214", "reason": "\\ud800"}'):
        r = client.post(path_of("RX-6101"), headers={**H, "Content-Type": "application/json"}, content=raw)
        assert r.status_code == 422 and r.json()["applied"] is False


def test_the_same_change_over_mcp_and_the_read_of_who_may_make_it(on):
    client, store = on()
    no = mcp(client, "meter", "settle_read_exception", {"exception_id": "RX-6103", **body("accept the read")})
    assert no["isError"] is True and "AU-9" in str(no["content"]) and store.data["md_exceptions"]["RX-6103"]["status"] == "held back"
    yes = mcp(client, "meter", "settle_read_exception", {"exception_id": "RX-6103", **body("meter check")})
    assert not yes.get("isError") and store.data["md_exceptions"]["RX-6103"]["status"] == "settled"
    rules = client.get("/meter/decision-rules", headers=H).json()
    assert [r["id"] for r in rules["items"]] == ["AU-9", "AU-10"] and [p["id"] for p in rules["staff"]] == [ANALYST]
