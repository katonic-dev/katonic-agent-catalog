# Audit Request List Tracker

Reads an engagement's request list and prepares the tracker, so that the auditor decides from a complete picture: one row for each item of the prior year's list with whether it is in this year's scope, the request made of the area's owner with its due date, the file received and, where an item is past its due date, a chaser drafted for the owner, each with the sentence of the company's internal audit system. It sends nothing and accepts no file.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when the auditor sends an engagement's request list to the area's owner |
| How people meet it | Work Room, Automations, with the form; the auditor reads the result |
| Reads from | The company's internal audit system: the request list as sent, the prior year's list and the receipts log, with the tracker the system worked out, in one read |
| Changes | Saves a draft request list tracker. The request list and the receipts log are unchanged; no chaser is sent and no file is accepted. |

## What it does

- Reads the request list, every time. One read gives the list as sent (the area, the auditor, the due date, the scope) and what the system worked out: one standing and one sentence for each item of the prior year's list.
- Writes one row for each item, in the list's order, with the system's sentence and its standing as the mark: chase, awaiting, received or left off.
- Names each file received with the day it arrived.
- Keeps an item due on the day of the review as awaiting, with the system's sentence that says it is not yet overdue.
- Gives, where an item is past its due date, the chaser the system drafted, marked as not sent.
- Leaves out a file given for the prior year's engagement, and says so.
- Saves the request list tracker as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a chaser or write to the area's owner.
- Accept, reject or query a file.
- Change the scope or ask for an item left off.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the internal audit system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft request list tracker. For the auditor. Not sent.", a five-column table (#, Item, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Audit Request List Tracker".
- **The form.** One field, "Request list": the request list's id.
- **What else starts it.** A webhook. When the auditor sends an engagement's request list to the area's owner, the arrival `request-list` calls the workflow's webhook with the request list's id. On the simulated company, `POST /admin/simulate/request-list` makes one arrive, numbered from `RXL-5901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXL-5101`: The purchase-to-pay list: payment run reports late, two files in, and petty cash out of scope. Proposal: for the auditor, check the chaser drafts and decide whether to send them.
- `RXL-5102`: The payroll list is due today and the change reports are not in yet: awaiting, no chaser. Proposal: for the auditor, items are still to arrive before the due date.
- `RXL-5103`: The access review sign-offs in the log are last year's: they do not count, so a chaser is drafted. Proposal: for the auditor, check the chaser drafts and decide whether to send them.
- `RXL-5104`: The stock list was sent a week ago and is due in six days: awaiting, and no chaser. Proposal: for the auditor, items are still to arrive before the due date.
- `RXL-5105`: The fleet list is complete, the vehicle checks arriving on the due date, and fuel cards out of scope. Proposal: for the auditor, every item in scope has arrived: accept or query each file.
- `RXL-5199`: the system holds no such request list. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The auditor decides which chasers are sent, and accepts or queries each file received. The agent decides nothing, writes to no one and changes nothing.
