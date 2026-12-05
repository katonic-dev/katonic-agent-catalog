"""The policy documents in ../finance/library/policy are written from the company's data and must say the same thing, and
the sections that restate a rule of the systems must copy it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_policy_documents as docs  # noqa: E402
from company_demo.seed_ledger import build_ledger  # noqa: E402
from company_demo.seed_ledger_policy import COPIES, RULE_TEXT, matrix_row  # noqa: E402
from company_demo.seed_registry import APPROVAL_LIMITS  # noqa: E402

from conftest import TODAY  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the policy library is not next to this copy of the company", allow_module_level=True)

IDS = [f"FP-{n}" for n in range(1, 41)]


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
    assert text == docs.markdown(section), "run tools/make_policy_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_ledger_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_ledger(today)["gl_policy"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid


def test_the_sections_that_restate_a_rule_copy_it_word_for_word():
    for sid, ids in COPIES.items():
        for rid in ids:
            assert f"{rid}: {RULE_TEXT[rid]}" in text_of(sid), (sid, rid)
    for lid, *_ in APPROVAL_LIMITS:
        assert matrix_row(lid) in text_of("FP-2"), lid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "within 60 calendar days of its expense date" in text_of("FP-10")
    assert "submit expense claims within 30 days of the expense" in text_of("FP-22")
    assert "Phone and internet at home, a month: USD 40 for every grade band." in text_of("FP-12")
    for sid in IDS:
        body = text_of(sid).lower()
        for word in ("furniture", " chair", " lease ", "contract"):
            assert word not in body, (sid, word)


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
