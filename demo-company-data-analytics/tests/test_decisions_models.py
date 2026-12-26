"""The change of the model registry: sign_model_record, on the cases DTMD-704 to DTMD-706 that SCENARIOS.md gives."""
import json

import pytest

import decided_records as R
from decided_records import get, mcp, refused, save, send, standings
from conftest import H, TODAY

ANGWIN, KEVERNE, LEAD = "EMP-3730", "EMP-3736", "EMP-3729"  # two data scientists, and the machine learning lead
READ, PATH = "/models/model-record-requests/%s/review", "/models/model-record-requests/%s/sign"
SIGN = "for the model owner, read the record and sign it"
LIMITS = "Not for orders of the trade channel, which it was not trained on."


def record(client, request, **marks) -> int:
    return save(client, READ % request, f"/models/model-record-requests/{request}/model-records", SIGN, **marks)


def by(who, **more) -> dict:
    return {"decided_by": who, "draft_version": 1, **more}


def entry(client, ident) -> dict:
    return next(e for e in get(client, "/models/model-registry")["items"] if e["id"] == ident)


def test_the_owner_on_the_entry_signs_a_whole_record(client):
    path = PATH % "DTMD-704"
    record(client, "DTMD-704")
    refused(client, path, by(LEAD), 409, "Gweniver Hendra (EMP-3729), machine learning lead, does not hold this decision",
            "By DT-AU-41 it is held by the model owner, Petroc Angwin (EMP-3730)")
    status, said = send(client, path, by(ANGWIN, note="Read whole."))
    assert status == 200 and "The model record of DTRG-7 is signed" in said["message"] and "No field was filled." in said["message"]
    assert said["decision"] == {"decision": "sign", "decided_by": ANGWIN, "decided_on": TODAY, "as": "model owner", "rule_ids": ["DT-AU-41"],
                                "draft_version": 1, "reason": None, "note": "Read whole.", "filled": []}
    review = get(client, READ % "DTMD-704")
    assert review["decision"] == said["decision"] and review["status"] == "signed"
    assert entry(client, "DTRG-7")["record_signed_on"] == TODAY
    refused(client, path, by(ANGWIN), 409, "A decision is already recorded on DTMD-704, by Petroc Angwin (EMP-3730) on 30 Nov 2026: sign")
    R.as_at_the_start(client, "models")


def test_the_owner_fills_a_blank_field_and_signs(client):
    path = PATH % "DTMD-705"
    record(client, "DTMD-705")
    for more in ({}, *({"limits": b} for b in R.BLANKS)):
        refused(client, path, by(KEVERNE, **more), 409, "The registry entry DTRG-8 holds no limits.", "is not signed (DT-MR-4, DT-MR-6)")
    refused(client, path, by(KEVERNE, limits=LIMITS, intended_use="Score every order."), 409, "The intended use of DTRG-8 is on file (DT-MR-1)")
    status, said = send(client, path, by(KEVERNE, limits=LIMITS))
    assert status == 200 and said["decision"]["filled"] == ["limits"] and "The limits on the entry are the owner's words." in said["message"]
    held = entry(client, "DTRG-8")
    assert held["limits"] == LIMITS and held["record_signed_on"] == TODAY and held == said["registry_entry"]
    review = get(client, READ % "DTMD-705")
    assert next(m for m in review["added_by_the_company"]["measures"] if m["item"] == "DT-MR-4")["sentence"] == LIMITS
    R.as_at_the_start(client, "models")


def test_a_segment_with_no_evaluation_keeps_the_record_unsigned(client, store):
    path = PATH % "DTMD-706"
    record(client, "DTMD-706")
    refused(client, path, by(KEVERNE), 409, "No evaluation of DTRG-9 on the Eastfield segment is on file.", "(DT-MR-3, DT-MR-6)")
    refused(client, path, by(KEVERNE, limits=LIMITS), 409, "No evaluation of DTRG-9 on the Eastfield segment")
    refused(client, path, by(ANGWIN), 409, "held by the model owner, Morvoren Keverne (EMP-3736)")
    store.data["mo_registry"]["DTRG-9"]["training_set_id"] = None
    record(client, "DTMD-706")
    refused(client, path, by(KEVERNE, draft_version=2), 409, "names no training data set", "(DT-MR-2, DT-MR-6)")


def test_the_agents_own_requests_answer_by_the_same_rules(client):
    for request in ("DTMD-701", "DTMD-702", "DTMD-703"):
        record(client, request)
    refused(client, PATH % "DTMD-701", by(KEVERNE, limits=LIMITS), 409, "DTRG-2 on the trade segment")
    refused(client, PATH % "DTMD-703", by(ANGWIN), 409, "The model record of DTRG-1 was already signed on 11 Sep 2026.")
    refused(client, PATH % "DTMD-702", by(ANGWIN), 409, "holds no intended use")
    status, said = send(client, PATH % "DTMD-702", by(ANGWIN, intended_use="Estimate how long a visit takes. \U0001f527"))
    assert status == 200 and said["registry_entry"]["intended_use"].endswith("\U0001f527") and said["decision"]["filled"] == ["intended_use"]
    # the gap review of production reads the signature
    rows = get(client, "/models/registry-gap-reviews/DTGP-501/review")["added_by_the_company"]["measures"]
    assert "model record signed on 30 Nov 2026" in next(m["sentence"] for m in rows if m["item"] == "DTRG-3")


def test_an_entry_signed_on_one_request_is_closed_on_another_and_one_with_no_owner_is_signed_by_nobody(client, store):
    store.data["mo_record_requests"]["DTMD-704"]["entry_id"] = "DTRG-8"
    for request in ("DTMD-704", "DTMD-705"):
        record(client, request)
    assert send(client, PATH % "DTMD-704", by(KEVERNE, limits=LIMITS))[0] == 200
    refused(client, PATH % "DTMD-705", by(KEVERNE, limits=LIMITS), 409, "The model record of DTRG-8 was already signed on 30 Nov 2026")
    store.data["mo_registry"]["DTRG-9"]["owner_id"] = None
    record(client, "DTMD-706")
    refused(client, PATH % "DTMD-706", by(KEVERNE), 409, "held by nobody the records name")


def test_a_record_is_signed_on_a_saved_draft_that_still_agrees(client, store):
    path = PATH % "DTMD-704"
    refused(client, path, by(ANGWIN), 409, "DTMD-704 has no saved model record with version 1. None is saved.")
    record(client, "DTMD-704", DT_MR_4="blank")
    refused(client, path, by(ANGWIN), 409, "Version 1 marks DT-MR-4 blank, and the records now show on file")
    record(client, "DTMD-704")
    del store.data["mo_evaluations"]["DTEV-11"]
    refused(client, path, by(ANGWIN, draft_version=2), 409, "Version 2 marks DT-MR-3.2 on file, and the records now show blank")


def test_what_is_not_held_and_odd_input_are_refused(client):
    record(client, "DTMD-705")
    refused(client, PATH % "DTMD-999", by(KEVERNE), 404, "No model record request with id DTMD-999")
    refused(client, PATH % "DTMD-705", by("EMP-9999"), 404, "No employee with id EMP-9999")
    R.odd_input_is_refused(client, PATH % "DTMD-705", by(KEVERNE, limits=LIMITS), ("limits", "intended_use", "note"))
    refused(client, PATH % "DTMD-705", by(KEVERNE, decision="sign"), 422, "decision")


def test_the_change_answers_the_same_over_mcp(client):
    record(client, "DTMD-705")
    bad, said = mcp(client, "models", "sign_model_record", {"record_request_id": "DTMD-705", **by(KEVERNE)})
    assert bad and said.startswith("HTTP 409") and "DT-MR-4" in said
    bad, said = mcp(client, "models", "sign_model_record", {"record_request_id": "DTMD-705", **by(KEVERNE, limits=LIMITS)})
    assert not bad and json.loads(said)["decision"] == get(client, READ % "DTMD-705")["decision"]


@pytest.mark.parametrize("day", R.DAYS)
def test_the_cases_hold_on_every_date(day):
    with R.of_day(day) as client:
        assert set(standings(client, READ % "DTMD-704").values()) == {"on file"}
        for request, blank in (("DTMD-705", "DT-MR-4"), ("DTMD-706", "DT-MR-3.2")):
            assert [i for i, s in standings(client, READ % request).items() if s == "blank"] == [blank]
        for request in ("DTMD-704", "DTMD-705", "DTMD-706"):
            record(client, request)
        refused(client, PATH % "DTMD-704", by(LEAD), 409, "Petroc Angwin (EMP-3730)")
        assert send(client, PATH % "DTMD-704", by(ANGWIN))[1]["registry_entry"]["record_signed_on"] == day
        refused(client, PATH % "DTMD-705", by(KEVERNE), 409, "DT-MR-4")
        assert send(client, PATH % "DTMD-705", by(KEVERNE, limits=LIMITS))[0] == 200
        refused(client, PATH % "DTMD-706", by(KEVERNE), 409, "DT-MR-3")


def test_every_entry_has_the_owner_of_its_model_or_none(client):
    owners = {m["id"]: m["owner_id"] for m in get(client, "/models/models")["items"]}
    assert all(e["owner_id"] in (None, owners[e["model_id"]]) for e in get(client, "/models/model-registry")["items"])


def test_no_case_of_an_agent_reads_the_planted_records(client):
    assert client.post("/admin/simulate/model-record", headers=H).status_code == 200
    R.the_cases_do_not_read(client, {
        "mo_record_requests": ["DTMD-704", "DTMD-705", "DTMD-706"], "mo_registry": ["DTRG-7", "DTRG-8", "DTRG-9"], "mo_training_sets": ["DTDS-6"],
        "mo_evaluations": ["DTEV-10", "DTEV-11", "DTEV-12", "DTEV-13"]})
