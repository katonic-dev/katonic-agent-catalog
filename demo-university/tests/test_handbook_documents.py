"""The handbook documents in ../education/library/handbook are written from the university's data and must say the same
thing as the student support system serves, with what is kept on purpose kept."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_handbook_documents as docs  # noqa: E402
from uni_demo.seed_welfare import build_welfare  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the handbook library is not next to this copy of the university", allow_module_level=True)

IDS = [f"HB-{n}" for n in range(1, 21)]


def text_of(section_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[section_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_of_the_twenty_sections_and_no_other():
    assert [s[0] for s in docs.SECTIONS] == IDS
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("section_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(section_id):
    text = text_of(section_id)
    section = next(s for s in docs.SECTIONS if s[0] == section_id)
    assert text == docs.markdown(section), "run tools/make_handbook_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_system_serves_it(client):
    from conftest import H
    for today in (date(2026, 11, 30), date(2027, 8, 17)):
        held = build_welfare(today)["wf_handbook"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid
    served = client.get("/welfare/handbook/sections/HB-4", headers=H).json()
    assert f"**HB-4 {served['title']}.** {served['text']}" in text_of("HB-4")


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "within 10 working days of the date of the decision" in text_of("HB-9")
    assert "within 15 working days of the date your results are released" in text_of("HB-10")
    assert "permit" in text_of("HB-15")
    for sid in IDS:
        body = text_of(sid).lower()
        assert " pet" not in body and "pets" not in body, sid
    parking = next(text for sid, _, text in docs.SECTIONS if sid == "HB-15").lower()
    assert "charge" not in parking and "fee" not in parking and "free" not in parking


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
