# Slot Usage Report

Reports the slot usage at one slot-coordinated station, for the network planner: each series this season against the 80% that keeps it, at risk first.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The network planner asking for one station, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the station with every slot series measured |
| Changes | Saves a draft slot usage report on the station. It hands back nothing |

## What it does

- Reads the airline's slot series at one slot-coordinated station this season.
- Counts, for each, the slots operated and those not operated for a reason that counts as used, against the slots held so far.
- Marks a series at risk when that share is under 80%, and kept at 80% or over; exactly 80% keeps it.
- Marks a series whose operated count is not recorded cannot tell, and puts the series at risk first.
- Saves the report as a draft and proposes what the network planner looks at first.

## What it does not do

- Hand back a slot, write to a slot coordinator or change the schedule.
- Decide whether a slot not operated counts as used.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft slot usage report. For the network planner. Not a slot return or a schedule change.", a five-column table (the first column is # and the fifth is called Mark) with one row for each slot series, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Slot Usage Report".
- **The form.** One field, "Station": the station's id, such as STN-00.
- **What else starts it.** Another system can start it by a call with the station's id, for example each week for each slot-coordinated station.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `STN-11`: every series kept, one exactly on 80%; every slot series kept.
- `STN-12`: a series at 60%, first; slot series at risk.
- `STN-14`: a series with the operated count not recorded; slot records to complete.
- `STN-99`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The network planner decides what is done about each series at risk and has a missing operated count recorded.
