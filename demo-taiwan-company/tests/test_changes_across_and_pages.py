"""The changes across the systems, and the pages that describe them: a contract from its reply to the seal register, and
the operations, the procedures and the counts of README.md and SCENARIOS.md held to what the company serves."""
import importlib.util
import re
from pathlib import Path

import pytest

from change_helpers import company_on, made, refused
from conftest import ALL_SYSTEMS, H
from test_legal_changes import ACCEPT, CLERK, GENERAL, HEAD, at, read, release, sent

ROOT = Path(__file__).resolve().parent.parent
PROCEDURES = {"legal": "contract-procedures", "finance": "expense-procedures", "office": "document-procedures"}
SEALS = "/office/contract-seals"


@pytest.fixture()
def company():
    with company_on("2026-11-30") as pair:
        yield pair


def page(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def served(client, system: str) -> list:
    """(operation id, method, effect) of every operation of a system."""
    paths = client.get(f"/{system}/openapi.json", headers=H).json()["paths"]
    return [(op["operationId"], method, op["x-effect"]) for ops in paths.values() for method, op in ops.items()]


# ------------------------------------------------------------ from the reply to the seal

@pytest.mark.parametrize("ident, lines, sender, approver, seal, other, registrar", [
    ("RNC-3101", [], CLERK, HEAD, "合約專用章", "公司大小章", "RNE-1402"),
    ("RNC-3105", [("HYR-4", ACCEPT)], HEAD, GENERAL, "公司大小章", "合約專用章", "RNE-1401")])
def test_a_contract_goes_from_the_reply_to_the_seal_register(company, ident, lines, sender, approver, seal, other, registrar):
    client, store = company
    entry = {"contract_id": ident, "seal": seal, "copies": 2, "registered_by": registrar}
    sent(client, ident, sender, *lines)
    refused(client, store, SEALS, entry, 409, f"{ident} 尚未經法務部核准用印")
    made(client, at(ident, "seal-approval"), release(approver, note="爭議與本合約無關，已核對。"))
    assert read(client, ident)["next_step"] == f"{ident} 已核准用印，待行政部登記用印。"
    refused(client, store, SEALS, {**entry, "seal": other}, 409, "WSC-5", f"應用{seal}")
    assert made(client, SEALS, entry)["registration"]["id"] == "WSS-603"
    progress = read(client, ident)
    assert progress["seal_register_entry"]["id"] == "WSS-603" and progress["next_step"] == f"{ident} 的用印已登記為 WSS-603。"
    refused(client, store, SEALS, entry, 409, "WSS-603", "以一次為限")


def test_the_legal_system_put_back_alone_leaves_the_seal_entry_and_both_put_back_take_it_away(company):
    client, _ = company
    sent(client, "RNC-3101", CLERK)
    made(client, at("RNC-3101", "seal-approval"), release(HEAD))
    made(client, SEALS, {"contract_id": "RNC-3101", "seal": "合約專用章", "copies": 1, "registered_by": "RNE-1402"})
    client.post("/admin/reset/legal", headers=H)
    progress = read(client, "RNC-3101")
    assert progress["seal_approval"] is None and progress["seal_register_entry"]["id"] == "WSS-603"
    client.post("/admin/reset/office", headers=H)
    assert read(client, "RNC-3101")["seal_register_entry"] is None


# ------------------------------------------------------------ the pages

def test_the_readme_counts_the_operations_each_system_serves(client):
    for system in ALL_SYSTEMS:
        said = next(line for line in page("README.md").splitlines() if f"| /{system} |" in line).split("|")[-2].strip()
        effects = [effect for _, _, effect in served(client, system)]
        kinds = [(effects.count("read"), "個只讀"), (effects.count("draft"), "個儲存草稿"), (effects.count("change"), "個變更")]
        whole = "，".join(f"{n} {word}" for n, word in kinds if n)
        assert said == (f"{len(effects)}，均只讀" if set(effects) == {"read"} else f"{len(effects)}：{whole}"), system


def test_the_page_names_every_draft_and_change_and_says_no_agent_holds_a_change(client):
    for system in PROCEDURES:
        text = page(f"scenarios/{system}.md") + "".join(p.read_text(encoding="utf-8") for p in
                                                        (ROOT / "scenarios").glob(f"{system}-*.md"))
        for name, _, effect in served(client, system):
            assert effect == "read" or f"`{name}`" in text, name
        assert "這些變更操作沒有交給任何 AI 代理。" in text


def test_the_page_gives_each_procedure_as_the_system_holds_it(client):
    for system, address in PROCEDURES.items():
        for p in client.get(f"/{system}/{address}", headers=H).json()["items"]:
            assert f"| {p['id']} {p['title']} | {p['says']} |" in page("SCENARIOS.md"), p["id"]


def test_the_readme_names_every_arrival_and_every_prefix_of_the_records(client, store):
    text = page("README.md")
    kinds = client.post("/admin/simulate/no-such-kind", headers=H).json()["detail"]
    for kind in re.findall(r"[a-z]+(?:-[a-z]+)+", kinds):
        assert kind == "no-such-kind" or f"/admin/simulate/{kind}`" in text, kind
    for prefix in {k.split("-")[0] for held in store.data.values() if isinstance(held, dict) for k in held} | {"FYP"}:
        assert prefix in text, prefix


def test_the_written_rule_gives_the_top_level_as_the_rule_does():
    """FYR-7: 100,000元 is the finance manager's, and only what is over it is the general manager's."""
    spec = importlib.util.spec_from_file_location("rule_documents", ROOT / "tools" / "make_expense_rule_documents.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    text = module.document(next(r for r in module.RULES if r["id"] == "FYR-7"))
    assert "| 超過新臺幣100,000元 | 總經理 |" in text and "以上" not in text
