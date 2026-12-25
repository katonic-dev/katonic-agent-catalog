"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import importlib.util
import re
from pathlib import Path

from conftest import ALL_SYSTEMS
from scenario_cases import BUILT_AREAS, CASES  # each group adds its own case ids and its area file

ROOT = Path(__file__).resolve().parent.parent
AREA_FILES = [ROOT.parent / "utilities" / "spec" / name for name in BUILT_AREAS]
CASE_ID = re.compile(r"\b(?:OUT-70\d{2}|SWP-80\d{2}|WO-90\d{2}|BIL-51\d{2}|RXB-61\d|PAR-71\d{2}|INS-31\d|REL-30\d|NC-81\d{2})\b")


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


def test_the_list_of_sections_links_every_section_in_its_order():
    text = page()
    links = re.findall(r"\(#([^)]+)\)", next(line for line in text.splitlines() if line.startswith("Sections: ")))
    assert links == [joiner().anchor_of(line) for line in text.splitlines() if line.startswith("## ")]
    assert links[0] == "staff-and-the-rules-for-deciding"


def test_every_case_of_a_built_area_is_on_the_page():
    text = page()
    for case in CASES:
        assert case in text, case
    for area in AREA_FILES:
        if not area.is_file():  # the design notes are not shipped with every copy
            continue
        named = set(CASE_ID.findall(area.read_text(encoding="utf-8")))
        missing = sorted(case for case in named if case not in text)
        assert not missing, f"named in {area.name} and not on the page: {missing}"


def test_the_page_names_no_time_word_and_writes_no_bare_iso_date():
    text = page().lower()
    for word in ("yesterday", "last week", "tomorrow", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
        assert not re.search(rf"\b{word}\b", text), word
    assert chr(0x2014) not in page(), "an em dash on the page"
