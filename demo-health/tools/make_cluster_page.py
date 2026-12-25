"""Write healthcare/BUILD-ON-A-CLUSTER.md from the agent folders and the service itself.

The tables (connections and their tool counts, the tools to auto-approve, the model agents with their tools and test
counts, the chat agent, the workflows with their triggers, messages and forms) are read from the files, so they cannot
drift from them. Run from the demo-health folder:  python tools/make_cluster_page.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT.parent / "healthcare"
sys.path.insert(0, str(ROOT))

from health_demo.app import SYSTEMS, create_app  # noqa: E402

TRIGGER_WORDS = {"webhook": "the arrival `{event}`, or by hand", "clock": "a clock ({schedule}), or by hand",
                 "call": "a call ({called_by}), or by hand", "by_hand": "by hand"}
AREAS = ["Patient access and flow", "Wards and medicines", "Revenue cycle", "Quality and compliance"]
WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def words(n: int) -> str:
    return WORDS[n] if n < len(WORDS) else str(n)


def lower_first(text: str) -> str:
    text = str(text).strip().rstrip(".")
    return text[:1].lower() + text[1:] if text[:2] != text[:2].upper() else text


def and_list(items: list) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def main() -> str:
    client = TestClient(create_app({"HEALTH_API_KEY": "k", "HEALTH_TODAY": "2026-11-30"}))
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
    order = {area: i for i, area in enumerate(AREAS)}
    agents.sort(key=lambda fa: (order.get(fa[1].get("area"), 9), fa[1]["name"]))

    drafts, posts_that_read, changes = [], [], sorted(o for o, v in ops.items() if v["summary"].endswith("(change)"))
    rows_models, rows_chats, rows_flows = [], [], []
    held_by_models: set = set()
    n_fixed = n_led = n_llm = 0
    approvals, calls, empties = [], [], []
    for folder, a in agents:
        held = [op for need in a.get("needs") or [] for op in need.get("operations") or []]
        for op in held:
            if ops[op]["summary"].endswith("(draft)"):
                drafts.append((op, a["name"]))
            elif ops[op]["summary"].endswith("(reads only)"):
                posts_that_read.append((op, a["name"]))
        tests = load(folder / "tests.yaml").get("tests") or []
        link = f"[{a['name']}](agents/{folder.name}/)"
        for m in a.get("model_agents") or []:
            tools = m.get("tools") or []
            held_by_models.update(tools)
            conn = ", ".join(sorted({ops[op]["system"] for op in tools}))
            rows_models.append(f"| {link} | [{m['name']}](agents/{folder.name}/{m['instructions']}) | "
                               f"{a['platform']['tier']} | {conn} | {', '.join(f'`{op}`' for op in tools)} | {len(tests)} |")
        if a["platform"]["kind"] == "chat":
            conn = ", ".join(sorted({ops[op]["system"] for op in held}))
            rows_chats.append(f"| {link} | {a['platform']['tier']} | {conn} | {', '.join(f'`{op}`' for op in held)} | "
                              f"{len(tests)} |")
        wf = folder / "workflow.yaml"
        if not wf.is_file():
            continue
        w = load(wf)
        t = w["trigger"]
        sched = t.get("schedule")
        sched = sched.get("in_words", "") if isinstance(sched, dict) else sched
        starts = TRIGGER_WORDS[t["kind"]].format(event=t.get("event"), schedule=str(sched).rstrip("."),
                                                 called_by=lower_first(t.get("called_by") or "by another system"))
        if t["kind"] == "call":
            calls.append((w["name"], t.get("event")))
        form = w.get("form") or []
        fields = "; ".join(f"{f['label']}{'' if f.get('required') else ' (may be empty)'}" for f in form)
        empties += [(w["name"], f["label"]) for f in form if not f.get("required")]
        nodes = load(folder / "workflow.canvas.yaml")["nodes"]
        kinds = [n["kind"] for n in nodes]
        if a.get("model_agents"):
            n_led += 1
            readers = sorted({n["config"]["display_name"] for n in nodes if n["kind"] == "agent"})
            how = f"model-led: {words(kinds.count('agent'))} agent steps to the {and_list(readers)}"
        else:
            n_fixed += 1
            how = "fixed steps, no model call"
            if kinds.count("llm"):
                n_llm += 1
                how = f"fixed steps, with {words(kinds.count('llm'))} model step and no model agent"
        if "approve" in kinds:
            who = next((s.get("who_may_approve") for s in w.get("steps") or [] if s["kind"] == "approval"), "a person")
            sends = [s["tool"] for s in w.get("steps") or [] if s["kind"] == "tool"]
            how += f"; then an Approve step ({lower_first(who)}) and the Tool step {', '.join(f'`{x}`' for x in sends)}"
            approvals.append((w["name"], who, sends))
        rows_flows.append(f"| {w['name']} | {starts} | {fields} | `{w['message']}` | {how} |")

    n_flows = len(rows_flows)
    used = sorted({ops[op]["system"] for _, a in agents for need in a.get("needs") or [] for op in need.get("operations") or []},
                  key=systems.index)
    conn_rows = [f"| `Halverne demo health: {s}` | {counts[s]} |" for s in used]
    draft_rows = [f"| `{op}` | {name} |" for op, name in drafts] + \
                 [f"| `{op}` (a look-up sent as a POST; it saves nothing) | {name} |" for op, name in posts_that_read]
    held_changes = sorted(set(changes) & held_by_models)
    if held_changes:
        change_note = (f"A model agent holds {', '.join(f'`{c}`' for c in held_changes)}: give each a "
                       "\"Requires approval\" rule.")
    else:
        change_note = "No model agent holds one, so no model agent needs a \"Requires approval\" rule."
    sent_after = "; ".join(f"{', '.join(f'`{x}`' for x in sends)} is a step of {name}, after the approval of "
                           f"{lower_first(who)}" for name, who, sends in approvals)
    know = []
    for name, who, sends in approvals:
        know.append(f"- **{name} holds the pack's {'one ' if len(approvals) == 1 else ''}approval.** After the draft is "
                    f"saved comes an Approve step for {lower_first(who)}, then the Tool step that calls "
                    f"{', '.join(f'`{x}`' for x in sends)} with the name of the person who decided and the version the "
                    "save gave. The Approve step's own settings (who may approve, how they are told, how long it waits) "
                    "are set on the canvas by hand. The tester never approves or declines: the person approves one run "
                    "and declines one, and what the organisation holds after each is recorded.")
    if empties:
        know.append(f"- **A form field that may be empty.** {and_list([f'{n}: {l}' for n, l in empties])}. What the "
                    "platform puts into the message for an empty field is not known: check it on the first run against "
                    "the test that sends that message.")
    if calls:
        stand = [f"`{e}` for {n}" for n, e in calls if e]
        others = [n for n, e in calls if not e]
        know.append(f"- **{words(len(calls)).capitalize()} workflows start by a call:** "
                    f"{and_list([n for n, _ in calls])}. "
                    + (f"The organisation's arrivals {and_list(stand)} stand in for that call. " if stand else "")
                    + (f"The organisation has no arrival for {and_list(others)}: start {'it' if len(others) == 1 else 'them'} by hand to try "
                       f"{'it' if len(others) == 1 else 'them'}." if others else ""))
    desks = sorted(p.name for p in (PACK / "desks").glob("*/desk.config.json"))
    return TEMPLATE.format(
        n_agents=len(agents), n_flows=n_flows, n_conn=len(used), n_drafts=len(draft_rows), desks=len(desks),
        n_models=words(len(rows_models)).capitalize(), n_fixed=words(n_fixed).capitalize(), n_led=words(n_led).capitalize(),
        llm_note=(f" ({words(n_llm)} of them {'has' if n_llm == 1 else 'have'} a model step of its own, and no model agent)"
                  if n_llm else ""),
        conn_rows="\n".join(conn_rows), draft_rows="\n".join(draft_rows), model_rows="\n".join(rows_models),
        chat_rows="\n".join(rows_chats), flow_rows="\n".join(rows_flows), know="\n".join(know),
        changes=", ".join(f"`{c}`" for c in changes) or "none", change_note=change_note, sent_after=sent_after,
        systems=", ".join(f"`{s}`" for s in systems), used=", ".join(f"`{s}`" for s in used))


TEMPLATE = """# Building the healthcare pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated organisation first, then its tool connections, then the model agents and the chat agent, then the workflows.

This page is written by `demo-health/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the organisation's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-health/requirements-dev.txt`. Run the organisation's tests once, from `demo-health`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-health/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the organisation.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the organisation on the cluster

Deploy the organisation as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-health/main.py` |
| `HEALTH_API_KEY` | the key, as a secret setting (the person pastes it) |
| `HEALTH_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `HEALTH_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the organisation's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <organisation>/health` gives `"health_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <organisation>/<system>/openapi.json` answers for {systems}.
- `GET <organisation>/access/referrals/REF-6101` with the key gives the referral, and without the key gives 401.

## Step 2: {n_conn} tool connections

In Control Room, Tools, import `<organisation>/<system>/openapi.json` once for each system the agents use ({used}): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
{conn_rows}

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

{n_drafts} tools save a draft or are a look-up sent as a POST. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the agent or workflow that uses it is published:

| Tool | Used by |
|---|---|
{draft_rows}

Tools that change a record: {changes}. {change_note} {sent_after}.

## Step 4: build and test the model agents

The model-led workflows hand the reading of words no system reads to a published chat agent, the model agent. {n_models} model agents are listed below; build each before its workflow: a blank chat agent ("Answer questions", tool calling) with the model agent's name and the tier below; its instructions pasted whole and proved the same byte for byte; the "nothing connected" test on the draft with no tools; then exactly the tools below, which are the `tools` of its entry under `model_agents` in `agent.yaml`; publish it. Its workflow's agent steps then point at the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`. The tests of the folder are run through the workflow, as its `workflow.yaml` says.

| Agent | Model agent and its instructions | Tier | Connection | Tools to attach | Tests |
|---|---|---|---|---|---|
{model_rows}

### The chat agent

The pack has one agent people talk to, with no workflow. Build it the same way: a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
{chat_rows}

The `needs` block of each `agent.yaml` is the truth for the operations; these tables repeat it.

### The organisation is shared, and needs no reset

A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing.

- After a run that should save, read the drafts from the organisation with the operation that lists them (each system has one beside each save, named `list_...`) and record what the newest holds. Judge "saved, with the version the system gave" against what the organisation holds after the run, not against "version 1".
- After a run that must not save, prove that the count of drafts is unchanged. After a refusal, prove that nothing was sent or changed: for Patient Bill Explanation, the letters recorded as sent on the bill are as they were.

### The agent that is also tried with documents

After Patient and Staff Guide Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/guide](library/guide/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the {n_flows} workflows

Each workflow is imported through the builder's YAML editor from its folder's `workflow.canvas.yaml`: New agent, "Automate a process", "Blank workflow", open YAML, put the canvas in place of what is there and press Apply. Its Code steps are the `workflow/code-step-*.py.txt` files of the folder, already in the canvas. Then pick each Tool step's tool on your own connection, set each Approve step's settings by hand, and in each agent step put the published model agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Staff start a workflow from Work Room, Automations, and a clock or an event can start it. The `workflow/README.md` of each folder gives the steps, and its `workflow.yaml` lists under `checks_on_a_cluster` what to run and record.

{n_fixed} workflows are fixed steps, where code writes every row from the system's fields{llm_note}. {n_led} are model-led: their agent steps hand the reading to the model agent of Step 4, and code steps check its answer before anything is saved.

| Workflow | Starts by | Form field | Message | Its form |
|---|---|---|---|---|
{flow_rows}

Patient and Staff Guide Q&A is a chat agent and has no workflow.

Things to know:

- **If an agent step cannot be made to call the published model agent**, record exactly what happened and stop for the person's decision.
{know}
- **One real start by a clock and one by an event.** Capacity Huddle Summary by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <organisation>/admin/subscriptions`) at the workflow's webhook and send `POST <organisation>/admin/simulate/referral`. On a cluster the organisation sends events only to a public `https` address, unless the host is listed in `HEALTH_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the organisation, and pastes the key wherever a form asks for it.
- Approves one run of the notification workflow and declines one.
- Decides anything this page says to stop for.

"""

if __name__ == "__main__":
    (PACK / "BUILD-ON-A-CLUSTER.md").write_text(main(), encoding="utf-8", newline="\n")
    print("wrote healthcare/BUILD-ON-A-CLUSTER.md")
