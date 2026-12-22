"""Write README.md from tools/README.template.md and the notes each system keeps in scenarios/<part>-readme.md.

Each note holds one table row for the system (a line starting with "| <system> |" or "| <system> ("), the things to know
as bullets after a line holding "Things to know", and the departures from the area file after a line starting
"Where" (not copied here). Run from the demo-municipality folder:  python tools/make_readme.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from municipality_demo.seed import event_makers  # noqa: E402

# (note file, title of its block of things to know), in the order of the systems. A note that is not there yet is
# passed over, so each group's parts appear once their builder writes the note.
PARTS = [("registry", "Registry"), ("licensing", "Licensing: licence applications"),
         ("licensing-permits", "Licensing: building permits"), ("licensing-inspections", "Licensing: inspection reports"),
         ("licensing-renewals", "Licensing: renewals"), ("cases", "Cases: service requests"),
         ("cases-replies", "Cases: replies"), ("cases-guide", "Cases: the service guide"), ("cases-information", "Cases: information requests"),
         ("cases-rulings", "Cases: legislation, policies and rulings"),
         ("cases-inbox", "Cases: the inbox"), ("cases-post", "Cases: the post"),
         ("cases-review", "Cases: review files"), ("cases-visits", "Cases: visits"),
         ("cases-member-enquiries", "Cases: member enquiries"), ("cases-notices", "Cases: notices"),
         ("cases-contact", "Cases: the contact centre"),
         ("benefits", "Benefits"),
         ("grants", "Grants"), ("procurement", "Procurement"), ("procurement-suppliers", "Procurement: suppliers"),
         ("council", "Council: agenda items and papers"),
         ("parking", "Parking: notices and appeals"),
         ("housing", "Housing: register applications"),
         ("finance", "Finance: budget bids"),
         ("records", "Records: retention"), ("records-legacy", "Records: legacy records")]
EXTRA: list[str] = []

STATUS = ("The agents of [the government pack](../government/README.md) are built against these systems.")


def note(name: str) -> tuple[list[str], list[str]]:
    lines = (ROOT / "scenarios" / f"{name}-readme.md").read_text(encoding="utf-8").splitlines()
    rows = [line for line in lines if line.startswith("| ") and not line.startswith("| System") and "---" not in line]
    things, inside = [], False
    for line in lines:
        if "Things to know" in line:
            inside = True
            continue
        if inside and (line.startswith("Where") or line.startswith("## ")):
            break
        if inside and line.strip():
            things.append(line)
    return rows[:1], things


def main() -> str:
    parts = [(n, title) for n, title in PARTS if (ROOT / "scenarios" / f"{n}-readme.md").exists()]
    rows, blocks = [], []
    for name, title in parts:
        row, things = note(name)
        system = row[0].split("|")[1].split()[0] if row else ""
        if row and not any(r.split("|")[1].split()[0] == system for r in rows):  # one row a system; a part counts in it
            rows += [r.replace(f"| /{r.split('|')[1].strip().split()[0]} |", f"| `/{r.split('|')[1].strip().split()[0]}` |", 1) for r in row]
        blocks += (["", f"### {title}", "", *things] if blocks else [f"### {title}", "", *things])
    from fastapi.testclient import TestClient
    from municipality_demo.app import create_app
    client = TestClient(create_app({"MUNICIPALITY_API_KEY": "k", "MUNICIPALITY_TODAY": "2026-11-30"}))

    def counted(row: str) -> str:  # the last cell is the system's operation count, read from the service
        cells = row.rstrip().rstrip("|").split("|")
        system = cells[1].split()[0]
        n = sum(len(item) for item in client.get(f"/{system}/openapi.json").json()["paths"].values())
        return "|".join(cells[:-1]) + f"| {n} |"

    rows = [counted(r) for r in rows]
    events = [f"- `POST /admin/simulate/{kind}` makes one new item arrive in the {system} system and tells every subscriber: "
              f"`{{\"message\": \"...\", \"event_type\": \"{kind}\", \"item_id\": \"...\", \"system\": \"{system}\", \"demo_data\": true}}`."
              for kind, (system, _) in sorted(event_makers().items())]
    text = (ROOT / "tools" / "README.template.md").read_text(encoding="utf-8")
    return (text.replace("{status}", STATUS).replace("{rows}", "\n".join(rows)).replace("{things}", "\n".join(blocks))
            .replace("{events}", "\n".join(events)))


if __name__ == "__main__":
    (ROOT / "README.md").write_text(main(), encoding="utf-8", newline="\n")
    print("wrote README.md")
