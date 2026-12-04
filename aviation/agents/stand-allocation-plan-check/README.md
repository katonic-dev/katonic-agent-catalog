# Stand Allocation Plan Check

Checks one day's stand plan at the home base, for the stand planner: each allocation against the stand's size, any closure and 15 minutes to the turns either side.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock each evening for the day after, or the stand planner from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's airport system: one read of the day with every allocation checked |
| Changes | Saves a draft stand plan check on the day. It moves nothing |

## What it does

- Reads one day's stand plan at the home base, in on-blocks order.
- Marks an allocation does not fit when the aircraft's wingspan is larger than the stand takes or the stand is closed that day.
- Marks it too close when another turn on the same stand is less than 15 minutes from it, an overlap included; exactly 15 minutes is enough.
- Marks an allocation with no aircraft or no stand cannot tell.
- Saves the check as a draft and proposes what the stand planner looks at first.

## What it does not do

- Move an allocation, choose another stand or change the stand plan.
- Change a stand's closure or a flight's times.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the airport system's fields and sentences.
- The company's airport system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft stand plan check. For the stand planner. Not a change to the stand plan.", a five-column table (the first column is # and the fifth is called Mark) with one row for each stand allocation, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Stand Allocation Plan Check".
- **The form.** One field, "Day (leave empty for the day after)": the day, such as 2027-01-03 or 3 Jan 2027; left empty, the day after the company date.
- **What else starts it.** The clock starts it each evening with the field empty, for the day after.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-12-01`: every allocation fits; two turns exactly 15 minutes apart.
- `2026-12-02`: a jet on a turboprop stand, a closed stand and two turns 10 minutes apart; allocations to move.
- `2026-12-03`: an allocation with no aircraft; allocations to complete.
- `2026-12-09`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The stand planner decides where each aircraft goes and completes an allocation with no aircraft or no stand.
