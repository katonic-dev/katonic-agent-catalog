"""The guide documents in ../healthcare/library/guide are written from the organisation's data and must say the same thing,
and the sections that copy a rule of the revenue system must copy it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_guide_documents as docs  # noqa: E402
from health_demo.seed_quality import build_quality, incident_framework  # noqa: E402
from health_demo.seed_revenue import BILLING_RULES, PAYER_RULES  # noqa: E402

from conftest import TODAY  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the guide library is not next to this copy of the organisation", allow_module_level=True)

IDS = [f"GS-{n}" for n in range(1, 41)]
RULE = {rid: text for rid, _, text in BILLING_RULES + PAYER_RULES}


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
    assert text == docs.markdown(section), "run tools/make_guide_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert chr(0x2014) not in text


def test_every_section_is_in_its_document_word_for_word_as_the_quality_system_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_quality(today)["ql_guide"]
        assert list(held) == IDS
        for sid, record in held.items():
            assert f"**{sid} {record['title']}.** {record['text']}" in text_of(sid), sid


def test_the_sections_that_copy_the_revenue_rules_copy_them_word_for_word():
    bl2_first_two = ". ".join(RULE["BL-2"].split(". ")[:2]) + "."
    for part in (RULE["BL-1"], bl2_first_two, RULE["BL-6"]):
        assert part in text_of("GS-30"), part
    assert RULE["BL-3"] in text_of("GS-31")
    pr9_first = RULE["PR-9"].split(". ")[0] + "."
    assert pr9_first in text_of("GS-33") and RULE["PR-8"] in text_of("GS-33")


def test_the_guide_carries_the_candour_clock_and_the_near_miss_of_the_framework():
    framework = {rid: text for rid, _, text in incident_framework(date.fromisoformat(TODAY))}
    assert "no later than the 10th working day after the day the incident was detected" in framework["IF-3"]
    assert "no later than the 10th working day after the day we learned of the incident" in text_of("GS-22")
    assert "It is actual when it reached the patient and a near miss when it did not." in framework["IF-1"]
    assert "A near miss, where nothing reached the patient, is reported too." in text_of("GS-21")


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "at least 48 hours before your appointment" in text_of("GS-5")
    assert "at least 24 hours before the appointment" in text_of("GS-6")
    assert "USD 2.00 for each hour or part of an hour, up to USD 12.00 a day" in text_of("GS-8")
    for sid in IDS:
        body = text_of(sid).lower()
        for word in ("badge", "concession", "anonymous", "without giving"):
            assert word not in body, (sid, word)


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for sid in IDS:
        assert f"{docs.FILES[sid]}.md" in readme
