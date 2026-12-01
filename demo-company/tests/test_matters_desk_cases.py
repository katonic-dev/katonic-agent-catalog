"""The matters desk's settings folder (../legal/desks/matters/), held to this company and to the four workflow forms.

The desk's demo cases are the cases of the area file by their ids, and its stand-in replies are written by each
workflow's step.py from what this company returns for 2026-11-30. These tests keep the three files in step: every case
is one the company holds, one it refuses with its own sentence, or the id it does not hold; every full reply is the
workflow's own reply with only its Saved line changed to say it comes from the stand-in; every set reply is the system's
own sentence; every chip names the mark the company gives; and every instruction repeats its agent's sections word for
word. A change to an agent's instructions or to the company that the desk does not follow fails here.

The module is skipped when the desk folder is not next to this copy of the company.
"""
import json
import re
from pathlib import Path

import pytest

import matters_desk_workflow as w

DESK = Path(__file__).resolve().parents[2] / "legal" / "desks" / "matters"
if not (DESK / "desk.config.json").is_file():
    pytest.skip("the matters desk is not next to this copy of the company", allow_module_level=True)

CONFIG = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
CASES = json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"]
REPLIES = json.loads((DESK / "demo-replies.json").read_text(encoding="utf-8"))
AGENT_OF = {"Dispute file": "dispute-file-summary", "Review batch": "privilege-review-check",
            "Law firm invoice": "outside-counsel-invoice-review", "Matter budget": "matter-budget-report"}
SET_REPLIES = {"Dispute file": ["MAT-4411"], "Review batch": ["PRV-4506"], "Law firm invoice": ["OCI-4611"],
               "Matter budget": ["MAT-4402, November 2026"]}
STAND_IN = "Saved: not saved. This reply comes from the stand-in, not from the company's legal system. "
NO_BUTTON = ("the rules do not cover it", "above the agreed cap")


def reply_for(title: str) -> str:
    keys = [k for k in REPLIES["replies"] if k.lower() in title.lower()]
    assert keys, title
    return REPLIES["replies"][keys[0]]


def case_of(kind: str, reference: str) -> dict:
    return next(c for c in CASES if c["reference"] == reference and c["kind"] == kind)


def test_the_cases_are_the_area_files_cases_in_the_order_of_the_desk():
    queue = list(reversed(CASES))
    want = [(kind, case) for kind, agent in AGENT_OF.items()
            for case in list(w.KINDS[agent]["cases"]) + SET_REPLIES[kind] + [w.KINDS[agent]["not_held"]]]
    assert [(c["kind"], c["reference"]) for c in queue] == want
    for c in queue:
        assert c["title"].startswith(c["reference"] + ":") and w.ask(AGENT_OF[c["kind"]], c["reference"]) in c["text"]
        assert "_" not in c["text"] and chr(0x2014) not in c["text"]
    assert len({c["title"] for c in CASES}) == len(CASES), "a dispute file and a budget of one matter are held apart by their titles"


def test_every_title_finds_its_own_reply_first():
    for c in CASES:
        keys = [k for k in REPLIES["replies"] if k.lower() in c["title"].lower()]
        assert len(keys) == 1, (c["title"], keys)


def test_no_case_shows_a_documents_contents(store):
    """A desk never shows a privileged document's contents: the company holds none to show (a document of a file or a batch
    is its id, kind, date, title, author, recipients, mark and production), and each document line of a case names the
    document's id and title and nothing the company does not hold."""
    data = store.data
    docs = {d["id"]: d for m in data["lg_matters"].values() for d in m.get("file", [])}
    docs.update({d["id"]: d for b in data["lg_review_batches"].values() for d in b["documents"]})
    held = {"id", "kind", "title", "date", "author", "privileged", "directions", "hearings", "from_other_side", "asks_reply",
            "replied_by", "header_author", "recipients", "marked_privileged", "produced"}
    assert not {k for d in docs.values() for k in d} - held, "a document field the desk does not know"
    for c in CASES:
        if c["kind"] not in ("Dispute file", "Review batch"):
            continue
        text = c["text"].split("\nTHE ASK\n")[0]
        for line in text.splitlines():
            ident = re.match(r"^((?:MAT|PRV)-\d{4}-(?:D)?\d+), ", line)
            if ident:
                assert ident.group(1) in docs and docs[ident.group(1)]["title"] in line, line


@pytest.mark.parametrize("kind", list(AGENT_OF))
def test_every_full_reply_is_the_workflows_own_and_every_chip_names_the_companys_mark(client, kind):
    agent = AGENT_OF[kind]
    s, k = w.step(agent), w.KINDS[agent]
    for case in k["cases"]:
        got = w.read(client, w.get_path(agent, case))
        saved = w.post(client, w.save_path(agent, case), w.body_of(agent, s, got, case))
        mine = s.render_reply(got, saved).splitlines()
        c = case_of(kind, case)
        desk = reply_for(c["title"]).splitlines()
        assert len(mine) == len(desk)
        for a, b in zip(mine, desk):
            assert a == b or (a.startswith("Saved: version 1 ") and b.startswith(STAND_IN)), (case, a, b)
        marks = {m["standing"] for m in got["added_by_the_company"]["rule_measures"]}
        assert bool(c["controlPoint"]) is ("control point" in marks), case
        assert c["settleFirst"].startswith("Records disagree") is ("disagree" in marks and "control point" not in marks), case
        assert c["settleFirst"].startswith("Rules silent") is ("rules silent" in marks and not marks & {"control point", "disagree"}), case
    for case in SET_REPLIES[kind]:
        answer = client.get(w.P + w.get_path(agent, case), headers=w.H)
        assert answer.status_code == 409 and reply_for(case_of(kind, case)["title"]) == answer.json()["detail"]
    held = case_of(kind, k["not_held"])
    assert client.get(w.P + w.get_path(agent, k["not_held"]), headers=w.H).status_code == 404
    assert reply_for(held["title"]) == "The legal system holds no %s with id %s. Nothing was prepared or saved." % (
        k["noun"], w.parts(k["not_held"])[0])


@pytest.mark.parametrize("kind", list(AGENT_OF))
def test_each_instruction_repeats_its_agents_sections_word_for_word(kind):
    text = (w.AGENTS / AGENT_OF[kind] / "instructions.md").read_text(encoding="utf-8")
    parts = {c.partition("\n")[0].strip(): c.partition("\n")[2].strip("\n") for c in text.split("\n## ")[1:]}
    route = CONFIG["routing"]["kinds"][kind]
    for name, body in parts.items():
        if name in ("How to work", "Output", "The marks", "What you do not do") or name.startswith("Reading the"):
            assert name.upper() + "\n" + body in route["instruction"], (kind, name)
    assert route["agentEnv"].endswith("_AGENT_ID") and set(route["decisions"]) <= {d["id"] for d in CONFIG["decisions"]}
    assert set(route["marks"]) <= set(CONFIG["draft"]["marks"])


def test_each_proposal_marks_one_button_of_its_kind_and_the_rules_silent_and_the_cap_none():
    buttons = {p: d["id"] for d in CONFIG["decisions"] for p in d.get("proposalPrefix") or []}
    for kind, agent in AGENT_OF.items():
        for case, proposal in w.KINDS[agent]["cases"].items():
            if proposal.endswith(NO_BUTTON):
                assert proposal not in buttons
            else:
                assert buttons[proposal] in CONFIG["routing"]["kinds"][kind]["decisions"], (kind, proposal)


def test_the_desk_calls_no_change_and_the_marks_are_coloured_by_meaning():
    tones = CONFIG["draft"]["markTones"]
    assert {m for m, t in tones.items() if t == "err"} == {"missed", "over", "over the cap"}
    assert tones["control point"] == "info" and tones["disagree"] == "person" and tones["rules silent"] == "warn"
    assert {m for m, t in tones.items() if t == "plain"} == set(CONFIG["draft"]["quietMarks"])
    for agent in AGENT_OF.values():
        assert set(w.step(agent).MARKS) <= set(tones), agent
    for d in CONFIG["decisions"]:
        assert "record_invoice_approval" not in d["id"]
    assert "record_invoice_approval included" in CONFIG["$comment"]
    invoice = CONFIG["routing"]["kinds"]["Law firm invoice"]["decisions"]
    assert invoice == ["approve_amount", "decline_invoice", "settle_record", "send_back"]
