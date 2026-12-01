# Building the legal pack

This page is for whoever does the build: a person, or a coding assistant working for one. The design is in [spec/](spec/00-company-and-rules.md), and the company and its rules are shared with the finance, HR and procurement packs in [finance/spec/00-company-and-rules.md](../finance/spec/00-company-and-rules.md). The method is the procurement pack's, step for step: read [procurement/BUILD-PLAN.md](../procurement/BUILD-PLAN.md) and [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md) once, because this page names only what differs. The index in [README.md](README.md) is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Design written ([spec](spec/00-company-and-rules.md)) | 5 files | 5 |
| The legal system of the invented company ([`demo-company/`](../demo-company/README.md)), by group | 3 | 3 |
| Documents written from the data (`legal/library/policy/`) | 1 set | 1 set |
| Agent folders written (`legal/agents/`), each workflow agent with its `workflow/` | 12 | 12 |
| Desks built (`legal/desks/`) | 3 | 3 |
| The one chat agent built on a cluster | 0 | 1 |
| Workflows built on a cluster and started from Automations | 0 | 11 |

Keep this table and the index true as you go. Change them in the same commit as the work they describe.

## The order of the work

Three groups. A group is finished before the next starts: its system parts, its documents, its folders, its desk, and later its agents on a cluster.

| Group | Area file | Agents | Desk |
|---|---|---|---|
| 1 | 01 | NDA Review, Contract Markup, Signature Packet Check, Obligation Register | Legal contracts desk |
| 2 | 02 | Dispute File Summary, Privilege Review Check, Outside Counsel Invoice Review, Matter Budget Report | Matters desk |
| 3 | 03 | Legal Request Triage, Data Subject Request Preparation, IP Renewal Check, Legal Policy Q&A | Legal front door desk |

## What differs from the procurement method

- **The service** is `demo-company/`, package `company_demo`, shared with the other department packs. Legal adds one system, `legal` (path `/legal`, record sets `lg_`), and reads the register, the procurement contracts and the ledger's OSM rates.
- **Rule keys.** Legal's rules are kept in `lg_rules` under keys starting `LG-` (LG-NR-3 for NR-3), so no key meets an id another system holds; each rule keeps its own id.
- **Case ids** each group adds to `demo-company/tests/scenario_cases.py`, with the area file's path under `BUILT_AREAS`.
- **Agent folders** say `pack: legal`. The folder check `demo-company/tests/test_agent_folders.py` reads the department packs; add `legal` to it with the first folder.
- **One approval.** Outside Counsel Invoice Review's workflow has the agent's work, an approval step for the matter's responsible lawyer and a step that calls `record_invoice_approval` (a change) with the lawyer's id.
- **One chat agent with documents.** Legal Policy Q&A answers from LGP-1 to LGP-40; a script writes the same texts to `legal/library/policy/` and a test keeps the two in step.
- **Beside procurement.** Contract Clause Check and Contract Renewal Watch are procurement's. Obligation Register reads the same supplier contracts and leaves their renewal and notice dates to the renewal watch.

## What "done" means for the pack

- Every row of the table at the top of this page reads full.
- Every right answer in every `tests.yaml` is proved by the company's own tests.
- Every State says only what was run.
- Nothing in the repository names a cluster, a person, a key, a ticket, a real law, a real court, a real law firm or a real organisation's product.
