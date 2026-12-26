"""The changes a member of staff makes in the freight system: a duty record dispatched or stood down, a delivery dispute settled,
a reefer shipment's goods released, held or rejected. Each allowed and refused case of the pages, the repeats, the blank names,
odd input, what a reset puts back, the arrival reefer-delivery, and the same answers on other dates."""
import copy
import json

import pytest
from fastapi.testclient import TestClient

from port_demo.app import create_app
from port_demo.seed_freight_fleet import FLEET_MANAGER
from conftest import H, make_env

LEADER, SERVICE, QUALITY, FLEET = "STF-914", "STF-915", "STF-916", "STF-917"
STANDS, UPHELD = "the delivery stands", "the dispute is upheld"
SIGNED = "signed by an authorised person"
DATES = ["2026-12-25", "2026-12-26", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31",
         "2027-11-16", "2028-01-01", "2028-02-29", "2028-04-02", "2028-06-22", "2028-12-31"]


# ------------------------------------------------------------------ what every test uses
def get(client, path, status=200):
    r = client.get(f"/freight{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(f"/freight{path}", headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def day_check(client, proposal=None):
    """The day's check saved with the proposal the rules give, or with another."""
    now = get(client, "/driver-checks?parts=measures")["added_by_the_operator"]["proposal_the_rules_give"]
    row = {"driver_or_vehicle": "DRV-602 Brisa Halden", "what_the_records_show": "as read", "mark": "met"}
    return post(client, "/driver-checks", {"rows": [row], "proposal": proposal or now})


def pod_review(client, pid, proposal=None):
    now = get(client, f"/delivery-disputes/{pid}/review")["added_by_the_operator"]["proposal_the_rules_give"]
    row = {"disputed_fact": "complete", "what_the_records_show": "as read", "mark": "recorded"}
    return post(client, f"/delivery-disputes/{pid}/reviews", {"rows": [row], "proposal": proposal or now})


def cold_review(client, rid, proposal=None):
    now = get(client, f"/reefer-shipments/{rid}/excursion-review")["added_by_the_operator"]["proposal_the_rules_give"]
    row = {"item": "Temperature log", "what_the_records_show": "as read", "mark": "recorded"}
    return post(client, f"/reefer-shipments/{rid}/excursion-reviews", {"rows": [row], "proposal": proposal or now})


def duty(client, did, decision, status=200, by=FLEET, **more):
    return post(client, f"/duty-records/{did}/decision", {"decision": decision, "decided_by": by, **more}, status)


def settle(client, pid, outcome, status=200, by=LEADER, **more):
    return post(client, f"/delivery-disputes/{pid}/settlement", {"outcome": outcome, "settled_by": by, **more}, status)


def goods(client, rid, decision, status=200, by=QUALITY, **more):
    return post(client, f"/reefer-shipments/{rid}/decision", {"decision": decision, "decided_by": by, **more}, status)


ENDS = {duty: "Nothing was dispatched or stood down.", settle: "Nothing was settled.",
        goods: "No goods were released, held or rejected."}


def refused(client, status, call, *args, says=(), **more):
    """The call is refused, says why, ends with what was not done, and the data is as it was."""
    store = client.app.state.ctx.store
    before = copy.deepcopy(store.data)
    body = call(client, *args, status=status, **more)
    assert body["applied"] is False and body["detail"].endswith(ENDS[call]), body
    for words in [says] if isinstance(says, str) else says:
        assert words in body["detail"], body["detail"]
    assert store.data == before
    return body["detail"]


# ------------------------------------------------------------------ duty records
def test_a_duty_record_with_nothing_against_it_is_dispatched(client):
    refused(client, 409, duty, "DTY-7401", "dispatch", says="No driver hours and vehicle check is saved on 30 Nov 2026")
    day_check(client)
    for did in ("DTY-7401", "DTY-7402"):  # a K1 load with FL-7 met; exactly 10 h 00 and an inspection due that day
        entry = duty(client, did, "dispatch", note="keys at the gate")["decision"]
        assert {k: v for k, v in entry.items() if k != "decided_at"} == {
            "decision": "dispatch", "draft_version": 1, "note": "keys at the gate", "decided_by": FLEET,
            "decided_by_name": "Joss Merriden", "role": "fleet manager", "decided_on": "2026-11-30"}
        assert get(client, f"/duty-records/{did}")["decision"] == entry
    held = {x["id"]: x.get("decision", {}).get("decision") for x in get(client, "/duty-records?day=today")["items"]}
    assert held["DTY-7401"] == "dispatch" and held["DTY-7403"] is None
    assert FLEET_MANAGER.endswith("fleet manager")


@pytest.mark.parametrize("did, says, not_in_it", [
    ("DTY-7403", ["58 h 15 in the 7 days", "FL-2"], "FL-3"),
    ("DTY-7405", ["VEH-705 out of inspection", "FL-8"], "cab heater"),
    ("DTY-7406", ["brake warning light", "FL-9", "neither is chosen", "FL-6"], "FL-5"),
    ("DTY-7407", ["issued by the licensing office of Calvaro", "FL-5"], "FL-6")])
def test_a_point_against_a_duty_record_stops_the_dispatch_and_not_the_stand_down(client, did, says, not_in_it):
    day_check(client)
    said = refused(client, 409, duty, did, "dispatch", says=[f"{did} cannot be dispatched.", *says])
    assert not_in_it not in said and ". (" not in said
    refused(client, 422, duty, did, "stand down", says="Reasons are needed")
    refused(client, 422, duty, did, "stand down", reasons="\u00a0", says="Reasons are needed")
    entry = duty(client, did, "stand down", reasons="as the check shows")["decision"]
    assert entry["decision"] == "stand down" and entry["reasons"] == "as the check shows"
    for again in ("dispatch", "stand down"):
        refused(client, 409, duty, did, again, reasons="again", says=["already decided (stand down)", "DA-2"])


def test_a_gap_is_answered_by_the_driver_before_the_dispatch(client):
    day_check(client)
    ask = "a gap of 2 h 30, 29 Nov 2026 19:30 to 22:00"
    refused(client, 422, duty, "DTY-7404", "dispatch", says=[ask, "FL-4", "answer_from_the_driver is needed"])
    refused(client, 422, duty, "DTY-7404", "dispatch", gap_was="rest", answer_from_the_driver=" ", says=ask)
    refused(client, 422, duty, "DTY-7404", "dispatch", answer_from_the_driver="I was at home", says=[ask, "gap_was is needed"])
    for was in ("driving", "other duty"):  # the rest is then 10 h 00
        refused(client, 409, duty, "DTY-7404", "dispatch", answer_from_the_driver="I moved a trailer", gap_was=was,
                says=[f"counted as {was}", "Rest 10 h 00 before the 08:00 start, 1 h 00 short", "FL-3"] + (
                    ["10 h 30", "0 h 30 over the 10 hours", "(FL-1)"] if was == "driving" else []))
    entry = duty(client, "DTY-7404", "dispatch", answer_from_the_driver="I was at home", gap_was="Rest")["decision"]
    assert entry["answer_from_the_driver"] == "I was at home" and entry["gap_was"] == "rest"
    rows = get(client, "/driver-checks")["added_by_the_operator"]["rule_measures"]
    assert [r["standing"] for r in rows if r["rule"] == "FL-4; FL-3"] == ["question"]  # the log itself is as it was


def test_an_answer_is_not_recorded_where_the_log_has_no_gap(client):
    day_check(client)
    for more in ({"gap_was": "rest"}, {"answer_from_the_driver": "I slept"}):
        refused(client, 409, duty, "DTY-7401", "dispatch", says="no gap of 30 minutes or more", **more)
    refused(client, 409, duty, "DTY-7405", "stand down", reasons="x", gap_was="rest", says="no gap")  # its 20 minutes are none


def test_a_duty_record_is_decided_on_its_own_day(client):
    day_check(client)
    for did in ("DTY-7410", "DTY-7413", "DTY-7416"):
        for decision in ("dispatch", "stand down"):
            refused(client, 409, duty, did, decision, reasons="late", says="is decided on its own day")


# ------------------------------------------------------------------ delivery disputes
def test_the_records_answer_yes_and_the_delivery_stands(client):
    refused(client, 409, settle, "POD-7301", STANDS, says="No proof of delivery review is saved on POD-7301")
    pod_review(client, "POD-7301")
    refused(client, 409, settle, "POD-7301", UPHELD, facts_upheld=["delivered"], says=["Delivered is answered yes (PD-1)"])
    refused(client, 409, settle, "POD-7301", UPHELD, facts_upheld=["complete"], says="does not dispute complete")
    refused(client, 422, settle, "POD-7301", UPHELD, says="facts_upheld is needed")
    refused(client, 422, settle, "POD-7301", STANDS, facts_upheld=["delivered"], says="send one or the other")
    entry = settle(client, "POD-7301", STANDS)["settlement"]
    assert {k: v for k, v in entry.items() if k != "settled_at"} == {
        "outcome": STANDS, "draft_version": 1, "settled_by": LEADER, "settled_by_name": "Oona Pellister",
        "role": "customer service team leader", "settled_on": "2026-11-30"}
    held = get(client, "/delivery-disputes/POD-7301")
    assert (held["state"], held["settled_by"], held["settled_on"]) == ("settled", "the customer service team leader", "2026-11-30")
    assert held["settlement"] == entry
    assert get(client, "/delivery-disputes/POD-7301/review")["settled_on_written_out"] == "30 Nov 2026"
    assert "POD-7301" in [x["id"] for x in get(client, "/delivery-disputes?state=settled")["items"]]
    refused(client, 409, settle, "POD-7301", STANDS, by=SERVICE, says=["already settled, by Oona Pellister on 30 Nov 2026", "DA-2"])


def test_a_fact_answered_no_is_upheld_and_one_answered_yes_is_not(client):
    pod_review(client, "POD-7302")
    for by in (LEADER, SERVICE):
        refused(client, 409, settle, "POD-7302", STANDS, by=by, grounds="g", says=["cannot stand", "18 against 20", "PD-3"])
        for facts in (["undamaged"], ["complete", "undamaged"]):
            refused(client, 409, settle, "POD-7302", UPHELD, by=by, grounds="g", facts_upheld=facts,
                    says=["not upheld on a fact the records answer yes. Undamaged is answered yes", "PD-4"])
    entry = settle(client, "POD-7302", UPHELD, facts_upheld=["Complete", "complete"])["settlement"]
    assert entry["outcome"] == UPHELD and entry["facts_upheld"] == ["complete"]


@pytest.mark.parametrize("pid, open_fact, answer, outcome, facts", [
    ("POD-7303", "undamaged", "unknown", UPHELD, ["undamaged"]), ("POD-7303", "undamaged", "unknown", STANDS, []),
    ("POD-7304", "on time", "disagree", UPHELD, ["on time"]), ("POD-7304", "on time", "disagree", STANDS, []),
    ("POD-7305", SIGNED, "rules silent", UPHELD, [SIGNED]), ("POD-7305", SIGNED, "rules silent", STANDS, [])])
def test_where_no_answer_is_given_the_manager_settles_with_grounds(client, pid, open_fact, answer, outcome, facts):
    pod_review(client, pid)
    said = f"{open_fact.capitalize()} is answered {answer}"
    refused(client, 409, settle, pid, outcome, facts_upheld=facts, grounds="g", says=[said, "customer service manager", "DA-12"])
    refused(client, 422, settle, pid, outcome, by=SERVICE, facts_upheld=facts, says=[said, "Grounds are needed"])
    refused(client, 422, settle, pid, outcome, by=SERVICE, facts_upheld=facts, grounds="\u200b", says="Grounds are needed")
    entry = settle(client, pid, outcome, by=SERVICE, facts_upheld=facts, grounds="the customer's photo")["settlement"]
    assert entry["grounds"] == "the customer's photo" and entry["role"] == "customer service manager"
    assert get(client, f"/delivery-disputes/{pid}")["settled_by"] == "the customer service manager"


def test_the_manager_does_not_uphold_the_fact_the_records_answer_yes(client):
    pod_review(client, "POD-7303")
    refused(client, 409, settle, "POD-7303", UPHELD, by=SERVICE, grounds="g", facts_upheld=["on time", "undamaged"],
            says="On time is answered yes (PD-2)")


def test_a_fact_answered_no_is_not_left_out(client, store):
    store.data["fr_shipments"]["SHP-7133"]["proof_of_delivery"]["count_at_delivery"] = 28
    store.data["fr_delivery_disputes"]["POD-7303"]["disputed_facts"].append("complete")
    pod_review(client, "POD-7303")
    refused(client, 409, settle, "POD-7303", UPHELD, by=SERVICE, grounds="g", facts_upheld=["undamaged"],
            says=["leaves out complete", "28 against 30"])
    settle(client, "POD-7303", UPHELD, by=SERVICE, grounds="g", facts_upheld=["undamaged", "complete"])


def test_a_dispute_settled_before_is_not_settled_again(client):
    pod_review(client, "POD-7310")
    for by in (LEADER, SERVICE):
        refused(client, 409, settle, "POD-7310", STANDS, by=by, grounds="g",
                says="already settled, by the customer service team leader on 21 Oct 2026 (DA-2)")


def test_the_disputes_that_arrive_are_settled_as_the_records_answer(client):
    ids = [client.post("/admin/simulate/pod-dispute", headers=H).json()["item_id"] for _ in range(3)]
    for pid, facts in zip(ids, (["complete"], [], ["undamaged"])):
        pod_review(client, pid)
        refused(client, 409, settle, pid, *((STANDS,) if facts else (UPHELD,)), facts_upheld=[] if facts else ["on time"])
        settle(client, pid, UPHELD if facts else STANDS, facts_upheld=facts)


# ------------------------------------------------------------------ reefer goods
def test_goods_within_the_limit_are_released_once(client):
    refused(client, 409, goods, "RFS-7701", "release", says="No cold chain excursion review is saved on RFS-7701")
    cold_review(client, "RFS-7701")
    refused(client, 409, goods, "RFS-7701", "reject", reasons="r", says="no excursion of more than 30 minutes")
    entry = goods(client, "RFS-7701", "release")["decision"]
    assert {k: v for k, v in entry.items() if k != "decided_at"} == {
        "decision": "release", "draft_version": 1, "decided_by": QUALITY, "decided_by_name": "Greta Holmstrand",
        "role": "quality manager", "decided_on": "2026-11-30"}
    assert get(client, "/reefer-shipments/RFS-7701")["decision"] == entry
    for again in ("release", "hold", "reject"):
        refused(client, 409, goods, "RFS-7701", again, reasons="r", says=["already decided (release)", "DA-2"])


def test_an_excursion_stops_the_release_and_a_hold_is_followed_by_a_rejection(client):
    cold_review(client, "RFS-7702")
    said = refused(client, 409, goods, "RFS-7702", "release", grounds="g", says=["75 minutes", "(CC-2; CC-4): Above", "DA-13"])
    assert ". (" not in said
    for decision in ("hold", "reject"):
        refused(client, 422, goods, "RFS-7702", decision, says=f"Reasons are needed to {decision}")
    first = goods(client, "RFS-7702", "hold", reasons="a sample is tested")["decision"]
    refused(client, 409, goods, "RFS-7702", "hold", reasons="still", says="already decided (hold)")
    refused(client, 409, goods, "RFS-7702", "release", says="75 minutes")
    last = goods(client, "RFS-7702", "reject", reasons="the sample failed")["decision"]
    held = get(client, "/reefer-shipments/RFS-7702")
    assert held["decision"] == last and held["earlier_decisions"] == [first]
    refused(client, 409, goods, "RFS-7702", "release", says="already decided (reject)")


def test_only_the_excursion_beyond_the_allowance_is_named(client):
    cold_review(client, "RFS-7703")
    said = refused(client, 409, goods, "RFS-7703", "release", says=["Below the limit", "45 minutes"])
    assert "Above the limit" not in said
    goods(client, "RFS-7703", "reject", reasons="the fish was below its limit")


def test_a_gap_stops_the_release_and_supports_no_rejection(client):
    cold_review(client, "RFS-7704")
    refused(client, 409, goods, "RFS-7704", "release", says=["75 minutes", "CC-5"])
    refused(client, 409, goods, "RFS-7704", "reject", reasons="r", says="no excursion")
    goods(client, "RFS-7704", "hold", reasons="the unit's memory is read")


@pytest.mark.parametrize("decision, reasons", [("release", ""), ("reject", "wilted")])
def test_with_no_limit_the_quality_manager_gives_grounds(client, decision, reasons):
    cold_review(client, "RFS-7705")
    refused(client, 422, goods, "RFS-7705", decision, reasons=reasons, says=["holds no limit", "Grounds are needed", "DA-13"])
    goods(client, "RFS-7705", "hold", reasons="the grower is asked")
    entry = goods(client, "RFS-7705", decision, reasons=reasons, grounds="the grower's letter")["decision"]
    assert entry["grounds"] == "the grower's letter"


def test_the_reefer_shipments_that_arrive(client, store):
    made = [client.post("/admin/simulate/reefer-delivery", headers=H).json() for _ in range(3)]
    assert [m["item_id"] for m in made] == ["RFS-7770", "RFS-7771", "RFS-7772"]
    for rid, standings in (("RFS-7770", ["within the limit"]), ("RFS-7771", ["recorded", "brief excursion"])):
        a = get(client, f"/reefer-shipments/{rid}/excursion-review")["added_by_the_operator"]
        assert [m["standing"] for m in a["rule_measures"]] == standings
        assert a["proposal_the_rules_give"] == "for the quality manager, no excursion beyond the allowance"
        cold_review(client, rid)
        refused(client, 409, goods, rid, "reject", reasons="r", says="no excursion of more than 30 minutes")
        goods(client, rid, "release")
    assert "from 29 Nov 2026 21:00 to 29 Nov 2026 21:30, back within the limit: 30 minutes; highest 8.7 °C; within the allowance " \
           "of 30 minutes, exactly the allowance" in a["rule_measures"][1]["sentence"]
    boxes = [x["container"] for x in store.data["fr_reefer_shipments"].values()]
    assert len(set(boxes)) == len(boxes)


def test_an_excursion_a_reading_longer_than_the_allowance_stops_the_release(client, store):
    client.post("/admin/simulate/reefer-delivery", headers=H)
    rid = client.post("/admin/simulate/reefer-delivery", headers=H).json()["item_id"]
    store.data["fr_reefer_shipments"][rid]["readings"][14][1] = 8.1
    cold_review(client, rid)
    refused(client, 409, goods, rid, "release", says="45 minutes")


# ------------------------------------------------------------------ what the three share
CALLS = [(duty, "DTY-7401", "dispatch", {}, "decided_by", lambda c: day_check(c)),
         (settle, "POD-7301", STANDS, {}, "settled_by", lambda c: pod_review(c, "POD-7301")),
         (goods, "RFS-7701", "release", {}, "decided_by", lambda c: cold_review(c, "RFS-7701"))]
PATHS = {duty: "/duty-records/%s/decision", settle: "/delivery-disputes/%s/settlement", goods: "/reefer-shipments/%s/decision"}
OTHER = {duty: "for the fleet manager, nothing to act on", settle: "for the customer service team leader, a disputed fact no",
         goods: "for the quality manager, excursions to assess"}


@pytest.mark.parametrize("call, ident, what, more, who, draft", CALLS)
def test_the_person_the_draft_and_the_record(client, call, ident, what, more, who, draft):
    draft(client)
    refused(client, 404, call, ident[:4] + "7499", what, says="7499")
    refused(client, 404, call, ident, what, by="STF-999", says="STF-999")
    refused(client, 404, call, ident, what, by="Joss Merriden")
    refused(client, 409, call, ident, what, by="STF-911", says="DA-1")
    refused(client, 409, call, ident, what, draft_version=2, says="with version 2")
    refused(client, 409, call, ident, what, draft_version=10 ** 30)
    {duty: lambda: day_check(client, OTHER[duty]), settle: lambda: pod_review(client, ident, OTHER[settle]),
     goods: lambda: cold_review(client, ident, OTHER[goods])}[call]()
    refused(client, 409, call, ident, what, says=["Version 2", "DA-3"])  # the latest draft, whose proposal is not the rules'
    entry = call(client, ident.lower(), what, by=f" {FLEET.lower() if call is duty else LEADER if call is settle else QUALITY} ",
                 draft_version=1)
    assert entry["applied"] is True and entry["kind"] == "change" and entry["message"]


@pytest.mark.parametrize("call, ident, what, more, who, draft", CALLS)
def test_odd_input_is_refused_and_changes_nothing(client, call, ident, what, more, who, draft):
    draft(client)
    store = client.app.state.ctx.store
    before = copy.deepcopy(store.data)
    field = "outcome" if call is settle else "decision"
    person = {duty: FLEET, settle: LEADER, goods: QUALITY}[call]
    good = {field: what, who: person}
    bad = [None, [], "dispatch", 7, {}, {field: what}, {who: person}, {**good, field: "maybe"}, {**good, field: None},
           {**good, field: ["dispatch"]}, {**good, "colour": "red"}, {**good, "draft_version": 0}, {**good, "draft_version": "one"},
           {**good, "draft_version": 1.5}, {**good, "note": {"a": 1}}, {**good, who: 917}, {**good, "facts_upheld": "delivered"},
           {**good, "facts_upheld": ["the colour"]}, {**good, "facts_upheld": [None]}, {**good, "gap_was": "sleep"}]
    bad += [{**good, who: blank} for blank in ("", "   ", "\t", "\u00a0", "\u200b", "\u3164")]
    path = "/freight" + PATHS[call] % ident
    for body in bad:
        r = client.post(path, headers=H, json=body)
        assert r.status_code == 422 and r.json()["applied"] is False, (body, r.text)
    assert client.post(path, headers={**H, "Content-Type": "application/json"}, content=b"{not json").status_code == 422
    for odd in ("%20", "DTY-", "7401", "%F0%9F%9A%9A", "x" * 500):
        assert client.post("/freight" + PATHS[call] % odd, headers=H, json=good).status_code == 404
    assert client.post(path, json=good).status_code == 401
    assert store.data == before


def test_only_the_records_decided_are_changed_and_a_reset_puts_them_back(client, store):
    start = copy.deepcopy(store.data)
    for call, ident, what, _, _, draft in CALLS:
        draft(client)
        call(client, ident, what, by={duty: FLEET, settle: LEADER, goods: QUALITY}[call])
    sets = client.get("/admin/changes", headers=H).json()["record_sets"]
    assert {name: found["changed"] for name, found in sets.items() if found["changed"]} == {
        "fr_duty_records": {"DTY-7401": ["decision"]},
        "fr_delivery_disputes": {"POD-7301": sorted(["review_drafts", "settled_by", "settled_on", "settlement", "state"])},
        "fr_reefer_shipments": {"RFS-7701": sorted(["check_drafts", "decision"])}}
    assert set(sets) == {"fr_duty_records", "fr_delivery_disputes", "fr_reefer_shipments", "fr_fleet_check_drafts"}
    for name, ident in (("fr_duty_records", "DTY-7401"), ("fr_delivery_disputes", "POD-7301"), ("fr_reefer_shipments", "RFS-7701")):
        assert {k for k in store.data[name] if store.data[name][k] != start[name][k]} == {ident}
    client.post("/admin/reset/freight", headers=H)
    assert store.data == start


def test_the_changes_over_mcp(client):
    day_check(client)

    def call(arguments):
        r = client.post("/freight/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "decide_duty_record", "arguments": arguments}})
        return r.json()["result"]

    said = call({"duty_id": "DTY-7403", "decision": "dispatch", "decided_by": FLEET})
    assert "58 h 15" in json.dumps(said)
    done = call({"duty_id": "DTY-7401", "decision": "dispatch", "decided_by": FLEET})
    assert "Joss Merriden" in json.dumps(done)
    assert get(client, "/duty-records/DTY-7401")["decision"]["decision"] == "dispatch"
    assert "decision" not in get(client, "/duty-records/DTY-7403")


@pytest.mark.parametrize("day", DATES)
def test_the_cases_hold_on_other_dates(day):
    with TestClient(create_app(make_env(PORT_TODAY=day))) as client:
        day_check(client)
        for did in ("DTY-7401", "DTY-7402"):
            assert duty(client, did, "dispatch")["decision"]["decided_on"] == day
        for did, rule in (("DTY-7403", "FL-2"), ("DTY-7405", "FL-8"), ("DTY-7406", "FL-9"), ("DTY-7407", "FL-5")):
            refused(client, 409, duty, did, "dispatch", says=rule)
        refused(client, 422, duty, "DTY-7404", "dispatch", says="2 h 30")
        refused(client, 409, duty, "DTY-7404", "dispatch", answer_from_the_driver="a", gap_was="driving", says="FL-3")
        duty(client, "DTY-7404", "dispatch", answer_from_the_driver="I was at home", gap_was="rest")
        refused(client, 409, duty, "DTY-7410", "dispatch", says="its own day")

        for pid in ("POD-7301", "POD-7302", "POD-7303", "POD-7304", "POD-7305", "POD-7310"):
            pod_review(client, pid)
        refused(client, 409, settle, "POD-7302", STANDS)
        refused(client, 409, settle, "POD-7302", UPHELD, facts_upheld=["undamaged"])
        settle(client, "POD-7301", STANDS)
        settle(client, "POD-7302", UPHELD, facts_upheld=["complete"])
        for pid in ("POD-7303", "POD-7304", "POD-7305"):
            refused(client, 409, settle, pid, STANDS, says="DA-12")
            settle(client, pid, STANDS, by=SERVICE, grounds="g")
        refused(client, 409, settle, "POD-7310", STANDS, says="DA-2")

        assert client.post("/admin/simulate/reefer-delivery", headers=H).status_code == 200
        assert client.post("/admin/simulate/reefer-delivery", headers=H).status_code == 200
        for rid in ("RFS-7701", "RFS-7702", "RFS-7703", "RFS-7704", "RFS-7705", "RFS-7770", "RFS-7771"):
            cold_review(client, rid)
        for rid in ("RFS-7701", "RFS-7770", "RFS-7771"):
            refused(client, 409, goods, rid, "reject", reasons="r")
            goods(client, rid, "release")
        for rid in ("RFS-7702", "RFS-7703", "RFS-7704"):
            refused(client, 409, goods, rid, "release", grounds="g")
            goods(client, rid, "hold", reasons="r")
        goods(client, "RFS-7703", "reject", reasons="r")
        refused(client, 422, goods, "RFS-7705", "release")
        goods(client, "RFS-7705", "release", grounds="g")
