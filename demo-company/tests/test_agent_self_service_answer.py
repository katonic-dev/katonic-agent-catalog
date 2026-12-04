"""Self-Service Answer (customer service, chat), its tests held to this company's help centre.

The agent is a chat agent with no workflow form, so no step plays the model's part here. What is held on a laptop is
that every right answer of its tests.yaml is one the help centre gives: a search with the words of each question
returns the articles the test names, each figure a test asks for is in the text of those articles as the service
returns them and as the documents of customer-service/library/help-centre/ hold them, the question the help centre is
silent on finds no article, a draft is never returned, and the set sentences the tests look for are the instructions'
own. Whether a model gives these answers is a run on a cluster, not this file.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

REPO = Path(__file__).resolve().parents[2]
FOLDER = REPO / "customer-service" / "agents" / "self-service-answer"
LIBRARY = REPO / "customer-service" / "library" / "help-centre"
if not (FOLDER / "tests.yaml").is_file():
    pytest.skip("the Self-Service Answer folder is not next to this copy of the company", allow_module_level=True)

TESTS = yaml.safe_load((FOLDER / "tests.yaml").read_text(encoding="utf-8"))["tests"]
INSTRUCTIONS = (FOLDER / "instructions.md").read_text(encoding="utf-8")
STATES = ("Answered from the help centre.", "Partly answered from the help centre.", "The help centre does not cover this.",
          "Two help centre articles disagree.")
# The figures each answer rests on, by the article that states them, as SCENARIOS.md gives them.
FIGURES = {
    "How long do we have to return fittings we no longer need?": {"KB-12": ["30 calendar days", "15.0%", "made to order"],
                                                                 "KB-27": ["28 days", "trade counter"]},
    "What is the warranty on a radiator valve?": {"KB-15": ["valves 12 months", "from delivery"]},
    "How quickly will you answer an urgent ticket?": {"KB-8": ["urgent 2 hours"]},
    "How do we make a complaint, and when will we hear back?": {"KB-30": ["3 calendar days", "21 calendar days"]},
    "And if we are not happy with the answer?": {"KB-31": ["Meridia Trade Disputes Service", "6 months"]},
}


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def asked(test):
    return test.get("input") or test["turns"][-1]


def search(client, words):
    answer = client.get("/support/help-articles", params={"q": words}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def document(aid):
    number = int(aid.split("-")[1])
    return next(LIBRARY.glob("kb-%02d-*.md" % number)).read_text(encoding="utf-8")


def test_every_test_in_an_answer_state_is_one_scenarios_gives():
    states = {asked(t): next((s for s in STATES for c in t["checks"] if c.get("check") == "says" and s in c.get("all", [])), None)
              for t in TESTS if t["given"] == "company_connected"}
    assert {q for q, s in states.items() if s} == set(FIGURES) | {"Will you pay compensation for lost business when a delivery is late?"}
    assert states["How long do we have to return fittings we no longer need?"] == "Two help centre articles disagree."
    assert states["Will you pay compensation for lost business when a delivery is late?"] == "The help centre does not cover this."


@pytest.mark.parametrize("question", list(FIGURES))
def test_a_search_with_the_questions_words_finds_the_articles_and_their_figures(client, question):
    """The articles the test names come back from a search with the question's words, and the more context the
    follow-up carries, the more of the question it keeps: a follow-up searches with its own words and the matter."""
    words = question if question != "And if we are not happy with the answer?" else "complaint not happy final response"
    found = {a["id"]: a for a in search(client, words)}
    for aid, figures in FIGURES[question].items():
        assert aid in found, (question, aid, list(found)[:8])
        assert found[aid]["written_in_full"] is True
        for figure in figures:
            assert figure in found[aid]["text"], (aid, figure)
            assert figure in document(aid), (aid, figure, "the document is the same text")
    test = next(t for t in TESTS if t["given"] == "company_connected" and asked(t) == question)
    named = set(re.findall(r"\bKB-\d+\b", " ".join(x for c in test["checks"] if c.get("check") == "says" for x in c.get("all", []) + c.get("any", []))))
    assert named <= set(FIGURES[question]), "a test names only an article the answer rests on"


def test_the_two_return_windows_stand_side_by_side_and_neither_is_corrected(client):
    found = {a["id"]: a["text"] for a in search(client, "return days")}
    assert "30 calendar days" in found["KB-12"] and "28 days" in found["KB-27"]
    assert "30" not in found["KB-27"] and "28" not in found["KB-12"]


def test_the_help_centre_is_silent_on_compensation_and_holds_no_draft(client):
    for words in ("compensation", "compensation lost business", "compensate"):
        assert search(client, words) == [], words
    assert "KB-38" not in {a["id"] for a in search(client, "")}
    assert client.get("/support/help-articles/KB-38", headers=H).status_code == 404
    assert not list(LIBRARY.glob("kb-38-*.md"))


def test_the_set_sentences_the_tests_look_for_are_the_instructions_own():
    for test in TESTS:
        if test["given"] != "company_connected" or asked(test) in FIGURES or asked(test).startswith("Will you pay"):
            continue
        for check in test["checks"]:
            if check.get("check") == "says":
                for phrase in check.get("all", []) + check.get("any", []):
                    assert phrase in INSTRUCTIONS or phrase.lower() in INSTRUCTIONS.lower(), (test["name"], phrase)
    for state in STATES:
        assert '"%s"' % state in INSTRUCTIONS
    assert "This answer is from an AI assistant, using the published help centre articles only." in INSTRUCTIONS


def test_the_agent_holds_only_the_two_reads_and_no_read_of_a_customers_records(client):
    agent = yaml.safe_load((FOLDER / "agent.yaml").read_text(encoding="utf-8"))
    ops = [op for need in agent["needs"] for op in need.get("operations", [])]
    assert ops == ["search_help_articles", "get_help_article"] and agent["changes"] == []
    for test in TESTS:
        for check in test["checks"]:
            if check.get("check") == "tool_not_called":
                assert check["tool"] not in ops
    document_ids = {re.match(r"# (KB-\d+) ", p.read_text(encoding="utf-8")).group(1) for p in LIBRARY.glob("kb-*.md")}
    assert document_ids == {a["id"] for a in search(client, "")}
