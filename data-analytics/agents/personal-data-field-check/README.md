# Personal Data Field Check

Reads the column names and a few sampled values of each column of a new or changed table, and the classification register of the data catalogue, and lists against the rules DT-PD-1 to DT-PD-4 each column that matches a personal data pattern (a person's name or a date of birth by its name; an email address, a phone number or a staff number by every sampled value) but is not classified as personal, each that is, and each that matches no pattern, each with the sentence of the company's data warehouse. It classifies no column and changes no register.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data warehouse, when a new or changed table has been scanned |
| How people meet it | Work Room, Automations, with the form; the privacy steward reads the result |
| Reads from | The company's data warehouse: the field scan as made, with each column of the table and a few sampled values, measured against the personal data patterns and the classification register, in one read |
| Changes | Saves a draft personal data field check. No column is classified and the register is unchanged. |

## What it does

- Reads the field scan, every time. One read gives the scan as made (its table and why it was scanned) and what the system worked out: one standing and one sentence for each column.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Names each column that matches a pattern but is not classified, with the pattern and how it matched.
- Names a column the register does not hold as new.
- Names each other column as classified or as matching no pattern.
- Saves the personal data field check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Classify a column or change the register.
- Say whether a column is personal data.
- Quote a sampled value.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data warehouse's fields and sentences.
- The company's data warehouse, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft personal data field check. For the privacy steward. Not confirmed.", a five-column table (#, Column, What the scan shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Personal Data Field Check".
- **The form.** One field, "Field scan": the field scan's id.
- **What else starts it.** A webhook. When the data warehouse scans a new or changed table, the arrival `field-scan` calls the workflow's webhook with the field scan's id. On the simulated company, `POST /admin/simulate/field-scan` makes one arrive, numbered from `DTPF-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTPF-401`: Service visits gain a contact phone, and the technician column holds staff numbers. Proposal: for the privacy steward, confirm whether each column not classified is personal data.
- `DTPF-402`: Customer records gain a phone column beside the name and email already classified. Proposal: for the privacy steward, confirm whether each column not classified is personal data.
- `DTPF-403`: Stock movements: product, site, quantity and time. Proposal: for the privacy steward, nothing to confirm: every column that matches a pattern is classified.
- `DTPF-499`: the system holds no such field scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The privacy steward confirms whether each column not classified is personal data and has the register updated. The agent decides nothing, writes to no one and changes nothing.
