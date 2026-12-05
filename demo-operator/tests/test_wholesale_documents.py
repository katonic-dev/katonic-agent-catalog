"""The wholesale documents in ../telecom/library/wholesale are written from the operator's data and must say the same thing."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_wholesale_documents as docs  # noqa: E402
from operator_demo.seed_wholesale import build_wholesale  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the wholesale library is not next to this copy of the operator", allow_module_level=True)

IDS = list(docs.DOCUMENTS)
KNOWLEDGE = ["STD-1", "STD-2", "STD-3", "RC"]
UPLOADED = ["AGR-5301", "AGR-5302", "AGR-5303", "STM-5401"]


def text_of(doc_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[doc_id]}.md").read_text(encoding="utf-8")


def test_there_are_eight_documents_and_no_other_file():
    assert IDS == KNOWLEDGE + UPLOADED
    assert [d for d in IDS if docs.DOCUMENTS[d]["use"] == "knowledge source"] == KNOWLEDGE
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("doc_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(doc_id):
    text = text_of(doc_id)
    assert text == docs.markdown(docs.DOCUMENTS[doc_id]), "run tools/make_wholesale_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_clause_point_and_paragraph_is_in_a_document_word_for_word():
    data = build_wholesale(docs.OPERATOR_DATE)
    for sid in ("STD-1", "STD-2", "STD-3"):
        text = text_of(sid)
        for c in data["wh_standard_terms"][sid]["clauses"]:
            assert f"**{c['number']}. {c['title']}.** {c['text']}" in text, (sid, c["number"])
    for point in data["wh_checklist"].values():
        assert f"**{point['id']} {point['point']}.** {point['text']}" in text_of("RC")
    for aid in ("AGR-5301", "AGR-5302", "AGR-5303"):
        text = text_of(aid)
        a = data["wh_agreements"][aid]
        for c in a["clauses"]:
            assert f"**{c['number']}. {c['title']}.** {c['text']}" in text, (aid, c["number"])
        for s in a["schedules_on_file"]:
            for p in s["paragraphs"]:
                assert f"**{p['number']}.** {p['text']}" in text
    statement = text_of("STM-5401")
    assert data["wh_statements"]["STM-5401"]["cover_note"] in statement and "USD 10,554.00" in statement


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "New ownership" not in text_of("STD-1") and "**9. New ownership.**" in text_of("STD-2") + text_of("STD-3")
    assert "Schedule C" in text_of("AGR-5301") and "## Schedule C" not in text_of("AGR-5301")
    access = text_of("AGR-5303")
    assert "An invoice is paid within 30 days of its date." in access and "An invoice is paid within forty-five days of its date." in access
    for doc_id in IDS:
        text = text_of(doc_id).lower()
        for word in ("percent of the operator's own", "within tolerance", "over tolerance", "difference"):
            assert word not in text, (doc_id, word)


def test_the_texts_of_the_standard_terms_and_the_checklist_do_not_move_with_the_operator_date():
    first, other = build_wholesale(date(2026, 11, 28)), build_wholesale(date(2027, 8, 17))
    for record_set in ("wh_standard_terms", "wh_checklist", "wh_partners"):
        assert first[record_set] == other[record_set], record_set


@pytest.mark.parametrize("doc_id", IDS)
def test_a_pdf_stands_beside_each_markdown_file(doc_id):
    pdf = docs.OUT / f"{docs.FILES[doc_id]}.pdf"
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
