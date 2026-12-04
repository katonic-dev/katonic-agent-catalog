# Training Data Datasheet

Reads a datasheet request for one training data set and drafts its datasheet against the rules DT-DH-1 to DT-DH-7: the permitted uses, the rows, period, tables and columns, how the data was collected, the known gaps, the columns the data catalogue's classification register holds as personal, and the owner, each with the sentence of the company's model operations system, and each field the records lack marked blank. It publishes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The model operations system, when a datasheet is requested for a training data set |
| How people meet it | Work Room, Automations, with the form; the data set owner reads the result |
| Reads from | The company's model operations system: the datasheet request as opened, with the training data set, the registry entries that use it and the classification register, filled field by field, in one read |
| Changes | Saves a draft training data datasheet. The training data set and every table are unchanged; no datasheet is published. |

## What it does

- Reads the datasheet request, every time. One read gives the request as opened (its training data set) and what the system worked out: one standing and one sentence for each field of the datasheet.
- Writes one row for each field, in the system's order, with the system's sentence and its standing as the mark.
- Names each column the classification register holds as personal.
- Marks each field the records lack as blank.
- Saves the training data datasheet as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Publish a datasheet or fill a blank field.
- Change a training data set.
- Name a column as personal that the register does not hold as personal.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the model operations system's fields and sentences.
- The company's model operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft training data datasheet. For the data set owner. Not published.", a five-column table (#, Field, What the records hold, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Training Data Datasheet".
- **The form.** One field, "Datasheet request": the datasheet request's id.
- **What else starts it.** A webhook. When the model operations system opens a datasheet request for a training data set, the arrival `datasheet-request` calls the workflow's webhook with the datasheet request's id. On the simulated company, `POST /admin/simulate/datasheet-request` makes one arrive, numbered from `DTDH-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTDH-601`: The delivered orders set: no permitted uses or known gaps written, and an email column. Proposal: for the data set owner, fill each blank field before the datasheet is published.
- `DTDH-602`: The service visits set: how it was collected is not written down. Proposal: for the data set owner, fill each blank field before the datasheet is published.
- `DTDH-603`: The stock cover history set, with every field written down. Proposal: for the data set owner, read the datasheet and publish it.
- `DTDH-499`: the system holds no such datasheet request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data set owner fills each blank field and publishes the datasheet. The agent decides nothing, writes to no one and changes nothing.
