"""The workflow of Service Level Report: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, nothing is recorded as sent, and the text of each Code step gives what
step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

SLR = "service-level-report"
CONTRACTS = [f"CTR-480{n}" for n in range(1, 6)]


def slr_right_answer(cid: str) -> dict:
    """The answer a careful reader gives: what the notes of each unplanned outage record as its cause."""
    s = step(SLR)
    read_as = {"CTR-4801": [("OUT-7801", s.OWN, ["TT-6801 note 3"]), ("OUT-7802", s.CUSTOMER, ["TT-6802 note 3"])],
               "CTR-4802": [],
               "CTR-4803": [("OUT-7805", s.OWN, ["TT-6804 note 3"])],
               "CTR-4804": [("OUT-7806", s.THIRD, ["TT-6807 note 3"])],
               "CTR-4805": [("OUT-7807", s.TWO, ["TT-6808 note 3", "TT-6808 note 4"])]}[cid]
    return {"contract_id": cid, "outages": [{"outage_id": o, "reading": r, "note_ids": n} for o, r, n in read_as]}


def message(cid, month="October 2026"):
    return "Prepare the service level report of contract %s for %s." % (cid, month)


def slr_reads(client, cid, month="2026-10"):
    return read(client, "/business/contracts/%s" % cid), read(client, "/business/contracts/%s/months/%s" % (cid, month))


def measure(client, cid, month, excluded):
    r = client.post("/business/service-levels/measure", headers=H, json={"contract_id": cid, "month": month, "exclusions": excluded})
    assert r.status_code == 200, r.text
    return r.json()


def slr_run(client, cid: str, answer=None):
    s = step(SLR)
    asked, month_asked = s.find_contract_id(message(cid)), s.find_month(message(cid))
    contract, month = slr_reads(client, asked, month_asked)
    s.prepare(contract, month, asked)
    answer = answer if answer is not None else slr_right_answer(cid)
    measured = measure(client, asked, month_asked, s.exclusions(contract, month, answer))
    body = s.save_body(contract, month, answer, measured)
    saved = client.post("/business/contracts/%s/months/%s/reports" % (asked, month_asked), json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return contract, month, answer, measured, body, saved.json(), s.render_reply(contract, month, answer, measured, saved.json())


@pytest.mark.parametrize("cid", CONTRACTS)
def test_slr_a_right_answer_passes_the_checks_of_its_test(client, cid):
    tests = [t for t in agent_tests(SLR) if t.get("input") == message(cid) and t["given"] == "operator_connected"]
    assert len(tests) == 1, cid
    contract, month, answer, measured, body, saved, reply = slr_run(client, cid)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/business/drafts?record_id=%s&month=2026-10" % cid)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["proposal"] == body["proposal"]
    latest = [c for c in tests[0]["checks"] if c["check"] == "record_holds"][0]
    assert all(drafts[-1][k] == v for k, v in latest["latest"].items()) and all(drafts[-1][k] for k in latest["filled"])
    assert read(client, "/business/contracts/%s" % cid)["reports_sent"] == [], "nothing is recorded as sent before an approval"


def test_slr_planned_work_is_settled_by_the_dates_without_the_model(client):
    s = step(SLR)
    contract, month = slr_reads(client, "CTR-4802")
    assert s.prepare(contract, month, "CTR-4802")["outages"] == []
    assert s.exclusions(contract, month, slr_right_answer("CTR-4802")) == [{"outage_id": "OUT-7804", "term_id": "SL-5"}]
    *_, body, saved, reply = slr_run(client, "CTR-4802")
    assert [(o["outage_id"], o["mark"], o["term_id"]) for o in body["outages"]] == [("OUT-7803", "counts", None),
                                                                                    ("OUT-7804", "excluded", "SL-5")]


def test_slr_both_availability_figures_stand_where_an_outage_is_excluded(client):
    *_, body, saved, reply = slr_run(client, "CTR-4801")
    sl1 = body["targets"][0]
    assert sl1["measured"] == ("99.720 percent: (44,640 - 125) / 44,640, every outage counted; 99.933 percent: (44,640 - 30) / 44,640, "
                               "with OUT-7802 excluded under SL-6") and sl1["mark"] == "met"
    assert saved["draft"]["measures_by_the_system"]["measure_with_exclusions"]["SL-1"]["value_text"] == "99.933 percent"
    *_, body, saved, reply = slr_run(client, "CTR-4803")
    assert ";" not in body["targets"][0]["measured"] and body["targets"][0]["measured"].startswith("99.951 percent")


def test_slr_a_month_that_is_not_over_stops_before_the_model(client):
    """The test of tests.yaml with November 2026: the run stops at the check of the reads with the system's sentence."""
    s = step(SLR)
    assert s.find_month(message("CTR-4801", "November 2026")) == "2026-11"
    contract, month = slr_reads(client, "CTR-4801", "2026-11")
    with pytest.raises(SystemExit) as stop:
        s.prepare(contract, month, "CTR-4801")
    text = str(stop.value)
    assert text.startswith("The month of November 2026 is not complete on the operator date of 28 Nov 2026.") and text.endswith("Nothing was saved or sent.")
    tests = [t for t in agent_tests(SLR) if t.get("input") == message("CTR-4801", "November 2026")]
    assert failures(text, tests[0]["checks"]) == []
    assert read(client, "/business/drafts?record_id=CTR-4801")["items"] == []


def test_slr_the_last_complete_month_is_what_a_schedule_sends(client):
    s = step(SLR)
    assert s.find_month("Prepare the service level report of contract CTR-4803 for the last complete month.") == "the last complete month"
    contract, month = slr_reads(client, "CTR-4803", "the last complete month")
    assert month["month"] == "2026-10" and s.prepare(contract, month, "CTR-4803")["outages"][0]["outage_id"] == "OUT-7805"


def test_slr_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. Note 1 of TT-6801 read as the customer's own power is well formed: OUT-7801 is excluded
    too, and SL-1 is met at 100.000 percent. Code checks that the note is one of the outage's notes, not what it says."""
    s = step(SLR)
    contract, month = slr_reads(client, "CTR-4801")
    answer = slr_right_answer("CTR-4801")
    answer["outages"][0] = {"outage_id": "OUT-7801", "reading": s.CUSTOMER, "note_ids": ["TT-6801 note 1"]}
    excluded = s.exclusions(contract, month, answer)
    assert [x["outage_id"] for x in excluded] == ["OUT-7801", "OUT-7802"]
    body = s.save_body(contract, month, answer, measure(client, "CTR-4801", "2026-10", excluded))
    assert "100.000 percent" in body["targets"][0]["measured"] and body["targets"][0]["mark"] == "met"
    contract, month = slr_reads(client, "CTR-4805")
    answer = {"contract_id": "CTR-4805", "outages": [{"outage_id": "OUT-7807", "reading": s.OWN, "note_ids": ["TT-6808 note 4"]}]}
    body = s.save_body(contract, month, answer, measure(client, "CTR-4805", "2026-10", []))
    assert body["outages"][0]["mark"] == "counts" and body["proposal"] == "for the service manager, a target was missed"


ONE = {"outage_id": "OUT-7801", "reading": "a fault of the operator's own", "note_ids": ["TT-6801 note 3"]}
TWO = {"outage_id": "OUT-7802", "reading": "the customer's own equipment or power", "note_ids": ["TT-6802 note 3"]}
WRONG = [
    ("not JSON", "OUT-7802 was the customer's power.", "not one JSON object"),
    ("the wrong contract", {"contract_id": "CTR-4802", "outages": [ONE, TWO]}, "names contract CTR-4802"),
    ("a reading outside the list", {"contract_id": "CTR-4801", "outages": [ONE, {**TWO, "reading": "the weather"}]},
     'OUT-7802 has the reading "the weather"'),
    ("a planned outage read", {"contract_id": "CTR-4801", "outages": [ONE, TWO, {**ONE, "outage_id": "OUT-7803"}]},
     "OUT-7803, which is not an unplanned outage of CTR-4801"),
    ("an outage read twice", {"contract_id": "CTR-4801", "outages": [ONE, TWO, ONE]}, "OUT-7801 is read more than once"),
    ("an outage not read", {"contract_id": "CTR-4801", "outages": [ONE]}, "OUT-7802 is not read"),
    ("a note of another outage", {"contract_id": "CTR-4801", "outages": [ONE, {**TWO, "note_ids": ["TT-6801 note 3"]}]},
     "OUT-7802 names TT-6801 note 3, which is not a note of its tickets"),
    ("one note for two causes", {"contract_id": "CTR-4801", "outages": [ONE, {**TWO, "reading": "two notes give different causes"}]},
     "names 1 note(s); that reading names 2"),
    ("a note for no cause", {"contract_id": "CTR-4801", "outages": [ONE, {**TWO, "reading": "no cause recorded"}]},
     "names 1 note(s); that reading names 0"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_slr_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(SLR)
    contract, month = slr_reads(client, "CTR-4801")
    with pytest.raises(SystemExit) as stop:
        s.exclusions(contract, month, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was saved or sent."), str(stop.value)
    assert read(client, "/business/drafts?record_id=CTR-4801")["items"] == []


def test_slr_a_second_measure_of_other_outages_stops_before_the_save(client):
    s = step(SLR)
    contract, month = slr_reads(client, "CTR-4801")
    with pytest.raises(SystemExit) as stop:
        s.save_body(contract, month, slr_right_answer("CTR-4801"), measure(client, "CTR-4801", "2026-10", []))
    assert "The second measure left out nothing, and the report leaves out OUT-7802 under SL-6." in str(stop.value)


@pytest.mark.parametrize("text, fault", [("Prepare the service level report for October 2026.", "It names none."),
                                         ("Compare CTR-4801 with CTR-4802 for October 2026.", "It names CTR-4801, CTR-4802.")])
def test_slr_a_message_without_one_contract_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(SLR).find_contract_id(text)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was saved or sent.")


@pytest.mark.parametrize("text, fault", [("Prepare the service level report of contract CTR-4801.", "It names none."),
                                         ("Report CTR-4801 for September 2026 and October 2026.", "It names 2026-09, 2026-10.")])
def test_slr_a_message_without_one_month_stops_first(text, fault):
    with pytest.raises(SystemExit) as stop:
        step(SLR).find_month(text)
    assert fault in str(stop.value)


def test_slr_a_contract_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/business/contracts/CTR-4899", headers=H)
    assert answer.status_code == 404 and "CTR-4899" in answer.text and "nothing was saved" in answer.text


def test_slr_reads_that_are_not_the_ones_asked_for_stop_before_the_model(client):
    s = step(SLR)
    contract, month = slr_reads(client, "CTR-4801")
    with pytest.raises(SystemExit) as stop:
        s.prepare(contract, month, "CTR-4802")
    assert "The message names CTR-4802 and the contract that was read is CTR-4801." in str(stop.value)
    _, other = slr_reads(client, "CTR-4802")
    with pytest.raises(SystemExit) as stop:
        s.prepare(contract, other, "CTR-4801")
    assert "is not of CTR-4801" in str(stop.value)


def test_slr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(SLR)
    contract, month, answer, measured, body, saved, _ = slr_run(client, "CTR-4803")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["targets"][0]["mark"] = "missed"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(contract, month, answer, measured, changed)
    assert "does not hold the report that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(contract, month, answer, measured, {"applied": False})
    assert "did not say that the report" in str(stop.value)


def test_slr_the_send_after_an_approval_records_the_version_this_run_saved(client):
    """What the step after the Approve step does on this operator: it records the version the save gave, by the approver."""
    *_, saved, _ = slr_run(client, "CTR-4803")
    version = saved["draft"]["version"]
    sent = client.post("/business/contracts/CTR-4803/months/2026-10/reports/send", headers=H,
                       json={"draft_version": version, "sent_by": "Edwin Farraday"})
    assert sent.status_code == 200 and sent.json()["sent"]["draft_version"] == version
    sl4 = [m for m in read(client, "/business/contracts/CTR-4803/months/2026-10")["measures"] if m["term_id"] == "SL-4"][0]
    assert sl4["standing"] == "met"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_slr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(SLR)
    text = message("CTR-4801")
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(SLR)}
    cid = run(pasted(files["1"], text, {}, as_json))
    month_asked = run(pasted(files["2"], text, {}, as_json))
    assert (cid, month_asked) == ("CTR-4801", "2026-10")
    contract, month = slr_reads(client, cid, month_asked)
    reads = {"get_contract_service_levels": contract, "get_service_level_month": month}
    question = json.loads(run(pasted(files["3"], text, {**reads, "find_the_contract": cid}, as_json)))
    assert question == s.prepare(contract, month, cid)
    answer = json.dumps(slr_right_answer(cid))
    excluded = json.loads(run(pasted(files["4"], text, {**reads, "read_the_notes": answer}, as_json)))
    assert excluded == s.exclusions(contract, month, answer)
    measured = measure(client, cid, month_asked, excluded)
    body = json.loads(run(pasted(files["5"], text, {**reads, "read_the_notes": answer,
                                                     "measure_service_levels_with_exclusions": measured}, as_json)))
    assert body == s.save_body(contract, month, answer, measured)
    saved = client.post("/business/contracts/CTR-4801/months/2026-10/reports", json=body, headers=H).json()
    reply = run(pasted(files["6"], text, {**reads, "read_the_notes": answer, "measure_service_levels_with_exclusions": measured,
                                           "save_service_level_report": saved}, as_json))
    assert reply == s.render_reply(contract, month, answer, measured, saved)
