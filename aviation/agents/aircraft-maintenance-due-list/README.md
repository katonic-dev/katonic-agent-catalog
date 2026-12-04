# Aircraft Maintenance Due List

Lists the maintenance tasks due on one aircraft, for the maintenance controller: each task of the programme measured from its last accomplishment against the window, overdue first.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The maintenance controller asking for one aircraft, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the aircraft with every programme task measured |
| Changes | Saves a draft maintenance due list on the aircraft. It signs off and releases nothing |

## What it does

- Reads the tasks of the maintenance programme that apply to one aircraft, with the aircraft's flight hours and cycles on the day of the review.
- Gives one row for each: the interval, the last accomplishment, and what is left by flight hours, cycles or days.
- Marks a task overdue when it is past, due when it falls due within 100 flight hours, 100 cycles or 30 days, and not due otherwise; a task with two measures is due at whichever comes first.
- Marks a task with no accomplishment recorded cannot tell, and puts the overdue tasks first.
- Saves the list as a draft and proposes what the maintenance controller looks at first.

## What it does not do

- Sign off a task, certify work or release an aircraft to service.
- Change an interval, the programme or a task record, or give an engineering judgement.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft maintenance due list. For the maintenance controller. Not a sign-off or a release to service.", a five-column table (the first column is # and the fifth is called Mark) with one row for each task of the maintenance programme, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Aircraft Maintenance Due List".
- **The form.** One field, "Aircraft": the aircraft's id, such as ACF-000.
- **What else starts it.** Another system can start it by a call with the aircraft's id, for example each morning for each aircraft of the fleet.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `ACF-301`: every task not due; no task due in the window.
- `ACF-302`: the engine borescope 20 flight hours past, first; a task overdue.
- `ACF-303`: a task exactly on the window and one falling due on the day of the review; tasks due to plan.
- `ACF-304`: a task with no accomplishment recorded; a task record to complete.
- `ACF-305`: a turboprop check five days past; a task overdue.
- `ACF-399`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance controller decides when each task is planned and has a missing task record completed; a certifying engineer signs off the work and the aircraft's release to service.
