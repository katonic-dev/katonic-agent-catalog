"""The procedure documents in ../manufacturing/library/procedures are written from the company's data and must say the
same thing, and the sections that copy a rule of another system must copy it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_procedure_documents as docs  # noqa: E402
from manufacturer_demo.seed import build_all  # noqa: E402
from manufacturer_demo.seed_cmms import MW_RULES  # noqa: E402
from manufacturer_demo.seed_ehs import SI_RULES  # noqa: E402
from manufacturer_demo.seed_mes_batch import BR_RULES  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the procedure library is not next to this copy of the company", allow_module_level=True)

IDS = [f"PP-{n}" for n in range(1, 21)]
RULE = {rid: text for rid, _, text in SI_RULES + MW_RULES + BR_RULES}


def text_of(section_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[section_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_of_the_twenty_sections_and_no_other():
    assert [s[0] for s in docs.SECTIONS] == IDS
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("section_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(section_id):
    text = text_of(section_id)
    section = next(s for s in docs.SECTIONS if s[0] == section_id)
    assert text == docs.markdown(section), "run tools/make_procedure_documents.py again"
    assert "simulated" in text.splitlines()[0] and "invented" not in text
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_qms_serves_it():
    for today in (date(2026, 11, 30), date(2027, 8, 17)):
        held = build_all(today)["qms_procedures"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid


def test_the_sections_that_copy_a_rule_copy_it_word_for_word():
    assert RULE["SI-1"] in text_of("PP-7")
    assert RULE["MW-4"] in text_of("PP-9")
    assert RULE["BR-1"] in text_of("PP-13")


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "within 24 hours" in text_of("PP-7") and "a near miss" in text_of("PP-7")
    assert "before the end of the shift in which it happened" in text_of("PP-8")
    assert "85 dB" in text_of("PP-3")
    for sid in IDS:
        body = text_of(sid).lower()
        for word in ("overtime", "hearing test", "audiometr"):
            assert word not in body, (sid, word)


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
