"""The workflow of Reliability Return Preparation: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the outage system's
list marks the latest quarter's return, and its read of a return gives every line with its figure, source, standing
and sentence, so code chooses the return and writes it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

RR = "reliability-return-preparation"
if RR not in FORMS:
    pytest.skip("the workflow folder of Reliability Return Preparation is not next to this copy of the utility", allow_module_level=True)

LIST = "/outage/reliability-returns?awaiting_preparation=true"
MESSAGES = {"Prepare reliability return REL-301.": "REL-301", "Prepare reliability return REL-302.": "REL-302",
            "Prepare reliability return .": "REL-301"}


def rr_run(client, message: str, field: str = ""):
    """One run of the workflow on this utility: steps 2 to 7 of workflow/README.md."""
    s = step(RR)
    asked = s.choose_return("%s %s" % (message, field), read(client, LIST))
    case = s.checked_read(read(client, "/outage/reliability-returns/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/outage/reliability-returns/%s/drafts" % asked, args, "return_id")
    return case, args, saved, s.render_reply(case, saved)


def _table(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines()
            if line.startswith("| ") and not line.startswith("| # ")]


@pytest.mark.parametrize("message", MESSAGES)
def test_rr_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(RR, message)
    return_id = MESSAGES[message]
    before = {r: read(client, "/outage/reliability-returns/%s" % r) for r in ("REL-301", "REL-302")}
    case, args, saved, reply = rr_run(client, message)
    assert case["id"] == return_id and saved["return_id"] == return_id
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/outage/reliability-returns/%s/drafts" % return_id) == []
    for r, was in before.items():
        now = read(client, "/outage/reliability-returns/%s" % r)
        assert {k: v for k, v in now.items() if k != "drafts_on_file"} == {k: v for k, v in was.items() if k != "drafts_on_file"}
        assert now["status"] == "to prepare"
    other = "REL-302" if return_id == "REL-301" else "REL-301"
    assert read(client, "/outage/reliability-returns/%s/drafts" % other)["items"] == []


def test_rr_the_save_holds_the_twelve_lines_with_the_systems_figures(client):
    case, args, saved, reply = rr_run(client, "Prepare reliability return REL-301.")
    rows = saved["draft"]["rows"]
    assert [r["line"] for r in rows] == list(range(1, 13))
    assert [r["figure"] for r in rows] == ["1 Aug 2026 to 31 Oct 2026", "1,177", "5", "845", "42,829", "36.39", "0.72", "50.69",
                                           "1 (OUT-7016); 49 customers; 11,760 customer minutes", "1 (OUT-7015)", "0", "-"]
    assert [r["mark"] for r in rows] == ["from the records"] * 8 + ["excluded", "excluded", "from the records", "not stated"]
    assert rows[0]["title"] == "Reporting period" and rows[11]["title"] == "Signed for the utility by"
    assert saved["draft"]["drafted_by"] == "Reliability Return Preparation (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5
    assert "50.54" not in reply and "1177" not in reply


def test_rr_an_interruption_that_cannot_be_counted_is_never_filled_in(client):
    *_, args, saved, reply = rr_run(client, "Prepare reliability return REL-302.")
    line = _table(reply)[10]
    assert line[0] == "11" and line[3] == "1 (OUT-7021)" and line[4] == "OUT-7021" and line[5] == "missing"
    assert "The indices are worked out without OUT-7021." in reply
    assert args["proposal"] == "for the regulatory manager, records are missing"


def test_rr_an_interruption_exactly_on_a_limit_is_named_in_the_summary(client):
    *_, reply = rr_run(client, "Prepare reliability return REL-301.")
    summary = reply.split("\n\n")[0]
    assert "OUT-7014 sits exactly on a limit: OUT-7014 counts: 126 customers, 3 minutes, 378 customer minutes. Exactly 3 minutes is not momentary." in summary
    assert "OUT-7011" not in "\n".join(r[3] + r[4] for r in _table(reply)), "a water outage stands on no line"


def test_rr_the_form_field_alone_names_the_return():
    s = step(RR)
    assert s.choose_return("Prepare reliability return . REL-302", {"items": []}) == "REL-302"
    assert s.choose_return("Prepare reliability return REL-302. REL-302", {"items": []}) == "REL-302"


def test_rr_two_returns_in_the_message_stop_first():
    with pytest.raises(SystemExit) as stop:
        step(RR).choose_return("Compare REL-301 with REL-302.", {"items": []})
    assert "It names REL-301, REL-302." in str(stop.value) and "Nothing was prepared or saved." in str(stop.value)


def test_rr_a_latest_quarter_not_awaiting_preparation_stops_with_one_sentence(client, store):
    """The instructions' exception: a message that names no return, and the latest quarter's return is not to prepare.
    The list of returns awaiting preparation then holds REL-302 only, and the run never takes it in its place."""
    store.data["ou_returns"]["REL-301"]["status"] = "filed"
    listing = read(client, LIST)
    assert [r["id"] for r in listing["items"]] == ["REL-302"]
    with pytest.raises(SystemExit) as stop:
        step(RR).choose_return("Prepare reliability return .", listing)
    assert str(stop.value) == "The return of the latest quarter is not awaiting preparation, and nothing was prepared or saved."
    with pytest.raises(SystemExit):
        step(RR).choose_return("Prepare reliability return .", {"detail": "not a list"})


def test_rr_a_return_the_system_does_not_hold_ends_at_the_read(client):
    """Test 5 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    assert step(RR).choose_return("Prepare reliability return REL-309.", read(client, LIST)) == "REL-309"
    answer = client.get("/outage/reliability-returns/REL-309", headers=H)
    assert answer.status_code == 404 and "No reliability return with id REL-309" in answer.text and "nothing was saved" in answer.text


def test_rr_another_return_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(RR).checked_read(read(client, "/outage/reliability-returns/REL-301"), "REL-302")
    assert "The message names REL-302 and the return that was read is REL-301." in str(stop.value)
    assert read(client, "/outage/reliability-returns/REL-302/drafts")["items"] == []


def test_rr_a_read_that_lacks_a_line_stops(client):
    case = read(client, "/outage/reliability-returns/REL-301")
    case["added_by_the_utility"]["lines"].pop(7)
    with pytest.raises(SystemExit) as stop:
        step(RR).checked_read(case, "REL-301")
    assert "does not give the 12 lines of the format" in str(stop.value)


def test_rr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RR)
    case, args, saved, _ = rr_run(client, "Prepare reliability return REL-301.")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][7]["figure"] = "50.54"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the return that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the draft of REL-301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message, field, return_id", [("Prepare reliability return .", "", "REL-301"),
                                                       ("Prepare reliability return REL-302.", "REL-302", "REL-302")])
def test_rr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message, field, return_id):
    s = step(RR)
    files = code_files_of(RR)
    listing = read(client, LIST)
    found = run(pasted(files["1"], message, {"list_reliability_returns": listing, "trigger.return_id": field}, as_json))
    assert found == return_id == s.choose_return("%s %s" % (message, field), listing)
    case = read(client, "/outage/reliability-returns/%s" % return_id)
    args = json.loads(run(pasted(files["2"], message, {"get_reliability_return": case, "choose_the_return": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, return_id))
    saved = save(client, "/outage/reliability-returns/%s/drafts" % return_id, args, "return_id")
    reply = run(pasted(files["3"], message, {"get_reliability_return": case, "save_reliability_return": saved}, as_json))
    assert reply == s.render_reply(case, saved)
