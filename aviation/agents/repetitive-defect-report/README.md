# Repetitive Defect Report

Reports the repetitive defects on one aircraft, for the reliability engineer: each system chapter of the last 60 days against the rule of three defects within 15 days, repetitive first.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The reliability engineer asking for one aircraft, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the aircraft with its defects grouped by chapter |
| Changes | Saves a draft repetitive defect report on the aircraft. It decides no engineering action |

## What it does

- Reads one aircraft's defects of the last 60 days, each with its system chapter and its rectification.
- Groups them by chapter and gives one row for each, with every defect and its rectification.
- Marks a chapter repetitive when three or more defects fall on it within 15 days, first to last, exactly 15 days included; and not repetitive otherwise.
- Marks the defects with no chapter recorded cannot tell, and puts the repetitive chapters first.
- Saves the report as a draft and proposes what the reliability engineer looks at first.

## What it does not do

- Decide an engineering action, raise a task or ground an aircraft.
- Change a defect record or give an engineering judgement.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft repetitive defect report. For the reliability engineer. Not an engineering decision.", a five-column table (the first column is # and the fifth is called Mark) with one row for each system chapter, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Repetitive Defect Report".
- **The form.** One field, "Aircraft": the aircraft's id, such as ACF-000.
- **What else starts it.** Another system can start it by a call with the aircraft's id, for example each week for each aircraft of the fleet.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `ACF-301`: two lights a month apart; no repetitive defect.
- `ACF-302`: three air conditioning defects within 10 days, first; repetitive defects to review.
- `ACF-303`: three lights exactly 15 days apart, repetitive; three galley defects over 16 days, not.
- `ACF-304`: a defect with no chapter recorded; defect records to complete.
- `ACF-399`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The reliability engineer decides what is done about each repetitive defect and has a defect record with no chapter completed.
