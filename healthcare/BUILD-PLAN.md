# Building the healthcare pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-organisation-and-rules.md). The method is the telecom pack's, step for step, as the utilities pack used it: read [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the organisation's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-organisation-and-rules.md)) | 5 files | 5 |
| Systems of the invented organisation ([`demo-health/`](../demo-health/README.md)) | 5 (with the parts of all three groups) | 5 |
| Documents written from the data ([`healthcare/library/guide/`](library/guide/README.md)) | 1 set | 1 set |
| Agent folders written (`healthcare/agents/`) | 12 | 12 |
| Desks built (`healthcare/desks/`) | 1 | 3 |
| Agents built on a cluster and passing every test five runs in a row | 0 | 12 |
| Workflows that wrap an agent, started from Automations and checked | 0 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its systems, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Systems | Agents | Desk |
|---|---|---|---|---|
| 1 | [01](spec/01-patient-access-and-flow.md) | registry (the fixed register), access, inpatient | Referral Triage, Waiting List Validation, Discharge Readiness Review, Capacity Huddle Summary | Patient access and flow desk |
| 2 | [02](spec/02-revenue-cycle.md) | revenue | Prior Authorisation Check, Claim Denial Review, Coding Query Review, Patient Bill Explanation | Revenue cycle desk |
| 3 | [03](spec/03-quality-and-compliance.md) | quality (incidents, audits, credentialing, the guide) | Incident Report Review, Clinical Audit Sample Check, Credentialing and Privileges Check, Patient and Staff Guide Q&A | Quality and compliance desk |

## What differs from the telecom method

- **The service** is `demo-health/`, package `health_demo`, settings `HEALTH_...`, date `HEALTH_TODAY=2026-11-30`. Its shared skeleton (app, store, common helpers, MCP doors, events, config, tests of the whole service) is the government service's, renamed. The register in `health_demo/seed_registry.py` is fixed once group 1 builds it: every system reads it and none changes it.
- **Case ids** each group adds to `demo-health/tests/scenario_cases.py`, with the area file's name under `BUILT_AREAS`, so that the page test checks every case id of a built area is on SCENARIOS.md.
- **Agent folders** say `pack: healthcare` and list their systems under `demo_health_systems`. The folder check is `demo-health/tests/test_agent_folders.py`.
- **One approval.** Patient Bill Explanation's `workflow.yaml` has a work step, an approval step for the billing team leader and a send step that calls `send_patient_letter` (a change) with the billing team leader's name. The agent itself holds no change.
- **One chat agent with documents.** Patient and Staff Guide Q&A answers from the numbered sections of the patient and staff guide; a script in `demo-health/tools/` writes the same texts to `healthcare/library/guide/` and a test keeps the two in step.
- **Desks** are settings folders for the case desk engine, as in the utilities and government packs. They are written and checked against a stand-in agent that returns the right answers of SCENARIOS.md.

## Step 5, on a cluster

[BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md), written from the folders by `demo-health/tools/make_cluster_page.py`, makes the cluster step exact: the connections to import, the tools to auto-approve before the first publish, the agents and the workflows. It needs a person to sign in, to give the organisation's key in a file, and to approve or decline the one run that waits at an approval step.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the organisation's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket or a real organisation's product.
