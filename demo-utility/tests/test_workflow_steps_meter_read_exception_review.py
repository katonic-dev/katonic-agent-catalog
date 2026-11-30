"""The workflow of Meter Read Exception Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the list of batches
gives the batch awaiting review, the meter system's read of the batch gives every measure and sentence, and code
writes the review and takes each proposed action by the order the instructions set.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

MRE = "meter-read-exception-review"
if MRE not in FORMS:
    pytest.skip("the workflow folder of Meter Read Exception Review is not next to this copy of the utility", allow_module_level=True)

MESSAGES = {"RXB-611": "Review the read exceptions of batch RXB-611.", "RXB-612": "Review the read exceptions of batch RXB-612.",
            "RXB-613": "Review the read exceptions of batch RXB-613.", "": "Review the read exceptions of batch ."}


def mre_run(client, message: str):
    """One run of the workflow on this utility: steps 2 to 7 of workflow/README.md."""
    s = step(MRE)
    batches = read(client, "/meter/read-exception-batches")
    asked = s.choose_batch(message, batches)
    batch = s.checked_read(read(client, "/meter/read-exception-batches/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(batch)))
    saved = save(client, "/meter/read-exception-batches/%s/reviews" % asked, args, "batch_id")
    return batch, args, saved, s.render_reply(batch, saved)


def _without_drafts(record):
    out = {k: v for k, v in record.items() if k != "drafts_on_file"}
    return json.loads(json.dumps(out))


def _reads(client):
    return read(client, "/meter/reads")["items"]


@pytest.mark.parametrize("batch_id", ["RXB-611", "RXB-612", "RXB-613", ""], ids=["RXB-611", "RXB-612", "RXB-613", "field left empty"])
def test_mre_a_run_passes_the_checks_of_its_test(client, batch_id):
    test = the_test(MRE, MESSAGES[batch_id])
    reviewed = batch_id or "RXB-611"
    before, reads_before = read(client, "/meter/read-exception-batches/%s" % reviewed), _reads(client)
    batch, args, saved, reply = mre_run(client, MESSAGES[batch_id])
    assert batch["id"] == reviewed
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/meter/read-exception-batches/%s/reviews" % reviewed) == []
    after = read(client, "/meter/read-exception-batches/%s" % reviewed)
    assert _without_drafts(after) == _without_drafts(before) and _reads(client) == reads_before


def test_mre_the_save_holds_one_row_for_each_exception_with_its_action(client):
    *_, args, saved, reply = mre_run(client, MESSAGES["RXB-611"])
    latest = read(client, "/meter/read-exception-batches/RXB-611/reviews")["items"][-1]
    assert [(r["exception_id"], r["meter_id"], r["proposed_action"]) for r in latest["rows"]] == [
        ("RX-6101", "MTR-5101", "accept the read"), ("RX-6102", "MTR-5108", "send a reader"),
        ("RX-6103", "MTR-5113", "meter check"), ("RX-6104", "MTR-5199", "records disagree")]
    assert latest["drafted_by"] == "Meter Read Exception Review (workflow form)"
    assert all(r["what_the_records_show"].startswith(e + ";") for r, e in zip(latest["rows"], ["RD-80007", "RD-80043", "RD-80062", "RD-80094"]))
    assert latest["rows"][3]["source"] == "RD-80094; MTR-5199; MTR-5116; WO-9010; ACC-3016"


def test_mre_a_high_read_the_reads_before_explain_is_accepted_and_not_sent_for_a_check(client):
    *_, args, saved, reply = mre_run(client, MESSAGES["RXB-611"])
    row = args["rows"][0]
    assert row["proposed_action"] == "accept the read" and "1.0 times the daily average" in row["what_the_records_show"]
    assert "RD-80004" in row["source"]


def test_mre_a_read_with_no_value_is_to_be_estimated_and_never_a_read_of_zero(client):
    *_, args, saved, reply = mre_run(client, MESSAGES["RXB-613"])
    row = args["rows"][0]
    assert row["proposed_action"] == "estimate" and "recorded no value" in row["what_the_records_show"]
    assert " 0 kWh" not in row["what_the_records_show"] and row["source"] == "RD-80100; MTR-5120; RD-80099"


def test_mre_a_settled_batch_gives_each_outcome_a_person_recorded(client):
    *_, args, saved, reply = mre_run(client, MESSAGES["RXB-612"])
    assert [r["proposed_action"] for r in args["rows"]] == ["accept the read", "accept the read"]
    assert "Settled on 26 Nov 2026 by the meter data team: A meter reader visited" in args["rows"][0]["what_the_records_show"]
    assert "changes nothing about it" in args["summary"]


def test_mre_a_usage_point_registered_for_life_support_has_a_row_of_its_own(client):
    """No batch of the utility holds one: the read is changed here to show the row."""
    s = step(MRE)
    batch = json.loads(json.dumps(read(client, "/meter/read-exception-batches/RXB-613")))
    batch["exceptions"][1]["added_by_the_utility"]["usage_point"]["life_support_registered"] = True
    rows = s.review_rows(s.checked_read(batch, "RXB-613"))
    assert [(r["exception_id"], r["proposed_action"]) for r in rows] == [("RX-6107", "estimate"), ("RX-6108", "send a reader"),
                                                                         ("RX-6108", "send a reader")]
    assert rows[2]["what_the_records_show"] == "Registered for life support: UP-4114, 5 Weir Lane, Marlow Reach" and rows[2]["source"] == "UP-4114"
    assert "Registered for life support: UP-4114, 5 Weir Lane, Marlow Reach." in s.summary_lines(batch)


def test_mre_an_empty_field_takes_the_newest_batch_awaiting_review_and_not_the_settled_one(client):
    s = step(MRE)
    batches = read(client, "/meter/read-exception-batches")
    assert s.choose_batch("Review the read exceptions of batch .", batches) == "RXB-611"
    assert s.choose_batch("Review the read exceptions of batch . null", batches) == "RXB-611"
    older = json.loads(json.dumps(batches))
    older["items"] = [b for b in older["items"] if b["id"] != "RXB-611"]
    assert s.choose_batch("Review the read exceptions of batch .", older) == "RXB-613"


def test_mre_no_batch_awaiting_review_stops_with_the_one_sentence(client):
    s = step(MRE)
    batches = json.loads(json.dumps(read(client, "/meter/read-exception-batches")))
    for b in batches["items"]:
        b["status"] = "settled"
    with pytest.raises(SystemExit) as stop:
        s.choose_batch("Review the read exceptions of batch .", batches)
    assert str(stop.value) == "No read exception batch is awaiting review, and nothing was reviewed or saved."


def test_mre_two_batch_ids_stop_first(client):
    with pytest.raises(SystemExit) as stop:
        step(MRE).choose_batch("Compare RXB-611 with RXB-613.", read(client, "/meter/read-exception-batches"))
    assert "It names RXB-611, RXB-613." in str(stop.value) and "Nothing was prepared or saved." in str(stop.value)


def test_mre_the_same_id_in_the_message_and_the_form_is_one_id(client):
    assert step(MRE).choose_batch("Review the read exceptions of batch RXB-613. RXB-613", read(client, "/meter/read-exception-batches")) == "RXB-613"


def test_mre_a_batch_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with RXB-619: the id is taken from the message, and the Tool step's read fails with the
    system's own words, before any save."""
    assert step(MRE).choose_batch(MESSAGES["RXB-611"].replace("611", "619"), read(client, "/meter/read-exception-batches")) == "RXB-619"
    answer = client.get("/meter/read-exception-batches/RXB-619", headers=H)
    assert answer.status_code == 404
    assert "No read exception batch with id RXB-619" in answer.text and "nothing was saved" in answer.text


def test_mre_another_batch_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(MRE).checked_read(read(client, "/meter/read-exception-batches/RXB-611"), "RXB-613")
    assert "The message names RXB-613 and the batch that was read is RXB-611." in str(stop.value)
    assert read(client, "/meter/read-exception-batches/RXB-613/reviews")["items"] == []


def test_mre_an_exception_whose_records_give_no_action_stops(client):
    batch = json.loads(json.dumps(read(client, "/meter/read-exception-batches/RXB-611")))
    batch["exceptions"][3]["added_by_the_utility"]["records_disagree"] = False
    with pytest.raises(SystemExit) as stop:
        step(MRE).checked_read(batch, "RXB-611")
    assert "The records of RX-6104, held back under the rule meter not on the usage point, give no action" in str(stop.value)


def test_mre_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(MRE)
    batch, args, saved, _ = mre_run(client, MESSAGES["RXB-611"])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][3]["proposed_action"] = "accept the read"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(batch, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(batch, {"applied": False, "message": "refused"})
    assert "did not say that the review of RXB-611 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("batch_id", ["RXB-613", ""], ids=["RXB-613", "field left empty"])
def test_mre_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, batch_id):
    s = step(MRE)
    message = MESSAGES[batch_id]
    files = code_files_of(MRE)
    batches = read(client, "/meter/read-exception-batches")
    found = run(pasted(files["1"], "", {"trigger.batch_id": batch_id, "list_read_exception_batches": batches}, as_json))
    assert found == (batch_id or "RXB-611")
    assert run(pasted(files["1"], message, {"list_read_exception_batches": batches}, as_json)) == found
    batch = read(client, "/meter/read-exception-batches/%s" % found)
    args = json.loads(run(pasted(files["2"], message, {"get_read_exception_batch": batch, "choose_the_batch": found}, as_json)))
    assert args == s.save_body(s.checked_read(batch, found))
    saved = save(client, "/meter/read-exception-batches/%s/reviews" % found, args, "batch_id")
    reply = run(pasted(files["3"], message, {"get_read_exception_batch": batch, "save_read_exception_review": saved}, as_json))
    assert reply == s.render_reply(batch, saved)
