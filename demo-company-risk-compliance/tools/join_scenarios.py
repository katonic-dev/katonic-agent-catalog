"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed.

Each system's section is kept in its own file so that a system can be changed without touching the others.
A system not yet built has no file; the page then carries a short placeholder section for it.
Run from the demo-company-risk-compliance folder:  python tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
ORDER = ["compliance", "risk", "controls", "thirdparty", "audit", "privacy"]
# A system built in parts keeps one file for each part: scenarios/<system>.md first, with the system's title line, then
# scenarios/<system>-<part>.md in name order. A part is found by its file name, so adding one edits no list.

HEAD = """# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, regulator, law, obligation, policy, risk, control, test, finding, incident, third party, declaration, audit, AI system and record below.

This page lists every case the simulated company's risk and compliance systems hold, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: {links}.
"""


def section(system: str) -> str:
    names = [system] + sorted(p.stem for p in PARTS.glob(f"{system}-*.md") if not p.stem.endswith("-readme"))
    if not (PARTS / f"{names[0]}.md").exists():
        return (f"## {system.capitalize()} (system: {system})\n\n"
                f"Not built yet.")
    return "\n\n".join((PARTS / f"{name}.md").read_text(encoding="utf-8").strip() for name in names)


def joined() -> str:
    sections, links = [], []
    for system in ORDER:
        text = section(system)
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
