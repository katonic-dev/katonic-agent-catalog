"""The site manuals in ../telecom/library/site-manuals, and the diagnosis procedure and the fault history in
../telecom/library/service-assurance, are written from the operator's data and must say the same thing."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_site_manual_documents as docs  # noqa: E402

if not docs.OUT.is_dir() or not docs.OUT_ASSURANCE.is_dir():
    pytest.skip("the site manual library is not next to this copy of the operator", allow_module_level=True)

IDS = sorted(docs.FILES)


def test_there_is_one_document_for_every_site_manual():
    assert IDS == ["SM-11", "SM-12", "SM-13"]
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"
    on_disk = sorted(p.name for p in docs.OUT_ASSURANCE.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.ASSURANCE_FILES.values())


@pytest.mark.parametrize("manual_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(manual_id):
    path = docs.OUT / f"{docs.FILES[manual_id]}.md"
    assert path.read_text(encoding="utf-8") == docs.markdown(docs.MANUALS[manual_id]), "run tools/make_site_manual_documents.py again"


def test_the_procedure_and_the_fault_history_are_what_the_data_gives():
    assert (docs.OUT_ASSURANCE / "diagnosis-procedure.md").read_text(encoding="utf-8") == docs.procedure_markdown()
    assert (docs.OUT_ASSURANCE / "fault-history.md").read_text(encoding="utf-8") == docs.fault_markdown()
    text = docs.procedure_markdown()
    assert all(f"**DG-{n} " in text for n in range(1, 8))
    assert all(f"**FLT-{n:02d}, " in docs.fault_markdown() for n in range(1, 14))


@pytest.mark.parametrize("manual_id", IDS)
def test_every_page_is_in_the_file_with_its_number_and_its_date(manual_id):
    text = (docs.OUT / f"{docs.FILES[manual_id]}.md").read_text(encoding="utf-8")
    assert text.splitlines()[0].startswith(f"# {manual_id} ") and "simulated" in text.splitlines()[0]
    for p in docs.MANUALS[manual_id]["pages"]:
        assert docs.page_line(p) in text


def test_the_pages_that_disagree_and_the_one_that_answers_are_in_the_documents():
    sm11 = (docs.OUT / f"{docs.FILES['SM-11']}.md").read_text(encoding="utf-8")
    assert "45 newton metres" in sm11 and "(Revised 12 Mar 2025.)" in sm11
    assert "55 newton metres" in sm11 and "(Revised 9 Sep 2026.)" in sm11
    assert " ice " not in sm11.lower()
    sm13 = (docs.OUT / f"{docs.FILES['SM-13']}.md").read_text(encoding="utf-8")
    assert "on the left wall inside the power room door, labelled DC-1" in sm13


def test_a_pdf_stands_beside_each_markdown_file():
    for folder in (docs.OUT, docs.OUT_ASSURANCE):
        for md in folder.glob("*.md"):
            if md.name == "README.md":
                continue
            pdf = md.with_suffix(".pdf")
            assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-", pdf.name


def test_each_folder_has_a_readme_that_says_the_documents_are_simulated():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert "simulated" in readme.splitlines()[0] and all(f"{name}.md" in readme for name in docs.FILES.values())
    readme = (docs.OUT_ASSURANCE / "README.md").read_text(encoding="utf-8")
    assert "simulated" in readme.splitlines()[0] and all(f"{name}.md" in readme for name in docs.ASSURANCE_FILES.values())
