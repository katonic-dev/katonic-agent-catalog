# Processing Records Update Check

Reads the system inventory, the data maps, the vendor list and the records of processing, and prepares the update check, so that the data protection officer approves changes from a complete picture: one row for each system with the records that name it, a retired system still named, a system with no record, or a processor missing, each with the sentence of the company's privacy and AI governance system. Every law here is simulated. It changes no record.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The privacy and AI governance system, when the data protection officer opens an update check |
| How people meet it | Work Room, Automations, with the form; the data protection officer reads the result |
| Reads from | The company's privacy and AI governance system: the update check as opened, the system inventory, the data maps and the records of processing, with the third parties of the third-party risk system, in one read |
| Changes | Saves a draft processing records check. The records of processing and the data maps are unchanged; no record is changed. |

## What it does

- Reads the update check, every time. One read gives the check as opened (its systems) and what the system worked out: one standing and one sentence for each system that holds personal data or is retired and still named.
- Writes one row for each such system, with the system's sentence and its standing as the mark: retired system, no record, processor missing or up to date.
- Names the personal data on each system's data map and the vendors that process it.
- Names the records that name each system.
- Saves the processing records check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change, add or close a record.
- Say processing is lawful.
- Draft a record for the system owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the privacy and AI governance system's fields and sentences.
- The company's privacy and AI governance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft processing records check. For the data protection officer. No record changed.", a five-column table (#, System, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Processing Records Update Check".
- **The form.** One field, "Update check": the update check's id.
- **What else starts it.** A webhook. When the data protection officer opens an update check of the records, the arrival `records-check` calls the workflow's webhook with the update check's id. On the simulated company, `POST /admin/simulate/records-check` makes one arrive, numbered from `RXPU-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXPU-9101`: The finance system: supplier contacts and bank details, hosted by the data centre vendor. Proposal: for the data protection officer, every record of the scope is up to date: nothing to change.
- `RXPU-9102`: The payroll bureau processes salaries, but the employee record does not name it, and still names the old clock-in system. Proposal: for the data protection officer, a record names a retired system: decide whether to change or close the record.
- `RXPU-9103`: The field service app holds customer addresses and engineer locations, and is in no record. Proposal: for the system owner, a system holds personal data with no record of processing: draft one for the data protection officer.
- `RXPU-9104`: Sales and the warehouse: the pipeline holds prospect contacts, the warehouse system only order numbers. Proposal: for the system owner, a system holds personal data with no record of processing: draft one for the data protection officer.
- `RXPU-9105`: Every system against every record. Proposal: for the data protection officer, a record names a retired system: decide whether to change or close the record.
- `RXPU-9199`: the system holds no such update check. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The data protection officer approves every change to a record; the system owner drafts a record for a system with none. The agent decides nothing, writes to no one and changes nothing.
