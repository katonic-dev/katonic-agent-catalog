# Conflicting Metric Check

Reads every place a domain's metrics are worked out and lists, against the rules DT-MC-1 to DT-MC-3, each name worked out more than one way, each logic shown under more than one name, and each name that is consistent, so that the governance office rules from a complete picture: every use, in the semantic layer, a dashboard or a transformation, with its logic and its owner, each with the sentence of the company's reporting and metrics system. It renames and changes no metric.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when the monthly metric conflict scan of a domain is opened |
| How people meet it | Work Room, Automations, with the form; the governance office reads the result |
| Reads from | The company's reporting and metrics system: the conflict scan as opened, with every use of a metric in its domain (the semantic layer, dashboards and transformations), its logic and its owner, measured, in one read |
| Changes | Saves a draft metric conflict list. Every metric, dashboard and transformation is unchanged; nothing is renamed. |

## What it does

- Reads the conflict scan, every time. One read gives the scan as opened (its domain) and what the system worked out: one standing and one sentence for each name clash, each duplicated logic and each consistent name.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each metric name worked out with more than one logic, with every logic, use and owner.
- Names each logic shown under more than one name, with every name, use and owner.
- Treats names that differ only in capitals or spaces as one name.
- Saves the metric conflict list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Rename, change or retire a metric, a dashboard or a transformation.
- Say which logic or which name is right.
- Write to an owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the reporting and metrics system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft metric conflict list. For the governance office. Not ruled.", a five-column table (#, Metric, What the uses show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Conflicting Metric Check".
- **The form.** One field, "Conflict scan": the conflict scan's id.
- **What else starts it.** A webhook. When the reporting and metrics system opens the monthly metric conflict scan of a domain, the arrival `conflict-scan` calls the workflow's webhook with the conflict scan's id. On the simulated company, `POST /admin/simulate/conflict-scan` makes one arrive, numbered from `DTMC-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTMC-601`: The sales domain: net revenue worked out two ways, the same logic shown as sales, and orders spelled two ways. Proposal: for the governance office, rule which logic each clashing name takes; the owners of the others align or rename.
- `DTMC-602`: The service domain: a league table averages the fix rate the definition weights by visits. Proposal: for the governance office, rule which logic each clashing name takes; the owners of the others align or rename.
- `DTMC-603`: The operations domain: days of cover worked out one way everywhere. Proposal: for the governance office, nothing to rule: every name has one logic and every logic one name.
- `DTMC-499`: the system holds no such conflict scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The governance office rules which logic each clashing name takes and which name each duplicated logic takes, and the owners align. The agent decides nothing, writes to no one and changes nothing.
