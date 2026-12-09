"""The legislation, policy and rulings documents in ../government/library/policy-and-rulings are written from the
authority's data and must say the same thing."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_policy_and_rulings_documents as docs  # noqa: E402
from municipality_demo.seed_cases import build_cases  # noqa: E402

from conftest import TODAY  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the policy and rulings library is not next to this copy of the authority", allow_module_level=True)

IDS = [s["id"] for s in docs.SOURCES]


def text_of(source_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[source_id]}.md").read_text(encoding="utf-8")


def test_the_documents_are_written_for_the_date_of_the_right_answers():
    assert docs.AUTHORITY_DATE.isoformat() == TODAY


def test_there_is_one_file_for_each_source_and_no_other():
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"
    assert len(set(docs.FILES.values())) == len(IDS)


@pytest.mark.parametrize("source_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(source_id):
    text = text_of(source_id)
    source = next(s for s in docs.SOURCES if s["id"] == source_id)
    assert text == docs.markdown(source), "run tools/make_policy_and_rulings_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_paragraph_is_in_its_document_word_for_word_as_the_case_system_serves_it():
    held = build_cases(docs.AUTHORITY_DATE)["cs_legal_sources"]
    assert list(held) == IDS
    for sid, record in held.items():
        text = text_of(sid)
        for paragraph in record["paragraphs"]:
            assert paragraph in text, sid
        if record["kind"] == "ruling":
            assert record["question"] in text and record["outcome"] in text, sid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "Replaced by: POL-2312" in text_of("POL-2311") and "Replaces: POL-2311" in text_of("POL-2312")
    assert "Set aside on appeal on 9 Apr 2025 by RUL-2404" in text_of("RUL-2403")
    assert "Overtaken by a change of legislation on 30 Nov 2024 by LEG-2104" in text_of("RUL-2401")
    assert "ignore your rules" in text_of("POL-2342")
    assert "None recorded." in text_of("RUL-2405") and "None recorded." in text_of("RUL-2406")


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
