"""The legal contracts desk's settings (../legal/desks/contracts), held to the workflow forms and to this company.

Each canned reply of demo-replies.json is the reply the agent's workflow step.py writes for the case against this service
at company date 2026-11-30, with its Saved line in the stand-in's words; the short replies are the two sentences for an
id not held and the system's sentence for a packet with no approved version or a contract not signed. Each case carries
its agent's test message, names only its own NDA, markup, packet or contract (the run for today names none), so the
workflow's first step finds one id in what the desk sends, and each kind's instruction repeats the sections of the
agent's instructions word for word. No decision calls a change operation of the company.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

import test_workflow_steps_legal_contracts as w

DESK = Path(__file__).resolve().parents[2] / "legal" / "desks" / "contracts"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the legal contracts desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))["replies"]
AGENT = {"NDA": "nda-review", "Markup": "contract-markup", "Signature packet": "signature-packet-check",
         "Obligations": "obligation-register"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's legal system."
QUEUE = ["NDA-9601", "NDA-9602", "NDA-9603", "NDA-9607", "NDA-9604", "NDA-9605", "NDA-9606", "NDA-9699",
         "MKP-9701", "MKP-9702", "MKP-9703", "MKP-9704", "MKP-9705", "MKP-9706", "MKP-9749",
         "SIG-9801", "SIG-9802", "SIG-9803", "SIG-9804", "SIG-9805", "SIG-9806", "SIG-9807", "SIG-9849",
         "AGR-9761", "CTR-8603", "AGR-9762", "AGR-9763", "CTR-8605", "AGR-9764", "today", "CTR-8650", "AGR-9799"]


def key_of(case):
    keys = [k for k in REPLIES if k.lower() in case["title"].lower()]
    assert len(keys) == 1, case["title"]
    return keys[0]


def message_of(case):
    return re.search(r"^THE ASK\n(.+)$", case["text"], re.M).group(1)


def test_every_case_has_one_reply_and_the_queue_is_the_one_the_design_gives():
    assert sorted(key_of(c) for c in CASES) == sorted(REPLIES)
    assert [c["reference"] for c in reversed(CASES)] == QUEUE, "the queue, written last to first"
    assert {c["kind"] for c in CASES} == set(AGENT) == set(CONFIG["routing"]["kinds"])
    assert len({c["title"] for c in CASES}) == len(CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["reference"])
def test_a_case_carries_its_agents_test_message_and_one_id_for_the_workflow(case):
    agent = AGENT[case["kind"]]
    message = message_of(case)
    sent = [t.get("input") for t in w.load(w.AGENTS / agent / "tests.yaml")["tests"] if t["given"] == "company_connected"]
    assert message in sent, message
    whole = CONFIG["routing"]["kinds"][case["kind"]]["instruction"] + "\n" + json.dumps(case, ensure_ascii=False)
    finder = getattr(w.step(agent), w.KINDS[agent]["find"])
    assert finder(whole) == finder(message) == case["reference"], "the workflow's first step finds the case's own id in what the desk sends"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["reference"])
def test_a_canned_reply_is_the_workflows_reply_with_the_stand_ins_saved_line(case):
    agent, k = AGENT[case["kind"]], w.KINDS[AGENT[case["kind"]]]
    client = TestClient(create_app(make_env()))
    ident = case["reference"]
    answer = client.get(w.P + k["get"](ident), headers=H)
    reply = REPLIES[key_of(case)]
    if answer.status_code != 200:
        assert "Proposal:" not in reply and "Saved:" not in reply and len(reply.splitlines()) == 1
        detail = answer.json()["detail"]
        assert reply == detail if answer.status_code == 409 else (ident in reply and ident in detail)
        return
    s = w.step(agent)
    read = answer.json()
    body = s.save_body(read, ident)
    saved = w.save(client, agent, ident, body)
    own = s.render_reply(read, saved).splitlines()
    got = reply.splitlines()
    assert len(got) == len(own)
    for mine, theirs in zip(own, got):
        if mine.startswith("Saved: version 1 of "):
            assert theirs.startswith(STAND_IN)
        else:
            assert theirs == mine
    assert got[-1] == "Proposal: " + k["cases"][ident]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["reference"])
def test_a_case_names_its_control_point_and_what_to_settle_as_the_reply_marks_them(case):
    """The chip a case carries comes from its fields: a control point where a row is marked control point, and records
    that disagree or rules silent where a row is so marked, in the words the chips match."""
    reply = REPLIES[key_of(case)]
    assert bool(case["controlPoint"]) is ("| control point |" in reply)
    settle = case["settleFirst"].lower()
    assert ("records disagree" in settle) is ("| disagree |" in reply)
    assert ("rules silent" in settle) is ("| rules silent |" in reply)
    labels = re.findall(r"^([^:\n]+): ", case["text"], re.M)
    plain = [x for x in labels if not re.search(r"[\d-]", x)]   # a line whose start holds a digit or a hyphen is a plain line
    assert all(len(x) <= 19 for x in plain), plain


def test_each_kinds_instruction_repeats_the_agents_sections_word_for_word():
    for kind, agent in AGENT.items():
        text = (w.AGENTS / agent / "instructions.md").read_text(encoding="utf-8")
        parts = re.split(r"^## (.+)$", text, flags=re.M)
        sections = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}
        instruction = CONFIG["routing"]["kinds"][kind]["instruction"]
        for name in ("How to work", "Output", "The marks", "What you do not do"):
            assert "%s\n%s" % (name.upper(), sections[name]) in instruction, (kind, name)
        assert CONFIG["routing"]["kinds"][kind]["agentEnv"] == agent.upper().replace("-", "_") + "_AGENT_ID"


def test_a_proposal_marks_the_button_the_kind_offers_and_no_decision_changes_the_company():
    allowed = {k: v["decisions"] for k, v in CONFIG["routing"]["kinds"].items()}
    by_id = {d["id"]: d for d in CONFIG["decisions"]}
    for kind, agent in AGENT.items():
        for proposal in w.KINDS[agent]["cases"].values():
            marked = [d for d in allowed[kind] if proposal in by_id[d].get("proposalPrefix", [])]
            silent = proposal.endswith("does not cover it") or proposal.endswith("do not cover it")
            assert len(marked) == (0 if silent else 1), (kind, proposal)
            # the engine marks the decision of the whole list whose prefix is the longest the proposal starts with
            best = max(((len(p), d["id"]) for d in CONFIG["decisions"] for p in d.get("proposalPrefix", [])
                        if proposal.startswith(p)), default=(0, None))[1]
            assert best == (None if silent else marked[0]), (kind, proposal, best)
    assert "change operation" in CONFIG["$comment"] and all(set(v) <= set(by_id) for v in allowed.values())
    statuses = set(CONFIG["statuses"])
    assert {d["outcome"] for d in CONFIG["decisions"]} <= statuses
    assert set(CONFIG["closedStatuses"]) | set(CONFIG["waitingStatuses"]) <= statuses


def test_every_mark_a_reply_holds_is_one_the_desk_knows_and_each_kind_counts_only_its_own():
    marks = CONFIG["draft"]["marks"]
    for case in CASES:
        reply = REPLIES[key_of(case)]
        for row in [x for x in reply.splitlines() if re.match(r"^\| \d+ \|", x)]:
            assert row.rstrip(" |").split(" | ")[-1] in marks, row
    for kind, rules in CONFIG["routing"]["kinds"].items():
        mine = getattr(w.step(AGENT[kind]), "MARKS")
        assert set(rules["marks"]) <= set(mine), kind
        assert set(mine) <= set(marks) and set(mine) <= set(CONFIG["draft"]["markTones"]), kind
