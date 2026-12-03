# Budget Variance Commentary

For a cost centre and a closed month, sets out each account line's budget, actual, variance and percent as the company's receivables system works them out, so that the finance business partner starts from a complete picture: which lines the threshold names, the explanations on record (accrual, timing, price, volume) whose parts the system adds up, and what is left unexplained, each with the system's sentence. It then writes a short commentary from those records only. A stop line over budget is a control point in a row of its own, naming the override held or that none is held, accusing no one. It adds no reason of its own, changes no budget and posts nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The clock on the sixth working day of each month, for the month before, or the finance business partner naming a cost centre and a month |
| How people meet it | A budget variance: the Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's receivables system: the cost centre's budget line for the month with each account line's budget, action, actual, explanation parts, stop override and revision memo, any account with no budget line, and the system's measure of each line and the total, in one read |
| Changes | Saves a draft variance commentary. The draft changes no budget and posts nothing |

## What it does

- Reads the month, every time. One read gives the budget line as held (the cost centre, the month, the budget holder, each account line with its budget, action and actual, each explanation part with its record, any override and any revision memo) and what the system worked out: the variance and the percent of each line, whether the threshold names it, the parts added up and the unexplained remainder, the cost centre total, and a standing and a sentence for each.
- Writes one row for each account line in account order and the cost centre total last, with the system's sentence and its standing as the mark: within threshold, explained, unexplained part, not checked, control point, disagree, rules silent or worked out. It judges no row again and works out no variance, percent, sum or remainder.
- Marks a line exactly 10.0% over, exactly USD 2,000.00 over, or more than 10.0% under but not more than USD 2,000.00, as within threshold, with the system's sentence, and marks a line whose action is ignore as not checked.
- Names a stop line over budget in a row of its own, marked control point, with the override held and who recorded it, or that none is held, and names no motive.
- Where a revision memo is held and not entered on the budget line, shows the line and the totals by each and chooses neither.
- Where an account holds an actual and no budget line, marks it rules silent, with the percent that cannot be told.
- Writes a commentary of one or two sentences for each line the system gives as commented, with each part on record and the unexplained remainder, in the system's figures, and adds no reason.
- Saves the table and the commentary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: fully explained; unexplained variance to follow up; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a budget, enter a revision, record an override or post anything.
- Give a reason for a variance that the records do not give.
- Work out a variance, a percent, a sum of parts or a remainder of its own, or mark a row by its own reading.
- Judge a person, or name a motive the records do not show.

## What you set up

- No model: the workflow has no model step.
- The company's receivables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read already gives the cost centre, the budget holder, every line with its explanations and the figures of the commentary, so the agent reads nothing apart.
- The Receivables and planning desk, which sends the cost centre and the month, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Budget Variance Commentary".
- **The form.** Two fields: "Cost centre", its id; and "Month", the month and the year, which may be left empty.
- **What else starts it.** A clock on the sixth working day of each month, one schedule for each cost centre, each leaving the month empty. The company reads an empty month as the last month ended, so each run covers the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CC-115`, October 2026: temporary staff USD 7,800.00 over with USD 1,200.00 unexplained, and repairs exactly 10.0% over, not commented. Proposal: unexplained variance to follow up.
- `CC-117`, October 2026: fuel and repairs fully explained, temporary staff exactly USD 2,000.00 over, not commented, vehicle leasing set to ignore. Proposal: fully explained.
- `CC-109`, October 2026: repairs 44.0% over a stop line, with an override recorded by the budget holder and none by the finance controller: a control point. Proposal: a control point first.
- `CC-123`, October 2026: a revision memo approved and not entered on the line: disagree. Proposal: the records disagree.
- `CC-105`, October 2026: an actual on an account with no budget line: rules silent. Proposal: the rules do not cover it.
- `CC-115` with the month left empty: the last month ended, October 2026, with the same answer as above.
- `CC-115`, November 2026: the month is not closed. The run stops with the system's own words, and nothing is saved.
- `CC-199`, October 2026: no such budget line. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The finance business partner decides what goes to the budget holder and settles a disagreement between a budget line and a revision memo. The finance controller enters a budget revision. The agent decides nothing, judges no one and changes nothing.
