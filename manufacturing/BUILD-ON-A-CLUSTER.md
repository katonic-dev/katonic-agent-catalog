# Building the manufacturing pack on a cluster

This page takes you through building the pack on your own Katonic cluster: the simulated company first, then its tool connections, then the chat agent and the workflows, in the order of the agent table.

This page is written by `demo-manufacturer/tools/make_cluster_page.py` from the agent folders and the service itself. Its tables cannot drift from them: after a folder or an operation changes, run the script again.

Nothing here is secret. The address of your cluster, your sign-in and the company's key are yours: they are not in this repository and must never be put into it.

## What you need before you start

1. **A clone of this repository** and a Python with the packages of `demo-manufacturer/requirements-dev.txt`. Run the company's tests once, from `demo-manufacturer`: `pytest -q`. They prove every right answer of [SCENARIOS.md](../demo-manufacturer/SCENARIOS.md).
2. **A Katonic cluster and a sign-in on it** that may deploy an app, create agents and workflows, import tools and set tool approval policies. The person you work for signs in. An assistant never types a password, a token or a key into a sign-in page or a form of the site, and stops if one is asked for: the person pastes it.
3. **A key for the company.** Make a long random value and keep it in a file outside this repository. Never print it, and never write it into a report, a note, a message or a commit.

## Step 1: the company on the cluster

Deploy the company as the [install guide](../demo-bank/docs/install-on-katonic.md) says for the bank, with these values:

| Setting | Value |
|---|---|
| Source | this repository, branch `main` |
| Main file | `demo-manufacturer/main.py` |
| `PLANT_API_KEY` | the key, as a secret setting (the person pastes it) |
| `PLANT_TODAY` | `2026-11-30` |
| Health check | `/healthz` |

On a cluster the service does not start without the key, and it refuses `PLANT_AUTH=off`. Only the person who owns the app can deploy it again. A new deploy puts all the company's data back to the start, saved drafts included: deploy only when no test is running.

Check before going on:

- `GET <company>/health` gives `"plant_date": "2026-11-30"` and `"key_check": "on"`.
- `GET <company>/<system>/openapi.json` answers for `erp`, `qms`, `cmms`, `mes`, `ehs`.
- `GET <company>/erp/production-orders/PRO-7101` with the key gives the production order, and without the key gives 401.

## Step 2: 5 tool connections

In Control Room, Tools, import `<company>/<system>/openapi.json` once for each system the agents use (`erp`, `qms`, `cmms`, `mes`, `ehs`): authentication "API key (header)", header name `X-API-Key`, the key as its value (the person pastes it), and the access group of the team that will own the agents.

| Connection | Tools |
|---|---|
| `Tessmoor demo manufacturer: erp` | 55 |
| `Tessmoor demo manufacturer: qms` | 77 |
| `Tessmoor demo manufacturer: cmms` | 37 |
| `Tessmoor demo manufacturer: mes` | 38 |
| `Tessmoor demo manufacturer: ehs` | 9 |

A connection does not learn a new operation by itself: if a system gains one, import it again.

## Step 3: what waits for approval, before the first publish

29 tools save a draft. Each needs an "Auto-approve" row in Studio, Tool approval policies, added one tool at a time, **before** the workflow that holds it is published:

| Tool | Held by |
|---|---|
| `save_readiness_check` | Production Order Readiness Check |
| `save_non_conformance_review` | Quality Non-Conformance Review |
| `save_supplier_follow_up` | Supplier Corrective Action Follow-Up |
| `save_change_review` | Bill of Materials Change Review |
| `save_job_pack` | Maintenance Work Order Enrichment |
| `save_downtime_review` | Downtime Cause Review |
| `save_scrap_analysis` | Scrap and Rework Analysis |
| `save_batch_record_check` | Batch Record Check |
| `save_incident_review` | Safety Incident Report Review |
| `save_warranty_assessment` | Warranty Claim Assessment |
| `save_shift_handover` | Production Shift Handover |
| `save_shortage_outlook` | Component Shortage Outlook |
| `save_request_review` | Maintenance Request Review |
| `save_gauge_impact` | Gauge Calibration Failure Impact |
| `save_lot_trace` | Lot Trace and Recall Scope |
| `save_late_order_list` | Late Production Order List |
| `save_inspection_readiness` | Inspection Readiness Check |
| `save_exception_review` | Material Planning Exception Review |
| `save_completion_variance` | Production Order Completion Variance |
| `save_pattern_list` | Repeat Non-Conformance Pattern List |
| `save_part_approval_check` | Production Part Approval Check |
| `save_supplier_notice` | Supplier Non-Conformance Notice Draft |
| `save_first_article_check` | First Article Inspection Check |
| `save_substitution_check` | Alternate Component Substitution Check |
| `save_pm_report` | Preventive Maintenance Compliance Report |
| `save_repeat_failure_review` | Repeat Failure Asset Review |
| `save_debrief_draft` | Maintenance Job Debrief Draft |
| `save_warranty_trend_report` | Warranty Failure Trend Report |
| `save_declaration_gap_list` | Material Compliance Declaration Gap List |

Tools that change a record: `act_on_exception_message`, `decide_batch_release`, `decide_engineering_change`, `decide_maintenance_request`, `decide_warranty_claim`, `issue_permit_to_work`, `record_containment`, `record_days_lost`, `record_disposition`, `record_effectiveness_check`, `record_regulator_report`, `release_production_order`, `schedule_work_order`, `send_supplier_notice`. No agent and no workflow of this pack holds one, so nothing needs a "Requires approval" rule and no workflow has an approval step.

## Step 4: build and test the chat agent

Build it as a blank chat agent with its name, a description of at most 160 characters, the whole of `instructions.md` proved the same byte for byte, the tier below; the "nothing connected" test on the draft with no tools, five runs; then exactly the operations below; publish to the development environment, in the Work Room, for the team; the other tests five runs each, a new conversation every run, every reply kept word for word with its tool calls; a test passes only at five passes in a row.

| Agent | Tier | Connection | Operations to attach | Tests |
|---|---|---|---|---|
| [Plant Procedures Q&A](agents/plant-procedures-qa/) | balanced | qms | `search_plant_procedures`, `get_procedure_section` | 12 |

The `needs` block of each `agent.yaml` is the truth for the operations; this table repeats it.

### The agent that is also tried with documents

After Plant Procedures Q&A passes with the sections read as numbered records, run the same tests once more as an unpublished draft with the documents of [library/procedures](library/procedures/README.md) in a knowledge source and without the two reads. Make sure the tester is in the source's access group.

## Step 5: the 29 workflows

Each workflow agent is built once, as the fixed steps of its folder's `workflow/` (the README there gives every step, and `workflow.canvas.yaml` is the same workflow for the builder's YAML editor). Code finds the record, a Tool step reads it whole with its check worked out, code writes every row of the reply from the system's own fields and sentences, and a Tool step saves the draft. One workflow, Maintenance Job Debrief Draft, also has one model step: it reads the job's question first, a model picks the failure code and the follow-up line from closed lists, and the CMMS measures each pick before code writes a row. Staff start each from Work Room, Automations, and a clock or an arrival can start it. The table gives how each workflow starts, what its form asks, the message its Request step receives, the tools its Tool steps call and the number of its tests.

| Workflow | Starts by | Form field | Message the Request step receives | Tools | Tests |
|---|---|---|---|---|---|
| [Production Order Readiness Check](agents/production-order-readiness-check/workflow/README.md) | the arrival `order-planned`, or by hand | Production order | `Check production order {{order_id}} before release.` | erp: `get_order_readiness`, `save_readiness_check` | 10 |
| [Quality Non-Conformance Review](agents/quality-non-conformance-review/workflow/README.md) | the arrival `non-conformance-raised`, or by hand | Non-conformance report | `Review non-conformance report {{ncr_id}}.` | qms: `get_non_conformance_review`, `save_non_conformance_review` | 9 |
| [Supplier Corrective Action Follow-Up](agents/supplier-corrective-action-follow-up/workflow/README.md) | a clock (Each Monday at 07:00, once for each supplier the QMS lists with a corrective action request; each start carries the supplier's id as the value of the form's field. On 30 Nov 2026 the starts are SUP-3101 to SUP-3105), or by hand | Supplier | `Follow up the corrective action requests of supplier {{supplier_id}}.` | qms: `get_supplier_follow_up`, `save_supplier_follow_up` | 9 |
| [Bill of Materials Change Review](agents/bill-of-materials-change-review/workflow/README.md) | the arrival `engineering-change-raised`, or by hand | Engineering change | `Review engineering change {{change_id}} against the bill of materials.` | erp: `get_change_review`, `save_change_review` | 9 |
| [Maintenance Work Order Enrichment](agents/maintenance-work-order-enrichment/workflow/README.md) | the arrival `maintenance-work-order-raised`, or by hand | Maintenance work order | `Prepare the job pack for maintenance work order {{work_order_id}}.` | cmms: `get_job_pack`, `save_job_pack` | 9 |
| [Downtime Cause Review](agents/downtime-cause-review/workflow/README.md) | a clock (Each Monday at 06:00, once, for the week that ended the day before; the start carries the week, written YYYY-Wnn, as the value of the form's field. On 30 Nov 2026 the start is 2026-W48), or by hand | Week | `Review the downtime causes of week {{week}}.` | mes: `get_downtime_review`, `save_downtime_review` | 8 |
| [Scrap and Rework Analysis](agents/scrap-and-rework-analysis/workflow/README.md) | a clock (On the first day of each month at 07:00, once, for the month that ended the day before; the start carries the month, written YYYY-MM, as the value of the form's field. On 1 Dec 2026 the start is 2026-11), or by hand | Month | `Analyse the scrap and rework of {{month}}.` | mes: `get_scrap_analysis`, `save_scrap_analysis` | 8 |
| [Batch Record Check](agents/batch-record-check/workflow/README.md) | the arrival `batch-record-closed`, or by hand | Batch record | `Check batch record {{batch_record_id}}.` | mes: `get_batch_record_check`, `save_batch_record_check` | 9 |
| [Safety Incident Report Review](agents/safety-incident-report-review/workflow/README.md) | the arrival `safety-incident-reported`, or by hand | Safety incident report | `Review safety incident report {{incident_id}}.` | ehs: `get_incident_review`, `save_incident_review` | 9 |
| [Warranty Claim Assessment](agents/warranty-claim-assessment/workflow/README.md) | the arrival `warranty-claim-received`, or by hand | Warranty claim | `Assess warranty claim {{claim_id}}.` | qms: `get_warranty_assessment`, `save_warranty_assessment` | 9 |
| [Production Shift Handover](agents/production-shift-handover/workflow/README.md) | a clock (At 05:45, 13:45 and 21:45 each day, once for each plant, for the shift that is ending; each start carries the shift's id as the value of the form's field. On 30 Nov 2026 at 13:45 the starts are SFT-3101 and SFT-3103), or by hand | Shift | `Write the handover of shift {{shift_id}}.` | mes: `get_shift_handover`, `save_shift_handover` | 9 |
| [Component Shortage Outlook](agents/component-shortage-outlook/workflow/README.md) | a clock (Each working day at 06:00, once for each planning group the ERP holds; each start carries the group's id as the value of the form's field. On 30 Nov 2026 the starts are PLG-6101 to PLG-6105), or by hand | Planning group | `List the component shortages of planning group {{group_id}} for the next ten working days.` | erp: `get_shortage_outlook`, `save_shortage_outlook` | 9 |
| [Maintenance Request Review](agents/maintenance-request-review/workflow/README.md) | the arrival `maintenance-request-raised`, or by hand | Maintenance request | `Review maintenance request {{request_id}}.` | cmms: `get_request_review`, `save_request_review` | 10 |
| [Gauge Calibration Failure Impact](agents/gauge-calibration-failure-impact/workflow/README.md) | the arrival `gauge-calibration-failed`, or by hand | Calibration | `Trace the impact of calibration {{calibration_id}}.` | qms: `get_gauge_impact`, `save_gauge_impact` | 10 |
| [Lot Trace and Recall Scope](agents/lot-trace-and-recall-scope/workflow/README.md) | the arrival `lot-held-as-suspect`, or by hand | Lot | `Trace lot {{lot_id}}.` | mes: `get_lot_trace`, `save_lot_trace` | 10 |
| [Late Production Order List](agents/late-production-order-list/workflow/README.md) | a clock (Each working day at 06:30, once for each planning group the ERP holds; each start carries the group's id as the value of the form's field. On 30 Nov 2026 the starts are PLG-6101 to PLG-6105), or by hand | Planning group | `List the late production orders of planning group {{group_id}}.` | erp: `get_late_order_list`, `save_late_order_list` | 9 |
| [Inspection Readiness Check](agents/inspection-readiness-check/workflow/README.md) | the arrival `inspection-lot-created`, or by hand | Inspection lot | `Check whether inspection lot {{inspection_lot_id}} is ready.` | qms: `get_inspection_readiness`, `save_inspection_readiness` | 10 |
| [Material Planning Exception Review](agents/material-planning-exception-review/workflow/README.md) | a clock (Each working day at 06:15, once for each planning run of the night; each start carries the run's id as the value of the form's field. On 30 Nov 2026 the starts are MPR-7701 to MPR-7706), or by hand | Planning run | `Review the exception messages of planning run {{run_id}}.` | erp: `get_exception_review`, `save_exception_review` | 10 |
| [Production Order Completion Variance](agents/production-order-completion-variance/workflow/README.md) | the arrival `production-order-completed`, or by hand | Completed production order | `Check the completion variances of production order {{order_id}}.` | erp: `get_completion_variance`, `save_completion_variance` | 10 |
| [Repeat Non-Conformance Pattern List](agents/repeat-non-conformance-pattern-list/workflow/README.md) | a clock (Each Monday at 07:00, once for each quality review area; each start carries the area's id as the value of the form's field. On 30 Nov 2026 the starts are QRA-7801 to QRA-7804), or by hand | Quality review area | `List the repeat non-conformance patterns of quality review area {{area_id}}.` | qms: `get_pattern_list`, `save_pattern_list` | 8 |
| [Production Part Approval Check](agents/production-part-approval-check/workflow/README.md) | the arrival `part-approval-submitted`, or by hand | Part approval package | `Check part approval package {{package_id}}.` | qms: `get_part_approval_check`, `save_part_approval_check` | 10 |
| [Supplier Non-Conformance Notice Draft](agents/supplier-non-conformance-notice-draft/workflow/README.md) | the arrival `supplier-non-conformance-raised`, or by hand | Non-conformance report | `Draft the supplier notice for non-conformance report {{ncr_id}}.` | qms: `get_supplier_notice`, `save_supplier_notice` | 8 |
| [First Article Inspection Check](agents/first-article-inspection-check/workflow/README.md) | the arrival `first-article-submitted`, or by hand | First article report | `Check first article report {{report_id}}.` | qms: `get_first_article_check`, `save_first_article_check` | 10 |
| [Alternate Component Substitution Check](agents/alternate-component-substitution-check/workflow/README.md) | the arrival `alternate-component-proposed`, or by hand | Alternate component proposal | `Check alternate component proposal {{proposal_id}}.` | erp: `get_substitution_check`, `save_substitution_check` | 10 |
| [Preventive Maintenance Compliance Report](agents/preventive-maintenance-compliance-report/workflow/README.md) | a clock (Each Monday at 07:30, once for each maintenance report scope; each start carries the scope's id as the value of the form's field. On 30 Nov 2026 the starts are PMR-8201 to PMR-8203), or by hand | Maintenance report scope | `Prepare the preventive maintenance compliance report of scope {{scope_id}}.` | cmms: `get_pm_compliance`, `save_pm_report` | 7 |
| [Repeat Failure Asset Review](agents/repeat-failure-asset-review/workflow/README.md) | a clock (On the first working day of each month at 07:00, once for each reliability review scope; each start carries the scope's id as the value of the form's field. On 30 Nov 2026 the starts are RFR-8601 to RFR-8603), or by hand | Reliability review scope | `Review the repeat failures of reliability review scope {{scope_id}}.` | cmms: `get_repeat_failure_review`, `save_repeat_failure_review` | 7 |
| [Maintenance Job Debrief Draft](agents/maintenance-job-debrief-draft/workflow/README.md) | the arrival `maintenance-job-finished`, or by hand | Finished maintenance job | `Draft the debrief of finished maintenance job {{job_id}}.` | cmms: `get_debrief_question`, `get_job_debrief_check`, `save_debrief_draft` | 8 |
| [Warranty Failure Trend Report](agents/warranty-failure-trend-report/workflow/README.md) | a clock (On the first working day of each month at 07:00, once for each warranty trend scope; each start carries the scope's id as the value of the form's field. On 30 Nov 2026 the starts are WFT-8801 to WFT-8803), or by hand | Warranty trend scope | `Prepare the warranty failure trend report of scope {{scope_id}}.` | qms: `get_warranty_trend_report`, `save_warranty_trend_report` | 7 |
| [Material Compliance Declaration Gap List](agents/material-compliance-declaration-gap-list/workflow/README.md) | a clock (Each Monday at 06:30, once for each compliance scope; each start carries the scope's id as the value of the form's field. On 30 Nov 2026 the starts are MCG-9001 to MCG-9003), or by hand | Compliance scope | `List the declaration gaps of compliance scope {{scope_id}}.` | qms: `get_declaration_gaps`, `save_declaration_gap_list` | 7 |

Plant Procedures Q&A is a chat agent and has no workflow.

Things to know:

- **If a kind of step the folder needs cannot be made to work** (a Code step, a Tool step with named arguments), do not fall back to a chat agent behind one step. Record exactly what happened and stop for the person's decision.
- **A record the system does not hold ends the run at its read step**, with the system's own words, and nothing is saved. There is no Branch step, so every stop is a failed run.
- **The company is shared, and needs no reset.** A saved draft is not part of a record's read, so a second run does not see the first run's answer, and a save only adds a version. Do not send `POST /admin/reset` while anyone is testing. After a run that should save, read the drafts with the operation that lists them (each system has one beside each save, named `list_...`) and judge "saved, with the version the system gave" against what the company holds after the run, not against "version 1". After a run that must not save, prove that the count of drafts is unchanged.
- **What the Request step receives** when the form's field is filled in, from the builder's Test tab, from the published form and from a trigger, is recorded on the first run of each workflow: the first Code step reads the value in each shape its README names, and a shape it does not read stops the run at that step.
- **One real start by a clock and one by an event.** One workflow by its clock: record what started and when, then pause the schedule, and check after every publish that it is still paused. One event workflow by an arrival: point a subscription (`POST <company>/admin/subscriptions`) at the workflow's webhook and send the arrival named in the table, for example `POST <company>/admin/simulate/non-conformance-raised`. On a cluster the company sends events only to a public `https` address, unless the host is listed in `PLANT_WEBHOOK_HOSTS`; setting it means deploying again, which puts the data back to the start.

## What only a person does

- Signs in to the cluster, deploys or redeploys the company, and pastes the key wherever a form asks for it.
- Decides anything this page says to stop for.
