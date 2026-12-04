# Reference Code List Change Review

Reads a new version of an external code list beside the version in use, the internal code list that maps the company's own codes to it, and where each internal code is held in the warehouse, and lists against the rules DT-CL-1 to DT-CL-4 each code added, renamed and retired, with the internal codes that map to it, the rows that hold them, and the tables and dashboards that use them, each with the sentence of the company's master data hub. It changes no code list and no data.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The master data hub, when a new version of an external code list arrives |
| How people meet it | Work Room, Automations, with the form; the reference data owner reads the result |
| Reads from | The company's master data hub: the code list review as opened, with the external list's version in use and new version, the internal codes that map to it, the tables that hold them, and the tables and dashboards downstream, measured, in one read |
| Changes | Saves a draft code list change list. Every code list and every table is unchanged. |

## What it does

- Reads the code list review, every time. One read gives the review as opened (its external code list) and what the system worked out: one standing and one sentence for each code added, renamed or retired.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each retired code still in use, with the rows, tables and dashboards that use it.
- Gives each renamed code its old and new label and who uses it.
- Names each added code, with whether an internal code maps to it.
- Saves the code list change list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change a code list or data.
- Say what a retired code should become, or whether to take the new version.
- Write to a table's owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the master data hub's fields and sentences.
- The company's master data hub, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft code list change list. For the reference data owner. Not decided.", a five-column table (#, Code, What changes and who uses it, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Reference Code List Change Review".
- **The form.** One field, "Code list review": the code list review's id.
- **What else starts it.** A webhook. When a new version of an external code list arrives in the master data hub, the arrival `code-list-review` calls the workflow's webhook with the code list review's id. On the simulated company, `POST /admin/simulate/code-list-review` makes one arrive, numbered from `DTRL-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTRL-601`: Visit outcomes: no access dropped while visits still hold it, parts ordered renamed, a cancellation code added. Proposal: for the reference data owner, decide what each retired code still in use becomes before the new version is taken.
- `DTRL-602`: Customer segments: a public body segment added. Proposal: for the reference data owner, take or hold the new version from the changes listed.
- `DTRL-603`: Account classes: suspense dropped, unused, and expense renamed. Proposal: for the reference data owner, take or hold the new version from the changes listed.
- `DTRL-499`: the system holds no such code list review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The reference data owner decides whether and when the new version is taken and what a retired code in use becomes. The agent decides nothing, writes to no one and changes nothing.
