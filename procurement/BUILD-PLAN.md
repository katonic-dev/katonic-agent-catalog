# Building the procurement pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-company-and-rules.md), and the company and its rules are shared with the finance and HR packs in [finance/spec/00-company-and-rules.md](../finance/spec/00-company-and-rules.md). The method is the earlier packs', step for step: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-company-and-rules.md)) | 5 files | 5 |
| The procurement system of the invented company ([`demo-company/`](../demo-company/README.md)), by group | 3 | 3 |
| Documents written from the data (`procurement/library/policy/`) | 1 set | 1 set |
| Agent folders written (`procurement/agents/`), each workflow agent with its `workflow/` | 12 | 12 |
| Desks built (`procurement/desks/`) | 1 | 3 |
| The one chat agent built on a cluster | 0 | 1 |
| Workflows built on a cluster and started from Automations | 0 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its system parts, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Agents | Desk |
|---|---|---|---|
| 1 | 01 | Purchase Requisition Check, Quote Comparison, Sole-Source Justification Check, Purchase Order Change Review | Requisitions and sourcing desk |
| 2 | 02 | Supplier Onboarding Check, Supplier Performance Scorecard, Supplier Risk Review, Catalogue Price Check | Supplier desk |
| 3 | 03 | Contract Renewal Watch, Off-Contract Spend Review, Contract Clause Check, Procurement Policy Q&A | Contracts desk |

## A workflow agent is built once, as a workflow of fixed steps

As set out in [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md), in the section of the same name. This pack is the first department pack written in that form from the start: each of the eleven workflow agents gets a `workflow/` folder in [the format every folder follows](../docs/agent-folder-format.md) (tools read the case, one model step gives only the judgement, code checks that answer against what was read, saves the draft and writes the reply), held to the service on a laptop by `demo-company/tests/test_workflow_steps_procurement*.py`. The folder's `agent.yaml`, `instructions.md` and `tests.yaml` give the reply's shape, the rules and the right answers.

## What differs from the telecom method

- **The service** is `demo-company/`, package `company_demo`, shared with the finance and HR packs. Procurement adds one system, `procurement`, and reads the register and the payables records.
- **Case ids** each group adds to `demo-company/tests/scenario_cases.py`, with the area file's path under `BUILT_AREAS`.
- **Agent folders** say `pack: procurement`. The folder check `demo-company/tests/test_agent_folders.py` reads all three department packs.
- **One approval.** Quote Comparison's workflow has the agent's work, an approval step for the category manager and a step that calls `record_award` (a change) with the category manager's name.
- **One chat agent with documents.** Procurement Policy Q&A answers from PP-1 to PP-40; a script writes the same texts to `procurement/library/policy/` and a test keeps the two in step.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the company's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket or a real organisation's product.
