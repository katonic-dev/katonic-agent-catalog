"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import importlib.util
import re
from pathlib import Path

from scenario_cases import CASES

ROOT = Path(__file__).resolve().parent.parent


def joiner():
    spec = importlib.util.spec_from_file_location("join_scenarios", ROOT / "tools" / "join_scenarios.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def page() -> str:
    return (ROOT / "SCENARIOS.md").read_text(encoding="utf-8")


def test_the_page_is_what_the_script_writes():
    assert page() == joiner().joined(), "run: py tools/join_scenarios.py"


def test_every_case_is_on_the_page():
    text = page()
    for case in CASES:
        assert case in text, case


def test_the_page_names_no_time_word_and_writes_no_em_dash():
    text = page().lower()
    for word in ("yesterday", "last week", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
        assert not re.search(rf"\b{word}\b", text), word
    assert chr(0x2014) not in page(), "an em dash on the page"
    assert "invented" not in text
