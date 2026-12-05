# Preventive Maintenance Compliance Report

Each week, sets out from the records of the company's CMMS the preventive maintenance compliance of one maintenance report scope for the week before the company date: each line's tasks due and done on time against the target of 80 per cent, with its backlog, and each overdue task on an asset of criticality A, against the rules PM-1 to PM-5. So the maintenance planner sees what to reschedule in one report. It moves no task.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | The weekly clock, once for each maintenance report scope, or a maintenance planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's CMMS: the scope as held, and the system's row for each line and each overdue task on a critical asset, with the headline, who decides and the proposal, in one read |
| Changes | Saves a draft compliance report. The draft moves no task |

## What it does

- Reads the maintenance report scope, every time. One read gives the scope as held and what the CMMS worked out for the company date: a row for each line and each overdue task on a critical asset, each with a standing and a sentence, the headline, who decides and the proposal the rules give.
- Writes one row for each line and each overdue task on a critical asset, with the system's sentence and its standing as the mark.
- Gives each line's compliance against the target, with its backlog.
- Lists each overdue task on a critical asset with its days overdue.
- Saves the report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: overdue tasks on critical assets to reschedule; compliance below target; cannot tell, records missing; or on target, nothing overdue on a critical asset.

## What it does not do

- Move or close a task.
- Raise a work order.
- Change an asset's criticality.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the CMMS's fields and sentences.
- The company's CMMS, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check read already gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft preventive maintenance compliance report. For the maintenance planner. No task moved.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Preventive Maintenance Compliance Report".
- **The form.** One field, "Maintenance report scope": the maintenance report scope's id.
- **What else starts it.** A clock. Each Monday at 07:30 the clock starts one run for each maintenance report scope, with the scope's id in the field.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `PMR-8201`: the machining line did three of four tasks on time, and a spindle vibration reading on the machining centre is twelve days overdue. Proposal: overdue tasks on critical assets to reschedule.
- `PMR-8202`: the test and paint line is on target; the overdue booth filter change is on an asset of criticality B, so it is counted in the backlog only. Proposal: on target, nothing overdue on a critical asset.
- `PMR-8203`: the valve assembly press guard test is marked completed but has no day, so the line's compliance cannot be told. Proposal: cannot tell: records missing.
- `PMR-8299`: the system holds no such maintenance report scope. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance planner decides what to reschedule. The agent decides nothing and changes nothing.
