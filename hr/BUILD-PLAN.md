# Building the HR pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-company-and-rules.md), and the company and its rules are shared with the finance pack in [finance/spec/00-company-and-rules.md](../finance/spec/00-company-and-rules.md). The method is the earlier packs', step for step: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-company-and-rules.md)) | 5 files | 5 |
| Systems of the invented company this pack needs ([`demo-company/`](../demo-company/README.md): registry, people, payroll) | 3 (with the parts of all three groups) | 3 |
| Documents written from the data ([`hr/library/handbook/`](library/handbook/README.md)) | 1 set | 1 set |
| Agent folders written (`hr/agents/`) | 12 | 12 |
| Desks built (`hr/desks/`) | 0 | 3 |
| Agents built on a cluster and passing every test five runs in a row | 0 | 12 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its systems, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Agents | Desk |
|---|---|---|---|
| 1 | [01](spec/01-hiring-and-onboarding.md) | Job Requisition Check, Candidate Screening Summary, Offer Letter Check, Onboarding Readiness | Hiring and onboarding desk |
| 2 | [02](spec/02-pay-and-time.md) | Leave Request Check, Payroll Change Review, Timesheet and Overtime Exceptions, Variable Pay Check | Pay and time desk |
| 3 | [03](spec/03-employee-relations.md) | Grievance Case Triage, Probation Review Preparation, Exit and Offboarding Checklist, Handbook Q&A | Employee relations desk |

## What differs from the telecom method

- **The service** is `demo-company/`, package `company_demo`, settings `COMPANY_...`, date `COMPANY_TODAY=2026-11-30`, shared by the finance and HR packs. Its shared skeleton is the logistics service's, renamed. The register in `company_demo/seed_registry.py` is fixed once finance group 1 builds it: every system reads it and none changes it.
- **Case ids** each group adds to `demo-company/tests/scenario_cases.py`, with the area file's path from the repository root under `BUILT_AREAS`.
- **Agent folders** say `pack: hr` and list their systems under `demo_company_systems`. The folder check is `demo-company/tests/test_agent_folders.py`, which reads both packs.
- **One approval.** Offer Letter Check's `workflow.yaml` has a work step, an approval step for the HR business partner and a send step that calls `send_offer_letter` (a change) with the HR business partner's name. The agent itself holds no change.
- **One chat agent with documents.** Handbook Q&A answers from the numbered sections HB-1 to HB-40 of the employee handbook; a script in `demo-company/tools/` writes the same texts to `hr/library/handbook/` and a test keeps the two in step.
- **Desks** are settings folders for the case desk engine, written and checked against a stand-in agent that returns the right answers of SCENARIOS.md.

## Step 5, on a cluster

[BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md), written from the folders by `demo-company/tools/make_cluster_page.py`, makes the cluster step exact. It needs a person to sign in, to give the company's key in a file, and to approve or decline the one run that waits at an approval step.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the company's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket or a real organisation's product.
