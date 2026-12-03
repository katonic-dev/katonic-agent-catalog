# Service Level Breach Review

For one day, reads the open queue the ticketing system recorded at the close of that day, so that the team leader starts from a complete picture: each ticket's first response and resolution against their targets at its priority, the tickets breached, the tickets about to breach on that day or the next, and the reason for each, with the support system's sentence. A ticket with no priority cannot be told. It escalates and assigns nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The team leader, with the day to review |
| How people meet it | Work Room, Automations |
| Reads from | The company's support system: the end-of-day queue of the day with every ticket's targets worked out, in one read |
| Changes | Saves a draft service level review. The draft escalates, assigns and changes nothing |

## What it does

- Reads the day's end-of-day queue, every time. One read gives what the support system worked out: one measure for each ticket open at the close of the day, with a standing and a sentence that gives the reason.
- Writes one row for each ticket, with the system's sentence and its standing as the mark: within, about to breach, breached or cannot tell. It works out no time due and no count of hours of its own.
- Marks a first response never given by a time due before the day, or given after its time due, as breached, and a resolution due before the day as breached.
- Marks a target due on the day reviewed or on the next calendar day as about to breach. A time due on the day reviewed has not passed.
- Says a ticket with no priority recorded cannot be told, and sets no priority of its own.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every ticket within its targets; the tickets about to breach first; the breached tickets first; or the tickets with no priority first.

## What it does not do

- Escalate, assign, reprioritise, close or change a ticket.
- Write to a customer.
- Work out a time due, a count of hours or a target of its own.
- Judge an adviser or a team, or say why a ticket is late.

## What you set up

- No model: the workflow has no model step.
- The company's support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the support system's read gives every finding, time and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A day the support system holds no queue for ends the run at its read step, with the support system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Service Level Breach Review".
- **The form.** One field, "Day": the day whose end-of-day queue is reviewed.
- **What else starts it.** Nothing else: the team leader starts it for a day that has closed.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- 23 Nov 2026: three tickets, each within its targets; QTK-4703's resolution is due two days later, which is within. Proposal: every ticket within its targets.
- 24 Nov 2026: QTK-4711's first response never given and QTK-4713's given an hour late, both breached. Proposal: the breached tickets first.
- 25 Nov 2026: QTK-4721's resolution breached and QTK-4722's due the next day, about to breach. Proposal: the breached tickets first.
- 26 Nov 2026: QTK-4731's first response due on the day itself, about to breach and not breached. Proposal: the tickets about to breach first.
- 27 Nov 2026: QTK-4741 holds no priority, so it cannot be told. Proposal: the tickets with no priority first.
- 20 Nov 2026: the support system holds no queue for that day. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The team leader decides what to do about each breached ticket and each ticket about to breach, and has a priority recorded where a ticket has none. The agent decides nothing, judges no one and changes nothing.
