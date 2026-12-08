"""The contacts desk's settings (../customer-service/desks/contacts), held to the workflow forms and to this company.

Each canned reply of demo-replies.json is the reply the agent's workflow step.py writes for the case against this service
at company date 2026-11-30, with its Saved line in the stand-in's words; for Call Summary the note is the one the laptop
test of the workflow forms gives as the model's part. The short replies are the two sentences for an id not held. Each
case carries its agent's test message, names no other id of its kind, so the workflow's first step finds the case's own
id in what the desk sends, and each kind's instruction repeats the sections of the agent's instructions word for word.

Call Summary was rebuilt as a model-led agent (customer-service/agents/call-summary), so the desk's After-call note kind,
its cases and its canned replies are of the earlier form. They wait for the desk to be rebuilt for the model-led note:
the tests below hold the three other kinds, and one test only checks that the waiting kind is still on the desk.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

import test_workflow_steps_customer_service_contacts as w

DESK = Path(__file__).resolve().parents[2] / "customer-service" / "desks" / "contacts"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the contacts desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))["replies"]
AGENT = {"Inbound email": "email-triage", "New ticket": "ticket-triage", "Customer context": "customer-context",
         "After-call note": "call-summary"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's support system. Nothing was changed."
NOT_HELD = {"EML-4299", "TKT-4199", "CUS-699", "CALL-4399"}
WAITING = {"After-call note"}   # the kind of the rebuilt Call Summary, which waits for the desk to be rebuilt
HELD = {kind: agent for kind, agent in AGENT.items() if kind not in WAITING}
HELD_CASES = [c for c in CASES if c["kind"] not in WAITING]


def key_of(case):
    keys = [k for k in REPLIES if k.lower() in case["title"].lower()]
    assert len(keys) == 1, case["title"]
    return keys[0]


def message_of(case):
    return re.search(r"^THE ASK\n(.+)$", case["text"], re.M).group(1)


def found_id(agent, text):
    found = getattr(w.step(agent), w.KINDS[agent]["find"])(text)
    return found["customer_id"] if isinstance(found, dict) else found


def test_every_case_has_one_reply_and_the_queue_is_the_area_files():
    assert sorted(key_of(c) for c in CASES) == sorted(REPLIES)
    assert len(CASES) == 27 and {c["kind"] for c in CASES} == set(AGENT) == set(CONFIG["routing"]["kinds"])
    queue = [c["reference"] for c in reversed(HELD_CASES)]
    want = [case for agent in HELD.values() for case in list(w.KINDS[agent]["cases"]) + [w.KINDS[agent]["not_held"]]]
    assert queue == want, "the queue reads kind by kind in the order of the area file, written last to first"


@pytest.mark.parametrize("case", HELD_CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_case_carries_its_agents_test_message_and_one_id_for_the_workflow(case):
    agent = AGENT[case["kind"]]
    message = message_of(case)
    sent = [t.get("input") for t in w.load(w.AGENTS / agent / "tests.yaml")["tests"] if t["given"] == "company_connected"]
    assert message in sent, message
    whole = CONFIG["routing"]["kinds"][case["kind"]]["instruction"] + "\n" + json.dumps(case, ensure_ascii=False)
    finder = getattr(w.step(agent), w.KINDS[agent]["find"])
    assert finder(whole) == finder(message), "the workflow's first step finds the case's own id in what the desk sends"
    assert found_id(agent, message) == case["reference"]
    assert not re.search(r"\d{13}", json.dumps(case)), "a card number shows only its last four digits"


@pytest.mark.parametrize("case", HELD_CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_canned_reply_is_the_workflows_reply_with_the_stand_ins_saved_line(case):
    agent, k = AGENT[case["kind"]], w.KINDS[AGENT[case["kind"]]]
    client = TestClient(create_app(make_env()))
    ident = case["reference"]
    reply = REPLIES[key_of(case)]
    contact = w.CONTACT.get(ident) if agent == "customer-context" else None
    answer = client.get(w.P + k["get"] % ident, headers=H, params={"contact": contact} if contact else {})
    if ident in NOT_HELD:
        assert answer.status_code == 404 and ident in answer.json()["detail"]
        assert "Proposal:" not in reply and "Saved:" not in reply and len(reply.splitlines()) == 1 and ident in reply
        assert reply.count(". ") == 1 and reply.endswith(" or saved."), "two sentences, and nothing saved"
        return
    s = w.step(agent)
    read = answer.json()
    body = w.body_of(s, agent, read, ident)
    saved = w.save(client, agent, ident, body)
    own = w.reply_of(s, agent, read, saved, ident).splitlines()
    got = reply.splitlines()
    assert len(got) == len(own)
    for mine, theirs in zip(own, got):
        if mine.startswith("Saved: version 1 of "):
            assert theirs == STAND_IN
        else:
            assert theirs == mine
    assert got[-1] == "Proposal: " + k["cases"][ident]


def test_each_kinds_instruction_repeats_the_agents_sections_word_for_word():
    for kind, agent in HELD.items():
        text = (w.AGENTS / agent / "instructions.md").read_text(encoding="utf-8")
        parts = re.split(r"^## (.+)$", text, flags=re.M)
        sections = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}
        instruction = CONFIG["routing"]["kinds"][kind]["instruction"]
        for name in ("How to work", "Output", "The marks", "What you do not do"):
            assert "%s\n%s" % (name.upper(), sections[name]) in instruction, (kind, name)


def test_a_proposal_marks_the_button_the_kind_offers_and_no_decision_changes_the_company():
    allowed = {k: v["decisions"] for k, v in CONFIG["routing"]["kinds"].items()}
    by_id = {d["id"]: d for d in CONFIG["decisions"]}
    for kind, agent in HELD.items():
        for proposal in w.KINDS[agent]["cases"].values():
            marked = [d for d in allowed[kind] if proposal in by_id[d].get("proposalPrefix", [])]
            assert len(marked) == (0 if proposal.endswith("the rules do not cover it") else 1), (kind, proposal)
    assert "change operation" in CONFIG["$comment"] and all(set(v) <= set(by_id) for v in allowed.values())
    order = [d["id"] for d in CONFIG["decisions"]]
    for kind, ids in allowed.items():
        assert ids == sorted(ids, key=order.index), "%s: the buttons follow the desk's whole list" % kind


def test_the_marks_are_coloured_by_meaning_and_each_chip_names_records_only():
    tones = CONFIG["draft"]["markTones"]
    assert {m for m, t in tones.items() if t == "err"} == {"not met", "passed", "overdue"}
    assert set(CONFIG["draft"]["quietMarks"]) == {m for m, t in tones.items() if t == "plain"}
    assert tones["control point"] == "info" and tones["disagree"] == "person" and tones["rules silent"] == "warn"
    for case in HELD_CASES:
        chip = case["controlPoint"] or case["settleFirst"]
        for word in ("fraud", "motive", "on purpose", "dishonest", "fault"):
            assert word not in chip.lower(), case["title"]
        held = case["reference"] not in NOT_HELD
        proposal = w.KINDS[AGENT[case["kind"]]]["cases"].get(case["reference"], "")
        assert bool(case["controlPoint"]) == (held and proposal.endswith("a control point first")), case["title"]
        assert ("Records disagree" in case["settleFirst"]) == proposal.endswith("the records disagree"), case["title"]
        assert ("Rules silent" in case["settleFirst"]) == proposal.endswith("the rules do not cover it"), case["title"]


def test_the_after_call_note_kind_is_still_on_the_desk_and_waits_for_its_rebuild():
    """The rebuilt Call Summary is tested in test_workflow_steps_call_summary.py. Its kind stays on the desk, of the earlier
    form, until the desk is rebuilt; the desk's README says so."""
    waiting = [c for c in CASES if c["kind"] in WAITING]
    assert waiting and all(c["reference"].startswith("CALL-") for c in waiting)
    assert "waits for the desk to be rebuilt" in (DESK / "README.md").read_text(encoding="utf-8")
