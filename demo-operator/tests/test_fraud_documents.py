"""The fraud desk's documents in ../telecom/library/fraud are written from the operator's data and must say the same thing."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_fraud_documents as docs  # noqa: E402
from operator_demo.seed import build_all  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the fraud library is not next to this copy of the operator", allow_module_level=True)

IDS = sorted(docs.DOCUMENTS)


def test_there_are_three_documents_and_no_other_file():
    assert IDS == ["FRAUD-PATTERNS", "IDENTITY-PROCEDURE", "SCAM-REPORTS"]
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("doc_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(doc_id):
    doc = docs.DOCUMENTS[doc_id]
    text = (docs.OUT / f"{doc['file']}.md").read_text(encoding="utf-8")
    assert text == docs.markdown(doc), "run tools/make_fraud_documents.py again"
    assert "simulated" in text.splitlines()[0]


def test_every_rule_of_the_fraud_system_is_in_a_document_word_for_word():
    data = build_all(date(2026, 11, 28))
    wanted = {"FRAUD-PATTERNS": [("fr_pat_patterns", "test")], "IDENTITY-PROCEDURE": [("fr_swp_procedure", "text")],
              "SCAM-REPORTS": [("fr_scm_categories", "text"), ("fr_scm_procedure", "text")]}
    for doc_id, sets in wanted.items():
        text = (docs.OUT / f"{docs.FILES[doc_id]}.md").read_text(encoding="utf-8")
        for record_set, key in sets:
            assert len(data[record_set]) == 7
            for rule in data[record_set].values():
                assert f"**{rule['id']} " in text and rule[key] in text, rule["id"]


def test_the_rules_do_not_move_with_the_operator_date():
    first, other = build_all(date(2026, 11, 28)), build_all(date(2027, 8, 17))
    for record_set in ("fr_pat_patterns", "fr_swp_procedure", "fr_scm_categories", "fr_scm_procedure"):
        assert first[record_set] == other[record_set], record_set


@pytest.mark.parametrize("doc_id", IDS)
def test_a_pdf_stands_beside_each_markdown_file(doc_id):
    pdf = docs.OUT / f"{docs.FILES[doc_id]}.pdf"
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
