# Schema Change Impact Report

Reads a proposed change to a column of a table and lists every downstream asset by the column-level lineage of the data catalogue, so that the change approver decides from a complete picture: each table, dashboard and model feature with whether it breaks, because it reads the column or a table that breaks, its owner and how often it was used over the last 30 days, each with the sentence of the company's pipelines and data quality system. It applies no change and tells no owner.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when a change to a table's schema is proposed |
| How people meet it | Work Room, Automations, with the form; the change approver reads the result |
| Reads from | The company's pipelines and data quality system: the schema change as proposed, the column-level lineage of the data catalogue and the use of each asset over the last 30 days, with the impact the system worked out, in one read |
| Changes | Saves a draft schema change impact report. The change, the table and its readers are unchanged; nothing is applied and no one is told. |

## What it does

- Reads the schema change, every time. One read gives the change as proposed (the table, the column, the change and who proposed it) and what the system worked out: one standing and one sentence for each downstream asset.
- Writes one row for each downstream asset, with the system's sentence and its standing as the mark: breaks, owner missing or unaffected. It adds no asset of its own.
- Follows the changed column through every table that carries it on, and every asset of a table that breaks.
- Gives each asset's owner and how often it was used over the last 30 days, in queries, views or scoring runs.
- Marks an asset that breaks with no owner on file for the change approver.
- Saves the schema change impact report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Apply the change, or change a table, a dashboard or a model.
- Tell an owner anything.
- Name an owner for an asset that has none.
- Say an asset is safe because it is little used.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft schema change impact report. For the change approver. Not issued.", a five-column table (#, Asset, What the lineage shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Schema Change Impact Report".
- **The form.** One field, "Schema change": the schema change's id.
- **What else starts it.** A webhook. When the pipelines and data quality system records a proposed change to a table's schema, the arrival `schema-change` calls the workflow's webhook with the schema change's id. On the simulated company, `POST /admin/simulate/schema-change` makes one arrive, numbered from `DTS-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTS-601`: Dropping the channel column of the orders table: a table, two dashboards and a forecast feature break. Proposal: for the change approver, weigh the change against the assets that break and their owners.
- `DTS-602`: Renaming the outcome column of service visits: a dashboard with no owner on file breaks. Proposal: for the change approver, an asset that breaks has no owner on file: name one before the change is approved.
- `DTS-603`: Changing the amount column of the ledger to text: the month-end balances and their dashboard break. Proposal: for the change approver, weigh the change against the assets that break and their owners.
- `DTS-604`: Dropping the segment column of the customers table, which no asset reads: nothing breaks. Proposal: for the change approver, no downstream asset reads the changed column.
- `DTS-499`: the system holds no such schema change. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The change approver decides whether the change goes ahead, and when, and names an owner where an asset that breaks has none. The agent decides nothing, writes to no one and changes nothing.
