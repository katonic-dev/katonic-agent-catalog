# Building the customer service pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-company-and-rules.md), and the company and its rules are shared with the finance, HR and procurement packs in [finance/spec/00-company-and-rules.md](../finance/spec/00-company-and-rules.md). The method is the procurement pack's, step for step: read [procurement/BUILD-PLAN.md](../procurement/BUILD-PLAN.md) and, through it, [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-company-and-rules.md)) | 5 files | 5 |
| The support system of the invented company ([`demo-company/`](../demo-company/README.md)), by group | 3 | 3 |
| Documents written from the data (`customer-service/library/help-centre/`) | 1 set | 1 set |
| Agent folders written (`customer-service/agents/`), each workflow agent with its `workflow/` | 12 | 12 |
| Desks built (`customer-service/desks/`) | 3 | 3 |
| The one chat agent built on a cluster | 0 | 1 |
| Workflows built on a cluster and started from Automations | 0 | 12 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its system parts, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Agents | Desk |
|---|---|---|---|
| 1 | 01 | Email Triage, Ticket Triage, Customer Context, Call Summary | Contacts desk |
| 2 | 02 | Reply Drafting, Escalation Preparation, Complaint Response Drafting, Refund Eligibility Check | Resolutions desk |
| 3 | 03 | Conversation Review, Knowledge Gap, Feedback Theme, Self-Service Answer | Quality and knowledge desk |

## What differs from the procurement method

- **The service** is `demo-company/`, package `company_demo`, shared with the finance, HR and procurement packs. Customer service adds one system, `support` (path `/support`, record sets `su_`), and reads the register.
- **Where the system stands.** All three groups of the support system are built in one step: `demo-company/company_demo/systems/support*.py` and `seed_support*.py`, with `demo-company/scenarios/support-*.md` on SCENARIOS.md and `demo-company/tests/test_support_*.py` proving every right answer. The area files were corrected to the built service.
- **Case ids** each group adds to `demo-company/tests/scenario_cases.py`, with the area file's path under `BUILT_AREAS`.
- **Agent folders** say `pack: customer-service`. The folder check `demo-company/tests/test_agent_folders.py` is taught to read this pack when its first folder is written.
- **One approval.** Complaint Response Drafting's workflow has the agent's work, an approval step for the complaints handler (or the customer service lead, where the remedy is above the handler's limit) and a step that calls `send_complaint_response` (a change) with the approver's name.
- **One chat agent with documents.** Self-Service Answer answers from the published help centre articles; a script writes the same texts to `customer-service/library/help-centre/` and a test keeps the two in step.
- **Long writing.** Call Summary writes the after-call note, Reply Drafting the reply and Complaint Response Drafting the final response, each under its own heading after the table, and each save carries the text.
- **No adviser is named.** Conversation Review's read gives a conversation without its adviser, and its folder's tests check that no reply names one.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the company's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket of a real organisation or a real organisation's product.
