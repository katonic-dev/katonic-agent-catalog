"""The change of the MES, decide_batch_release: every planted case of scenarios/mes-3-batch.md, allowed and refused."""
import copy
import json

import pytest

from conftest import H, client_on
from manufacturer_demo.systems import mes_batch as mb

REVIEWER = "EMP-413"
ALLOWED = {"BR-4101": "release", "BR-4102": "reject", "BR-4103": "send back", "BR-4104": "send back", "BR-4105": "send back"}
WHY = {"BR-4101": "The record is complete", "BR-4102": "Hardness 76 Shore A", "BR-4103": "no second signature",
       "BR-4104": "LOT-7705, Curative pack, CV-2: quarantined", "BR-4105": "No viscosity result is recorded"}
DATES = ["2026-12-25", "2026-12-31", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-10-31", "2028-01-01",
         "2028-02-29", "2028-03-01", "2028-04-02", "2028-07-15", "2028-12-31"]


def check(client, bid):
    return client.get(f"/mes/batch-records/{bid}/check", headers=H).json()["added_by_the_company"]


def save(client, bid, proposal=None):
    body = {"rows": [{"point": "step 1", "what_the_records_show": "Signed.", "mark": "signed"}],
            "proposal": proposal or check(client, bid)["proposal_the_rules_give"]}
    r = client.post(f"/mes/batch-records/{bid}/checks", headers=H, json=body)
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def decide(client, bid, decision, status=200, by=REVIEWER, version=1, reason="As the check shows.", **more):
    r = client.post(f"/mes/batch-records/{bid}/decision", headers=H, json={
        "decision": decision, "decided_by": by, "draft_version": version, "reason": reason, **more})
    assert r.status_code == status, r.text
    return r.json() if status == 200 else r.json()["detail"]


def refused(client, store, *args, **kw):
    before = copy.deepcopy(store.data)
    detail = decide(client, *args, **{"status": 409, **kw})
    assert store.data == before and "Nothing was changed." in detail
    return detail


@pytest.mark.parametrize("bid", ALLOWED)
def test_one_decision_is_allowed_for_each_record_and_the_others_are_refused(client, store, bid):
    save(client, bid)
    for other in {"release", "reject", "send back"} - {ALLOWED[bid]}:
        detail = refused(client, store, bid, other)
        assert WHY[bid] in detail and "(DR-8)" in detail
    before = copy.deepcopy(store.data["mes_batch_records"][bid])
    client.post("/admin/mark", headers=H)
    made = decide(client, bid, ALLOWED[bid])
    held = {"decision": ALLOWED[bid], "draft_version": 1, "reason": "As the check shows.", "by": REVIEWER, "on": "2026-11-30"}
    assert made["applied"] is True and made["kind"] == "change" and made["batch_record_id"] == bid
    assert made["batch_decision"] == held
    changes = client.get("/admin/changes?since=mark", headers=H).json()
    assert "mes_batch_records" in str(changes) and "batch_decision" in str(changes)
    assert store.data["mes_batch_records"][bid] == {**before, "batch_decision": held}
    for again in ALLOWED.values():
        assert "(DR-2)" in refused(client, store, bid, again)


def test_the_reads_show_the_decision(client):
    assert "decides whether the batch is released" in check(client, "BR-4102")["decides"]
    save(client, "BR-4102")
    decide(client, "BR-4102", "reject", reason="Hardness above the limit.")
    assert client.get("/mes/batch-records/BR-4102", headers=H).json()["batch_decision"]["decision"] == "reject"
    after = check(client, "BR-4102")
    assert after["decides"] == ('BR-4102 is rejected by EMP-413 Ines Achterberg on 30 Nov 2026, on version 1 of the check. '
                                'The reason given: "Hardness above the limit."')
    assert after["proposal_the_rules_give"] == mb.OUTSIDE


def test_who_decides_and_what_it_rests_on(client, store):
    assert "none saved" in refused(client, store, "BR-4101", "release")
    save(client, "BR-4101")
    assert "EMP-405 Wynne Okoro is shift supervisor" in refused(client, store, "BR-4101", "release", by="EMP-405")
    assert "no person with id EMP-999" in refused(client, store, "BR-4101", "release", by="EMP-999")
    assert "1 version saved" in refused(client, store, "BR-4101", "release", version=2)
    save(client, "BR-4102", mb.COMPLETE)
    assert "(DR-3)" in refused(client, store, "BR-4102", "release")
    assert "(DR-3)" in refused(client, store, "BR-4102", "reject")


def test_a_check_made_before_the_facts_changed_is_refused(client, store):
    save(client, "BR-4101")
    store.data["mes_batch_records"]["BR-4101"]["results"]["hardness"] = 75.1
    assert "(DR-3)" in refused(client, store, "BR-4101", "release")
    store.data["mes_batch_records"]["BR-4101"]["results"]["hardness"] = 75  # exactly on the limit
    decide(client, "BR-4101", "release")


def test_a_reason_is_needed_for_a_rejection_and_a_return_and_not_for_a_release(client, store):
    for bid in ("BR-4102", "BR-4105"):
        save(client, bid)
        for blank in ("", "  \t", "\u00a0"):
            assert "without a reason" in refused(client, store, bid, ALLOWED[bid], reason=blank)
    save(client, "BR-4101")
    assert decide(client, "BR-4101", "release", reason="")["batch_decision"]["reason"] == ""


def test_odd_input_is_refused_and_changes_nothing(client, store):
    save(client, "BR-4101")
    assert "BR-4199" in refused(client, store, "BR-4199", "release", status=404)
    good = {"decision": "release", "decided_by": REVIEWER, "draft_version": 1}
    before = copy.deepcopy(store.data)
    for odd in ({"decision": "hold"}, {"decision": None}, {"decision": ["release"]}, {"decided_by": " \u00a0"}, {"decided_by": 413},
                {"draft_version": 0}, {"draft_version": 10 ** 30}, {"draft_version": True}, {"reason": 5}, {"reason": "x" * 2001},
                {"reason": "\ud800"}, {"status": "open"}):
        r = client.post("/mes/batch-records/BR-4101/decision", headers={**H, "Content-Type": "application/json"},
                        content=json.dumps({**good, **odd}))
        assert r.status_code == 422, (odd, r.text)
    for missing in good:
        body = {k: v for k, v in good.items() if k != missing}
        assert client.post("/mes/batch-records/BR-4101/decision", headers=H, json=body).status_code == 422
    assert store.data == before


def test_the_arrivals_are_decided_too(client, store):
    for bid, decision in (("BR-4170", "release"), ("BR-4171", "send back")):
        assert client.post("/admin/simulate/batch-record-closed", headers=H).json()["item_id"] == bid
        save(client, bid)
        refused(client, store, bid, "reject")
        decide(client, bid, decision)


@pytest.mark.parametrize("day", DATES)
def test_the_cases_hold_on_any_date(day):
    with client_on(day) as client:
        for bid, allowed in ALLOWED.items():
            save(client, bid)
            for other in {"release", "reject", "send back"} - {allowed}:
                assert WHY[bid] in decide(client, bid, other, 409)
            assert decide(client, bid, allowed)["batch_decision"]["on"] == day
