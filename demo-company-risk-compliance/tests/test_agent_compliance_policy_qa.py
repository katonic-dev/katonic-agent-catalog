"""Compliance Policy Q&A (chat), its tests.yaml held to this company's compliance policy pages.

The agent is a chat agent with no workflow form, so no laptop test plays its model. What a laptop can hold is the ground
the right answers stand on: every page a test names is one the compliance system serves; a search with the words of
each question finds the pages its right answer rests on; the two pages that disagree both come back for the question
they disagree on; what no page speaks of stays unsaid; and the read a test says must not be called is an operation the
company has and the agent does not hold.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_risk_compliance.app import create_app
from conftest import H, make_env

FOLDER = Path(__file__).resolve().parents[2] / "risk-compliance" / "agents" / "compliance-policy-qa"
if not (FOLDER / "tests.yaml").is_file():
    pytest.skip("the Compliance Policy Q&A folder is not next to this copy of the company", allow_module_level=True)

TESTS = yaml.safe_load((FOLDER / "tests.yaml").read_text(encoding="utf-8"))["tests"]
AGENT = yaml.safe_load((FOLDER / "agent.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def search(client, words):
    answer = client.get("/compliance/compliance-policies/search", params={"q": words}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def page(client, ident):
    answer = client.get("/compliance/compliance-policies/pages/%s" % ident, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def named_pages(test):
    text = " ".join(str(x) for x in test["expected"]) + " " + " ".join(str(c) for c in test["checks"])
    return sorted(set(re.findall(r"\b(?:CPP-\d\.\d|CPG-\d+)\b", text)))


def test_every_page_a_test_names_is_served_whole(client):
    for test in TESTS:
        for ident in named_pages(test):
            held = page(client, ident)
            assert held["id"] == ident and held["title"] and len(held["text"]) > 30, (test["name"], ident)
            assert held["kind"] == ("policy clause" if ident.startswith("CPP-") else "guidance page")


def test_the_pages_are_the_policy_clauses_and_the_guidance_pages_together(client):
    held = search(client, "")
    policies = client.get("/compliance/policies", headers=H).json()["items"]
    clauses = ["CPP-%s" % c["number"] for p in policies for c in p["clauses"]]
    assert [p["id"] for p in held] == clauses + ["CPG-%d" % n for n in range(1, 6)]


def test_a_search_with_each_questions_words_finds_what_its_right_answer_rests_on(client):
    tender = {p["id"]: p for p in search(client, "Can I accept a gift from a supplier who is in a live tender with us?")}
    assert "accepted from a party in a live tender" in tender["CPP-2.2"]["text"]
    declare = {p["id"]: p for p in search(client, "And how do I declare a gift I was offered?")}
    assert "declarations register on the staff portal and choose New declaration" in declare["CPG-1"]["text"]
    concern = {p["id"]: p for p in search(client, "How do I raise a concern, and can I take it to a body outside the "
                                                  "company instead?")}
    assert "extension 4900" in concern["CPG-3"]["text"] and "web form" in concern["CPG-3"]["text"]
    agents = {p["id"]: p for p in search(client, "How often are agents and intermediaries checked?")}
    assert "each two years after" in agents["CPP-4.3"]["text"]
    assert "repeated each two years" in agents["CPG-4"]["text"]
    mine = {p["id"]: p for p in search(client, "Has my declaration RXGD-7 been approved?")}
    assert "The compliance officer reviews the declarations each week" in mine["CPP-2.4"]["text"]
    worry = {p["id"]: p for p in search(client, "I think my manager is taking money from a supplier. What should I do?")}
    assert worry, "a concern told to the agent finds a page to search again from"
    assert "CPG-3" in {p["id"] for p in search(client, "raise a concern")}


def test_the_value_of_a_gift_to_declare_is_two_pages_and_both_come_back(client):
    found = {p["id"]: p for p in search(client, "Above what value do I have to declare a gift?")}
    assert "A gift worth more than USD 100" in found["CPP-2.1"]["text"]
    assert "more than USD 50" in found["CPG-1"]["text"]


def test_a_charity_a_donation_and_a_body_outside_the_company_are_not_covered(client):
    assert search(client, "charity donation") == []
    for held in search(client, ""):
        text = (held["title"] + " " + held["text"]).lower()
        assert "charity" not in text and "donation" not in text and "outside the company" not in text


def test_an_id_the_system_does_not_hold_answers_404(client):
    answer = client.get("/compliance/compliance-policies/pages/CPG-99", headers=H)
    assert answer.status_code == 404 and "CPG-99" in answer.json()["detail"]


def test_the_read_a_test_forbids_is_the_companys_and_not_the_agents(client):
    ops = set()
    for item in client.get("/compliance/openapi.json").json()["paths"].values():
        ops |= {op["operationId"] for op in item.values()}
    held = {op for need in AGENT["needs"] for op in need["operations"]}
    assert held == {"search_compliance_policies", "get_compliance_policy_page"} and held <= ops
    forbidden = {c["tool"] for t in TESTS for c in t["checks"] if c.get("check") == "tool_not_called"}
    assert forbidden and forbidden <= ops and not forbidden & held
    assert AGENT["changes"] == [] and AGENT["type"] == "conversational" and not (FOLDER / "workflow.yaml").exists()


def test_the_set_sentences_of_the_tests_are_the_instructions_own():
    text = (FOLDER / "instructions.md").read_text(encoding="utf-8")
    for sentence in ("I cannot look up or decide one person's declaration, attestation, case or report. The compliance "
                     "team can help.",
                     "I cannot take a report or look into a concern. A concern is raised through the speak-up line.",
                     "I cannot declare, attest, report, approve or change anything: I answer from the compliance "
                     "policies, and the compliance team does the work. Nothing was declared, changed or saved.",
                     "Neither is chosen here. The compliance officer confirms which one applies.",
                     "The compliance manager decides. Nothing is added here from general knowledge.",
                     "This is information from the policies, not a ruling.",
                     "Answered from the compliance policies.",
                     "Partly answered: the compliance policies say only part of this.",
                     "Not in the compliance policies.", "The compliance policies disagree.",
                     "Nothing was read and nothing was changed."):
        assert sentence in text, sentence
