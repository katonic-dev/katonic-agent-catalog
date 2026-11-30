# Building the utilities pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-utility-and-rules.md). The method is the telecom pack's, step for step: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the utility's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-utility-and-rules.md)) | 5 files | 5 |
| Systems of the invented utility ([`demo-utility/`](../demo-utility/README.md)) | 5 (with the parts of all three groups) | 5 |
| Documents written from the data ([`utilities/library/tariffs/`](library/tariffs/README.md)) | 1 set | 1 set |
| Agent folders written (`utilities/agents/`) | 12 | 12 |
| Desks built (`utilities/desks/`) | 3 | 3 |
| The one chat agent built on a cluster and passing every test five runs in a row | 0 | 1 |
| Workflow folders written (`workflow/`, the fixed steps) and passing on a laptop | 11 | 11 |
| Workflows built on a cluster, published and passing every test they answer five runs in a row (started from Automations: 2) | 9 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its systems, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Systems | Agents | Desk |
|---|---|---|---|---|
| 1 | [01](spec/01-outage-and-field.md) | network (the model), outage, assets (work orders, crews, materials), meter (events) | Outage Triage, Customer Outage Notification, Switching Plan and Permit Review, Post-outage Review, Work Order Enrichment | Outage and field desk |
| 2 | [02](spec/02-customer-care-and-billing.md) | customer, meter (reads and exceptions) | High Bill Explanation, Meter Read Exception Review, Payment Arrangement Assessment, Tariff and Service Q&A | Customer care desk |
| 3 | [03](spec/03-assets-and-compliance.md) | assets (inspection rounds), outage (reliability return), network (connection applications) | Asset Condition Review, Reliability Return Preparation, New Connection Application Check | Assets and compliance desk |

## A workflow agent is built once, as a workflow of fixed steps

Decided on 30 November 2026 for every pack, and set out in full in [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md), in the section of the same name. It replaces the earlier rule that a workflow agent is a chat agent with a workflow that wraps it. For this pack it means:

- **Each of the eleven workflow agents gets a `workflow/` folder**, the fixed steps in [the format every folder follows](../docs/agent-folder-format.md): tools read the case, one model step gives only the judgement, code checks that answer against what was read, saves the draft and writes the reply. Where the pack has an approval, the Approve step and the step that sends after it are steps of that workflow. A test beside the invented service (`tests/test_workflow_steps*.py`) holds each folder to the service on a laptop.
- **On a cluster the workflow is what is built and tested**: started from Work Room, Automations with its form, five runs for each test it answers, as step 5d of the telecom plan says. No chat agent is built for a workflow agent, and no workflow that wraps one.
- **The one chat agent of the pack is built and tested as before.**
- **What already exists stays as the record of what was run.** Each folder's `agent.yaml`, `instructions.md` and `tests.yaml` stay: they give the reply's shape, the rules and the right answers. So do the trigger, the form and the checks of each `workflow.yaml`; its one step that hands the work to an agent goes when the folder's `workflow/` is written, with the folder check changed in the same commit. A chat agent or a wrapping workflow that already stands on a cluster is left where it is, its result stays in the folder's `state`, and it is not carried further. Read its failed runs before the model step is written.
- **The desks.** A desk sends its agent one message through the platform's agent API and reads the reply's shape, and "Send back to the agent" sends a note. So a workflow behind a desk takes that one message at its start, finds the case's id in it, and takes a note where one is sent. Whether the desk's call can start a published workflow by its id is not known: the telecom plan says how to prove it first, and what to do if it cannot.

## What differs from the telecom method

- **The service** is `demo-utility/`, package `utility_demo`, settings `UTILITY_...`, date `UTILITY_TODAY=2026-11-30`. Its shared skeleton (app, store, common helpers, MCP doors, events, config, tests of the whole service) is the telecom operator's, renamed. The network model in `utility_demo/seed_network.py` is fixed: every system reads it and none changes it.
- **Case ids** each group adds to `demo-utility/tests/scenario_cases.py`, with the area file's name under `BUILT_AREAS`, so that the page test checks every case id of a built area is on SCENARIOS.md.
- **Agent folders** say `pack: utilities` and list their systems under `demo_utility_systems`. The folder check is `demo-utility/tests/test_agent_folders.py`.
- **One approval.** Customer Outage Notification's `workflow.yaml` has a work step, an approval step for the duty manager and a send step that calls `send_outage_notices` (a change) with the duty manager's name. The agent itself holds no change.
- **One chat agent with documents.** Tariff and Service Q&A answers from numbered sections; a script in `demo-utility/tools/` writes the same texts to `utilities/library/tariffs/` and a test keeps the two in step.
- **Desks** are settings folders for the case desk engine, as in telecom. They are written and checked against a stand-in agent that returns the right answers of SCENARIOS.md.

## Step 5, on a cluster

[BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md), written when the three groups are, makes the cluster step exact: the connections to import, the tools to auto-approve before the first publish, the agents and the workflows. It needs a person to sign in, to give the utility's key in a file, and to approve or decline the one run that waits at an approval step.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the utility's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket or a real company's product.
