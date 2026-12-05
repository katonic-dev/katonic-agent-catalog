"""The tariff documents in ../utilities/library/tariffs are written from the utility's data and must say the same thing."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_tariff_documents as docs  # noqa: E402
from utility_demo.seed_customer import build_customer, tariff_sections  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the tariff library is not next to this copy of the utility", allow_module_level=True)

IDS = [f"TS-{n}" for n in range(1, 15)]


def text_of(section_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[section_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_of_the_fourteen_sections_and_no_other():
    assert [s[0] for s in docs.SECTIONS] == IDS
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("section_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(section_id):
    text = text_of(section_id)
    section = next(s for s in docs.SECTIONS if s[0] == section_id)
    assert text == docs.markdown(section), "run tools/make_tariff_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_customer_system_serves_it():
    held = build_customer(docs.UTILITY_DATE)["cu_tariff_sections"]
    assert list(held) == IDS
    for sid, record in held.items():
        text = text_of(sid)
        assert f"**{sid} {record['title']}.** {record['text']}" in text, sid


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "USD 12.00" in text_of("TS-9") and "USD 15.00" in text_of("TS-13")
    assert "16:00 to 21:00 on working days" in text_of("TS-2") and "USD 0.4150" in text_of("TS-2")
    assert "1 Oct 2026" in text_of("TS-4") and "30 Sep 2026" in text_of("TS-4")
    assert "solar panels" in text_of("TS-3")
    for sid in IDS:
        for word in ("batter", "storage", "store energy"):
            assert word not in text_of(sid).lower(), (sid, word)


def test_the_texts_do_not_move_with_the_utility_date_but_for_the_date_of_the_gas_rate_change():
    first, other = tariff_sections(date(2026, 11, 30)), tariff_sections(date(2027, 11, 30))
    for a, b in zip(first, other):
        assert (a == b) is (a[0] != "TS-4"), a[0]
    assert "1 Oct 2027" in other[3][3] and "1 Oct 2027" in tariff_sections(date(2027, 10, 1))[3][3]
    # On 17 Aug 2027, 1 Oct 2027 is still to come: the change in force is the one of the year before.
    assert "1 Oct 2026" in tariff_sections(date(2027, 8, 17))[3][3]


def test_a_pdf_of_all_fourteen_sections_stands_beside_the_markdown_files():
    pdf = docs.OUT / docs.PDF_FILE
    assert pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-"


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
