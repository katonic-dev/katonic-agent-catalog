# IT Service Level Report

Reads the monthly service level run of an IT service and prepares the month's report, one row for each line, so that the service owner signs off a complete report: the minutes the service was down against what its tier allows, the share of the month's tickets with a first response within target and the share resolved within target, each met or missed, and each ticket that missed a target with the reason on record, or marked where none is on record, each with the sentence of the company's service desk system. It signs nothing off, changes no ticket and writes no reason.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when the monthly service level run of a service is made |
| How people meet it | Work Room, Automations, with the form; the service owner reads the result |
| Reads from | The company's service desk system: the service level run as made, the tickets of the service closed in the month, the targets of each priority and the availability record, with the report the system worked out, in one read |
| Changes | Saves a draft service level report. The run, the tickets and the availability record are unchanged; nothing is signed off, no reason is written and no one is told. |

## What it does

- Reads the service level run, every time. One read gives the run as made (the service, the month, the tickets closed in it and the availability record) and what the system worked out: the tickets closed, how many were within each target, the minutes down, and one standing and one sentence for each line of the report.
- Writes one row for each line: the availability, the first response level, the resolution level, then each ticket that missed a target, with the system's sentence and its standing as the mark: met, missed, reason on record, no reason on record or rules silent. It works out no count, percent or minute of its own.
- Counts exactly 90 percent within target as a level met, exactly the minutes allowed as the availability met, and a time exactly on a target as within it, each with the system's sentence that says so.
- Leaves planned work that was announced out of the minutes down, and says so.
- Gives the reason on record for each miss, word for word.
- Marks a miss with no reason on record, and names the lead of the support group it goes back to.
- Marks a ticket resolved twice as a case the rules hold nothing for.
- Saves the service level report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Sign the report off.
- Change a ticket, a priority or a target.
- Write, guess or improve the reason for a miss.
- Weigh whether a reason is a good one.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft service level report. For the service owner. Not issued.", a five-column table (#, Line, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Service Level Report".
- **The form.** One field, "Service level run": the service level run's id.
- **What else starts it.** A webhook. When the service desk system makes the monthly service level run of a service, the arrival `service-level-run` calls the workflow's webhook with the service level run's id. On the simulated company, `POST /admin/simulate/service-level-run` makes one arrive, numbered from `SLR-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SLR-8601`: The field service app, with 9 of 10 tickets resolved within target and one miss with its reason: every level met. Proposal: for the service owner, ready to sign off, every level met.
- `SLR-8602`: The network, down for exactly 45 minutes in the month, with 90 minutes of planned work: every level met. Proposal: for the service owner, ready to sign off, every level met.
- `SLR-8603`: The ERP, down for 62 minutes and with 4 of 5 tickets resolved within target: two levels missed, the reason on record. Proposal: for the service owner, ready to sign off, with a level missed.
- `SLR-8604`: Laptops, tablets and phones, with two late first responses, one of them with no reason on record: not ready to sign off. Proposal: for the service owner, not ready to sign off until each miss has its reason on record.
- `SLR-8605`: Email and calendar, with one ticket that was opened again and resolved a second time: rules silent. Proposal: for the IT manager, the rules do not cover a ticket.
- `SLR-8699`: the system holds no such service level run. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The service owner decides whether the report is signed off. The lead of the support group puts a reason on record for a miss that has none, and the IT manager decides where the service level rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
