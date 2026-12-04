"""The case ids SCENARIOS.md must show: every record id an agent's tests send, read from each agent's tests.yaml in
../risk-compliance/agents. No list to edit: an agent's cases must be on the page once its tests send them."""
import re
from pathlib import Path

import yaml

AGENTS = Path(__file__).resolve().parents[2] / "risk-compliance" / "agents"
CASE_ID = re.compile(r"(?<![-A-Z])[A-Z]{2,4}-\d[0-9A-Z-]*\b")


def sent(test: dict) -> list:
    return [test.get("input") or ""] + list(test.get("turns") or [])


def case_ids() -> list:
    found = []
    for path in sorted(AGENTS.glob("*/tests.yaml")):
        for test in yaml.safe_load(path.read_text(encoding="utf-8")).get("tests") or []:
            for text in sent(test):
                for ident in CASE_ID.findall(str(text)):
                    if ident not in found:
                        found.append(ident)
    return found


CASES: list = case_ids()
