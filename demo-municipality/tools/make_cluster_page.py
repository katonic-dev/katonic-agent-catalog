"""Write government/BUILD-ON-A-CLUSTER.md from the agent folders and the service itself.

The tables (connections and their tool counts, the tools to auto-approve, the agents with their operations and test
counts, the workflows with their triggers and messages) are read from the files, so they cannot drift from them.
Run from the demo-municipality folder:  python tools/make_cluster_page.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT.parent / "government"
sys.path.insert(0, str(ROOT))

from municipality_demo.app import SYSTEMS, create_app  # noqa: E402

# Set by hand when the step is done on a cluster and recorded. The authority was deployed and the five connections
# imported on 1 December 2026; no real start by a clock or an event is done yet.
AUTHORITY_ON_CLUSTER = 1
CONNECTIONS_DONE = 5
STARTS_DONE = 0

TRIGGER_WORDS = {"webhook": "the arrival `{event}`, or by hand", "clock": "a clock ({schedule}), or by hand",
                 "call": "a call, or by hand", "by_hand": "by hand"}


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def main() -> str:
    client = TestClient(create_app({"MUNICIPALITY_API_KEY": "k", "MUNICIPALITY_TODAY": "2026-11-30"}))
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
    folders = sorted(p.parent for p in (PACK / "agents").glob("*/agent.yaml"))
    agents = [(f, load(f / "agent.yaml")) for f in folders]
    order = {"Licensing": 0, "Citizen services": 1, "Grants and procurement": 2}
    agents.sort(key=lambda fa: (order.get(fa[1].get("area"), 9), fa[1]["name"]))

    drafts, posts_that_read, changes = [], [], sorted(o for o, v in ops.items() if v["summary"].endswith("(change)"))
    rows_agents, rows_flows, chat_rows = [], [], []
    fixed = flows_passing = chats_passing = 0
    for folder, a in agents:
        held = [op for need in a.get("needs") or [] for op in need.get("operations") or []]
        for op in held:
            if ops[op]["summary"].endswith("(draft)"):
                drafts.append((op, a["name"]))
            elif ops[op]["summary"].endswith("(reads only)"):
                posts_that_read.append((op, a["name"]))
        tests = load(folder / "tests.yaml").get("tests") or []
        conn = ", ".join(sorted({ops[op]["system"] for op in held}))
        rows_agents.append(f"| [{a['name']}](agents/{folder.name}/) | {a['platform']['tier']} | {conn} | "
                           f"{', '.join(f'`{op}`' for op in held)} | {len(tests)} |")
        wf = folder / "workflow.yaml"
        if wf.is_file():
            w = load(wf)
            t = w["trigger"]
            sched = t.get("schedule")
            sched = sched.get("in_words", "") if isinstance(sched, dict) else sched
            starts = TRIGGER_WORDS[t["kind"]].format(event=t.get("event"), schedule=str(sched).rstrip("."))
            fields = "; ".join(f"{f['label']}{'' if f.get('required') else ' (may be empty)'}" for f in w.get("form") or [])
            message = w.get("message") or next(s for s in w["steps"] if s["kind"] == "agent")["message"]
            extra = " Then the team leader's approval, then the send step." if any(s["kind"] == "approval" for s in w["steps"] or []) else ""
            rows_flows.append(f"| {w['name']} | {starts} | {fields} | `{message}`{extra} |")
            fixed += (folder / "workflow" / "step.py").is_file()
            flows_passing += bool(a["state"]["built_on_a_cluster"] and a["state"]["tests_passed"])
        else:
            chat_rows.append(rows_agents[-1])
            chats_passing += bool(a["state"]["built_on_a_cluster"] and a["state"]["tests_passed"])

    n_agents, n_flows = len(agents), len(rows_flows)
    used = sorted({ops[op]["system"] for _, a in agents for need in a.get("needs") or [] for op in need.get("operations") or []},
                  key=systems.index)
    conn_rows = [f"| `Port Ilvane demo authority: {s}` | {counts[s]} |" for s in used]
    draft_rows = [f"| `{op}` | {name} |" for op, name in drafts] + \
                 [f"| `{op}` (a look-up sent as a POST; it saves nothing) | {name} |" for op, name in posts_that_read]
    written = sum(1 for _ in agents)
    desks = sorted(p.name for p in (PACK / "desks").glob("*/desk.config.json"))
    return TEMPLATE.format(
        n_agents=n_agents, n_flows=n_flows, n_chats=len(chat_rows), chat_rows="\n".join(chat_rows), fixed=fixed,
        flows_passing=flows_passing, chats_passing=chats_passing, starts_done=STARTS_DONE,
        on_cluster=AUTHORITY_ON_CLUSTER, conn_done=CONNECTIONS_DONE, n_conn=len(used), n_drafts=len(draft_rows), written=written, desks=len(desks),
        conn_rows="\n".join(conn_rows), draft_rows="\n".join(draft_rows), agent_rows="\n".join(rows_agents),
        flow_rows="\n".join(rows_flows), changes=", ".join(f"`{c}`" for c in changes) or "none",
        systems=", ".join(f"`{s}`" for s in systems), used=", ".join(f"`{s}`" for s in used))


TEMPLATE = """# Building the government pack on a cluster

This page is for whoever builds the government pack on a cluster: a person, or an assistant working for one. It is step 5 of [BUILD-PLAN.md](BUILD-PLAN.md) made exact, and the method is the telecom pack's: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5 and [insurance/BUILD-ON-A-CLUSTER.md](../insurance/BUILD-ON-A-CLUSTER.md) step 3 first, with their rules that keep the result honest. This page gives what is particular to this pack. Build group by group, in the order of the agent table.

This page is written by `demo-municipality/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the authority's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Agent folders written | {written} | 12 |
| Desks built and tested against a stand-in agent | {desks} | 3 |
| The authority running on a cluster | {on_cluster} | 1 |
| Tool connections | {conn_done} | {n_conn} |
| The chat agent built and passing every test five runs in a row | {chats_passing} | {n_chats} |
| Workflow folders written (`workflow/`, the fixed steps) and passing on a laptop | {fixed} | {n_flows} |
| Workflows built on a cluster, published, and passing every test they answer five runs in a row | {flows_passing} | {n_flows} |
| A real start by a clock, and one by an event | {starts_done} | 2 |

Keep this table, the table in [BUILD-PLAN.md](BUILD-PLAN.md) and the [index](README.md) true as you go.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-municipality/requirements-dev.txt`. Run the authority's tests once, from `demo-municipality`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-municipality/SCENARIOS.md).
2. **A development cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the authority.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the authority on the cluster

Deploy the authority as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-municipality/main.py` |
| `MUNICIPALITY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `MUNICIPALITY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `MUNICIPALITY_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the authority's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <authority>/health` gives `"municipality_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <authority>/<system>/openapi.json` answers for {systems}.
- `GET <authority>/licensing/licence-applications/LAP-5101` with the key gives the application, and without the key gives 401.

## Step 2: {n_conn} tool connections

In Control Room, Tools, import `<authority>/<system>/openapi.json` once for each system the agents use ({used}): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
{conn_rows}

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

{n_drafts} tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent that holds it is published:

| Tool | Held by |
|---|---|
{draft_rows}

Tools that change a record: {changes}. No chat agent holds one, so no agent needs a "Requires approval" rule. `send_case_reply` is a step of one workflow, after that workflow's approval by the team leader.

## Step 4: build and test the chat agent

As [BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5c sets out: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
{chat_rows}

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The authority is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the authority with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the authority holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Citizen Correspondence Reply, the replies recorded as sent on the request are as they were.

### The agent that is also tried with documents

After Service and Policy Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/service-guide](library/service-guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group. Record the result as it comes out, pass or not.

## Step 5: the {n_flows} workflows

**The method changed on 30 November 2026.** A workflow agent is now built once, as a workflow of fixed steps from its `workflow/` folder, and not as a chat agent with a workflow that wraps it. [BUILD-PLAN.md](BUILD-PLAN.md) says what that means for this pack, and [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) step 5d gives the method and what was met on earlier clusters. The table below gives how each workflow starts, what its form asks and the message it is given. Step 4 of this page is for the pack's one chat agent only.

Each workflow is built from its folder's `workflow.canvas.yaml`, which `demo-municipality/tools/make_workflow_files.py` writes from `workflow/step.py` and `demo-municipality/tools/workflows/<agent>.yaml`, so the code on the cluster is the code the laptop test holds. The way the utilities pack built its workflows on a development cluster on 1 December 2026:

1. New agent, "Automate a process", "Blank workflow"; the name, a description and the owner team in Identity.
2. Open YAML and put the canvas in place of what is there. The editor indents every new line as it is typed, so the text cannot be typed: paste it whole. Apply.
3. Open each Tool step, "Browse & pick a tool", the authority's connection and the operation the folder's README names. Picking a tool sets the step's arguments to the tool's own parameters: put back the arguments of the README's table. A save given only the record's id is refused with "body: Field required"; one field of the body per argument, `$n_<step>.json.<field>`, is applied.
4. Run the tests the folder's README says the workflow answers from the builder's Test tab, with the form's field, five runs each. The last Code step writes the reply only when the saved draft is the one it built, so a reply with its "Saved:" line proves what the authority holds.
5. Publish to Work Room for the team, and start it once from Work Room, Automations with the form.

| Workflow | Starts by | Form field | Message the Request step receives |
|---|---|---|---|
{flow_rows}

Service and Policy Q&A is a chat agent and has no workflow.

Things to know:

- **If a kind of step the folder needs cannot be made to work** (a Code step, a Tool step with named arguments, an Approve step), do not fall back to a chat agent behind one step. Record exactly what happened and stop for the person's decision.
- **A record the system does not hold ends the run at its read step**, with the system's own words, and nothing is saved. There is no Branch step, so every stop is a failed run.
- **Citizen Correspondence Reply holds the pack's one approval.** After the save and the reply come the team leader's Approve step, then the step that calls `send_case_reply` with the version of the draft the save gave and the approver's name. What the Approve step hands the next step, and whether its settings are read from the canvas, are settled on the first run: see the folder's `workflow/README.md`. The tester never approves or declines: the person approves one run and declines one, and what the authority holds after each is recorded.
- **A run that drafts no reply reaches no approval**: a request the system does not hold (REQ-6199).
- **A form field that may be empty.** Licence Renewal and Lapse Check's month may be left empty: the agent then reads the month of the authority date. What the platform puts into the message for an empty field is not known: check it on the first run against the test that sends that message.
- **Two workflows start by a call.** Tender Evaluation Support and Supplier Due Diligence are called by the buying system; the authority's arrivals `evaluation-marks-in` and `before-award` stand in for that call.
- **One real start by a clock and one by an event.** Inspection Report Review by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <authority>/admin/subscriptions`) at the workflow's webhook and send `POST <authority>/admin/simulate/service-request`. On a cluster the authority sends events only to a public `https` address, unless the host is listed in `MUNICIPALITY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## Step 6: record the result

The `state` block of the agent's `agent.yaml`, the State row of its `README.md` and its row in the [index](README.md) must agree. Copy `insurance/tools/set_state.py` to `government/tools/set_state.py` with this pack's paths, and use it. Say in `state.notes` whether the workflow was started from Automations and checked, and whether a clock or an event has started it. An agent that is built and has not passed is recorded as exactly that.

## What only a person does

- Signs in to the cluster, deploys or redeploys the authority, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

## Not done, and not part of this step

- A person has not yet looked at the desks on a desktop screen and a phone screen; each was looked at through screenshots by its builder.
- No desk has been run against the agents on a cluster. Each was tested against a stand-in agent that returns the right answers.
- The desk engine cannot draw a few things the desks wanted. Each desk's README lists them. The engine was not changed.
"""

if __name__ == "__main__":
    (PACK / "BUILD-ON-A-CLUSTER.md").write_text(main(), encoding="utf-8", newline="\n")
    print("wrote government/BUILD-ON-A-CLUSTER.md")
