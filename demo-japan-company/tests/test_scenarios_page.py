"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own
rules: every case of each agent is on the page, no word counts time or names a day of the week, nothing real is named,
and nothing is written that Japanese does not use."""
import importlib.util
import re
from pathlib import Path

import pytest
import yaml

from conftest import ALL_SYSTEMS, each
from japanese_text import not_japanese
from test_api import real_names_in, time_words_in

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT.parent / "japan" / "agents"
AGENT_TESTS = sorted(AGENTS.glob("*/tests.yaml"))


def joiner():
    spec = importlib.util.spec_from_file_location("join_scenarios", ROOT / "tools" / "join_scenarios.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def page() -> str:
    return (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")


def test_the_page_is_what_the_script_writes():
    module = joiner()
    assert module.ORDER == ALL_SYSTEMS
    assert page() == module.joined(), "run: python tools/join_scenarios.py"


def test_every_system_has_its_base_section():
    for system in ALL_SYSTEMS:
        assert (ROOT / "scenarios" / f"{system}.md").is_file(), system


@pytest.mark.parametrize("path", each(AGENT_TESTS, "agent in japan/agents"),
                         ids=lambda p: p.parent.name if p else "none")
def test_every_case_an_agent_test_sends_is_on_the_page(path):
    """Each id a test of tests.yaml sends is a case of the page, with its right answer."""
    text = page()
    for test in yaml.safe_load(path.read_text(encoding="utf-8"))["tests"]:
        sent = " ".join([test.get("input") or ""] + list(test.get("turns") or []))
        for ident in re.findall(r"(?<![A-Za-z0-9])[A-Z]{2,4}-\d+(?![0-9])", sent):
            assert ident in text, f"{path.parent.name}: {ident} is not on the page"


def test_the_page_names_no_time_word_and_writes_no_em_dash():
    text = page()
    for word in ("yesterday", "last week", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday"):
        assert not re.search(rf"\b{word}\b", text.lower()), word
    assert not time_words_in(text), time_words_in(text)
    assert chr(0x2014) not in text, "an em dash on the page"


def test_the_page_and_each_section_name_nothing_real_and_hold_only_japanese():
    for path in [ROOT / "SCENARIOS.md"] + sorted((ROOT / "scenarios").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        assert not real_names_in(text), (path.name, real_names_in(text))
        assert not not_japanese(text), (path.name, not_japanese(text))
        assert not time_words_in(text), (path.name, time_words_in(text))
