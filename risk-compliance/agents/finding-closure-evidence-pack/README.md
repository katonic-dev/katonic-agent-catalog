# Finding Closure Evidence Pack

Reads an action owner's request to close an audit finding and prepares the closure evidence pack, so that the auditor decides from a complete picture: one row for each part of the agreed action with the evidence set against it and its date, each with the sentence of the company's internal audit system. Parts with no evidence and evidence from before the agreement are named. It closes no finding.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when an action owner asks for a finding to be closed |
| How people meet it | Work Room, Automations, with the form; the auditor reads the result |
| Reads from | The company's internal audit system: the closure request as submitted, the finding, the parts of the agreed action and the evidence, in one read |
| Changes | Saves a draft closure evidence pack. The finding, the action and the evidence are unchanged; no finding is closed. |

## What it does

- Reads the closure request, every time. One read gives the request as submitted (the finding, the action owner, the agreed day, the parts and the evidence) and what the system worked out: one standing and one sentence for each part.
- Writes one row for each part of the agreed action, with the system's sentence and its standing as the mark: no evidence, dated before agreement or evidenced.
- Names each item of evidence with its date.
- Names evidence dated before the action was agreed.
- Saves the closure evidence pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Close a finding.
- Say an action is implemented.
- Change the finding or the evidence.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the internal audit system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft closure evidence pack. For the auditor. No finding closed.", a five-column table (#, Part of the action, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Finding Closure Evidence Pack".
- **The form.** One field, "Closure request": the closure request's id.
- **What else starts it.** A webhook. When an action owner asks for a finding to be closed, the arrival `closure-request` calls the workflow's webhook with the closure request's id. On the simulated company, `POST /admin/simulate/closure-request` makes one arrive, numbered from `RXFC-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXFC-9501`: The call-back finding: the checklist and the briefing sheet are both in, after the action was agreed. Proposal: for the auditor, every part has evidence set against it: confirm implementation and decide on closure.
- `RXFC-9502`: The payroll roles were split, but nothing shows the monthly report. Proposal: for the action owner, a part of the agreed action has no evidence: submit it before the finding is closed.
- `RXFC-9503`: The screen print of the pending state was taken before anyone agreed the action. Proposal: for the auditor, evidence is dated before the action was agreed: decide whether it shows the action done.
- `RXFC-9504`: Vehicle checks: induction checklist, photographs and four weeks of check sheets. Proposal: for the auditor, every part has evidence set against it: confirm implementation and decide on closure.
- `RXFC-9505`: Splitting the payroll roles: an old email from the payroll team and nothing on blocking requests. Proposal: for the action owner, a part of the agreed action has no evidence: submit it before the finding is closed.
- `RXFC-9199`: the system holds no such closure request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The auditor confirms implementation and decides whether the finding is closed. The agent decides nothing, writes to no one and changes nothing.
