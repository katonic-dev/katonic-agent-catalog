"""Write SCENARIOS.md from the sections in scenarios/, one section for each system, in the order the systems are listed.

Each system's section is kept in its own file so that a system can be changed without touching the others.
A system not yet built has no file; the page then carries a short placeholder section for it.
Run from the demo-company folder:  python tools/join_scenarios.py
A test fails when SCENARIOS.md is not what this script writes.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = ROOT / "scenarios"
OUT = ROOT / "SCENARIOS.md"
ORDER = ["registry", "payables", "ledger", "receivables", "people", "payroll", "procurement", "sales", "support", "marketing", "legal"]
# A system built in parts keeps one file for each part. The first starts with the system's title line.
PART_FILES: dict = {"payables": ["payables", "payables-bank", "payables-expenses", "payables-runs", "payables-duplicates", "payables-tax"],
                    "ledger": ["ledger", "ledger-bank", "ledger-intercompany", "ledger-close", "ledger-policy", "ledger-accruals", "ledger-assets", "ledger-cash"],
                    "receivables": ["receivables", "receivables-collections", "receivables-budgets", "receivables-refunds"],
                    "people": ["people", "people-onboarding", "people-relations", "people-handbook", "people-time", "people-training", "people-permits", "people-absence", "people-promotion", "people-references", "people-benchmark"],
                    "procurement": ["procurement-sourcing", "procurement-suppliers", "procurement-contracts", "procurement-checks"],
                    "sales": ["sales-leads", "sales-deals", "sales-pipeline", "sales-accounts", "sales-proposals"],
                    "support": ["support-contacts", "support-resolutions", "support-quality", "support-service"],
                    "marketing": ["marketing-brand", "marketing-market", "marketing-content", "marketing-campaigns", "marketing-audience", "marketing-launch", "marketing-competitive",
                                  "marketing-channels", "marketing-demand", "marketing-enablement", "marketing-reach"],
                    "legal": ["legal-contracts", "legal-matters", "legal-front", "legal-governance"]}
HEAD = """# Scenarios: the cases and their right answers

Tarnwell Group is simulated, and so is every employee, candidate, vendor, customer, invoice, journal and record below.

This page lists every case the simulated organisation holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`COMPANY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, working days, tolerances, balances, days, hours, percentages and amounts on this page is a figure the service returns. No agent works one out.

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
