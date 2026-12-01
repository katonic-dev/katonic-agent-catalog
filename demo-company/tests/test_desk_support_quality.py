"""The quality and knowledge desk's settings (../customer-service/desks/quality-and-knowledge), held to the workflow forms
and to this company.

Each canned reply of demo-replies.json is the reply the agent's workflow step.py writes for the case against this
service at company date 2026-11-30, with its Saved line in the stand-in's words; the short replies are the two sentences
for a conversation not held and the system's sentence for a week or a month that has not ended, with the sentence that
nothing was saved. Each case carries its agent's test message and names only its own conversation, or its own week or
month, so the workflow's first step finds one in what the desk sends, and each kind's instruction repeats the sections
of the agent's instructions word for word. No case and no reply names an adviser.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

import workflow_steps_support_quality as w

DESK = Path(__file__).resolve().parents[2] / "customer-service" / "desks" / "quality-and-knowledge"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the quality and knowledge desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))["replies"]
FORM = {"Conversation review": "conversation-review", "Weekly sample": "conversation-review-week",
        "Knowledge gaps": "knowledge-gap", "Feedback themes": "feedback-theme"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's support system."


def key_of(case):
    keys = [k for k in REPLIES if k.lower() in case["title"].lower()]
    assert len(keys) == 1, case["title"]
    return keys[0]


def message_of(case):
    return re.search(r"^THE ASK\n(.+)$", case["text"], re.M).group(1)


def test_every_case_has_one_reply_and_the_queue_is_the_scenarios():
    assert sorted(key_of(c) for c in CASES) == sorted(REPLIES)
    assert len(CASES) == 18 and {c["kind"] for c in CASES} == set(FORM) == set(CONFIG["routing"]["kinds"])
    queue = [c["reference"] for c in reversed(CASES)]
    assert queue[:8] == ["CHT-4401", "CHT-4402", "CHT-4403", "CHT-4404", "CHT-4405", "CALL-4311", "CALL-4312", "CHT-4499"]
    assert queue[8:10] == ["SMP-2026-11-23", "SMP-2026-11-30"]
    assert queue[10:] == ["KGL-2026-10", "KGL-2026-09", "KGL-2026-08", "KGL-2026-11", "FTH-2026-10", "FTH-2026-09", "FTH-2026-08", "FTH-2026-11"]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_case_carries_its_agents_test_message_and_one_case_for_the_workflow(case):
    form = FORM[case["kind"]]
    message = message_of(case)
    sent = [t.get("input") for t in w.load(w.AGENTS / w.KINDS[form]["agent"] / "tests.yaml")["tests"] if t["given"] == "company_connected"]
    assert message in sent, message
    whole = CONFIG["routing"]["kinds"][case["kind"]]["instruction"] + "\n" + json.dumps(case, ensure_ascii=False)
    finder = getattr(w.step(form), w.KINDS[form]["find"])
    assert finder(whole) == finder(message), "the workflow's first step finds the case's own conversation, week or month in what the desk sends"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["title"].split(":")[0])
def test_a_canned_reply_is_the_workflows_reply_with_the_stand_ins_saved_line(case):
    form = FORM[case["kind"]]
    k, s = w.KINDS[form], w.step(form)
    client = TestClient(create_app(make_env()))
    ident = getattr(s, k["find"])(message_of(case))
    answer = client.get(w.P + k["get"](ident), headers=H)
    reply = REPLIES[key_of(case)]
    if answer.status_code != 200:
        assert answer.status_code == 404 and ident in answer.json()["detail"]
        assert reply == "The support system holds no call or chat with the id %s. Nothing was reviewed or saved." % ident
        return
    read = answer.json()
    if read.get("set_reply"):
        assert reply == "%s %s" % (read["sentence"], s.NOTHING) == w.stops(s.save_body, read, ident)
        return
    body = s.save_body(read, ident)
    saved = w.post(client, k["save"](ident), body)
    assert saved["applied"] is True, "the service accepts the body the reply was written from"
    own = s.render_reply(read, saved).splitlines()
    got = reply.splitlines()
    assert len(got) == len(own)
    for mine, theirs in zip(own, got):
        if mine.startswith("Saved: version 1 of "):
            assert theirs == STAND_IN + " " + mine.split(" is saved as a draft. ", 1)[1]
        else:
            assert theirs == mine


def test_no_case_and_no_reply_names_an_adviser_or_a_name_removed_from_a_comment():
    app = create_app(make_env())
    names = [e["name"] for e in app.state.ctx.store.data["rg_employees"].values() if e.get("department_id") == "DEP-21"]
    assert names, "the customer service team is in the register"
    every = json.dumps(CASES, ensure_ascii=False) + json.dumps(REPLIES, ensure_ascii=False)
    assert not re.search(r"\bEMP-\d{4}\b", every)
    assert not [n for n in names if n in every]
    for gone in ("Hester Lanyon", "Agathe", "tessa.rayne", "0700 555 0142"):
        assert gone not in every


def test_each_kinds_instruction_repeats_the_agents_sections_word_for_word():
    for kind, form in FORM.items():
        text = (w.AGENTS / w.KINDS[form]["agent"] / "instructions.md").read_text(encoding="utf-8")
        parts = re.split(r"^## (.+)$", text, flags=re.M)
        sections = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts), 2)}
        instruction = CONFIG["routing"]["kinds"][kind]["instruction"]
        for name in ("How to work", "Output", "The marks", "What you do not do"):
            assert "%s\n%s" % (name.upper(), sections[name]) in instruction, (kind, name)


def test_a_proposal_marks_the_button_the_kind_offers_and_no_decision_changes_the_company():
    allowed = {k: v["decisions"] for k, v in CONFIG["routing"]["kinds"].items()}
    by_id = {d["id"]: d for d in CONFIG["decisions"]}
    for kind, form in FORM.items():
        s = w.step(form)
        order = getattr(s, "ORDER", None) or (s.WEEK_ORDER if kind == "Weekly sample" else s.ONE_ORDER)
        for proposal in [p for _, p in order] + [s.OTHERWISE]:
            marked = [d for d in allowed[kind] if proposal in by_id[d].get("proposalPrefix", [])]
            assert len(marked) == (0 if proposal.endswith("the rules do not cover it") else 1), (kind, proposal)
    assert "change operation" in CONFIG["$comment"] and all(set(v) <= set(by_id) for v in allowed.values())
    marks = set(CONFIG["draft"]["marks"])
    for kind, form in FORM.items():
        assert set(CONFIG["routing"]["kinds"][kind]["marks"]) <= set(w.step(form).MARKS) <= marks, kind
    assert not [m for m, t in CONFIG["draft"]["markTones"].items() if t == "err" and m != "not met"], "only a failure is red"
