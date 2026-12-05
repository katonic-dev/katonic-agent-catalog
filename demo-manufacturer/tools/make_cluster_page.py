"""Write manufacturing/BUILD-ON-A-CLUSTER.md from the agent folders and the service itself.

The tables (connections and their tool counts, the tools to auto-approve, the chat agent with its operations and test
count, the workflows with their triggers, form fields and messages) are read from the files, so they cannot drift from
them. The agents come in the order of the pack's agent table.
Run from the demo-manufacturer folder:  python tools/make_cluster_page.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT.parent / "manufacturing"
OUT = PACK / "BUILD-ON-A-CLUSTER.md"
sys.path.insert(0, str(ROOT))

from manufacturer_demo.app import SYSTEMS, create_app  # noqa: E402

TRIGGER_WORDS = {"webhook": "the arrival `{event}`, or by hand", "clock": "a clock ({schedule}), or by hand",
                 "call": "a call, or by hand", "by_hand": "by hand"}


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def table_order() -> list[str]:
    """The agent folders in the order of the pack's agent table."""
    return re.findall(r"^\| \d+ \| \[[^]]+\]\(agents/([^/)]+)/\)", (PACK / "README.md").read_text(encoding="utf-8"), re.M)


def main() -> str:
    client = TestClient(create_app({"PLANT_API_KEY": "k", "PLANT_TODAY": "2026-11-30"}))
    systems = [m.KEY for m in SYSTEMS]
    ops: dict = {}
    counts: dict = {}
    for s in systems:
        doc = client.get(f"/{s}/openapi.json").json()
        n = 0
        for item in doc["paths"].values():
            for method, op in item.items():
                ops[op["operationId"]] = {"system": s, "summary": op["summary"], "method": method}
                n += 1
        counts[s] = n
    order = table_order()
    agents = [(PACK / "agents" / slug, load(PACK / "agents" / slug / "agent.yaml")) for slug in order]

    drafts, posts_that_read = [], []
    changes = sorted(o for o, v in ops.items() if v["summary"].endswith("(change)"))
    flow_rows, chat_rows, chat_names = [], [], []
    for folder, a in agents:
        held = [op for need in a.get("needs") or [] for op in need.get("operations") or []]
        for op in held:
            if ops[op]["summary"].endswith("(draft)"):
                drafts.append((op, a["name"]))
            elif ops[op]["method"] != "get" and ops[op]["summary"].endswith("(reads only)"):
                posts_that_read.append((op, a["name"]))
        tests = load(folder / "tests.yaml").get("tests") or []
        conn = ", ".join(sorted({ops[op]["system"] for op in held}))
        wf = folder / "workflow.yaml"
        if wf.is_file():
            w = load(wf)
            t = w["trigger"]
            sched = t.get("schedule")
            sched = sched.get("in_words", "") if isinstance(sched, dict) else sched
            starts = TRIGGER_WORDS[t["kind"]].format(event=t.get("event"), schedule=str(sched).rstrip("."))
            fields = "; ".join(f"{f['label']}{'' if f.get('required') else ' (may be empty)'}" for f in w.get("form") or [])
            tools = ", ".join(f"`{op}`" for op in held)
            flow_rows.append(f"| [{w['name']}](agents/{folder.name}/workflow/README.md) | {starts} | {fields} | "
                             f"`{w['message']}` | {conn}: {tools} | {len(tests)} |")
        else:
            chat_names.append(a["name"])
            chat_rows.append(f"| [{a['name']}](agents/{folder.name}/) | {a['platform']['tier']} | {conn} | "
                             f"{', '.join(f'`{op}`' for op in held)} | {len(tests)} |")

    used = sorted({ops[op]["system"] for _, a in agents for need in a.get("needs") or [] for op in need.get("operations") or []},
                  key=systems.index)
    conn_rows = [f"| `Tessmoor demo manufacturer: {s}` | {counts[s]} |" for s in used]
    draft_rows = [f"| `{op}` | {name} |" for op, name in drafts] + \
                 [f"| `{op}` (a look-up sent as a POST; it saves nothing) | {name} |" for op, name in posts_that_read]
    record = client.get("/erp/production-orders/PRO-7101", headers={"X-API-Key": "k"})
    assert record.status_code == 200, "the check of Step 1 reads a production order the company holds"
    return TEMPLATE.format(
        n_agents=len(agents), n_flows=len(flow_rows), n_conn=len(used), n_drafts=len(draft_rows),
        conn_rows="\n".join(conn_rows), draft_rows="\n".join(draft_rows), chat_rows="\n".join(chat_rows),
        flow_rows="\n".join(flow_rows), chat=" and ".join(chat_names),
        changes=", ".join(f"`{c}`" for c in changes) or "none",
        systems=", ".join(f"`{s}`" for s in systems), used=", ".join(f"`{s}`" for s in used))


TEMPLATE = """# Building the manufacturing pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company first, then its tool connections, then the chat agent and the workflows, in the order of the agent table.

This page is written by `demo-manufacturer/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-manufacturer/requirements-dev.txt`. Run the company's tests once, from `demo-manufacturer`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-manufacturer/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the company.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the company on the cluster

Deploy the company as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-manufacturer/main.py` |
| `PLANT_API_KEY` | the key, as a secret setting (the person pastes it) |
| `PLANT_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `PLANT_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the company's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <company>/health` gives `"plant_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <company>/<system>/openapi.json` answers for {systems}.
- `GET <company>/erp/production-orders/PRO-7101` with the key gives the production order, and without the key gives 401.

## Step 2: {n_conn} tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system the agents use ({used}): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
{conn_rows}

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

{n_drafts} tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that holds it is published:

| Tool | Held by |
|---|---|
{draft_rows}

Tools that change a record: {changes}. No agent and no workflow of this pack holds one, so nothing needs a "Requires approval" rule and no workflow has an approval step.

## Step 4: build and test the chat agent

Build it as a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
{chat_rows}

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The agent that is also tried with documents

After {chat} passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/procedures](library/procedures/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the {n_flows} workflows

Each workflow agent is built once, as the fixed steps of its folder's `workflow/` (the README there gives every step, and `workflow.canvas.yaml` is the same workflow for the builder's YAML editor). Code finds the record, a Tool step reads it whole with its check worked out, code writes every row of the reply from the system's own fields and sentences, and a Tool step saves the draft. One workflow, Maintenance Job Debrief Draft, also has one model step: it reads the job's question first, a model picks the failure code and the follow-up line from closed lists, and the CMMS measures each pick before code writes a row. Staff start each from Work Room, Automations, and a clock or an arrival can start it. The table gives how each workflow starts, what its form asks, the message its Request step receives, the tools its Tool steps call and the number of its tests.

| Workflow | Starts by | Form field | Message the Request step receives | Tools | Tests |
|---|---|---|---|---|---|
{flow_rows}

{chat} is a chat agent and has no workflow.

Things to know:

- **If a kind of step the folder needs cannot be made to work** (a Code step, a Tool step with named arguments), do not fall back to a chat agent behind one step. Record exactly what happened and stop for the person's decision.
- **A record the system does not hold ends the run at its read step**, with the system's own words, and nothing is saved. There is no Branch step, so every stop is a failed run.
- **The company is shared, and needs no reset.** A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing. After a run that should save, read the drafts with the operation that lists them (each system has one beside each save, named `list_...`) and judge "saved, with the version the system gave" against what the company holds after the run, not against "version 1". After a run that must not save, prove that the count of drafts is unchanged.
- **What the Request step receives** when the form's field is filled in, from the builder's Test tab, from the published form and from a trigger, is recorded on the first run of each workflow: the first Code step reads the value in each shape its README names, and a shape it does not read stops the run at that step.
- **One real start by a clock and one by an event.** One workflow by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <company>/admin/subscriptions`) at the workflow's webhook and send the arrival named in the table, for example `POST <company>/admin/simulate/non-conformance-raised`. On a cluster the company sends events only to a public `https` address, unless the host is listed in `PLANT_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
"""

if __name__ == "__main__":
    OUT.write_text(main(), encoding="utf-8", newline="\n")
    print("wrote manufacturing/BUILD-ON-A-CLUSTER.md")
