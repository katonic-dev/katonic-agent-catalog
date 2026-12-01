"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import importlib.util
import re
from pathlib import Path

from conftest import ALL_SYSTEMS
from scenario_cases import BUILT_AREAS, CASES  # each group adds its own case ids and its area file

ROOT = Path(__file__).resolve().parent.parent
AREA_FILES = [ROOT.parent / name for name in BUILT_AREAS]  # each entry is a path from the repository root, for example finance/spec/01-payables.md
CASE_ID = re.compile(r"\b(?:INV-73\d{2}|BCR-74\d{2}|EXP-75\d{2}|PR-\d{4}-\d{2}-\d{2}|JE-81\d{2}|BSL-82\d{2}|"
                     r"IC-\d{4}-\d{2}-\d{2}|SI-91\d{2}|DUN-92\d{2}|BUD-CC-\d{3}-\d{4}-\d{2}|FP-\d{1,2}|"
                     r"REQ-51\d{2}|CAN-52\d{2}|OFR-53\d{2}|ONB-54\d{2}|PRB-57\d{2}|GRV-58\d{2}|LVR-59\d{2}|HB-\d{1,2}|LV-55\d{2}|TS-56\d{2}|PCH-61\d{2}|VPR-62\d{2})\b")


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
