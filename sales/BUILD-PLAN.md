# Building the sales pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-company-and-rules.md), and the company and its rules are shared with the finance, HR and procurement packs in [finance/spec/00-company-and-rules.md](../finance/spec/00-company-and-rules.md). The method is the procurement pack's, step for step: read [procurement/BUILD-PLAN.md](../procurement/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-company-and-rules.md)) | 5 files | 5 |
| The sales system of the invented company ([`demo-company/`](../demo-company/README.md)), by group | 3 | 3 |
| Documents written from the data (`sales/library/policy/`) | 1 set | 1 set |
| Agent folders written (`sales/agents/`), each workflow agent with its `workflow/` | 12 | 12 |
| Desks built (`sales/desks/`) | 3 | 3 |
| The one chat agent built on a cluster | 0 | 1 |
| Workflows built on a cluster and started from Automations | 0 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Design, then the system with its tests, then the documents, then the agent folders with their workflow folders, then the desks. A phase is committed before the next starts.

| Group | Area file | Agents | Desk |
|---|---|---|---|
| 1 | 01 | Inbound Lead Check, Lead Routing, Duplicate Record Check, Partner Deal Registration Check | Leads and accounts desk |
| 2 | 02 | Record Check, Quote Check, Deal Approval Pack, Order Form Check | Deal desk |
| 3 | 03 | Stalled Deal List, Forecast Preparation, Renewal Preparation, Product and Policy Q&A | Pipeline desk |

## What differs from the procurement method

- **The service** is `demo-company/`, package `company_demo`, shared with the finance, HR and procurement packs. Sales adds one system, `sales` (record sets `sl_`), in its own modules (`systems/sales*.py`, `seed_sales*.py`), with one line each in the shared files that list the systems; it adds its employees to the register through `EMPLOYEE_PARTS`.
- **Every read gives every row.** Each case read gives `rule_measures` (item, rule, standing in the words of the marks, sentence) and `proposal_the_rules_give`, so each workflow form has no model step: code holds the read to the rules' order and writes the reply.
- **workflow.yaml in the newer form.** Each workflow agent's `workflow.yaml` names the agent, `built_from: workflow/` and the message, as [docs/agent-folder-format.md](../docs/agent-folder-format.md) sets out, and is not a wrapper of a chat agent. `demo-company/tests/test_agent_folders.py` reads the sales pack too, and holds a file in the newer form to its folder.
- **Agent folders** say `pack: sales` and `demo_company_systems: [sales]`.
- **One approval.** Deal Approval Pack's workflow has an Approve step for the approver the matrix names and a step after it that calls `record_deal_approval` (a change) with the approver's name.
- **One chat agent with documents.** Product and Policy Q&A answers from SLP-1 to SLP-40; `demo-company/tools/make_sales_policy_documents.py` writes the same texts to `sales/library/policy/`, and a test keeps the two in step.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the company's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket or a real organisation's product.
