# Ground Handling Service Level Report

Measures one month of ground handling at the home base against the service levels of the ground handling agreement, for the ground operations manager: one row for each service level, from the handler's monthly records.

| | |
|---|---|
| Type and form | Workflow, started by the clock each month |
| What starts it | The clock early each month for the month before, or the ground operations manager asking for one month |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airport system: one read of the month with every service level measured |
| Changes | Saves a draft service level report on the month. It pays, credits and penalises no one |

## What it does

- Reads the ground handler's figures for the month.
- Gives one row for each service level SLA-1 to SLA-5: the counts, the percentage and the target.
- Takes a figure exactly on its target as meeting it: 380 of 400 against a target of 95% meets it.
- Marks a service level the handler has not reported cannot tell.
- Saves the report as a draft and proposes what the ground operations manager looks at first.

## What it does not do

- Pay, credit or penalise the handler, or say that any of these is due.
- Change the handler's records or the service levels.
- Name a cause for a service level below target or judge anyone.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the airport system's fields and sentences.
- The company's airport system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft service level report. For the ground operations manager. Not a service credit or a penalty.", a five-column table (the first column is # and the fifth is called Mark) with one row for each service level, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Ground Handling Service Level Report".
- **The form.** One field, "Month (leave empty for the month before)": the month, such as 2027-01 or January 2027; left empty, the month before the company's month.
- **What else starts it.** The clock starts it early each month with the field empty, for the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-11`: the first bag at 86.2% against 90%; a service level below target.
- `2026-10`: SLA-3 exactly at 95%; every service level met.
- `2026-09`: a figure not reported; handling records to complete.
- `2026-08`: every service level met.
- `2026-05`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The ground operations manager decides on any service credit, penalty or action with the handler, and has a missing figure reported.
