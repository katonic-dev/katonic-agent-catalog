"""Write README.md from tools/README.template.md and the notes each system keeps in scenarios/<part>-readme.md.

Each note holds one table row for the system (a line starting with "| <system> |" or "| <system> ("), the things to know
as bullets after a line holding "Things to know", and the departures from the area file after a line starting
"Where" (not copied here). Run from the demo-utility folder:  python tools/make_readme.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utility_demo.seed import event_makers  # noqa: E402

# (note file, title of its block of things to know). Each built part has a note.
PARTS = [("network", "Network"), ("outage", "Outage"), ("outage-switching", "Outage: switching plans"),
         ("assets", "Assets and work"), ("meter", "Meter data")]
EXTRA = ["customer", "customer-arrangements", "meter-reads", "assets-condition", "outage-reliability", "network-connections"]

STATUS = ("All five systems of the [design](../utilities/spec/00-utility-and-rules.md) are written for the first two groups "
          "of the [utilities pack](../utilities/README.md): network, outage, assets, meter and customer, for the five outage and "
          "field operations agents and the four customer care and billing agents. The inspection rounds, the reliability return "
          "and the connection applications come with group 3 of the [build plan](../utilities/BUILD-PLAN.md).")

NETWORK_ROW = ("| network | `/network` | Three zone substations, five 11 kV feeders and the devices on them, 15 distribution "
               "transformers with the customers behind each (1,177 in all), the named usage points with their meters and "
               "life-support registration, two water supply zones with their mains, one gas pressure area with its "
               "governors; for a device, the path to the substation, what it feeds and the customers behind it | 5 |")
NETWORK_THINGS = ["- The model is fixed and holds no date. Every other system reads it; none changes it.",
                  "- A normally open switch feeds nothing while it is open.",
                  "- Customers behind a device are the sum of the customers behind each transformer it feeds."]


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
    parts = list(PARTS) + [(n, n.replace("-", " ").capitalize()) for n in EXTRA if (ROOT / "scenarios" / f"{n}-readme.md").exists()]
    rows, blocks = [NETWORK_ROW], ["### Network", "", *NETWORK_THINGS]
    for name, title in parts:
        if name == "network":
            continue
        row, things = note(name)
        system = row[0].split("|")[1].split()[0] if row else ""
        if row and not any(r.split("|")[1].split()[0] == system for r in rows):  # one row a system; a part counts in it
            rows += [r.replace(f"| /{r.split('|')[1].strip().split()[0]} |", f"| `/{r.split('|')[1].strip().split()[0]}` |", 1) for r in row]
        blocks += ["", f"### {title}", "", *things]
    events = [f"- `POST /admin/simulate/{kind}` makes one new item arrive in the {system} system and tells every subscriber: "
              f"`{{\"message\": \"...\", \"event_type\": \"{kind}\", \"item_id\": \"...\", \"system\": \"{system}\", \"demo_data\": true}}`."
              for kind, (system, _) in sorted(event_makers().items())]
    text = (ROOT / "tools" / "README.template.md").read_text(encoding="utf-8")
    return (text.replace("{status}", STATUS).replace("{rows}", "\n".join(rows)).replace("{things}", "\n".join(blocks))
            .replace("{events}", "\n".join(events)))


if __name__ == "__main__":
    (ROOT / "README.md").write_text(main(), encoding="utf-8", newline="\n")
    print("wrote README.md")
