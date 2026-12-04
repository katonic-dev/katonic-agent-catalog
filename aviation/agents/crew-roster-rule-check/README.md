# Crew Roster Rule Check

Checks one month's draft roster against the duty limits DL-1 to DL-3 before it is published, for the crew planning manager: one row for each crew member.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock each month for the month after, or the crew planning manager from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's crew system: one read of the draft roster with every crew member's planned duties measured |
| Changes | Saves a draft roster rule check on the month. It publishes and changes nothing |

## What it does

- Reads one month's draft roster, as crew planning prepared it and before it is published, with the duty limits DL-1 to DL-3.
- Gives one row for each crew member with planned duties: the longest planned duty, the shortest rest between planned duties and the planned flight time of the month, each against its limit.
- Marks a value exactly on its limit at the limit, which is within it.
- Marks a crew member cannot tell where a planned duty has no end planned.
- Saves the check as a draft and proposes what the crew planning manager looks at first.

## What it does not do

- Publish the roster, change a planned duty or approve a roster.
- Grant an exception to a duty limit or stand a crew member down.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the crew system's fields and sentences.
- The company's crew system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft roster rule check. For the crew planning manager. Not a change to the roster.", a five-column table (the first column is # and the fifth is called Mark) with one row for each crew member, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Crew Roster Rule Check".
- **The form.** One field, "Month (leave empty for the month after)": the month, such as 2027-03 or Mar 2027; left empty, the month after the company's month.
- **What else starts it.** The clock starts it on the 20th of each month with the field empty, for the month after.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2027-01`: every crew member within limits; one planned duty of 12:59.
- `2026-12`: a rest of 11:00 and a planned duty of exactly 13:00; planned duties over a limit to change.
- `2027-02`: a planned duty with no end and flight time exactly 100:00; planned duties to complete.
- `2027-06`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The crew planning manager decides what is changed on the roster and when it is published, and has a planned duty with no end completed.
