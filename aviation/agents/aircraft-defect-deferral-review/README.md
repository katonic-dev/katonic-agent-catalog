# Aircraft Defect Deferral Review

Reviews the open deferred defects of one aircraft, for the maintenance controller: each against its last day, from the deferral records engineering keeps.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The maintenance controller asking for one aircraft, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the aircraft with each open deferral measured |
| Changes | Saves a draft deferral review on the aircraft. It releases, closes and extends nothing |

## What it does

- Reads the open deferred defects of one aircraft, leaving closed ones out.
- Gives one row for each: the day of deferral, the category and its interval, any extension recorded, the last day and the days left.
- Marks a deferral on its last day due, not overdue, and one with no category cannot tell.
- Saves the review as a draft and proposes what the maintenance controller looks at first.

## What it does not do

- Declare an aircraft serviceable or release it to service.
- Close a defect, grant or extend a deferral, or give an engineering judgement.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft deferral review. For the maintenance controller. Not a release to service.", a five-column table (the first column is # and the fifth is called Mark) with one row for each open deferred defect, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Aircraft Defect Deferral Review".
- **The form.** One field, "Aircraft": the aircraft's id, such as ACF-000.
- **What else starts it.** Another system can start it by a call with the aircraft's id, for example before the aircraft's first flight of the day.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `ACF-301`: two deferrals within their limits, a closed one left out; every deferral within its limit.
- `ACF-302`: a category B deferral two days past its last day; a deferral overdue.
- `ACF-303`: a deferral on its last day; due, not overdue.
- `ACF-304`: a deferral with no category; a deferral record to complete.
- `ACF-305`: within its limit after an extension; every deferral within its limit.
- `ACF-399`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance controller decides on rectification, extensions and the aircraft's release to service, and has a deferral with no category completed.
