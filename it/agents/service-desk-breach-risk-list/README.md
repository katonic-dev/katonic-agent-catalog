# Service Desk Breach Risk List

Reads one morning queue scan, every open ticket one support group holds, and lists each ticket with a mark, so that the service desk lead acts from a complete picture: past target where its first response or its resolution is past the target of its priority; at risk where a quarter of a target's time or less is left; on track; and rules silent where a ticket waits on a supplier, each with the time used and left on the ticket's own clock in the sentence of the company's service desk system. It reassigns, escalates and closes nothing, and writes to no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk tool, when the morning scan of a support group's queue finishes |
| How people meet it | Work Room, Automations, with the form; the service desk lead reads the result |
| Reads from | The company's service desk system: the queue scan as run, and every open ticket it found with the system's measure, in one read |
| Changes | Saves a draft breach risk list. The scan and the tickets are unchanged; nothing is reassigned, escalated or closed, and no one is written to. |

## What it does

- Reads the queue scan, every time. One read gives the scan as run (the support group, when it ran, the tickets it found) and what the system worked out: the facts, and one standing and one sentence for each open ticket, with the time used and left on its clock.
- Writes one row for each ticket in the order the scan found them, with the system's sentence and its standing as the mark: past target, at risk, on track or rules silent. It works out no time.
- Marks a ticket with exactly a quarter of a target left as at risk, with the system's sentence that says so.
- Counts only working hours on the clock of a P3 or P4 ticket, and stops the clock while a ticket waits on the person who raised it, as the system does.
- Marks a ticket that waits on a supplier as a case the rules hold nothing for.
- Saves the breach risk list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Reassign, escalate, reprioritise or close a ticket.
- Write to the person who raised a ticket, or to anyone.
- Weigh whether a ticket's priority is right.
- Work out a time of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft breach risk list. For the service desk lead. Not issued.", a five-column table (#, Ticket, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Service Desk Breach Risk List".
- **The form.** One field, "Queue scan": the queue scan's id.
- **What else starts it.** A webhook. When the service desk tool finishes the morning scan of a support group's queue, the arrival `queue-scan` calls the workflow's webhook with the queue scan's id. On the simulated company, `POST /admin/simulate/queue-scan` makes one arrive, numbered from `SDQ-4901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SDQ-4501`: An end-user computing queue: a docking station ticket with no first response after 5 working hours, a calendar ticket on track, and a printer ticket whose clock stopped while it waits on the person who raised it. Proposal: for the service desk lead, act on the tickets past their target first.
- `SDQ-4502`: A business applications queue: the warehouse pick lists down with 40 minutes left, and the month-end report with exactly a quarter of its 8 hours left: both at risk. Proposal: for the service desk lead, act on the tickets at risk.
- `SDQ-4503`: A network queue: the Ferry Row line ticket waits on the line supplier, which the rules hold nothing for. Proposal: for the IT manager, the rules do not cover a ticket.
- `SDQ-4504`: A service desk queue of two sign-in tickets, both well inside their targets: every ticket on track. Proposal: for the service desk lead, every ticket on track.
- `SDQ-4505`: An identity and access queue: the auditor's access request answered late, and a team's group changes with under a quarter of their time left. Proposal: for the service desk lead, act on the tickets past their target first.
- `SDQ-4599`: the system holds no such queue scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The service desk lead decides what is done about each ticket past its target or at risk. The IT manager decides where the breach rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
