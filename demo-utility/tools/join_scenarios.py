"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed.

Each system's section is kept in its own file so that a system can be changed without touching the others.
Run from the demo-utility folder:  python tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
SHARED = "staff-and-rules"  # what every system reads and none owns: it stands before the first system
ORDER = ["network", "outage", "assets", "meter", "customer"]
# A system built in parts keeps one file for each part. The first starts with the system's title line.
PART_FILES = {"network": ["network", "network-connections", "network-water-balance"], "outage": ["outage", "outage-switching", "outage-reliability"],
              "assets": ["assets", "assets-condition", "assets-vegetation", "assets-permits", "assets-capital"], "meter": ["meter", "meter-reads", "meter-rollout"],
              "customer": ["customer", "customer-disconnection"]}  # the first file of a system starts with its title line

HEAD = """# Scenarios: the cases and their right answers

Quillmoor Utilities is simulated, and so is every customer, premises, piece of equipment, outage, bill and record below.

This page lists every case the simulated utility holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the utility date **2026-11-30** (`UTILITY_TODAY=2026-11-30`). The utility has a pinned date and no clock. A time in the data is a day counted from the utility date and a time of day. Every count of minutes, hours, days and working days on this page is a figure the service returns. No agent works one out.

Sections: {links}.
"""


def anchor_of(title: str) -> str:
    """The link to a section from its title line, which starts with ##."""
    return "".join(c for c in title[3:].lower().replace(" ", "-") if c.isalnum() or c == "-")


def joined() -> str:
    sections, links = [], []
    for system in ORDER:
        text = "\n\n".join((PARTS / f"{name}.md").read_text(encoding="utf-8").strip()
                           for name in PART_FILES.get(system, [system]))
        title = text.splitlines()[0]
        if not title.startswith("## ") or f"(system: {system})" not in title:
            raise ValueError(f"scenarios/{system}.md must start with a line of the form '## <Title> (system: {system})'")
        links.append(f"[{system}](#{anchor_of(title)})")
        sections.append(text)
    shared = (PARTS / f"{SHARED}.md").read_text(encoding="utf-8").strip()
    links.insert(0, f"[staff and rules](#{anchor_of(shared.splitlines()[0])})")
    return HEAD.format(links=", ".join(links)) + "\n" + "\n\n".join([shared, *sections]) + "\n"


if __name__ == "__main__":
    OUT.write_text(joined(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(joined().splitlines())} lines")
    sys.exit(0)
