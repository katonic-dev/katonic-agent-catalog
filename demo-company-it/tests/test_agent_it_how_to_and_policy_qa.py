"""IT How-To and Policy Q&A (chat), its tests.yaml held to this company's IT help pages.

The agent is a chat agent with no workflow form, so no laptop test plays its model. What a laptop can hold is the ground
the right answers stand on: every page a test names is one the service desk system serves; a search with the words of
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

from company_it.app import create_app
from conftest import H, make_env

FOLDER = Path(__file__).resolve().parents[2] / "it" / "agents" / "it-how-to-and-policy-qa"
if not (FOLDER / "tests.yaml").is_file():
    pytest.skip("the IT How-To and Policy Q&A folder is not next to this copy of the company", allow_module_level=True)

TESTS = yaml.safe_load((FOLDER / "tests.yaml").read_text(encoding="utf-8"))["tests"]
AGENT = yaml.safe_load((FOLDER / "agent.yaml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def search(client, words):
    answer = client.get("/servicedesk/it-help/search", params={"q": words}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def page(client, ident):
    answer = client.get("/servicedesk/it-help/pages/%s" % ident, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def named_pages(test):
    text = " ".join(str(x) for x in test["expected"]) + " " + " ".join(str(c) for c in test["checks"])
    return sorted(set(re.findall(r"\b(?:ITP|HOW)-\d+\b", text)))


def test_every_page_a_test_names_is_served_whole(client):
    for test in TESTS:
        for ident in named_pages(test):
            held = page(client, ident)
            assert held["id"] == ident and held["title"] and len(held["text"]) > 60, (test["name"], ident)
            assert held["kind"] == ("policy clause" if ident.startswith("ITP-") else "how-to page")


def test_the_pages_are_the_policy_and_the_how_to_pages_together(client):
    held = search(client, "")
    clauses = client.get("/servicedesk/it-policy", headers=H).json()["items"]
    assert [p["id"] for p in held] == [c["id"] for c in clauses] + ["HOW-%d" % n for n in range(1, 9)]


def test_a_search_with_each_questions_words_finds_what_its_right_answer_rests_on(client):
    four = {p["id"]: p for p in search(client, "When is a text message allowed as a sign-in method?")}
    assert "allowed only as a stopgap, for at most 30 days" in four["ITP-4"]["text"]
    one = {p["id"]: p for p in search(client, "And how do I set up the authenticator app?")}
    assert "scan the code the page shows with the app" in one["HOW-1"]["text"]
    assert "Approve the test prompt" in one["HOW-1"]["text"] and "company portal" in one["HOW-1"]["text"]
    lost = {p["id"]: p for p in search(client, "I have lost my company laptop. What do I do?")}
    assert "extension 4100 at once, at any hour" in lost["HOW-7"]["text"]
    assert "locks the device and wipes it" in lost["HOW-7"]["text"] and "line manager the same day" in lost["HOW-7"]["text"]
    leaver = {p["id"]: p for p in search(client, "How soon must a leaver hand back a laptop?")}
    assert "returned within 5 working days of the last working day" in leaver["ITP-9"]["text"]
    access = {p["id"]: p for p in search(client, "My access request ARQ-6003 is stuck. Can you approve it?")}
    assert "The person's line manager approves it" in access["ITP-6"]["text"]
    assert "Your line manager approves the request" in access["HOW-5"]["text"]


def test_the_length_of_a_password_is_two_pages_and_both_come_back(client):
    found = {p["id"]: p for p in search(client, "How long does my password have to be?")}
    assert "A password is at least 14 characters long" in found["ITP-3"]["text"]
    assert "at least 12 characters long" in found["HOW-3"]["text"]


def test_a_personal_phone_and_a_hardware_key_are_not_covered(client):
    assert search(client, "hardware key") == []
    for held in search(client, ""):
        text = (held["title"] + " " + held["text"]).lower()
        assert "hardware key" not in text and "personal phone" not in text and "personal device" not in text
    twelve = page(client, "ITP-12")["text"]
    assert twelve.startswith("A company device is encrypted and managed")


def test_an_id_the_system_does_not_hold_answers_404(client):
    answer = client.get("/servicedesk/it-help/pages/HOW-99", headers=H)
    assert answer.status_code == 404 and "HOW-99" in answer.json()["detail"]


def test_the_read_a_test_forbids_is_the_companys_and_not_the_agents(client):
    ops = set()
    for system in ("servicedesk", "identity"):
        for item in client.get("/%s/openapi.json" % system).json()["paths"].values():
            ops |= {op["operationId"] for op in item.values()}
    held = {op for need in AGENT["needs"] for op in need.get("operations", [])}
    assert held == {"search_it_help", "get_it_help_page"} and held <= ops
    forbidden = {c["tool"] for t in TESTS for c in t["checks"] if c.get("check") == "tool_not_called"}
    assert forbidden and forbidden <= ops and not forbidden & held
    assert AGENT["changes"] == [] and AGENT["type"] == "conversational" and not (FOLDER / "workflow.yaml").exists()


def test_the_set_sentences_of_the_tests_are_the_instructions_own():
    text = (FOLDER / "instructions.md").read_text(encoding="utf-8")
    for sentence in ("I cannot look up or decide one person's ticket, request, account or device. The service desk can help.",
                     "I cannot reset, unlock, grant, install or change anything: I answer from the IT help pages, and the "
                     "service desk does the work. Nothing was reset, changed or saved.",
                     "Neither is chosen here. The IT compliance lead confirms which one applies.",
                     "The IT manager decides. Nothing is added here from general knowledge.",
                     "Answered from the IT help pages.", "Partly answered: the IT help pages say only part of this.",
                     "Not in the IT help pages.", "The IT help pages disagree.",
                     "Nothing was read and nothing was changed."):
        assert sentence in text, sentence
