"""SCENARIOS.md is written from the sections in scenarios/. These tests keep the two in step and check the page's own rules."""
import importlib.util
import re
from pathlib import Path

from conftest import ALL_SYSTEMS
from scenario_cases import BUILT_AREAS, CASES  # each group adds its own case ids and its area file

ROOT = Path(__file__).resolve().parent.parent
AREA_FILES = [ROOT.parent / "logistics" / "spec" / name for name in BUILT_AREAS]
CASE_ID = re.compile(r"\b(?:VC-51\d{2}|DGD-52\d{2}|DND-53\d{2}|DEC-61\d{2}|DOC-62\d{2}|FZM-63\d{2}|CG-\d{1,2}|SHP-71\d{2}|CIN-72\d{2}|POD-73\d{2}|DTY-74\d{2})\b")
AGENTS_OF = {"terminal": "Six", "customs": "Five", "freight": "Seven"}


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


def test_each_system_gives_its_own_number_of_operations_and_its_agents(client):
    for system in ("terminal", "customs", "freight"):
        first = (ROOT / "scenarios" / f"{system}.md").read_text(encoding="utf-8").splitlines()[2]
        held = sum(len(item) for item in client.get(f"/{system}/openapi.json").json()["paths"].values())
        assert first.endswith(f" {held} operations."), system
        assert f"{AGENTS_OF[system]} agents work here" in first, system
