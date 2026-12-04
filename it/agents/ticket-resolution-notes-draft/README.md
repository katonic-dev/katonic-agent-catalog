# Ticket Resolution Notes Draft

Drafts the resolution note of a resolved ticket from the work notes its technician kept, against the resolution rules IT-RS-1 to IT-RS-4, one row for each rule, so that the technician who holds the ticket checks it and closes the ticket: the work note that says the cause, the one that says the fix and the one in which the person confirmed it works, each picked by a model with the words of that note it rests on, and the time to resolve against the target of the ticket's priority, each with the sentence of the company's service desk system. It writes nothing on the ticket and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when a ticket is resolved and its resolution note is to be written |
| How people meet it | Work Room, Automations, with the form; the technician who holds the ticket reads the result |
| Reads from | The company's service desk system: a resolved ticket's resolution question (its own words and its work notes, numbered), then the ticket with the model's picks measured and its time to resolve, in two reads |
| Changes | Saves a draft resolution note. The ticket is unchanged; no resolution note is written on it, it is not closed, and no one is written to. |

## What it does

- Reads the resolved ticket's resolution question, every time: its title and description, and for the cause, the fix and the confirmation what is asked and the closed list of its work notes, each by number with its words. The question names no person.
- Has a model pick the one work note that says each part, or none, with the words of that note the pick rests on. The model writes nothing else.
- Reads the ticket with the picks measured, and writes one row for each rule, IT-RS-1 to IT-RS-4, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits, met or missed.
- Marks a part no work note says as none fits, so that a test the technician ran alone does not stand in for the person's confirmation.
- Gives the time to resolve on the ticket's clock, every hour for P1 and P2 and working hours for P3 and P4, against the target of its priority.
- Saves the resolution note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write a note on the ticket, close it or write to the person who raised it.
- Give a cause, a fix or a confirmation the work notes do not hold.
- Work out a time of its own.
- Weigh why a ticket took as long as it did.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft resolution note. For the technician who holds the ticket. Not written on the ticket.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Ticket Resolution Notes Draft".
- **The form.** One field, "Ticket": the ticket's id.
- **What else starts it.** A webhook. When a ticket is resolved and its resolution note is to be written, the arrival `ticket-resolved` calls the workflow's webhook with the ticket's id. On the simulated company, `POST /admin/simulate/ticket-resolved` makes one arrive, numbered from `SDT-5981`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SDT-4611`: A remote access fault: the expired certificate is the cause, its renewal the fix, and the person confirmed it. Proposal: for the technician who holds the ticket, check the resolution note and close the ticket.
- `SDT-4612`: A printer jam fixed and tested by the technician alone: no note says the person confirmed it. Proposal: for the technician who holds the ticket, a part is not in the work notes: write it, or ask the person, before the ticket is closed.
- `SDT-4613`: Emails that would not send: the mailbox over its limit, the old items archived, and the person confirmed. Proposal: for the technician who holds the ticket, check the resolution note and close the ticket.
- `SDT-4614`: A laptop fan replaced after waiting for the part: every part in a note, but resolved past its target. Proposal: for the service desk lead, the ticket was resolved past its target: note the reason.
- `SDT-4615`: A month-end report fixed by a restart: the fix and the confirmation are in the notes, the cause is not. Proposal: for the technician who holds the ticket, a part is not in the work notes: write it, or ask the person, before the ticket is closed.
- `SDT-4699`: the system holds no such ticket. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The technician who holds the ticket checks the resolution note, writes any part the work notes do not hold or asks the person, and closes the ticket. The service desk lead notes the reason for a ticket resolved past its target. The agent decides nothing, writes to no one and changes nothing.
