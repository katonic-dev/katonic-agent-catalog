"""Each agent folder says what an operator's systems must give, and the page of the pack repeats the counts.

An agent's YOUR-SYSTEMS.md lists every operation the agent holds with its effect, and every read part by part with one of
the three marks. These tests hold the pages to the agent files and to the operator's own OpenAPI documents.
"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_systems_page as systems_page  # noqa: E402

FOLDERS = systems_page.folders()
IDS = [f["folder"].name for f in FOLDERS]
EFFECT = {"read": "Read", "draft": "Draft", "change": "Change"}


@pytest.fixture(scope="module")
def operations():
    return systems_page.operations_of_the_operator()


@pytest.mark.parametrize("folder", FOLDERS, ids=IDS)
def test_every_agent_has_the_page_with_its_sections_in_order(folder):
    path = folder["folder"] / systems_page.PAGE
    assert path.is_file(), f"{folder['folder'].name} has no {systems_page.PAGE}"
    text = path.read_text(encoding="utf-8")
    assert text.startswith(f"# {folder['agent']['name']}: what your systems must give\n")
    places = [text.find(h) for h in systems_page.HEADINGS]
    assert -1 not in places, [h for h, p in zip(systems_page.HEADINGS, places) if p == -1]
    assert places == sorted(places), "the sections are out of order"


@pytest.mark.parametrize("folder", FOLDERS, ids=IDS)
def test_the_page_lists_the_operations_of_the_agent_file_with_their_effect(folder, operations):
    page = systems_page.read_page(folder["folder"])
    assert set(page["listed"]) == set(folder["operations"])
    for name, effect in page["listed"].items():
        assert effect == EFFECT[operations[name]["effect"]], f"{name} is a {operations[name]['effect']}"


@pytest.mark.parametrize("folder", FOLDERS, ids=IDS)
def test_every_read_has_a_table_and_every_part_has_one_of_the_marks(folder, operations):
    page = systems_page.read_page(folder["folder"])
    reads = [o for o in folder["operations"] if operations[o]["effect"] == "read"]
    assert set(page["reads"]) == set(reads)
    if reads:
        assert page["marks"], "no part is listed"
    assert not [m for m in page["marks"] if m not in systems_page.MARKS]


@pytest.mark.parametrize("folder", FOLDERS, ids=IDS)
def test_the_page_keeps_to_the_wording_of_the_pack(folder):
    text = (folder["folder"] / systems_page.PAGE).read_text(encoding="utf-8")
    assert "—" not in text and "–" not in text
    assert not re.search(r"\b(invented|mock|dummy|fake|your machines)\b", text, flags=re.I)
    assert not re.search(r"\b(we|our|I)\b", text)


def test_the_page_of_the_pack_is_what_the_tool_writes_from_the_folders():
    assert systems_page.OUT.read_text(encoding="utf-8") == systems_page.page(), (
        "telecom/YOUR-SYSTEMS.md is not what tools/make_systems_page.py writes: run the tool"
    )
