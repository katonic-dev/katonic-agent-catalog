# AI agents for manufacturing: 30 examples with tests

Thirty AI agent examples for a manufacturer: quality non-conformance review, downtime causes, maintenance work orders and preventive maintenance, component shortages, production order readiness, warranty claims, lot trace and recall scope and more.

A discrete manufacturer can build them on the Katonic platform. They are specified against one simulated company, Tessmoor Components: a maker of centrifugal pumps and gate valves with two plants in the simulated country Meridia, Ostler Lane Works in Tallowby (housing machining, pump assembly, test and paint) and Fenmarch Works in Marlow Reach (seal compound mixing and moulding, valve assembly). It plans and releases production orders, inspects what it makes, raises non-conformances and corrective actions with its suppliers, maintains its machines, runs batches against master records, records downtime, scrap and safety incidents, and answers warranty claims.

The simulated company's systems run with their tests in [demo-manufacturer](../demo-manufacturer/README.md), and the plant procedures are in [library/procedures](library/procedures/README.md) as documents for a knowledge source. [BUILD-ON-A-CLUSTER.md](BUILD-ON-A-CLUSTER.md) takes you through the build.

Every agent follows one rule: it prepares the work, and a named planner, engineer, supervisor or manager decides. No agent releases or reschedules an order, dispositions a non-conformance, accepts or rejects a supplier's answer, approves an engineering change, schedules maintenance or issues a permit, releases a batch, classifies an incident for the record or reports it, accepts or rejects a warranty claim, or signs a handover.

## Four things to know before you read the table

- **Thirty agents across the plant.** Planning and materials, production, quality, supplier quality, engineering and product data, maintenance, product compliance and after-sales, health and safety, and the plant procedures, each agent one job a person in the plant does today.
- **A workflow agent is a workflow of fixed steps.** Code finds the record, a Tool step reads it whole with its check worked out, code writes every row of the reply from the system's own fields and sentences, and a Tool step saves the draft. No model writes the reply. One workflow, Maintenance Job Debrief Draft, has one model step on the technician's free-text notes: the model picks a failure code and the follow-up line from closed lists, the CMMS measures each pick, and code still writes every row. Each folder's `workflow/README.md` gives the steps, and `workflow.canvas.yaml` is the same workflow for the builder's YAML editor.
- **The system does the sums.** Quantities short, calibration dates against a start day, minutes of downtime, scrap rates against an allowance, readings against their range, days since a ship date and working days to a due date come from the company's systems as figures. The agent's work is the reading.
- **The systems are the ones a manufacturer runs.** The ERP (planning and master data), the QMS (quality management), the CMMS (maintenance management), the MES (manufacturing execution) and the EHS system (environment, health and safety). The simulated company claims no conformance to any standard.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| 1 | [Production Order Readiness Check](agents/production-order-readiness-check/) | Before release, checks a production order's materials, tooling, routing and labour, and lists what is not ready | Workflow, event-triggered | Work Room, Automations |
| 2 | [Quality Non-Conformance Review](agents/quality-non-conformance-review/) | Reads a non-conformance report against the specification, gauges and inspection records, and drafts the disposition paper | Workflow, event-triggered | Work Room, Automations |
| 3 | [Supplier Corrective Action Follow-Up](agents/supplier-corrective-action-follow-up/) | Reads a supplier's open corrective action requests, and lists the overdue and the answered but unverified | Workflow, scheduled | Work Room, Automations |
| 4 | [Bill of Materials Change Review](agents/bill-of-materials-change-review/) | Reads an engineering change against the bill of materials, the open orders and the stock, and lists what it affects | Workflow, event-triggered | Work Room, Automations |
| 5 | [Maintenance Work Order Enrichment](agents/maintenance-work-order-enrichment/) | Reads a maintenance work order with the asset's history, parts and permits, and drafts the job pack | Workflow, event-triggered | Work Room, Automations |
| 6 | [Downtime Cause Review](agents/downtime-cause-review/) | Reviews a week's stoppages cause by cause on each line against the limit, and drafts the review | Workflow, scheduled | Work Room, Automations |
| 7 | [Scrap and Rework Analysis](agents/scrap-and-rework-analysis/) | Analyses a month's scrap and rework work centre by work centre against each target, and drafts the analysis | Workflow, scheduled | Work Room, Automations |
| 8 | [Batch Record Check](agents/batch-record-check/) | Checks a closed batch record's signatures, material lots and test results, and drafts the check for release review | Workflow, event-triggered | Work Room, Automations |
| 9 | [Safety Incident Report Review](agents/safety-incident-report-review/) | Reviews a safety incident report for timeliness, whether it is reportable and by when, statements and actions, and drafts the review | Workflow, event-triggered | Work Room, Automations |
| 10 | [Warranty Claim Assessment](agents/warranty-claim-assessment/) | Assesses a warranty claim against the warranty, the claim period, commissioning and non-conformances on the build, and drafts the assessment | Workflow, event-triggered | Work Room, Automations |
| 11 | [Production Shift Handover](agents/production-shift-handover/) | Writes a shift's handover: each line against plan, lines stopped and open quality holds, as a draft for the next shift | Workflow, scheduled | Work Room, Automations |
| 12 | [Plant Procedures Q&A](agents/plant-procedures-qa/) | Answers a question from the numbered sections of the plant procedures, with the section cited; never judges a case | Conversational, answering | Chat |
| 13 | [Component Shortage Outlook](agents/component-shortage-outlook/) | Each working day, lists for a planning group each component short for the orders starting in the next ten working days, with the orders it holds up and the earliest supply | Workflow, scheduled | Work Room, Automations |
| 14 | [Maintenance Request Review](agents/maintenance-request-review/) | When a maintenance request is raised, checks its asset, details, possible duplicates and history, and proposes a priority for the maintenance planner | Workflow, event-triggered | Work Room, Automations |
| 15 | [Gauge Calibration Failure Impact](agents/gauge-calibration-failure-impact/) | When a gauge fails its calibration, lists every inspection taken with it since its last good calibration, the lots those inspections passed and the units shipped from them | Workflow, event-triggered | Work Room, Automations |
| 16 | [Lot Trace and Recall Scope](agents/lot-trace-and-recall-scope/) | When a lot is held as suspect, traces it through the lots made from it to the stock left, the units in the plants and the units shipped to each customer | Workflow, event-triggered | Work Room, Automations |
| 17 | [Late Production Order List](agents/late-production-order-list/) | Each working day, lists for a planning group each started order late or likely late against its due day, with the operation behind and the customer order affected | Workflow, scheduled | Work Room, Automations |
| 18 | [Inspection Readiness Check](agents/inspection-readiness-check/) | When an inspection lot is created, checks its plan, specification revisions, gauge calibration dates and the inspector's authorisation, and lists what is not ready | Workflow, event-triggered | Work Room, Automations |
| 19 | [Material Planning Exception Review](agents/material-planning-exception-review/) | Each working day, sets out one planner's exception messages from the night's planning run, grouped by item, with whether each still stands and the figures behind it | Workflow, scheduled | Work Room, Automations |
| 20 | [Production Order Completion Variance](agents/production-order-completion-variance/) | When a production order is completed, lists each material, labour and yield variance over its tolerance and each missing confirmation against the standards | Workflow, event-triggered | Work Room, Automations |
| 21 | [Repeat Non-Conformance Pattern List](agents/repeat-non-conformance-pattern-list/) | Each week, lists for a quality review area each repeat of the last 90 days by characteristic, work centre and supplier over the count the rules set, as a corrective action to propose with its reports | Workflow, scheduled | Work Room, Automations |
| 22 | [Production Part Approval Check](agents/production-part-approval-check/) | When a supplier submits a part approval package, lists each element its submission level requires as present, missing or failing against the drawing: dimensions, material results, capability, control plan | Workflow, event-triggered | Work Room, Automations |
| 23 | [Supplier Non-Conformance Notice Draft](agents/supplier-non-conformance-notice-draft/) | When a non-conformance report caused by supplier material is raised, drafts the notice and corrective action request to the supplier with the lot, measurements, quantities and cost as evidence | Workflow, event-triggered | Work Room, Automations |
| 24 | [First Article Inspection Check](agents/first-article-inspection-check/) | When a first article report is submitted, lists each characteristic of the drawing as in tolerance, out of tolerance or not measured, with the drawing revision checked | Workflow, event-triggered | Work Room, Automations |
| 25 | [Alternate Component Substitution Check](agents/alternate-component-substitution-check/) | When an alternate component is proposed, lists its approvals and the assemblies, open orders and stock the substitution touches | Workflow, event-triggered | Work Room, Automations |
| 26 | [Preventive Maintenance Compliance Report](agents/preventive-maintenance-compliance-report/) | Each week, reports preventive maintenance compliance by line against the target, with the backlog and each overdue task on a critical asset | Workflow, scheduled | Work Room, Automations |
| 27 | [Repeat Failure Asset Review](agents/repeat-failure-asset-review/) | Each month, lists the assets with repeated failures of one code in the last 12 months, with the time between them, the downtime and the cost | Workflow, scheduled | Work Room, Automations |
| 28 | [Maintenance Job Debrief Draft](agents/maintenance-job-debrief-draft/) | When a maintenance job is finished, drafts the completion record with a failure code from the code list and the follow-up work noted, each pick measured by the CMMS, with the parts and labour set against the plan | Workflow with one model step, event-triggered | Work Room, Automations |
| 29 | [Warranty Failure Trend Report](agents/warranty-failure-trend-report/) | Each month, reports the warranty claims of one finished item by failed component and build lot, with each one over its threshold and the claims behind it | Workflow, scheduled | Work Room, Automations |
| 30 | [Material Compliance Declaration Gap List](agents/material-compliance-declaration-gap-list/) | Each week, lists the finished items with a substance declaration missing, expired, failing or incomplete, with the component and declaration behind each | Workflow, scheduled | Work Room, Automations |

Every agent in the catalog, across all packs: [all agents](../docs/all-agents.md).

## How an agent reaches the company's systems

1. **An imported API.** The company gives the platform the OpenAPI file of an API it already runs, and each operation becomes a tool.
2. **An MCP server** from the Catalog, running inside the company's own cluster.
3. **A knowledge source.** Procedures, work instructions and policies, indexed with each reader's permissions kept.
4. **A file the user uploads** in the conversation.

To try an agent before your own systems are connected, the simulated company in [`demo-manufacturer/`](../demo-manufacturer/README.md) offers the first two routes, and its [scenario list](../demo-manufacturer/SCENARIOS.md) gives the right answer for every case.

## Simulated data

Tessmoor Components does not exist. Every plant, person, item, order, supplier, customer, asset, batch, incident and record of it in this repository is simulated, and is labelled as simulated where it appears. No standard, regulator, product or supplier in this pack is real.
