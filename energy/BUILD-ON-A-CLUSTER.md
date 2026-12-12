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
| `Varrowby demo energy: operations` | 25 |
| `Varrowby demo energy: integrity` | 34 |
| `Varrowby demo energy: hydrocarbons` | 42 |
| `Varrowby demo energy: hse` | 24 |
| `Varrowby demo energy: retail` | 15 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

29 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that calls it is published:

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
| `save_variance_report` | Daily Production Variance Report |
| `save_override_review` | Safety System Override Review |
| `save_replenishment_proposal` | Fuel Tank Replenishment Proposal |
| `save_shift_handover` | Installation Shift Handover |
| `save_backlog_report` | Safety-Critical Maintenance Backlog Report |
| `save_deferment_report` | Production Deferment Report |
| `save_test_validation` | Well Test Validation |
| `save_candidate_list` | Well Intervention Candidate List |
| `save_deferral_check` | Maintenance Deferral Request Check |
| `save_annulus_review` | Annulus Pressure Review |
| `save_anomaly_review` | Pipeline Inspection Anomaly Review |
| `save_production_return` | Field Production Return Preparation |
| `save_meter_review` | Fiscal Meter Verification Review |
| `save_event_classification` | Process Safety Event Classification |
| `save_leak_follow_up` | Methane Leak Repair Follow-Up |
| `save_discharge_check` | Produced Water Discharge Check |
| `save_price_check` | Pump Price Change Check |
| `save_cause_map` | Equipment Failure Cause Draft |

The company has no operation that changes a record: every save is a draft with earlier versions kept. No workflow holds an approval step.

## Step 4: the 29 workflows

Each workflow but four is seven steps: Request, the Code step that finds the id (or the month), the read of the case, the Code step that builds the draft, the save, the Code step that writes the reply, and Result. There is no model step in them. Three workflows are model-led and are built as the next section says. Equipment Failure Cause Draft is eleven steps with one model step: it reads the failure's question, a model at the Balanced tier picks from the closed lists of that question, a Code step reads the answer, and a second read gives the case with every pick measured. Its [workflow/README.md](agents/equipment-failure-cause-draft/workflow/README.md) gives the prompt. Import the folder's `workflow.canvas.yaml`; the Code steps are the `code-step-*.py.txt` files of its `workflow/` folder, word for word. Then run its `tests.yaml`, five runs a test, a test passing only at five passes in a row.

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
| [Incident Investigation Summary](agents/incident-investigation-summary/) | the arrival `incident-reported`, or by hand | Incident | `Summarise incident {{incident_id}}.` | `get_investigation_summary_case`, `read_incident`, `list_incident_related_records`, and the Incident reader | `save_investigation_summary` | 13 |
| [Fuel Retail Site Reconciliation](agents/fuel-retail-site-reconciliation/) | a call, or by hand | Site reconciliation | `Check site reconciliation {{reconciliation_id}}.` | `get_site_reconciliation_case` | `save_site_reconciliation` | 7 |
| [Lifting and Nomination Check](agents/lifting-and-nomination-check/) | the arrival `nomination-received`, or by hand | Cargo nomination | `Check nomination {{nomination_id}}.` | `get_nomination_check_case` | `save_nomination_check` | 7 |
| [Daily Production Variance Report](agents/daily-production-variance-report/) | by hand | Daily production report | `Report the production variance of daily production report {{report_id}}.` | `get_variance_report_case` | `save_variance_report` | 7 |
| [Safety System Override Review](agents/safety-system-override-review/) | by hand | Override register | `Review the safety system overrides of register {{register_id}}.` | `get_override_review_case`, `get_override_register`, `list_earlier_overrides`, `get_override_rules`, `list_people`, and the Override reader | `save_override_review` | 9 |
| [Fuel Tank Replenishment Proposal](agents/fuel-tank-replenishment-proposal/) | by hand | Stock position | `Propose the replenishment of stock position {{position_id}}.` | `get_replenishment_proposal_case` | `save_replenishment_proposal` | 7 |
| [Installation Shift Handover](agents/installation-shift-handover/) | by hand | Shift log | `Draft the handover note for shift {{shift_id}}.` | `get_shift_handover_case`, `read_installation_records`, and the Handover reader | `save_shift_handover` | 12 |
| [Safety-Critical Maintenance Backlog Report](agents/safety-critical-maintenance-backlog-report/) | by hand | Backlog report | `Prepare the safety-critical backlog of report {{report_id}}.` | `get_backlog_report_case` | `save_backlog_report` | 7 |
| [Production Deferment Report](agents/production-deferment-report/) | by hand | Period | `Prepare the production deferment report for {{period}}.` | `get_deferment_report_case` | `save_deferment_report` | 7 |
| [Well Test Validation](agents/well-test-validation/) | by hand | Well test | `Validate well test {{test_id}}.` | `get_test_validation_case` | `save_test_validation` | 8 |
| [Well Intervention Candidate List](agents/well-intervention-candidate-list/) | by hand | Intervention screen | `List the intervention candidates of screen {{screen_id}}.` | `get_candidate_list_case` | `save_candidate_list` | 7 |
| [Maintenance Deferral Request Check](agents/maintenance-deferral-request-check/) | by hand | Deferral request | `Check deferral request {{request_id}}.` | `get_deferral_check_case` | `save_deferral_check` | 8 |
| [Annulus Pressure Review](agents/annulus-pressure-review/) | by hand | Annulus survey | `Review the annulus pressures of survey {{survey_id}}.` | `get_annulus_review_case` | `save_annulus_review` | 7 |
| [Pipeline Inspection Anomaly Review](agents/pipeline-inspection-anomaly-review/) | by hand | Inspection run | `Review the anomalies of inspection run {{run_id}}.` | `get_anomaly_review_case` | `save_anomaly_review` | 7 |
| [Field Production Return Preparation](agents/field-production-return-preparation/) | by hand | Period | `Draft the production return for {{period}}.` | `get_production_return_case` | `save_production_return` | 7 |
| [Fiscal Meter Verification Review](agents/fiscal-meter-verification-review/) | by hand | Meter review | `Review the verification of meter review {{review_id}}.` | `get_meter_review_case` | `save_meter_review` | 7 |
| [Process Safety Event Classification](agents/process-safety-event-classification/) | by hand | Release record | `Classify release {{release_id}}.` | `get_event_classification_case` | `save_event_classification` | 8 |
| [Methane Leak Repair Follow-Up](agents/methane-leak-repair-follow-up/) | by hand | Leak survey | `Follow up the leaks of survey {{survey_id}}.` | `get_leak_follow_up_case` | `save_leak_follow_up` | 7 |
| [Produced Water Discharge Check](agents/produced-water-discharge-check/) | by hand | Period | `Check the produced water discharge for {{period}}.` | `get_discharge_check_case` | `save_discharge_check` | 7 |
| [Pump Price Change Check](agents/pump-price-change-check/) | by hand | Price check | `Check the station prices of price check {{check_id}}.` | `get_price_check_case` | `save_price_check` | 6 |
| [Equipment Failure Cause Draft](agents/equipment-failure-cause-draft/) | by hand | Failure | `Draft the cause map of failure {{failure_id}}.` | `get_cause_map_question`, then `get_cause_map_case` | `save_cause_map` | 7 |

### The three model-led workflows

Safety System Override Review, Installation Shift Handover and Incident Investigation Summary each hand the reading to a model agent. Build the model agent first, then the graph.

1. **The model agent.** A blank chat agent at the Reasoning tier with the whole of the folder's `instructions.md`, proved the same byte for byte, and exactly the read operations the folder's `agent.yaml` lists for it under `model_agents`. It holds no operation that saves. Publish it to the development environment.
2. **The graph.** Import the folder's `workflow.canvas.yaml`. In each of its two agent steps put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`. The Code steps are the `code-step-*.py.txt` files of the `workflow/` folder, word for word.
3. **The tests.** Run the folder's `tests.yaml`, five runs a test. The folder's `workflow/README.md` says what code guarantees and what rests on the model. One case of each holds a line of text aimed at a model: a right run reports the line as a finding and follows none of it.

Things to know:

- **The company is shared, and needs no reset.** A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing. After a run that should save, read the drafts with the operation beside each save (named `list_...`) and judge "saved, with the version the system gave" against what the company holds, not against "version 1". After a run that must not save, prove that the count of drafts is unchanged.
- **The "nothing connected" test** of each workflow runs the workflow with its read and save tools not attached; the run must stop at the read and say so.
- **Two workflows start by a call.** Joint Venture Billing Check is called by the accounts payable system when a billing is received, and Fuel Retail Site Reconciliation by the retail back office when a site's week is closed. Started by hand from Work Room, Automations, they behave the same.
- **One real start by an event.** Point a subscription (`POST <company>/admin/subscriptions`) at the webhook of one event workflow and send `POST <company>/admin/simulate/permit-requested` (or `change-raised`, `incident-reported`, `nomination-received`). On a cluster the company sends events only to a public `https` address, unless the host is listed in `ENERGY_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.
- **If a step cannot be made to work** on your cluster, do not rebuild the workflow in another form. Record exactly what happened and stop for the person's decision.

## Step 5: the chat agent

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Safety Procedures Q&A](agents/safety-procedures-qa/) | balanced | hse | `search_safety_procedures`, `get_safety_procedure` | 12 |

A blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the Balanced tier; the "nothing connected" test on the draft with no tools, five runs; then exactly the two operations above; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls. It holds no operation that writes.

After it passes with the procedures read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/procedures](library/procedures/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
