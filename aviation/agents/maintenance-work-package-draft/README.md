# Maintenance Work Package Draft

Drafts the work package of one planned check, for the maintenance planner: the due tasks, open deferred defects and open directives of the aircraft, grouped by zone, with hours, tools and parts against stores.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The maintenance planner asking for one planned check, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the planned check with every line of its work package |
| Changes | Saves a draft work package on the planned check. It orders and signs off nothing |

## What it does

- Reads one planned check and its aircraft, with every line of the work package the engineering system draws for it.
- Gives one row for each line: what drew it in (a programme task overdue, due or cannot tell on the due list, an open deferred defect, or a directive still open on the aircraft), its zone, estimated hours, tools and parts.
- Measures each part against stores: a part is short when stores hold fewer than the job card needs, and exactly the quantity needed is enough.
- Marks a line with no job card, or a task whose due point cannot be counted, cannot tell, and groups the lines by zone.
- Saves the work package as a draft and proposes what the maintenance planner looks at first.

## What it does not do

- Approve the work package, order a part, or reserve a part in stores.
- Sign off a task, close a deferred defect, record compliance with a directive or release an aircraft.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft work package. For the maintenance planner to approve. Not an order for parts or a sign-off.", a five-column table (the first column is # and the fifth is called Mark) with one row for each line of the work package, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Maintenance Work Package Draft".
- **The form.** One field, "Planned check": the planned check's id, such as CHK-000.
- **What else starts it.** Another system can start it by a call with the planned check's id, for example each week for each check planned in the week ahead.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `CHK-9101`: a weather radar display unit not in stores; parts to order before the check.
- `CHK-9102`: every line ready; a part exactly the quantity needed; a work package to approve.
- `CHK-9103`: a task with no accomplishment and a defect with no job card; work package lines to complete.
- `CHK-9104`: a turboprop check; a directive already complied with is not drawn in.
- `CHK-9199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance planner approves the work package and orders any part, and has a missing job card written.
