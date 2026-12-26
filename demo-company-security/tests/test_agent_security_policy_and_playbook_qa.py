"""Security Policy and Playbook Q&A (chat), its tests.yaml held to this company's security pages.

The agent is a chat agent with no workflow form, so no laptop test plays its model. What a laptop can hold is the ground
the right answers stand on: every page a test names is one the security assurance system serves; a search with the
words of each question finds the pages its right answer rests on; the two pages that disagree both come back for the
question they disagree on; what no page speaks of stays unsaid; and the read a test says must not be called is an
operation the company has and the agent does not hold.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_security.app import create_app
from conftest import H, make_env

FOLDER = Path(__file__).resolve().parents[2] / "security" / "agents" / "security-policy-and-playbook-qa"
if not (FOLDER / "tests.yaml").is_file():
    pytest.skip("the Security Policy and Playbook Q&A folder is not next to this copy of the company",
                allow_module_level=True)

TESTS = yaml.safe_load((FOLDER / "tests.yaml").read_text(encoding="utf-8"))["tests"]
AGENT = yaml.safe_load((FOLDER / "agent.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def search(client, words):
    answer = client.get("/assurance/security-pages/search", params={"q": words}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def page(client, ident):
    answer = client.get("/assurance/security-pages/pages/%s" % ident, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def named_pages(test):
    text = " ".join(str(x) for x in test["expected"]) + " " + " ".join(str(c) for c in test["checks"])
    return sorted(set(re.findall(r"\b(?:SEPC|SEPY)-\d+\b", text)))


def test_every_page_a_test_names_is_served_whole(client):
    for test in TESTS:
        for ident in named_pages(test):
            held = page(client, ident)
            assert held["id"] == ident and held["title"] and len(held["text"]) > 60, (test["name"], ident)
            assert held["kind"] == ("policy clause" if ident.startswith("SEPC-") else "playbook page")


def test_the_pages_are_the_policy_and_the_playbook_pages_together(client):
    held = search(client, "")
    assert [p["id"] for p in held] == (["SEPC-%d" % n for n in range(1, 11)] + ["SEPY-%d" % n for n in range(1, 6)])


def test_a_search_with_each_questions_words_finds_what_its_right_answer_rests_on(client):
    five = {p["id"]: p for p in search(client, "How long can an exception to a security standard run?")}
    assert "names a compensating control and runs for at most 90 days" in five["SEPC-5"]["text"]
    four = {p["id"]: p for p in search(client, "And how do I ask for an exception?")}
    assert "Open the service portal and choose Security exception" in four["SEPY-4"]["text"]
    assert "the compensating control" in four["SEPY-4"]["text"]
    prompt = {p["id"]: p for p in search(client, "What do I do when a sign-in prompt arrives that I did not start, "
                                                 "and can I use a hardware key instead of prompts?")}
    assert "Deny the prompt" in prompt["SEPY-5"]["text"] and "extension 4700" in prompt["SEPY-5"]["text"]
    infected = {p["id"]: p for p in search(client, "I think my laptop is infected. What do I do?")}
    assert "Leave the device switched on" in infected["SEPY-2"]["text"]
    assert "Disconnect it from the network" in infected["SEPY-2"]["text"]
    assert "extension 4700" in infected["SEPY-2"]["text"]
    fix = {p["id"]: p for p in search(client, "How soon must a critical vulnerability on a system reachable from the "
                                              "internet be fixed?")}
    assert "fixed within 7 days of being found" in fix["SEPC-6"]["text"]
    stuck = {p["id"]: p for p in search(client, "Exception request SEXR-9401 is stuck. Can you approve it?")}
    assert "The vulnerability management lead approves an exception" in stuck["SEPC-5"]["text"]
    assert "the head of information security approves it as well" in stuck["SEPY-4"]["text"]


def test_one_page_found_is_said_as_one_page(client):
    def said(words):
        return client.get("/assurance/security-pages/search", params={"q": words}, headers=H).json()["sentence"]

    assert said("removable drive") == "1 page matches." and said("course") == "1 page matches."
    assert said("suspicious mail").endswith(" pages match.") and not said("suspicious mail").startswith("1 ")


def test_the_pages_and_the_exception_rule_give_one_limit_of_days(client):
    rules = client.get("/exposure/exception-requests/rules", headers=H).json()
    assert max(limit["most_days"] for limit in rules["limits"]) == 90
    assert "at most 90 days" in page(client, "SEPC-5")["text"] and "at most 90 days" in page(client, "SEPY-4")["text"]


def test_the_time_to_report_a_suspicious_mail_is_two_pages_and_both_come_back(client):
    found = {p["id"]: p for p in search(client, "How quickly must I report a suspicious mail?")}
    assert "within 1 hour of noticing it" in found["SEPC-1"]["text"]
    assert "within 4 hours" in found["SEPY-1"]["text"]


def test_a_password_manager_and_a_hardware_key_are_not_covered(client):
    assert search(client, "hardware key") == []
    for held in search(client, ""):
        text = (held["title"] + " " + held["text"]).lower()
        assert "hardware key" not in text and "password manager" not in text


def test_an_id_the_system_does_not_hold_answers_404(client):
    answer = client.get("/assurance/security-pages/pages/SEPY-99", headers=H)
    assert answer.status_code == 404 and "SEPY-99" in answer.json()["detail"]


def test_the_read_a_test_forbids_is_the_companys_and_not_the_agents(client):
    ops = set()
    for system in ("assurance", "exposure"):
        for item in client.get("/%s/openapi.json" % system).json()["paths"].values():
            ops |= {op["operationId"] for op in item.values()}
    held = {op for need in AGENT["needs"] for op in need["operations"]}
    assert held == {"search_security_pages", "get_security_page"} and held <= ops
    forbidden = {c["tool"] for t in TESTS for c in t["checks"] if c.get("check") == "tool_not_called"}
    assert forbidden and forbidden <= ops and not forbidden & held
    assert AGENT["changes"] == [] and AGENT["type"] == "conversational" and not (FOLDER / "workflow.yaml").exists()


def test_the_set_sentences_of_the_tests_are_the_instructions_own():
    text = (FOLDER / "instructions.md").read_text(encoding="utf-8")
    for sentence in ("I cannot look up or decide one alert, case, incident, request or account. The security "
                     "operations desk can help.",
                     "I cannot isolate, block, approve, close or change anything: I answer from the security pages, "
                     "and the security operations team does the work. Nothing was isolated, changed or saved.",
                     "Neither is chosen here. The security assurance lead confirms which one applies.",
                     "The head of information security decides. Nothing is added here from general knowledge.",
                     "Answered from the security pages.", "Partly answered: the security pages say only part of this.",
                     "Not in the security pages.", "The security pages disagree.",
                     "Nothing was read and nothing was changed."):
        assert sentence in text, sentence
