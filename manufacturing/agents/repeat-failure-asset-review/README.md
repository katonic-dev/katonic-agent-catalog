# Repeat Failure Asset Review

Each month, sets out from the records of the company's CMMS the corrective work orders of the last 12 months on one reliability review scope's assets, by asset and failure code, each group with its failures, the average days between them, the downtime and the cost, and lists each asset with three or more failures of one code, against the rules RF-1 to RF-5. So the maintenance planner sees the repeat failures in one review. It proposes no fix.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The monthly clock, once for each reliability review scope, or a maintenance planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's CMMS: the scope as held, and the system's row for each asset and failure code, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft repeat failure review. The draft raises no work order |

## What it does

- Reads the reliability review scope, every time. One read gives the scope as held and what the CMMS worked out for the company date: a row for each asset and failure code, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each asset and failure code, with the system's sentence and its standing as the mark.
- Lists each repeat failure with its work orders, the days between them, the downtime and the cost.
- Names the work orders outside the 12 months as not counted.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: assets with repeat failures to review; cannot tell, records missing; or no repeat failure in the 12 months.

## What it does not do

- Propose a fix or name a cause.
- Raise a work order.
- Change a failure code.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the CMMS's fields and sentences.
- The company's CMMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft repeat failure review. For the maintenance planner. No fix proposed.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Repeat Failure Asset Review".
- **The form.** One field, "Reliability review scope": the reliability review scope's id.
- **What else starts it.** A clock. On the first working day of each month at 07:00 the clock starts one run for each reliability review scope, with the scope's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `RFR-8601`: the lathe's spindle belt failed four times in the year, about every eighty days. Proposal: assets with repeat failures to review.
- `RFR-8602`: the test rig relief valve leaked three times, but the oldest falls before the 12 months, so two count. Proposal: no repeat failure in the 12 months.
- `RFR-8603`: the mixer stoppage was closed with no failure code, so it cannot be grouped. Proposal: cannot tell: records missing.
- `RFR-8699`: the system holds no such reliability review scope. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance planner decides what to look into. The agent decides nothing and changes nothing.
