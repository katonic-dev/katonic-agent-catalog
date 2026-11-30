"""The workflow of Regulatory Return Preparation: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, the
submission after the approval step is what the operator accepts, wrong answers are refused before anything is saved, and
the text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

RRP = "regulatory-return-preparation"
RETURNS = ("RET-5501", "RET-5502", "RET-5503", "RET-5504", "RET-5505")
SAYS = "Failover test of the Tallowby ring as agreed with the change board."


def message(rid):
    return "Prepare the regulatory return %s for the compliance officer." % rid


def rrp_right_answer(question: dict) -> dict:
    """The answer a careful reader gives: note 1 of TT-6741 says OUT-7704 was a failover test agreed with the change board;
    no other note says an outage was planned."""
    s = step(RRP)
    out = []
    for o in question["outages"]:
        note = next((n for n in o["notes"] if n["text"].startswith("Failover test")), None)
        out.append({"outage_id": o["outage_id"], "notes_say": s.PLANNED if note else s.NOT_PLANNED,
                    "note_ref": note["note_ref"] if note else "", "says": SAYS if note else ""})
    return {"return_id": question["return_id"], "outages": out}


def rrp_reads(client, rid):
    return read(client, "/compliance/returns/%s/format" % rid), read(client, "/compliance/returns/%s/data" % rid)


def rrp_run(client, rid, answer=None):
    s = step(RRP)
    asked = s.find_return_id(message(rid))
    fmt, data = rrp_reads(client, asked)
    question = s.prepare(fmt, data, asked)
    judged = s.check_answer(fmt, data, answer if answer is not None else rrp_right_answer(question), asked)
    body = s.save_body(fmt, data, judged, asked)
    saved = client.post("/compliance/returns/%s/drafts" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return fmt, data, judged, body, saved.json(), s.render_reply(fmt, data, judged, saved.json(), asked)


@pytest.mark.parametrize("rid", RETURNS)
def test_rrp_a_right_answer_passes_the_checks_of_its_test(client, rid):
    tests = [t for t in agent_tests(RRP) if t.get("input") == message(rid) and t["given"] == "operator_connected"]
    assert len(tests) == 1, rid
    fmt, data, judged, body, saved, reply = rrp_run(client, rid)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/compliance/returns/%s/drafts" % rid)["items"]
    assert drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["rows"] == body["rows"]
    assert read(client, "/compliance/returns/%s/data" % rid)["status"] == "not submitted"
    for check in tests[0]["checks"]:
        if check["check"] == "record_holds":
            assert all(drafts[-1][k] == v for k, v in check.get("latest", {}).items()) and all(drafts[-1][k] for k in check.get("filled", []))


def test_rrp_the_quarters_return_fills_every_figure_with_the_tickets_and_gives_both(client):
    *_, body, saved, reply = rrp_run(client, "RET-5501")
    rows = {r["item"]: r for r in body["rows"]}
    assert list(rows) == ["RF-%d" % n for n in range(1, 10)] + ["OUT-7704"]
    assert rows["RF-2"]["figure_or_text"] == "4,180; without the 36 tickets of OUT-7704: 4,144"
    assert rows["RF-3"]["figure_or_text"].startswith("3,887 of 4,180, 92.99 percent;")
    assert (rows["RF-5"]["figure_or_text"], rows["RF-5"]["mark"]) == ("care: 612; customer: 598", "disagree")
    assert [(rows[k]["mark"], rows[k]["figure_or_text"]) for k in ("RF-7", "RF-8")] == [("cannot be told", "-"), ("format unclear", "-")]
    assert rows["RF-9"]["mark"] == "for the officer" and rows["RF-9"]["working_and_records"].endswith("See the row on OUT-7704.")
    assert rows["OUT-7704"]["figure_or_text"] == ("With its 36 tickets: RF-2 4,180; RF-3 3,887 of 4,180, 92.99 percent; RF-4 19.4 hours. "
                                                 "Without them: RF-2 4,144; RF-3 3,851 of 4,144, 92.93 percent; RF-4 19.6 hours")
    assert 'TT-6741 note 1, 14 Aug 2026 at 09:40, by the transmission engineer, reads "%s"' % SAYS in rows["OUT-7704"]["working_and_records"]
    assert [x.split(":")[0] for x in body["not_held"]] == ["RF-7", "RF-8"]
    assert reply.splitlines()[2].startswith("First: OUT-7704 is recorded as unplanned, and TT-6741 note 1 reads")


def test_rrp_an_outage_that_is_not_major_is_one_row_and_no_report(client):
    *_, body, saved, reply = rrp_run(client, "RET-5504")
    assert [(r["item"], r["mark"]) for r in body["rows"]] == [("RF-11", "not major")]
    assert body["proposal"] == "for the compliance officer, no report is due" and body["not_held"] == []
    assert "is due by" not in reply.splitlines()[1]


def test_rrp_the_submission_after_the_approval_is_what_the_operator_accepts(client):
    """Steps 11 and 12 of the workflow: after the compliance officer approves, the saved version is recorded as submitted."""
    *_, saved, _ = rrp_run(client, "RET-5502")
    done = client.post("/compliance/returns/RET-5502/submission", headers=H,
                       json={"draft_version": saved["draft"]["version"], "submitted_by": "Rosalind Achterberg"})
    assert done.status_code == 200 and done.json()["status"] == "submitted"
    *_, saved, _ = rrp_run(client, "RET-5504")
    refused = client.post("/compliance/returns/RET-5504/submission", headers=H,
                          json={"draft_version": saved["draft"]["version"], "submitted_by": "Rosalind Achterberg"})
    assert refused.status_code == 409 and "says no report is due" in refused.json()["detail"]


def test_rrp_a_return_the_system_does_not_hold_ends_the_run_at_the_read(client):
    s = step(RRP)
    asked = s.find_return_id(message("RET-5599"))
    r = client.get("/compliance/returns/%s/format" % asked, headers=H)
    assert r.status_code == 404 and "No return with id RET-5599" in r.json()["detail"] and "nothing was saved" in r.json()["detail"]


@pytest.mark.parametrize("text,stop", [("Prepare the regulatory return.", "It names none"),
                                       ("Prepare RET-5501 and RET-5502.", "It names RET-5501, RET-5502")])
def test_rrp_a_message_with_no_return_or_two_stops_before_any_read(text, stop):
    with pytest.raises(SystemExit) as stopped:
        step(RRP).find_return_id(text)
    assert stop in str(stopped.value)


def test_rrp_a_read_of_another_return_stops_before_the_model(client):
    fmt, data = rrp_reads(client, "RET-5502")
    with pytest.raises(SystemExit) as stopped:
        step(RRP).prepare(fmt, data, "RET-5503")
    assert "names RET-5503 and the return that was read is RET-5502" in str(stopped.value)


def wrong(question, change):
    answer = rrp_right_answer(question)
    change(answer)
    return answer


WRONG = [
    ("not JSON", lambda q: "OUT-7704 was a planned test.", "not JSON"),
    ("the wrong return", lambda q: wrong(q, lambda a: a.update(return_id="RET-5502")), "not about RET-5505"),
    ("an outage missing", lambda q: wrong(q, lambda a: a["outages"].clear()), "not answered: OUT-7704"),
    ("an outage twice", lambda q: wrong(q, lambda a: a["outages"].append(dict(a["outages"][0]))), "OUT-7704 is answered twice"),
    ("an outage made up", lambda q: wrong(q, lambda a: a["outages"].append({**a["outages"][0], "outage_id": "OUT-7701"})), "OUT-7701 was not asked about"),
    ("an answer outside the list", lambda q: wrong(q, lambda a: a["outages"][0].update(notes_say="planned")), "not one of the list"),
    ("a note that is not the outage's", lambda q: wrong(q, lambda a: a["outages"][0].update(note_ref="TT-6012 note 1")), "is not one of its notes"),
    ("words the note does not hold", lambda q: wrong(q, lambda a: a["outages"][0].update(says="The outage was a planned failover test.")),
     "are not the words of TT-6741 note 1"),
    ("a quote where no note is said to speak", lambda q: wrong(q, lambda a: a["outages"][0].update(notes_say="no note says it was planned")),
     "still quotes one"),
]


@pytest.mark.parametrize("name,make,fault", WRONG, ids=[w[0] for w in WRONG])
def test_rrp_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, make, fault):
    s = step(RRP)
    fmt, data = rrp_reads(client, "RET-5505")
    answer = make(s.prepare(fmt, data, "RET-5505"))
    with pytest.raises(SystemExit) as stopped:
        s.check_answer(fmt, data, answer if isinstance(answer, str) else json.dumps(answer), "RET-5505")
    assert fault in str(stopped.value) and "Nothing was saved." in str(stopped.value)
    assert read(client, "/compliance/returns/RET-5505/drafts")["count"] == 0


def test_rrp_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that says no note of OUT-7704 calls it planned is well formed: it passes,
    RF-17 is filled with "Recorded as unplanned", and RET-5505 goes to the officer as ready to check and submit."""
    s = step(RRP)
    fmt, data = rrp_reads(client, "RET-5505")
    answer = {"return_id": "RET-5505", "outages": [{"outage_id": "OUT-7704", "notes_say": s.NOT_PLANNED, "note_ref": "", "says": ""}]}
    *_, body, saved, reply = rrp_run(client, "RET-5505", answer)
    assert body["rows"][-1] == {"item": "RF-17", "figure_or_text": "Recorded as unplanned", "working_and_records": body["rows"][-1]["working_and_records"],
                                "mark": "filled"}
    assert body["proposal"] == "for the compliance officer to check and submit" and "First:" not in reply


def test_rrp_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(RRP)
    fmt, data, judged, body, saved, _ = rrp_run(client, "RET-5502")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "not major"
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(fmt, data, judged, changed, "RET-5502")
    assert "does not hold the draft that was checked" in str(stopped.value)
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(fmt, data, judged, {"applied": False}, "RET-5502")
    assert "did not say that the draft of RET-5502 was saved" in str(stopped.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_rrp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(RRP)
    msg = message("RET-5501")
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(RRP)}
    rid = run(pasted(files["1"], msg, {}, as_json))
    assert rid == "RET-5501"
    fmt, data = rrp_reads(client, rid)
    reads = {"get_return_format": fmt, "get_return_data": data, "find_the_return": rid}
    question = json.loads(run(pasted(files["2"], msg, reads, as_json)))
    assert question == s.prepare(fmt, data, rid)
    answer = json.dumps(rrp_right_answer(question))
    body = json.loads(run(pasted(files["3"], msg, {**reads, "read_the_notes": answer}, as_json)))
    assert body == s.save_body(fmt, data, s.check_answer(fmt, data, answer, rid))
    saved = client.post("/compliance/returns/RET-5501/drafts", json=body, headers=H).json()
    reply = run(pasted(files["4"], msg, {**reads, "read_the_notes": answer, "save_regulatory_return": saved}, as_json))
    assert reply == s.render_reply(fmt, data, s.check_answer(fmt, data, answer, rid), saved)
