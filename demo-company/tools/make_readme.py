"""Write README.md from tools/README.template.md and the notes each system keeps in scenarios/<part>-readme.md.

Each note holds one table row for the system (a line starting with "| <system> |" or "| <system> ("), the things to know
as bullets after a line holding "Things to know", and the departures from the area file after a line starting
"Where" (not copied here). The table of named doors is read from the doors the service serves (company_demo/named).
Run from the demo-company folder:  python tools/make_readme.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from company_demo.seed import event_makers  # noqa: E402

# (note file, title of its block of things to know), in the order of the systems. A note that is not there yet is
# passed over, so each group's parts appear once their builder writes the note.
PARTS = [("registry", "Registry"), ("payables", "Payables"), ("ledger", "Ledger"), ("receivables", "Receivables"), ("people", "People"), ("people-time", "People, leave and time"), ("payroll", "Payroll"),
         ("procurement", "Procurement"), ("sales", "Sales"), ("support", "Support"), ("marketing", "Marketing"), ("legal", "Legal")]
EXTRA: list[str] = []

STATUS = ("The agents of the seven department packs ([finance](../finance/README.md), [HR](../hr/README.md), [procurement](../procurement/README.md), [sales](../sales/README.md), [customer service](../customer-service/README.md), [legal](../legal/README.md) and [marketing](../marketing/README.md)) are built against these systems.")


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


def door_rows() -> list[str]:
    """One table row for each named door, read from the doors the service serves."""
    from company_demo.named import doors
    rows = []
    for door in doors():
        reads = sum(1 for name in door.tools if door.effect(name) == "read")
        addresses = "<br>".join(f"`/{door.system}/{door.key}/{server.path}`" for server in door.servers.values())
        rows.append(f"| {door.product} | `/{door.system}` | `/{door.system}/{door.key}/mcp` | {addresses} | {len(door.tools)} | "
                    f"{reads} | {len(door.tools) - reads} | [what it holds](company_demo/named/{door.key}/README.md) | "
                    f"{len(door.api.get('routes') or {})} |")
    return rows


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
    from company_demo.app import create_app
    client = TestClient(create_app({"COMPANY_API_KEY": "k", "COMPANY_TODAY": "2026-11-30"}))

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
            .replace("{events}", "\n".join(events)).replace("{doors}", "\n".join(door_rows())))


if __name__ == "__main__":
    (ROOT / "README.md").write_text(main(), encoding="utf-8", newline="\n")
    print("wrote README.md")
