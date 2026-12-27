"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed, and
last the section on the changes made by named staff, scenarios/decisions.md.

Each system's section is kept in its own file, scenarios/<system>.md, and each agent's cases in a file of their own,
scenarios/<system>.<number>-<agent>.md, so that an agent can be changed without touching the others.
Run from the demo-energy folder:  py tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
ORDER = ["operations", "integrity", "hydrocarbons", "hse", "retail"]
LAST = "decisions"

HEAD = """# Scenarios: the cases and their right answers

Varrowby Energy is simulated, and so is every person, permit, asset, change, well, partner, cargo, contractor, incident, fuel site and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`ENERGY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, volume, percentage and amount on this page is a figure the service returns. No agent works one out.

Sections: {links}.
"""


def anchor(title: str) -> str:
    return "".join(c for c in title.lower().replace(" ", "-") if c.isalnum() or c == "-")


def joined() -> str:
    sections, links = [], []
    for system in ORDER:
        path = PARTS / f"{system}.md"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8").strip()
        for part in sorted(PARTS.glob(f"{system}.*.md"), key=lambda p: int(p.name.split(".")[1].split("-")[0])):
            text += "\n\n" + part.read_text(encoding="utf-8").strip()
        title = text.splitlines()[0]
        if not title.startswith("## ") or f"(system: {system})" not in title:
            raise ValueError(f"scenarios/{system}.md must start with a line of the form '## <Title> (system: {system})'")
        links.append(f"[{system}](#{anchor(title[3:])})")
        sections.append(text)
    text = (PARTS / f"{LAST}.md").read_text(encoding="utf-8").strip()
    title = text.splitlines()[0].removeprefix("## ")
    links.append(f"[{title[0].lower() + title[1:]}](#{anchor(title)})")
    sections.append(text)
    return HEAD.format(links=", ".join(links)) + "\n" + "\n\n".join(sections) + "\n"


if __name__ == "__main__":
    OUT.write_text(joined(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(joined().splitlines())} lines")
    sys.exit(0)
