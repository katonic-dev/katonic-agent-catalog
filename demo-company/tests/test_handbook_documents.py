"""The handbook documents in ../hr/library/handbook are written from the company's data and must say the same thing, and
the sections that restate a rule of the systems must copy it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_handbook_documents as docs  # noqa: E402
from company_demo.seed_payables_expenses import EX_RULES  # noqa: E402
from company_demo.seed_people import build_people  # noqa: E402
from company_demo.seed_people_handbook import COPIES, EX5_FIRST_WORDS, grade_column  # noqa: E402
from company_demo.seed_people_rules import PAYROLL_CALENDAR_TEXT, ROSTERS_TEXT, rule_text  # noqa: E402

from conftest import TODAY  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the handbook library is not next to this copy of the company", allow_module_level=True)

IDS = [f"HB-{n}" for n in range(1, 41)]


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
    assert text == docs.markdown(section), "run tools/make_handbook_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_people_system_serves_it():
    held = build_people(date.fromisoformat(TODAY))["pp_handbook"]
    assert list(held) == IDS
    for sid, record in held.items():
        assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid
    other = build_people(date(2027, 8, 17))["pp_handbook"]
    moved = sorted(sid for sid in IDS if other[sid]["text"] != held[sid]["text"])
    assert moved == ["HB-5"], moved  # only PB-1's example, built from the company date, moves with it


def test_the_sections_that_restate_a_rule_copy_it_word_for_word():
    rules = {**rule_text(date.fromisoformat(TODAY)), **dict(EX_RULES)}
    for sid, ids in COPIES.items():
        for rid in ids:
            assert f"{rid}: {rules[rid]}" in text_of(sid), (sid, rid)
    assert f"EX-5, its first words: {EX5_FIRST_WORDS}." in text_of("HB-14")
    assert ROSTERS_TEXT in text_of("HB-6") and PAYROLL_CALENDAR_TEXT in text_of("HB-15")
    for sid, column in (("HB-5", "probation"), ("HB-9", "leave"), ("HB-36", "car"), ("HB-37", "pension")):
        assert grade_column(column) in text_of(sid), sid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "a written decision within 20 working days of receiving the request" in text_of("HB-18")
    assert "replies in writing within 4 weeks of receiving the request" in text_of("HB-19")
    assert "minus 3.0 exactly is allowed" in text_of("HB-9")
    assert "buy" not in text_of("HB-9").lower() and "taxi" not in text_of("HB-14").lower()
    import re
    for sid in IDS:
        body = text_of(sid).lower()
        for word in ("monday", "friday", "sunday", "saturday", "over 50", "older employees"):
            assert not re.search(rf"\b{word}\b", body), (sid, word)


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
