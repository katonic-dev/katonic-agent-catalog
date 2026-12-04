"""Legal Policy Q&A (legal group 3, chat), its tests.yaml held to this company's legal policy.

The agent is a chat agent with no workflow form, so no laptop test plays its model. What a laptop can hold is the ground
the right answers stand on: every section a test names is one the legal system serves, written in full; a search with
the words of each question finds the sections its right answer rests on (and, for the retainer, nothing that answers);
the two sections that disagree come first together; and the reads a test says must not be called are operations the
company has and the agent does not hold.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

FOLDER = Path(__file__).resolve().parents[2] / "legal" / "agents" / "legal-policy-qa"
if not (FOLDER / "tests.yaml").is_file():
    pytest.skip("the Legal Policy Q&A folder is not next to this copy of the company", allow_module_level=True)

TESTS = yaml.safe_load((FOLDER / "tests.yaml").read_text(encoding="utf-8"))["tests"]
AGENT = yaml.safe_load((FOLDER / "agent.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def search(client, words):
    answer = client.get("/legal/policy", params={"q": words}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def named_sections(test):
    text = " ".join(str(x) for x in test["expected"]) + " " + " ".join(str(c) for c in test["checks"])
    return sorted(set(re.findall(r"\bLGP-\d+\b", text)))


def test_every_section_a_test_names_is_served_in_full(client):
    for test in TESTS:
        for sid in named_sections(test):
            section = client.get("/legal/policy/%s" % sid, headers=H).json()
            if sid in ("LGP-1",):
                continue  # named only under does_not_say, as a section a set sentence must not give
            assert section["written_in_full"] is True, (test["name"], sid)


def test_a_search_with_each_questions_words_finds_what_its_right_answer_rests_on(client):
    found = {s["id"] for s in search(client, "Who handles my request to review a USD 300,000 a year customer contract?")}
    assert "LGP-6" in found
    six = client.get("/legal/policy/LGP-6", headers=H).json()["text"]
    assert "up to and including USD 250,000.00 a year, commercial counsel (EMP-3441)" in six
    assert "above USD 250,000.00, and a regulatory question, the general counsel (EMP-3440)" in six
    data = {s["id"]: s for s in search(client, "How long do we have to answer an employee who asks for a copy of their personal data?")}
    assert "30 calendar days after the day received" in data["LGP-27"]["text"]
    assert "No record is gathered before identity is verified" in data["LGP-27"]["text"]
    assert "LGP-27" in [s["id"] for s in search(client, "personal data request")][:2]
    invoice = {s["id"] for s in search(client, "approve outside counsel invoice")}
    assert {"LGP-2", "LGP-25"} <= invoice
    two = client.get("/legal/policy/LGP-2", headers=H).json()["text"]
    assert "The responsible lawyer of a matter approves a law firm's invoice for payment" in two
    assert "Commercial counsel decides an NDA" in two


def test_who_may_sign_an_nda_is_two_sections_and_they_come_first_together(client):
    first = [s["id"] for s in search(client, "sign NDA")][:2]
    assert sorted(first) == ["LGP-10", "LGP-9"]
    assert "Only a lawyer of the legal team may sign an NDA" in client.get("/legal/policy/LGP-9", headers=H).json()["text"]
    assert "the managing director of the entity it binds" in client.get("/legal/policy/LGP-10", headers=H).json()["text"]


def test_a_retainer_is_not_covered(client):
    assert search(client, "retainer") == []
    assert not [s for s in search(client, "pay law firm retainer before work") if "retainer" in s["text"].lower()]


def test_the_reads_a_test_forbids_are_the_companys_and_not_the_agents(client):
    ops = set()
    for system in ("legal",):
        for item in client.get("/%s/openapi.json" % system).json()["paths"].values():
            ops |= {op["operationId"] for op in item.values()}
    held = {op for need in AGENT["needs"] for op in need.get("operations", [])}
    assert held == {"search_legal_policy", "get_legal_policy_section"}
    forbidden = {c["tool"] for t in TESTS for c in t["checks"] if c.get("check") == "tool_not_called"}
    assert forbidden and forbidden <= ops and not forbidden & held
    assert AGENT["changes"] == [] and AGENT["type"] == "conversational" and not (FOLDER / "workflow.yaml").exists()


def test_the_set_sentences_of_the_tests_are_the_instructions_own():
    text = (FOLDER / "instructions.md").read_text(encoding="utf-8")
    for sentence in ("I cannot decide one request, contract, matter or invoice. The person the policy names decides.",
                     "I answer from the legal policy only.", "Neither is chosen here. The general counsel confirms which one applies.",
                     "The general counsel decides. Nothing is added here from general knowledge.",
                     "Nothing was approved, changed or saved.", "Answered from the legal policy.",
                     "Two sections of the legal policy disagree.", "The legal policy does not cover this."):
        assert sentence in text, sentence
