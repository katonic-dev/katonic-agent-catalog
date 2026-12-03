# Route Cost Variance Review

For a month, sets each regular route's planned trip cost against the actual cost booked under the route cost rules RC-1 to RC-6, and lists the routes over plan with the cause the transport planner recorded, in the planner's words, each with the sentence of the operator's freight system. A route over plan with no cause recorded is named first. It prepares the review for the transport manager. It changes no plan, cost or booking and records no cause.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the second day of each month, for the month before, or the transport manager |
| How people meet it | A month of route costs: the Freight and fleet desk. The transport manager can also start it from Work Room, Automations |
| Reads from | The operator's freight system: the month of route costs as held (each route with its trips, the planned cost of the month's transport plan, the actual cost booked and any cause the transport planner recorded), and what the system worked out: for each route the variance in USD and as a percentage of the plan, one measure for each route with its rule, a standing and a sentence, and the planned and actual cost and the variance over the routes compared, in one read |
| Changes | Saves a draft route cost review. No plan, cost or booking was changed. |

## What it does

- Reads the month, every time. One read gives each route of the month with its trips, its planned and actual cost and any cause recorded, and what the system worked out: the variance in USD and as a percentage, a standing and a sentence for each route, and the totals over the routes compared.
- Writes a row for each route, with the system's sentence and its standing as the mark. It works out no variance and no percentage.
- Marks a route exactly 5% over its plan as within plan, with the system's sentence.
- Lists each route over plan with the cause the transport planner recorded, quoted whole, and names a route over plan with no cause recorded first.
- Where a route has no actual cost booked, marks it cannot tell; where it has no planned cost, marks it rules silent.
- Saves the route cost review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the transport manager.

## What it does not do

- Change a route, a transport plan, a cost or a booking.
- Record a cause, weigh one, or offer a cause of its own.
- Work out a variance or a percentage of its own, or mark a row by its own reading.
- Answer a question after the route cost review. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The operator's freight system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Freight and fleet desk, which sends the route cost month, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the freight system's read gives every item, figure, standing and sentence the reply needs, and code writes the reply. A route cost month the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## The rules

The freight system holds the rules RC-1 to RC-6 and measures each case against them:

| Rule | What is checked |
|---|---|
| RC-1 | A route's variance is the actual trip cost booked for the month minus the planned cost, both ways, in USD and as a percentage of the planned cost. |
| RC-2 | A route is over plan when its actual cost exceeds the planned cost by more than 5% of the planned cost. Exactly 5% over is within plan. |
| RC-3 | A route over plan is listed with the cause the transport planner recorded, in the planner's words. A route over plan with no cause recorded is over plan, no cause recorded. |
| RC-4 | A route whose actual cost is below the planned cost by more than 5% is under plan. It is recorded and is not an exception. |
| RC-5 | A route with no actual cost booked for the month cannot be compared: the records give no answer. |
| RC-6 | A route with trips in the month and no planned cost in the month's transport plan: the plan holds nothing for it, and the rules are silent. |

## Try it

Against the simulated operator at its starting data, started with `PORT_TODAY=2026-11-30`:

- `October 2026`: RTE-7801 planned 24,000.00, actual 25,200.00; RTE-7802 planned 11,400.00, actual 10,200.00; RTE-7803 planned 8,800.00, actual 8,710.00. Proposal: every route within plan.
- `November 2026`: RTE-7801 planned 24,800.00, actual 27,280.00, a cause recorded; RTE-7802 within plan; RTE-7804 planned 9,000.00, actual 10,350.00, a cause recorded. Proposal: routes over plan to review.
- `September 2026`: RTE-7801 within plan; RTE-7803 planned 9,600.00, actual 11,040.00, no cause recorded; RTE-7805 planned 6,000.00, actual 6,900.00, a cause recorded. Proposal: a cause to record first.
- `August 2026`: RTE-7801 within plan; RTE-7802 planned 10,800.00 with no actual cost booked. Proposal: records to complete first.
- `July 2026`: RTE-7801 within plan; RTE-7805 with 12 trips and an actual cost of 2,640.00, and no planned cost in the month's plan. Proposal: records to complete first.
- `December 2026`: the system holds no such route cost month. The run stops at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is made up.

## Where it stops for a person

The transport manager decides which routes are looked into, asks the transport planner for a cause where none is recorded and decides what changes. The agent decides nothing, weighs no cause and changes nothing.
