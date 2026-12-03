# Equipment Maintenance Due Check

For a group of cranes and yard vehicles, reads each item's hour meter against the maintenance schedule's service interval under the maintenance rules EM-1 to EM-6, and lists what is due and what is overdue, each with the hours since service and the sentence of the operator's terminal system. It prepares the check for the maintenance planner. It books no service and takes no equipment out of use.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday for each equipment group, or the maintenance planner |
| How people meet it | An equipment group: the Port and terminal desk. The maintenance planner can also start it from Work Room, Automations |
| Reads from | The operator's terminal system: the equipment group as held (each crane or vehicle with its kind, its hour meter reading and the day read, and the reading and the day of its last service), and what the system worked out: the hours since service against the schedule's interval for the kind, one measure for each item with its rule, a standing and a sentence, and the days the meters were read, in one read |
| Changes | Saves a draft equipment maintenance check. No service was booked and no equipment was taken out of use. |

## What it does

- Reads the equipment group, every time. One read gives each crane or vehicle with its hour meter and last service, and what the system worked out: the hours since service against the schedule's interval, a standing and a sentence for each.
- Writes a row for each item, with the system's sentence and its standing as the mark. It works out no hours of its own.
- Marks an item exactly on its interval as due, not overdue, with the system's sentence.
- Names each item overdue and each item due in the summary.
- Where a reading is more than 7 days old, marks the item cannot tell; where the schedule holds no interval for the kind, marks it rules silent.
- Saves the equipment maintenance check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the maintenance planner.

## What it does not do

- Book a service, or take equipment out of use or put it back.
- Change the maintenance schedule or an hour meter reading.
- Work out hours of its own, or mark a row by its own reading.
- Answer a question after the equipment maintenance check. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's terminal system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Port and terminal desk, which sends the equipment group, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the terminal system's read gives every item, figure, standing and sentence the reply needs, and code writes the reply. An equipment group the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## The rules

The terminal system holds the rules EM-1 to EM-6 and measures each case against them:

| Rule | What is checked |
|---|---|
| EM-1 | Each kind's service interval is the maintenance schedule's: quay crane 500 hours; straddle carrier 300 hours; reach stacker 400 hours; terminal tractor 250 hours. |
| EM-2 | The hours since service are the hour meter reading minus the reading at the last service. |
| EM-3 | Equipment is due when 50 hours or fewer are left to the interval. Exactly on the interval is due, not overdue. |
| EM-4 | Equipment is overdue when the hours since service are more than the interval. |
| EM-5 | An hour meter reading taken more than 7 days before the operator date is too old to tell from: the records give no answer. |
| EM-6 | A kind of equipment the maintenance schedule does not hold: the rules hold nothing for it. |

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `EQG-5501`: Quay cranes QC-01 to QC-03: 310, 449 and 282 hours since service against an interval of 500. Proposal: nothing due.
- `EQG-5502`: Straddle carriers SC-11 to SC-13: 300, 265 and 160 hours since service against an interval of 300. Proposal: equipment to book for service.
- `EQG-5503`: Terminal tractors TR-21 and TR-22: 280 and 165 hours since service against an interval of 250. Proposal: overdue equipment first.
- `EQG-5504`: Reach stackers RS-31 and RS-32: RS-32's hour meter read 9 days before the operator date. Proposal: records to complete first.
- `EQG-5505`: RG-41, a rail-mounted gantry, which the schedule holds no interval for; TR-23, a terminal tractor not due. Proposal: records to complete first.
- `EQG-5599`: the system holds no such equipment group. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The maintenance planner decides what is serviced and when, what is taken out of use, has an old meter read again and sets an interval the schedule does not hold. The agent decides nothing and changes nothing.
