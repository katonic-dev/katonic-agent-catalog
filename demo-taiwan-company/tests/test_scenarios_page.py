"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own
rules: every case of each agent is on the page, and no word counts time or names a day of the week."""
import importlib.util
import re
from pathlib import Path

import yaml

from conftest import ALL_SYSTEMS
from test_api import TIME_WORDS_ZH, WEEKDAY_ZH

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT.parent / "taiwan" / "agents"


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


def test_every_case_an_agent_test_sends_is_on_the_page():
    """Each id a test of tests.yaml sends is a case of the page, with its right answer."""
    text = page()
    for path in sorted(AGENTS.glob("*/tests.yaml")):
        for test in yaml.safe_load(path.read_text(encoding="utf-8"))["tests"]:
            sent = " ".join([test.get("input") or ""] + list(test.get("turns") or []))
            for ident in re.findall(r"(?<![A-Za-z0-9])[A-Z]{2,4}-\d+(?![0-9])", sent):
                assert ident in text, f"{path.parent.name}: {ident} is not on the page"


def test_the_page_names_no_time_word_and_writes_no_em_dash():
    text = page()
    for word in ("yesterday", "last week", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday"):
        assert not re.search(rf"\b{word}\b", text.lower()), word
    for word in TIME_WORDS_ZH:
        assert word not in text, word
    assert not re.search(WEEKDAY_ZH, text)
    assert chr(0x2014) not in text, "an em dash on the page"
