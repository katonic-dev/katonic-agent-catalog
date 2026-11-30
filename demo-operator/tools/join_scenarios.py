"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed.

Each system's section is kept in its own file so that a system can be changed without touching the others.
Run from the demo-operator folder:  python tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
ORDER = ["inventory", "assurance", "performance", "change", "customer", "fraud", "catalogue", "care", "billing", "orders", "field",
         "business"]
ORDER += ["wholesale", "compliance"]
# A system built in parts keeps one file for each part. The first starts with the system's title line.
PART_FILES = {"inventory": ["inventory", "inventory-network", "inventory-field", "inventory-serviceability"],
              "assurance": ["assurance", "assurance-security", "assurance-tests", "assurance-contracts"],
              "performance": ["performance", "performance-equipment"],
              "customer": ["customer", "customer-contacts", "customer-leaving"],
              "fraud": ["fraud-patterns", "fraud-swaps", "fraud-scams"],
              "compliance": ["compliance-regulatory", "compliance-privacy", "compliance-policies"]}

HEAD = """# Scenarios: the cases and their right answers

Larkstone Telecom is invented, and so is every person, business, site, piece of equipment, ticket and record below.

This page lists every case the invented operator holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the operator date **2026-11-28** (`OPERATOR_TODAY=2026-11-28`). The operator has a pinned date and no clock. A time in the data is a day counted from the operator date and a time of day. Every count of minutes, hours, days and working days on this page is a figure the service returns. No agent works one out.

The design these cases come from is in [telecom/spec](../telecom/spec/00-operator-and-rules.md). Where this page and the design differ, this page is right.

Sections: {links}.
"""


def joined() -> str:
    sections, links = [], []
    for system in ORDER:
        text = "\n\n".join((PARTS / f"{name}.md").read_text(encoding="utf-8").strip()
                           for name in PART_FILES.get(system, [system]))
        title = text.splitlines()[0]
        if not title.startswith("## ") or f"(system: {system})" not in title:
            raise ValueError(f"scenarios/{system}.md must start with a line of the form '## <Title> (system: {system})'")
        anchor = "".join(c for c in title[3:].lower().replace(" ", "-") if c.isalnum() or c == "-")
        links.append(f"[{system}](#{anchor})")
        sections.append(text)
    return HEAD.format(links=", ".join(links)) + "\n" + "\n\n".join(sections) + "\n"


if __name__ == "__main__":
    OUT.write_text(joined(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(joined().splitlines())} lines")
    sys.exit(0)
