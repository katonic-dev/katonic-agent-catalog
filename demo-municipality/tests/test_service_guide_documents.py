"""The service guide documents in ../government/library/service-guide are written from the authority's data and must say
the same thing."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_service_guide_documents as docs  # noqa: E402
from municipality_demo.seed_cases import build_cases  # noqa: E402

from conftest import TODAY  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the service guide library is not next to this copy of the authority", allow_module_level=True)

IDS = [f"SG-{n}" for n in range(1, 41)]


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
    assert text == docs.markdown(section), "run tools/make_service_guide_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_case_system_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_cases(today)["cs_guide_sections"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "USD 15.00 a book" in text_of("SG-7") and "USD 12.00 a book" in text_of("SG-8")
    assert "USD 95.00 a year" in text_of("SG-7")
    assert "USD 35.00 for up to 3 items" in text_of("SG-4")
    for sid in ("SG-4", "SG-12"):
        for word in ("hardship", "assistance"):
            assert word not in text_of(sid).lower(), (sid, word)
    for sid in ("SG-25", "SG-26", "SG-27"):
        assert "bulky" not in text_of(sid).lower(), sid
    assert "instalment" not in text_of("SG-13").lower()


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
