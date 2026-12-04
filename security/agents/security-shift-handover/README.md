# Security Shift Handover

Reads one shift of the security operations room and drafts its handover note, so that the incoming shift lead takes over from one list: each item with its case, what changed during the shift, its owner and its deadline, with the overdue items first, then those with no owner and those due in the coming shift, in the sentence of the company's security monitoring system. It closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a shift ends |
| How people meet it | Work Room, Automations, with the form; the incoming shift lead reads the result |
| Reads from | The company's security monitoring system: the shift as held, and each item of its list measured at the minute of the handover, in one read |
| Changes | Saves a draft handover note. The shift and its items are unchanged; no item is closed and no owner is named. |

## What it does

- Reads the shift, every time. One read gives the shift as held (its hours, its outgoing and incoming leads and its items) and what the system worked out: one standing and one sentence for each item.
- Writes one row for each item, the ones to take up first, with the system's sentence and its standing as the mark: overdue, no owner, due this shift, open or closed.
- Gives what changed on each item during the shift.
- Holds a deadline exactly eight hours after the handover as due in the coming shift.
- Lists the items closed during the shift, last.
- Saves the handover note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Close an item or change a case.
- Name an owner for an item that has none.
- Tell anyone anything.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft handover note. For the incoming shift lead. Nothing closed.", a five-column table (#, Item, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Shift Handover".
- **The form.** One field, "Shift": the shift's id.
- **What else starts it.** A webhook. When a shift of the security operations room ends, the arrival `shift-ended` calls the workflow's webhook with the shift's id. On the simulated company, `POST /admin/simulate/shift-ended` makes one arrive, numbered from `SESH-9791`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SESH-9701`: The night shift: a call not returned, an item with no owner, a memory image due exactly eight hours on. Proposal: for the incoming shift lead, take up each item marked overdue first.
- `SESH-9702`: The late shift: one item carried forward, one closed. Proposal: for the incoming shift lead, carry the open items forward.
- `SESH-9703`: The day shift: one item due in four hours, one a minute outside the coming shift, one with no deadline. Proposal: for the incoming shift lead, see that each item marked due this shift is done before the shift ends.
- `SESH-9199`: the system holds no such shift. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The incoming shift lead decides who takes each item and in what order. The agent decides nothing, writes to no one and changes nothing.
