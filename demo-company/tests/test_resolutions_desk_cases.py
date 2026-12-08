"""The resolutions desk's settings folder (../customer-service/desks/resolutions/), held to this company and to the four
workflow forms.

The desk's demo cases are the cases of the area file by their ids, and its stand-in replies are written by each
workflow's step.py from what this company returns for 2026-11-30, with the model's part of the two forms that write
played by the right answers of resolutions_desk_workflow.py. These tests keep the three files in step: every case is one
the company holds or the id it does not hold, every full reply is the workflow's own reply with only its Saved line
changed to say it comes from the stand-in, every chip names the mark the company gives, and every instruction repeats
its agent's sections word for word. A change to an agent's instructions or to the company that the desk does not follow
fails here.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
from pathlib import Path

import pytest

import resolutions_desk_workflow as w

DESK = Path(__file__).resolve().parents[2] / "customer-service" / "desks" / "resolutions"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the resolutions desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))
AGENT_OF = {"Reply": "reply-drafting", "Escalation": "escalation-preparation", "Complaint": "complaint-response-drafting",
            "Refund request": "refund-eligibility-check"}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's support system. "
SECTIONS = ("How to work", "Writing the reply", "Writing the final response", "Output", "The marks", "What you do not do")


def reference_of(case: str) -> str:
    return "30 Nov 2026" if case == "today" else case


def case_of(kind: str, case: str) -> dict:
    return next(c for c in CASES if c["reference"] == reference_of(case) and c["kind"] == kind)


def reply_for(title: str) -> str:
    keys = [k for k in REPLIES["replies"] if k.lower() in title.lower()]
    assert keys, title
    return REPLIES["replies"][keys[0]]


def test_the_cases_are_the_area_files_cases_in_the_order_of_the_desk():
    queue = list(reversed(CASES))
    want = [(kind, reference_of(case)) for kind, agent in AGENT_OF.items()
            for case in list(w.KINDS[agent]["cases"]) + [w.KINDS[agent]["not_held"]]]
    assert [(c["kind"], c["reference"]) for c in queue] == want
    for c in queue:
        agent = AGENT_OF[c["kind"]]
        case = "today" if c["reference"] == "30 Nov 2026" else c["reference"]
        assert c["title"].startswith(c["reference"] + ":") and w.ask_of(agent, case) in c["text"]
        assert "_" not in c["text"] and chr(0x2014) not in c["text"]
    assert len({c["title"] for c in CASES}) == len(CASES), "the two TKT-4199 cases are held apart by their titles"


def test_every_title_finds_its_own_reply_first():
    for c in CASES:
        keys = [k for k in REPLIES["replies"] if k.lower() in c["title"].lower()]
        assert len(keys) == 1, (c["title"], keys)


@pytest.mark.parametrize("kind", list(AGENT_OF))
def test_every_full_reply_is_the_workflows_own_and_every_chip_names_the_companys_mark(client, kind):
    agent = AGENT_OF[kind]
    k = w.KINDS[agent]
    for case in k["cases"]:
        got, body, saved, reply = w.run_case(client, agent, case)
        mine = reply.splitlines()
        c = case_of(kind, case)
        desk = reply_for(c["title"]).splitlines()
        assert len(mine) == len(desk)
        for a, b in zip(mine, desk):
            assert a == b or (a.startswith("Saved: version 1 ") and b.startswith(STAND_IN)), (case, a, b)
        marks = {m["standing"] for m in got["added_by_the_company"]["rule_measures"]}
        assert bool(c["controlPoint"]) is ("control point" in marks), case
        assert c["settleFirst"].startswith("Records disagree") is ("disagree" in marks), case
        assert c["settleFirst"].startswith("Rules silent") is ("rules silent" in marks and "disagree" not in marks), case
    held = next(c for c in CASES if c["reference"] == k["not_held"] and c["kind"] == kind)
    assert client.get(w.P + k["get"] % k["not_held"], headers=w.H).status_code == 404
    assert reply_for(held["title"]).startswith("The support system holds no ") and k["not_held"] in reply_for(held["title"])


# Complaint Response Drafting is model-led: its instructions.md is the complaint reader's, which answers with JSON for the
# workflow's code, not with a reply for a person. The desk's Complaint instruction still holds the chat form's sections and
# is not held to the reader's; the desk's full replies above are the workflow's own all the same.
@pytest.mark.parametrize("kind", [k for k in AGENT_OF if k != "Complaint"])
def test_each_instruction_repeats_its_agents_sections_word_for_word(kind):
    text = (w.AGENTS / AGENT_OF[kind] / "instructions.md").read_text(encoding="utf-8")
    parts = {c.partition("\n")[0].strip(): c.partition("\n")[2].strip("\n") for c in text.split("\n## ")[1:]}
    route = CONFIG["routing"]["kinds"][kind]
    for name, body in parts.items():
        if name in SECTIONS or name.startswith("Reading the"):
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


def test_the_marks_are_coloured_by_meaning_and_the_desk_calls_no_change():
    tones = CONFIG["draft"]["markTones"]
    assert {m for m, t in tones.items() if t == "err"} == {"not met", "passed"}
    assert {m for m, t in tones.items() if t == "plain"} == {"met", "within", "found", "current", "listed", "nothing found", "does not apply"}
    assert {"pending", "open", "escalate", "above the limit", "not current"} <= {m for m, t in tones.items() if t == "warn"}
    assert tones["control point"] == "info" and tones["disagree"] == "person" and tones["rules silent"] == "warn"
    assert set(CONFIG["draft"]["quietMarks"]) == {m for m, t in tones.items() if t == "plain"}
    for d in CONFIG["decisions"]:
        assert "send_complaint_response" not in d["id"]
    assert "send_complaint_response included" in CONFIG["$comment"]
    for kind in AGENT_OF:
        assert not set(CONFIG["routing"]["kinds"][kind]["marks"]) & set(CONFIG["draft"]["quietMarks"]), "a kind counts only the marks worth a zero"


def test_the_reply_and_the_final_response_stand_under_their_own_headings():
    headings = [s["heading"] for s in CONFIG["draft"]["sections"] if isinstance(s, dict)]
    assert headings == ["Reply", "Final response"]
    for c in CASES:
        text = reply_for(c["title"])
        if c["kind"] == "Reply" and "Summary" in text:
            assert "\nReply\n\nDear " in text
        if c["kind"] == "Complaint" and "Summary" in text:
            assert "\nFinal response\n\nFinal response to your complaint " in text
