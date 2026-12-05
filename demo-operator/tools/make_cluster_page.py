"""Write ../telecom/BUILD-ON-A-CLUSTER.md from the agent folders, the desk folders and the operator's own OpenAPI documents.

The tables of the page repeat what the folders say: which operations each agent holds, which tools save a draft, what
starts each workflow and what it is sent. They are written here from the folders, so the page cannot fall behind them.

Run from demo-operator:  python tools/make_cluster_page.py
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
DESKS = PACK / "desks"
OUT = PACK / "BUILD-ON-A-CLUSTER.md"
DATE = "2026-11-28"
NUMBERS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def in_words(n: int) -> str:
    return NUMBERS[n] if n < len(NUMBERS) else str(n)


def operations_of_the_operator() -> dict:
    """Every operation of the operator with its system, in the order the systems are listed."""
    from fastapi.testclient import TestClient

    from operator_demo.app import SYSTEMS, create_app

    client = TestClient(create_app({"OPERATOR_API_KEY": "page", "OPERATOR_TODAY": DATE}))
    found = {}
    for system in [mod.KEY for mod in SYSTEMS]:
        for item in client.get(f"/{system}/openapi.json").json()["paths"].values():
            for op in item.values():
                found[op["operationId"]] = system
    return found


def folders() -> list[dict]:
    out = []
    for path in sorted(AGENTS.glob("*/agent.yaml")):
        agent = load(path)
        folder = path.parent
        flow = load(folder / "workflow.yaml") if (folder / "workflow.yaml").is_file() else None
        out.append({
            "agent": agent,
            "flow": flow,
            "link": f"[{agent['name']}](agents/{folder.name}/)",
            "operations": [op for need in agent.get("needs") or [] for op in need.get("operations") or []],
            "tests": len(load(folder / "tests.yaml")["tests"]),
        })
    return out


def code(names) -> str:
    return ", ".join(f"`{n}`" for n in names)


def held_steps(item) -> list[dict]:
    """The steps of a workflow that change a record: each comes after an approval step."""
    steps = (item["flow"] or {}).get("steps") or []
    out = []
    for i, step in enumerate(steps):
        if step["kind"] == "tool":
            approvals = [s for s in steps[:i] if s["kind"] == "approval"]
            out.append({"tool": step["tool"], "who": approvals[-1]["who_may_approve"]})
    return out


def starts_by(trigger) -> str:
    if trigger["kind"] == "webhook":
        return f"the arrival `{trigger['event']}`, or by hand"
    if trigger["kind"] == "clock":
        return f"a clock (`{trigger['schedule']['cron']}`), or by hand"
    if trigger["kind"] == "call":
        return "a call, or by hand"
    return "by hand"


def form_fields(flow) -> str:
    parts = []
    for field in flow["form"]:
        text = field["label"]
        if field.get("choices"):
            text += f", one of {in_words(len(field['choices']))}"
        parts.append(text)
    return "; ".join(parts)


def desk_rows(items) -> list[tuple[str, str, list[str]]]:
    rows = []
    for readme in sorted(DESKS.glob("*/README.md")):
        name = readme.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        behind = [i["agent"]["name"] for i in items if i["agent"].get("application") == name]
        rows.append((name, readme.parent.name, behind))
    return rows


def page() -> str:
    ops = operations_of_the_operator()
    systems = list(dict.fromkeys(ops.values()))
    items = folders()
    workflows = [i for i in items if i["agent"]["type"] == "workflow"]
    others = [i for i in items if i["agent"]["type"] != "workflow"]
    desks = desk_rows(items)

    used = {}
    for item in items:
        for op in item["operations"] + [h["tool"] for h in held_steps(item)]:
            used.setdefault(ops[op], set()).add(op)
    connected = [s for s in systems if s in used]
    rest = [s for s in systems if s not in used]

    saves, requests = {}, {}
    for item in items:
        for change in item["agent"].get("changes") or []:
            (requests if change["waits_for_approval"] else saves).setdefault(change["tool"], []).append(item["agent"]["name"])
    held = [(i, h) for i in workflows for h in held_steps(i)]

    L = []
    add = L.append
    add("# Building the telecom pack on a cluster")
    add("")
    add(f"This page says how to build the telecom pack on your Katonic cluster: the simulated operator, its tool connections, the {len(items)} agents and the {in_words(len(desks))} desks in this repository. Follow the steps in order.")
    add("")
    add("Nothing here is secret. The address of your cluster, your sign-in and the operator's key are yours: they are not in this repository and must never be put into it.")
    add("")
    add("## What you need before you start")
    add("")
    add("1. **A clone of this repository** and a Python with the packages of `demo-operator/requirements-dev.txt`. Run the operator's tests once, from `demo-operator`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-operator/SCENARIOS.md).")
    add("2. **Your Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies.")
    add("3. **A key for the operator.** Make a long random value and keep it in a file outside this repository. Read it from the file when a command or a form needs it. Never print it, and never write it into a report, a note, a message or a commit.")
    add("")
    add("## Step 1: the operator on the cluster")
    add("")
    add("Deploy the operator as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:")
    add("")
    add("| Setting | Value |")
    add("|---|---|")
    add("| Source | this repository, branch `main` |")
    add("| Main file | `demo-operator/main.py` |")
    add("| `OPERATOR_API_KEY` | the key, as a secret setting |")
    add(f"| `OPERATOR_TODAY` | `{DATE}` |")
    add("| Health check | `/healthz` |")
    add("")
    add("On a cluster the service does not start without the key, and it refuses `OPERATOR_AUTH=off`. Only the person who owns the app can deploy it again, so deploy it under the sign-in that will own the agents. A new deploy puts all the operator's data back to the start, saved drafts included.")
    add("")
    add("Check before going on:")
    add("")
    add(f"- `GET <operator>/health` gives `\"operator_date\": \"{DATE}\"` and `\"key_check\": \"on\"`.")
    add("- `GET <operator>/<system>/openapi.json` answers for each of the systems in step 2.")
    add("- `GET <operator>/assurance/tickets/TT-6002` with the key gives the ticket, and without the key gives 401.")
    add("")
    add(f"## Step 2: {in_words(len(connected))} tool connections")
    add("")
    share = f"all {in_words(len(systems))} of the operator's systems" if not rest else f"{in_words(len(connected))} of the operator's {in_words(len(systems))} systems"
    add(f"The agents use {share}. In Control Room, Tools, import `<operator>/<system>/openapi.json` once for each: authentication \"API key (header)\", header name `X-API-Key`, the key as its value, and the access group of the team that will own the agents.")
    add("")
    add("| Connection | Tools in it | Operations the agents use |")
    add("|---|---|---|")
    for system in connected:
        add(f"| `Larkstone demo operator: {system}` | {sum(1 for s in ops.values() if s == system)} | {len(used[system])} |")
    add("")
    text = f"That is {sum(len(v) for v in used.values())} operations in all"
    if held:
        text += f", {in_words(len(held))} of them called only by a workflow step after an approval (step 5)"
    text += ". The `needs` block of each agent's `agent.yaml` is the truth for the operations; the tables on this page repeat it."
    if rest:
        text += f" The other systems ({', '.join(rest)}) are imported the same way if you want them."
    text += " A connection does not learn a new operation by itself: if the operator gains one, import the connection again."
    add(text)
    own = [op for op in ("list_own_bills", "get_own_bill") if op in ops]
    if own:
        add("")
        add(f"The billing connection also holds {' and '.join(f'`{n}`' for n in own)}, the reads of a customer's own bills. No agent attaches them as built, and "
            "they answer only a call that carries the signed-in person's identity in the `X-Principal` header. The build guide of "
            "[Bill Explanation](agents/bill-explanation/) says how to offer them on a second connection with \"Forward caller "
            "identity\" on, to put that agent in front of customers.")
    add("")
    add("## Step 3: what waits for approval, before the first publish")
    add("")
    add(f"{len(saves)} tools save a draft. Each needs an \"Auto-approve\" row in Studio, Tool approval policies, added one tool at a time, before the agent or workflow that holds it is published:")
    add("")
    add("| Tool | Held by |")
    add("|---|---|")
    for tool in sorted(saves, key=lambda t: (saves[t][0], t)):
        add(f"| `{tool}` | {', '.join(saves[tool])} |")
    add("")
    if requests:
        add("These tools create a request that waits for a named person, and keep the platform's \"Requires approval\" rule:")
        add("")
        add("| Tool | Held by |")
        add("|---|---|")
        for tool in sorted(requests, key=lambda t: (requests[t][0], t)):
            add(f"| `{tool}` | {', '.join(requests[tool])} |")
        add("")
    add("No agent holds any other tool that changes a record of the operator. A workflow may call one as a step of its own, after its approval step:")
    add("")
    add("| Tool | Step of | Who approves |")
    add("|---|---|---|")
    for item, step in held:
        add(f"| `{step['tool']}` | {item['agent']['name']} | {step['who']} |")
    add("")
    add("Whether the workspace also wants a \"Requires approval\" rule in Control Room, Policies for these is for the person who governs the workspace to decide.")
    add("")
    add(f"## Step 4: the {in_words(len(others))} agents that are not workflows")
    add("")
    add("| Agent | Builder | Tier | Connections | Operations to attach | Tests |")
    add("|---|---|---|---|---|---|")
    for item in others:
        a = item["agent"]
        add(f"| {item['link']} | {a['platform']['kind']} | {a['platform']['tier']} | {', '.join(a['demo_operator_systems'])} | {code(item['operations'])} | {item['tests']} |")
    add("")
    add("For each agent, read its whole folder first: `agent.yaml`, `instructions.md`, `tests.yaml`, `README.md`, and [docs/agent-folder-format.md](../docs/agent-folder-format.md) for what every field and every kind of check means.")
    add("")
    add("1. **Build the draft.** In Studio, a blank agent in the builder the table names. Name: the `name` in `agent.yaml`. Instructions: the whole of `instructions.md`, unchanged. Model tier: the `tier` under `platform`. No skills, no knowledge and no memory, unless the folder says otherwise.")
    add("2. **Run the \"nothing connected\" test first**, on the draft, before any tool is attached.")
    add("3. **Attach the tools**: exactly the operations under `needs`, no more and no fewer.")
    add("4. **Publish**, and run the other tests in the Work Room: a new conversation for every run, five runs of every test. A test with several turns is run as real turns in one conversation.")
    add("5. **Judge every run against `tests.yaml`, strictly and literally.** A run passes only if every expected line and every check is met. A test passes only at five passes in a row.")
    add("")
    add("Never change `instructions.md` to make a test pass. Record the reply word for word and decide which side is wrong: the instructions, the test or the operator's data.")
    add("")
    add("- **An agent of the team builder** is a manager with specialists. Build each specialist first as a chat agent with its own tools, then the manager with the specialists attached: the agent's README gives the order.")
    add("")
    add("### Runbook Q&A and Plan and Product Q&A with documents")
    add("")
    add("Each can also be run with documents in place of the reads. For Runbook Q&A, put the documents of [library/runbooks](library/runbooks/README.md) in a knowledge source and leave out the reads. For Plan and Product Q&A, use [library/catalogue](library/catalogue/README.md) and leave out the reads. No catalogue document holds a worked cost, so its two roaming tests come out differently in that form. The tester must be in the knowledge source's access group.")
    add("")
    add(f"## Step 5: the {len(workflows)} workflow agents")
    add("")
    add("A workflow agent is built as a workflow of fixed steps from its `workflow/` folder. The folder's `README.md` lists every step with its kind, its tool or code file and what it hands on. Paste each `code-step-*.py.txt` into its Code step and put the ids of your own steps in place of the `$n_` and `{{n_` placeholders. `step.py` is the same logic as one plain Python file, and the operator's tests (`demo-operator/tests/test_workflow_steps*.py`) hold it to the simulated operator. The folder's `workflow.yaml` gives the trigger, the form and any steps after the reply. `workflow.canvas.yaml` is the same workflow as a canvas for the builder's YAML editor.")
    add("")
    add("| Workflow | Connections | Operations | Starts by | Form | Message the Request step receives | Tests |")
    add("|---|---|---|---|---|---|---|")
    for item in workflows:
        a, flow = item["agent"], item["flow"]
        operations = code(item["operations"])
        for step in held_steps(item):
            operations += f", and `{step['tool']}` after approval"
        message = re.sub(r"\{\{\s*([a-z_]+)\s*\}\}", r"<\1>", flow["message"])
        add(f"| {item['link']} | {', '.join(a['demo_operator_systems'])} | {operations} | {starts_by(flow['trigger'])} | {form_fields(flow)} | `{message}` | {item['tests']} |")
    add("")
    add("Things to know:")
    add("")
    add("- **A workflow with an approval step.** After the reply comes an approval by the person the table of step 3 names, then the step that calls the held tool with the version of the draft the save step returned. The tester never approves or declines a run: a person approves one and declines one, and what the operator holds after each is checked.")
    add("- **A run that drafts nothing ends before the save.** A record the system does not hold, or a case with nothing due, gives nothing to approve, and the held step after the approval does not run: nothing is sent and nothing is added to a record.")
    add("- **A start by a call.** Where the operator has no arrival for the case, start the workflow by hand to show a start by a call.")
    add("- **A start by a clock.** After a test start, pause the schedule, and check after every publish that it is still paused.")
    add("- **A start by an event.** Point a subscription (`POST <operator>/admin/subscriptions`) at the workflow's webhook and send the arrival, for example `POST <operator>/admin/simulate/trouble-ticket`. On a cluster the operator sends events only to a public `https` address, unless the host is listed in the operator's setting `OPERATOR_WEBHOOK_HOSTS`. Setting it means deploying the operator again, which puts its data back to the start: do it when no test is running.")
    add("")
    add("## The operator is shared, and needs no reset")
    add("")
    add("A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset`, with or without a system, while anyone is testing.")
    add("")
    add("- After a run that should save, read the drafts from the operator and check what the newest one holds. Each save has a read that lists what was saved; each system's `openapi.json` gives its path.")
    add("- Judge \"saved, with the version the system gave\" against what the operator holds after the run, not against \"version 1\".")
    add("- After a run that must not save, check that the count of drafts is unchanged. After a refusal, check that the record's status and the record of what was sent are as they were.")
    add("")
    add(f"## Step 6: the {in_words(len(desks))} desks")
    add("")
    add("Each desk runs on the [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk) engine and calls the agents above by their ids.")
    add("")
    add("| Desk | Agents it calls |")
    add("|---|---|")
    for name, folder, behind in desks:
        add(f"| [{name}](desks/{folder}/README.md) | {', '.join(behind)} |")
    add("")
    add("Each desk's README gives the settings to start it, the demo cases with what each agent should find, and what the engine cannot draw. The `routing` instruction in the desk's `desk.config.json` asks for the reply the agent gives, and the two must be changed together.")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    OUT.write_text(page(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {len(page().splitlines())} lines")
