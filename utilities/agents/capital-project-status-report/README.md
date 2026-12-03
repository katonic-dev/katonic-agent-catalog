# Capital Project Status Report

For a capital project in delivery, drafts the monthly status report with the slippage shown, so that the project sponsor sees at once where the project stands: each milestone against its baseline, done or forecast, with the days of slippage, and the forecast at completion against the approved budget. Each figure and each count of days comes from the utility's assets system. It changes no plan, budget or order and issues nothing.

| | |
|---|---|
| Type and form | Workflow, API |
| What starts it | A call from the project office's monthly reporting, or a member of the capital programme team |
| How people meet it | Work Room, Automations, or a call from the project office's reporting |
| Reads from | The utility's assets system: the project with each milestone and the forecast at completion measured, in one read |
| Changes | Saves a draft status report. The draft issues nothing and leaves the project as it was |

## What it does

- Reads the project, every time. One read gives the project as reported (the budget, the spend to date, the orders committed, the estimate to complete, and each milestone with its baseline and its done or forecast date) and one measure for each milestone and for the forecast at completion, with the rule, a standing and a sentence.
- Writes one row for each milestone, in order, then one for the forecast at completion. The mark is the system's standing: on track, slipped, over budget or cannot be told.
- Shows the slippage of each milestone in days, with the system's sentence, and a milestone done early as on track.
- Shows the forecast at completion against the budget, with the amount and the share over where it is over.
- Where a milestone has no forecast date, says whether it slips cannot be told and names it as the record to settle first.
- Saves the report as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Change a plan, a baseline, a forecast, a budget or an order, or issue the report.
- Give a cause for a slippage the records do not hold, or forecast a date of its own.

## What you set up

- No model: the workflow has no model step.
- The utility's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `CPX-1101`, Orchard Gate feeder reinforcement: every milestone on track (M1 done 5 days early), USD 59,600 under the budget. Proposal: on track.
- `CPX-1102`, Kiln Street water main replacement: M1 slipped by 21 days, M2 and M3 by 45 days. Proposal: slippage or overspend to review.
- `CPX-1103`, Port Ilvane substation transformer replacement: the forecast at completion is USD 240,000 over the budget, 7.5% of it. Proposal: slippage or overspend to review.
- `CPX-1104`, Tanner Row smart meter communications hub: M2 has no forecast date. Proposal: a record to settle first.
- `CPX-1199`: the system holds no such project. The run ends at its read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The project sponsor decides what is done about slippage or spend, has a missing forecast date settled and issues the report. The agent decides nothing and changes nothing.
