# Building the energy pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company first, then its tool connections, then the workflows and the one chat agent, in the order of the agent table.

The tables below repeat the agent folders. The `needs` block of each `agent.yaml` and the `workflow.yaml` of each folder are the truth; after a folder or an operation changes, update this page from them.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-energy/requirements-dev.txt`. Run the company's tests once, from `demo-energy`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-energy/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the company.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the company on the cluster

Deploy the company as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-energy/main.py` |
| `ENERGY_API_KEY` | the key, as a secret setting (the person pastes it) |
| `ENERGY_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `ENERGY_AUTH=off`. A new deploy puts all the company's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <company>/health` gives `"energy_date": "2026-11-30"`.
- `GET <company>/<system>/openapi.json` answers for `operations`, `integrity`, `hydrocarbons`, `hse`, `retail`.
- `GET <company>/operations/permits/PTW-4101` with the key gives the permit, and without the key gives 401.

## Step 2: 5 tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system: authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the workflows.

| Connection | Tools |
|---|---|
| `Varrowby demo energy: operations` | 12 |
| `Varrowby demo energy: integrity` | 11 |
| `Varrowby demo energy: hydrocarbons` | 20 |
| `Varrowby demo energy: hse` | 10 |
| `Varrowby demo energy: retail` | 7 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

11 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

| Tool | Called by |
|---|---|
| `save_permit_review` | Permit to Work Review |
| `save_integrity_check` | Well and Equipment Integrity Check |
| `save_change_review` | Management of Change Review |
| `save_allocation_reconciliation` | Production Allocation Reconciliation |
| `save_billing_check` | Joint Venture Billing Check |
| `save_prequalification_check` | Contractor Prequalification Check |
| `save_scope_review` | Shutdown Scope Review |
| `save_emissions_return` | Emissions Return Preparation |
| `save_investigation_summary` | Incident Investigation Summary |
| `save_site_reconciliation` | Fuel Retail Site Reconciliation |
| `save_nomination_check` | Lifting and Nomination Check |

The company has no operation that changes a record: every save is a draft with earlier versions kept. No workflow holds an approval step.

## Step 4: the 11 workflows of fixed steps

Each workflow is seven steps: Request, the Code step that finds the id (or the month), the read of the case, the Code step that builds the draft, the save, the Code step that writes the reply, and Result. There is no model step. Import the folder's `workflow.canvas.yaml`; the Code steps are the `code-step-*.py.txt` files of its `workflow/` folder, word for word. Then run its `tests.yaml`, five runs a test, a test passing only at five passes in a row.

| Workflow | Starts by | Form field | Message the Request step receives | Read | Save | Tests |
|---|---|---|---|---|---|---|
| [Permit to Work Review](agents/permit-to-work-review/) | the arrival `permit-requested`, or by hand | Permit to work | `Review permit to work {{permit_id}}.` | `get_permit_review_case` | `save_permit_review` | 9 |
| [Well and Equipment Integrity Check](agents/well-and-equipment-integrity-check/) | by hand | Asset | `Check the integrity of asset {{asset_id}}.` | `get_integrity_check_case` | `save_integrity_check` | 8 |
| [Management of Change Review](agents/management-of-change-review/) | the arrival `change-raised`, or by hand | Change request | `Review change {{change_id}}.` | `get_change_review_case` | `save_change_review` | 8 |
| [Production Allocation Reconciliation](agents/production-allocation-reconciliation/) | by hand | Period | `Reconcile the production allocation for {{period}}.` | `get_allocation_reconciliation_case` | `save_allocation_reconciliation` | 7 |
| [Joint Venture Billing Check](agents/joint-venture-billing-check/) | a call, or by hand | Joint interest billing | `Check joint interest billing {{billing_id}}.` | `get_billing_check_case` | `save_billing_check` | 7 |
| [Contractor Prequalification Check](agents/contractor-prequalification-check/) | by hand | Prequalification submission | `Check prequalification submission {{submission_id}}.` | `get_prequalification_check_case` | `save_prequalification_check` | 7 |
| [Shutdown Scope Review](agents/shutdown-scope-review/) | by hand | Planned shutdown | `Review the scope of shutdown {{shutdown_id}}.` | `get_scope_review_case` | `save_scope_review` | 7 |
| [Emissions Return Preparation](agents/emissions-return-preparation/) | by hand | Period | `Prepare the emissions return for {{period}}.` | `get_emissions_return_case` | `save_emissions_return` | 7 |
| [Incident Investigation Summary](agents/incident-investigation-summary/) | the arrival `incident-reported`, or by hand | Incident | `Summarise incident {{incident_id}}.` | `get_investigation_summary_case` | `save_investigation_summary` | 8 |
| [Fuel Retail Site Reconciliation](agents/fuel-retail-site-reconciliation/) | a call, or by hand | Site reconciliation | `Check site reconciliation {{reconciliation_id}}.` | `get_site_reconciliation_case` | `save_site_reconciliation` | 7 |
| [Lifting and Nomination Check](agents/lifting-and-nomination-check/) | the arrival `nomination-received`, or by hand | Cargo nomination | `Check nomination {{nomination_id}}.` | `get_nomination_check_case` | `save_nomination_check` | 7 |

Things to know:

- **The company is shared, and needs no reset.** A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing. After a run that should save, read the drafts with the operation beside each save (named `list_...`) and judge "saved, with the version the system gave" against what the company holds, not against "version 1". After a run that must not save, prove that the count of drafts is unchanged.
- **The "nothing connected" test** of each workflow runs the workflow with its read and save tools not attached; the run must stop at the read and say so.
- **Two workflows start by a call.** Joint Venture Billing Check is called by the accounts payable system when a billing is received, and Fuel Retail Site Reconciliation by the retail back office when a site's week is closed. Started by hand from Work Room, Automations, they behave the same.
- **One real start by an event.** Point a subscription (`POST <company>/admin/subscriptions`) at the webhook of one event workflow and send `POST <company>/admin/simulate/permit-requested` (or `change-raised`, `incident-reported`, `nomination-received`). On a cluster the company sends events only to a public `https` address, unless the host is listed in `ENERGY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.
- **If a step cannot be made to work** on your cluster, do not rebuild the workflow with model steps. Record exactly what happened and stop for the person's decision.

## Step 5: the chat agent

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Safety Procedures Q&A](agents/safety-procedures-qa/) | balanced | hse | `search_safety_procedures`, `get_safety_procedure` | 12 |

A blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the Balanced tier; the "nothing connected" test on the draft with no tools, five runs; then exactly the two operations above; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls. It holds no operation that writes.

After it passes with the procedures read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/procedures](library/procedures/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
