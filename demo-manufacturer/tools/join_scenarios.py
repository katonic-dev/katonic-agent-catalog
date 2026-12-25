"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed,
and last the work that crosses the systems.

Each system's section is kept in its own file so that a system can be changed without touching the others.
A system not yet built has no file; the page then carries a short placeholder section for it.
Run from the demo-manufacturer folder:  python tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
ORDER = ["erp", "qms", "cmms", "mes", "ehs"]
CROSSING = "crossing"  # the last section: the chains of steps that cross the checks and the systems
# A system built in parts keeps one file for each part. The first starts with the system's title line.
PART_FILES: dict = {
    "erp": ["erp", "erp-1-readiness", "erp-2-bom-change", "erp-3-shortage", "erp-4-late", "erp-5-exceptions", "erp-6-variance",
            "erp-7-alternates", "erp-8-decisions"],
    "qms": ["qms", "qms-1-ncr", "qms-2-scar", "qms-3-warranty", "qms-4-procedures", "qms-5-gauges", "qms-6-inspection",
            "qms-7-patterns", "qms-8-approvals", "qms-9-notices", "qms-10-first-article",
            "qms-11-trends", "qms-12-declarations", "qms-13-decisions"],
    "cmms": ["cmms", "cmms-1-job-pack", "cmms-2-requests", "cmms-3-pm", "cmms-4-failures", "cmms-5-debriefs", "cmms-6-decisions"],
    "mes": ["mes", "mes-1-downtime", "mes-2-scrap", "mes-3-batch", "mes-4-shift", "mes-5-trace", "mes-6-decisions"],
    "ehs": ["ehs", "ehs-1-incident", "ehs-2-decisions"],
}

HEAD = """# Scenarios: the cases and their right answers

Tessmoor Components is simulated, and so is every plant, person, item, order, supplier, customer, asset, batch, incident and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`PLANT_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, minutes, quantities, percentages and amounts on this page is a figure the service returns. No agent works one out.

Sections: {links}.
"""


def section(system: str) -> str:
    names = PART_FILES.get(system, [system])
    if not (PARTS / f"{names[0]}.md").exists():
        return (f"## {system.upper()} (system: {system})\n\n"
                f"Not built yet. The {system} system answers with no operation until an agent that needs it is built.")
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
    text = (PARTS / f"{CROSSING}.md").read_text(encoding="utf-8").strip()
    links.append(f"[{text.splitlines()[0][3:].lower()}](#{text.splitlines()[0][3:].lower().replace(' ', '-')})")
    sections.append(text)
    return HEAD.format(links=", ".join(links)) + "\n" + "\n\n".join(sections) + "\n"


if __name__ == "__main__":
    OUT.write_text(joined(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(joined().splitlines())} lines")
    sys.exit(0)
