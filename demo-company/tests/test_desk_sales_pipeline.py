"""The pipeline desk's settings (../sales/desks/pipeline), held to the workflow forms and to this company.

Each canned reply of demo-replies.json is the reply the agent's workflow step.py writes for the case against this
service at company date 2026-11-30, with its Saved line in the stand-in's words; the short replies are the two sentences
for an id not held and the system's sentence for a quarter that is not running. Each case carries its agent's test
message, names only its own owner and quarter or its own subscription, so the workflow's first step finds one id in it,
and each kind's instruction repeats the sections of the agent's instructions word for word.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

import workflow_steps_sales_pipeline as w

DESK = Path(__file__).resolve().parents[2] / "sales" / "desks" / "pipeline"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the pipeline desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))["replies"]
AGENT = {"Stalled deals": "stalled-deal-list", "Forecast": "forecast-preparation", "Renewal": "renewal-preparation"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's sales system."


def key_of(case):
    keys = [k for k in REPLIES if k.lower() in case["title"].lower()]
    assert len(keys) == 1, case["title"]
    return keys[0]


def message_of(case):
    return re.search(r"^THE ASK\n(.+)$", case["text"], re.M).group(1)


def test_every_case_has_one_reply_and_the_queue_is_the_scenarios():
    assert sorted(key_of(c) for c in CASES) == sorted(REPLIES)
    assert len(CASES) == 19 and {c["kind"] for c in CASES} == set(AGENT) == set(CONFIG["routing"]["kinds"])


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_case_carries_its_agents_test_message_and_one_id_for_the_workflow(case):
    agent = AGENT[case["kind"]]
    message = message_of(case)
    sent = [t.get("input") for t in w.load(w.AGENTS / agent / "tests.yaml")["tests"] if t["given"] == "company_connected"]
    assert message in sent, message
    whole = CONFIG["routing"]["kinds"][case["kind"]]["instruction"] + "\n" + json.dumps(case, ensure_ascii=False)
    finder = getattr(w.step(agent), w.KINDS[agent]["find"])
    assert finder(whole) == finder(message), "the workflow's first step finds the case's own id in what the desk sends"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_canned_reply_is_the_workflows_reply_with_the_stand_ins_saved_line(case):
    agent, k = AGENT[case["kind"]], w.KINDS[AGENT[case["kind"]]]
    client = TestClient(create_app(make_env()))
    ident = getattr(w.step(agent), k["find"])(message_of(case))
    answer = client.get(w.P + k["get"](ident), headers=H)
    reply = REPLIES[key_of(case)]
    if answer.status_code != 200:
        assert "Proposal:" not in reply and "Saved:" not in reply and len(reply.splitlines()) == 1
        detail = answer.json()["detail"]
        assert reply.startswith(detail) if answer.status_code == 409 else re.search(r"(EMP|SUB)-\d{4}", detail).group(0) in reply
        return
    s = w.step(agent)
    read = answer.json()
    saved = w.post(client, k["save"](s.save_body(read, ident)[k["id_field"]]), s.save_body(read, ident))
    own = s.render_reply(read, saved).splitlines()
    got = reply.splitlines()
    assert len(got) == len(own)
    for mine, theirs in zip(own, got):
        if mine.startswith("Saved: version 1 of "):
            assert theirs.startswith(STAND_IN)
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
    for agent in AGENT.values():
        kind = next(k for k, a in AGENT.items() if a == agent)
        for _, proposal in w.KINDS[agent]["cases"].values():
            marked = [d for d in allowed[kind] if proposal in by_id[d].get("proposalPrefix", [])]
            assert len(marked) == (0 if proposal.endswith("the rules do not cover it") else 1), (kind, proposal)
    assert "change operation" in CONFIG["$comment"] and all(set(v) <= set(by_id) for v in allowed.values())
