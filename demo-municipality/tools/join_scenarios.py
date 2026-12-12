"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed.

Each system's section is kept in its own file so that a system can be changed without touching the others.
A system not yet built has no file; the page then carries a short placeholder section for it.
Run from the demo-municipality folder:  python tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
ORDER = ["registry", "licensing", "cases", "benefits", "grants", "procurement", "council", "parking", "housing", "finance", "records"]
# A system built in parts keeps one file for each part. The first starts with the system's title line.
PART_FILES = {"grants": ["grants", "grants-monitoring", "grants-claims"],
              "council": ["council", "council-minutes", "council-interests"],
              "licensing": ["licensing", "licensing-permits", "licensing-inspections", "licensing-renewals", "licensing-enforcement", "licensing-visits", "licensing-drawings", "licensing-due", "licensing-premises", "licensing-preapp", "licensing-setup"],
              "cases": ["cases", "cases-replies", "cases-guide", "cases-information", "cases-release", "cases-redaction", "cases-complaints", "cases-ombudsman", "cases-inbox", "cases-post", "cases-review", "cases-visits", "cases-portal", "cases-member-enquiries", "cases-notices", "cases-contact"],
              "procurement": ["procurement", "procurement-suppliers", "procurement-notices"],
              "records": ["records", "records-legacy"]}

HEAD = """# Scenarios: the cases and their right answers

Port Ilvane Municipality is simulated, and so is every resident, business, premises, application, licence, inspection and record below.

This page lists every case the simulated authority holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the authority date **2026-11-30** (`MUNICIPALITY_TODAY=2026-11-30`). The authority has a pinned date and no clock. A date in the data is a day counted from the authority date. Every count of days, working days, square metres, percentages and fees on this page is a figure the service returns. No agent works one out.

Sections: {links}.
"""


def section(system: str) -> str:
    names = PART_FILES.get(system, [system])
    if not (PARTS / f"{names[0]}.md").exists():
        return (f"## {system.capitalize()} (system: {system})\n\n"
                f"Not built yet. The {system} system answers with no operation until its group builds it.")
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
