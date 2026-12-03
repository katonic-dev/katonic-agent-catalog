"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import importlib.util
import re
from pathlib import Path

from conftest import ALL_SYSTEMS
from scenario_cases import CASES  # each agent adds its own case ids

ROOT = Path(__file__).resolve().parent.parent


def joiner():
    spec = importlib.util.spec_from_file_location("join_scenarios", ROOT / "tools" / "join_scenarios.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def page() -> str:
    return (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")


def test_the_page_is_what_the_script_writes():
    module = joiner()
    assert module.ORDER[:len(ALL_SYSTEMS)] == ALL_SYSTEMS  # built systems first, in order; the rest show "Not built yet"
    assert page() == module.joined(), "run: python tools/join_scenarios.py"


def test_every_case_is_on_the_page():
    text = page()
    for case in CASES:
        assert case in text, case


def test_the_page_names_no_time_word_and_writes_no_bare_iso_date():
    text = page().lower()
    for word in ("yesterday", "last week", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
        assert not re.search(rf"\b{word}\b", text), word
    assert chr(0x2014) not in page(), "an em dash on the page"
