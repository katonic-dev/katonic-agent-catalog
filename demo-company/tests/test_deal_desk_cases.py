"""The deal desk's settings folder (../sales/desks/deal/), held to this company and to the four workflow forms.

The desk's demo cases are the cases of the area file by their ids, and its stand-in replies are written by each
workflow's step.py from what this company returns for 2026-11-30. These tests keep the three files in step: every case
is one the company holds or the id it does not hold, every full reply is the workflow's own reply with only its Saved line
changed to say it comes from the stand-in, every chip names the mark the company gives, and every instruction repeats its
agent's sections word for word. A change to an agent's instructions or to the company that the desk does not follow
fails here.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
from pathlib import Path

import pytest

import deal_desk_workflow as w

DESK = Path(__file__).resolve().parents[2] / "sales" / "desks" / "deal"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the deal desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))
AGENT_OF = {"Opportunity record": "record-check", "Quote": "quote-check", "Deal approval": "deal-approval-pack", "Order form": "order-form-check"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's sales system. "


def reply_for(title: str) -> str:
    keys = [k for k in REPLIES["replies"] if k.lower() in title.lower()]
    assert keys, title
    return REPLIES["replies"][keys[0]]


def test_the_cases_are_the_area_files_cases_in_the_order_of_the_desk():
    queue = list(reversed(CASES))
    want = [(kind, case) for kind, agent in AGENT_OF.items() for case in list(w.KINDS[agent]["cases"]) + [w.KINDS[agent]["not_held"]]]
    assert [(c["kind"], c["reference"]) for c in queue] == want
    for c in queue:
        assert c["title"].startswith(c["reference"] + ":") and (w.KINDS[AGENT_OF[c["kind"]]]["ask"] % c["reference"]) in c["text"]
        assert "_" not in c["text"] and "—" not in c["text"]
    assert len({c["title"] for c in CASES}) == len(CASES), "the two OPP-1599 cases are held apart by their titles"


def test_every_title_finds_its_own_reply_first():
    for c in CASES:
        keys = [k for k in REPLIES["replies"] if k.lower() in c["title"].lower()]
        assert len(keys) == 1, (c["title"], keys)


@pytest.mark.parametrize("kind", list(AGENT_OF))
def test_every_full_reply_is_the_workflows_own_and_every_chip_names_the_companys_mark(client, kind):
    agent = AGENT_OF[kind]
    s, k = w.step(agent), w.KINDS[agent]
    for case in k["cases"]:
        got = w.read(client, k["get"] % case)
        saved = w.post(client, k["save"] % case, s.save_body(got, case))
        mine = s.render_reply(got, saved).splitlines()
        desk = reply_for(next(c["title"] for c in CASES if c["reference"] == case and c["kind"] == kind)).splitlines()
        assert len(mine) == len(desk)
        for a, b in zip(mine, desk):
            assert a == b or (a.startswith("Saved: version 1 ") and b.startswith(STAND_IN)), (case, a, b)
        marks = {m["standing"] for m in got["added_by_the_company"]["rule_measures"]}
        c = next(c for c in CASES if c["reference"] == case and c["kind"] == kind)
        assert bool(c["controlPoint"]) is ("control point" in marks), case
        assert c["settleFirst"].startswith("Records disagree") is ("disagree" in marks and "control point" not in marks), case
        assert c["settleFirst"].startswith("Rules silent") is ("rules silent" in marks and not marks & {"control point", "disagree"}), case
    held = next(c for c in CASES if c["reference"] == k["not_held"] and c["kind"] == kind)
    assert client.get(w.P + k["get"] % k["not_held"], headers=w.H).status_code == 404
    assert reply_for(held["title"]).startswith("The sales system holds no ") and k["not_held"] in reply_for(held["title"])


@pytest.mark.parametrize("kind", list(AGENT_OF))
def test_each_instruction_repeats_its_agents_sections_word_for_word(kind):
    text = (w.AGENTS / AGENT_OF[kind] / "instructions.md").read_text(encoding="utf-8")
    parts = {c.partition("\n")[0].strip(): c.partition("\n")[2].strip("\n") for c in text.split("\n## ")[1:]}
    route = CONFIG["routing"]["kinds"][kind]
    for name, body in parts.items():
        if name in ("How to work", "Output", "The marks", "What you do not do", "Writing the approval pack") or name.startswith("Reading the"):
            assert name.upper() + "\n" + body in route["instruction"], (kind, name)
    assert route["agentEnv"].endswith("_AGENT_ID") and set(route["decisions"]) <= {d["id"] for d in CONFIG["decisions"]}


def test_each_proposal_marks_one_button_of_its_kind_and_the_rules_silent_none():
    buttons = {p: d["id"] for d in CONFIG["decisions"] for p in d.get("proposalPrefix") or []}
    for kind, agent in AGENT_OF.items():
        for case, proposal in w.KINDS[agent]["cases"].items():
            if proposal.endswith("the rules do not cover it"):
                assert proposal not in buttons
            else:
                assert buttons[proposal] in CONFIG["routing"]["kinds"][kind]["decisions"], (kind, proposal)


def test_the_desk_calls_no_change_and_no_mark_that_is_not_a_failure_is_red():
    tones = CONFIG["draft"]["markTones"]
    assert {m for m, t in tones.items() if t == "err"} == {"not met"}
    assert tones["approval needed"] == "warn" and tones["control point"] == "info" and tones["disagree"] == "person"
    for d in CONFIG["decisions"]:
        assert "record_deal_approval" not in d["id"]
    assert "record_deal_approval included" in CONFIG["$comment"]
