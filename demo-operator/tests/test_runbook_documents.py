"""The runbooks and manuals in ../telecom/library/runbooks are written from the operator's data and must say the same thing."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_runbook_documents as docs  # noqa: E402
from operator_demo.seed_performance import library  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the runbook library is not next to this copy of the operator", allow_module_level=True)

IDS = sorted(docs.FILES)


def test_there_is_one_document_for_every_runbook_and_every_manual():
    assert IDS == sorted(library()) == ["MAN-21", "MAN-22", "MAN-23", "RB-11", "RB-12", "RB-13", "RB-14", "RB-15", "RB-16"]
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("doc_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(doc_id):
    path = docs.OUT / f"{docs.FILES[doc_id]}.md"
    assert path.read_text(encoding="utf-8") == docs.markdown(library()[doc_id]), "run tools/make_runbook_documents.py again"


@pytest.mark.parametrize("doc_id", IDS)
def test_the_first_line_says_the_document_is_simulated(doc_id):
    first = (docs.OUT / f"{docs.FILES[doc_id]}.md").read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith(f"# {doc_id} ") and "simulated" in first


@pytest.mark.parametrize("doc_id", IDS)
def test_every_section_is_in_the_file_with_its_number(doc_id):
    text = (docs.OUT / f"{docs.FILES[doc_id]}.md").read_text(encoding="utf-8")
    for s in library()[doc_id]["sections"]:
        assert f"**{s['number']} {s['heading']}.** {s['text']}" in text
        assert (f"{s['text']} {docs.INTERRUPTS}" in text) is s["interrupts_service"]


@pytest.mark.parametrize("doc_id", IDS)
def test_a_pdf_stands_beside_each_markdown_file(doc_id):
    pdf = docs.OUT / f"{docs.FILES[doc_id]}.pdf"
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"


def test_the_folder_has_a_readme_that_says_the_documents_are_simulated():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert "simulated" in readme.splitlines()[0] and all(f"{name}.md" in readme for name in docs.FILES.values())
