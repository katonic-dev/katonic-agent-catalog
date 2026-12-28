"""Data Standards and Glossary Q&A (chat), its tests.yaml held to this company's data pages.

The agent is a chat agent with no workflow form, so no laptop test plays its model. What a laptop can hold is the ground
the right answers stand on: every page a test names is one the data catalogue serves; a search with the words of each
question finds the pages its right answer rests on; the two pages that disagree both come back for the question they
disagree on; what no page speaks of stays unsaid; and the reads a test says must not be called are operations the
company has and the agent does not hold.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from company_data_analytics.app import create_app
from conftest import H, make_env

FOLDER = Path(__file__).resolve().parents[2] / "data-analytics" / "agents" / "data-standards-and-glossary-qa"
if not (FOLDER / "tests.yaml").is_file():
    pytest.skip("the Data Standards and Glossary Q&A folder is not next to this copy of the company",
                allow_module_level=True)

TESTS = yaml.safe_load((FOLDER / "tests.yaml").read_text(encoding="utf-8"))["tests"]
AGENT = yaml.safe_load((FOLDER / "agent.yaml").read_text(encoding="utf-8"))
KIND = {"DTPL": "policy clause", "DTSD": "data standard", "DTG": "glossary term"}


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(make_env()))


def search(client, words):
    answer = client.get("/catalogue/data-pages/search", params={"q": words}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()["items"]


def page(client, ident):
    answer = client.get("/catalogue/data-pages/pages/%s" % ident, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def named_pages(test):
    text = " ".join(str(x) for x in test["expected"]) + " " + " ".join(str(c) for c in test["checks"])
    return sorted(set(re.findall(r"\b(?:DTPL|DTSD|DTG)-\d+\b", text)))


def test_a_search_says_how_many_pages_match(client):
    said = {}
    for words in {p["title"] for p in search(client, "data")} | {"grain", "steward", "retention"}:
        answer = client.get("/catalogue/data-pages/search", params={"q": words}, headers=H).json()
        said.setdefault(answer["count"], answer["summary"] if "summary" in answer else answer["sentence"])
    for count, sentence in said.items():
        assert sentence == ("1 page matches." if count == 1 else "%d pages match." % count if count else
                            "No data page matches those words.")
    assert 1 in said


def test_every_page_a_test_names_is_served_whole(client):
    for test in TESTS:
        for ident in named_pages(test):
            held = page(client, ident)
            assert held["id"] == ident and held["title"] and len(held["text"]) > 40, (test["name"], ident)
            assert held["kind"] == KIND[ident.split("-")[0]]


def test_the_pages_are_the_policy_the_standards_and_the_glossary_together(client):
    held = [p["id"] for p in search(client, "")]
    assert held == ["DTPL-%d" % n for n in range(1, 9)] + ["DTSD-%d" % n for n in range(1, 9)] + \
        ["DTG-%d" % n for n in range(1, 9)]


def test_a_search_with_each_questions_words_finds_what_its_right_answer_rests_on(client):
    term = {p["id"]: p for p in search(client, "What does net revenue mean?")}
    assert "Revenue after discounts and returns booked on the day of the order" in term["DTG-2"]["text"]
    access = {p["id"]: p for p in search(client, "Who approves access to a personal table?")}
    assert "approved by the privacy steward and by the data owner of its domain" in access["DTPL-6"]["text"]
    again = {p["id"]: p for p in search(client, "And how often is that access recertified?")}
    assert "recertified every 6 months" in again["DTPL-6"]["text"]
    names = {p["id"]: p for p in search(client, "How do I name a key column, and how long may a column name be?")}
    assert "A key column's name ends in Id" in names["DTSD-2"]["text"]
    certified = {p["id"]: p for p in search(client, "What must a table have before it is certified?")}
    assert "at least one quality check covers it" in certified["DTPL-5"]["text"]
    assert "the data governance lead has signed it off" in certified["DTPL-5"]["text"]
    request = {p["id"]: p for p in search(client, "Is my access request DTY-801 to the customer table approved yet?")}
    assert "DTPL-6" in request


def test_how_long_personal_data_stays_in_a_reporting_copy_is_two_pages_and_both_come_back(client):
    found = {p["id"]: p for p in search(client, "How long can personal data stay in a reporting copy?")}
    assert "kept for at most 180 days" in found["DTPL-4"]["text"]
    assert "kept for at most 365 days" in found["DTSD-5"]["text"]


def test_production_data_in_a_test_environment_and_a_column_names_length_are_not_covered(client):
    assert search(client, "Can I use production data in a test environment?") == []
    for held in search(client, ""):
        text = (held["title"] + " " + held["text"]).lower()
        assert "production" not in text and "test environment" not in text
        assert "characters" not in text


def test_an_id_the_catalogue_does_not_hold_answers_404(client):
    answer = client.get("/catalogue/data-pages/pages/DTSD-99", headers=H)
    assert answer.status_code == 404 and "DTSD-99" in answer.json()["detail"]


def test_the_reads_a_test_forbids_are_the_companys_and_not_the_agents(client):
    ops = set()
    for system in ("catalogue", "warehouse"):
        for item in client.get("/%s/openapi.json" % system).json()["paths"].values():
            ops |= {op["operationId"] for op in item.values()}
    held = {op for need in AGENT["needs"] for op in need["operations"]}
    assert held == {"search_data_pages", "get_data_page"} and held <= ops
    forbidden = {c["tool"] for t in TESTS for c in t["checks"] if c.get("check") == "tool_not_called"}
    assert forbidden and forbidden <= ops and not forbidden & held
    assert AGENT["changes"] == [] and AGENT["type"] == "conversational" and not (FOLDER / "workflow.yaml").exists()


def test_the_set_sentences_of_the_tests_are_the_instructions_own():
    text = (FOLDER / "instructions.md").read_text(encoding="utf-8")
    for sentence in ("I cannot look up or decide one person's request, access or data. The data governance office can "
                     "help.",
                     "I cannot query data: I answer from the data policies, the data standards and the glossary. The "
                     "analytics team can help.",
                     "I cannot certify, grant, classify or change anything: I answer from the data policies, the data "
                     "standards and the glossary, and the data governance office does the work. Nothing was certified, "
                     "changed or saved.",
                     "Neither is chosen here. The chief data officer confirms which one applies.",
                     "The data governance lead decides. Nothing is added here from general knowledge.",
                     "Answered from the data pages.", "Partly answered: the data pages say only part of this.",
                     "Not in the data pages.", "The data pages disagree.",
                     "Nothing was read and nothing was changed."):
        assert sentence in text, sentence
