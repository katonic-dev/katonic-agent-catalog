"""The legal front door desk's settings (../legal/desks/front-door), held to the workflow forms and to this company.

Each canned reply of demo-replies.json is the reply the agent's workflow step.py writes for the case against this
service at company date 2026-11-30, with its Saved line in the stand-in's words; the short replies are the two sentences
for an id not held. Each case carries its agent's test message, and names only its own request or right (the run for
today names none), so the workflow's first step finds one id in it, or today; each kind's instruction repeats the
sections of the agent's instructions word for word. No case shows a record of a request for personal data.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

import workflow_steps_legal_front as w

DESK = Path(__file__).resolve().parents[2] / "legal" / "desks" / "front-door"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the legal front door desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))["replies"]
AGENT = {"Request to legal": "legal-request-triage", "Request for personal data": "data-subject-request-preparation",
         "IP renewals": "ip-renewal-check"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's legal system."


def key_of(case):
    keys = [k for k in REPLIES if k.lower() in case["title"].lower()]
    assert len(keys) == 1, case["title"]
    return keys[0]


def message_of(case):
    return re.search(r"^THE ASK\n(.+)$", case["text"], re.M).group(1)


def test_every_case_has_one_reply_and_the_queue_is_the_scenarios():
    assert sorted(key_of(c) for c in CASES) == sorted(REPLIES)
    assert len(CASES) == 22 and {c["kind"] for c in CASES} == set(AGENT) == set(CONFIG["routing"]["kinds"])
    # the queue is written last to first: the first case of the queue is the file's last
    assert CASES[-1]["title"].startswith("LRQ-9501:") and CASES[0]["title"].startswith("IPR-4999:")


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_case_carries_its_agents_test_message_and_one_id_for_the_workflow(case):
    agent = AGENT[case["kind"]]
    message = message_of(case)
    sent = [t.get("input") for t in w.load(w.AGENTS / agent / "tests.yaml")["tests"] if t["given"] == "company_connected"]
    assert message in sent, message
    whole = CONFIG["routing"]["kinds"][case["kind"]]["instruction"] + "\n" + json.dumps(case, ensure_ascii=False)
    finder = getattr(w.step(agent), w.KINDS[agent]["find"])
    assert finder(whole) == finder(message), "the workflow's first step finds the case's own id, or today, in what the desk sends"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_canned_reply_is_the_workflows_reply_with_the_stand_ins_saved_line(case):
    agent, k = AGENT[case["kind"]], w.KINDS[AGENT[case["kind"]]]
    client = TestClient(create_app(make_env()))
    ident = getattr(w.step(agent), k["find"])(message_of(case))
    answer = client.get(w.P + k["get"](ident), headers=H)
    reply = REPLIES[key_of(case)]
    if answer.status_code != 200:
        assert answer.status_code == 404 and ident in answer.json()["detail"]
        assert "Proposal:" not in reply and "Saved:" not in reply and len(reply.splitlines()) == 1
        assert ident in reply and reply.endswith("saved.") and len(re.findall(r"\. ", reply)) == 1, "two sentences"
        return
    s = w.step(agent)
    read = answer.json()
    body = s.save_body(read, ident)
    saved = w.post(client, w.save_path(agent, body), body)
    own = s.render_reply(read, saved).splitlines()
    got = reply.splitlines()
    assert len(got) == len(own)
    for mine, theirs in zip(own, got):
        if mine.startswith("Saved: version 1 of "):
            assert theirs == STAND_IN + mine.split(" is saved as a draft.", 1)[1]
        else:
            assert theirs == mine


def test_each_kinds_instruction_repeats_the_agents_sections_word_for_word():
    for kind, agent in AGENT.items():
        text = (w.AGENTS / agent / "instructions.md").read_text(encoding="utf-8")
        parts = re.split(r"^## (.+)$", text, flags=re.M)
        sections = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}
        instruction = CONFIG["routing"]["kinds"][kind]["instruction"]
        for name in ("How to work", "Output", "The marks", "What you do not do"):
            assert "%s\n%s" % (name.upper(), sections[name]) in instruction, (kind, name)


def test_a_proposal_marks_the_button_the_kind_offers_and_no_decision_changes_the_company():
    allowed = {k: v["decisions"] for k, v in CONFIG["routing"]["kinds"].items()}
    by_id = {d["id"]: d for d in CONFIG["decisions"]}
    for kind, agent in AGENT.items():
        for _, proposal in w.KINDS[agent]["cases"].values():
            marked = [d for d in allowed[kind] if proposal in by_id[d].get("proposalPrefix", [])]
            assert len(marked) == (0 if proposal.endswith("the rules do not cover it") else 1), (kind, proposal)
        order = [d["id"] for d in CONFIG["decisions"] if d["id"] in allowed[kind]]
        assert order == allowed[kind], "the buttons follow the order of the desk's list"
    assert "change operation" in CONFIG["$comment"] and all(set(v) <= set(by_id) for v in allowed.values())
    assert set(CONFIG["waitingStatuses"]) | set(CONFIG["closedStatuses"]) <= set(CONFIG["statuses"])


def test_every_mark_a_reply_holds_is_a_mark_of_the_desk_with_its_tone():
    tones = CONFIG["draft"]["markTones"]
    for case in CASES:
        reply = REPLIES[key_of(case)]
        marks = [row.split(" | ")[-1].rstrip(" |") for row in reply.splitlines() if re.match(r"^\| \d+ \|", row)]
        assert all(m in CONFIG["draft"]["marks"] and m in tones for m in marks), case["title"]
        counted = CONFIG["routing"]["kinds"][case["kind"]]["marks"]
        assert all(m in counted for m in marks if tones[m] != "plain"), (case["title"], "a mark to act on is counted for its kind")


def test_no_case_shows_a_record_of_a_request_for_personal_data_or_a_person_a_record_names():
    client = TestClient(create_app(make_env()))
    for case in [c for c in CASES if c["kind"] == "Request for personal data"]:
        answer = client.get(w.P + "/data-subject-request-checks/%s" % case["reference"], headers=H)
        if answer.status_code != 200:
            continue
        index = answer.json()["index"]
        shown = json.dumps(case, ensure_ascii=False)
        for entry in index if isinstance(index, list) else []:
            assert entry["records"] not in shown, (case["title"], entry["records"])
        assert "THE RECORDS" not in case["text"]
