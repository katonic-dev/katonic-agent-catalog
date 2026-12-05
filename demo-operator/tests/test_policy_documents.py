"""The staff policies in ../telecom/library/policies are written from the operator's data and must say the same thing."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_policy_documents as docs  # noqa: E402
from operator_demo.seed import build_all  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the policy library is not next to this copy of the operator", allow_module_level=True)

IDS = sorted(docs.FILES)


def test_there_is_one_document_for_every_policy_and_no_other_file():
    assert IDS == ["POL-11", "POL-12", "POL-13", "POL-14", "POL-15"]
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("doc_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(doc_id):
    path = docs.OUT / f"{docs.FILES[doc_id]}.md"
    assert path.read_text(encoding="utf-8") == docs.markdown(docs.DOCUMENTS[doc_id]), "run tools/make_policy_documents.py again"


@pytest.mark.parametrize("doc_id", IDS)
def test_every_section_the_system_serves_is_in_the_file_with_its_number(doc_id):
    held = build_all(date(2026, 11, 28))["cp_policies"][doc_id]
    text = (docs.OUT / f"{docs.FILES[doc_id]}.md").read_text(encoding="utf-8")
    assert text.splitlines()[0].startswith(f"# {doc_id} ") and "simulated" in text.splitlines()[0]
    for s in held["sections"]:
        assert f"**{s['number']} {s['heading']}.** {s['text']}" in text


def test_the_policies_do_not_move_with_the_operator_date():
    assert build_all(date(2026, 11, 28))["cp_policies"] == build_all(date(2027, 8, 17))["cp_policies"]


@pytest.mark.parametrize("doc_id", IDS)
def test_a_pdf_stands_beside_each_markdown_file(doc_id):
    pdf = docs.OUT / f"{docs.FILES[doc_id]}.pdf"
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
