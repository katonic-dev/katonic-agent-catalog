"""The catalogue's documents in ../telecom/library/catalogue are written from the operator's data and must say the same thing."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_catalogue_documents as docs  # noqa: E402
from operator_demo.seed_catalogue import build_catalogue  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the catalogue library is not next to this copy of the operator", allow_module_level=True)

IDS = sorted(docs.DOCUMENTS)
WANTED = {"PUBLISHED-TERMS": ["ca_terms"], "PLANS-AND-ADD-ONS": ["ca_plans", "ca_add_ons"], "ROAMING": ["ca_zones"]}


def text_of(doc_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[doc_id]}.md").read_text(encoding="utf-8")


def test_there_are_three_documents_and_no_other_file():
    assert IDS == ["PLANS-AND-ADD-ONS", "PUBLISHED-TERMS", "ROAMING"]
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("doc_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(doc_id):
    text = text_of(doc_id)
    assert text == docs.markdown(docs.DOCUMENTS[doc_id]), "run tools/make_catalogue_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_clause_plan_add_on_and_zone_is_in_a_document_word_for_word():
    data = build_catalogue(docs.OPERATOR_DATE)
    assert [len(data[name]) for name in ("ca_terms", "ca_plans", "ca_add_ons", "ca_zones")] == [12, 8, 5, 4]
    for doc_id, sets in WANTED.items():
        text = text_of(doc_id)
        for record_set in sets:
            for record in data[record_set].values():
                assert f"**{record['id']} " in text and record["text"] in text, record["id"]


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    plans, terms = text_of("PLANS-AND-ADD-ONS"), text_of("PUBLISHED-TERMS")
    assert "**PLN-07 Mobile Classic.** A postpaid mobile plan. Withdrawn on 1 Mar 2026 and not on sale." in plans
    assert "**PLN-06 Home Fibre 1000.** A home fibre plan. On sale. USD 62.00 a month. 1,000 megabits a second. Minimum term: 12 months." in plans
    assert "24 months for home fibre" in terms
    for text in (plans, terms, text_of("ROAMING")):
        for word in ("pause", "paused", "second sim", "tablet", "share", "brask"):
            assert word not in text.lower(), word


def test_the_texts_do_not_move_with_the_operator_date_but_for_the_date_a_plan_was_withdrawn():
    first, other = build_catalogue(date(2026, 11, 28)), build_catalogue(date(2027, 8, 17))
    for record_set in ("ca_terms", "ca_add_ons", "ca_zones", "ca_devices", "ca_offers"):
        assert first[record_set] == other[record_set], record_set
    for pid, plan in first["ca_plans"].items():
        assert (plan == other["ca_plans"][pid]) is (pid != "PLN-07"), pid
    assert "1 Dec 2026" in other["ca_plans"]["PLN-07"]["text"]


@pytest.mark.parametrize("doc_id", IDS)
def test_a_pdf_stands_beside_each_markdown_file(doc_id):
    pdf = docs.OUT / f"{docs.FILES[doc_id]}.pdf"
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
