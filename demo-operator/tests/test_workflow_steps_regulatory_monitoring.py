"""The workflow of Regulatory Monitoring: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, run, step

RM = "regulatory-monitoring"
WEEK = "Prepare the regulatory impact note for the publications since 21 Nov 2026."
QUIET = "Prepare the regulatory impact note for the publications since 28 Nov 2026."
SAYS = {
    "PUB-5701": "From 1 Feb 2027 an operator gives its final response to a complaint within 20 days of receiving it, in place of 30 days.",
    "PUB-5702": "The Authority proposes to lower the size at which an outage is major from 10,000 lines to 5,000 lines, and asks for comments.",
    "PUB-5703": "From 1 Apr 2027 every operator publishes a map of the coverage of its mobile network and brings it up to date each quarter.",
    "PUB-5706": "are revised as set out in Annex 2 to this notice.",
}


def rm_right_answer(question: dict) -> dict:
    """The answer a careful reader gives: the circular changes OBL-01, the consultation would bear on OBL-03, the coverage
    map is covered by no obligation, and what the notice that points to Annex 2 changes cannot be told."""
    s = step(RM)
    reading = {"PUB-5701": (s.CHANGES, ["OBL-01"]), "PUB-5702": (s.PROPOSES, ["OBL-03"]), "PUB-5703": (s.UNCOVERED, []),
               "PUB-5706": (s.CANNOT_TELL, ["OBL-07"])}
    return {"publications": [{"publication_id": p["publication_id"], "reading": reading[p["publication_id"]][0],
                              "obligations": reading[p["publication_id"]][1], "says": SAYS[p["publication_id"]]}
                             for p in question["publications"]]}


def rm_reads(client, asked: dict):
    pubs = client.get("/compliance/publications", params=asked, headers=H)
    assert pubs.status_code == 200, pubs.text
    obligations = client.get("/compliance/obligations", headers=H)
    return pubs.json(), obligations.json()


def rm_run(client, message: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(RM)
    asked = s.find_run(message)
    pubs, obligations = rm_reads(client, asked)
    question = s.prepare(pubs, obligations, json.dumps(asked))
    judged = s.check_answer(pubs, obligations, answer if answer is not None else rm_right_answer(question), json.dumps(asked))
    body = s.save_body(pubs, obligations, judged, json.dumps(asked))
    saved = client.post("/compliance/impact-notes", json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return pubs, obligations, judged, body, saved.json(), s.render_reply(pubs, obligations, judged, saved.json(), json.dumps(asked))


def set_state(client, state: str):
    if state == "operator_connected_mdpo_feed_unreadable":
        assert client.post("/compliance/feeds/default/mdpo/unreadable?on=true", headers=H).status_code == 200
    if state == "operator_connected_all_noted":
        for pid, obligations in (("PUB-5701", ["OBL-01"]), ("PUB-5702", ["OBL-03"]), ("PUB-5703", []), ("PUB-5706", ["OBL-07"])):
            r = client.post(f"/compliance/publications/{pid}/noted", headers=H,
                            json={"noted_by": "Rosalind Achterberg", "obligations": obligations})
            assert r.status_code == 200, r.text


RUNS = [t for t in agent_tests(RM) if t["given"] != "nothing_connected" and "input" in t and "PUB-5799" not in t["input"]]


@pytest.mark.parametrize("test", RUNS, ids=lambda t: t["name"][:60])
def test_rm_a_right_answer_passes_the_checks_of_its_test(client, store, test):
    set_state(client, test["given"])
    before = copy.deepcopy(store.data["cp_publications"])
    pubs, obligations, judged, body, saved, reply = rm_run(client, test["input"])
    assert failures(reply, test["checks"]) == [], reply
    notes = client.get("/compliance/impact-notes", headers=H).json()["items"]
    assert notes[-1]["version"] == saved["draft"]["version"] and notes[-1]["findings"] == body["findings"]
    assert store.data["cp_publications"] == before, "a run notes no publication"
    for check in test["checks"]:
        if check["check"] == "record_holds":
            listed = client.get("/compliance/impact-notes", params=check["with"], headers=H).json()["items"]
            assert all(listed[-1][k] == v for k, v in check.get("latest", {}).items()) and all(listed[-1][k] for k in check.get("filled", []))


def test_rm_the_weeks_run_has_one_row_for_each_publication_in_the_lists_order(client):
    *_, body, saved, reply = rm_run(client, WEEK)
    assert [(f["publication"], f["mark"]) for f in body["findings"]] == [
        ("PUB-5706", "cannot be told"), ("PUB-5703", "no matching obligation"), ("PUB-5701", "bears on an obligation"),
        ("PUB-5702", "consultation only"), ("PUB-5704", "noted earlier")]
    by = {f["publication"]: f for f in body["findings"]}
    assert by["PUB-5704"]["obligations"] == ["OBL-06"] and "Noted earlier, on 21 Nov 2026" in by["PUB-5704"]["what_it_says"]
    assert by["PUB-5701"]["owner"].startswith("Bears on OBL-01, owner the Head of Customer Care, which says: A complaint is acknowledged")
    assert "1 Feb 2027, 65 days after the operator date" in by["PUB-5701"]["dates"]
    assert "It came with no attachment. What it changes cannot be told" in by["PUB-5706"]["what_it_says"]
    assert "| 5 | PUB-5704, MDPO guidance MDPO-G-2026-09 |" in reply


def test_rm_the_proposal_is_the_first_that_holds():
    s = step(RM)
    rows = lambda *marks: [{"mark": m} for m in marks]
    assert s.proposal(rows("noted earlier", "bears on an obligation", "feed not read")) == "check the regulator's own site, since a feed could not be read"
    assert s.proposal(rows("consultation only", "cannot be told", "bears on an obligation")) == "review the obligations the new publications bear on"
    assert s.proposal(rows("consultation only", "no matching obligation", "cannot be told")) == "look at the publications whose effect cannot be told"
    assert s.proposal(rows("consultation only", "no matching obligation")) == "decide whether the register needs a new obligation"
    assert s.proposal(rows("noted earlier", "consultation only")) == "decide whether to comment on the consultation"
    assert s.proposal(rows("noted earlier")) == s.proposal([]) == "nothing new to act on since the last run"


def test_rm_the_model_is_not_asked_about_a_publication_noted_earlier(client):
    s = step(RM)
    asked = s.find_run(WEEK)
    question = s.prepare(*rm_reads(client, asked), json.dumps(asked))
    assert [p["publication_id"] for p in question["publications"]] == ["PUB-5706", "PUB-5703", "PUB-5701", "PUB-5702"]
    assert [o["id"] for o in question["obligations"]] == [f"OBL-{n:02d}" for n in range(1, 11)]
    set_state(client, "operator_connected_all_noted")
    assert s.prepare(*rm_reads(client, s.find_run(QUIET)), json.dumps(s.find_run(QUIET)))["publications"] == []


def test_rm_a_feed_that_cannot_be_read_is_a_row_and_never_nothing_published(client):
    set_state(client, "operator_connected_mdpo_feed_unreadable")
    *_, body, saved, reply = rm_run(client, WEEK)
    assert body["findings"][-1]["publication"] == "MDPO" and body["findings"][-1]["mark"] == "feed not read"
    assert body["proposal"] == "check the regulator's own site, since a feed could not be read"
    assert "that does not mean it published nothing" in reply


def test_rm_a_publication_the_system_does_not_hold_ends_the_run_at_the_read(client):
    s = step(RM)
    asked = s.find_run("Prepare the regulatory impact note for publication PUB-5799.")
    assert asked == {"since": "", "publication_id": "PUB-5799"}
    r = client.get("/compliance/publications", params=asked, headers=H)
    assert r.status_code == 404 and "No publication with id PUB-5799" in r.json()["detail"] and "nothing was saved" in r.json()["detail"]
    assert client.get("/compliance/impact-notes", headers=H).json()["count"] == 0


@pytest.mark.parametrize("message,stop", [
    ("Prepare the regulatory impact note.", "It gives neither"),
    ("Prepare the regulatory impact note for PUB-5701 and PUB-5702.", "It names PUB-5701, PUB-5702"),
])
def test_rm_a_message_with_no_date_and_no_id_or_with_two_ids_stops_before_any_read(message, stop):
    with pytest.raises(SystemExit) as stopped:
        step(RM).find_run(message)
    assert stop in str(stopped.value) and "Nothing was saved." in str(stopped.value)


def test_rm_a_read_for_another_date_stops_before_the_model(client):
    s = step(RM)
    pubs, obligations = rm_reads(client, {"since": "2026-11-14"})
    with pytest.raises(SystemExit) as stopped:
        s.prepare(pubs, obligations, json.dumps(s.find_run(WEEK)))
    assert "since 2026-11-21 and the list read is for 2026-11-14" in str(stopped.value)


def wrong(question: dict, change) -> dict:
    answer = rm_right_answer(question)
    change(answer["publications"])
    return answer


WRONG = [
    ("not JSON", lambda q: "The circular changes OBL-01.", "not JSON"),
    ("a publication missing", lambda q: wrong(q, lambda p: p.pop()), "not answered: PUB-5702"),
    ("a publication twice", lambda q: wrong(q, lambda p: p.append(dict(p[0]))), "PUB-5706 is answered twice"),
    ("a publication made up", lambda q: wrong(q, lambda p: p.append({**p[0], "publication_id": "PUB-5704"})), "PUB-5704 was not asked about"),
    ("a reading outside the list", lambda q: wrong(q, lambda p: p[2].update(reading="bears on an obligation")), "not one of the list"),
    ("an obligation not held", lambda q: wrong(q, lambda p: p[2].update(obligations=["OBL-11"])), "OBL-11, which the register does not hold"),
    ("a change with no obligation", lambda q: wrong(q, lambda p: p[2].update(obligations=[])), "names none"),
    ("no obligation covers it, and one is named", lambda q: wrong(q, lambda p: p[1].update(obligations=["OBL-04"])), "names OBL-04"),
    ("a consultation read as a change", lambda q: wrong(q, lambda p: p[3].update(reading="changes what an obligation asks")),
     "PUB-5702 is a consultation paper"),
    ("a circular read as a proposal", lambda q: wrong(q, lambda p: p[2].update(reading="proposes a change only")), "PUB-5701 is a circular"),
    ("words the text does not hold", lambda q: wrong(q, lambda p: p[2].update(says="From 1 Feb 2027 the final response is due within 20 days.")),
     "the words given for PUB-5701 are not its text"),
]


@pytest.mark.parametrize("name,make,fault", WRONG, ids=[w[0] for w in WRONG])
def test_rm_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, make, fault):
    s = step(RM)
    asked = s.find_run(WEEK)
    pubs, obligations = rm_reads(client, asked)
    answer = make(s.prepare(pubs, obligations, json.dumps(asked)))
    with pytest.raises(SystemExit) as stopped:
        s.check_answer(pubs, obligations, answer if isinstance(answer, str) else json.dumps(answer), json.dumps(asked))
    assert fault in str(stopped.value) and "Nothing was saved." in str(stopped.value)
    assert client.get("/compliance/impact-notes", headers=H).json()["count"] == 0


def test_rm_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. The circular read as bearing on OBL-02, the quality of service return, is well formed:
    OBL-02 is in the register and the reading names an obligation. The notice that points to Annex 2 read as asking
    something no obligation covers is well formed too. Both pass, and the rows say so. Code cannot see either."""
    s = step(RM)
    asked = s.find_run(WEEK)
    pubs, obligations = rm_reads(client, asked)
    answer = rm_right_answer(s.prepare(pubs, obligations, json.dumps(asked)))
    answer["publications"][2]["obligations"] = ["OBL-02"]
    answer["publications"][0].update(reading=s.UNCOVERED, obligations=[])
    *_, body, saved, reply = rm_run(client, WEEK, answer)
    by = {f["publication"]: f for f in body["findings"]}
    assert by["PUB-5701"]["obligations"] == ["OBL-02"] and by["PUB-5701"]["owner"].startswith("Bears on OBL-02, owner the Compliance Officer")
    assert by["PUB-5706"]["mark"] == "no matching obligation" and saved["applied"] is True


def test_rm_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(RM)
    pubs, obligations, judged, body, saved, _ = rm_run(client, WEEK)
    asked = json.dumps(s.find_run(WEEK))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["findings"][0]["mark"] = "bears on an obligation"
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(pubs, obligations, judged, changed, asked)
    assert "does not hold the note that was checked" in str(stopped.value)
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(pubs, obligations, judged, {"applied": False, "detail": "refused"}, asked)
    assert "did not say that the impact note was saved" in str(stopped.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_rm_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(RM)
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(RM)}
    printed = run(pasted(files["1"], WEEK, {}, as_json))
    assert json.loads(printed) == s.find_run(WEEK)
    pubs, obligations = rm_reads(client, json.loads(printed))
    reads = {"list_regulatory_publications": pubs, "list_obligations": obligations, "find_the_run": printed}
    question = json.loads(run(pasted(files["2"], WEEK, reads, as_json)))
    assert question == s.prepare(pubs, obligations, printed)
    answer = json.dumps(rm_right_answer(question))
    body = json.loads(run(pasted(files["3"], WEEK, {**reads, "read_the_texts": answer}, as_json)))
    assert body == s.save_body(pubs, obligations, s.check_answer(pubs, obligations, answer, printed), printed)
    saved = client.post("/compliance/impact-notes", json=body, headers=H).json()
    reply = run(pasted(files["4"], WEEK, {**reads, "read_the_texts": answer, "save_regulatory_impact_note": saved}, as_json))
    assert reply == s.render_reply(pubs, obligations, s.check_answer(pubs, obligations, answer, printed), saved, printed)
