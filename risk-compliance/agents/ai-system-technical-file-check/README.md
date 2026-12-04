# AI System Technical File Check

Reads the technical file of an AI system against the headings of Schedule 4 of the simulated Meridia Artificial Intelligence Act and prepares the check, so that the system owner knows what to write before the high-risk duties apply: one row for each heading, present, partial, out of date or missing, with the document it rests on, each with the sentence of the company's privacy and AI governance system. It writes nothing in the file.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The privacy and AI governance system, when an AI system's owner asks for its technical file to be checked |
| How people meet it | Work Room, Automations, with the form; the system owner reads the result |
| Reads from | The company's privacy and AI governance system: the check as asked, the AI system inventory record, the documents of its technical file and the headings of Schedule 4, in one read |
| Changes | Saves a draft technical file check. The technical file and its documents are unchanged; nothing is written in the file. |

## What it does

- Reads the check, every time. One read gives the check as asked and what the system worked out: one standing and one sentence for each heading of Schedule 4.
- Writes one row for each heading, with the system's sentence and its standing as the mark: missing, out of date, partial or present.
- Names the document each heading rests on, with its version and date.
- Gives the day the high-risk duties of the simulated Act apply.
- Saves the technical file check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write or change a document of the file.
- Say the file is complete or the system complies.
- Accept the file.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the privacy and AI governance system's fields and sentences.
- The company's privacy and AI governance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft technical file check. For the system owner and the AI governance committee. Nothing written in the file.", a five-column table (#, Heading, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "AI System Technical File Check".
- **The form.** One field, "Technical file check": the technical file check's id.
- **What else starts it.** A webhook. When an AI system's owner asks for its technical file to be checked, the arrival `technical-file-check` calls the workflow's webhook with the technical file check's id. On the simulated company, `POST /admin/simulate/technical-file-check` makes one arrive, numbered from `RXTF-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXTF-9201`: The CV screening assistant's file: a model card and test log for 2.1, the data sheet from 2.0, nothing on oversight or risk. Proposal: for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the file.
- `RXTF-9202`: The press vision guard's file for release 3.0. Proposal: for the AI governance committee, every heading has a current document: check the file and decide whether to accept it.
- `RXTF-9203`: The credit limit model has a model card, a data sheet and an impact assessment, and no test log. Proposal: for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the file.
- `RXTF-9204`: The shift allocation model is on 1.3, but its model card is still the 1.2 one. Proposal: for the system owner, a heading of Schedule 4 has no document: write it before the committee accepts the file.
- `RXTF-9205`: The forklift collision warning's file is nearly there; the test log covers accuracy but not robustness. Proposal: for the system owner, a heading is covered only in part: complete it.
- `RXTF-9199`: the system holds no such technical file check. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The system owner writes the technical file, and the AI governance committee decides whether to accept it. The agent decides nothing, writes to no one and changes nothing.
