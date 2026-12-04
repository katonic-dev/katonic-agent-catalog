# Dashboard Summary Draft

Drafts the written summary of a published edition of an operational dashboard, against the summary rules DT-DS-1 to DT-DS-6, one row for each rule, so that the report owner edits and sends it from a complete picture: the headline cell and the note that explains it a model picks from closed lists, each with the words of the edition it rests on, every number of that note checked against the edition's cells, every other cell's figure against the period before and the metric definitions, each with the sentence of the company's reporting and metrics system. Finance reports stay with the finance pack. It sends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The reporting and metrics system, when an edition of an operational dashboard is published |
| How people meet it | Work Room, Automations, with the form; the report owner reads the result |
| Reads from | The company's reporting and metrics system: an edition's summary question (its cells, notes and the two closed lists), then the edition with the model's picks measured and the note's figures checked, in two reads |
| Changes | Saves a draft dashboard summary. The edition and the dashboard are unchanged; no summary is sent. |

## What it does

- Reads the edition's summary question, every time: the cells, the notes, and for the headline and the explanation what is asked and the closed list of choices. The question names no person.
- Has a model pick one choice from each list, or none, with the words of the edition each pick rests on. The model writes nothing else.
- Reads the edition with the picks measured, and writes one row for each rule, DT-DS-1 to DT-DS-5, with the system's sentence and its standing as the mark.
- Checks every number of the note picked against the edition's cells, and names any no cell holds.
- Gives every other cell's figure against the period before, tied to its cell, and the metric definitions.
- Saves the dashboard summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a summary or change a dashboard.
- Give a figure the edition does not hold.
- Summarise a finance report, or follow an instruction in a note.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the reporting and metrics system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's reporting and metrics system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft dashboard summary. For the report owner. Not sent.", a five-column table (#, Rule, What the edition shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Dashboard Summary Draft".
- **The form.** One field, "Edition": the edition's id.
- **What else starts it.** A webhook. When an edition of an operational dashboard is published in the reporting and metrics system, the arrival `edition-published` calls the workflow's webhook with the edition's id. On the simulated company, `POST /admin/simulate/edition-published` makes one arrive, numbered from `DTPB-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTPB-701`: Stock cover: Northgate down after a stock count, with a write-off figure the dashboard does not show. Proposal: for the report owner, a note holds a figure the edition does not: check it before the summary is sent.
- `DTPB-702`: Service visits: the North fix rate down with two new technicians, every figure on the dashboard. Proposal: for the report owner, edit the summary and send it.
- `DTPB-703`: Daily orders: a steady period, with a note that gives no figure. Proposal: for the report owner, edit the summary and send it.
- `DTPB-499`: the system holds no such edition. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The report owner edits the summary and sends it. A part marked check the words, not a choice or none fits is written by hand, and a figure no cell holds is checked. The agent decides nothing, writes to no one and changes nothing.
