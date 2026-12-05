"""The guide documents in ../logistics/library/guide are written from the operator's data and must say the same thing, and
the sections that repeat a charge rule of the terminal must copy it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_guide_documents as docs  # noqa: E402
from port_demo.seed_customs import build_customs  # noqa: E402
from port_demo.seed_customs_guide import COPIES  # noqa: E402
from port_demo.seed_terminal_dnd import CHARGE_RULES  # noqa: E402

from conftest import TODAY  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the guide library is not next to this copy of the operator", allow_module_level=True)

IDS = [f"CG-{n}" for n in range(1, 41)]
RULE = dict(CHARGE_RULES)


def text_of(section_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[section_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_of_the_forty_sections_and_no_other():
    assert [s[0] for s in docs.SECTIONS] == IDS
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("section_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(section_id):
    text = text_of(section_id)
    section = next(s for s in docs.SECTIONS if s[0] == section_id)
    assert text == docs.markdown(section), "run tools/make_guide_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_customs_system_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_customs(today)["cu_guide"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid


def test_the_sections_that_repeat_the_terminal_rules_copy_them_word_for_word():
    for sid, ids in COPIES.items():
        for rid in ids:
            assert f"{rid}: {RULE[rid]}" in text_of(sid), (sid, rid)
    assert "For a 40 ft container: USD 80 a day for days 1 to 5, USD 150 a day for days 6 to 10, USD 240 a day from day 11." in text_of("CG-7")
    assert "for a 40 ft container USD 50 a day for days 1 to 5 and USD 100 a day from day 6" in text_of("CG-8")


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "Storage is free for the first 10 days after the goods enter bond." in text_of("CG-15")
    assert "USD 0.60 for each pallet position for each day, from the day the goods enter bond" in text_of("CG-16")
    for sid in IDS:
        body = text_of(sid).lower()
        for word in ("visit", "surcharge"):
            assert word not in body, (sid, word)


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
