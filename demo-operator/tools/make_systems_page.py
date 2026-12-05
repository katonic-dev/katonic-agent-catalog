"""Write ../telecom/YOUR-SYSTEMS.md from the page YOUR-SYSTEMS.md of each agent folder.

Each agent folder says what its reads return, part by part, marked raw, joined or computed. This page puts the
counts side by side and says what an operator builds before any agent runs on its own systems. It is written here
from the folders, so it cannot fall behind them.

Run from demo-operator:  python tools/make_systems_page.py
A test fails when the page is not what this script writes.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
PACK = ROOT.parent / "telecom"
AGENTS = PACK / "agents"
OUT = PACK / "YOUR-SYSTEMS.md"
PAGE = "YOUR-SYSTEMS.md"
DATE = "2026-11-28"
MARKS = ("Raw", "Joined", "Computed", "Joined, then Computed")
HEADINGS = ["## The operations", "## What the agent takes as given", "## What the save refuses",
            "## Where the draft is kept", "## What reaches the model", "## The largest piece of work"]

# What each system of the simulated operator stands for in an operator's estate.
STANDS_FOR = {
    "inventory": "Network and service inventory, topology, network discovery, address serviceability",
    "assurance": "Trouble ticketing, fault and alarm management, incident management, security monitoring, line test",
    "performance": "Performance management, capacity planning, equipment readings, the runbook store",
    "change": "Change management, customer notification",
    "customer": "The customer record, contact-centre transcripts, the measures of customers who may leave",
    "fraud": "Fraud management, the record of SIM changes, scam reports",
    "catalogue": "Product catalogue, published terms, retention offers",
    "care": "Complaints and case management",
    "billing": "Rating and billing, revenue assurance, bill disputes",
    "orders": "Order management, number porting",
    "field": "Workforce management and dispatch, site manuals",
    "business": "Quoting for business customers, the bid library, service level management",
    "wholesale": "Interconnect and roaming settlement, wholesale agreements",
    "compliance": "The obligations register, regulatory returns, the privacy data map, the policy library",
}


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def operations_of_the_operator() -> dict:
    """Every operation of the operator with its system and its effect."""
    from fastapi.testclient import TestClient

    from operator_demo.app import SYSTEMS, create_app

    client = TestClient(create_app({"OPERATOR_API_KEY": "page", "OPERATOR_TODAY": DATE}))
    found = {}
    for system in [mod.KEY for mod in SYSTEMS]:
        for item in client.get(f"/{system}/openapi.json").json()["paths"].values():
            for op in item.values():
                found[op["operationId"]] = {"system": system, "effect": op.get("x-effect", "read")}
    return found


def operations_of(agent: dict) -> list[str]:
    ops = [op for need in agent.get("needs") or [] for op in need.get("operations") or []]
    for part in [agent.get("manager") or {}] + list(agent.get("specialists") or []):
        ops += [op for op in part.get("tools") or []]
    return list(dict.fromkeys(ops))


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def section(text: str, heading: str) -> str:
    """The text under one heading, up to the next heading of the same level."""
    start = text.index(heading) + len(heading)
    nxt = text.find("\n## ", start)
    return text[start:nxt if nxt != -1 else len(text)].strip()


def read_page(folder: Path) -> dict:
    text = (folder / PAGE).read_text(encoding="utf-8")
    counts = {"Raw": 0, "Joined": 0, "Computed": 0}
    reads = re.findall(r"^## What `([a-z0-9_]+)` returns", text, flags=re.M)
    marks = []
    for name in reads:
        body = section(text, f"## What `{name}` returns")
        for line in body.splitlines():
            if not line.startswith("|") or set(line) <= set("|-: "):
                continue
            row = cells(line)
            if row[0] == "Part of the reply":
                continue
            marks.append(row[1])
            if row[1] == "Joined, then Computed":
                counts["Computed"] += 1
            elif row[1] in counts:
                counts[row[1]] += 1
    table = section(text, "## The operations")
    listed = {}
    for line in table.splitlines():
        if line.startswith("| `"):
            row = cells(line)
            listed[row[0].strip("`")] = row[1]
    work = section(text, "## The largest piece of work")
    sentences = re.split(r"(?<=[.])\s", " ".join(work.split()))
    first = sentences[0]
    if len(first) < 30 and len(sentences) > 1:
        first = f"{first} {sentences[1]}"
    if ": " in first and len(first) > 140:
        first = first.split(": ", 1)[0] + "."
    return {"text": text, "reads": reads, "marks": marks, "counts": counts, "listed": listed, "work": first}


def folders() -> list[dict]:
    out = []
    for path in sorted(AGENTS.glob("*/agent.yaml")):
        agent = load(path)
        out.append({"agent": agent, "folder": path.parent, "operations": operations_of(agent)})
    return out


def page() -> str:
    ops = operations_of_the_operator()
    items = [{**f, **read_page(f["folder"])} for f in folders()]
    total = {k: sum(i["counts"][k] for i in items) for k in ("Raw", "Joined", "Computed")}
    L = []
    A = L.append
    A("# What your systems must give\n")
    A("The agents of this pack were built against a simulated operator. Its systems answer a read with the whole case, "
      "already joined and measured: a ticket with every alarm placed against the topology, a bill with each line set "
      "against the last bill, a complaint with its deadlines counted in working days. The systems of a real operator "
      "hold the records. They do not return the case.\n")
    A("So an operator builds a layer between its systems and the agents before any agent runs. The layer offers the "
      "operations an agent needs, does the joins and the sums, makes the checks the simulated operator makes on a "
      "save, and keeps the drafts. For most agents that layer is the larger part of the work, and it comes before "
      "any model is chosen.\n")
    A("Each agent's folder has a page, `YOUR-SYSTEMS.md`, that lists what every read returns, part by part. Each part "
      "is marked one of three ways:\n")
    A("- **Raw**: a record one system holds, returned as it is.")
    A("- **Joined**: records of two or more systems put side by side by an id.")
    A("- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between "
      "two events, a match or a comparison.\n")
    A(f"Across the {len(items)} agents the pages list {sum(total.values())} parts: {total['Raw']} raw, "
      f"{total['Joined']} joined and {total['Computed']} computed.\n")
    A("## Agent by agent\n")
    A("| Agent | Reads | Raw | Joined | Computed | The largest piece of work |")
    A("|---|---|---|---|---|---|")
    for i in items:
        a, c = i["agent"], i["counts"]
        A(f"| [{a['name']}](agents/{i['folder'].name}/{PAGE}) | {len(i['reads'])} | {c['Raw']} | {c['Joined']} | "
          f"{c['Computed']} | {i['work']} |")
    A("")
    A("## The systems\n")
    A("The simulated operator has fourteen systems. Each stands for a class of system an operator already runs.\n")
    A("| System | Stands for | Agents that read it |")
    A("|---|---|---|")
    for system, words in STANDS_FOR.items():
        names = [i["agent"]["name"] for i in items if any(ops.get(o, {}).get("system") == system for o in i["operations"])]
        A(f"| `{system}` | {words} | {', '.join(names) or 'None'} |")
    A("")
    A("## What the layer does\n")
    A("- **It offers the agent's own operations.** An agent needs the operations its `agent.yaml` lists, such as "
      "`get_trouble_ticket`. Importing the OpenAPI file of a ticketing system gives create, read, update and list "
      "of a ticket. It does not give the case. The systems here use the field names and status values of TM "
      "Forum's Open APIs, so the records map across. The operations are the operator's own to write.")
    A("- **It does the joins and the sums.** Every part marked joined or computed on an agent's page is work for the "
      "layer. The agents add up nothing and count no time: each figure in a reply is the system's.")
    A("- **It writes the sentences, or the agent's code does.** Many parts of a read carry a sentence written by the "
      "system, and the replies are written from those sentences. Return the same sentences, or change the step "
      "that writes the reply to build them from the figures.")
    A("- **It refuses what the simulated operator refuses.** A save is refused when it contradicts a measure, names "
      "an id the read did not return or leaves a fixed choice out. Each agent's page lists the refusals. Your "
      "systems will not make them, so the layer does, or the code step before the save.")
    A("- **It keeps the drafts.** Every agent saves a draft with who wrote it, a time and a version number, and "
      "changes nothing else. A ticketing or billing system has no such object. Choose a store, and give the desk "
      "a read of it.")
    A("- **It gives each agent its own identity.** The simulated operator takes one key for every system. In your "
      "estate, give each agent a credential that reaches its own operations and no others, and take the name of "
      "whoever approves from the platform's approval record.\n")
    A("## Where to start\n")
    A("Start with an agent whose reads are mostly raw: the agents that answer from documents, and the ones that read "
      "one record. Leave the agents whose reads are mostly computed until the service behind them exists. The "
      "table above gives the counts, and each agent's page names its largest piece of work.")
    return "\n".join(L) + "\n"


def main() -> int:
    text = page()
    if "--check" in sys.argv:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
            print(f"{OUT} is not what this tool writes. Run it without --check.")
            return 1
        print("up to date")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
