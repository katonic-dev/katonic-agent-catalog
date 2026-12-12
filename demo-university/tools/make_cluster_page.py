"""Write education/BUILD-ON-A-CLUSTER.md from the agent folders and the service itself.

The tables (connections and their tool counts, the tools to auto-approve, the workflows with their steps, triggers and
test counts, the chat agent with its operations) are read from the files, so they cannot drift from them.
Run from the demo-university folder:  python tools/make_cluster_page.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT.parent / "education"
sys.path.insert(0, str(ROOT))

from uni_demo.app import SYSTEMS, create_app  # noqa: E402

TRIGGER_WORDS = {"webhook": "the arrival `{event}`, or by hand", "clock": "a clock ({schedule}), or by hand",
                 "call": "a call, or by hand", "by_hand": "by hand"}
AREAS = ["Admissions and awards", "Registry and academic", "Quality", "Planning and resources", "People", "Finance",
         "Research", "Student support"]


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def main() -> str:
    client = TestClient(create_app({"UNI_API_KEY": "k", "UNI_TODAY": "2026-11-30"}))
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
    agents.sort(key=lambda fa: (AREAS.index(fa[1]["area"]) if fa[1].get("area") in AREAS else 99, fa[1]["name"]))

    drafts, changes = [], sorted(o for o, v in ops.items() if v["summary"].endswith("(change)"))
    rows_flows, rows_chat, model_flows, chat_names, used = [], [], [], [], set()
    model_led = []  # workflows whose graph hands the reading to a published model agent
    for folder, a in agents:
        held = [op for need in a.get("needs") or [] for op in need.get("operations") or []]
        used.update(ops[op]["system"] for op in held)
        tests = load(folder / "tests.yaml").get("tests") or []
        wf = folder / "workflow.yaml"
        if not wf.is_file():
            conn = ", ".join(sorted({ops[op]["system"] for op in held}))
            chat_names.append(a["name"])
            rows_chat.append(f"| [{a['name']}](agents/{folder.name}/) | {a['platform']['tier']} | {conn} | "
                             f"{', '.join(f'`{op}`' for op in held)} | {len(tests)} |")
            continue
        w = load(wf)
        canvas = load(folder / "workflow.canvas.yaml")
        nodes = canvas["nodes"]
        tools = [n["title"] for n in nodes if n["kind"] == "tool"]
        has_model = any(n["kind"] == "llm" for n in nodes)
        if has_model:
            model_flows.append(w["name"])
        if a.get("model_agents"):
            model_led.append(w["name"])
        for op in held:
            if ops[op]["summary"].endswith("(draft)"):
                drafts.append((op, w["name"]))
        t = w["trigger"]
        starts = TRIGGER_WORDS[t["kind"]].format(event=t.get("event"), schedule=str(t.get("schedule")).rstrip("."))
        fields = "; ".join(f"{f['label']}{'' if f.get('required') else ' (may be empty)'}" for f in w.get("form") or [])
        conn = ", ".join(sorted({ops[op]["system"] for op in held}))
        rows_flows.append(f"| [{w['name']}](agents/{folder.name}/workflow/README.md) | {conn} | {starts} | {fields} | "
                          f"{len(nodes)} | {'model agent' if a.get('model_agents') else 'yes' if has_model else 'no'} | {len(tests)} |")

    used_sorted = sorted(used, key=systems.index)
    conn_rows = [f"| `Corrowdale demo university: {s}` | {counts[s]} |" for s in used_sorted]
    draft_rows = [f"| `{op}` | {name} |" for op, name in drafts]
    return TEMPLATE.format(
        n_flows=len(rows_flows), n_chat=len(rows_chat), n_conn=len(used_sorted), n_drafts=len(draft_rows),
        conn_rows="\n".join(conn_rows), draft_rows="\n".join(draft_rows), flow_rows="\n".join(rows_flows),
        chat_rows="\n".join(rows_chat), model_flows=(", ".join(sorted(model_flows)[:-1]) + " and " + sorted(model_flows)[-1] if len(model_flows) > 1 else "".join(model_flows)) or "No workflow",
        model_led=(" ".join(f"{name} is model-led: build and publish its model agent first, as its `workflow/README.md` says "
                            "(the instructions, the tools listed under `model_agents` in its `agent.yaml`, the Reasoning tier), "
                            "and put the published agent's id in each of its agent steps." for name in model_led)
                   + "\n\n") if model_led else "",
        chat=" and ".join(chat_names), changes=", ".join(f"`{c}`" for c in changes) or "none",
        systems=", ".join(f"`{s}`" for s in systems), used=", ".join(f"`{s}`" for s in used_sorted))


TEMPLATE = """# Building the education pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated university first, then its tool connections, then the workflows and the chat agent, in the order of the tables.

This page is written by `demo-university/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the university's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-university/requirements-dev.txt`. Run the university's tests once, from `demo-university`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-university/SCENARIOS.md) and hold each workflow's code to the university.
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the university.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the university on the cluster

Deploy the university as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-university/main.py` |
| `UNI_API_KEY` | the key, as a secret setting (the person pastes it) |
| `UNI_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `UNI_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the university's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <university>/health` gives `"university_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <university>/<system>/openapi.json` answers for {systems}.
- `GET <university>/admissions/applications/APP-5101` with the key gives the application, and without the key gives 401.

## Step 2: {n_conn} tool connections

In Control Room, Tools, import `<university>/<system>/openapi.json` once for each system the agents use ({used}): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
{conn_rows}

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

{n_drafts} tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
{draft_rows}

Tools that change a record: {changes}. No agent of this pack changes a record, so no workflow has an approval step and no tool needs a "Requires approval" rule.

## Step 4: the {n_flows} workflows

Each workflow agent is built once, as a workflow of fixed steps: a Code step finds the case, a Tool step reads it whole, Code steps write every row and the reply from the system's own fields and sentences, and a Tool step saves the draft. Its `workflow/README.md` gives the steps and the code, and its `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.

{model_led}For each workflow: New agent, "Automate a process", "Blank workflow", open YAML, put the text of `workflow.canvas.yaml` in place of what is there and press Apply; open each Tool step and pick its tool on the connection below, then check its arguments, since the builder may reset them; publish to the development environment, in the Work Room, for the team. Then run the checks of its `workflow.yaml`: each right-answer test five runs, started from Work Room, Automations with the form; a test passes only at five passes in a row.

| Workflow | Connection | Starts by | Form field | Steps | Model step | Tests |
|---|---|---|---|---|---|---|
{flow_rows}

Things to know:

- **{model_flows} each have one model step, and only they.** Each model is given a closed list and the case's own words, and nothing else: in Course Evaluation Summary it sorts each comment into one theme; in Student Finance Enquiry Reply and Applicant Enquiry Reply it gives each sentence of the question one topic and copies words from it; in Transcript Grade Entry Check it gives each line of the uploaded transcript one field and copies the value it shows, never seeing the grades keyed. A Code step checks every answer before anything is saved, and a run whose answer fails the check saves nothing. The check holds the answer to the case's words; it cannot tell whether a theme, a topic or a field is the right one. Set each step's tier as its row in `workflow/README.md` gives it, at temperature 0, and keep its prompt word for word. The laptop test plays the model: what your model gives is to be checked on the cluster, five runs for each test.
- **If a step cannot be built as written**, do not rebuild the agent as a chat agent or as more model steps. Record exactly what happened and stop for the person's decision.
- **A case the university does not hold ends the run at the read**, with the system's own words, and nothing is saved. Each `workflow.yaml` names the id to try.
- **One workflow starts by an arrival.** Admission Application Check: point a subscription (`POST <university>/admin/subscriptions`) at the workflow's webhook and send `POST <university>/admin/simulate/application-received`. On a cluster the university sends events only to a public `https` address, unless the host is listed in `UNI_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start. The others start by a call: one call through each workflow's API with a case of its tests, and record what started.

### The university is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the university with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the university holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged.

## Step 5: the chat agent

For the chat agent: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
{chat_rows}

The `needs` block of its `agent.yaml` is the truth for the operations; this table repeats it. It saves nothing, so there is no draft to read after a run and no tool approval policy to set.

### The agent that is also tried with documents

After {chat} passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/handbook](library/handbook/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## What only a person does

- Signs in to the cluster, deploys or redeploys the university, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
"""

if __name__ == "__main__":
    (PACK / "BUILD-ON-A-CLUSTER.md").write_text(main(), encoding="utf-8", newline="\n")
    print("wrote education/BUILD-ON-A-CLUSTER.md")
