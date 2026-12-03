"""The safety procedure documents in ../energy/library/procedures are written from the company's data and must say the same
thing as the HSE system serves, and the procedure that copies a control of work rule must copy it word for word."""
import sys
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import make_procedure_documents as docs  # noqa: E402
from energy_demo.app import create_app  # noqa: E402
from energy_demo.seed_hse import build_hse  # noqa: E402
from energy_demo.seed_operations import CONTROL_OF_WORK_RULES  # noqa: E402

from conftest import H, TODAY, make_env  # noqa: E402

if not docs.OUT.is_dir():
    pytest.skip("the procedure library is not next to this copy of the company", allow_module_level=True)

IDS = [f"SP-{n}" for n in range(1, 25)]


def text_of(procedure_id: str) -> str:
    return (docs.OUT / f"{docs.FILES[procedure_id]}.md").read_text(encoding="utf-8")


def test_there_is_one_file_for_each_of_the_twenty_four_procedures_and_no_other():
    assert [p[0] for p in docs.PROCEDURES] == IDS
    on_disk = sorted(p.name for p in docs.OUT.glob("*.md") if p.name != "README.md")
    assert on_disk == sorted(f"{name}.md" for name in docs.FILES.values()), "a file is on disk that the script does not write"


@pytest.mark.parametrize("procedure_id", IDS)
def test_the_markdown_file_is_what_the_data_gives(procedure_id):
    text = text_of(procedure_id)
    procedure = next(p for p in docs.PROCEDURES if p[0] == procedure_id)
    assert text == docs.markdown(procedure), "run tools/make_procedure_documents.py again"
    assert "simulated" in text.splitlines()[0]
    assert "invented" not in text.lower()
    assert chr(0x2014) not in text


def test_every_procedure_is_in_its_document_word_for_word_as_the_hse_system_serves_it():
    for today in (date.fromisoformat(TODAY), date(2027, 8, 17)):
        held = build_hse(today)["hs_procedures"]
        assert list(held) == IDS
        for pid, record in held.items():
            assert f"**{pid} {record['title']}.** {record['text']}" in text_of(pid), pid


def test_the_gas_testing_procedure_copies_the_control_of_work_rule_word_for_word():
    cw2 = dict((r, x) for r, _, x in CONTROL_OF_WORK_RULES)["CW-2"]
    assert cw2 in text_of("SP-6")


def test_what_is_kept_on_purpose_is_in_the_documents_as_the_data_has_it():
    assert "within 15 minutes of the alarm" in text_of("SP-4")
    assert "within 10 minutes of the alarm" in text_of("SP-12")
    for pid in IDS:
        body = text_of(pid).lower()
        for word in ("phone", "mobile"):
            assert word not in body, (pid, word)


def test_the_search_matches_any_word_and_finds_both_muster_times():
    client = TestClient(create_app(make_env()))
    found = client.get("/hse/procedures", params={"q": "muster minutes"}, headers=H).json()
    ids = [p["id"] for p in found["items"]]
    assert "SP-4" in ids and "SP-12" in ids
    none = client.get("/hse/procedures", params={"q": "phone"}, headers=H).json()
    assert none["items"] == [] and "No safety procedure matches" in none["sentence"]
    assert client.get("/hse/procedures/SP-25", headers=H).status_code == 404
    assert client.get("/hse/procedures/sp-4", headers=H).json()["id"] == "SP-4"


def test_the_folder_has_a_readme_that_is_what_the_script_writes():
    readme = (docs.OUT / "README.md").read_text(encoding="utf-8")
    assert readme == docs.readme() and "simulated" in readme.splitlines()[0]
    for pid in IDS:
        assert f"{docs.FILES[pid]}.md" in readme
