# Model Record Draft

Reads a model record request with the registry entry of one model version and drafts its model record against the rules DT-MR-1 to DT-MR-6: the intended use, the training data set with its rows, period, tables and owner, the metrics of each segment the version is expected to serve, the limits and the owner, each from the registry with the sentence of the company's model operations system, and each field the registry lacks marked blank. It signs no record and fills no blank.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The model operations system, when a model record is requested for a model version |
| How people meet it | Work Room, Automations, with the form; the model owner reads the result |
| Reads from | The company's model operations system: the model record request as opened, with the registry entry, its training data set and its evaluations by segment, filled field by field, in one read |
| Changes | Saves a draft model record. The registry and the model are unchanged; no record is signed. |

## What it does

- Reads the model record request, every time. One read gives the request as opened (its registry entry) and what the system worked out: one standing and one sentence for each field of the record.
- Writes one row for each field, in the system's order, with the system's sentence and its standing as the mark.
- Gives the training data set with its rows, period, tables and owner.
- Gives one metrics row for each expected segment, and names each segment with no evaluation on file.
- Marks each field the registry lacks as blank.
- Saves the model record as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Sign a model record or fill a blank field.
- Change the registry.
- Give a measure for a segment with no evaluation on file.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the model operations system's fields and sentences.
- The company's model operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft model record. For the model owner. Not signed.", a five-column table (#, Field, What the registry holds, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Model Record Draft".
- **The form.** One field, "Model record request": the model record request's id.
- **What else starts it.** A webhook. When the model operations system opens a model record request for a model version, the arrival `model-record` calls the workflow's webhook with the model record request's id. On the simulated company, `POST /admin/simulate/model-record` makes one arrive, numbered from `DTMD-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTMD-701`: The late delivery risk model v2: limits missing and the trade segment never evaluated. Proposal: for the model owner, fill each blank field before signing the record.
- `DTMD-702`: The service visit duration model v1, with no intended use in the registry. Proposal: for the model owner, fill each blank field before signing the record.
- `DTMD-703`: The weekly demand forecast v4, with every field in the registry. Proposal: for the model owner, read the record and sign it.
- `DTMD-499`: the system holds no such model record request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The model owner fills each blank field and signs the record. The agent decides nothing, writes to no one and changes nothing.
