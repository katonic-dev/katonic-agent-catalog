"""What the pack holds beside its agents: the playbook as documents, and the sample documents of each model-led agent.
Each is held to the records of this company, so neither can drift from what the systems give."""
import importlib.util
import json
from pathlib import Path

import pytest

from conftest import H

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT.parent / "taiwan" / "agents"
if not AGENTS.is_dir():
    pytest.skip("the agent folders of the taiwan pack are not next to this copy of the company", allow_module_level=True)


def maker():
    spec = importlib.util.spec_from_file_location("make_playbook_documents", ROOT / "tools" / "make_playbook_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_playbook_documents_are_what_the_script_writes():
    module = maker()
    for path, text in module.wanted().items():
        assert path.is_file() and path.read_text(encoding="utf-8") == text, f"run: python tools/make_playbook_documents.py ({path.name})"
    assert sorted(p.name for p in module.OUT.glob("*.md")) == sorted(p.name for p in module.wanted())


@pytest.mark.parametrize("sample", sorted(AGENTS.glob("contract-review/sample-data/RNC-*.txt")), ids=lambda p: p.name)
def test_a_sample_contract_holds_what_the_system_gives(client, sample):
    text = sample.read_text(encoding="utf-8")
    ident = sample.name[:8]
    read = client.get(f"/legal/contracts/{ident}/review", headers=H).json()
    worked = read["added_by_the_company"]
    assert text.splitlines()[0].startswith("模擬資料：")
    for clause in read["clauses"]:
        assert clause["text"] in text, clause["no"]
    assert read["annex"]["note"] in text and read["cover_letter"]["says"] in text
    for m in worked["topic_measures"]:
        assert m["sentence"] in text, m["topic"]
    assert worked["dispute_sentence"] in text
    assert json.dumps(read, ensure_ascii=False)  # the read itself is plain JSON
