# Schema Change Notice

Reads an approved schema change and the consumers it breaks, by the impact rules of the schema changes, and drafts the notice against the rules DT-CN-1 to DT-CN-4: what changes, who approved it and the day it takes effect; each table, dashboard and model feature that breaks, with its owner and its use; and how a consumer migrates, as the change owner wrote it, each with the sentence of the company's pipelines and data quality system. It sends nothing and applies no change.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The pipelines and data quality system, when a schema change is approved and its notice is to be drafted |
| How people meet it | Work Room, Automations, with the form; the change owner reads the result |
| Reads from | The company's pipelines and data quality system: the change notice as held, with its approved schema change, the consumers it breaks by the column-level lineage of the data catalogue, their owners and use, and how a consumer migrates, measured, in one read |
| Changes | Saves a draft schema change notice. No notice is sent and the change is not applied. |

## What it does

- Reads the change notice, every time. One read gives the notice as held (its approved change, when it takes effect and the migration on file) and what the system worked out: one standing and one sentence for the change, each consumer that breaks and the migration.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Gives what changes, who approved it and the day it takes effect.
- Lists each table, dashboard and model feature that breaks, with its owner or that none is on file.
- Gives how a consumer migrates, or that no way is on file.
- Saves the schema change notice as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a notice or apply a change.
- Write a way to migrate the records do not hold.
- Write to a consumer's owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the pipelines and data quality system's fields and sentences.
- The company's pipelines and data quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft schema change notice. For the change owner. Not sent.", a five-column table (#, Part of the notice, What it says, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Schema Change Notice".
- **The form.** One field, "Change notice": the change notice's id.
- **What else starts it.** A webhook. When a schema change is approved and its notice is to be drafted, the arrival `change-notice` calls the workflow's webhook with the change notice's id. On the simulated company, `POST /admin/simulate/change-notice` makes one arrive, numbered from `DTCN-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTCN-701`: A column of daily revenue renamed, read by one dashboard. Proposal: for the change owner, edit and send the notice to the owners listed.
- `DTCN-702`: A customer column dropped that a model reads, with nothing written on how to migrate. Proposal: for the change owner, write how a consumer migrates before the notice is sent.
- `DTCN-703`: The week column of visit performance becomes a date, read by two dashboards, one with no owner. Proposal: for the change owner, name an owner for each consumer with none before the notice is sent.
- `DTCN-499`: the system holds no such change notice. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The change owner edits the notice and sends it to the owners listed. The agent decides nothing, writes to no one and changes nothing.
