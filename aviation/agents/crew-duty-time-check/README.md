# Crew Duty Time Check

Checks one month's crew duties against the airline's duty limits, for the crew control manager: one row for each crew member, from the duty records crew control keeps.

| | |
|---|---|
| Type and form | Workflow, started by the clock each month |
| What starts it | The clock early each month for the month before, or the crew control manager asking for one month |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's crew system: one read of the month with every crew member's duties measured |
| Changes | Saves a draft crew duty check on the month. It clears no one and changes no roster |

## What it does

- Reads the month's duty records for every crew member with duties in it.
- Gives one row for each crew member: the longest duty, the shortest rest before a duty and the month's flight time, each against its limit.
- Takes a value exactly on its limit as at the limit and within it: a duty of exactly 13:00, a rest of exactly 12:00.
- Marks a crew member with a duty that has no end recorded cannot tell, unless a limit is already over.
- Saves the check as a draft and proposes what the crew control manager looks at first.

## What it does not do

- Clear, release or stand down a crew member, or say whether anyone is fit to fly.
- Change a roster or a duty record.
- Judge a crew member or name a cause for a long duty.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the crew system's fields and sentences.
- The company's crew system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft crew duty check. For the crew control manager. Not a release.", a five-column table (the first column is # and the fifth is called Mark) with one row for each crew member with duties in the month, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Crew Duty Time Check".
- **The form.** One field, "Month (leave empty for the month before)": the month, such as 2027-01 or January 2027; left empty, the month before the company's month.
- **What else starts it.** The clock starts it early each month with the field empty, for the month before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-11`: a duty of 13:45 and one of exactly 13:00; crew over a limit.
- `2026-10`: every crew member within limits.
- `2026-09`: a rest of exactly 12:00; crew at a limit.
- `2026-08`: a duty with no end recorded; duty records to complete.
- `2026-05`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The crew control manager decides on the roster and on every crew member's fitness to fly, and has a duty record with no end completed.
