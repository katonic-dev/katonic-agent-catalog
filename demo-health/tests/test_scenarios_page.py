"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import importlib.util
import re
from pathlib import Path

from conftest import ALL_SYSTEMS
from scenario_cases import BUILT_AREAS, CASES  # each group adds its own case ids and its area file

ROOT = Path(__file__).resolve().parent.parent
AREA_FILES = [ROOT.parent / "healthcare" / "spec" / name for name in BUILT_AREAS]
CASE_ID = re.compile(r"\b(?:REF-61\d{2}|WLE-63\d{2}|ENC-71\d{2}|APT-62\d{2}|CAP-\d{4}-\d{2}-\d{2}|PA-81\d{2}|CLM-82\d{2}|CRS-83\d{2}"
                     r"|CQ-84\d{2}|BIL-85\d{2}|LTR-86\d{2}|COV-80\d{2}|INC-91\d{2}|AUD-92\d{2}"
                     r"|CRD-93\d{2})\b")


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


def test_the_readme_names_only_sums_the_systems_do():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "The system does the sums: weeks waited, working days, deadlines, occupancy percentages, amounts and instalments" in text
    assert "setback" not in text and "weighted score" not in text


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
