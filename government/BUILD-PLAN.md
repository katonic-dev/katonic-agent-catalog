# Building the government pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-authority-and-rules.md). The method is the telecom pack's, step for step, as the utilities pack used it: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the authority's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-authority-and-rules.md)) | 5 files | 5 |
| Systems of the invented authority ([`demo-municipality/`](../demo-municipality/README.md)) | 6 (with the parts of all three groups) | 6 |
| Documents written from the data ([`government/library/service-guide/`](library/service-guide/README.md)) | 1 set | 1 set |
| Agent folders written (`government/agents/`) | 12 | 12 |
| Desks built (`government/desks/`) | 2 | 3 |
| Agents built on a cluster and passing every test five runs in a row | 0 | 12 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its systems, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Systems | Agents | Desk |
|---|---|---|---|---|
| 1 | [01](spec/01-permits-and-licensing.md) | registry (the fixed register), licensing | Business Licence Application Check, Building Permit Review, Inspection Report Review, Licence Renewal and Lapse Check | Licensing desk |
| 2 | [02](spec/02-citizen-services.md) | cases (service requests, replies, the service guide), benefits | Citizen Case Triage, Citizen Correspondence Reply, Benefit Eligibility Assessment, Service and Policy Q&A | Citizen service desk |
| 3 | [03](spec/03-grants-and-procurement.md) | grants, procurement, registry (interest declarations), cases (information requests) | Grant Application Screening, Tender Evaluation Support, Supplier Due Diligence, Information Request Review | Grants and procurement desk |

## What differs from the telecom method

- **The service** is `demo-municipality/`, package `municipality_demo`, settings `MUNICIPALITY_...`, date `MUNICIPALITY_TODAY=2026-11-30`. Its shared skeleton (app, store, common helpers, MCP doors, events, config, tests of the whole service) is the utilities service's, renamed. The register in `municipality_demo/seed_registry.py` is fixed once group 1 builds it: every system reads it and none changes it.
- **Case ids** each group adds to `demo-municipality/tests/scenario_cases.py`, with the area file's name under `BUILT_AREAS`, so that the page test checks every case id of a built area is on SCENARIOS.md.
- **Agent folders** say `pack: government` and list their systems under `demo_municipality_systems`. The folder check is `demo-municipality/tests/test_agent_folders.py`.
- **One approval.** Citizen Correspondence Reply's `workflow.yaml` has a work step, an approval step for the team leader and a send step that calls `send_case_reply` (a change) with the team leader's name. The agent itself holds no change.
- **One chat agent with documents.** Service and Policy Q&A answers from the numbered sections of the service guide; a script in `demo-municipality/tools/` writes the same texts to `government/library/service-guide/` and a test keeps the two in step.
- **Desks** are settings folders for the case desk engine, as in telecom and utilities. They are written and checked against a stand-in agent that returns the right answers of SCENARIOS.md.

## Step 5, on a cluster

[BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md), written from the folders by `demo-municipality/tools/make_cluster_page.py`, makes the cluster step exact: the connections to import, the tools to auto-approve before the first publish, the agents and the workflows. It needs a person to sign in, to give the authority's key in a file, and to approve or decline the one run that waits at an approval step.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the authority's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket or a real organisation's product.
