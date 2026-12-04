# Control Evidence Request Tracker

Reads an evidence round, the control tester's requests to the owners of the controls due for testing, and prepares the tracker, one row for each control, so that the control tester decides from a complete picture: the request made of the owner with the day the items are due, each item that has arrived with its file, each item still to arrive, and, where an item is past its due date, a reminder drafted for the owner, each with the sentence of the company's control testing system. It sends no reminder and accepts no file.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The control testing system, when a round of evidence requests opens for the controls due for testing |
| How people meet it | Work Room, Automations, with the form; the control tester reads the result |
| Reads from | The company's control testing system: the evidence round as opened, the test calendar and the evidence store, with the tracker the system worked out, in one read |
| Changes | Saves a draft evidence request tracker. The round, the test calendar and the evidence store are unchanged; no reminder is sent and no file is accepted. |

## What it does

- Reads the evidence round, every time. One read gives the round as opened (the tester, the day of the requests, the tests of the round) and what the system worked out: the items asked for and arrived, and one standing and one sentence for each test.
- Writes one row for each control of the round, in the round's order, with the system's sentence and its standing as the mark: all arrived, awaiting, remind or rules silent. It counts no days and adds no file.
- Names each file that has arrived, with the day it arrived, and each item still to arrive.
- Keeps an item due on the day of the review as awaiting, with the system's sentence that says it is not yet overdue.
- Gives, where an item is past its due date, the reminder the system drafted for the owner, marked as not sent.
- Leaves out a file given for another test, even of the same control, and says so.
- Saves the evidence request tracker as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a reminder or write to an owner.
- Accept, reject or query a file.
- Say whether a file is good enough or whether a control works.
- Count a file given for another test.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the control testing system's fields and sentences.
- The company's control testing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft evidence request tracker. For the control tester. Not sent.", a five-column table (#, Control, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Control Evidence Request Tracker".
- **The form.** One field, "Evidence round": the evidence round's id.
- **What else starts it.** A webhook. When the control testing system opens a round of evidence requests for the controls due for testing, the arrival `evidence-round` calls the workflow's webhook with the evidence round's id. On the simulated company, `POST /admin/simulate/evidence-round` makes one arrive, numbered from `RXQ-1901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXQ-1101`: The tests of the three-way match and the bank reconciliation, with every file in the store: all arrived. Proposal: for the control tester, every item has arrived: accept or query each file.
- `RXQ-1102`: The journal approvals are five days late and the call-back records are due today: one reminder drafted, one awaiting. Proposal: for the control tester, check the reminder drafts and decide whether to send them.
- `RXQ-1103`: The forklift licence test still waits for its sign-off sheets, due in four days: awaiting, and no reminder. Proposal: for the control tester, evidence is still to arrive before its due date.
- `RXQ-1104`: The payroll test lists nothing for the owner to give: rules silent, for the controls testing lead. Proposal: for the controls testing lead, the rules do not cover a test.
- `RXQ-1105`: The restore test report of the earlier period is in the store, but not this period's: remind. Proposal: for the control tester, check the reminder drafts and decide whether to send them.
- `RXQ-1199`: the system holds no such evidence round. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The control tester decides which reminders are sent, and accepts or queries each file that has arrived. The controls testing lead decides where the rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
