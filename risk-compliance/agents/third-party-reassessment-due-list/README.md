# Third-Party Reassessment Due List

Reads a relationship owner's third parties and prepares the reassessment due list, so that the third-party risk analyst starts each reassessment from a complete picture: one row for each third party with its tier, its last assessment, the day its cycle falls due, and the incident or contract change that brings it forward, each with the sentence of the company's third-party risk system. Certificate and insurance expiry stay with the procurement team's own check. It starts no assessment.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The third-party risk system, when a relationship owner's monthly due list is opened |
| How people meet it | Work Room, Automations, with the form; the third-party risk analyst reads the result |
| Reads from | The company's third-party risk system: the due list as opened, the register with each third party's tier and owner, the last assessments, the third-party incidents and the contract changes, in one read |
| Changes | Saves a draft reassessment due list. The third-party register, the assessments, the incidents and the contracts are unchanged; no assessment is started. |

## What it does

- Reads the due list, every time. One read gives the list as opened (the owner, the day) and what the system worked out: one standing and one sentence for each third party.
- Writes one row for each third party of the owner, with the system's sentence and its standing as the mark: overdue, triggered, due soon or not due.
- Gives each third party's tier, last assessment and the day its cycle falls due.
- Names the incident of high severity or the change of scope that brings a reassessment forward.
- Says where an incident of lower severity or a change of price triggers nothing.
- Saves the reassessment due list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Start an assessment, set a tier or rate a third party.
- Read certificate or insurance expiry.
- Write to a third party.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the third-party risk system's fields and sentences.
- The company's third-party risk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reassessment due list. For the third-party risk analyst. No assessment started.", a five-column table (#, Third party, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Third-Party Reassessment Due List".
- **The form.** One field, "Reassessment due list": the reassessment due list's id.
- **What else starts it.** A webhook. When a relationship owner's monthly reassessment due list is opened, the arrival `reassessment-list` calls the workflow's webhook with the reassessment due list's id. On the simulated company, `POST /admin/simulate/reassessment-list` makes one arrive, numbered from `RXDL-7901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXDL-7101`: The coil supplier was last assessed over two years ago; the galvaniser only raised its price. Proposal: for the third-party risk analyst, start the reassessment of each third party overdue, with its owner.
- `RXDL-7102`: The payroll bureau posted fourteen payslips to the wrong addresses last month: a reassessment now. Proposal: for the third-party risk analyst, a trigger brings a reassessment forward: decide its scope with the owner.
- `RXDL-7103`: The data centre's yearly reassessment is due in five weeks; a slow portal afternoon triggers nothing. Proposal: for the relationship owner, a reassessment falls due soon: ask the third party for its file.
- `RXDL-7104`: Night trunking was added to the haulier's contract this month: a reassessment now. Proposal: for the third-party risk analyst, a trigger brings a reassessment forward: decide its scope with the owner.
- `RXDL-7105`: The office cleaner has no assessment on file at all. Proposal: for the third-party risk analyst, start the reassessment of each third party overdue, with its owner.
- `RXDL-7199`: the system holds no such reassessment due list. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The third-party risk analyst starts each reassessment and decides its scope with the relationship owner, and the procurement team checks certificates and insurance. The agent decides nothing, writes to no one and changes nothing.
