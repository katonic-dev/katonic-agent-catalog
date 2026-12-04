# Ground Damage Event Review

Reviews one month's ground damage events, for the safety manager: each event against the inspection, the safety report and the repair it needs, a release before inspection first.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock on the 3rd of each month for the month before, or the safety manager from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the month with every event checked |
| Changes | Saves a draft ground damage review on the month. It releases and holds nothing |

## What it does

- Reads one month's ground damage events with what the ramp recorded and what engineering and the safety office did after.
- Checks each for an inspection by a certifying engineer and a safety report by the third day after it; exactly the third day is in time.
- Checks a structural event for a repair reference.
- Marks an aircraft released to service before it was inspected, names each step missing, and marks an event with no damage class cannot tell.
- Saves the review as a draft and proposes what the safety manager looks at first.

## What it does not do

- Release or hold an aircraft, or decide a repair.
- Change an event or give a view on who was at fault.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft ground damage review. For the safety manager. Not a release to service or a repair decision.", a five-column table (the first column is # and the fifth is called Mark) with one row for each ground damage event, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Ground Damage Event Review".
- **The form.** One field, "Month (leave empty for the month before)": the month, such as 2027-03 or Mar 2027; left empty, the month before the company's month.
- **What else starts it.** The clock starts it on the 3rd of each month with the field empty, for the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-10`: a release before inspection and a report on day 4; releases before inspection to look into.
- `2026-09`: every event in order; one structural with its repair.
- `2026-08`: no damage class, no repair reference, no inspection; events to classify.
- `2026-05`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The safety manager decides what follows each event and has an event with no damage class classified; a certifying engineer releases the aircraft.
